"""Look words up on English Wiktionary (any language except Japanese, which goes to JMdict). Runs off the main thread; raises OSError when offline."""
import functools, html, json, re, time, urllib.error, urllib.parse, urllib.request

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


def _clean(text: str) -> str:
    """Plain text from a Wiktionary definition: tags gone (an unclosed one too), entities read, and no < or > left,
    since Add to card puts it into the note's HTML."""
    text = html.unescape(re.sub(r"<[^>]*(>|$)", "", text))
    return " ".join(text.replace("<", "").replace(">", "").split())


# a sexual or crude sense next to a word's everyday one (amigo, chaud, спать; "10" online): a learner's first tap
# shouldn't land on it. Kept when it is the only sense there is.
# ponytail: a word list, not Wiktionary's own vulgar/slang tags; the dictionary build could drop tagged senses instead
CRUDE = re.compile(r"\b(sexual\w*|penis|vagina\w*|vulva|anus|anal|genital\w*|testic\w*|horny|randy|fuck\w*|shit\w*|"
                   r"piss\w*|pee|urinat\w*|masturbat\w*|prostitut\w*|whore|slut|erection|semen|arse|copulat\w*|intercourse|"
                   r"sleep with|have sex|sex with)\b", re.I)


def decent(glosses):
    """The glosses without the crude ones, unless that leaves none."""
    return [g for g in glosses if not CRUDE.search(g)] or list(glosses)


def parse(data: dict, hint: str = "", limit: int = 3, only: bool = False) -> list:
    """data: {"<lang code>": [{partOfSpeech, language, definitions: [{definition}]}]}. only: drop languages other than hint."""
    sections = [s for secs in data.values() for s in secs]
    if only:
        sections = [s for s in sections if s.get("language", "").lower() == hint.lower()]
    if hint:
        sections.sort(key=lambda s: hint.lower() not in (s.get("language", "").lower(), ))
    out = []
    for s in sections:
        glosses = decent([g for g in (_clean(d.get("definition", "")) for d in s.get("definitions", [])[:3]) if g])
        if glosses and not (out and all(CRUDE.search(g) for g in glosses)):  # 10's last section is all slang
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


_failed = {}  # page -> when it last failed to load: a slow link isn't asked again for each entry of one lookup
RETRY = 60  # seconds


def _wikitext(word):
    """The page's wikitext (kept once it loads). A page that just failed fails again at once for RETRY seconds, so one
    lookup with three entries plus the gender fill waits on the network once, not four times (8 s each)."""
    if time.monotonic() - _failed.get(word, -RETRY) < RETRY:
        raise OSError("Wiktionary didn’t answer just now")
    try:
        return _wikitext_get(word)
    except OSError:
        _failed[word] = time.monotonic()
        raise


@functools.lru_cache(maxsize=64)  # the pop-up and the gender cache read the same page
def _wikitext_get(word):
    q = urllib.parse.urlencode({"action": "parse", "page": word, "prop": "wikitext", "format": "json", "formatversion": 2})
    req = urllib.request.Request("https://en.wiktionary.org/w/api.php?" + q, headers={"User-Agent": "bento-helper"})
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.load(r).get("parse", {}).get("wikitext", "")


GENDER = re.compile(r"\{\{(?:[a-z-]+-(?:noun|proper noun)\|([^|}]*)|head\|[a-z-]+\|(?:noun|proper noun)\|[^}]*?\bg=([^|}]*))")
KIND = re.compile(r"^(mf|m|f|n|c)(?=$|[-,])")
PRON = re.compile(r"\{\{IPA\|[a-z-]+\|([^|}]+)|\{\{[a-z]{2,3}-(?:pr|IPA|p)[|}]")
GENDERS = {"m": "masculine", "f": "feminine", "n": "neuter", "c": "common", "mf": "masculine or feminine"}
ARTICLES = {"Spanish": {"m": "el", "f": "la"}, "French": {"m": "le", "f": "la"}, "German": {"m": "der", "f": "die", "n": "das"},
            "Italian": {"m": "il", "f": "la"}, "Portuguese": {"m": "o", "f": "a"},
            "Dutch": {"m": "de", "f": "de", "c": "de", "n": "het"}, "Swedish": {"c": "en", "n": "ett"}}


def _template(text, start):
    """The whole {{...}} starting at start, nested templates included."""
    depth, i = 0, start
    while i < len(text) - 1:
        pair = text[i:i + 2]
        depth += (pair == "{{") - (pair == "}}")
        i += 2 if pair in ("{{", "}}") else 1
        if not depth:
            return text[start:i]
    return text[start:]


def head_info(wikitext: str, language: str, word: str = "") -> dict:
    """From one language's section of a Wiktionary page: gender (first noun head), and the first pronunciation:
    ipa when written out ({{IPA|de|[haʊ̯s]}}), else pron, the template that makes it ({{es-pr|...}})."""
    m = re.search(rf"^=={re.escape(language)}==\s*$(.*?)(?=^==[^=]|\Z)", wikitext, re.S | re.M)
    if not m:
        return {}
    sec, out = m.group(1), {}
    for h in GENDER.finditer(sec):
        g = KIND.match(h.group(1) or h.group(2) or "")
        if g:
            out["gender"] = g.group(1)
            break
    # ponytail: Russian heads ({{ru-noun+|...}}) don't say the gender; guess it from the ending (папа would come out wrong)
    if "gender" not in out and language == "Russian" and "{{ru-noun" in sec and word:
        end = word.replace("\u0301", "").lower()[-1:]
        g = "f" if end in "ая" else "n" if end in "оеё" else "" if end == "ь" else "m"
        if g:
            out["gender"] = g
    p = PRON.search(sec)
    if p and p.group(1):
        out["ipa"] = p.group(1).strip()
    elif p:
        out["pron"] = _template(sec, p.start())
    return out


def article(language: str, gender: str, word: str) -> str:
    """der/die/das, el/la...; l' and lo where French or Italian need them (ponytail: French h aspiré gets l')."""
    a = ARTICLES.get(language, {}).get(gender, "")
    w = word.lower()
    if a and language in ("French", "Italian") and re.match("[aeiouàâéèêìîòôùûh]" if language == "French" else "[aeiouàèéìòù]", w):
        return "l'"
    if a == "il" and re.match(r"s[^aeiouy]|z|gn|ps|x|y", w):
        return "lo"
    return a


def _expand(template, title):
    q = urllib.parse.urlencode({"action": "expandtemplates", "text": template, "title": title, "prop": "wikitext",
                                "format": "json", "formatversion": 2})
    req = urllib.request.Request("https://en.wiktionary.org/w/api.php?" + q, headers={"User-Agent": "bento-helper"})
    with urllib.request.urlopen(req, timeout=8) as r:
        html = json.load(r).get("expandtemplates", {}).get("wikitext", "")
    m = re.search(r'class="IPA[^"]*"[^>]*>([^<]+)<', html)
    return m.group(1).strip() if m else ""


def extra(word: str, language: str) -> dict:
    """Gender (with its article) and IPA for the pop-up, or {} when Wiktionary can't be reached.
    Only answers are kept: a failed try (offline) isn't, so the word works again once back online."""
    try:
        return _extra(word, language)
    except (OSError, ValueError):
        return {}


@functools.lru_cache(maxsize=256)
def _extra(word: str, language: str) -> dict:
    info = head_info(_wikitext(word), language, word)
    if "pron" in info:
        info["ipa"] = _expand(info.pop("pron"), word)
    if info.get("gender"):
        info["article"] = article(language, info["gender"], word)
        info["gender"] = GENDERS[info["gender"]]
    return {k: v for k, v in info.items() if v}


def lookup(text: str, tail: str = "", hint: str = "", lang: str = "") -> list:
    """lang: keep only this language's entries (e.g. "Chinese"); hint: just list it first."""
    # ponytail: no stemming ("ran" -> "run"); Wiktionary often has inflected-form pages, so as-is then lowercase is enough for now.
    for q in dict.fromkeys([text, text.lower()]):
        hits = parse(_get(q), lang or hint, only=bool(lang))
        if hits:  # gender and IPA too (Chinese has pinyin over the card instead)
            return [dict(h, word=q, **({} if lang == "Chinese" else extra(q, h["lang"]))) for h in hits]
    if lang == "Chinese":  # simplified pages (汽车) have no definitions, only a pointer to the traditional page (汽車)
        trad = see_also(_wikitext(text))
        if trad and trad != text:
            return [dict(h, word=text) for h in parse(_get(trad), lang, only=True)]
    return []
