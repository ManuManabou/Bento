"""Readings over words not known yet: pinyin over Chinese (from CC-CEDICT, see data/CEDICT_CREDIT.txt), romanisation over Korean and Russian.
annotate() rewrites card HTML text only: never inside tags, script, style, textarea or an existing <ruby>."""
import functools, pathlib, re, sqlite3, unicodedata

try:
    from . import dicts
except ImportError:  # tests import this folder as top-level modules
    import dicts

DB = dicts.path("cedict.db")  # downloaded for Chinese decks (dicts.py)
# whole skip blocks first (their insides may hold "<" or ruby), then single tags
PART = re.compile(r"(<(script|style|textarea|ruby)\b.*?</\2\s*>|<[^>]*>)", re.S | re.I)
HAN = re.compile(r"([㐀-鿿豈-﫿]+)")  # CJK Extension A + main block, then compatibility ideographs
MARKS = {1: "̄", 2: "́", 3: "̌", 4: "̀"}
LONG = 8  # longest word tried in the greedy match
LANGS = ("Chinese", "Korean", "Russian")
INLINE = re.compile(r"</?(?:b|i|u|em|strong|span|font|a)\b[^>]*>", re.I)  # tags that sit inside a word
WORD = {"Korean": re.compile(r"[가-힣]+"), "Russian": re.compile(r"[Ѐ-ӿ́]+")}

# Korean, Revised Romanisation: initials, vowels, finals (as jamo; two for a double final)
KO_I = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
KO_IR = {i: r.strip("-") for i, r in zip(KO_I, "g kk n d tt r m b pp s ss - j jj ch k t p h".split())}
KO_V = "a ae ya yae eo e yeo ye o wa wae oe yo u wo we wi yu eu ui i".split()
KO_F = [""] + "ㄱ ㄲ ㄱㅅ ㄴ ㄴㅈ ㄴㅎ ㄷ ㄹ ㄹㄱ ㄹㅁ ㄹㅂ ㄹㅅ ㄹㅌ ㄹㅍ ㄹㅎ ㅁ ㅂ ㅂㅅ ㅅ ㅆ ㅇ ㅈ ㅊ ㅋ ㅌ ㅍ ㅎ".split()
KO_FR = {"": ""}  # how a final sounds before a consonant or at the end
for _s, _fs in {"k": "ㄱ ㄲ ㅋ ㄱㅅ ㄹㄱ", "n": "ㄴ ㄴㅈ ㄴㅎ", "t": "ㄷ ㅅ ㅆ ㅈ ㅊ ㅌ ㅎ", "l": "ㄹ ㄹㅂ ㄹㅅ ㄹㅌ ㄹㅎ",
                "m": "ㅁ ㄹㅁ", "p": "ㅂ ㅍ ㅂㅅ ㄹㅍ", "ng": "ㅇ"}.items():
    KO_FR.update(dict.fromkeys(_fs.split(), _s))
RU = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
              "a b v g d e yo zh z i y k l m n o p r s t u f kh ts ch sh shch - y - e yu ya".replace("-", "").split(" ")))


@functools.lru_cache(maxsize=24)  # one per dictionary (dicts.FOR) with room: 4 made five languages reload in turn
def _db(path):
    """The dictionary copied into memory (about 5 MB) and the file closed again: an open file would stop Windows
    from deleting the add-on folder, so installing an update with Anki open would fail."""
    mem = sqlite3.connect(":memory:", check_same_thread=False)
    src = sqlite3.connect(pathlib.Path(path).as_uri() + "?mode=ro", uri=True)
    try:
        src.backup(mem)
    finally:
        src.close()
    return mem


def mark(syl):
    """Numbered pinyin -> (tone-marked syllable, tone): "lu:4" -> ("lǜ", 4)."""
    s = syl.lower().replace("u:", "ü").replace("v", "ü")
    tone = int(s[-1]) if s and s[-1] in "12345" else 5
    s = s.rstrip("12345")
    if tone in MARKS:
        i = s.find("a") if "a" in s else s.find("e") if "e" in s else s.find("o") if "ou" in s \
            else max(s.rfind(v) for v in "iouü")
        if i >= 0:
            s = s[:i + 1] + MARKS[tone] + s[i + 1:]
    return unicodedata.normalize("NFC", s), tone


def _ruby(word, py, known):
    hide = [c in known for c in word]
    if all(hide):
        return word
    rt = "".join(f'<span class="ah-t{t}{" ah-k" if k else ""}">{m}</span>'
                 for (m, t), k in zip(map(mark, py.split()), hide))
    return f'<ruby class="ah-py">{word}<rt>{rt}</rt></ruby>'


def _zh(text, known, db):
    out = []
    for k, run in enumerate(HAN.split(text)):  # odd pieces are runs of characters
        i = 0
        while k % 2 and i < len(run):
            for n in range(min(LONG, len(run) - i), 0, -1):  # longest dictionary word first; ends at n = 1
                row = db.execute("select p from p where w = ?", (run[i:i + n],)).fetchone()
                if row:
                    row = n == 1 and (pp := _particle_py(run[i], db)) and (pp,) or row  # 吧 reads ba5, not bā
                    break
            out.append(_ruby(run[i:i + n], row[0], known) if row else run[i])  # not in the dictionary: plain
            i += n
        if k % 2 == 0:
            out.append(run)
    return "".join(out)


def _has(db, table, col=None):
    cols = [r[1] for r in db.execute(f"pragma table_info({table})")]  # an older cedict.db has only p (w, p)
    return bool(cols) and (col is None or col in cols)


def zh_lookup(surface, db_path=None, cap=4):
    """The popup, offline: the longest CC-CEDICT word the surface starts with, as written (學習 stays 學習).
    [{word, reading (tone marks), meaning, py (numbered)}], everyday readings before names. [] without meanings."""
    path = pathlib.Path(db_path or DB)
    if not path.is_file():
        return []
    db = _db(str(path))
    if not _has(db, "m"):
        return []
    for n in range(min(LONG, len(surface)), 0, -1):
        w = surface[:n]
        rows = db.execute("select p, m from m where s = ? union all select p, m from m where t = ?", (w, w)).fetchall()
        if rows:
            # stable: file order within each, but a lone character's particle first (吗 is the question particle
            # before it's "what?", 吧 the suggestion before it's a bar)
            rows.sort(key=lambda r: (r[0] != r[0].lower(), not _particle(w, r)))
            return [{"word": w, "reading": " ".join(mark(s)[0] for s in p.split()), "meaning": m, "py": p.lower()}
                    for p, m in rows[:cap]]
    return []


FINAL = set("吗呢吧啊啦呀哦嘛")  # sentence-final particles; 哪, 价, 底 have a rare particle reading too


def _particle(w, row):
    """A lone character's particle reading (吧 ba5, 吗 ma5): what it nearly always is in a sentence."""
    return w in FINAL and "particle" in row[1].split(";")[0]


def _particle_py(w, db):
    """A lone character's particle reading, numbered (吧: ba5), or None."""
    if not _has(db, "m"):
        return None
    return next((r[0].lower() for r in db.execute("select p, m from m where s = ? or t = ?", (w, w)) if _particle(w, r)), None)


def zh_pinyin(word, db_path=None):
    """Numbered pinyin of a word (the reading Bento shows over it), or None. A lone particle reads as one: 吧 is ba5."""
    path = pathlib.Path(db_path or DB)
    if not path.is_file():
        return None
    db = _db(str(path))
    if len(word) == 1 and (p := _particle_py(word, db)):
        return p
    row = db.execute("select p from p where w = ?", (word,)).fetchone()
    return row[0] if row else None


@functools.lru_cache(maxsize=2)
def zh_ranks(db_path=None):
    """{word: frequency rank} (1 = most common), both scripts. {} with no ranks (an older cedict.db)."""
    path = pathlib.Path(db_path or DB)
    if not path.is_file():
        return {}
    db = _db(str(path))
    return dict(db.execute("select w, r from p where r is not null")) if _has(db, "p", "r") else {}


BOLD = re.compile(r"<(b|strong)\b[^>]*>(.*?)</\1\s*>", re.I | re.S)
RT = re.compile(r"<rt\b.*?</rt>|<rp\b.*?</rp>|<[^>]*>", re.I | re.S)


def tone_words(html, db_path=None):
    """The bold words on a card, with their numbered pinyin, for tone graphs: [{"w", "p"}], each word once.
    A bold run that isn't one word gets its pieces' readings (你好吗); one with a character the dictionary lacks: none."""
    out, seen = [], set()
    html = re.sub(r"<(script|style)\b.*?</\1\s*>", "", html or "", flags=re.S | re.I)  # a card's own script can hold <b>
    for m in BOLD.finditer(html):
        w = RT.sub("", m.group(2)).strip()
        if not w or w in seen or not HAN.fullmatch(w):
            continue
        seen.add(w)
        syl, i = [], 0
        while i < len(w):
            for n in range(min(LONG, len(w) - i), 0, -1):
                p = zh_pinyin(w[i:i + n], db_path)
                if p:
                    break
            if not p:
                break
            syl.append(p)
            i += n
        if i == len(w):
            out.append({"w": w, "p": " ".join(syl)})
    return out


def ko_rr(word):
    """Hangul -> Revised Romanisation with the sound changes between syllables: 한국어 -> hangugeo, 신라 -> silla.
    ponytail: no palatalisation (같이 gachi comes out gati) and no hyphens; a dictionary fixes both."""
    syl = []
    for ch in word:
        n = ord(ch) - 0xAC00
        syl.append([KO_I[n // 588], n // 28 % 21, KO_F[n % 28]])
    for a, b in zip(syl, syl[1:]):
        f, i = a[2], b[0]
        if i == "ㅇ" and f and f != "ㅇ":  # liaison: the final moves over (ㅎ goes silent)
            f = f.rstrip("ㅎ")
            if f:
                b[0], f = f[-1], f[:-1]
        elif f.endswith("ㅎ") and i in "ㄱㄷㅈ":  # 좋고 joko
            b[0], f = "ㅋㅌㅊ"["ㄱㄷㅈ".index(i)], f[:-1]
        elif i == "ㅎ" and KO_FR[f] in ("k", "t", "p"):  # 축하 chuka
            b[0], f = "ㅋㅌㅍ"["ktp".index(KO_FR[f])], f[:-1]
        elif i == "ㄹ" and KO_FR[f] in ("n", "l"):  # 신라 silla
            f = "ㄹ"
        elif i == "ㄴ" and KO_FR[f] == "l":  # 설날 seollal
            b[0] = "ㄹ"
        elif i == "ㄹ" and f:  # 종로 jongno, 독립 dongnip
            b[0] = "ㄴ"
        if b[0] in "ㄴㅁ" and KO_FR[f] in ("k", "t", "p"):  # nasalisation: 합니다 hamnida
            f = {"k": "ㅇ", "t": "ㄴ", "p": "ㅁ"}[KO_FR[f]]
        a[2] = f
    out = []
    for k, (i, v, f) in enumerate(syl):
        out.append(("l" if i == "ㄹ" and k and KO_FR[syl[k - 1][2]] == "l" else KO_IR[i]) + KO_V[v] + KO_FR[f])
    return "".join(out)


def ru_latin(word):
    """Cyrillic -> Latin, stress marks dropped: Привет -> Privet, щи -> shchi."""
    out = []
    for ch in word.replace("́", ""):
        lat = RU.get(ch.lower(), ch)
        out.append(lat.capitalize() if ch.isupper() else lat)
    return "".join(out)


def _words(text, lang, known, left="", right="", ruby=True, stress=True):
    """Romanisation over each word not known yet (key: lower case, no stress marks). left, right: the same word's
    letters just across a tag (<b>날씨</b>가 is one word, 날씨가, as the known list has it)."""
    fn = ko_rr if lang == "Korean" else ru_latin
    cls = "ah-ro ah-ko" if lang == "Korean" else "ah-ro"  # reading.css lifts hangul's reading higher
    shown = _stress() if lang == "Russian" and stress else (lambda w: w)  # Russian: the word with its stress mark (за́втра)
    def one(m):
        w = m.group(0)
        full = (left if m.start() == 0 else "") + w + (right if m.end() == len(text) else "")
        if {full.lower().replace("́", ""), w.lower().replace("́", "")} & known:  # the whole word, or this piece on its own
            return w
        return f'<ruby class="{cls}">{shown(w)}<rt>{fn(w)}</rt></ruby>' if ruby else shown(w)  # no reading: the stress mark alone
    return WORD[lang].sub(one, text)


def _stress():
    """wikt_db.stressed, imported late (wikt_db reads its file through this module)."""
    try:
        from . import wikt_db
    except ImportError:  # tests import this folder as top-level modules
        import wikt_db
    return wikt_db.stressed


def annotate(html, lang, known, db_path=None, ruby=True, stress=True):
    """Card HTML with readings over units not in known (Chinese: single characters; Korean, Russian: words).
    ruby off (Settings' Pinyin and romanisation): no readings, though Russian keeps its stress marks unless stress is off too."""
    if lang not in LANGS or not ruby and (lang != "Russian" or not stress):
        return html
    if lang == "Chinese":
        db = _db(str(db_path or DB))
        fix = lambda t, i: _zh(t, known, db)
    else:
        fix = lambda t, i: _words(t, lang, known, *_across(texts, tags, i, WORD[lang]), ruby=ruby, stress=stress)
    texts, tags = PART.split(html)[::3], [m.group(1) for m in PART.finditer(html)]  # split also keeps both groups
    out = []
    for i, t in enumerate(texts):
        out.append(fix(t, i))
        if i < len(tags):
            out.append(tags[i])
    return "".join(out)


def _across(texts, tags, i, rx):
    """The letters of texts[i]'s first and last words that sit just across an inline tag: <b>날씨</b>가 is one word."""
    left = re.search(f"(?:{rx.pattern})$", texts[i - 1]) if i and INLINE.fullmatch(tags[i - 1]) else None
    right = rx.match(texts[i + 1]) if i + 1 < len(texts) and INLINE.fullmatch(tags[i]) else None
    return (left.group(0) if left else ""), (right.group(0) if right else "")
