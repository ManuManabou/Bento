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

# Anki's own furigana filters: "日本[にほん]" as a reading over the word, only the reading, or only the word
FURI = re.compile(r" ?([^ >]+?)\[(.+?)\]")
SHOWN = {"furigana": r"<ruby><rb>\1</rb><rt>\2</rt></ruby>", "kana": r"\2", "kanji": r"\1"}
TAG_RE = re.compile(r"\{\{([^{}]*)\}\}")


def field_filters(template):
    """{field: "furigana" | "kana" | "kanji"} from a card template's {{furigana:Front}} tags (filters can chain)."""
    out = {}
    for m in TAG_RE.finditer(template or ""):
        *filters, name = m.group(1).split(":")
        for f in filters:
            if f.strip() in SHOWN:
                out[name.strip()] = f.strip()
    return out


def shown(text, how):
    """Field text as the user's template shows it: bracket readings become ruby, or just the reading or the word."""
    # Anki turns &nbsp; into a space first, or it would end up inside the word under the reading
    return FURI.sub(SHOWN[how], text.replace("&nbsp;", " ")) if how in SHOWN else text


SPECIAL = {"FrontSide", "Tags", "Type", "Deck", "Subdeck", "Card", "CardFlag", "CardID"}


def shown_fields(template):
    """Field names a card template shows ({{Front}}, {{furigana:Front}}, {{#Front}} sections not counted)."""
    out = set()
    for m in TAG_RE.finditer(template or ""):
        tag = m.group(1).strip()
        if tag[:1] in "#^/!":
            continue
        name = tag.split(":")[-1].strip()
        if name and name not in SPECIAL:
            out.add(name)
    return out


def safe_to_redraw(note, qfmt, afmt):
    """draw() only shows the sentence field, the meaning field and pictures. True when the user's own templates
    show nothing more than that: the front shows the sentence field, and every other field they show with text
    in it is the meaning field or only pictures and sounds. Anything else keeps the user's own look."""
    f = fields(note)
    if not f:
        return False
    names = set(note.keys())
    front = shown_fields(qfmt)
    if f[0] not in front:
        return False
    for k in front & names - {f[0]}:  # draw()'s question is the sentence and play buttons only
        rest = SOUND.sub("", note[k] or "")
        if _text(rest) or PIC.search(rest):
            return False
    for k in (shown_fields(qfmt) | shown_fields(afmt)) & names:
        if k in f:
            continue
        if _text(re.sub(r"<img\b[^>]*>", "", SOUND.sub("", note[k] or ""))):
            return False
    return True


LANG_TAG = {"Japanese": "ja", "Chinese": "zh", "Korean": "ko"}

# Anki's stock note type CSS (with and without the newer line-height): nobody chose that look, so Bento may skin it
STOCK_CSS = {".card{font-family:arial;font-size:20px;text-align:center;color:black;background-color:white;}",
             ".card{font-family:arial;font-size:20px;line-height:1.5;text-align:center;color:black;background-color:white;}"}


def stock_css(css):
    return re.sub(r"\s+", "", css or "") in STOCK_CSS


ANSWER_HR = re.compile(r"""<hr\s+id=["']?answer["']?\s*/?>""", re.I)


def skin(text, lang=""):
    """A card Bento can't redraw, its layout and every field kept: the question big, then a hairline and the answer
    lines quieter. Only for stock CSS (stock_css), so a deck's own styling always wins."""
    m = ANSWER_HR.search(text)  # <hr id=answer>, <hr id="answer">, <HR id=answer />
    q, sep, a = (text[:m.start()], m.group(), text[m.end():]) if m else (text, "", "")
    tag = LANG_TAG.get(lang)
    attr = f' lang="{tag}"' if tag else ""
    out = f'<div class="bento-own"{attr}><div class="q">{q}</div>'
    return out + (f'<hr id=answer><div class="a">{a}</div></div>' if sep else "</div>")


def draw(note, back, buttons="", lang="", how=None):
    """The Bento card (same classes as the Bento note type) from any note type: the sentence field, then on the back
    the meaning field and pictures from other fields. buttons: Anki's rendered play buttons. None: no sentence field.
    lang: the deck's language; marked on the sentence so Japanese wraps at phrases and gets Japanese glyphs.
    how: field_filters() of the card's template, so 日本[にほん] reads as the user's own template shows it."""
    f, how = fields(note), how or {}
    if not f:
        return None
    sent = shown(SOUND.sub("", note[f[0]] or ""), how.get(f[0]))
    tag = LANG_TAG.get(lang)
    jp = f'<div class="japanese" lang="{tag}">' if tag else '<div class="japanese">'
    if not back:
        return f'<div class="e4 front">{jp}<span class="sent">{sent}</span>{buttons}</div></div>'
    extra = [shown(SOUND.sub("", note[f[1]] or ""), how.get(f[1]))] if f[1] else []
    extra += [note[k] for k in note.keys() if k not in f and PIC.search(note[k] or "")]
    extra = "<br>".join(e for e in extra if _text(e) or PIC.search(e))
    return (f'<div class="e4 back">{jp}<span class="sent">{sent}</span></div>'
            f'<table class="rows"></table><div class="extra">{buttons}{"<br>" if buttons and extra else ""}{extra}</div></div>')
