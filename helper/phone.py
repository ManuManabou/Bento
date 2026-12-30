"""Word look-ups on phones: AnkiMobile and AnkiDroid run no add-on, so the PC writes the words of the Bento note type's
Japanese sentences, with their reading and meaning from JMdict, into the note type's back template (one script,
see starter.look). card-phone.js finds a tapped word in it. No new field and no media file: a template change is a
normal sync, and an inline script runs on both phones. No Anki imports: col is duck-typed, so it's testable."""
import html
import json
import pathlib
import re
import sqlite3
import threading

try:
    from . import english, jmdict, known, notes, reading, wikt_db
    from .i18n import t
except ImportError:
    import english
    import jmdict
    import known
    import notes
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


def words(sentences, known_words=(), path=None, wait=False):
    """{"e": [[word, reading, meaning, flags]], "k": {key: [entry index]}}, newest sentence first so CAP keeps those.
    flags: 1 a particle, 2 known (marked "I know this", as the PC's pop-up shows it). A fifth item: the mora the pitch
    drops after (0 = no drop), where Kanjium has it. None: no dictionary. False: another build has it (wait: up to a
    minute for it, as a flagged card's few words do)."""
    try:
        db = sqlite3.connect(pathlib.Path(path or jmdict.PATH).as_uri() + "?mode=ro", uri=True)
        db.execute("select 1 from k limit 1")
    except sqlite3.Error:  # no dictionary yet: no look-ups, the Jisho links stay
        return None
    if not (_lock.acquire(True, 60) if wait else _lock.acquire(False)):
        db.close()
        return False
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
        for s in sentences:  # Japanese ones only: the caller sorts them by deck language (Chinese is no kana, no Japanese)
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


FLAG = 7  # purple: a Bento card flagged on the phone comes up on the PC after the sync (flags.py)


# the kana a dictionary ending can turn into right after its stem (書か, 書い, 書っ...); る and い: any but a particle
ROW = {"う": "わいうえおっ", "く": "かきくけこい", "ぐ": "がぎぐげごい", "す": "さしすせそ", "つ": "たちつてとっ",
       "ぬ": "なにぬねのん", "ぶ": "ばびぶべぼん", "む": "まみむめもん"}


def _fits(stem, end, sentence):
    """stem has an ending after it that end can become (見|ます: 見る, not 見す), not a particle (新聞を: not 聞く)."""
    return any(not re.match("[をがはにでとものへやよね]", m) and (end not in ROW or m in ROW[end])
               for m in re.findall(re.escape(stem) + "([ぁ-ゖ])", sentence))


def new_words(sentence, lang="Japanese", known_words=(), path=None, cap=8):
    """[{word, reading, meaning}] in the sentence not known yet, as a phone tap would find them, longest first and no
    word inside a longer one. For a card flagged on the phone: what the PC offers to add, mark known or learn next."""
    if lang == "Japanese":
        d = words([sentence], known_words, path, wait=True) or {"e": [], "k": {}}
        hits = {}
        for key, ids in d["k"].items():
            stem = key[:-1] if len(key) > 1 else key
            # a stem only with an ending after it, not a particle (新聞を: not 聞く)
            if key in sentence or (KANA.match(key[-1]) and KANJI.search(stem) and _fits(stem, key[-1], sentence)):
                e = d["e"][ids[0]]
                if not e[3] & 1:  # not a particle
                    # a dictionary form from its stem (飲|みます is 飲む) outranks a noun spelled the same (飲み)
                    at, w = (key, len(key)) if key in sentence else (stem, len(stem) + 1.5)
                    if at not in hits or hits[at]["w"] < w:
                        hits[at] = {"word": e[0], "reading": e[1] or e[0], "meaning": e[2], "known": e[3] & 2, "w": w}
    else:
        d = others([(sentence, lang)]).get(CODE.get(lang), {"e": [], "k": {}})
        # IPA (/ˈiɾ/) is the pop-up's, not a row's reading: the PC's Add leaves it out too; pinyin stays
        hits = {k: {"word": d["e"][i[0]][0], "reading": re.sub("^/.*", "", d["e"][i[0]][1]), "meaning": d["e"][i[0]][2],
                    "known": 0, "w": len(k)} for k, i in d["k"].items()}
    out, seen, taken = [], set(), set()
    for at in sorted(hits, key=lambda k: hits[k]["w"], reverse=True):  # 日本語 before 日本, 本: one inside a taken one goes
        h = hits[at]
        if lang in ("Japanese", "Chinese"):  # by position: 本 inside 日本 goes, 日本の本's own 本 stays
            free = [i for i in (m.start() for m in re.finditer(re.escape(at), sentence))
                    if not taken.intersection(range(i, i + len(at)))]
            if not free and at in sentence:  # inside a longer word, known or not (毎 in 毎日)
                continue
            taken.update(range(free[0], free[0] + len(at)) if free else ())
        # elsewhere words are whole: "sol" is no part of "soldado"
        # Japanese: kanji or katakana words only (います, でい are grammar the marks cover)
        if h["known"] or h["word"] in known_words or h["word"] in seen or (lang == "Japanese" and not re.search("[㐀-鿿ァ-ヺ]", at)):
            continue
        out.append((at, h))
        seen.add(h["word"])
    # at as the sentence writes it (Vamos, not vamos), so a row goes in sentence order
    edge = "" if lang in ("Japanese", "Chinese") else r"(?<!\w)"  # a whole word: "a", not the a in "Vamos"
    case = lambda at: (re.search(edge + re.escape(at) + edge.replace("<", ""), sentence, re.I) or [at])[0]
    return [dict({k: h[k] for k in ("word", "reading", "meaning")}, at=case(at)) for at, h in out[:cap]]


def sentences(col, mid):
    """The plain text of each Bento note's sentence (the Front field, readings out), newest first."""
    return [known.plain(f.split("\x1f")[0]) for f, in col.db.all("select flds from notes where mid = ? order by id desc", mid)]


def by_deck(col, mid, field=0):
    """[(sentence, deck id)] for each note of this type (its sentence: field), newest first: the deck says the language."""
    return [(known.plain(f.split("\x1f")[field]), did) for f, did in col.db.all(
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


def block(data, gram=(), kanji="", furigana="all", other=None, starts=None):
    """The words, the grammar not met yet, the known kanji and the furigana pick (all, smart, off), the other
    languages' words (others()) and the ending rules, as card-phone.js reads them, for the top of the back's one
    script (see safe()). "" for no data."""
    data = data or {"e": [], "k": {}}
    if not data.get("k") and not other:
        return ""
    js = (WEB / "lookup.js").read_text(encoding="utf-8")
    rules = js[js.index("function ahDeinflect"):js.index(TAIL.replace("bento-words", "deinflect"))]
    return f"{HEAD} the words in this collection's sentences, for a tap on a phone (helper/phone.py)\n" \
           f'window.bentoDict = {safe(dict({"e": data["e"], "k": data["k"], "t": _say(), "o": other or {}}, **({"s": starts} if starts else {})))};\n' \
           f"window.BENTO_GRAMMAR = {safe(list(gram))};\n" \
           f"window.bentoFuri = {safe({'mode': furigana, 'kanji': ''.join(sorted(kanji))})};\n{rules}{TAIL}\n"


def part(afmt):
    """The block a back template already has ("" if none)."""
    a, b = afmt.find(HEAD), afmt.find(TAIL)
    return afmt[a:b + len(TAIL) + 1] if 0 <= a < b else ""


def strip(text):
    """A card's HTML without the block (and without the part on someone's own note type): the PC has its own pop-up,
    and Bento's hooks needn't read a megabyte."""
    text = splice(text)
    a = text.find(HEAD)
    b = text.find(TAIL, a)
    return text[:a] + text[b + len(TAIL) + 1:] if 0 <= a < b else text


# The person's own note types (Sentence Farming, Kaishi...) get the phone part at the end of each template, between
# these marks; the rest of the template stays as it was, byte for byte. Bento's core takes it out when Bento is
# switched off or removed (core/phone_part.py reads the same marks)
MINE_A = "<!-- bento-phone: Bento writes this part for phones and takes it out when Bento goes. Edits here get replaced. -->"
MINE_B = "<!-- /bento-phone -->"
FURI_CSS = ("ruby.ah-known rt, ruby.ah-known rp { visibility: hidden; } "
            "html.ah-furi-off ruby rt, html.ah-furi-off ruby rp { display: none; }")
START = 12  # letters of each sentence card-mine.js looks for on the card


def _cut(text):
    """text without Bento's phone part(s): from a start mark whose line closes ("-->" before the line ends) to the
    first end mark after it, with no other start mark in between, and the one line break before it. With find, not a
    regex: this runs on every card the PC shows, a megabyte each. The same in helper/phone.py and core/phone_part.py."""
    start, end, out, at = "<!-- bento-phone:", "<!-- /bento-phone -->", [], 0
    while True:
        a = text.find(start, at)
        if a < 0:
            break
        h, line = text.find("-->", a), text.find("\n", a)
        b = text.find(end, h + 3) if h >= 0 else -1
        nxt = text.find(start, a + 1)
        if h < 0 or 0 <= line < h or b < 0 or 0 <= nxt < b:  # not a whole part: leave it, look on
            out.append(text[at:a + 1])
            at = a + 1
            continue
        out.append(text[at:a - 1] if a > at and text[a - 1] == "\n" else text[at:a])
        at = b + len(end)
    return "".join(out) + text[at:]


def splice(tmpl, part=""):
    """tmpl with Bento's phone part swapped for part, or taken out ("" ). Same part twice: no change."""
    out = _cut(tmpl or "")
    return out + "\n" + part if part else out


STARTS_CAP = 200_000  # bytes of sentence starts per note type, newest first (about 5,000 sentences)


def starts(sentences):
    """The first letters of each sentence as a card shows them (no tags, readings, sounds or spaces), for card-mine.js."""
    out, seen, size = [], set(), 0
    for s in sentences:
        k = re.sub(r"\s+", "", html.unescape(notes._bare(notes.SOUND.sub("", s or ""))))[:START]
        if k and k not in seen:
            size += len(k.encode("utf-8")) + 3
            if size > STARTS_CAP:
                break
            seen.add(k)
            out.append(k)
    return out


def mine(data, gram=(), kanji="", furigana="all", other=None, sentences=(), accent=None):
    """(front part, back part) for someone's own note type: furigana on the front; on the back the words, grammar and
    taps on the sentence card-mine.js finds. ("", "") with no words."""
    words = block(data, gram, kanji, furigana, other, starts(sentences))
    if not words:
        return "", ""
    furi = (WEB / "card-furi.js").read_text(encoding="utf-8")
    css = (WEB / "card-mine.css").read_text(encoding="utf-8")
    if accent:
        it = iter(accent)
        css = re.sub(r"--accent: #[0-9a-fA-F]{6};", lambda _: "--accent: %s;" % next(it), css, count=2)
    pick = f"window.bentoFuri = {safe({'mode': furigana, 'kanji': ''.join(sorted(kanji))})};\n"
    front = f"{MINE_A}\n<style>{FURI_CSS}</style>\n<script>\n{pick}{furi}</script>\n{MINE_B}"
    js = "".join((WEB / f).read_text(encoding="utf-8") for f in ("card-furi.js", "card-taps.js", "card-mine.js"))
    back = f"{MINE_A}\n<style>{FURI_CSS}\n{css}</style>\n<script>\n{words}{js}</script>\n{MINE_B}"
    return front, back
