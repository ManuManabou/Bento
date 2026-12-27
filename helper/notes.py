"""Edit note fields: add a word row to Back, bold a word in Front. No Anki imports, so it's testable."""
import html
import math
import re
import unicodedata

BR = re.compile(r"<br\s*/?>", re.I)
TAG = re.compile(r"(<[^>]+>)")
# Same shape as LINE in the card template (back.html): "word (reading) = meaning"
ROW = re.compile(r"^(\S+?)\s*[=＝]?\s*[（(]\s*([ぁ-んァ-ヶー・ ]+?)\s*[）)]\s*[=＝:：]?\s*(.*)$")
# No reading (Wiktionary) or kana-only word: "word = meaning". Spaces round "=" so notes like "英語：…" don't count.
# A word may be up to four spaced words of letters (Vietnamese đi bộ, an cư lạc nghiệp; French se coucher), as the
# offline dictionaries keep them (tools/build_wikt.py). Several words are letters only, so a note of the user's own
# ("Tip: remember this = that") stays a note. Same as PLAIN in web/card.js and card-phone.js
PLAIN = re.compile(r"^([^\s=＝()（）]+|(?:[^\W\d_]|[\u0300-\u036f])+(?: (?:[^\W\d_]|[\u0300-\u036f])+){1,3})\s+[=＝]()\s+(.+)$")  # marks: до́брое у́тро
# Romanised reading (Chinese pinyin, Korean, Russian): "你好 (nǐ hǎo) = hello". Needs the "=" so "Note (see above)" isn't one.
ROMAN = re.compile(r"^(\S+?)\s*[（(]\s*([^()（）]+?)\s*[）)]\s*[=＝]\s*(.+)$")
MEDIA = re.compile(r"<(img|audio|video|svg)|<a\s[^>]*href|\[sound:", re.I)


def _text(line):
    return TAG.sub("", line).replace("&nbsp;", " ").strip()


BOLD = re.compile(r"<(b|strong)\b", re.I)
SOUND = re.compile(r"\[sound:[^\]]*\]")


JP = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
KANJI = re.compile(r"[\u3400-\u9fff]")
LATIN = re.compile(r"[A-Za-z]")
# A field's job from its name, first match wins: "Sentence Audio" is audio, "Sentence Meaning" a meaning
NAMED = [(role, re.compile(rx, re.I)) for role, rx in (
    ("audio", r"audio|sound|voice|音声|発音"),
    ("picture", r"image|picture|\bpic|photo|screenshot|snapshot|\bimg|画像|写真"),
    ("reading", r"reading|kana|furigana|yomi|romaji|pitch|ふりがな|読み|よみ"),
    ("meaning", r"meaning|english|translat|defin|gloss|\bback\b|\beng\b|意味|訳|英"),
    ("sentence", r"sentence|expression|example|japanese|\bfront\b|\bjp\b|例文|文章|^文$|日本語"),
)]
OFF = ("audio", "picture", "reading")  # Bento never writes to these
PICKS = {}  # note type id -> (sentence, meaning), as the person said OK to; helper/fit.py fills it


def picks_version():
    """Changes whenever a pick does: caches of what fields() read are stale then."""
    return repr(sorted(PICKS.items()))


def named(name):
    return next((role for role, rx in NAMED if rx.search(name)), "")


def _kind(v):
    """What one field holds: audio, picture, kana (no kanji), jp, en or "" (empty, numbers)."""
    t = _text(SOUND.sub(" ", BR.sub(" ", v or "")))
    if not t:
        return "audio" if SOUND.search(v or "") or "<audio" in (v or "").lower() else "picture" if "<img" in (v or "").lower() else ""
    jp, lat = len(JP.findall(t)), len(LATIN.findall(t))
    if jp and jp >= lat:
        return "jp" if KANJI.search(t) else "kana"
    return "en" if lat else ""


def guess(names, samples):
    """Each field's job from its name and what the sample notes hold in it.
    {"sentence": name or None, "meaning": name or None, "off": {name: "audio" | "picture" | "reading"},
     "sure": both found with room to spare (a name that says so, or bold words, or Japanese against English)}"""
    kind, bold, size, role = {}, {}, {}, {}
    for k in names:
        vals = [v for v in (s[k] or "" for s in samples if k in s.keys()) if _text(v) or MEDIA.search(v)]
        kinds = [_kind(v) for v in vals]
        kind[k] = max(set(kinds), key=kinds.count) if kinds else ""
        bold[k] = any(BOLD.search(v) for v in vals)
        size[k] = sum(len(_text(v)) for v in vals) / len(vals) if vals else 0
        role[k] = named(k)
    has_kanji = any(kind[k] == "jp" for k in names)
    has_jp = has_kanji or any(kind[k] == "kana" for k in names)  # a Spanish deck's sentence is Latin text too
    off = {k: role[k] if role[k] in OFF else kind[k] if kind[k] in ("audio", "picture") else "reading"
           for k in names if role[k] in OFF or kind[k] in ("audio", "picture")
           or kind[k] == "kana" and not role[k] and has_kanji}
    free = [k for k in names if k not in off]
    if "Front" in free and "Back" in free:  # Bento's own and Anki's Basic: every note the same, whatever it holds
        return {"sentence": "Front", "meaning": "Back", "off": off, "sure": True}
    longest = max((k for k in free if kind[k] in ("jp", "kana")), key=lambda k: size[k], default=None)

    def sentence_score(k):
        return ({"sentence": 3, "meaning": -5}.get(role[k], 0) + 4 * bold[k] + (k == longest)
                + {"jp": 2, "kana": 1, "en": -3 if has_jp else 0}.get(kind[k], 0))
    s = max(free, key=sentence_score, default=None)  # max keeps the first of a tie: the earlier field
    if s is None or sentence_score(s) < 2:
        return {"sentence": None, "meaning": None, "off": off, "sure": False}
    stem = re.split(r"[\s_\-]+", s.lower())[0]
    after = next((k for k in names[names.index(s) + 1:] if k in free), None)

    def meaning_score(k):
        return ({"meaning": 3, "sentence": -3}.get(role[k], 0) + {"en": 2, "jp": -1, "kana": -1}.get(kind[k], 0)
                + 2 * (stem not in ("front", "") and re.split(r"[\s_\-]+", k.lower())[0] == stem) + (k == after))
    m = max((k for k in free if k != s), key=meaning_score, default=None)
    m = m if m and meaning_score(m) >= 1 else None
    return {"sentence": s, "meaning": m, "off": off, "sure": bool(m) and sentence_score(s) >= 3 and meaning_score(m) >= 3}


def writable(name, value):
    """Bento may write to this field: not audio, a picture or a reading, by its name or by what it holds."""
    return named(name) not in OFF and _kind(value) not in ("audio", "picture")


def fields(note, mid=None):
    """(sentence field, meaning field) names, or None: the person's pick for this note type, else a guess from this
    note (meaning is None when there's no field for it). note: anything with keys() and [name]; mid: its note type
    id, when note has no .mid (a dict)."""
    names = list(note.keys())
    pick = PICKS.get(mid if mid is not None else getattr(note, "mid", None))
    if pick and pick[0] in names and pick[1] in names:
        return pick
    g = guess(names, [note])
    return (g["sentence"], g["meaning"]) if g["sentence"] else None


def texts(note, mid=None):
    """(sentence, meaning) text for fields(), or None."""
    f = fields(note, mid)
    return f and (note[f[0]], note[f[1]] if f[1] else "")


def _row(line):
    if MEDIA.search(line):
        return None
    t = _text(line)
    return ROW.match(t) or PLAIN.match(t) or ROMAN.match(t)


# a dictionary note in brackets that a tile can do without: (esp. the Ural owl, Strix uralensis), or any long one
NOTE = re.compile(r"\s*\((?:esp|e\.g|i\.e|usu|orig|oft|incl|etc)\b[^()]*\)|\s*\([^()]{16,}\)")


def short_gloss(meaning: str) -> str:
    """owl (esp. the Ural owl, Strix uralensis) -> owl. Short notes stay: to stand (of a person)."""
    return NOTE.sub("", meaning).strip() or meaning


def row(word: str, reading: str, meaning: str) -> str:
    meaning = short_gloss(meaning)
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


def _surface_rx(surface: str):
    """surface as the field may hold it with bracket furigana (日本[にほん] 語[ご]): each letter may carry a [reading],
    and a space may sit before the next base. The bold then takes the reading in: <b>日本</b>[にほん] isn't furigana to
    Anki (its rule needs a letter, not >, before the [), so the card showed the brackets."""
    each = [re.escape(c) + r"(?:\[[^\[\]<>]*\]" + (" ?)?" if k < len(surface) - 1 else ")?") for k, c in enumerate(surface)]
    return re.compile("".join(each))  # the space only after a reading, so "a b" isn't taken for "ab"


def bold_word(front: str, surface: str) -> str:
    if not surface:
        return front
    parts, in_b, rx = TAG.split(front), 0, _surface_rx(surface)
    for i, p in enumerate(parts):
        if p.startswith("<"):
            t = p.lower()
            in_b += 1 if re.match(r"<(b|strong)\b", t) else -1 if re.match(r"</(b|strong)\b", t) else 0
        elif not in_b and (m := rx.search(p)):
            # the space before a bracketed word is Anki's furigana mark: inside the bold, or the card shows a gap
            a = m.start() - 1 if "[" in m.group() and m.start() and p[m.start() - 1] == " " else m.start()
            # right beside another bold: a zero-width space keeps them two words (touching bolds are one, see RUN)
            pre = ZWSP if a == 0 and i and re.match(r"</(b|strong)\b", parts[i - 1], re.I) else ""
            post = ZWSP if m.end() == len(p) and i + 1 < len(parts) and re.match(r"<(b|strong)\b", parts[i + 1], re.I) else ""
            parts[i] = f"{p[:a]}{pre}<b>{p[a:m.end()]}</b>{post}{p[m.end():]}"
            return "".join(parts)
    return front


ZWSP = "\u200b"
# a zero-width space Add to card put between two bolds; it goes once it no longer sits between two
_LONE_ZWSP = re.compile(r"(</(?:b|strong)>)?\u200b(?=(<(?:b|strong)\b)?)", re.I)


# --- Remove from card: the focus word goes back to plain text and its meaning leaves the back ---
RUN = re.compile(r"(?:<(b|strong)\b[^>]*>.*?</\1>)+", re.I | re.S)  # touching bolds are one word
ONE = re.compile(r"<(b|strong)\b[^>]*>.*?</\1>", re.I | re.S)
# NativShark's own meaning block: a large "word (reading)" div, then a plain div with the meaning
HEAD = re.compile(r'<div style="font-size:1\.25em">(.*?)</div>(?:\s*<div>.*?</div>)?', re.S)


READING = re.compile(r"\[[^\[\]<>]*\] ?")  # a bracket reading and the space that may join the next base:
# 日[に] 本[ほん] in a bold is 日本 (Add to card bolds the readings with the word)


def _bare(html):
    return _text(READING.sub("", re.sub(r"<(rt|rp)\b.*?</\1>", "", html, flags=re.S))).strip()


def remove_focus(front: str, back: str, surface: str, words=()):
    """(front, back) without the bold word `surface`; words: its rows on the back, as the popup shows them."""
    words = set(words) or {surface}
    stems = {re.sub(r"[ぁ-ゖ]+$", "", w) for w in words} - {""}

    def off(m):
        return re.sub(r"</?(?:b|strong)\b[^>]*>", "", m[0], flags=re.I)

    # the whole run first (<b>眺</b><b>め</b> is one word); else one bold inside it (いずれ beside 尽きる)
    plain = RUN.sub(lambda m: off(m) if _bare(m[0]) == surface else m[0], front)
    if plain == front:
        def one(m):
            t = _bare(m[0])
            return off(m) if t == surface or re.sub(r"[ぁ-ゖ]+$", "", t) in stems else m[0]

        plain = ONE.sub(one, front)
    if plain == front:
        return front, back
    plain = _LONE_ZWSP.sub(lambda m: m[0] if m[1] and m[2] else m[1] or "", plain)

    def head(m):
        w = re.split(r"\s*[（(]", _bare(m[1]).lstrip("• "))[0]
        return "" if w in words else m[0]

    kept, meaning_next = [], False
    for line in BR.split(HEAD.sub(head, back or "")):
        hit = _row(line)
        if hit and hit.group(1) in words:
            meaning_next = not hit.group(3)  # meaning sits on the next line ("英語：…")
        elif meaning_next and _text(line) and not hit and not MEDIA.search(line):
            meaning_next = False
        else:
            kept.append(line)
    return plain, "<br>".join(kept)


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


def shared(text, back, lang=""):
    """A fitted deck's own card (Bento knows its sentence field but can't redraw it: Kaishi's word, sentence, readings
    and notes): its layout and every field kept, inside Bento's card frame, centred. shared.js finds the sentence."""
    tag = LANG_TAG.get(lang)
    attr = f' lang="{tag}"' if tag else ""
    return f'<div class="e4 {"back" if back else "front"} bento-shared"{attr}>{text}</div>'


def sentence_letters(note):
    """The sentence field's letters only (no tags, readings, sounds or spaces), for shared.js to find it on the card."""
    f = fields(note)
    return re.sub(r"\s+", "", html.unescape(_bare(SOUND.sub("", note[f[0]] or "")))) if f else ""


HALF = re.compile(r"[\uff61-\uff9f]+")  # half-width katakana and its marks (ﾎﾝﾄ, ｡, ｰ)


def full_width(text):
    """ﾎﾝﾄ｡ as ホント。 (dakuten join: ｶﾞ is ガ). Only that block: NFKC on everything would turn ～ and ２ into ASCII."""
    return HALF.sub(lambda m: unicodedata.normalize("NFKC", m[0]), text)


CLAUSE_END = "、，！？。!?"
CLOSE = CLAUSE_END + "」』）)…ー〜～ 　"  # marks that stay on the line before a break


def clause_lines(html):
    """(html with <br class="cl"> after each clause, the longest clause's width in letters) so each clause reads as one
    line (20/12/2026). A clause ends at 、 or ， and at ！？。 when more text follows. A tiny opener (あ、 うん、) stays
    with the next clause. Furigana (<rt>) isn't measured; ASCII counts as half a letter. Same rule as card-phone.js.
    The author's own lines (<br>, <div>) are kept as they are, and a single clause gets (html, None)."""
    if re.search(r"<(br|div)\b", html, re.I):
        return html, None
    parts, vis, rt = re.split(r"(<[^>]+>)", html), [], 0  # vis: (part index, char index, char) outside <rt>/<rp>
    for i, p in enumerate(parts):
        if i % 2:
            rt += 1 if re.match(r"<r[tp]\b", p, re.I) else -1 if re.match(r"</r[tp]>", p, re.I) else 0
        elif not rt:
            vis += [(i, k, c) for k, c in enumerate(p)]
    text = "".join(c for _, _, c in vis)
    cuts, start = [], 0
    for j, c in enumerate(text):
        if c in CLAUSE_END and j + 1 < len(text) and text[j + 1] not in CLOSE \
                and len(text[start:j].strip(CLOSE)) > 2 and text[j + 1:].strip(CLOSE):
            cuts.append(j)
            start = j + 1
    if not cuts:
        return html, None
    width = lambda s: sum(.55 if ord(ch) < 128 else 1 for ch in s.strip())
    edges = [0] + [j + 1 for j in cuts] + [len(text)]
    n = max(math.ceil(width(text[a:b]) - 1e-9) for a, b in zip(edges, edges[1:]))
    for j in reversed(cuts):  # put the break after the mark, back to front so indexes hold
        i, k, _ = vis[j]
        parts[i] = parts[i][:k + 1] + '<br class="cl">' + parts[i][k + 1:]
    return "".join(parts), n


def _seen(html):
    """The letters a reader sees: tags and furigana (<rt>) left out."""
    return re.sub(r"\s+", "", re.sub(r"<(rt|rp)\b.*?</\1>|<[^>]+>", "", html, flags=re.I | re.S))


def draw(note, back, buttons="", lang="", how=None):
    """The Bento card (same classes as the Bento note type) from any note type: the sentence field, then on the back
    the meaning field and pictures from other fields. buttons: Anki's rendered play buttons. None: no sentence field.
    lang: the deck's language; marked on the sentence so Japanese wraps at phrases and gets Japanese glyphs.
    how: field_filters() of the card's template, so 日本[にほん] reads as the user's own template shows it."""
    f, how = fields(note), how or {}
    if not f:
        return None
    sent = full_width(shown(SOUND.sub("", note[f[0]] or ""), how.get(f[0])))
    tag = LANG_TAG.get(lang)
    jp = f'<div class="japanese" lang="{tag}">' if tag else '<div class="japanese">'
    n = None
    if tag == "ja":
        sent, n = clause_lines(sent)
    style = (f"--n:{n};" if n else "") + (f"--len:{len(_seen(sent))}" if tag == "ja" else "")  # card.css: long ones shrink
    span = f'<span class="sent" style="{style}">' if style else '<span class="sent">'
    if not back:
        return f'<div class="e4 front">{jp}{span}{sent}</span>{buttons}</div></div>'
    extra = [full_width(shown(SOUND.sub("", note[f[1]] or ""), how.get(f[1])))] if f[1] else []
    extra += [note[k] for k in note.keys() if k not in f and PIC.search(note[k] or "")]
    extra = "<br>".join(e for e in extra if _text(e) or PIC.search(e))
    return (f'<div class="e4 back">{jp}{span}{sent}</span></div>'
            f'<table class="rows"></table><div class="extra">{buttons}{"<br>" if buttons and extra else ""}{extra}</div></div>')
