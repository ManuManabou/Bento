"""Progress numbers and the deck-screen panel. Pure, no Anki imports."""
import html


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
#ah-stats details { margin-top: 14px; }
#ah-stats summary { cursor: pointer; font-size: 12px; opacity: .6; }
.ah-subs { margin-top: 6px; font-size: 12px; }
.ah-subs > div { opacity: .6; margin-bottom: 4px; }
.ah-sub { display: flex; align-items: center; gap: 6px; margin: 2px 0; }
.ah-path { margin-left: auto; opacity: .7; }
.ah-subs input[type=text] { font: inherit; width: 9em; padding: 1px 4px; border-radius: 4px; color: inherit; background: transparent;
  border: 1px solid color-mix(in srgb, currentColor 20%, transparent); }
</style>"""


def panel_html(s) -> str:
    e = html.escape
    week, gram = s["week"], s["grammar"]
    cov = "–" if s["cov"] is None else f"{round(s['cov'] * 100)}%"
    gk, gt = sum(g[1] for g in gram), sum(g[2] for g in gram)
    bars = "".join(
        f'<div class="ah-bar"><span>{e(lv)}</span><i><b style="width:{round(100 * k / t) if t else 0}%"></b></i><span>{k}/{t}</span></div>'
        for lv, k, t in gram)
    tiles = [
        (f"{s['known']:,}", "words you know", ""),
        (cov, "of a typical sentence", ""),
        (str(len(week)), "new this week", ""),
        (f"{gk}<small> / {gt}</small>", "grammar points" + gram_where(s.get("gram_deck")), bars),
    ]
    out = "".join(f'<div class="ah-tile"><div class="ah-num">{n}</div><div class="ah-lbl">{l}</div>{x}</div>' for n, l, x in tiles)
    shown = "、".join(e(w) for w in week[:30]) + (f" and {len(week) - 30} more" if len(week) > 30 else "")
    line = f"This week: {shown}" if week else "Nothing new this week yet."
    return f'{CSS}<div class="ah-tiles">{out}</div><div class="ah-week">{line}</div>{subs_html(s.get("cfg"), s.get("top"))}'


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
