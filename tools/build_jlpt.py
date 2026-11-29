# Source: https://github.com/elzup/jlpt-word-list (MIT), src/n5.csv … src/n1.csv, from Jonathan Waller's tanos.co.uk lists (CC BY)
# Run: python -X utf8 -I tools/build_jlpt.py <folder with n5.csv … n1.csv> helper/data/jlpt.tsv
"""JLPT vocab CSVs -> "level<TAB>form;form" per word, N5 first. Affixes (～円) and notes in brackets are dropped."""
import csv, os, re, sys

src, dst = sys.argv[1], sys.argv[2]
out, seen = [], set()
for n in "54321":
    with open(os.path.join(src, f"n{n}.csv"), encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            expr = r["expression"]
            if "～" in expr or "~" in expr:
                continue  # a prefix or suffix, not a word you'd know on its own
            forms = [w.strip() for w in re.sub(r"\s*\(.*?\)", "", expr).split(";") if w.strip()]
            key = ";".join(forms)
            if forms and key not in seen:  # a few words sit in two levels; keep the easier one
                seen.add(key)
                out.append(f"N{n}\t{key}")
os.makedirs(os.path.dirname(dst), exist_ok=True)
with open(dst, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(out) + "\n")
print(len(out), "words")
