"""Word frequency rank from addon/data/freq_ja.txt (one dictionary-form word per line, line number = rank)."""
import os
import pathlib

PATH = os.path.join(os.path.dirname(__file__), "data", "freq_ja.txt")
try:
    from . import dicts
except ImportError:  # tests import this folder as top-level modules
    import dicts
JMDICT = str(dicts.path("jmdict.db"))
_ranks = None


def _load(path=None):
    ranks = {}
    try:
        with open(path or PATH, encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                ranks.setdefault(line.strip(), i)
    except OSError:
        pass  # missing list: nothing shows
    return ranks


def rank(word, path=None):
    """1 = most common. None when the word or the list is missing."""
    global _ranks
    if path:
        return _load(path).get(word)  # tests only, not cached
    if _ranks is None:
        _ranks = _load()
    return _ranks.get(word)


_coarse = None


def _jmdict_tiers(path=None):
    """{word: 1, 2 or 3}: JMdict's common words (news1, ichi1, spec, gai1) first, then its other tagged ones, then the rest.
    The fallback when freq_ja.txt wasn't built (see the README), so Next best and the one-new-word count still work.
    ponytail: three tiers, not a real order."""
    import sqlite3
    out = {}
    try:
        db = sqlite3.connect(pathlib.Path(path or JMDICT).as_uri() + "?mode=ro", uri=True)
        try:
            # k.rank is the tier times 3 plus a step (tools/build_jmdict.py); a db built before that holds the tier
            step = 3 if db.execute("select max(rank) from k").fetchone()[0] > 2 else 1
            for key, r, word in db.execute("select key, rank, word from k"):
                for w in {key, word} - {None, ""}:
                    out[w] = min(out.get(w, 9), min(3, r // step + 1))
        finally:
            db.close()
    except sqlite3.Error:
        pass
    return out


def table():
    """{word: rank} for the whole list. Without the list: JMdict's two tiers (see _jmdict_tiers), empty without both."""
    global _ranks, _coarse
    if _ranks is None:
        _ranks = _load()
    if _ranks:
        return _ranks
    if _coarse is None:
        _coarse = _jmdict_tiers()
    return _coarse


def band(r):
    if r is None:
        return None
    for limit, text in ((1000, "top 1k"), (5000, "top 5k"), (10000, "top 10k"), (20000, "top 20k")):
        if r <= limit:
            return text
    return "less common"  # 20k-50k still holds everyday N1 words (不透明, 先行き): "rare" read wrong on them


def tag(word):
    """Keys to merge into a lookup result item."""
    r = rank(word)
    return {"freq": r, "band": band(r)}
