"""Offline Japanese lookup in addon/data/jmdict.db (built by tools/build_jmdict.py). Results: [{word, reading, meaning, particle?, pitch?}]."""
import os, pathlib, sqlite3

PATH = os.path.join(os.path.dirname(__file__), "data", "jmdict.db")
SQL = ("select coalesce(k.word, k.key), coalesce(k.reading, k.key), e.meaning, e.prt from k join e on e.id = k.id"
       " where k.key = ? order by k.rank, k.id limit ?")


def _get(db, key, limit=3):
    out = []
    for word, reading, meaning, prt in db.execute(SQL, (key, limit)):
        out.append({"word": word, "reading": reading, "meaning": meaning})
        if prt:
            out[-1]["particle"] = True
        try:  # pitch accent (Kanjium, tools/build_pitch.py): the mora the pitch drops after, 0 = no drop
            a = db.execute("select a from p where w = ? and r = ? limit 1", (word, reading)).fetchone()
        except sqlite3.Error:  # no pitch table: the lookup still works
            a = None
        if a:
            out[-1]["pitch"] = a[0]
    return out


def lookup(text: str, tail: str = "", bases=(), path=None) -> list:
    """Exact matches only: the page's dictionary forms first, then the longest start of text + tail
    (映画 + を見 finds 映画). [] when nothing matches or the file is missing."""
    try:
        db = sqlite3.connect(pathlib.Path(path or PATH).as_uri() + "?mode=ro", uri=True)  # ro: missing stays missing
    except sqlite3.Error:
        return []
    try:
        for b in bases:
            hits = _get(db, b)
            if hits:
                return hits
        # JMdict lists a する verb under its noun: 麻痺してる is 麻痺. Not when the text is itself a word (残す), nor onto one kanji (少しず).
        if not _get(db, text):
            for b in bases:
                hits = b.endswith("する") and len(b) > 3 and _get(db, b[:-2])
                if hits:
                    return hits
        q = text + tail[:4]
        for n in range(len(q), max(len(text) - 3, 0), -1):
            hits = _get(db, q[:n])
            if hits:
                return hits
        return []
    except sqlite3.Error:
        return []
    finally:
        db.close()
