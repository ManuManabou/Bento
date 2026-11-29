"""Edit note fields: add a word row to Back, bold a word in Front. No Anki imports, so it's testable."""
import re

BR = re.compile(r"<br\s*/?>", re.I)
TAG = re.compile(r"(<[^>]+>)")
# Same shape as LINE in the card template (back.html): "word (reading) = meaning"
ROW = re.compile(r"^(\S+?)\s*[=＝]?\s*[（(]\s*([ぁ-んァ-ヶー・ ]+?)\s*[）)]\s*[=＝:：]?\s*(.*)$")
# No reading (Wiktionary) or kana-only word: "word = meaning". Spaces round "=" so notes like "英語：…" don't count.
PLAIN = re.compile(r"^([^\s=＝()（）]+)\s+[=＝]()\s+(.+)$")
MEDIA = re.compile(r"<(img|audio|video|svg)|<a\s[^>]*href|\[sound:", re.I)


def _text(line):
    return TAG.sub("", line).replace("&nbsp;", " ").strip()


def _row(line):
    if MEDIA.search(line):
        return None
    t = _text(line)
    return ROW.match(t) or PLAIN.match(t)


def row(word: str, reading: str, meaning: str) -> str:
    return f"{word} ({reading}) = {meaning}" if reading and reading != word else f"{word} = {meaning}"


# ponytail: lines inside <div>s aren't seen as rows; the new row then goes on top. Handle divs if a card needs it.
def add_row(back: str, word: str, reading: str, meaning: str) -> str:
    new = row(word, reading, meaning)
    lines = BR.split(back) if back else []
    first = next((i for i, l in enumerate(lines) if _row(l)), None)
    if first is None:
        return "<br>".join([new] + lines)
    last, j = first, first
    while j < len(lines) and _row(lines[j]):
        last = j
        if not _row(lines[j]).group(3):  # meaning sits on a later line ("英語：…")
            k = j + 1
            while k < len(lines) and not _text(lines[k]) and not MEDIA.search(lines[k]):
                k += 1
            if k < len(lines) and _text(lines[k]) and not MEDIA.search(lines[k]) and not _row(lines[k]):
                last = k
        j = last + 1
    return "<br>".join(lines[: last + 1] + [new] + lines[last + 1 :])


def has_row(back: str, word: str) -> bool:
    return any((m := _row(l)) and m.group(1) == word for l in BR.split(back or ""))


def bold_word(front: str, surface: str) -> str:
    parts, in_b = TAG.split(front), 0
    for i, p in enumerate(parts):
        if p.startswith("<"):
            t = p.lower()
            in_b += 1 if re.match(r"<(b|strong)\b", t) else -1 if re.match(r"</(b|strong)\b", t) else 0
        elif not in_b and surface in p:
            parts[i] = p.replace(surface, f"<b>{surface}</b>", 1)
            return "".join(parts)
    return front


# --- New card (feature 2) ---
def new_note_fields(front: str, back: str, surface: str, word: str, reading: str, meaning: str):
    """Front/Back for a fresh note mined from this one: one bold word, one row, same media layout."""
    return _fresh(front, back, surface, row(word, reading, meaning))


def gram_note_fields(front: str, back: str, match: str, label: str, meaning: str):
    """Same, for a grammar point: the matched text in bold, "～せいで ＝ because of" on the back."""
    return _fresh(front, back, match, f"{label} ＝ {meaning}")


def _fresh(front, back, surface, new):
    front = bold_word(re.sub(r"</?(b|strong)(?=[\s>])[^>]*>", "", front, flags=re.I), surface)
    lines = BR.split(back or "")
    first = next((i for i, l in enumerate(lines) if MEDIA.search(l)), None)
    if first is None:
        return front, new
    return front, "<br>".join([new, ""] + lines[first:])
