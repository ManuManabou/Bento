"""Look words up on Jisho. Runs off the main thread; raises OSError when offline."""
import json, urllib.parse, urllib.request

API = "https://jisho.org/api/v1/search/words?keyword="


def parse(data: dict):
    hits = data.get("data") or []
    if not hits:
        return None
    h = hits[0]
    jp = (h.get("japanese") or [{}])[0]
    reading = jp.get("reading", "")
    word = jp.get("word") or reading
    glosses = ((h.get("senses") or [{}])[0].get("english_definitions") or [])[:3]
    return {"word": word, "reading": reading, "meaning": "; ".join(glosses)} if word else None


def lookup(text: str):
    req = urllib.request.Request(API + urllib.parse.quote(text), headers={"User-Agent": "anki-helper"})
    with urllib.request.urlopen(req, timeout=8) as r:
        return parse(json.load(r))
