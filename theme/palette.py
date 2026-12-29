"""Bento's colour themes and accents. Pure Python, no Anki imports, so tests can load it alone.

Every hex comes from the approved mockup. Each accent reaches 4.5:1 on
every theme's page in both modes; a custom accent is shifted in OKLab lightness until it does too. In dark mode every
accent is toned a little towards the palette's ink (tone), so it reads warm on warm paper and cool on cool.
"""
import re

PALETTES = {
    "sumi": {"label": "Sumi", "hue": "#8a8c90",
             "dark": {"bg": "#0e0f10", "page": "#151617", "ink": "#ecebe8", "soft": "#a2a3a1"},
             "light": {"bg": "#e6e6e3", "page": "#f2f2f0", "ink": "#1a1b1c", "soft": "#64666a"}},
    "washi": {"label": "Washi", "hue": "#c2a273",
              "dark": {"bg": "#14110d", "page": "#1c1813", "ink": "#efe7d8", "soft": "#aa9f8c"},
              "light": {"bg": "#e7e0d2", "page": "#f4efe4", "ink": "#282420", "soft": "#666054"}},
    "slate": {"label": "Slate", "hue": "#6b8bb3",
              "dark": {"bg": "#0d1117", "page": "#141a22", "ink": "#e6ebf1", "soft": "#9aa5b3"},
              "light": {"bg": "#dde3e9", "page": "#ecf0f4", "ink": "#1a2028", "soft": "#586270"}},
    "matcha": {"label": "Matcha", "hue": "#86a35f",
               "dark": {"bg": "#0f130e", "page": "#161b14", "ink": "#e8ede3", "soft": "#a0aa98"},
               "light": {"bg": "#dce3d4", "page": "#ecf1e5", "ink": "#1d251b", "soft": "#5b6754"}},
    "sakura": {"label": "Sakura", "hue": "#d08a98",
               "dark": {"bg": "#130e10", "page": "#1b1517", "ink": "#f0e6e8", "soft": "#ab9ca0"},
               "light": {"bg": "#e9dbde", "page": "#f4ebed", "ink": "#291d20", "soft": "#6a565a"}},
    "fuji": {"label": "Fuji", "hue": "#9488c6",
             "dark": {"bg": "#100f15", "page": "#17161e", "ink": "#e9e7f1", "soft": "#a29fb2"},
             "light": {"bg": "#dedbe9", "page": "#eceaf3", "ink": "#211f2c", "soft": "#5d5b73"}},
}

ACCENTS = {
    "brass": {"label": "Brass", "dark": "#cdb07a", "light": "#7a653e"},
    "ash": {"label": "Ash", "dark": "#bcb09c", "light": "#6f6656"},
    "clay": {"label": "Clay", "dark": "#bd8984", "light": "#8e4f42"},
    "wisteria": {"label": "Wisteria", "dark": "#8d84b3", "light": "#5f5285"},
    "indigo": {"label": "Indigo", "dark": "#9aa8d2", "light": "#46557f"},
    "sage": {"label": "Sage", "dark": "#a3a985", "light": "#51553c"},
}
DEFAULT = "brass"
# the first, brighter set: a saved pick from it gets its calm partner
OLD = {"amber": "brass", "vermilion": "clay", "plum": "wisteria", "teal": "indigo", "moss": "sage"}

# wrong answers and the streak's "today" square keep brass whatever the accent
WARN = {"dark": "#cdb07a", "light": "#7a653e"}

_HEX = re.compile(r"#[0-9a-fA-F]{6}")
# the overview's checkbox tick: a data URL can't read a CSS variable, so the colour goes in here
_TICK = ("url(\"data:image/svg+xml,%%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%%23%s' "
         "stroke-width='3' stroke-linecap='round' stroke-linejoin='round'%%3E%%3Cpath d='M20 6 9 17l-5-5'/%%3E%%3C/svg%%3E\")")


def pick(look):
    """A valid (palette, accent) from a config `look` dict; anything bad falls back to Sumi and amber."""
    look = look if isinstance(look, dict) else {}
    p = look.get("palette")
    p = p if isinstance(p, str) and p in PALETTES else "sumi"
    a = look.get("accent")
    c = look.get("custom")
    if a == "custom" and isinstance(c, str) and _HEX.fullmatch(c):
        return p, c.lower()
    a = OLD.get(a, a) if isinstance(a, str) else a
    return p, a if isinstance(a, str) and a in ACCENTS else DEFAULT


def saved_custom(look):
    """The saved custom colour as a checked lowercase hex, or "" if there is none or it's junk."""
    c = look.get("custom") if isinstance(look, dict) else None
    return c.lower() if isinstance(c, str) and _HEX.fullmatch(c) else ""


def _rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def _hex(c):
    return "#" + "".join("%02x" % int(min(1, max(0, v)) * 255 + .5) for v in c)


def _lin(c):
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


def _gam(c):
    c = min(1, max(0, c))
    return c * 12.92 if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055


def _lum(h):
    r, g, b = map(_lin, _rgb(h))
    return .2126 * r + .7152 * g + .0722 * b


def ratio(a, b):
    x, y = sorted([_lum(a), _lum(b)])
    return (y + .05) / (x + .05)


def _oklab(h):
    r, g, b = map(_lin, _rgb(h))
    l = (.4122214708 * r + .5363325363 * g + .0514459929 * b) ** (1 / 3)
    m = (.2119034982 * r + .6806995451 * g + .1073969566 * b) ** (1 / 3)
    s = (.0883024619 * r + .2817188376 * g + .6299787005 * b) ** (1 / 3)
    return (.2104542553 * l + .7936177850 * m - .0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + .4505937099 * s,
            .0259040371 * l + .7827717662 * m - .8086757660 * s)


def _from_oklab(L, a, b):
    l = (L + .3963377774 * a + .2158037573 * b) ** 3
    m = (L - .1055613458 * a - .0638541728 * b) ** 3
    s = (L - .0894841775 * a - 1.2914855480 * b) ** 3
    return _hex(map(_gam, (4.0767416621 * l - 3.3077115913 * m + .2309699292 * s,
                           -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s,
                           -.0041960771 * l - .7034186147 * m + 1.7076147010 * s)))


def fit(h, page):
    """h with its OKLab lightness moved away from the page until it reads at 4.5:1."""
    h = h.lower()
    if ratio(h, page) >= 4.5:
        return h
    dark = _lum(page) < .18
    L, a, b = _oklab(h)
    for _ in range(100):
        L += .01 if dark else -.01
        out = _from_oklab(min(1, max(0, L)), a, b)
        if ratio(out, page) >= 4.5:
            return out
    return "#ffffff" if dark else "#000000"


def mix(fg, bg, a):
    """fg laid over bg at opacity a, as #rrggbb (Qt can't blend)."""
    return _hex(f * a + g * (1 - a) for f, g in zip(_rgb(fg), _rgb(bg)))


def _pal(palette):
    return PALETTES.get(palette, PALETTES["sumi"])


def tone(h, ink, t=.3):
    """h with 30% of its colour swapped for the ink's, lightness kept: a dark-mode accent that sits with the paper's ink."""
    L, a, b = _oklab(h)
    _, ia, ib = _oklab(ink)
    return _from_oklab(L, a * (1 - t) + ia * t, b * (1 - t) + ib * t)


def _acc(accent, mode, c):
    """The accent for one palette mode (c): toned towards the ink in dark, where a bright accent glows cold, then fitted to 4.5:1."""
    if accent in ACCENTS:
        h = ACCENTS[accent][mode]
    elif isinstance(accent, str) and _HEX.fullmatch(accent):
        h = accent.lower()
    else:
        h = ACCENTS[OLD.get(accent, DEFAULT) if isinstance(accent, str) else DEFAULT][mode]
    return fit(tone(h, c["ink"]) if mode == "dark" else h, c["page"])


def shown(palette, accent, night):
    """The accent as the page shows it (a custom one fitted to 4.5:1), and its contrast, for the Settings picker's note."""
    m = "dark" if night else "light"
    page = _pal(palette)[m]["page"]
    acc = _acc(accent, m, _pal(palette)[m])
    return {"acc": acc, "ratio": round(ratio(acc, page), 1)}


def paper(palette, night):
    return _pal(palette)["dark" if night else "light"]["page"]


def page_css(palette, accent):
    """The CSS for the page <style id="bento-look">; doubled attribute selectors beat sumi.css in any order."""
    out = []
    for mode, sel, alpha in (("dark", "html[data-sumi][data-sumi]", (".14", ".32")),
                             ("light", "html[data-sumi][data-sumi]:not(.night-mode)", (".13", ".30"))):
        c = _pal(palette)[mode]
        ink = " ".join(str(round(v * 255)) for v in _rgb(c["ink"]))
        v = {"bg": c["bg"], "page": c["page"], "ink": c["ink"], "soft": c["soft"],
             "hair": "rgb(%s / %s)" % (ink, alpha[0]), "rule": "rgb(%s / %s)" % (ink, alpha[1]),
             "acc": _acc(accent, mode, c), "warn": WARN[mode], "paper-ink": c["ink"], "paper-soft": c["soft"]}
        v["tick"] = _TICK % v["acc"][1:]
        out.append(sel + "{" + ";".join("--%s:%s" % kv for kv in v.items()) + "}")
    return "\n".join(out)


def qt_colours(palette, accent, night=True):
    """Colours for the Qt sheets: Browse and Add follow light and dark like the rest (dark in both left a dark Browse
    under a light title bar, 28/12/2026)."""
    m = "dark" if night else "light"
    c = _pal(palette)[m]
    page, ink, acc = c["page"], c["ink"], _acc(accent, m, c)
    return {"page": page, "bg": c["bg"], "ink": ink, "soft": c["soft"], "acc": acc,
            "line": mix(ink, page, .042), "hair": mix(ink, page, .13), "hover": mix(ink, page, .237),
            "main": mix(ink, page, .61), "tree": mix(ink, c["bg"], .054), "sel": mix(acc, page, .2)}


def editor_css(palette, accent, night=True):
    """The --b-* variables editor.css reads, from the same set as the Qt windows."""
    q = qt_colours(palette, accent, night)
    v = {k: q[k] for k in ("page", "bg", "ink", "soft", "hair", "line", "acc")}
    return "html:root[class],html:root{" + ";".join("--b-%s:%s" % kv for kv in v.items()) + "}"


def merge(look, d):
    """The saved `look` with the good keys of a bento:set message laid over it; bad values are dropped."""
    out = dict(look) if isinstance(look, dict) else {}
    p, a, c = d.get("palette"), d.get("accent"), d.get("custom")
    if isinstance(p, str) and p in PALETTES:
        out["palette"] = p
    a = OLD.get(a, a) if isinstance(a, str) else a
    if isinstance(a, str) and (a in ACCENTS or a == "custom"):
        out["accent"] = a
    if isinstance(c, str) and _HEX.fullmatch(c):
        out["custom"] = c.lower()
    return out


# the font pick: the page's --ui, and the one family a Qt sheet can name (Murecho is loaded from fonts/ at start).
# Nothing picked yet falls back to DEFAULT_FONT, just below.
# Kanji go to the first listed font that has them; with none, Windows picks by region, and an English Windows
# without Yu Gothic picked Microsoft YaHei (Chinese forms). So every list ends in Murecho, which Bento ships.
FONTS = {"murecho": None,
         "mincho": ('"Yu Mincho", "Hiragino Mincho ProN", "Noto Serif CJK JP", "MS Mincho", Murecho, serif', "Yu Mincho"),
         "system": ('"Segoe UI", "Yu Gothic UI", Meiryo, "Hiragino Sans", system-ui, Murecho, sans-serif', "Segoe UI")}


def han_fallback(murecho, han="ja"):
    """Fonts Qt windows try for kanji before Windows' own regional pick (QFontDatabase, Qt 6.8+). Chinese: none, so
    Windows' own Chinese fonts draw it."""
    return ["Yu Gothic UI", "Meiryo UI", "Meiryo", "Hiragino Sans", murecho] if han == "ja" else []  # Hiragino: every Mac has it


def han_lang(langs):
    """Which shapes Han characters get in Browse and Add: "zh" when the decks picked in setup are Chinese and none
    Japanese, else "ja" (also with nothing picked yet, as before)."""
    langs = set(langs or ())
    return "zh" if "Chinese" in langs and "Japanese" not in langs else "ja"


def _whole(v, lo, hi):
    return type(v) is int and lo <= v <= hi  # type(): a bool is an int to isinstance


def options(d):
    """The good Round 2 keys of a bento:set message: font, card text size (%), answer timer, daily goal (0 = off),
    the Browse sidebar (trim hides Flags, Card State and Note Types; full keeps all of Anki's groups), the deck list and
    deck page's size (auto fits the window, or a fixed %), and the deck icons shown or hidden."""
    ok = {"font": lambda v: isinstance(v, str) and v in FONTS, "card_size": lambda v: _whole(v, 80, 130),
          "timer": lambda v: v in ("on", "off"), "goal": lambda v: _whole(v, 0, 999), "browse": lambda v: v in ("trim", "full"),
          "page": lambda v: v == "auto" or type(v) is int and v in PAGE_SIZES, "deck_icons": lambda v: v in ("on", "off")}
    return {k: d[k] for k, good in ok.items() if k in d and good(d[k])}


PAGE_SIZES = (90, 100, 115, 130)  # Settings' Page size, besides Auto
DEFAULT_FONT = "system"  # nothing picked yet (or junk): the font Windows uses. Murecho and Mincho are options.


def _pick(font):
    return font if isinstance(font, str) and font in FONTS else DEFAULT_FONT


def font_css(font):
    """--ui for the picked font, in the same doubled selector as page_css. Murecho needs none (sumi.css says it)."""
    f = FONTS[_pick(font)]
    return "\nhtml[data-sumi][data-sumi]{--ui:%s}" % f[0] if f else ""


def qt_font(font, murecho):
    f = FONTS[_pick(font)]
    return f[1] if f else murecho
