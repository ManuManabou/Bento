"""NIKL's Korean learner word list (국립국어원 한국어 학습용 어휘 목록, korean.go.kr, KOGL Type 1: reuse with credit)
-> helper/data/ko_levels.tsv, the shape of jlpt.tsv: "level<TAB>word" a line, Beginner (A) to Advanced (C).
Homograph numbers go (가다01 is 가다); a word listed twice keeps its easier grade.
Run: python -X utf8 -I tools/build_nikl.py <한국어 학습용 어휘 목록.txt> helper/data/ko_levels.tsv"""
import re, sys

LEVEL = {"A": "Beginner", "B": "Intermediate", "C": "Advanced"}


def build(src, dst):
    with open(src, "rb") as f:
        lines = f.read().decode("cp949").splitlines()[1:]  # the file is in the Korean Windows code page
    best = {}
    for line in lines:
        cols = line.split("\t")
        if len(cols) >= 5 and cols[4].strip() in LEVEL:
            word = re.sub(r"\d+$", "", cols[1].strip())
            if word:
                best[word] = min(best.get(word, "C"), cols[4].strip())
    rows = sorted((g, w) for w, g in best.items())
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(f"{LEVEL[g]}\t{w}\n" for g, w in rows)
    return len(rows)


if __name__ == "__main__":
    print(build(sys.argv[1], sys.argv[2]), "words")
