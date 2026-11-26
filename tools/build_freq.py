# Source: https://raw.githubusercontent.com/Kuuuube/yomitan-dictionaries/main/data/jpdb_v2.2_freq_list_2024-10-13.csv
# Run: python -X utf8 -I tools/build_freq.py <jpdb.csv> helper/data/freq_ja.txt
"""JPDB tsv (term, reading, frequency, kana_frequency) -> one word per line, most common first, top 50k."""
import csv, os, sys

src, dst = sys.argv[1], sys.argv[2]
rows = []
with open(src, encoding="utf-8", newline="") as f:
    for r in csv.DictReader(f, delimiter="\t"):
        # kana_frequency: rank when usually written in kana (呉れる -> くれる), so take the better of the two
        n = [int(x) for x in (r["frequency"], r["kana_frequency"] or "") if x.strip().isdigit()]
        if n and r["term"].strip():
            rows.append((min(n), r["term"].strip()))
rows.sort()
seen, out = set(), []
for _, term in rows:
    if term not in seen:
        seen.add(term)
        out.append(term)
    if len(out) == 50000:
        break
os.makedirs(os.path.dirname(dst), exist_ok=True)
with open(dst, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(out) + "\n")
print(len(rows), "rows ->", len(out), "words")
