"""Progress numbers and the deck-screen panel. Pure, no Anki imports."""
import functools
import html
import json
import os
import re

try:
    from . import notes
    from .decks import lang_name
    from .i18n import t
except ImportError:  # tests import this folder as top-level modules
    import notes
    from decks import lang_name
    from i18n import t

CJK = re.compile("[぀-鿿]")
KANJI = re.compile("[㐀-鿿]")
JLPT = os.path.join(os.path.dirname(__file__), "data", "jlpt.tsv")  # built by tools/build_jlpt.py
HSK = os.path.join(os.path.dirname(__file__), "data", "hsk.tsv")  # the same shape, built by tools/build_hsk.py
KO_LEVELS = os.path.join(os.path.dirname(__file__), "data", "ko_levels.tsv")  # and NIKL's Korean list, tools/build_nikl.py


@functools.lru_cache(maxsize=None)
def jlpt_words(path=JLPT):
    """[(level, (form, form…)), …] from jlpt.tsv, N5 first (or hsk.tsv, HSK 1 first)."""
    try:
        f = open(path, encoding="utf-8")
    except OSError:  # missing list (a broken install): no JLPT bars, rather than a dead deck page
        return ()
    with f:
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
#ah-stats { max-width: 560px; margin: 24px auto 0; text-align: start; }
.ah-tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; }
.ah-tile { padding: 4px 0; }
.ah-num { font-size: 24px; font-weight: 400; line-height: 1.2; }
.ah-lbl, .ah-week { font-size: 12px; opacity: .6; }
.ah-bar { display: flex; align-items: center; gap: 6px; font-size: 11px; margin-top: 4px; }
.ah-bar i { flex: 1; height: 4px; border-radius: 2px; background: color-mix(in srgb, currentColor 12%, transparent); overflow: hidden; }
.ah-bar b { display: block; height: 100%; background: color-mix(in srgb, currentColor 55%, transparent); }
.ah-week { margin-top: 10px; line-height: 1.6; }
.ah-wide { grid-column: 1 / -1; }
.ah-wide .ah-bar span:first-child { width: 2em; }
.ah-hsk .ah-bar span:first-child { width: 4.5em; white-space: nowrap; }
.ah-ko .ah-bar span:first-child { flex: none; width: 9.5em; white-space: nowrap; }
.ah-wide .ah-bar span:last-child { width: 7em; text-align: right; }
#ah-stats details { margin-top: 14px; }
#ah-stats summary { cursor: pointer; font-size: 12px; opacity: .6; }
.ah-subs { margin-top: 6px; font-size: 12px; }
.ah-subs > div { opacity: .6; margin-bottom: 4px; }
.ah-sub { display: flex; align-items: center; gap: 6px; margin: 2px 0; }
.ah-path { margin-left: auto; opacity: .7; }
.ah-subs input[type=text] { font: inherit; width: 9em; padding: 1px 4px; border-radius: 4px; color: inherit; background: transparent;
  border: 1px solid color-mix(in srgb, currentColor 20%, transparent); }
#ah-stats .ah-btn { margin: 0 0 0 auto; height: 28px; padding: 0 12px; border-radius: 6px; box-shadow: none; cursor: pointer; white-space: nowrap;
  font: inherit; font-size: 11px; font-weight: 500; letter-spacing: .12em; text-transform: uppercase; line-height: 1;
  border: 1px solid var(--ink, currentColor); background: transparent; color: var(--ink, currentColor); }
#ah-stats .ah-btn:hover { background: color-mix(in srgb, var(--ink, currentColor) 8%, transparent); }
#ah-stats .ah-btn:focus-visible { outline: 1px solid var(--accent, currentColor) !important; outline-offset: 2px; }  /* !important: Anki sets button { outline: none !important } */
#ah-stats .ah-n { width: 4.5em; height: 28px; box-sizing: border-box; padding: 0 6px; border-radius: 6px; font: inherit; font-size: 12px;
  color: inherit; background: transparent; border: 1px solid color-mix(in srgb, currentColor 30%, transparent); }
#ah-stats .ah-line-next .ah-btn { margin-left: 0; }
.ah-line { display: flex; align-items: center; gap: 14px; margin-top: 12px; font-size: 13px; }
.ah-lt { flex: 1; min-width: 0; }
.ah-lt div + div { opacity: .65; font-size: 12px; }
html:not(.ah-jlpt-off) .ah-what-nojlpt { display: none; }
/* sheets: a modal <dialog> over the deck page, the Kanji Grid's look */
.ah-sheet { width: min(760px, calc(100vw - 48px)); max-height: calc(100vh - 2 * clamp(24px, 8vh, 96px)); margin: clamp(24px, 8vh, 96px) auto auto;
  padding: 0; border: 1px solid color-mix(in srgb, currentColor 14%, transparent); border-radius: 8px; color: inherit;
  background: var(--page, Canvas); text-align: start; }
.ah-sheet::backdrop { background: rgb(0 0 0 / .18); }
.ah-sheet-in { padding: 22px 24px 24px; }
.ah-sheet-top { display: flex; align-items: baseline; gap: 10px; padding-bottom: 10px; }
.ah-sheet-top b { font-size: 12px; font-weight: 500; letter-spacing: .12em; text-transform: uppercase; }
.ah-sheet-top span { font-size: 12px; opacity: .6; }
.ah-sheet-top form { margin: 0 0 0 auto; }
#ah-stats .ah-sheet-top .ah-btn { margin: 0; }
.ah-sheet .ah-tile { margin-top: 10px; }
.ah-leech .ah-row { padding: 14px 0; border-bottom: 1px solid color-mix(in srgb, currentColor 8%, transparent); }
.ah-leech .ah-more-row { display: none; }
.ah-leech.ah-open .ah-more-row { display: block; }
.ah-wl { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 10px; }
.ah-word .w { font-size: 22px; font-weight: 400; }
.ah-word .r { opacity: .75; }
.ah-word .m { opacity: .6; font-size: 13px; }
.ah-word .miss { margin-left: auto; font-size: 12px; opacity: .6; white-space: nowrap; }
.ah-alike { margin-top: 6px; font-size: 13px; display: flex; flex-wrap: wrap; gap: 4px 14px; }
.ah-alike .k { font-size: 12px; opacity: .6; width: 100%; }
.ah-alike .p small { opacity: .6; margin-left: 4px; }
.ah-alike mark { background: none; color: var(--accent, currentColor); }
.ah-acts { display: flex; gap: 8px; margin-top: 10px; }
.ah-rare:not([hidden]) { display: contents; }
.ah-told { margin-top: 8px; font-size: 13px; }
.ah-told::before { content: "Hook: "; opacity: .6; }  /* in Bento's language: panel_html */
.ah-tell { margin-top: 12px; }
.ah-tell textarea { box-sizing: border-box; width: 100%; padding: 8px 10px; border-radius: 6px; font: inherit; font-size: 14px; color: inherit;
  background: transparent; border: 1px solid color-mix(in srgb, currentColor 25%, transparent); resize: vertical; }
.ah-tell small { display: block; margin-top: 6px; font-size: 12px; opacity: .6; }
#ah-stats .ah-acts .ah-btn { margin: 0; }
#ah-stats .ah-btn.ah-quiet { border-color: color-mix(in srgb, currentColor 30%, transparent); color: inherit; }
.ah-showall { display: flex; align-items: center; gap: 14px; margin-top: 18px; font-size: 13px; }
.ah-showall span { opacity: .6; }
#ah-stats .ah-showall .ah-btn { margin: 0; }
</style>"""


def sheet_html(key, title, sub, body, deck="") -> str:
    """A sheet over the deck page: a native modal <dialog>, so Esc, focus and the backdrop come free. A click on the
    backdrop closes it. sessionStorage remembers it's open, so it comes back when the page redraws (after a Reset)."""
    e = html.escape
    return (f'<dialog id="ah-sheet-{key}" class="ah-sheet" data-deck="{e(deck)}" onclick="if (event.target === this) this.close()"'
            f' onclose="sessionStorage.removeItem(&#39;ah-sheet&#39;)"><div class="ah-sheet-in"><div class="ah-sheet-top"><b>{e(title)}</b>'
            f'<span>{e(sub)}</span><form method="dialog"><button class="ah-btn ah-quiet">{e(t("Close"))}</button></form></div>{body}</div></dialog>')


def line_html(title, sub, key, label, opens=None) -> str:
    """One line on the deck page: what it is, a quiet second line, and its button (opens its sheet unless told otherwise).
    All the lines' buttons are quiet: Study Now is the page's one strong button."""
    opens = opens or (f"const d = document.getElementById('ah-sheet-{key}'); d.showModal();"
                      f" sessionStorage.setItem('ah-sheet', d.id + '|' + d.dataset.deck)")
    return (f'<div class="ah-line ah-line-{key}"><div class="ah-lt"><div>{title}</div><div>{sub}</div></div>'
            f'<button class="ah-btn ah-quiet" onclick="{html.escape(opens)}">{label}</button></div>')


def panel_html(s) -> str:
    """The deck page: a few numbers, then one line per feature. The detail (bars, word lists, leeches) is in sheets."""
    e = html.escape
    week, deck = s["week"], s.get("deck", "")
    # the words you know are the language's, from every deck in it: say so, or a new shared deck reads as wrong numbers
    tiles = [(f"{s['known']:,}", t("words you know in {lang}", lang=e(lang_name(s["lang"]))) if s.get("lang") else t("words you know")),
             (f"{len(week):,}", t("new this week"))]
    detail = ""
    if "grammar" in s:  # Japanese: coverage from the frequency list, and grammar points
        gram = s["grammar"]
        gk, gt = sum(g[1] for g in gram), sum(g[2] for g in gram)
        # no frequency list (the public build ships none): no coverage number, rather than one that always reads "–"
        cov = [] if s["cov"] is None else [(f"{round(s['cov'] * 100)}%", t("of the words in everyday text"))]
        tiles = [tiles[0], *cov, (f"{gk}<small> / {gt}</small>", t("grammar points"))]
        bars = "".join(
            f'<div class="ah-bar"><span>{e(lv)}</span><i><b style="width:{round(100 * k / n) if n else 0}%"></b></i><span>{k}/{n}</span></div>'
            for lv, k, n in gram)
        detail += f'<div class="ah-tile"><div class="ah-num">{gk}<small> / {gt}</small></div><div class="ah-lbl">{t("Grammar points")}{gram_where(s.get("gram_deck"))}</div>{bars}</div>'
    out = "".join(f'<div class="ah-tile"><div class="ah-num">{n}</div><div class="ah-lbl">{l}</div></div>' for n, l in tiles)
    for key, label in (("jlpt", t("JLPT levels")), ("hsk", t("HSK levels")), ("ko", t("Korean word levels"))):  # one bar per level, "62% of 2,075"
        if not s.get(key):
            continue
        pct = lambda k, t: round(100 * k / t) if t else 0
        rows = "".join(
            # Korean's levels are named "Beginner words": "of Beginner words words" would read wrong
            f'<div class="ah-bar" title="{e(f"{lv}: {pct(k, n)}%" if key == "ko" else t("You know about {pct}% of {level} words", pct=pct(k, n), level=lv))}"><span>{e(lv)}</span>'
            f'<i><b style="width:{pct(k, n)}%"></b></i><span>{t("{pct}%<small> of {total}</small>", pct=pct(k, n), total=f"{n:,}")}</span></div>'
            for lv, k, n in s[key])
        detail += f'<div class="ah-tile ah-wide ah-{key}"><div class="ah-lbl">{label}</div>{rows}</div>'
    sep = "、" if any(CJK.search(w) for w in week[:30]) else ", "
    shown = sep.join(e(w) for w in week[:30])
    if len(week) > 30:
        shown = t("{words} and {n} more", words=shown, n=f"{len(week) - 30:,}")
    if week:
        detail += f'<div class="ah-week">{t("New this week ({n}): {words}", n=f"{len(week):,}", words=shown)}</div>'
    detail += subs_html(s.get("cfg"), s.get("top"))
    lines = next_html(s.get("easy"), s.get("pick") or 20)
    leeches = s.get("leeches") or []
    if leeches:
        worst = " · ".join(e(w) for it in leeches[:3] for w, _, _ in it["words"][:1])
        k = min(len(leeches), LEECH_SHOWN)  # lead with a handful you can finish, not the whole backlog
        lines += line_html(t("{n} leech to work on", n=k) if k == 1 else t("{n} leeches to work on", n=k),
                           t("Worst: {words}", words=f'<span class="ah-jp">{worst}</span>'), "leech", t("Fix leeches"))
        lines += sheet_html("leech", t("Leeches"), t("Cards you keep missing · worst first"), leech_html(leeches), deck)
    if detail:
        rest = [x for x, on in ((t("HSK levels"), s.get("hsk")), (t("Korean word levels"), s.get("ko")), (t("grammar"), "grammar" in s),
                                (t("words new this week"), week)) if on]
        say = lambda xs: (lambda x: x[:1].upper() + x[1:])(t(", ").join(xs) or t("Subdecks"))
        what = say(rest)
        if s.get("jlpt"):  # both wordings: JLPT off (prefs.css) shows the one without it, as it hides the JLPT block
            what = f'<span class="ah-what-jlpt">{say([t("JLPT levels")] + rest)}</span><span class="ah-what-nojlpt">{what}</span>'
        lines += line_html(t("Progress"), what, "progress", t("See progress"))
        lines += sheet_html("progress", t("Progress"), deck.replace("::", " › "), detail, deck)
    css = CSS.replace('"Hook: "', json.dumps(t("Hook: "), ensure_ascii=False))
    return f'{css}<div class="ah-tiles">{out}</div>{lines}'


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


HINT_MAX = 300


def closest(word, alike, reading=""):
    """The likeliest mix-up: the same reading counts most (機関, 期間), then kanji in the same spot (資格, 人格 over 投資),
    then nearest in length (not 運営資金). The word is third from the end and the reading second, so this takes
    (w, r, m) and (nid, w, r, m) alike. None when nothing looks alike."""
    def score(a):
        w, r = a[-3], a[-2]
        return (-(2 * (bool(reading) and r == reading) + sum(x == y for x, y in zip(w, word))), abs(len(w) - len(word)))
    return min(alike, key=score) if alike else None


def tidy(m) -> str:
    """A card's meaning as the sheet shows it: "results,grades." reads "results, grades"."""
    return re.sub(r",(?=\S)", ", ", m).rstrip(" .")


def first_sense(m) -> str:
    return re.split("[;,、]", m)[0].strip(" .")


def pairs(items) -> dict:
    """{nid: {a: this card's word, b: the one not to mix it up with, hook: the leech nid whose own hook shows}} for
    every leech and its closest look-alike, so both cards show the pair. A leech keeps its own pair."""
    out = {}
    for it in items:
        near = it.get("near")
        if not near:
            continue
        me, other = list(it["words"][0]), list(near[1:])
        out[str(it["nid"])] = {"a": me, "b": other, "hook": str(it["nid"])}
    for it in items:
        near = it.get("near")
        if near:
            out.setdefault(str(near[0]), {"a": list(near[1:]), "b": list(it["words"][0]), "hook": str(it["nid"])})
    return out


def pair_key(a, b) -> str:
    """The same for both cards of a pair, so dismissing it on one dismisses it on the other."""
    return "|".join(sorted((a[0], b[0])))


# Dismiss folds the pair away and turns into Undo; Python remembers it (the page sends no names)
def dismiss_html():
    gone, back = (html.escape(json.dumps(x)) for x in (t("Dismissed · Undo"), t("Dismiss")))
    return ('<button type="button" class="x tappable" onclick="const p = this.closest(&quot;#bento-pair&quot;);'
            f' const off = p.classList.toggle(&quot;gone&quot;); this.textContent = off ? {gone} : {back};'
            f' pycmd(off ? &quot;ah:pair:off&quot; : &quot;ah:pair:on&quot;)">{html.escape(t("Dismiss"))}</button>')


def pair_html(a, b, hook="", dismiss=False) -> str:
    """Don't mix up: this card's word and its look-alike side by side under the answer. The kanji that differ in the
    accent, the shared ones grey. The Bento look fills the screen and centres itself, so the block moves inside it."""
    e, shared = html.escape, set(a[0]) & set(b[0])
    paint = lambda w: "".join(f'<span class="s">{e(c)}</span>' if c in shared else
                              f'<span class="d">{e(c)}</span>' if KANJI.match(c) else e(c) for c in w)
    word = lambda w, r, m: (f'<div class="w"><div>{paint(w)}</div>'
                            f'<div class="m">{" · ".join(e(x) for x in (r, first_sense(m)) if x)}</div></div>')
    return ('<style>#bento-pair { margin: 32px auto 0; padding-top: 20px; max-width: 34em; text-align: center;'
            ' border-top: 1px solid var(--hair, color-mix(in srgb, currentColor 15%, transparent)); }'
            ' #bento-pair .lbl { font-size: 12px; letter-spacing: .12em; text-transform: uppercase; color: var(--soft, inherit); opacity: .9; }'
            ' #bento-pair .row { display: flex; justify-content: center; align-items: center; gap: 32px; margin-top: 12px; }'
            ' #bento-pair .w > div:first-child { font-size: 34px; line-height: 1.2; }'
            ' #bento-pair .m, #bento-pair .vs, #bento-pair .hook { color: var(--soft, inherit); }'
            ' #bento-pair .m { font-size: 16px; margin-top: 4px; } #bento-pair .vs { font-size: 22px; }'
            ' #bento-pair .d { color: var(--acc, currentColor); } #bento-pair .s { color: var(--soft, inherit); }'
            ' #bento-pair .hook { margin-top: 14px; font-size: 17px; }'
            ' #bento-pair .x { margin-top: 14px; font: inherit; font-size: 11px; font-weight: 500; letter-spacing: .12em; text-transform: uppercase; line-height: 1; background: none; box-shadow: none;'
            ' border: 1px solid var(--rule, color-mix(in srgb, currentColor 30%, transparent)); border-radius: 6px; box-sizing: border-box; height: 28px; padding: 0 12px; color: var(--soft, inherit); cursor: pointer; }'
            # the pair sits under the picture: shrink it so a laptop screen shows both without scrolling
            ' #qa > .back:has(#bento-pair:not(.gone)) :is(.pics, .extra, .bento-own) img { max-height: 24vh; }'
            ' #bento-pair.gone .lbl, #bento-pair.gone .row, #bento-pair.gone .hook { display: none; }</style>'
            f'<div id="bento-pair"><div class="lbl">{e(t("Don’t mix up"))}</div><div class="row">{word(*a)}<div class="vs">≠</div>{word(*b)}</div>'
            + (f'<div class="hook">{e(hook)}</div>' if hook else "") + (dismiss_html() if dismiss else "") +
            '</div><script>(p => { const b = document.querySelector("#qa > .back"); b && b.append(p) })'
            '(document.getElementById("bento-pair"))</script>')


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
        n = it["lapses"]
        miss = f'<span class="miss">{t("missed {n} time", n=n) if n == 1 else t("missed {n} times", n=n)}</span>'
        rd = lambda r: f'<span class="r">{e(r)}</span>' if r else ""  # a kana word has no reading to show
        head = "".join(  # one line per word on the card; the miss count on the first
            f'<div class="ah-wl"><span class="w">{e(w)}</span>{rd(r)}<span class="m">{e(tidy(m))}</span>{"" if j else miss}</div>'
            for j, (w, r, m) in enumerate(words))
        if it["alike"]:
            pairs = "".join(
                f'<span class="p">{"".join(f"<mark>{e(c)}</mark>" if c in kanji else e(c) for c in w)}'
                f'<small>{f"<mark>{e(r)}</mark>" if r in readings else e(r)}{" · " if r else ""}{e(tidy(m))}</small></span>'
                for w, r, m in it["alike"])
            like = f'<span class="k">{t("You might mix it up with")}</span>{pairs}'
        else:
            like = f'<span class="k">{t("Nothing in this deck shares its kanji or reading.")}</span>'
        btn = lambda what, label, cls="": (f'<button class="ah-btn{cls}" onclick="pycmd(\'ah:leech:{what}:{nid}\')">'
                                           f'{label}</button>')
        hint, near = it.get("hint", ""), closest(words[0][0], it["alike"], words[0][1])
        told = f'<div class="ah-told">{e(hint)}</div>' if hint else ""
        tell = box = ""
        if hint or near:  # your own hook, shown under the Don't mix up pair on both cards. Empty removes it
            diff = [c for c in KANJI.findall(words[0][0] + near[0]) if not (c in words[0][0] and c in near[0])] if near else []
            eg = ", ".join(f"{c} = …" for c in dict.fromkeys(diff)) or t("a picture, a sound, a sentence")
            tell = ('<button class="ah-btn ah-quiet" onclick="const t = this.closest(\'.ah-row\').querySelector(\'.ah-tell\');'
                    f' t.hidden = false; t.querySelector(\'textarea\').focus()">{t("Edit hook") if hint else t("Add a hook")}</button>')
            box = (f'<div class="ah-tell" hidden><textarea rows="2" maxlength="{HINT_MAX}" placeholder="{e(eg)}">{e(hint)}</textarea>'
                   f'<div class="ah-acts"><button class="ah-btn" onclick="pycmd(\'ah:leech:hint:{nid}:\' + '
                   f'encodeURIComponent(this.closest(\'.ah-tell\').querySelector(\'textarea\').value))">{t("Save")}</button>'
                   f'<button class="ah-btn ah-quiet" onclick="this.closest(\'.ah-tell\').hidden = true">{t("Cancel")}</button></div>'
                   f'<small>{t("A hook to tell them apart. It shows under the Don’t mix up pair on both cards.")}</small></div>')
        rare = btn("edit", t("Edit card"), " ah-quiet") + btn("reset", t("Reset"), " ah-quiet")
        if it["alike"] or tell:
            rare = ('<button class="ah-btn ah-quiet" onclick="this.hidden = true; this.nextElementSibling.hidden = false">' + t("More @button") + '</button>'
                    f'<span class="ah-rare" hidden>{rare}</span>')
        acts = (btn("study", t("Study together")) if it["alike"] else "") + tell + rare  # the two you need most, the rest behind More
        more = " ah-more-row" if i >= shown else ""
        rows.append(f'<div class="ah-row{more}"><div class="ah-word">{head}</div>'
                    f'<div class="ah-alike">{like}</div>{told}<div class="ah-acts">{acts}</div>{box}</div>')
    n = len(items)
    show = ("<div class=\"ah-showall\"><button class=\"ah-btn ah-quiet\" onclick=\"this.closest('.ah-leech')"
            f".classList.add('ah-open');this.parentNode.remove()\">{t('Show all')}</button><span>{t('{n} in this deck', n=f'{n:,}')}</span></div>") if n > shown else ""
    return f'<section class="ah-leech">{"".join(rows)}{show}</section>'


def next_html(n, pick=20) -> str:
    """'12 easy new cards / Each has just one new word', a how-many box and Study, which builds the Next best
    filtered deck with that many: on top of the deck's own new cards, so you choose the extra, not the whole pile."""
    if not n:
        return ""
    go = "pycmd('ah:nextbest:'+(parseInt(this.previousElementSibling.value)||0))"
    head = t("{n} easy new card", n=f"{n:,}") if n == 1 else t("{n} easy new cards", n=f"{n:,}")
    return (f'<div class="ah-line ah-line-next"><div class="ah-lt"><div>{head}</div>'
            f'<div>{t("Each has just one new word")}</div></div>'
            f'<input class="ah-n" type="number" min="1" max="{n}" value="{max(1, min(pick, n))}" aria-label="{html.escape(t("How many to study"))}">'
            f'<button class="ah-btn ah-quiet" onclick="{html.escape(go)}">{t("Study")}</button></div>')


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
        f' aria-label="{e(t("{kind} subdeck name", kind=title))}" onchange="{SEND}"></span></label>'
        for k, title in (("particle", t("Particles")), ("grammar", t("Grammar"))))
    return f'<details><summary>{t("Subdecks")}</summary><div class="ah-subs"><div>{t("New cards go to their own subdeck")}</div>{rows}</div></details>'


def gram_where(deck) -> str:
    """' · in Grammar subdeck', so it's plain where new grammar cards land. deck: (name under the top deck, exists)."""
    if not deck:
        return ""
    name, exists = deck
    name = html.escape(name.replace("::", " › "))
    link = f"<a href=\"#\" onclick=\"pycmd('ah:open:grammar');return false\">{name}</a>" if exists else name
    return " " + t("· in {link} subdeck", link=link)
