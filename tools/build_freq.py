# Source: Jiten's global frequency list (CSV), https://jiten.moe/frequency-dictionaries, CC BY-SA 4.0
# Run: python -X utf8 -I tools/build_freq.py <frequency_list_global.csv> helper/data/freq_ja.txt
# Chinese: python -X utf8 tools/build_freq.py --wordfreq zh freq_zh.txt (needs pip install wordfreq; data CC BY-SA 4.0),
# the list tools/build_cedict.py ranks cedict.db by
"""Jiten csv (Word, Form, Rank) -> one word per line, most common first, top 50k.
Form is how the word was written (言う -> いう), so both go in at the word's rank: a kana-written word is found either way."""
import csv, os, sys

src, dst = sys.argv[1], sys.argv[2]
if src == "--wordfreq":  # wordfreq's top 50k for a language, most common first
    import wordfreq
    lang, dst = sys.argv[2], sys.argv[3]
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(wordfreq.top_n_list(lang, 50000)) + "\n")
    sys.exit()
rows = []
with open(src, encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        if r["Rank"].strip().isdigit():
            rows.append((int(r["Rank"]), r["Word"].strip(), r["Form"].strip()))
rows.sort()
seen, out = set(), []
for _, *terms in rows:
    for t in terms:
        if t and t not in seen and len(out) < 50000:
            seen.add(t)
            out.append(t)
os.makedirs(os.path.dirname(dst), exist_ok=True)
with open(dst, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(out) + "\n")
print(len(rows), "rows ->", len(out), "words")
