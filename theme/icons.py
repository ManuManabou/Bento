"""Deck icons: Bento's own line icons (icons.json), one per deck id, kept in the config's "icons" map."""
import json
import os

_data = []


def data():
    """The icon set: {"groups": [[name, [key, ...]]], "names": {key: label}, "icons": {key: inner svg}}. Read once."""
    if not _data:
        with open(os.path.join(os.path.dirname(__file__), "icons.json"), encoding="utf-8") as f:
            _data.append(json.load(f))
    return _data[0]


def parse(msg):
    """'bento:icon:<did>:<key>' -> (did, key); an empty key clears the icon. None for anything else (bad id, unknown key)."""
    parts = msg.split(":")
    if len(parts) != 4 or parts[:2] != ["bento", "icon"] or not parts[2].isascii() or not parts[2].isdigit():
        return None
    if parts[3] and parts[3] not in data()["icons"]:
        return None
    return parts[2], parts[3]


def apply(saved, did, key):
    """The icons map after a pick: the key is set on the deck, or the deck's entry goes when the key is empty."""
    out = {k: v for k, v in (saved if isinstance(saved, dict) else {}).items() if k != did}
    if key:
        out[did] = key
    return out


def shown(saved):
    """The saved map, minus anything that isn't a deck id with a known icon (a hand-edited config can't break the page)."""
    icons = data()["icons"]
    return {k: v for k, v in (saved if isinstance(saved, dict) else {}).items()
            if isinstance(k, str) and k.isascii() and k.isdigit() and isinstance(v, str) and v in icons}
