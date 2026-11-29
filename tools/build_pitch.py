# Source: https://raw.githubusercontent.com/mifunetoshiro/kanjium/master/data/source_files/raw/accents.txt (Kanjium, CC BY-SA 4.0, credit in helper/data/PITCH_CREDIT.txt)
# Run after build_jmdict.py: python -X utf8 -I tools/build_pitch.py <accents.txt> helper/data/jmdict.db
"""Kanjium accents (word, reading or blank for kana words, "2" or "0,2") -> table p in jmdict.db, first accent only."""
import sqlite3, sys


def build(src, dst):
    rows = []
    with open(src, encoding="utf-8") as f:
        for line in f:
            w, r, a = (line.rstrip("\n").split("\t") + ["", ""])[:3]
            n = a.split(",")[0].strip()
            if w and n.isdigit():
                rows.append((w, r or w, int(n)))
    db = sqlite3.connect(dst)
    # keyed on (word, reading) with no separate index; words the dictionary doesn't have are left out
    db.executescript("drop table if exists p; create table p (w text, r text, a int, primary key (w, r)) without rowid;")
    have = {k for (k,) in db.execute("select key from k")} if db.execute(
        "select 1 from sqlite_master where name = 'k'").fetchone() else None
    db.executemany("insert or ignore into p values (?, ?, ?)", [x for x in rows if have is None or x[0] in have])
    db.commit()
    db.execute("vacuum")
    n = db.execute("select count(*) from p").fetchone()[0]
    db.close()
    return n


if __name__ == "__main__":
    print(build(sys.argv[1], sys.argv[2]), "pitch rows")
