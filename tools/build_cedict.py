"""CC-CEDICT (cedict_1_0_ts_utf-8_mdbg.txt.gz from mdbg.net) -> helper/data/cedict.db:
p: word -> numbered pinyin (readings) and frequency rank; m: every entry's two scripts, pinyin and English meanings (the popup, offline).
Run: python -I tools/build_cedict.py <path to the .gz> [out.db] [freq_zh.txt]  (freq_zh.txt: tools/build_freq.py --wordfreq zh)"""
import collections, gzip, os, re, sqlite3, sys

LINE = re.compile(r"^(\S+) (\S+) \[([^\]]+)\] /(.*)/\s*$")
HAN = re.compile(r"^[㐀-鿿豈-﫿]+$")
# ponytail: a single character's most common reading is a guess (see below); these particles would guess wrong
OVERRIDE = {"的": "de5", "了": "le5", "着": "zhe5", "著": "zhe5", "么": "me5", "麼": "me5", "得": "de5",
            "还": "hai2", "還": "hai2", "都": "dou1"}


def build(src, out, freq=None):
    words, chars, used = {}, collections.defaultdict(list), collections.Counter()
    means, twin = [], {}  # (simplified, traditional, pinyin, meanings); traditional -> simplified, for the rank
    with gzip.open(src, "rt", encoding="utf-8") as f:
        for line in f:
            m = LINE.match(line)
            if not m:
                continue
            trad, simp, py, senses = m.groups()
            syl = py.split()
            means.append((simp, len(means), trad if trad != simp else None, py, "; ".join(s for s in senses.split("/") if s)))
            for w in dict.fromkeys((simp, trad)):
                twin.setdefault(w, simp)
                if not HAN.match(w) or len(syl) != len(w):
                    continue
                low = py == py.lower()  # capitalised pinyin is a name (Zhang1), not the everyday word
                if len(w) == 1:
                    chars[w].append((low, py.lower()))
                elif w not in words or (low and not words[w][0]):
                    words[w] = (low, py.lower())
                if len(w) > 1:
                    for ch, s in zip(w, syl):
                        used[ch, s.lower()] += 1
    rows = {w: p for w, (_, p) in words.items()}
    for ch, opts in chars.items():  # the reading most used inside longer words; lowercase first
        rows[ch] = OVERRIDE.get(ch) or max(opts, key=lambda o: (o[0], used[ch, o[1]]))[1]
    rank = {}
    if freq:
        with open(freq, encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                rank.setdefault(line.strip(), i)
    if os.path.exists(out):
        os.remove(out)
    db = sqlite3.connect(out)
    db.execute("create table p (w text primary key, p text, r int) without rowid")
    db.executemany("insert into p values (?, ?, ?)", sorted((w, p, rank.get(w) or rank.get(twin.get(w))) for w, p in rows.items()))
    # one row per entry (each script would double the meanings, and the download): s simplified, t traditional (null:
    # the same), n file order (CC-CEDICT lists the main entry first). Kept in s order, so s needs no index of its own
    db.execute("create table m (s text, n int, t text, p text, m text, primary key (s, n)) without rowid")
    db.executemany("insert into m values (?, ?, ?, ?, ?)", means)
    db.execute("create index m_t on m (t) where t is not null")
    db.commit()
    db.execute("vacuum")
    db.close()
    return len(rows)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "..", "helper", "data", "cedict.db")
    print(build(sys.argv[1], out, sys.argv[3] if len(sys.argv) > 3 else None), "words")
