"""Look words up on English Wiktionary (any language except Japanese). Runs off the main thread; raises OSError when offline."""
import json, re, urllib.error, urllib.parse, urllib.request

API = "https://en.wiktionary.org/api/rest_v1/page/definition/"
JA = re.compile("[\u3040-\u30ff\u3400-\u9fff]")


def pick(text: str) -> str:
    """'ja' if the text has kana or CJK ideographs (JMdict), else 'other' (Wiktionary)."""
    return "ja" if JA.search(text) else "other"


def _clean(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", "", html).replace("&nbsp;", " ").split())


def parse(data: dict, hint: str = "", limit: int = 3) -> list:
    """data: {"<lang code>": [{partOfSpeech, language, definitions: [{definition}]}]}."""
    sections = [s for secs in data.values() for s in secs]
    if hint:
        sections.sort(key=lambda s: hint.lower() not in (s.get("language", "").lower(), ))
    out = []
    for s in sections:
        glosses = [g for g in (_clean(d.get("definition", "")) for d in s.get("definitions", [])[:3]) if g]
        if glosses:
            out.append({"word": "", "reading": "", "meaning": "; ".join(glosses), "lang": s.get("language", "")})
    return out[:limit]


def _get(word):
    req = urllib.request.Request(API + urllib.parse.quote(word), headers={"User-Agent": "bento-helper"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {}
        raise


def lookup(text: str, tail: str = "", hint: str = "") -> list:
    # ponytail: no stemming ("ran" -> "run"); Wiktionary often has inflected-form pages, so as-is then lowercase is enough for now.
    for q in dict.fromkeys([text, text.lower()]):
        hits = parse(_get(q), hint)
        if hits:
            return [dict(h, word=q) for h in hits]
    return []
