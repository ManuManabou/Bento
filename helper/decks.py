"""Which subdeck a new card goes to, and which settings a deck gets. Pure, no Anki imports."""
import re

try:
    from .i18n import t
except ImportError:  # tests import this folder as top-level modules
    from i18n import t

DEFAULTS = {"particle_sub": False, "particle_name": "Particles", "grammar_sub": False, "grammar_name": "Grammar",
            "furigana": "smart", "lookup": "on", "jlpt": "on", "nextbest": "on", "leeches": "on",
            # Settings' Word help, Readings and Deck page rows (theme/settings.js): each part of the help can go
            "underline": "on", "freq": "on", "known": 21, "pinyin": "on", "tones": "on", "tone_colour": "off",
            "stress": "on", "gender": "on", "mixup": "on"}
ON_OFF = ("on", "off")
KNOWN_DAYS = (7, 14, 21, 30)  # Known after: days out a card has to be before its words count as known
CHOICES = {"furigana": ("off", "smart", "all"), "lookup": ON_OFF, "jlpt": ON_OFF, "nextbest": ON_OFF, "leeches": ON_OFF,
           "underline": ON_OFF, "freq": ON_OFF, "known": KNOWN_DAYS, "pinyin": ON_OFF, "tones": ON_OFF, "tone_colour": ON_OFF,
           "stress": ON_OFF, "gender": ON_OFF, "mixup": ON_OFF}  # anything else is ignored
# any deck, any subject. The reading ones only change a deck in their language (helper/reading.py, gender.py)
GENERAL = ("lookup", "nextbest", "underline", "freq", "known", "pinyin", "tones", "tone_colour", "stress", "gender")
JAPANESE = ("furigana", "jlpt", "leeches", "mixup")  # added for a Japanese deck (on the deck list: once any deck is)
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


def lang_name(lang):
    """A language's name in Bento's language, for messages. The English name stays what's stored; one typed in shows as typed."""
    return {"Japanese": t("Japanese"), "Chinese": t("Chinese"), "English": t("English"), "Korean": t("Korean"), "Spanish": t("Spanish"), "French": t("French"), "German": t("German"), "Italian": t("Italian"), "Portuguese": t("Portuguese"), "Russian": t("Russian"), "Dutch": t("Dutch"), "Swedish": t("Swedish"), "Vietnamese": t("Vietnamese"), "Indonesian": t("Indonesian"), "Turkish": t("Turkish"), "Polish": t("Polish")}.get(lang, lang)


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


# + deck id: that deck's language, in the collection's config, so it syncs and each profile has its own. One key per
# deck: Anki syncs config key by key, so picks made on two computers before a sync both survive
LANG = "bentoLang:"


def move(col, old):
    """Picks used to live in this computer's add-on config (old: shared by every profile, never synced). Those for decks
    that are here and have no pick yet move over; a pick already in the collection (one synced from the other
    computer, say) is never replaced."""
    for d, l in (old if isinstance(old, dict) else {}).items():
        if str(d).isdigit() and col.get_config(LANG + str(d), None) is None and col.decks.get(int(d), default=False):
            col.set_config(LANG + str(d), l)


def lang(col, did):
    """The language picked for this one deck, "" for not a language deck, None when nothing's picked."""
    return col.get_config(LANG + str(did), None)


def langs(col, old=None):
    """{deck id: language} for every deck with a pick."""
    move(col, old)
    return {k[len(LANG):]: v for k, v in col.all_config().items() if k.startswith(LANG)}


def set_langs(col, picks):
    for d, l in picks.items():
        col.set_config(LANG + str(d), l)
