"""Kanji Grid data: read a deck's kanji and work out what state each one is in. No Anki imports."""
import functools
import json
import os
import re
import sys

try:
    from . import ridge
except ImportError:  # the tests import this file on its own
    import ridge

_HAN = re.compile("[㐀-䶿一-鿿]")  # CJK Unified + Extension A. Not 々, kana or punctuation.
_KANA = re.compile("[぀-ヿ]")
_TAG = re.compile(r"<[^>]*>")
MATURE = 21  # days: Anki's own line between young and mature, unless Settings' Known after moved it (helper/known.py DAYS)
LEECH = 8  # Anki's default leech threshold; the deck's own setting is passed in


def _mature():
    """Known after, from Bento Helper when it is loaded; else Anki's 21 days."""
    top = __name__.rsplit(".", 2)[0]  # the installed add-on holds Bento Helper as mods/bento_helper (helper/ in the repo)
    k = sys.modules.get(top + ".mods.bento_helper.known") or sys.modules.get(top + ".helper.known")
    return getattr(k, "DAYS", MATURE)


def scan(db, dids, leech=LEECH):
    """{kanji: {"s": a|f|m|y, "leeches": int, "notes": int}}, in note order of first appearance.
    a = every card new (ahead), f = keeps failing: more than half its studied cards are leeches (lapses at the
    leech threshold, or the note tagged leech), m = best card 21+ days, y = studied but shorter.
    A kanji's cards are judged together: a sentence card failed for its grammar shouldn't sink every kanji in it."""
    per = {}  # kanji -> [notes, studied cards, leech cards, best ivl]
    nid, chars = None, ()
    for nid_, flds, tags, typ, ivl, lapses in db.all(
        "select n.id, n.flds, n.tags, c.type, c.ivl, c.lapses from cards c join notes n on n.id = c.nid "
        f"where 1{ridge._in(dids, 'card')} order by n.id, c.id"
    ):
        first = nid_ != nid
        if first:
            nid, chars = nid_, tuple(dict.fromkeys(_HAN.findall(_TAG.sub("", flds))))
            tagged = "leech" in (tags or "").lower().split()
        for ch in chars:
            k = per.setdefault(ch, [0, 0, 0, 0])
            if first:
                k[0] += 1
            if typ != 0:
                k[1] += 1
                k[2] += tagged or lapses >= leech
                k[3] = max(k[3], ivl)
    out = {}
    for ch, (notes, studied, leeches, best) in per.items():
        if not studied:
            s = "a"
        elif leeches * 2 > studied:
            s = "f"
        else:
            s = "m" if best >= _mature() else "y"
        out[ch] = {"s": s, "leeches": leeches, "notes": notes}
    return out


picked = lambda dids: None  # theme sets it: the language picked in Bento Helper's setup, "ja", "zh" or None


def lang_of(db, dids):
    """The language picked in setup; else 'ja' when the deck's notes hold kana, else 'zh'."""
    p = picked(dids)
    if p in ("ja", "zh"):
        return p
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


def payload(db, dids, name, leech=LEECH, also=""):
    """Everything the sheet needs for one deck, as plain data (see kanji.js). leech: the deck's leech threshold.
    also: kanji known from Japanese cards; a Chinese deck tints its hanzi among them that aren't mature here yet
    (the reading differs, so they don't count as known)."""
    found = scan(db, dids, leech)
    lang = lang_of(db, dids)
    counts = {"learned": 0, "failing": 0, "ahead": 0, "total": len(found)}
    for v in found.values():
        counts[{"a": "ahead", "f": "failing"}.get(v["s"], "learned")] += 1
    return {
        "deck": name,
        "lang": lang,
        "counts": counts,
        "kanji": [[ch, v["s"], v["leeches"], v["notes"]] for ch, v in found.items()],
        "lists": {k: {"label": label, "rows": group(found, k)} for k, (label, lg) in LISTS.items() if lg == lang},
        "start": start_group(found, lang),
        "ja": "".join(ch for ch, v in found.items() if v["s"] != "m" and ch in also) if lang == "zh" else "",
    }


def has_grid(db, dids):
    """True when these decks hold Japanese or Chinese, so they get the Kanji (or Hanzi) Grid."""
    return ridge.cjk_deck(db, dids)


def grid_name(db, dids):
    """The grid's button label for these decks: "Kanji Grid", "Hanzi Grid", or "" when they hold neither language."""
    return ({"ja": "Kanji Grid", "zh": "Hanzi Grid"}[lang_of(db, dids)]) if has_grid(db, dids) else ""


def decks(db, tops):
    """[{"did", "name", "lang"}] for the (did, name, all dids under it) tuples that hold Japanese or Chinese."""
    return [{"did": did, "name": name, "lang": lang_of(db, dids)} for did, name, dids in tops if has_grid(db, dids)]


class Cache:
    """One stored result per deck, kept while its key (collection mod time, newest review) is unchanged."""

    def __init__(self):
        self._d = {}

    def get(self, did, key, build):
        hit = self._d.get(did)
        if hit and hit[0] == key:
            return hit[1]
        value = build()
        self._d[did] = (key, value)
        return value


def search_for(deck_name, char):
    """An Anki search for one kanji inside a deck (and its subdecks)."""
    esc = "".join("\\" + c if c in '\\"*_:' else c for c in deck_name)
    return f'"deck:{esc}" {char}'
