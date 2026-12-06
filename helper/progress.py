"""Progress numbers and the deck-screen panel. Pure, no Anki imports."""
import functools
import html
import os
import re

try:
    from . import notes
except ImportError:  # tests import this folder as top-level modules
    import notes

CJK = re.compile("[぀-鿿]")
KANJI = re.compile("[㐀-鿿]")
JLPT = os.path.join(os.path.dirname(__file__), "data", "jlpt.tsv")  # built by tools/build_jlpt.py


@functools.lru_cache(maxsize=None)
def jlpt_words(path=JLPT):
    """[(level, (form, form…)), …] from jlpt.tsv, N5 first."""
    with open(path, encoding="utf-8") as f:
        return tuple((lv, tuple(forms.split(";"))) for lv, forms in (l.rstrip("\n").split("\t") for l in f if l.strip()))


def jlpt(known, words=None):
    """[(level, known, total), …], N5 to N1. A word counts once any of its written forms is a known word."""
    out = {}
    for lv, forms in words or jlpt_words():
        k, t = out.get(lv, (0, 0))
        out[lv] = (k + any(w in known for w in forms), t + 1)
    return [(lv, k, t) for lv, (k, t) in out.items()]


def coverage(known, rank_fn, top=20000):
    # ponytail: Zipf approximation (word at rank r ~ 1/r of all text). Rough, not a measured figure.
    total = sum(1 / r for r in range(1, top + 1))
    ranks = [rank_fn(w) for w in known]
    got = sum(1 / r for r in ranks if r and r <= top)
    if not any(ranks):
        return None
    return got / total


CSS = """<style>
#ah-stats { max-width: 560px; margin: 24px auto 0; text-align: left; }
.ah-tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; }
.ah-tile { padding: 12px 14px; border-radius: 8px; border: 1px solid color-mix(in srgb, currentColor 14%, transparent); }
.ah-num { font-size: 24px; font-weight: 600; line-height: 1.2; }
.ah-lbl, .ah-week { font-size: 12px; opacity: .6; }
.ah-bar { display: flex; align-items: center; gap: 6px; font-size: 11px; margin-top: 4px; }
.ah-bar i { flex: 1; height: 4px; border-radius: 2px; background: color-mix(in srgb, currentColor 12%, transparent); overflow: hidden; }
.ah-bar b { display: block; height: 100%; background: color-mix(in srgb, currentColor 55%, transparent); }
.ah-week { margin-top: 10px; line-height: 1.6; }
.ah-wide { grid-column: 1 / -1; }
.ah-wide .ah-bar span:first-child { width: 2em; }
.ah-wide .ah-bar span:last-child { width: 7em; text-align: right; }
#ah-stats details { margin-top: 14px; }
#ah-stats summary { cursor: pointer; font-size: 12px; opacity: .6; }
.ah-subs { margin-top: 6px; font-size: 12px; }
.ah-subs > div { opacity: .6; margin-bottom: 4px; }
.ah-sub { display: flex; align-items: center; gap: 6px; margin: 2px 0; }
.ah-path { margin-left: auto; opacity: .7; }
.ah-subs input[type=text] { font: inherit; width: 9em; padding: 1px 4px; border-radius: 4px; color: inherit; background: transparent;
  border: 1px solid color-mix(in srgb, currentColor 20%, transparent); }
.ah-next { display: flex; align-items: center; gap: 12px; margin-top: 12px; font-size: 13px; }
.ah-next span { opacity: .75; }
#ah-stats .ah-btn { margin: 0 0 0 auto; padding: 8px 14px; border-radius: 6px; box-shadow: none; cursor: pointer; white-space: nowrap;
  font: inherit; font-size: 11px; font-weight: 500; letter-spacing: .12em; text-transform: uppercase; line-height: 1;
  border: 1px solid var(--accent, currentColor); background: transparent; color: var(--accent, currentColor); }
#ah-stats .ah-btn:hover { background: color-mix(in srgb, var(--accent, currentColor) 14%, transparent); }
#ah-stats .ah-btn:focus-visible { outline: 1px solid var(--accent, currentColor); outline-offset: 2px; }
.ah-leech { margin-top: 22px; }
.ah-lhead { display: flex; align-items: baseline; gap: 10px; padding-bottom: 8px;
  border-bottom: 1px solid color-mix(in srgb, currentColor 14%, transparent); }
.ah-lhead b { font-size: 12px; font-weight: 500; letter-spacing: .12em; text-transform: uppercase; }
.ah-lhead span { font-size: 12px; opacity: .6; }
.ah-leech .ah-row { padding: 14px 0; border-bottom: 1px solid color-mix(in srgb, currentColor 8%, transparent); }
.ah-leech .ah-more-row { display: none; }
.ah-leech.ah-open .ah-more-row { display: block; }
.ah-wl { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 10px; }
.ah-word .w { font-size: 22px; font-weight: 600; }
.ah-word .r { opacity: .75; }
.ah-word .m { opacity: .6; font-size: 13px; }
.ah-word .miss { margin-left: auto; font-size: 12px; opacity: .6; white-space: nowrap; }
.ah-alike { margin-top: 6px; font-size: 13px; display: flex; flex-wrap: wrap; gap: 4px 14px; }
.ah-alike .k { font-size: 12px; opacity: .6; width: 100%; }
.ah-alike .p small { opacity: .6; margin-left: 4px; }
.ah-alike mark { background: none; color: var(--accent, currentColor); }
.ah-acts { display: flex; gap: 8px; margin-top: 10px; }
#ah-stats .ah-acts .ah-btn { margin: 0; }
#ah-stats .ah-btn.ah-quiet { border-color: color-mix(in srgb, currentColor 30%, transparent); color: inherit; }
.ah-showall { display: flex; justify-content: center; margin-top: 14px; }
#ah-stats .ah-showall .ah-btn { margin: 0; }
</style>"""


def panel_html(s) -> str:
    e = html.escape
    week = s["week"]
    tiles = [(f"{s['known']:,}", "words you know", ""), (str(len(week)), "new this week", "")]
    if "grammar" in s:  # Japanese: coverage from the frequency list, and grammar points
        gram = s["grammar"]
        cov = "–" if s["cov"] is None else f"{round(s['cov'] * 100)}%"
        gk, gt = sum(g[1] for g in gram), sum(g[2] for g in gram)
        bars = "".join(
            f'<div class="ah-bar"><span>{e(lv)}</span><i><b style="width:{round(100 * k / t) if t else 0}%"></b></i><span>{k}/{t}</span></div>'
            for lv, k, t in gram)
        tiles[1:1] = [(cov, "of the words in everyday text", "")]
        tiles.append((f"{gk}<small> / {gt}</small>", "grammar points" + gram_where(s.get("gram_deck")), bars))
    out = "".join(f'<div class="ah-tile"><div class="ah-num">{n}</div><div class="ah-lbl">{l}</div>{x}</div>' for n, l, x in tiles)
    if s.get("jlpt"):  # full-width tile: one bar per level, "62% of 2,075"
        pct = lambda k, t: round(100 * k / t) if t else 0
        rows = "".join(
            f'<div class="ah-bar" title="You know about {pct(k, t)}% of {e(lv)} words"><span>{e(lv)}</span>'
            f'<i><b style="width:{pct(k, t)}%"></b></i><span>{pct(k, t)}%<small> of {t:,}</small></span></div>'
            for lv, k, t in s["jlpt"])
        out += f'<div class="ah-tile ah-wide"><div class="ah-lbl">JLPT words you know</div>{rows}</div>'
    sep = "、" if any(CJK.search(w) for w in week[:30]) else ", "
    shown = sep.join(e(w) for w in week[:30]) + (f" and {len(week) - 30} more" if len(week) > 30 else "")
    line = f'<div class="ah-week">This week: {shown}</div>' if week else ""  # none new: the 0 tile already says so
    return f'{CSS}<div class="ah-tiles">{out}</div>{next_html(s.get("easy"))}{line}{leech_html(s.get("leeches") or [])}{subs_html(s.get("cfg"), s.get("top"))}'


LEECH_SHOWN = 5


def back_rows(back: str) -> list:
    """[(word, reading, meaning), …] from a card's back: one per "word (reading) = meaning" row. No reading: ""."""
    rows = (notes._row(line) for line in notes.BR.split(back or ""))
    return [(m.group(1), m.group(2) or "", m.group(3).strip()) for m in rows if m]


def alike_index(rows) -> dict:
    """rows: (nid, word, reading, meaning) for every note in the deck. Looked up by reading and by each kanji."""
    by = {}
    for row in rows:
        _, word, reading, _ = row
        for key in ({"r" + reading} if reading else set()) | {"k" + k for k in KANJI.findall(word)}:
            by.setdefault(key, []).append(row)
    return by


def alike(nid: int, word: str, reading: str, index, cap=4, skip=()) -> list:
    """[(nid, word, reading, meaning), …] you might mix this one up with: same reading first, then a shared kanji.
    Never its own note, nor a word in skip (the leech's other words)."""
    keys = (["r" + reading] if reading else []) + ["k" + k for k in dict.fromkeys(KANJI.findall(word))]
    out = {}
    for key in keys:
        for n, w, r, m in index.get(key, ()):
            if n != nid and w != word and w not in skip and w not in out:
                out[w] = (n, w, r, m)
    return list(out.values())[:cap]


def leech_html(items, shown=LEECH_SHOWN) -> str:
    """The Leeches section: worst first, `shown` of them until Show all. item: {nid, words, lapses, alike}."""
    if not items:
        return ""
    e = html.escape
    rows = []
    for i, it in enumerate(items):
        nid, words = int(it["nid"]), it["words"]
        kanji = {k for w, _, _ in words for k in KANJI.findall(w)}
        readings = {r for _, r, _ in words if r}
        miss = f'<span class="miss">missed {it["lapses"]} time{"s" if it["lapses"] != 1 else ""}</span>'
        rd = lambda r: f'<span class="r">{e(r)}</span>' if r else ""  # a kana word has no reading to show
        head = "".join(  # one line per word on the card; the miss count on the first
            f'<div class="ah-wl"><span class="w">{e(w)}</span>{rd(r)}<span class="m">{e(m)}</span>{"" if j else miss}</div>'
            for j, (w, r, m) in enumerate(words))
        if it["alike"]:
            pairs = "".join(
                f'<span class="p">{"".join(f"<mark>{e(c)}</mark>" if c in kanji else e(c) for c in w)}'
                f'<small>{f"<mark>{e(r)}</mark>" if r in readings else e(r)}{" · " if r else ""}{e(m)}</small></span>'
                for w, r, m in it["alike"])
            like = f'<span class="k">You might mix it up with</span>{pairs}'
        else:
            like = '<span class="k">Nothing in this deck shares its kanji or reading.</span>'
        btn = lambda what, label, cls="": (f'<button class="ah-btn{cls}" onclick="pycmd(\'ah:leech:{what}:{nid}\')">'
                                           f'{label}</button>')
        acts = (btn("study", "Study together") if it["alike"] else "") + btn("edit", "Edit", " ah-quiet") + \
            btn("reset", "Reset", " ah-quiet")
        more = " ah-more-row" if i >= shown else ""
        rows.append(f'<div class="ah-row{more}"><div class="ah-word">{head}</div>'
                    f'<div class="ah-alike">{like}</div><div class="ah-acts">{acts}</div></div>')
    n = len(items)
    show = ("<div class=\"ah-showall\"><button class=\"ah-btn ah-quiet\" onclick=\"this.closest('.ah-leech')"
            f".classList.add('ah-open');this.parentNode.remove()\">Show all {n}</button></div>") if n > shown else ""
    head = f'<div class="ah-lhead"><b>Leeches</b><span>{n} card{"s" if n != 1 else ""} you keep missing · worst first</span></div>'
    return f'<section class="ah-leech">{head}{"".join(rows)}{show}</section>'


def next_html(n) -> str:
    """'12 new cards have just one new word' + Study these, which builds the Next best filtered deck."""
    if not n:
        return ""
    what = "1 new card has" if n == 1 else f"{n:,} new cards have"
    return (f'<div class="ah-next"><span>{what} just one new word.</span>'
            f'<button class="ah-btn" onclick="pycmd(\'ah:nextbest\')">Study these</button></div>')


# Saves on change: pycmd('ah:cfg:{"grammar_sub": true}'). Inline handlers, since innerHTML doesn't run <script>.
SEND = "pycmd('ah:cfg:'+JSON.stringify({[this.dataset.k]: this.type=='checkbox' ? this.checked : this.value}))"


def subs_html(cfg, top=None) -> str:
    """One row per kind: tick, name, and where its cards go ("Test › Grammar"). top: the deck on screen's top-level name."""
    if not cfg:
        return ""
    e = html.escape
    where = f"{e(top)} ›" if top else "›"
    rows = "".join(
        f'<label class="ah-sub"><input type="checkbox" data-k="{k}_sub" onchange="{SEND}"{" checked" if cfg[k + "_sub"] else ""}>'
        f'<span>{title}</span><span class="ah-path">{where}<input type="text" data-k="{k}_name" value="{e(cfg[k + "_name"])}"'
        f' aria-label="{title} subdeck name" onchange="{SEND}"></span></label>'
        for k, title in (("particle", "Particles"), ("grammar", "Grammar")))
    return f'<details><summary>Subdecks</summary><div class="ah-subs"><div>New cards go to their own subdeck</div>{rows}</div></details>'


def gram_where(deck) -> str:
    """' · in Grammar subdeck', so it's plain where new grammar cards land. deck: (name under the top deck, exists)."""
    if not deck:
        return ""
    name, exists = deck
    name = html.escape(name.replace("::", " › "))
    link = f"<a href=\"#\" onclick=\"pycmd('ah:open:grammar');return false\">{name}</a>" if exists else name
    return f" · in {link} subdeck"
