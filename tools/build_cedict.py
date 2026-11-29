"""CC-CEDICT (cedict_1_0_ts_utf-8_mdbg.txt.gz from mdbg.net) -> helper/data/cedict.db: word -> numbered pinyin, for readings only.
Run: python -I tools/build_cedict.py <path to the .gz> [out.db]"""
import collections, gzip, os, re, sqlite3, sys

LINE = re.compile(r"^(\S+) (\S+) \[([^\]]+)\]")
HAN = re.compile(r"^[㐀-鿿豈-﫿]+$")
# ponytail: a single character's most common reading is a guess (see below); these particles would guess wrong
OVERRIDE = {"的": "de5", "了": "le5", "着": "zhe5", "著": "zhe5", "么": "me5", "麼": "me5", "得": "de5",
            "还": "hai2", "還": "hai2", "都": "dou1"}


def build(src, out):
    words, chars, used = {}, collections.defaultdict(list), collections.Counter()
    with gzip.open(src, "rt", encoding="utf-8") as f:
        for line in f:
            m = LINE.match(line)
            if not m:
                continue
            trad, simp, py = m.groups()
            syl = py.split()
            for w in dict.fromkeys((simp, trad)):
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
    if os.path.exists(out):
        os.remove(out)
    db = sqlite3.connect(out)
    db.execute("create table p (w text primary key, p text) without rowid")
    db.executemany("insert into p values (?, ?)", sorted(rows.items()))
    db.commit()
    db.execute("vacuum")
    db.close()
    return len(rows)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "..", "helper", "data", "cedict.db")
    print(build(sys.argv[1], out), "words")
