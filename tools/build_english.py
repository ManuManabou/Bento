"""Build helper/data/english.db: English words with Japanese meanings, for English decks.

Downloads (put them in one folder, then pass it):
  EJDict (CC0)  https://github.com/kujirahand/EJDict  src/a.txt .. z.txt  -> <folder>/ejdict/
  ECDICT (MIT)  https://github.com/skywind3000/ECDICT  ecdict.csv         -> <folder>/ecdict.csv

  python tools/build_english.py <folder>

Tables: e(lw, word, ipa, meaning) one row per EJDict headword, lw = lower case;
f(form, lemma) went -> go, from ECDICT's exchange column; r(lw, rank) from ECDICT's frq (else bnc).
"""
import csv
import os
import re
import sqlite3
import sys

OUT = os.path.join(os.path.dirname(__file__), "..", "helper", "data", "english.db")
VERSION = 1


def ejdict_rows(folder):
    for name in sorted(os.listdir(folder)):
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            for line in f:
                head, _, meaning = line.rstrip("\n").partition("\t")
                if not meaning:
                    continue
                ipa = re.search(r"【([^】]*)】", meaning)
                ipa = ipa.group(1).split("|")[0].strip() if ipa else ""
                meaning = re.sub(r"【[^】]*】", "", meaning).replace("『", "").replace("』", "")
                meaning = re.sub(r"《[^》]{4,}》", "", meaning)  # usage notes (《方向・場所を表す副詞[句]を伴って》) crowd a pop-up; 《自》《名》 stay
                meaning = " / ".join(s.strip() for s in meaning.split(" / ") if s.strip())
                for word in head.split(","):  # "colour, color\tmeaning": both spellings share it
                    if word.strip():
                        yield word.strip(), ipa, meaning


def ecdict_rows(path):
    csv.field_size_limit(10_000_000)
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            yield row["word"], row.get("exchange") or "", int(row.get("frq") or 0), int(row.get("bnc") or 0)


def forms(word, exchange):
    """(form, lemma) pairs from one ECDICT row. went's row says 0:go; go's says p:went/d:gone/..."""
    bits = dict(b.split(":", 1) for b in exchange.split("/") if ":" in b)
    if bits.get("0") and bits["0"] != word:
        yield word, bits["0"]
    for k in "pdi3srt":
        if bits.get(k) and bits[k] != word:
            yield bits[k], word


def build(folder, out=OUT):
    if os.path.exists(out):
        os.remove(out)
    db = sqlite3.connect(out)
    db.executescript("create table e(lw text, word text, ipa text, meaning text);"
                     "create table f(form text primary key, lemma text) without rowid;"
                     "create table r(lw text primary key, rank integer) without rowid;")
    db.executemany("insert into e values (?,?,?,?)", ((w.lower(), w, ipa, m) for w, ipa, m in ejdict_rows(os.path.join(folder, "ejdict"))))
    known = {w for (w,) in db.execute("select distinct lw from e")}
    pairs, ranks = {}, {}
    for word, exchange, frq, bnc in ecdict_rows(os.path.join(folder, "ecdict.csv")):
        lw = word.lower()
        if frq or bnc:
            ranks.setdefault(lw, frq or bnc)
        for form, lemma in forms(lw, exchange.lower()):
            if lemma in known:  # only lemmas EJDict can explain
                pairs.setdefault(form, lemma)
    db.executemany("insert into f values (?,?)", pairs.items())
    db.executemany("insert into r values (?,?)", ((w, n) for w, n in ranks.items() if w in known or w in pairs))
    db.execute("create index e_lw on e(lw)")
    db.execute(f"pragma user_version = {VERSION}")
    db.commit()
    db.execute("vacuum")
    db.close()
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = build(sys.argv[1])
    print(path, os.path.getsize(path) // 1024, "KB")
