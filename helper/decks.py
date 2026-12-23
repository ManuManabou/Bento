"""Which subdeck a new card goes to, and which settings a deck gets. Pure, no Anki imports."""
import re

DEFAULTS = {"particle_sub": False, "particle_name": "Particles", "grammar_sub": False, "grammar_name": "Grammar",
            "furigana": "smart", "lookup": "on", "jlpt": "on", "nextbest": "on", "leeches": "on"}
CHOICES = {"furigana": ("off", "smart", "all"), "lookup": ("on", "off"), "jlpt": ("on", "off"), "nextbest": ("on", "off"), "leeches": ("on", "off")}  # anything else is ignored
GENERAL = ("lookup", "nextbest")  # any deck, any subject
JAPANESE = ("furigana", "jlpt", "leeches")  # added for a Japanese deck (on the deck list: once any deck is)
KANA = re.compile(r"[぀-ヿ]")
BOLD = re.compile(r"<(b|strong)\b", re.I)


def is_japanese(notes) -> bool:
    """Most notes have kana somewhere (Chinese has none, so it doesn't count). notes: each note's field text."""
    notes = list(notes)
    return bool(notes) and 2 * sum(bool(KANA.search(n)) for n in notes) >= len(notes)


HAN = re.compile("[㐀-鿿豈-﫿]")
HANGUL = re.compile("[가-힣]")


def guess(notes):
    """'Japanese', 'Chinese', 'Korean' or None, from the script most notes use. Latin-script languages can't be told apart."""
    notes = list(notes)
    most = lambda rx: bool(notes) and 2 * sum(bool(rx.search(n)) for n in notes) >= len(notes)
    return "Japanese" if is_japanese(notes) else "Chinese" if most(HAN) else "Korean" if most(HANGUL) else None


def parents(name):
    """This deck's name, then each deck above it: A::B::C, A::B, A."""
    parts = name.split("::")
    return ["::".join(parts[:i]) for i in range(len(parts), 0, -1)]


def has_targets(notes) -> bool:
    """Sentence cards with a bold target word on most notes: a language deck, so the words panel makes sense."""
    notes = list(notes)
    return bool(notes) and 2 * sum(bool(BOLD.search(n)) for n in notes) >= len(notes)


def gear_keys(japanese) -> tuple:
    """Settings a page carries: the general ones, plus the Japanese ones for a Japanese deck."""
    return GENERAL + (JAPANESE if japanese else ())


def target(deck_name: str, kind: str, cfg: dict):
    """Full subdeck name off the top-level deck, or None when this kind isn't routed."""
    if kind not in ("particle", "grammar"):
        return None
    get = lambda k: cfg.get(k, DEFAULTS[k])
    if not get(kind + "_sub"):
        return None
    parts = [p.strip() for p in str(get(kind + "_name")).split("::") if p.strip()]
    sub = "::".join(parts) or DEFAULTS[kind + "_name"]
    return deck_name.split("::")[0] + "::" + sub


def merge(cfg: dict, d: dict) -> dict:
    """Deck-screen settings into config. Only known keys; "false"/"0" stay off."""
    c = dict(cfg)
    for k, v in d.items():
        if k in CHOICES:
            if v in CHOICES[k]:
                c[k] = v
        elif k in DEFAULTS:
            c[k] = (v is True or str(v).strip().lower() in ("true", "1", "on", "yes")) if k.endswith("_sub") else str(v).strip()[:60]
    return c


LANGS = "bentoDeckLangs"  # {deck id: language}, in the collection's config: it syncs, and each profile has its own


def langs(col, old=None):
    """The languages picked for this collection's decks. They used to live in this computer's add-on config (old:
    shared by every profile, never synced): the first time, the picks for decks that are here move over. Nothing is
    written when there's nothing to move, so a synced copy from the other computer isn't replaced by an empty one."""
    have = col.get_config(LANGS, None)
    if isinstance(have, dict):
        return have
    moved = {d: l for d, l in (old if isinstance(old, dict) else {}).items()
             if str(d).isdigit() and col.decks.get(int(d), default=False)}
    if moved:
        col.set_config(LANGS, moved)
    return moved


def set_langs(col, old, picks):
    col.set_config(LANGS, dict(langs(col, old), **picks))
