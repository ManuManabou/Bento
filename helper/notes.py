"""Edit note fields: add a word row to Back, bold a word in Front. No Anki imports, so it's testable."""
import re

BR = re.compile(r"<br\s*/?>", re.I)
TAG = re.compile(r"(<[^>]+>)")
# Same shape as LINE in the card template (back.html): "word (reading) = meaning"
ROW = re.compile(r"^(\S+?)\s*[=＝]?\s*[（(]\s*([ぁ-んァ-ヶー・ ]+?)\s*[）)]\s*[=＝:：]?\s*(.*)$")
# No reading (Wiktionary) or kana-only word: "word = meaning". Spaces round "=" so notes like "英語：…" don't count.
PLAIN = re.compile(r"^([^\s=＝()（）]+)\s+[=＝]()\s+(.+)$")
# Romanised reading (Chinese pinyin, Korean, Russian): "你好 (nǐ hǎo) = hello". Needs the "=" so "Note (see above)" isn't one.
ROMAN = re.compile(r"^(\S+?)\s*[（(]\s*([^()（）]+?)\s*[）)]\s*[=＝]\s*(.+)$")
MEDIA = re.compile(r"<(img|audio|video|svg)|<a\s[^>]*href|\[sound:", re.I)


def _text(line):
    return TAG.sub("", line).replace("&nbsp;", " ").strip()


BOLD = re.compile(r"<(b|strong)\b", re.I)
SOUND = re.compile(r"\[sound:[^\]]*\]")


def fields(note):
    """(sentence field, meaning field) names, or None. Front/Back first; else the field with a bold word, and the
    next field with text in it (meaning is None when there isn't one). note: anything with keys() and [name]."""
    names = list(note.keys())
    if "Front" in names and "Back" in names:
        return "Front", "Back"
    i = next((i for i, k in enumerate(names) if BOLD.search(note[k] or "")), None)
    if i is None:
        return None
    rest = [k for k in names[i + 1:] + names[:i] if _text(SOUND.sub("", note[k] or ""))]
    return names[i], rest[0] if rest else None


def texts(note):
    """(sentence, meaning) text for fields(), or None."""
    f = fields(note)
    return f and (note[f[0]], note[f[1]] if f[1] else "")


def _row(line):
    if MEDIA.search(line):
        return None
    t = _text(line)
    return ROW.match(t) or PLAIN.match(t) or ROMAN.match(t)


def row(word: str, reading: str, meaning: str) -> str:
    return f"{word} ({reading}) = {meaning}" if reading and reading != word else f"{word} = {meaning}"


# ponytail: lines inside <div>s aren't seen as rows; the new row then goes on top. Handle divs if a card needs it.
def add_row(back: str, word: str, reading: str, meaning: str, front: str = "", surface: str = "") -> str:
    """The new row goes after the last row, or, with the sentence given, in sentence order: above the first
    row whose word comes later in the sentence than the tapped one."""
    new = row(word, reading, meaning)
    lines = BR.split(back) if back else []
    first = next((i for i, l in enumerate(lines) if _row(l)), None)
    if first is None:
        return "<br>".join([new] + lines)
    plain = _text(SOUND.sub("", BR.sub(" ", front or "")))
    here = plain.find(surface) if surface else -1
    last, j, starts = first, first, []
    while j < len(lines) and _row(lines[j]):
        starts.append(j)
        last = j
        if not _row(lines[j]).group(3):  # meaning sits on a later line ("英語：…")
            k = j + 1
            while k < len(lines) and not _text(lines[k]) and not MEDIA.search(lines[k]):
                k += 1
            if k < len(lines) and _text(lines[k]) and not MEDIA.search(lines[k]) and not _row(lines[k]):
                last = k
        j = last + 1
    if here >= 0:
        for st in starts:
            w = _row(lines[st]).group(1)
            at = plain.find(w)
            if at < 0 and re.sub(r"[ぁ-ゖ]+$", "", w):  # 降りる for 降りろう: the same kanji start
                at = plain.find(re.sub(r"[ぁ-ゖ]+$", "", w))
            if at > here:
                return "<br>".join(lines[:st] + [new] + lines[st:])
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


# --- Bento card look for any note type ---
PIC = re.compile(r"<img\b", re.I)


def keeps_look(name):
    """Only the Bento note type (starter.NAME) draws itself. Note types holding an old copy of its template
    get the add-on's current look, so every card's word rows look the same."""
    return name == "Bento"

LANG_TAG = {"Japanese": "ja", "Chinese": "zh", "Korean": "ko"}


def draw(note, back, buttons="", lang=""):
    """The Bento card (same classes as the Bento note type) from any note type: the sentence field, then on the back
    the meaning field and pictures from other fields. buttons: Anki's rendered play buttons. None: no sentence field.
    lang: the deck's language; marked on the sentence so Japanese wraps at phrases and gets Japanese glyphs."""
    f = fields(note)
    if not f:
        return None
    sent = SOUND.sub("", note[f[0]] or "")
    tag = LANG_TAG.get(lang)
    jp = f'<div class="japanese" lang="{tag}">' if tag else '<div class="japanese">'
    if not back:
        return f'<div class="e4 front">{jp}<span class="sent">{sent}</span>{buttons}</div></div>'
    extra = [SOUND.sub("", note[f[1]] or "")] if f[1] else []
    extra += [note[k] for k in note.keys() if k not in f and PIC.search(note[k] or "")]
    extra = "<br>".join(e for e in extra if _text(e) or PIC.search(e))
    return (f'<div class="e4 back">{jp}<span class="sent">{sent}</span></div>'
            f'<table class="rows"></table><div class="extra">{buttons}{"<br>" if buttons and extra else ""}{extra}</div></div>')
