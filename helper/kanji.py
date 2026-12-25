"""Kanji you know, for smart furigana. Read straight from the collection: a kanji is known once its cards average a mature interval."""
import re
import threading
import time

try:
    from .known import KANA
except ImportError:  # tests import this folder as top-level modules
    from known import KANA

MATURE = 21  # same line as known words (prop:ivl>=21)
_KANJI = re.compile("[㐀-䶿一-鿿]")
_TAGS = re.compile(r"<[^>]*>")


def known_from_rows(rows, min_ivl=MATURE) -> set:
    """rows: (note fields, card interval) for every card studied at least once. Kanji whose cards average >= min_ivl."""
    total, seen = {}, {}
    for flds, ivl in rows:
        for k in set(_KANJI.findall(_TAGS.sub("", flds))):
            total[k] = total.get(k, 0) + ivl
            seen[k] = seen.get(k, 0) + 1
    return {k for k, n in seen.items() if total[k] / n >= min_ivl}


def scan(col) -> set:
    # whole collection, like the old grid's default "*" deck; type 0 = never studied.
    # Notes with no kana (a Chinese deck's) are left out: their hanzi would hide readings in a Japanese deck.
    rows = col.db.all("select n.flds, c.ivl from cards c join notes n on n.id = c.nid where c.type != 0")
    return known_from_rows(r for r in rows if KANA.search(r[0]))


_cache = (0.0, None, set())  # (time, collection, kanji)
_lock = threading.Lock()


# ponytail: same 30 min refresh as known words; a kanji that matures mid-session keeps its reading until then.
def fresh(col) -> bool:
    return _cache[1] is col and time.time() - _cache[0] < 1800


def known_kanji(col) -> set:
    global _cache
    with _lock:
        if not fresh(col):
            _cache = (time.time(), col, scan(col))
        return _cache[2]
