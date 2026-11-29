"""Look words up on English Wiktionary (any language except Japanese, which goes to JMdict). Runs off the main thread; raises OSError when offline."""
import json, re, urllib.error, urllib.parse, urllib.request

API = "https://en.wiktionary.org/api/rest_v1/page/definition/"
KANA = re.compile("[\u3040-\u30ff]")
HAN = re.compile("[\u3400-\u9fff\uf900-\ufaff]")


def pick(text: str, ja_deck: bool = True) -> str:
    """'ja' (JMdict), 'zh' (Wiktionary, Chinese only) or 'other' (Wiktionary).
    Kana is only ever Japanese. Han alone could be either, so the deck decides: \u624b\u7d19 is a letter in Japanese, toilet paper in Chinese."""
    if KANA.search(text):
        return "ja"
    if HAN.search(text):
        return "ja" if ja_deck else "zh"
    return "other"


def _clean(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", "", html).replace("&nbsp;", " ").split())


def parse(data: dict, hint: str = "", limit: int = 3, only: bool = False) -> list:
    """data: {"<lang code>": [{partOfSpeech, language, definitions: [{definition}]}]}. only: drop languages other than hint."""
    sections = [s for secs in data.values() for s in secs]
    if only:
        sections = [s for s in sections if s.get("language", "").lower() == hint.lower()]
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


SEE = re.compile(r"\{\{zh-see\|([^|}]+)")


def see_also(wikitext: str) -> str:
    """The traditional form a simplified Chinese page points to ({{zh-see|汽車}}), or ''."""
    m = SEE.search(wikitext)
    return m.group(1).strip() if m else ""


def _wikitext(word):
    q = urllib.parse.urlencode({"action": "parse", "page": word, "prop": "wikitext", "format": "json", "formatversion": 2})
    req = urllib.request.Request("https://en.wiktionary.org/w/api.php?" + q, headers={"User-Agent": "bento-helper"})
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.load(r).get("parse", {}).get("wikitext", "")


def lookup(text: str, tail: str = "", hint: str = "", lang: str = "") -> list:
    """lang: keep only this language's entries (e.g. "Chinese"); hint: just list it first."""
    # ponytail: no stemming ("ran" -> "run"); Wiktionary often has inflected-form pages, so as-is then lowercase is enough for now.
    for q in dict.fromkeys([text, text.lower()]):
        hits = parse(_get(q), lang or hint, only=bool(lang))
        if hits:
            return [dict(h, word=q) for h in hits]
    if lang == "Chinese":  # simplified pages (汽车) have no definitions, only a pointer to the traditional page (汽車)
        trad = see_also(_wikitext(text))
        if trad and trad != text:
            return [dict(h, word=text) for h in parse(_get(trad), lang, only=True)]
    return []
