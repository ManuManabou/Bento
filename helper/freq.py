"""Word frequency rank from addon/data/freq_ja.txt (one dictionary-form word per line, line number = rank)."""
import os

PATH = os.path.join(os.path.dirname(__file__), "data", "freq_ja.txt")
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


def table():
    """{word: rank} for the whole list (empty when missing)."""
    global _ranks
    if _ranks is None:
        _ranks = _load()
    return _ranks


def band(r):
    if r is None:
        return None
    for limit, text in ((1000, "top 1k"), (5000, "top 5k"), (10000, "top 10k"), (20000, "top 20k")):
        if r <= limit:
            return text
    return "rare"


def tag(word):
    """Keys to merge into a lookup result item."""
    r = rank(word)
    return {"freq": r, "band": band(r)}
