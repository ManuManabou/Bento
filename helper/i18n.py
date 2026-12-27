"""Bento's own words in Anki's language, which follows the computer's unless it's changed in Anki's Preferences.
One table per language in words/ (words/ja.json), named by Anki's code. The English text is the key and the fallback:
a language with no table, or a line missing from one, shows English. Pure, no Anki imports. JS gets the same table
as window.bentoWords."""
import json
import pathlib

WORDS = {p.stem: p for p in (pathlib.Path(__file__).parent / "words").glob("*.json")}  # "ja" -> words/ja.json, "zh_TW" -> words/zh_TW.json
LANG = "en"  # set by helper __init__ from Anki's language (use)
_table = {}


def pick(anki_lang):
    """The table for Anki's language: its full code where the country matters (zh_TW, pt_BR), else the language
    ("ja_JP" -> "ja"). "en" when Bento has none for it."""
    full = str(anki_lang or "").replace("-", "_")
    code = full.split("_")[0].lower()
    return full if full in WORDS else code if code in WORDS else "en"


def use(anki_lang):
    global LANG, _table
    LANG = pick(anki_lang)
    _table = json.loads(WORDS[LANG].read_text(encoding="utf-8")) if LANG in WORDS else {}


def table():
    return _table


def t(s, **v):
    """s in Anki's language, with {name} filled in from v. "More @button": a key that needs its own line (the
    heatmap's "More" is a different word in Japanese); the English is the part before " @"."""
    s = _table.get(s) or s.split(" @")[0]
    return s.format(**v) if v else s
