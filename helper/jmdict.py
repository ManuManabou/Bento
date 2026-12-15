"""Offline Japanese lookup in addon/data/jmdict.db (built by tools/build_jmdict.py). Results: [{word, reading, meaning, particle?, pitch?}]."""
import os, pathlib, re, sqlite3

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
            # いたずらに is also a word, but before した/して/せよ the に is grammar (いたずらにしたって): plain word first
            plain = hits and q[n - 1] == "に" and n > 2 and _get(db, q[:n - 1])
            if plain:
                return plain + hits if q[n:n + 1] in ("し", "せ", "す") else hits + plain
            if hits:
                return hits
        # last try, shorter still but keeping its kanji: 当たり前なんで is 当たり前, 邪魔なんだ is 邪魔
        head = len(re.match("[㐀-鿿々]*", text).group())
        # a lone kanji only before a particle: 男がいた is 男, but 見つかった is not 見
        for n in range(len(text) - 3, 0, -1) if head else ():
            if n < head or (n == 1 and text[1:2] not in "がをはにでともの"):
                break
            hits = _get(db, text[:n])
            if hits:
                return hits
        return []
    except sqlite3.Error:
        return []
    finally:
        db.close()


KANA = re.compile("[ぁ-ゖァ-ヺー]+")


def scan_lookup(scan, own, path=None, rank=None, past=0):
    """Read-ahead lookup, Yomitan style. scan: [[text, [dictionary forms]], ...] from lookup.js, every start of the
    sentence from the tapped word on, longest first. Returns (text, hits) for the longest one that is a word, or None.
    Per length: the word as written wins; else its dictionary forms (持ってる is 持つ) and matches on the reading,
    particles first (の is the particle, not 乗る), then the most common (rank: {word: rank}, freq.table()).
    A reading match never runs past the tapped kana word: in 堀さんが, さん is not 参賀 (さんが).
    past: only texts longer than this count (a scan from the start of a compound: 心|細かった must reach past 心)."""
    scan = [s for s in scan if isinstance(s, list) and len(s) == 2 and isinstance(s[0], str) and isinstance(s[1], list)]
    rank = rank or {}
    try:
        db = sqlite3.connect(pathlib.Path(path or PATH).as_uri() + "?mode=ro", uri=True)
    except sqlite3.Error:
        return None
    try:
        full = scan[0][0] if scan else ""
        # a tapped particle stays the particle: の in のこと doesn't read on into のこ(る)
        stop = own if KANA.fullmatch(full[:own]) and any(h.get("particle") for h in _get(db, full[:own], 10)) else 99
        for text, bases in scan[:16]:
            text = text[:16]
            if len(text) <= past:
                break
            hits = _get(db, text, 10)
            if len(text) > stop and not any(h["word"] == text for h in hits):  # のに, のです: whole words still go
                continue
            if any(h["word"] == text for h in hits):
                return text, sorted(hits, key=lambda h: h["word"] != text)[:4]
            if len(text) > own and KANA.fullmatch(text):
                hits = []
            seen, cands = set(), []
            # a dictionary form keeps its ending in the written word: ないんだ undone to ないぶ is not 内部
            forms = [h for b in bases[:8] if isinstance(b, str) and b for h in _get(db, b[:20]) if h["word"][-1:] == b[-1:]]
            for h in forms + hits:
                if (h["word"], h["reading"]) not in seen:
                    seen.add((h["word"], h["reading"]))
                    cands.append(h)
            if cands:
                cands.sort(key=lambda h: (not h.get("particle"), rank.get(h["word"], 10 ** 9)))
                # いたずらに is also a word, but before した/して/せよ the に is grammar: plain word first
                plain = text[-1:] == "に" and len(text) > 2 and full[len(text):len(text) + 1] in ("し", "せ", "す") \
                    and _get(db, text[:-1])
                return text, ((plain or []) + cands)[:4]
        return None
    except sqlite3.Error:
        return None
    finally:
        db.close()
