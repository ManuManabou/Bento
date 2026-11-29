"""Readings over words not known yet: pinyin over Chinese (from CC-CEDICT, see data/CEDICT_CREDIT.txt).
annotate() rewrites card HTML text only: never inside tags, script, style, textarea or an existing <ruby>."""
import functools, pathlib, re, sqlite3, unicodedata

DB = pathlib.Path(__file__).parent / "data" / "cedict.db"
# whole skip blocks first (their insides may hold "<" or ruby), then single tags
PART = re.compile(r"(<(script|style|textarea|ruby)\b.*?</\2\s*>|<[^>]*>)", re.S | re.I)
HAN = re.compile(r"([㐀-鿿豈-﫿]+)")
MARKS = {1: "̄", 2: "́", 3: "̌", 4: "̀"}
LONG = 8  # longest word tried in the greedy match
LANGS = ("Chinese",)


@functools.lru_cache(maxsize=4)
def _db(path):
    return sqlite3.connect(pathlib.Path(path).as_uri() + "?mode=ro", uri=True, check_same_thread=False)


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
                    break
            out.append(_ruby(run[i:i + n], row[0], known) if row else run[i])  # not in the dictionary: plain
            i += n
        if k % 2 == 0:
            out.append(run)
    return "".join(out)


def annotate(html, lang, known, db_path=None):
    """Card HTML with readings over units not in known (Chinese: single characters)."""
    if lang not in LANGS:
        return html
    db = _db(str(db_path or DB))
    out, last = [], 0
    for m in PART.finditer(html):
        out += [_zh(html[last:m.start()], known, db), m.group(1)]
        last = m.end()
    return "".join(out + [_zh(html[last:], known, db)])
