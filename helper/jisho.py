"""Look words up on Jisho. Runs off the main thread; raises OSError when offline."""
import json, urllib.parse, urllib.request

API = "https://jisho.org/api/v1/search/words?keyword="


def parse(data: dict, limit: int = 3) -> list:
    out = []
    for h in (data.get("data") or [])[:limit]:
        jp = (h.get("japanese") or [{}])[0]
        reading = jp.get("reading", "")
        word = jp.get("word") or reading
        sense = (h.get("senses") or [{}])[0]
        glosses = (sense.get("english_definitions") or [])[:3]
        if word:
            out.append({"word": word, "reading": reading, "meaning": "; ".join(glosses)})
            if "Particle" in (sense.get("parts_of_speech") or []):
                out[-1]["particle"] = True
    return out


def _get(text):
    req = urllib.request.Request(API + urllib.parse.quote(text), headers={"User-Agent": "bento-helper"})
    with urllib.request.urlopen(req, timeout=8) as r:
        return parse(json.load(r))


KANA = "".join(map(chr, range(0x3041, 0x30FF)))


def _fits(h, q):
    """The hit's kanji stem starts the text: 見る fits 見ました, 映画館 doesn't fit 映画を."""
    w = h["word"]
    stem = w.rstrip(KANA) or w[:-1]
    reading = h.get("reading") or ""
    return q.startswith(stem) or (not q.strip(KANA) and q.startswith(reading[:-1]))


# ponytail: Jisho doesn't undo every verb ending (楽しめる), so trim the end until a hit fits.
# Up to ~7 requests in the worst case. A real deinflector (like Yomitan's rules) if this misses too often.
def lookup(text: str, tail: str = "", bases=()) -> list:
    """text is the tapped word, tail the kana after it in the sentence (見 + ました).
    bases are dictionary forms the page worked out (持っていき → 持つ): the first one Jisho knows wins."""
    for b in bases:
        good = [h for h in _get(b) if h["word"] == b]
        if good:
            return good
    q, first = text + tail[:4], []
    for n in range(len(q), max(len(text) - 3, 0), -1):
        hits = _get(q[:n])
        good = [h for h in hits if _fits(h, q)]
        if good:
            return good
        first = first or hits
    return first
