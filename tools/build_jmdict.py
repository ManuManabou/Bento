# Source: https://www.edrdg.org/pub/Nihongo/JMdict_e.gz (EDRDG, CC BY-SA 4.0, credit in helper/data/JMDICT_CREDIT.txt)
# Run: python -X utf8 -I tools/build_jmdict.py <JMdict_e.gz> helper/data/jmdict.db
"""JMdict XML -> small sqlite: every written form and reading is a key, first sense only (like the Jisho popup)."""
import gzip, os, sqlite3, sys
import xml.etree.ElementTree as ET

COMMON = {"news1", "ichi1", "spec1", "spec2", "gai1"}
RARE = 8  # k.rank of an untagged kanji word typed in kana (2 * 3 + 2): kept only where its spelling is free


def rank(pri):
    """0 = common (the ★ words on Jisho), 1 = some frequency tag, 2 = none. Stored times 3, plus a step within it
    (see rows), so k.rank sorts 本 as ほん before もと. freq.py reads the tier back as rank // 3."""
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
    # usually kana, and sound words (ばらばら, not 薔薇薔薇), show their kana (first sense only: 何 is usually kana in
    # a later one)
    kana_only = not ks or any("usually written using kana" in (m.text or "") or "onomatopoeic" in (m.text or "")
                              for m in s.findall("misc"))
    # prt: bit 1 a particle, bit 2 a verb or -い adjective (helper/jmdict.py _inflects: よい is 良い, never よう)
    pos = [p.text or "" for p in e.iter("pos")]
    # not "transitive verb" alone: JMdict puts it on する nouns (説明) too
    verb = [t for t in pos if ("verb" in t and "adverb" not in t and "noun" not in t
                               and t not in ("transitive verb", "intransitive verb")) or t.startswith("adjective (keiyoushi)")]
    infl = bool(verb)
    # bit 8: only an auxiliary (よう "let's", ございます): sorted after real verbs, so よい is 良い before よう
    aux = infl and all("auxiliary" in t for t in verb)
    # bit 4: a suffix or counter in its first sense (上 じょう, 時 じ, 中 ちゅう), read so after a noun or a number
    suf = any("suffix" in (p.text or "") or "counter" in (p.text or "") for p in s.findall("pos"))
    prt = any(p.text == "particle" for p in s.findall("pos")) + 2 * infl + 4 * suf + 8 * aux
    # a first sense that is only a suffix, prefix or counter (人 じん, 前 ぜん, 人 にん) sorts after the plain word
    affix = all(any(x in (p.text or "") for x in ("suffix", "prefix", "counter")) for p in s.findall("pos")) \
        and bool(s.findall("pos"))
    out = []
    for i, (k, r) in enumerate(ks):
        reading = next((x for x, _, only in rs if not only or k in only), rs[0][0])
        # a second spelling (本 in 元・本, read もと) sorts after the word it is the first spelling of (本 ほん)
        out.append((k, r * 3 + min(1, (i > 0) + affix), seq, None, reading))
    for x, r, only in rs:
        # Reading typed in kana: show the kanji form unless the word is usually kana (する, not 為る)
        word = None if kana_only else next((k for k, _ in ks if not only or k in only), None)
        # every kana spelling is a key: このたび, やんわり and なげうつ have no frequency tag
        # an untagged kanji word typed in kana (このたび) goes after the kana words with that spelling (いかん)
        out.append((x, r * 3 + affix + (2 if word and r == 2 else 0), seq, word, None))
    return (seq, "; ".join(glosses), prt), out


def build(src, dst):
    if os.path.exists(dst):
        os.remove(dst)
    db = sqlite3.connect(dst)
    # e: one row per entry. k: lookup key -> entry; word/reading are null when they equal the key
    db.executescript("create table e (id integer primary key, meaning text, prt integer);"
                     "create table k (key text, rank integer, id integer, word text, reading text,"
                     " primary key (key, rank, id)) without rowid;")
    n, rare = 0, []
    for _, e in ET.iterparse(gzip.open(src)):
        if e.tag != "entry":
            continue
        got = rows(e)
        e.clear()
        if got:
            db.execute("insert into e values (?,?,?)", got[0])
            db.executemany("insert or ignore into k values (?,?,?,?,?)", [x for x in got[1] if x[1] < RARE])
            rare += [x for x in got[1] if x[1] >= RARE]
            n += 1
    # an untagged kanji word typed in kana (このたび, なげうつ) is a key only where no tagged word has that spelling:
    # です must not list 出洲, nor しかし 私窩子
    have = {k for (k,) in db.execute("select distinct key from k")}
    db.executemany("insert or ignore into k values (?,?,?,?,?)", [x for x in rare if x[0] not in have])
    db.execute("pragma user_version = 2")  # 2: e.prt carries the verb and suffix bits
    db.commit()
    db.execute("vacuum")
    db.close()
    return n


if __name__ == "__main__":
    print(build(sys.argv[1], sys.argv[2]), "entries ->", os.path.getsize(sys.argv[2]) // 1024, "KB")
