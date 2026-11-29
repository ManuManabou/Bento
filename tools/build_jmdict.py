# Source: https://www.edrdg.org/pub/Nihongo/JMdict_e.gz (EDRDG, CC BY-SA 4.0, credit in helper/data/JMDICT_CREDIT.txt)
# Run: python -X utf8 -I tools/build_jmdict.py <JMdict_e.gz> helper/data/jmdict.db
"""JMdict XML -> small sqlite: every written form and reading is a key, first sense only (like the Jisho popup)."""
import gzip, os, sqlite3, sys
import xml.etree.ElementTree as ET

COMMON = {"news1", "ichi1", "spec1", "spec2", "gai1"}


def rank(pri):
    """0 = common (the ★ words on Jisho), 1 = some frequency tag, 2 = none."""
    pri = set(pri)
    return 0 if pri & COMMON else 1 if pri else 2


def rows(e):
    """(entry row, key rows) for one <entry>, or None when it has no English gloss."""
    s = e.find("sense")
    glosses = [g.text for g in s.findall("gloss")][:3]
    if not glosses:
        return None
    seq = int(e.findtext("ent_seq"))
    ks = [(k.findtext("keb"), rank(p.text for p in k.findall("ke_pri"))) for k in e.findall("k_ele")]
    rs = [(r.findtext("reb"), rank(p.text for p in r.findall("re_pri")), [x.text for x in r.findall("re_restr")])
          for r in e.findall("r_ele")]
    kana_only = not ks or any("usually written using kana" in (m.text or "") for m in s.findall("misc"))
    prt = any(p.text == "particle" for p in s.findall("pos"))
    out = []
    for k, r in ks:
        reading = next((x for x, _, only in rs if not only or k in only), rs[0][0])
        out.append((k, r, seq, None, reading))
    for x, r, only in rs:
        # Reading typed in kana: show the kanji form unless the word is usually kana (する, not 為る)
        word = None if kana_only else next((k for k, _ in ks if not only or k in only), None)
        # ponytail: rare kanji words aren't found by their kana spelling (saves ~6 MB). Keep them if misses show up.
        if word is None or r < 2:
            out.append((x, r, seq, word, None))
    return (seq, "; ".join(glosses), prt), out


def build(src, dst):
    if os.path.exists(dst):
        os.remove(dst)
    db = sqlite3.connect(dst)
    # e: one row per entry. k: lookup key -> entry; word/reading are null when they equal the key
    db.executescript("create table e (id integer primary key, meaning text, prt integer);"
                     "create table k (key text, rank integer, id integer, word text, reading text,"
                     " primary key (key, rank, id)) without rowid;")
    n = 0
    for _, e in ET.iterparse(gzip.open(src)):
        if e.tag != "entry":
            continue
        got = rows(e)
        e.clear()
        if got:
            db.execute("insert into e values (?,?,?)", got[0])
            db.executemany("insert or ignore into k values (?,?,?,?,?)", got[1])
            n += 1
    db.commit()
    db.execute("vacuum")
    db.close()
    return n


if __name__ == "__main__":
    print(build(sys.argv[1], sys.argv[2]), "entries ->", os.path.getsize(sys.argv[2]) // 1024, "KB")
