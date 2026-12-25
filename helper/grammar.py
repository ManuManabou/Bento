"""Grammar points: load the list, spot them in a sentence, guess which levels are known. Pure, no Anki imports."""
import os
import re

HERE = os.path.dirname(__file__)
DATA = os.path.join(HERE, "data", "grammar.tsv")
KEY = "bentoKnownGrammar:"  # + label: "I know this" on a grammar point, in the collection (see known.KEY)
USER = os.path.join(HERE, "user_files", "grammar.txt")  # where they lived before: the first profile to open takes it (known._file_words)


_loaded = {}  # path -> (file time, points): 710 regexes take ~0.1 s to build, and every Show Answer asked for them


def load(path=DATA) -> list:
    """The grammar points, read once per file version. Shared: callers read it, never change it."""
    try:
        at = os.path.getmtime(path)
    except OSError:  # missing list (a broken install): no grammar, rather than a dead deck page
        return []
    hit = _loaded.get(path)
    if not hit or hit[0] != at:
        hit = _loaded[path] = (at, _read(path))
    return hit[1]


def _read(path) -> list:
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            level, label, meaning, rx = line.rstrip("\n").split("\t")
            out.append({"level": level, "label": label, "meaning": meaning, "rx": rx, "re": re.compile(rx)})
    return out


# ponytail: regex on plain text, so some false hits (e.g. ている on 捨てる-type verbs). "I know this" clears a wrong one.
def found(text: str, points) -> set:
    return {p["label"] for p in points if p["re"].search(text)}


# C: if you've met most of a level's points on mature cards, the rest of that level counts as known too.
def known_labels(seen, user, points, pct=0.6) -> set:
    have = set(seen) | set(user)
    known = set(have)
    for lv in {p["level"] for p in points}:
        labels = {p["label"] for p in points if p["level"] == lv}
        if len(labels & have) >= pct * len(labels):
            known |= labels
    return known
