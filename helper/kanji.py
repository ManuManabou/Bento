"""Kanji you know, for smart furigana. Read straight from the collection: a kanji is known once its cards average a mature interval."""
import json
import pathlib
import re
import threading
import time

try:
    from .known import KANA
except ImportError:  # tests import this folder as top-level modules
    from known import KANA

MATURE = 21  # same line as known words (known.DAYS); set_days moves both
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


# The level picked in setup (collection config, so it syncs): the JLPT kanji up to it count as known from day one
LEVEL = "bentoLevel"
LEVELS = {"new": 0, "some": 2, "advanced": 4}  # how many JLPT groups, N5 first: some is N5-N4, advanced N5-N2
_HERE = pathlib.Path(__file__).parent
JLPT = (_HERE.parents[1] / "theme" / "kanji_data" / "jlpt.json", _HERE.parent / "theme" / "kanji_data" / "jlpt.json")  # installed, dev


def level_kanji(level, paths=JLPT) -> set:
    n = LEVELS.get(level, 0)
    for p in paths if n else ():
        try:
            groups = json.loads(p.read_text(encoding="utf-8"))["groups"]
        except (OSError, ValueError, KeyError):
            continue
        return set("".join(g.get("characters", "") for g in groups[:n]))
    return set()


def scan(col, days=21) -> set:
    # whole collection, like the old grid's default "*" deck; type 0 = never studied.
    # Notes with no kana (a Chinese deck's) are left out: their hanzi would hide readings in a Japanese deck.
    rows = col.db.all("select n.flds, c.ivl from cards c join notes n on n.id = c.nid where c.type != 0")
    return known_from_rows((r for r in rows if KANA.search(r[0])), days) | level_kanji(col.get_config(LEVEL, "new"))


_cache = (0.0, None, set())  # (time, collection, kanji)
_scan_mature = None  # the Known after days the cached kanji were counted with
_lock = threading.Lock()


# ponytail: same 30 min refresh as known words; a kanji that matures mid-session keeps its reading until then.
def fresh(col) -> bool:
    return _cache[1] is col and time.time() - _cache[0] < 1800 and _scan_mature == MATURE


def forget():
    """The level changed: scan again on the next card."""
    global _cache
    with _lock:
        _cache = (0.0, None, set())


def known_kanji(col) -> set:
    global _cache, _scan_mature
    with _lock:
        if not fresh(col):
            m = MATURE
            _cache, _scan_mature = (time.time(), col, scan(col, m)), m
        return _cache[2]
