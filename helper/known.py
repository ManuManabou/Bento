"""Words Manu already knows: taught by mature notes. Pure parsing + one cached collection query."""
import re
import time

try:
    from . import notes
except ImportError:  # tests import this folder as top-level modules
    import notes

BOLD = re.compile(r"<(b|strong)\b[^>]*>(.*?)</\1>", re.I | re.S)
RT = re.compile(r"<rt\b.*?</rt>|<rp\b.*?</rp>", re.I | re.S)
QUERY = 'prop:ivl>=21 ("note:Basic" OR "note:Basic Sentence Farming")'


def words_from_fields(front: str, back: str) -> set:
    out = set()
    for m in BOLD.finditer(RT.sub("", front or "")):
        w = notes._text(m.group(2))
        if w:
            out.add(w)
    for line in notes.BR.split(back or ""):
        m = notes._row(line)
        if m:
            out.add(m.group(1))
    return out


_cache = (0.0, None, set())  # (time, collection, words)


# ponytail: recomputed at most every 30 min, so a card that turns mature mid-session shows as new until then.
# Scans every mature note (a few thousand is fast); keep a per-note cache if the collection gets huge.
def known_words(col) -> set:
    global _cache
    t, c, words = _cache
    if c is col and time.time() - t < 1800:
        return words
    words = set()
    for nid in col.find_notes(QUERY):
        n = col.get_note(nid)
        words |= words_from_fields(n["Front"] if "Front" in n else "", n["Back"] if "Back" in n else "")
    _cache = (time.time(), col, words)
    return words
