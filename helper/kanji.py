"""Kanji Manu knows, for smart furigana. Read from Kanji Grid's own per-kanji data, not a second source."""
import shlex
import sys
import threading
import time
import types

MATURE = 21  # same line as known words (prop:ivl>=21); Kanji Grid's own "Known" is any review, too loose for readings


def known_from_units(units, min_ivl=MATURE) -> set:
    """Kanji Grid units (char -> avg_interval, seen_cards_count) to the kanji that are mature on average."""
    return {k for k, u in units.items() if u.seen_cards_count and u.avg_interval >= min_ivl}


def _grid():
    """Kanji Grid's modules wherever it loaded: inside Bento (…kanji_grid) or as its own add-on (1610304449)."""
    for name, mod in list(sys.modules.items()):
        if name.endswith("kanji_grid.generate_grid") or name == "1610304449.generate_grid":
            conf = sys.modules.get(name.rpartition(".")[0] + ".config_util")
            if conf:
                return mod, conf
    return None


def scan(col) -> set:
    from aqt import mw
    found = _grid()
    if not found:
        return set()
    grid, conf = found
    c = types.SimpleNamespace(**conf.get_config(mw))  # Kanji Grid's saved deck and field
    c.did = (c.defaultdeck and col.decks.id_for_name(c.defaultdeck)) or "*"
    c.fieldslist = shlex.split(c.defaultfield.lower()) or ["front"]  # its own default: the first field
    c.timetravel_enabled, c.timetravel_time = False, 0
    return known_from_units(grid.kanjigrid(mw, c))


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
