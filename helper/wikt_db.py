"""The other study languages offline: data/<code>.db (tools/build_wikt.py, from kaikki.org's English-Wiktionary extract
and wordfreq, CC BY-SA 4.0, see data/WIKT_CREDIT.txt). Meanings, part of speech, gender, IPA, the dictionary form of
an inflected word (hablo -> hablar, 1st person singular present), Russian stress and word frequency.
No file (an older package, or not downloaded yet): every function answers empty, and the popup goes to Wiktionary."""
import functools, re, unicodedata

try:
    from . import dicts, freq, wiktionary
    from .reading import _db
except ImportError:  # tests import this folder as top-level modules
    import dicts, freq, wiktionary
    from reading import _db

CODE = {"Korean": "ko", "Spanish": "es", "French": "fr", "German": "de", "Italian": "it", "Portuguese": "pt",
        "Russian": "ru", "Dutch": "nl", "Swedish": "sv", "Vietnamese": "vi", "Indonesian": "id", "Turkish": "tr", "Polish": "pl"}
STRESS = "\u0301"
EDGE = re.compile(r"^[^\w]+|[^\w\u0301]+$")
# Korean particles a word carries (학교에, 친구들이): tried off the end, longest first, when the whole isn't a word
KO_TAIL = sorted("이 가 은 는 을 를 에 의 도 만 과 와 로 으로 에서 에게 한테 께서 부터 까지 보다 처럼 이나 나 랑 이랑 들 들이 들은 들을 들의 들도 이에요 예요 입니다".split(),
                 key=len, reverse=True)
_paths = {}  # tests point a language at a file of their own


def file(lang):
    return f"{CODE[lang]}.db" if lang in CODE else None


def _where(lang):
    """The file's path as a string, or "" when it isn't here (yet): the caches below go by it, so a download that
    finishes mid-session is picked up."""
    name = file(lang)
    path = name and (_paths.get(lang) or dicts.path(name))
    return str(path) if path and path.is_file() else ""


def _conn(lang):
    where = _where(lang)
    return _db(where) if where else None


def available(lang) -> bool:
    return _conn(lang) is not None


def key(word):
    """How a word is kept: lower case, no stress marks, ’ as '."""
    return unicodedata.normalize("NFC", word.replace(STRESS, "").replace("’", "'")).lower()


def ranks(lang) -> dict:
    """{word: rank}, 1 = most common, for Next best. {} without the file."""
    return _ranks(_where(lang))


@functools.lru_cache(maxsize=8)
def _ranks(where):
    return dict(_db(where).execute("select w, r from r")) if where else {}


def lemmas(word, lang):
    """[(dictionary form, label)] an inflected word comes from; [] when it's no form (or no file)."""
    db = _conn(lang)
    return db.execute("select lemma, label from f where form = ?", (key(word),)).fetchall() if db else []


def lemma(word, lang):
    """The most common dictionary form of word, or word itself (lower case) when it is one or isn't known."""
    return _lemma(_where(lang), key(word))


@functools.lru_cache(maxsize=65536)  # a deck scan asks for every word of every mature sentence
def _lemma(where, k):
    if not where or _rows(where, k):
        return k
    r = _ranks(where)
    ls = [l.lower() for l, in _db(where).execute("select lemma from f where form = ?", (k,))]
    return min(ls, key=lambda l: r.get(l, 10 ** 9)) if ls else k


def base(lang):
    """lemma for this language, for known.tokens, or None without the file."""
    return (lambda w: lemma(w, lang)) if available(lang) else None


def rank(word, lang):
    """A word's rank, an inflected one by its dictionary form's (hablo is as common as hablar)."""
    r = ranks(lang)
    return r.get(key(word)) or r.get(lemma(word, lang))


def _entries(k, lang):
    return _rows(_where(lang), k)


@functools.lru_cache(maxsize=4096)
def _rows(where, k):
    return tuple(_db(where).execute("select word, pos, g, ipa, m, s from e where w = ? order by n", (k,))) if where else ()


def gender_of(word, lang):
    """m, f, n or c for a word that is only a noun, "" otherwise: the card's gender tint, without asking Wiktionary.
    Only a noun: Spanish de is also the letter's name (a feminine noun), and must not tint in every sentence. Written
    as on the card first: German Zeit is the noun, zeit the preposition."""
    k, r = key(word), ranks(lang)
    noun = lambda rows: bool(rows) and all(x[1] == "noun" for x in rows)
    # a form of a common word that isn't a noun reads as that: ha is haber's (not the hectare), son is ser's.
    # ponytail: "common" is the top 2,000; casa stays a house though casar (rank 8,771) has a casa too
    if any(not noun(_entries(key(l), lang)) and r.get(key(l), 10 ** 9) <= 2000 for l, _ in lemmas(k, lang)):
        return ""
    rows = _entries(k, lang) or _entries(lemma(k, lang), lang)
    rows = [x for x in rows if x[0] == word] or rows
    return rows[0][2] if noun(rows) else ""


def stressed(word, lang="Russian"):
    """за́втра for завтра (capital kept), or word as it is: already marked, ё (always stressed) or not in the file."""
    if STRESS in word or "ё" in word.lower() or sum(c in "аеиоуыэюя" for c in word.lower()) < 2:
        return word  # one vowel: nothing to mark (Russian dictionaries leave пью and пить bare)
    k = key(word)
    i = next((s for *_, s in _entries(k, lang) if s is not None), None)
    if i is None:
        i = _form_stress(_where(lang), k)  # го́роде, a form of го́род
    return word if i is None or i >= len(word) else _put(word, i)


def _put(word, i):
    return word[:i + 1] + STRESS + word[i + 1:]


@functools.lru_cache(maxsize=4096)
def _form_stress(where, k):
    if not where:
        return None
    row = _db(where).execute("select s from f where form = ? and s is not null", (k,)).fetchone()
    return row[0] if row else None


def _hit(rows, lang, form=""):
    word, pos, g, ipa, _, s = rows[0]
    means, seen = [], set()
    for row in rows:  # one item per word: the meanings of each part of speech, the first ones first
        for m in row[4].split("; "):
            if m not in seen and len(means) < 3:
                seen.add(m)
                means.append(m)
    g = rows[0][2] if rows[0][1] == "noun" else ""  # beber is a verb, though el beber (a drink) is a noun too
    out = {"word": word, "reading": "", "meaning": "; ".join(means), "lang": lang, "pos": pos,
           "ipa": next((r[3] for r in rows if r[3]), ""), "form": form}
    if s is not None and stressed(word, lang) != word:
        out["shown"] = stressed(word, lang)  # Russian: the headword with its stress mark
    if g:
        out["gender"], out["article"] = wiktionary.GENDERS.get(g, ""), wiktionary.article(lang, g, word)
    r = rank(word, lang)
    out.update(freq=r, band=freq.band(r))
    return {k: v for k, v in out.items() if v not in ("", None)} | {"reading": ""}


def _keys(text, lang, after=""):
    """What to look up, best first: Vietnamese reads on into the next syllables (học sinh); Korean drops a particle."""
    w = EDGE.sub("", text.strip())
    if not w:
        return []
    if lang == "Vietnamese" and after:
        more = re.findall(r"\w+", after)[:3]
        return [" ".join([w] + more[:n]) for n in range(len(more), -1, -1)]
    if lang == "Korean":
        return [w] + [w[:-len(t)] for t in KO_TAIL if w.endswith(t) and len(w) > len(t)]
    return [w]


def lookup(text, lang, after="", limit=3):
    """Popup items shaped like wiktionary.lookup's (plus form, pos, freq). An inflected word gives its dictionary
    form with a label; a word that is both (como: I eat, and like) gives both, the more common first. [] without the file."""
    if not available(lang):
        return []
    r = ranks(lang)
    for raw in _keys(text, lang, after):
        k = key(raw)
        own = _entries(k, lang)
        found = [(own, "")] if own else []
        for l, lab in lemmas(k, lang):
            rows = _entries(key(l), lang)
            if rows and all(rows[0][0] != f[0][0][0] for f in found):
                found.append((rows, f"{raw} · {lab}" if lab else raw))  # as tapped: Häuser, not häuser
        if found:
            found.sort(key=lambda f: r.get(key(f[0][0][0]), 10 ** 9))
            return [_hit(rows, lang, form) for rows, form in found[:limit]]
    return []
