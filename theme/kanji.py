"""Kanji Grid data: read a deck's kanji and work out what state each one is in. No Anki imports."""
import functools
import json
import os
import re

try:
    from . import ridge
except ImportError:  # the tests import this file on its own
    import ridge

_HAN = re.compile("[㐀-䶿一-鿿]")  # CJK Unified + Extension A. Not 々, kana or punctuation.
_KANA = re.compile("[぀-ヿ]")
_TAG = re.compile(r"<[^>]*>")
MATURE = 21  # days
FAIL_LAPSES = 3
FAIL_DAYS = 60


def scan(db, dids, now, recent_days=FAIL_DAYS):
    """{kanji: {"s": a|f|m|y, "lapses": int, "notes": int}}, in note order of first appearance.
    a = every card new (ahead), f = keeps failing, m = best card 21+ days, y = studied but shorter."""
    since = (now - recent_days * 86400) * 1000
    seen = {}  # cid -> (revlog rows, recent fails)
    for cid, n, recent in db.all(
        "select cid, count(*), sum(case when id >= ? and type = 1 and ease = 1 then 1 else 0 end) "
        f"from revlog where 1{ridge._in(dids)} group by cid", since
    ):
        seen[cid] = (n, recent or 0)
    per = {}  # kanji -> [notes, lapses, best ivl, any studied, recent fail]
    nid, chars = None, ()
    for nid_, flds, cid, typ, ivl, lapses in db.all(
        "select n.id, n.flds, c.id, c.type, c.ivl, c.lapses from cards c join notes n on n.id = c.nid "
        f"where 1{ridge._in(dids, 'card')} order by n.id, c.id"
    ):
        first = nid_ != nid
        if first:
            nid, chars = nid_, tuple(dict.fromkeys(_HAN.findall(_TAG.sub("", flds))))
        for ch in chars:
            k = per.setdefault(ch, [0, 0, 0, False, False])
            if first:
                k[0] += 1
            k[1] += lapses
            k[2] = max(k[2], ivl)
            if typ != 0:
                k[3] = True
            rows, recent = seen.get(cid, (0, 0))
            if recent or (lapses and not rows):  # no revlog at all (an import): trust the lapse count
                k[4] = True
    out = {}
    for ch, (notes, lapses, best, studied, recent) in per.items():
        if not studied:
            s = "a"
        elif lapses >= FAIL_LAPSES and recent:
            s = "f"
        else:
            s = "m" if best >= MATURE else "y"
        out[ch] = {"s": s, "lapses": lapses, "notes": notes}
    return out


def lang_of(db, dids):
    """'ja' when the deck's notes hold kana, else 'zh'."""
    rows = db.all(f"select flds from notes where id in (select nid from cards where 1{ridge._in(dids, 'card')}) limit 300")
    return "ja" if any(_KANA.search(f) for (f,) in rows) else "zh"


# Reference lists: key -> (label on the page, language). The files are in kanji_data/.
LISTS = {
    "jlpt": ("JLPT (unofficial)", "ja"),
    "grade": ("School grade", "ja"),
    "hsk3": ("HSK 3.1", "zh"),
    "hsk2": ("HSK 2.0", "zh"),
}
_NAME = re.compile(r"^JLPT |( Kanji| Hanzi)$")


@functools.lru_cache(maxsize=None)
def load(key):
    """[(row name, characters)] in file order. 'JLPT N5 Kanji' -> 'N5', 'HSK 1 Hanzi' -> 'HSK 1'."""
    path = os.path.join(os.path.dirname(__file__), "kanji_data", key + ".json")
    with open(path, encoding="utf8") as f:
        return [(_NAME.sub("", g["name"]), g["characters"]) for g in json.load(f)["groups"]]


def group(kanji, key):
    """One row per list group: {"name", "have" (deck's kanji, deck order), "missing" (list kanji the deck lacks)}.
    Kanji on no row go in a last 'Other' row."""
    rows, placed = [], set()
    for name, chars in load(key):
        have = "".join(c for c in kanji if c in chars)
        placed.update(have)
        rows.append({"name": name, "have": have, "missing": "".join(c for c in chars if c not in kanji)})
    other = "".join(c for c in kanji if c not in placed)
    if other:
        rows.append({"name": "Other", "have": other, "missing": ""})
    return rows


def start_group(kanji, lang):
    """The language's main list when 70%+ of the deck's kanji are on it, else 'deck' (deck order)."""
    key = "jlpt" if lang == "ja" else "hsk3"
    if not kanji:
        return "deck"
    listed = {c for _, chars in load(key) for c in chars}
    return key if sum(c in listed for c in kanji) * 10 >= len(kanji) * 7 else "deck"
