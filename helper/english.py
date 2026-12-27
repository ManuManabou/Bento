"""English words with Japanese meanings, offline, from data/english.db (tools/build_english.py: EJDict + ECDICT)."""
import pathlib
import re
import sqlite3

try:
    from . import dicts, freq, reading
except ImportError:  # tests import this folder as top-level modules
    import dicts, freq, reading

PATH = dicts.path("english.db")  # downloaded for English decks (dicts.py)
_db = None


def _conn(path=None):
    global _db
    if path:
        return sqlite3.connect(path)  # tests only, not cached
    if _db is None:  # copied into memory and the file closed (reading._db): an open file blocks an update on Windows
        _db = reading._db(str(PATH))
    return _db


def available(path=None):
    return pathlib.Path(path or PATH).is_file()


def _rows(db, lw, typed=""):
    """The spelling as typed first (I, not i), then lower case (the at a sentence start)."""
    return db.execute("select word, ipa, meaning from e where lw = ? order by word != ?, word != lower(word)", (lw, typed)).fetchall()


def lookup(text, path=None, limit=3):
    """Hits shaped like wiktionary.lookup's. The dictionary form first when it's the more common word (went: go, then
    went's own goの過去), else the word as tapped (better: いっそうよい, then good)."""
    w = re.sub(r"^[^\w]+|[^\w]+$", "", text.strip().replace("’", "'"))
    if not w:
        return []
    db = _conn(path)
    lw = w.lower()
    if lw.endswith("'s"):
        lw = lw[:-2]
    lemma = db.execute("select lemma from f where form = ?", (lw,)).fetchone()
    lemma = lemma[0] if lemma and lemma[0] != lw else None
    rank = lambda x: (db.execute("select rank from r where lw = ?", (x,)).fetchone() or (10 ** 9,))[0]
    words = [lemma, lw] if lemma and rank(lemma) <= rank(lw) else [lw, lemma] if lemma else [lw]
    out = []
    for key in words:
        for word, ipa, meaning in _rows(db, key, w)[:1]:
            out.append({"word": word, "reading": "", "meaning": short(meaning, limit), "lang": "English",
                        "ipa": ipa and f"[{ipa}]", **tag(key, db, lemma)})
    return out


def short(meaning, senses=3, per=2):
    """EJDict's full entry as a pop-up line, plain like JMdict's: 《自》行く,動く;(目的地に…)進む / … -> 行く、動く；立ち去る、出かける.
    Tags and asides go, each sense keeps its first two words, a word said twice shows once."""
    seen, out = set(), []
    for sense in meaning.split(" / "):
        sense = re.sub(r"《[^》]*》|〈[^〉]*〉|\([^)]*\)|（[^）]*）|\[[^\]]*\]", "", sense)
        words = [w.strip(" …") for w in re.split(r"[,;、；]", sense)]
        words = [w for w in words if w and w not in seen][:per]
        seen.update(words)
        if words:
            out.append("、".join(words))
        if len(out) == senses:
            break
    return "；".join(out)


def tag(word, db=None, lemma=None):
    """A form goes by its dictionary form's rank: went and studied are as common as go and study."""
    q = lambda w: (db or _conn()).execute("select rank from r where lw = ?", (w.lower(),)).fetchone()
    r = (lemma and q(lemma)) or q(word)
    r = r and r[0]
    return {"freq": r, "band": freq.band(r)}
