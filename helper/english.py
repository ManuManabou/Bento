"""English words with Japanese meanings, offline, from data/english.db (tools/build_english.py: EJDict + ECDICT)."""
import pathlib
import re
import sqlite3

try:
    from . import freq
except ImportError:  # tests import this folder as top-level modules
    import freq

PATH = pathlib.Path(__file__).parent / "data" / "english.db"
_db = None


def _conn(path=None):
    global _db
    if path:
        return sqlite3.connect(path)  # tests only, not cached
    if _db is None:
        _db = sqlite3.connect(f"file:{PATH}?mode=ro", uri=True, check_same_thread=False)
    return _db


def available(path=None):
    return pathlib.Path(path or PATH).is_file()


def _rows(db, lw, typed=""):
    """The spelling as typed first (I, not i), then lower case (the at a sentence start)."""
    return db.execute("select word, ipa, meaning from e where lw = ? order by word != ?, word != lower(word)", (lw, typed)).fetchall()


def lookup(text, path=None, limit=3):
    """Hits shaped like wiktionary.lookup's: the word as tapped first (went: goの過去), then its dictionary form (go)."""
    w = re.sub(r"^[^\w]+|[^\w]+$", "", text.strip().replace("’", "'"))
    if not w:
        return []
    db = _conn(path)
    lw = w.lower()
    if lw.endswith("'s"):
        lw = lw[:-2]
    words = [lw]
    lemma = db.execute("select lemma from f where form = ?", (lw,)).fetchone()
    if lemma and lemma[0] != lw:
        words.append(lemma[0])
    out = []
    for key in words:
        for word, ipa, meaning in _rows(db, key, w)[:1]:
            senses = meaning.split(" / ")
            out.append({"word": word, "reading": "", "meaning": " / ".join(senses[:limit]), "lang": "English",
                        "ipa": ipa and f"[{ipa}]", **tag(key, db, words[-1])})
    return out


def tag(word, db=None, lemma=None):
    """A form goes by its dictionary form's rank: went and studied are as common as go and study."""
    q = lambda w: (db or _conn()).execute("select rank from r where lw = ?", (w.lower(),)).fetchone()
    r = (lemma and q(lemma)) or q(word)
    r = r and r[0]
    return {"freq": r, "band": freq.band(r)}
