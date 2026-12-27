"""HSK 3.0 word lists (complete.json from https://github.com/drkameleon/complete-hsk-vocabulary, MIT) -> helper/data/hsk.tsv:
one word a line, "level<TAB>simplified;traditional", levels HSK 1 to HSK 6, then HSK 7-9 as one band, as HSK 3.0 shows them.
Run: python -X utf8 -I tools/build_hsk.py <complete.json> helper/data/hsk.tsv"""
import json, sys

NAME = {f"new-{n}": f"HSK {n}" for n in range(1, 7)} | {"new-7": "HSK 7-9"}


def build(src, dst):
    with open(src, encoding="utf-8") as f:
        entries = json.load(f)
    rows = []
    for k, e in enumerate(entries):
        levels = sorted(l for l in e["level"] if l in NAME)  # "new-*" is HSK 3.0 (2021); "old-*" and "newest-*" aren't
        if levels:
            forms = dict.fromkeys([e["simplified"]] + [f["traditional"] for f in e.get("forms", ())])
            rows.append((levels[0], k, ";".join(forms)))
    rows.sort()
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(f"{NAME[lv]}\t{forms}\n" for lv, _, forms in rows)
    return len(rows)


if __name__ == "__main__":
    print(build(sys.argv[1], sys.argv[2]), "words")
