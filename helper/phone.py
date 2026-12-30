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
    from . import english, jmdict, known, reading, wikt_db
    from .i18n import t
except ImportError:
    import english
    import jmdict
    import known
    import reading
    import wikt_db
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
        got = _memo[key] = db.execute(_sql[0], (key, limit)).fetchall()
    return got


# word, reading, meaning, flags, entry id, and the pitch drop (Kanjium) where the file has it
_SQL = ("select coalesce(k.word, k.key), coalesce(k.reading, k.key), e.meaning, e.prt, e.id, {} from k join e on e.id = k.id"
        " where k.key = ? order by k.rank, k.id limit ?")
_sql = [_SQL.format("(select a from p where p.w = coalesce(k.word, k.key) and p.r = coalesce(k.reading, k.key) limit 1)")]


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
    flags: 1 a particle, 2 known (marked "I know this", as the PC's pop-up shows it). A fifth item: the mora the pitch
    drops after (0 = no drop), where Kanjium has it."""
    try:
        db = sqlite3.connect(pathlib.Path(path or jmdict.PATH).as_uri() + "?mode=ro", uri=True)
        db.execute("select 1 from k limit 1")
    except sqlite3.Error:  # no dictionary yet: no look-ups, the Jisho links stay
        return None
    if not _lock.acquire(blocking=False):
        db.close()
        return None
    try:  # a file built before the pitch table: no pitch, the rest the same
        db.execute("select 1 from p limit 1")
        _sql[0] = _SQL.format("(select a from p where p.w = coalesce(k.word, k.key) and p.r = coalesce(k.reading, k.key) limit 1)")
    except sqlite3.Error:
        _sql[0] = _SQL.format("null")
    E, K, at, size = [], {}, {}, 20
    _memo.clear()

    def add(found):
        nonlocal size
        for key, hs in found.items():
            if key in K or not hs:
                continue
            ids = []
            for w, r, m, prt, eid, pitch in hs:  # by entry: あの (that) and あの (um) share word and reading
                if (eid, w, r) not in at:
                    row = [w, r if r != w else "", _short(m), (1 if prt and prt & 1 else 0) | (2 if w in known_words else 0)]
                    if pitch is not None:
                        row.append(pitch)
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


def by_deck(col, mid):
    """[(sentence, deck id)] for each Bento note, newest first: the deck says the language (other languages)."""
    return [(known.plain(f.split("\x1f")[0]), did) for f, did in col.db.all(
        "select n.flds, (select case when c.odid then c.odid else c.did end from cards c where c.nid = n.id limit 1)"
        " from notes n where n.mid = ? order by n.id desc", mid)]


# The other languages: each its own offline file, the words of its sentences looked up the same way the PC's pop-up does
CODE = {"Chinese": "zh", "English": "en", **wikt_db.CODE}
WORD = re.compile(r"[^\W\d_](?:[^\W\d_]|[\u0300-\u036f]|['’-](?=[^\W\d_]))*")  # l'école, rock-'n'-roll: one each
HAN = re.compile("[㐀-鿿]+")
_other = {}  # (lang, text) → its hits, kept between builds like _cache


def _ready(lang):
    return reading.DB.is_file() if lang == "Chinese" else english.available() if lang == "English" else wikt_db.have(lang)


def _look(lang, text):
    """[(key, hits)] the phone looks up for text: a word (a Chinese run: the longest word from each start)."""
    if lang == "Chinese":
        out = []
        for i in range(len(text)):
            hs = reading.zh_lookup(text[i:])
            if hs:
                out.append((hs[0]["word"], hs))
        return out
    if lang == "English":
        hs = english.lookup(text)
    else:
        hs = wikt_db.lookup(text, lang, found=True)[1] if len(text) <= 40 else []
    keys = {text.lower()} | ({text.lower().split("'")[-1].split("’")[-1]} if re.search("['’]", text) else set())
    return [(k, hs) for k in keys if hs]


def others(pairs, budget=CAP):
    """{code: {"n": language, "e": [[word, reading, meaning, 0, null, tones, note]], "k": {key: [entry]}}} for the
    sentences of the other languages ([(sentence, language)], newest first). Chinese: pinyin as reading, tones its
    digits (1-4, 5 neutral). Elsewhere: IPA as reading, note the form or gender (bebo · 1st person singular present)."""
    out, size = {}, 0
    for s, lang in pairs:
        if lang not in CODE or lang == "Japanese" or not _ready(lang):
            continue
        d = out.setdefault(CODE[lang], {"n": lang, "e": [], "k": {}, "at": {}})
        for text in (HAN.findall(s) if lang == "Chinese" else WORD.findall(s)):
            if (lang, text) not in _other:
                try:
                    _other[(lang, text)] = _look(lang, text)
                except Exception:  # one odd word never stops the rest
                    _other[(lang, text)] = []
            for key, hs in _other[(lang, text)]:
                if key in d["k"]:
                    continue
                ids = []
                for h in hs[:3]:
                    e = (h["word"], h.get("reading") or "", h["meaning"])
                    if e not in d["at"]:
                        tones = "".join(p[-1] if p[-1] in "1234" else "5" for p in h.get("py", "").split()) if lang == "Chinese" else ""
                        note = h.get("form") or (h.get("gender", "") + (f" ({h['article']} {h['word']})" if h.get("article") else "")).strip()
                        row = [h["word"], h.get("reading") or h.get("ipa") or "", _short(h["meaning"]), 0, None, tones, note]
                        size += len(json.dumps(row, ensure_ascii=False).encode("utf-8")) + 1
                        d["at"][e] = len(d["e"])
                        d["e"].append(row)
                    ids.append(d["at"][e])
                d["k"][key] = ids
                size += len(key.encode("utf-8")) + 8
        if size > budget:
            break
    for d in out.values():
        del d["at"]
    return {c: d for c, d in out.items() if d["k"]}


HEAD, TAIL = "// <bento-words>", "// </bento-words>"
WEB = pathlib.Path(__file__).parent / "web"


def _say():
    """The pop-up's words, in Bento's language on the PC (each key a literal, for the word tables' check)."""
    return {"Not in the dictionary.": t("Not in the dictionary."), "Known": t("Known"), "Look up on Jisho": t("Look up on Jisho"),
            "More on Wiktionary": t("More on Wiktionary")}


_STR = re.compile(r'"(?:[^"\\]|\\.)*"')


def safe(v):
    """v as JS, safe in a template's script: no "</script>", and no "{{" or "}}" (Anki's field syntax). Braces in text
    become \\u escapes; two closing braces of the data itself get a space between them."""
    s = _STR.sub(lambda m: m.group(0).replace("{", "\\u007b").replace("}", "\\u007d"),
                 json.dumps(v, ensure_ascii=False, separators=(",", ":"))).replace("<", "\\u003c")
    while "}}" in s:
        s = s.replace("}}", "} }")
    return s


def grammar(sentences, points):
    """The grammar points not met yet that these sentences use, as card-phone.js draws them (dotted, tap for the meaning)."""
    ja = [s for s in sentences if KANA_ANY.search(s)]
    return [{k: p[k] for k in ("label", "level", "meaning", "rx")} for p in points if any(p["re"].search(s) for s in ja)]


def block(data, gram=(), kanji="", furigana="all", other=None):
    """The words, the grammar not met yet, the known kanji and the furigana pick (all, smart, off), the other
    languages' words (others()) and the ending rules, as card-phone.js reads them, for the top of the back's one
    script (see safe()). "" for no data."""
    data = data or {"e": [], "k": {}}
    if not data.get("k") and not other:
        return ""
    js = (WEB / "lookup.js").read_text(encoding="utf-8")
    rules = js[js.index("function ahDeinflect"):js.index(TAIL.replace("bento-words", "deinflect"))]
    return f"{HEAD} the words in this collection's sentences, for a tap on a phone (helper/phone.py)\n" \
           f'window.bentoDict = {safe({"e": data["e"], "k": data["k"], "t": _say(), "o": other or {}})};\n' \
           f"window.BENTO_GRAMMAR = {safe(list(gram))};\n" \
           f"window.bentoFuri = {safe({'mode': furigana, 'kanji': ''.join(sorted(kanji))})};\n{rules}{TAIL}\n"


def part(afmt):
    """The block a back template already has ("" if none)."""
    a, b = afmt.find(HEAD), afmt.find(TAIL)
    return afmt[a:b + len(TAIL) + 1] if 0 <= a < b else ""


def strip(text):
    """A card's HTML without the block: the PC has its own pop-up, and Bento's hooks needn't read a megabyte."""
    a = text.find(HEAD)
    b = text.find(TAIL, a)
    return text[:a] + text[b + len(TAIL) + 1:] if 0 <= a < b else text
