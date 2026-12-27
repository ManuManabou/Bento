"""Nouns tinted by gender in gendered languages, until you know them (like smart furigana).
Wiktionary is too slow to ask on each card, so genders live in a small cache (user_files/genders.json) and a card
colours only the nouns already in it. Look-ups and a slow background fill over the deck's bold words add to it."""
import json, os, re, threading, time

try:
    from . import reading, wiktionary
except ImportError:  # tests import this folder as top-level modules
    import reading, wiktionary

LANGS = ("Spanish", "French", "German", "Italian", "Portuguese", "Dutch", "Swedish", "Polish", "Russian")
PATH = os.path.join(os.path.dirname(__file__), "user_files", "genders.json")
WORD = re.compile(r"(?<![&\w])(?:[^\W\d_]|́)+")  # not the name in &nbsp; (nor its tail, bsp)
POS = re.compile(r"^===+\s*(Noun|Proper noun|Verb|Adjective|Adverb|Pronoun|Preposition|Conjunction|Interjection|"
                 r"Determiner|Article|Particle|Numeral|Participle|Contraction|Phrase)\s*=+", re.M)
COLOURED = ("m", "f", "n", "c")  # "mf" and "" (asked, no gender) stay plain
_cache, _lock, _started = None, threading.Lock(), set()


def key(word):
    return word.lower().replace("́", "")


def code(wikitext, lang, word=""):
    """Gender to colour by, or "" when the word is mainly something else (French "est" has a noun entry too)."""
    sec = re.search(rf"^=={re.escape(lang)}==\s*$(.*?)(?=^==[^=]|\Z)", wikitext, re.S | re.M)
    first = POS.search(sec.group(1)) if sec else None
    if not first or not first.group(1).lower().endswith("noun"):
        return ""
    return wiktionary.head_info(wikitext, lang, word).get("gender", "")


def genders(lang, path=None):
    """The cache for one language: {key: gender code or ""}. Loaded once."""
    global _cache
    with _lock:
        if _cache is None:
            try:
                with open(path or PATH, encoding="utf-8") as f:
                    _cache = json.load(f)
            except (OSError, ValueError):
                _cache = {}
        return _cache.setdefault(lang, {})


def save(path=None):
    path = path or PATH
    with _lock:  # a copy: the background fill may add a word while the file is written
        snap = {lang: dict(words) for lang, words in (_cache or {}).items()}
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(snap, f, ensure_ascii=False)
        os.replace(path + ".tmp", path)


def learn(word, lang):
    """Ask Wiktionary once for a word's gender and keep it. None when it can't be reached. Network: never on the main thread."""
    g, k = genders(lang), key(word)
    if k in g:
        return g[k]
    try:
        wt = wiktionary._wikitext(word.replace("́", ""))  # page titles have no stress marks
    except (OSError, ValueError):
        return None
    got = code(wt, lang, word)
    with _lock:
        g[k] = got
    return got


def fill(words, lang, pause=1.0, cap=150, waits=(30, 120)):
    """Learn a deck's words gently. Wikimedia answers 429 to fast callers: wait and try again, then give up till next session."""
    n = 0
    for w in dict.fromkeys(w for w in words if WORD.fullmatch(w)):
        if key(w) in genders(lang):
            continue
        if n >= cap:
            break
        g = learn(w, lang)
        for wait in waits:
            if g is not None:
                break
            time.sleep(wait)
            g = learn(w, lang)
        if g is None:
            break
        n += 1
        if n % 20 == 0:
            save()
        time.sleep(pause)
    if n:
        save()


def claim(top, lang):
    """True only the first time per deck per session, so a card shown while the deck's scan still runs doesn't start another."""
    if (lang, top) in _started:
        return False
    _started.add((lang, top))
    return True


def start(words, lang):
    threading.Thread(target=fill, args=(list(words), lang), daemon=True).start()



def after_lookup(word, lang, hits):
    """A look-up in the deck's language: keep that word's gender too (the page is already fetched, so no extra request)."""
    if lang in LANGS and any(h.get("lang") == lang for h in hits or ()) and learn(word, lang) is not None:
        save()
    return hits


def colour(html, lang, known, cache):
    """Card HTML with each cached noun not in known wrapped in <span class="ah-g ah-g-m">. Text only, as reading.annotate.
    cache: {key: gender}, or a function of (word as written, starts a sentence, the word before) (the language's own
    file, wikt_db.gender_of)."""
    if lang not in LANGS or not cache:
        return html
    look = cache if callable(cache) else lambda w, start, prev: cache.get(key(w))
    said = []  # the text so far, outside tags: does a word start a sentence?

    def one(m, piece):
        w = m.group(0)
        before = re.sub(r"&#?\w+;", " ", "".join(said) + piece[:m.start()]).rstrip()  # je&nbsp;bois: je is the word before
        start = not before or before[-1] in ".!?…:\"«»“”¡¿"
        g = look(w, start, "" if start else (WORD.findall(before[-40:]) or [""])[-1])
        return f'<span class="ah-g ah-g-{g}">{w}</span>' if g in COLOURED and key(w) not in known else w

    def text(piece):
        out = WORD.sub(lambda m: one(m, piece), piece)
        said.append(piece)
        return out
    out, last = [], 0
    for m in reading.PART.finditer(html):
        out += [text(html[last:m.start()]), m.group(1)]
        if m.group(1).lower().startswith(("<br", "<div", "<p", "</div", "</p")):
            said.append(".")  # a new line starts a sentence too
        last = m.end()
    return "".join(out + [text(html[last:])])
