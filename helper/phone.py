"""Word look-ups on phones: AnkiMobile and AnkiDroid run no add-on, so the PC writes the words of the Bento note type's
Japanese sentences, with their reading and meaning from JMdict, into the note type's back template (one script,
see starter.look). card-phone.js finds a tapped word in it. No new field and no media file: a template change is a
normal sync, and an inline script runs on both phones. No Anki imports: col is duck-typed, so it's testable."""
import json
import pathlib
import re
import sqlite3
import threading

try:
    from . import jmdict, known
    from .i18n import t
except ImportError:
    import jmdict
    import known
    from i18n import t

JA = re.compile("[ぁ-ゖァ-ヺー㐀-鿿々〆ヵヶ]+")  # a run of Japanese, cut at punctuation, spaces, digits and Latin
KANJI = re.compile("[㐀-鿿々]")
KANA = re.compile("[ぁ-ゖ]")
KANA_ANY = re.compile("[ぁ-ゖァ-ヺ]")
LONGEST = 10  # the longest word looked for (desktop's read-ahead stops near here too)
ENDS = "うくぐすつぬぶむるい"  # a dictionary form's last kana: 飲|みます finds 飲む, 暑|かった finds 暑い
# kana verbs whose stem is one kana (し|て is する): too short to find by their start, so always in
ALWAYS = ("する", "くる", "いる", "ある", "なる", "いく", "いう", "できる", "みる", "おく", "しまう", "もらう", "くれる", "あげる")
MEANING = 110  # characters of meaning kept per entry: a phone shows the gist, the PC the full list
CAP = 1_000_000  # bytes: every render of the back carries it (Browse, AnkiConnect too), so the newest cards' words win
_cache = {}  # run → its hits, kept between builds so a new card costs only its own sentence
_memo = {}  # key → JMdict rows, for one build (sentences share most of their words)
_lock = threading.Lock()  # one build at a time: the one before a sync gives way to one still running
_have = set()  # every key in JMdict, for one build (0.8 s to read, 30 MB, let go after)


def _short(m):
    """The first senses, cut at a sense break, never mid-word."""
    if len(m) <= MEANING:
        return m
    cut = max(m.rfind("; ", 0, MEANING), m.rfind(", ", 0, MEANING))
    return m[:cut] if cut > 20 else m[:MEANING].rsplit(" ", 1)[0]


def _hits(db, key, limit=3):
    got = _memo.get(key)
    if got is None and _have and key not in _have:  # most starts of a run are no word: a set answers those, not the database
        return []
    if got is None:
        got = _memo[key] = db.execute(
            "select coalesce(k.word, k.key), coalesce(k.reading, k.key), e.meaning, e.prt, e.id from k join e on e.id = k.id"
            " where k.key = ? order by k.rank, k.id limit ?", (key, limit)).fetchall()
    return got


def _starts(db, stem):
    """Dictionary forms that are stem plus one kana (飲 → 飲む, 遅れ → 遅れる, 暑 → 暑い), verbs and adjectives only."""
    return [f for f in (stem + c for c in ENDS) if any(h[3] is None or h[3] & 2 for h in _hits(db, f))]


def _run(db, run):
    """{key: [(word, reading, meaning, particle)]} for every word a tap in this run can land on."""
    out = {}
    for i in range(len(run)):
        for n in range(1, min(LONGEST, len(run) - i) + 1):
            s = run[i:i + n]
            if not KANJI.search(s) and n < 2:  # a lone kana: only a particle (が, を)
                hs = [h for h in _hits(db, s) if h[3] and h[3] & 1]
            else:
                hs = _hits(db, s)
            if hs:
                out[s] = hs
            # a stem with kana after it (飲|みます, 遅れ|て): its dictionary forms
            if i + n < len(run) and KANA.match(run[i + n]) and (KANJI.search(s) or n >= 2):
                for f in _starts(db, s):
                    out.setdefault(f, _hits(db, f))
    return out


def words(sentences, known_words=(), path=None):
    """{"e": [[word, reading, meaning, flags]], "k": {key: [entry index]}}, newest sentence first so CAP keeps those.
    flags: 1 a particle, 2 known (marked "I know this", as the PC's pop-up shows it)."""
    try:
        db = sqlite3.connect(pathlib.Path(path or jmdict.PATH).as_uri() + "?mode=ro", uri=True)
        db.execute("select 1 from k limit 1")
    except sqlite3.Error:  # no dictionary yet: no look-ups, the Jisho links stay
        return None
    if not _lock.acquire(blocking=False):
        db.close()
        return None
    E, K, at, size = [], {}, {}, 20
    _memo.clear()

    def add(found):
        nonlocal size
        for key, hs in found.items():
            if key in K or not hs:
                continue
            ids = []
            for w, r, m, prt, eid in hs:  # by entry: あの (that) and あの (um) share word and reading
                if (eid, w, r) not in at:
                    row = [w, r if r != w else "", _short(m), (1 if prt and prt & 1 else 0) | (2 if w in known_words else 0)]
                    size += len(json.dumps(row, ensure_ascii=False).encode("utf-8")) + 1
                    at[(eid, w, r)] = len(E)
                    E.append(row)
                if at[(eid, w, r)] not in ids:
                    ids.append(at[(eid, w, r)])
            K[key] = ids
            size += len(key.encode("utf-8")) + 8 + 3 * len(ids)

    try:
        add({w: _hits(db, w) for w in ALWAYS})
        for s in sentences:
            if not KANA_ANY.search(s):  # the Bento note type holds every language: Chinese (no kana) isn't Japanese
                continue
            for r in JA.findall(s):
                if (path, r) not in _cache:
                    if not _have:  # read once, and only when a sentence is new
                        _have.update(k for k, in db.execute("select key from k"))
                    _cache[(path, r)] = _run(db, r)
                add(_cache[(path, r)])
            if size > CAP:
                break
    finally:
        db.close()
        _have.clear()
        _memo.clear()
        _lock.release()
    return {"e": E, "k": K}


def sentences(col, mid):
    """The plain text of each Bento note's sentence (the Front field, readings out), newest first."""
    return [known.plain(f.split("\x1f")[0]) for f, in col.db.all("select flds from notes where mid = ? order by id desc", mid)]


HEAD, TAIL = "// <bento-words>", "// </bento-words>"
WEB = pathlib.Path(__file__).parent / "web"


def _say():
    """The pop-up's words, in Bento's language on the PC (each key a literal, for the word tables' check)."""
    return {"Not in the dictionary.": t("Not in the dictionary."), "Known": t("Known"), "Look up on Jisho": t("Look up on Jisho")}


def block(data):
    """The words and the ending rules, as card-phone.js reads them, for the top of the back's one script. Safe in a
    template: no "</script>" and no "{{" or "}}" (Anki's field syntax) can come out of the data. "" for no data."""
    if not data or not data.get("k"):
        return ""
    js = (WEB / "lookup.js").read_text(encoding="utf-8")
    rules = js[js.index("function ahDeinflect"):js.index(TAIL.replace("bento-words", "deinflect"))]
    dump = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    # entries are arrays of strings and numbers, so every brace in them is text; keys and words have none
    e = dump(data["e"]).replace("{", "\\u007b").replace("}", "\\u007d")
    say = dump(_say()).replace("{{", "{ {").replace("}}", "} }")
    return f"{HEAD} the words in this collection's sentences, for a tap on a phone (helper/phone.py)\n" \
           f'window.bentoDict = {{"e":{e},"k":{dump(data["k"])},"t":{say} }};\n{rules}{TAIL}\n'


def part(afmt):
    """The block a back template already has ("" if none)."""
    a, b = afmt.find(HEAD), afmt.find(TAIL)
    return afmt[a:b + len(TAIL) + 1] if 0 <= a < b else ""


def strip(text):
    """A card's HTML without the block: the PC has its own pop-up, and Bento's hooks needn't read a megabyte."""
    a = text.find(HEAD)
    b = text.find(TAIL, a)
    return text[:a] + text[b + len(TAIL) + 1:] if 0 <= a < b else text
