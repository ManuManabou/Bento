"""Progress numbers and the deck-screen panel. Pure, no Anki imports."""
import functools
import html
import os
import re

CJK = re.compile("[぀-鿿]")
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
.ah-tile { padding: 12px 14px; border-radius: 12px; border: 1px solid color-mix(in srgb, currentColor 14%, transparent); }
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
    return f'{CSS}<div class="ah-tiles">{out}</div>{next_html(s.get("easy"))}{line}{subs_html(s.get("cfg"), s.get("top"))}'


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
