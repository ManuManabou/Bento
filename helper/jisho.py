"""Look words up on Jisho. Runs off the main thread; raises OSError when offline."""
import json, urllib.parse, urllib.request

API = "https://jisho.org/api/v1/search/words?keyword="


def parse(data: dict, limit: int = 3) -> list:
    out = []
    for h in (data.get("data") or [])[:limit]:
        jp = (h.get("japanese") or [{}])[0]
        reading = jp.get("reading", "")
        word = jp.get("word") or reading
        glosses = ((h.get("senses") or [{}])[0].get("english_definitions") or [])[:3]
        if word:
            out.append({"word": word, "reading": reading, "meaning": "; ".join(glosses)})
    return out


def _get(text):
    req = urllib.request.Request(API + urllib.parse.quote(text), headers={"User-Agent": "anki-helper"})
    with urllib.request.urlopen(req, timeout=8) as r:
        return parse(json.load(r))


# ponytail: Jisho doesn't undo every verb ending (楽しめる), so trim the end until it matches, 3 tries max.
# A real deinflector (like Yomitan's rules) if this misses too often.
def lookup(text: str) -> list:
    for n in range(len(text), max(len(text) - 3, 0), -1):
        hits = _get(text[:n])
        if hits:
            return hits
    return []
