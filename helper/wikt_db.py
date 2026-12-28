"""The other study languages offline: data/<code>.db (tools/build_wikt.py, from kaikki.org's English-Wiktionary extract
and wordfreq, CC BY-SA 4.0, see data/WIKT_CREDIT.txt). Meanings, part of speech, gender, IPA, the dictionary form of
an inflected word (hablo -> hablar, 1st person singular present), Russian stress and word frequency.
No file (an older package, or not downloaded yet): every function answers empty, and the popup goes to Wiktionary."""
import functools, re, time, unicodedata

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
    finishes mid-session is picked up. Worked out at most every 30 s: a deck scan asks for it per word, and on the
    public layout dicts.path reads dicts.json each time (13,000 words took 6 s)."""
    hit = _seen.get(lang)
    if hit and time.monotonic() - hit[0] < 30 and lang not in _paths:
        return hit[1]
    name = file(lang)
    path = name and (_paths.get(lang) or dicts.path(name))
    where = str(path) if path and path.is_file() else ""
    if lang not in _paths:  # a test's own file is never remembered past the test
        _seen[lang] = (time.monotonic(), where)
    return where


_seen = {}  # lang -> (when, _where's answer)
dicts.done.append(lambda name: _seen.clear())  # a download just finished: look again at once, not in 30 s


def _conn(lang):
    where = _where(lang)
    return _db(where) if where else None


def has_word(lang):
    """A test of whether a word is in this language's file (an entry or a form), or None without the file."""
    where = _where(lang)
    return (lambda w: bool(_rows(where, key(w)) or _of(where, key(w)))) if where else None


def have(lang) -> bool:
    """The file is here: a quick check that never loads it (available() copies it into memory, 0.1-0.25 s)."""
    return bool(_where(lang))


def available(lang) -> bool:
    return _conn(lang) is not None


def key(word):
    """How a word is kept (tools/build_wikt.py low): lower case, no stress marks, ’ as ', ё as е (texts often leave the
    dots off: пошел), Turkish İ as i (lower() would give i and a combining dot, so İstasyona found nothing)."""
    w = unicodedata.normalize("NFC", word.replace(STRESS, "").replace("’", "'")).replace("İ", "i")
    return w.lower().replace("ё", "е")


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
    where = _where(lang)
    return (lambda w: _lemma(where, key(w))) if where else None


def rank(word, lang):
    """A word's rank, an inflected one by its dictionary form's (hablo is as common as hablar)."""
    r = ranks(lang)
    return r.get(key(word)) or r.get(lemma(word, lang))


def _entries(k, lang):
    return _rows(_where(lang), k)


@functools.lru_cache(maxsize=4096)
def _rows(where, k):
    return tuple(_db(where).execute("select word, pos, g, ipa, m, s from e where w = ? order by n", (k,))) if where else ()


def _tidy(rows, raw="", lang=""):
    """A word's rows as a learner wants them: an initialism (A, ME, CE) only when tapped in capitals (one capital
    letter is just a sentence's start: Swedish I morgon is in, not ye), a German noun only when tapped with its
    capital (soll is sollen's, not das Soll), and a little word's grammar before its other senses (tôi is I before
    it's a slave, у is at before it's Wu)."""
    # an initialism that is all there is (tv, ok) stays; one letter alone (Swedish has only I, ye, filed under i) goes,
    # so Wiktionary online answers (i: in)
    caps = len(raw) > 1 and raw.isupper()
    rows = [x for x in rows if not x[0].isupper() or caps] or ([] if len(raw) == 1 else list(rows))
    rows = [x for x in rows if not (lang == "German" and x[0][:1].isupper() and raw[:1].islower())]
    # only for a short word: teman (friend), sini (here) and bộ (a set) are longer, or have a particle sense only
    return tuple(sorted(rows, key=lambda x: not (len(x[0]) <= 3 and x[1] in ("article", "det", "pron", "prep", "conj"))))


def _short(k, lang, rows):
    """mi and tu are filed as short forms of mío and tuyo, next to the Greek letter: a word with no little-word row
    of its own takes its long form's (mi: my)."""
    if not rows or any(x[1] in FUNCTION for x in rows):  # hay has no rows: it's haber's, not ay's
        return rows
    alt = [x for l, lab in lemmas(k, lang) if lab == "alternative form" for x in _entries(key(l), lang) if x[1] in FUNCTION]
    return tuple((rows[0][0] if rows else k,) + x[1:] for x in alt) + tuple(rows)


def _article(k, lang):
    """(rows, label) of the article a word is a form of, one or two steps on (les: la, then le), or None."""
    for l, lab in lemmas(k, lang):
        # only by gender or number (la is le's feminine): not a pronoun table's (Swedish mig is listed under de), nor
        # a spelling (Dutch is is also 's, a way to write een)
        if "person" in lab or not re.search(r"masculine|feminine|neuter|plural|singular|definite", lab):
            continue
        for l2 in [l] + [x for x, _ in lemmas(l, lang)]:
            rows = _entries(key(l2), lang)
            if any(x[1] == "article" for x in rows):
                return tuple(sorted(rows, key=lambda x: x[1] != "article")), lab
    return None


def _nounish(word, lang):
    """A noun or adjective comes next (la gare, het station), so the word before it is an article, not a pronoun."""
    k = key(word)
    if lang == "German" and word[:1].isupper() and any(x[0] == word and x[1] == "noun" for x in _entries(k, lang)):
        return True  # das Essen (a noun), not essen (to eat): German writes its nouns with a capital
    own = _entries(k, lang)[:1] or next((_entries(key(l), lang)[:1] for l, _ in lemmas(k, lang) if _entries(key(l), lang)), ())
    return bool(own) and own[0][1] in ("noun", "adj", "num")


def _jamo(lemma, form):
    """How many letters a Korean verb's stem shares with a form of it: 마셔요 is 마시다's (3), not 말다's (2)."""
    a, b = unicodedata.normalize("NFD", lemma[:-1] if lemma.endswith("다") else lemma), unicodedata.normalize("NFD", form)
    return next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))


def gender_of(word, lang, start=False, prev=""):
    """m, f, n or c for a word whose main entry is a noun, "" otherwise: the card's gender tint, without asking
    Wiktionary (letter names, like Spanish de's, are left out of the file, so de doesn't tint every sentence). Written
    as on the card first: German Zeit is the noun, zeit the preposition. start: the word begins a sentence, so its
    capital says nothing (Heute, Morgen there are the adverbs). prev: the word before it, if any."""
    where, k = _where(lang), key(word)
    if len(k) < 3 or not where:  # г (год's abbreviation), qu (que cut short): too short to be sure
        return ""
    r, noun = _ranks(where), lambda rows: bool(rows) and all(x[1] == "noun" for x in rows)
    of = _of(where, k)
    # a verb form of a very common verb reads as that: ha is haber's (not the hectare), fait faire's, quero querer's.
    # ponytail: "very common" is the top 300; huis (huizen, 1,384) and Tag (tagen, 608) stay nouns, and a gerund with
    # a gender is the noun itself (das Leben)
    if any(VERBISH.intersection(lab.split()) and not GENDER_OF.keys() & set(lab.split())
           and r.get(key(l), 10 ** 9) <= 300 and not noun(_rows(where, key(l))) for l, lab in of):
        return ""
    def main(l):  # the lemma's main part of speech, as written (cette is ce's, the determiner, not CE's)
        rows = _rows(where, key(l))
        return ([x for x in rows if x[0] == l] or rows or [("", "")])[0][1]
    if any(main(l) in FUNCTION or any(main(l2) in FUNCTION for l2, _ in _of(where, key(l))) for l, _ in of):
        return ""  # une, mina, cette: forms of un, min and ce (a, my, this); mis: of mi, itself mío's
    # also a verb's person form (bebo, bois, estudio, gosto): the verb when it is the more common word, starts the
    # sentence ("Estudio español", I study) or follows a pronoun (Je bois, Eu gosto, Ik werk). Ranks alone can't
    # tell: Dutch boeken is also the books, so it ranks high
    verbs = [r.get(key(l), 10 ** 9) for l, lab in of if "person" in lab and main(l) == "verb"]
    # the word before: an article (de, una, la, which are un's and le's) makes it a noun; a pronoun (je, eu, ik) a verb.
    # Its dictionary form counts only as an article: ik's table rows point at haar and jouw (possessives)
    own = {x[1] for x in _rows(where, key(prev))} if prev else set()
    art = own & {"det", "article"} or prev and any(main(l) == "article" for l, _ in _of(where, key(prev)))
    pron = "pron" in own and not art
    if verbs and not art and (start or pron or min(verbs) < r.get(k, 10 ** 9)):  # una pregunta: a noun
        return ""
    rows = _rows(where, k)
    if rows:
        if start:  # Heute or heute? Only a word that is nothing but a noun (Kaffee) tints there
            return rows[0][2] if noun(rows) else ""
        rows = [x for x in rows if x[0] == word] or rows  # as written: German Zeit, not zeit
        # cada mañana, la mañana: the noun, not the adverb. Only after a word that is mainly an article or determiner
        # (not muito, den, a), for a word with no verb or adjective entry (not interessante, jantar, dire, bien) and
        # mostly a noun (mañana: two noun entries to one adverb; not le plus, lo menos, la prima volta, o mais)
        n = [x for x in rows if x[1] == "noun" and x[2]]
        if (art and main(prev) in ("article", "det") and not any(x[1] in ("verb", "adj") for x in rows)
                and 2 * len(n) > len(rows)):
            return n[0][2]
        if any(x[1] in NOT_NOUN for x in rows):  # pas, ska, meer: mostly the adverb, verb or pronoun
            return ""
        return rows[0][2] if rows[0][1] == "noun" else ""  # the main entry (Tag is also "hello", maison also "homemade")
    # no entry of its own: profesora is a feminine form of profesor, casas a plural of casa. Every word it could come
    # from must be a noun (были is быть's, not быль's), and a lower-case German word is no noun's form (anderen)
    nouns = [(l, lab) for l, lab in of if main(l) == "noun" and not VERBISH.intersection(lab.split())
             and not (l[:1].isupper() and word[:1].islower())]  # lär is lära's present: the verb, not the noun
    # ponytail: a rare verb doesn't count (casas is casa's, though casar has a casas too): top 2,000 does
    if not nouns or any(main(l) != "noun" and r.get(key(l), 10 ** 9) <= 2000 for l, _ in of):
        return ""
    if r.get(k, 10 ** 9) * 20 < r.get(key(nouns[0][0]), 10 ** 9):  # nei (in the) is far more common than neo (a mole)
        return ""
    l, lab = nouns[0]
    if any("person" in b and main(a) == "verb" and r.get(key(a), 10 ** 9) < r.get(key(l), 10 ** 9) for a, b in of):
        return ""  # piove: piovere's, not the rare plural of piova
    return next((GENDER_OF[g] for g in GENDER_OF if g in lab), "") or _rows(where, key(l))[0][2]


@functools.lru_cache(maxsize=8192)
def _of(where, k):
    return tuple(_db(where).execute("select lemma, label from f where form = ?", (k,))) if where else ()


GENDER_OF = {"masculine": "m", "feminine": "f", "neuter": "n"}
VERBISH = {"person", "participle", "infinitive", "gerund", "imperative", "past", "present", "preterite", "imperfect",
           "subjunctive", "future", "conditional"}
TENSE = VERBISH - {"person"}  # a verb form's label: Spanish nada is nadar's "3rd person singular present"
FUNCTION = {"det", "article", "pron", "prep", "conj", "particle", "num", "contraction", "postp"}
NOT_NOUN = FUNCTION | {"adv", "verb", "aux"}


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
        for m in wiktionary.decent(row[4].split("; ")):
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
    if lang == "Vietnamese" and after:  # only up to a comma or full stop: "học, sinh nhật" isn't học sinh
        more = re.findall(r"\w+", re.split(r"[^\w\s]", after, maxsplit=1)[0])[:3]
        return [" ".join([w] + more[:n]) for n in range(len(more), -1, -1)]
    if lang == "Korean":
        return [w] + [w[:-len(t)] for t in KO_TAIL if w.endswith(t) and len(w) > len(t)]
    out = [w]
    if lang == "Turkish" and "I" in w:  # Işık: a Turkish capital I is ı, which key would read as i
        out.append(w.replace("I", "ı"))
    if lang in ("French", "Italian") and re.search(r"\w['’]\w", w):  # l'école, dell'acqua: the word after the elision
        out.append(re.split(r"['’]", w, maxsplit=1)[1])
    return out


def lookup(text, lang, after="", limit=3, found=False, before=None):
    """Popup items shaped like wiktionary.lookup's (plus form, pos, freq). An inflected word gives its dictionary
    form with a label; a word that is both (como: I eat, and like) gives both, the more common first. [] without the file.
    found: (the text found, hits) instead, since that can be more than the tapped word (học sinh) or less (학교 in 학교에)."""
    if not available(lang):
        return ("", []) if found else []
    r = ranks(lang)
    def rk(rows):  # Korean 저는 (저 + 는), a pronoun with no rank of its own: its stem's, so it beats 절다's form 저는.
        k = key(rows[0][0])  # Only a pronoun: 사는 (사다, 살다) is not "사 with 는"
        return r.get(k) or (lang == "Korean" and rows[0][1] == "pron" and next(
            (r[k[:-len(t)]] for t in KO_TAIL if k.endswith(t) and k[:-len(t)] in r), None)) or 10 ** 9
    # the text before: after a pronoun (Je bois) or as a sentence's first word in the 1st person (Estudio), a verb form
    # goes first, as gender_of reads it
    b = (before or "").rstrip()  # None: not known ("" is a sentence's first word)
    start = before is not None and (not b or b[-1] in ".!?…:\"«»“”¡¿")
    prev = "" if start else (re.findall(r"(?:[^\W\d_]|\u0301)+", b[-40:]) or [""])[-1]
    # a pronoun as gender_of reads one: la, una, het are articles first (la casa is a noun), je, eu, ik pronouns
    where = _where(lang)
    own = {x[1] for x in _rows(where, key(prev))} if prev else set()
    art = own & {"det", "article"} or prev and any((_rows(where, key(l)) or (("", ""),))[0][1] == "article" for l, _ in _of(where, key(prev)))
    pron = "pron" in own and not art
    aux = prev and any(r.get(key(l), 10 ** 9) <= 300 and (_rows(where, key(l)) or (("", ""),))[0][1] == "verb" for l, _ in _of(where, key(prev)))
    for raw in _keys(text, lang, after):
        k = key(raw)
        own = _tidy(_short(k, lang, _entries(k, lang)), raw, lang)
        hits = [(own, "")] if own else []
        ls = lemmas(k, lang)
        # Dutch We is filed under every pronoun of the table (ik, jij, zijn...): only those it is that person of
        table = {lab for lab in {b for _, b in ls} if "person" in lab and sum(b == lab for _, b in ls) >= 3}
        fit = {l for l, _ in ls if table & {b for _, b in lemmas(l, lang)}}
        # the subject one of those: wij (we), not ons (us); zij (she), not haar. ponytail: reads Wiktionary's wording
        fit = {l for l in fit if any("subjective" in x[4] for x in _entries(key(l), lang))} or fit
        for l, lab in ls:
            if lab in table and fit and l not in fit:
                continue
            # dies → dieses → dieser: an alternative form of a form, one step more
            rows = _entries(key(l), lang) or next((r2 for l2, _ in lemmas(l, lang) if (r2 := _entries(key(l2), lang))), ())
            rows = _tidy(_short(key(l), lang, rows), raw)  # jahre is Jahr's: the capital rule is for the tapped word
            # a little word is itself, not another's form: Nous is we (not je's plural), het is it (not hij's)
            if own and own[0][1] in ("pron", "det", "article") and any(x[1] in ("pron", "det", "article") for x in rows):
                continue
            # German person tables list each pronoun under the others (ich under wir, uns under ich): a pronoun's own
            # entry is enough, and a form goes only under the pronoun of its number (uns: wir, not ich). A pronoun's own
            # entry also drops every other person form: Dutch Hij is not under zijn, Swedish Jag not under min or din
            # (a real verb form stays: Ella nada is nadar's, Мой руки мыть's, its label names a tense or mood). Past
            # the pronoun's own entry, a rare word is noise too: mig is not miga's (to pee), Hon not ho's
            mine, said = own and own[0][1] == "pron", TENSE & set(lab.split())
            if mine and "person" in lab and not (said and any(x[1] == "verb" for x in rows)):
                continue
            if mine and (r.get(key(l)) is None or r[key(l)] > 5000 and not said):
                continue
            if own and len(l) == 1 and l.isupper():  # German es is a word, not the plural of the letter E
                continue
            if rows and rows[0][1] == "pron" and "person" in lab:
                other = "singular" if "plural" in lab else "plural" if "singular" in lab else None
                if other and any(other in l2 and "nominative" in l2 for _, l2 in lemmas(l, lang)):
                    continue
            if rows and all(rows[0][0] != f[0][0][0] for f in hits):
                # a bare spelling (Swedish och, also a way to write att) comes after the word's own entry
                # at a sentence's start only over a noun (Estudio español), never over como or que
                # never a rare verb (каждый день is a day, not деть's imperative); and a form of to be, to have or
                # to do (rank 100 or better) over a noun or adjective spelled alike (est is être's, not east)
                rl = r.get(key(l), 10 ** 9)
                # after a pronoun a tense counts too (Swedish verbs have no persons: Jag vill is vilja's, Vi går gå's); a
                # participle after a form of have or be (ho visto) is one. The top-verb rule needs a real form label (every
                # German verb lists haben with none) and never runs in Korean (말, 안, 알 are nouns, not 말다, 알다)
                said = "person" in lab or TENSE & set(lab.split())
                verb = any(x[1] == "verb" for x in rows) and rl <= 5000 and (
                    pron and said or start and "1st person singular" in lab and own and own[0][1] == "noun"
                    or rl <= 100 and said and not ("participle" in lab and "plural" in lab) and lang != "Korean" and own and all(x[1] in ("noun", "adj", "verb") for x in own) and not art
                    or "participle" in lab and aux)
                if verb:  # Swedish få is few too: as a verb here, its verb senses first
                    rows = tuple(sorted(rows, key=lambda x: x[1] != "verb"))
                hits.append((rows, f"{raw} · {lab}" if lab else raw, bool(own) and not lab, verb, bool(art) and "person" in lab))  # as tapped: Häuser
        if not hits and lang == "German" and _entries(k, lang):  # herr written small, with nothing else: still Herr
            hits = [(_entries(k, lang), "")]
        # before a noun (la gare, les jours, het station) a word that is also an article's form is that article
        nxt = re.findall(r"[^\W\d_]+", after)[:1]
        if hits and not any(x[1] in ("article", "det") for x in own) and nxt and _nounish(nxt[0], lang) \
                and (a := _article(k, lang)):
            hits = [(a[0], f"{raw} · {a[1]}" if a[1] else raw, False, True)] + [f for f in hits if f[0][0][0] != a[0][0][0]]
        elif hits and hits[0][0] is own and nxt and _nounish(nxt[0], lang):  # Das Essen: das's article row first
            hits[0] = (tuple(sorted(own, key=lambda x: x[1] not in ("article", "det"))),) + hits[0][1:]
        if hits:
            # by how common each word is; the tapped word's own entry only when written alike (va is aller's, not VA's)
            alike = {raw, raw.lower(), raw.capitalize()}
            n = {id(f): rk(f[0]) for f in hits}
            forms = [f for f in hits if f[1]]
            if lang == "Korean" and len(forms) > 1:  # one form, several verbs: the one whose stem it keeps, then the commonest
                j = {id(f): _jamo(f[0][0][0], raw) for f in forms}
                n.update({id(f): n[id(f)] + (max(j.values()) - j[id(f)]) * 10 ** 6 for f in forms})
            # a spelling (is as a way to write eens, ma as moja's) after a real form of a word (zijn, mieć), even one
            # put last after an article (Het is: het is an article's form too)
            if lang != "Korean" and any(f[1] and TENSE & set(f[1].split()) | {"person"} & set(f[1].split()) for f in forms):
                n.update({id(f): n[id(f)] + 10 ** 10 for f in forms if f[1].endswith("alternative form")})
            # after an article (die Fahrt) a verb's person form goes last: the noun is meant
            hits.sort(key=lambda f: n[id(f)] - 10 ** 12 if f[3:] and f[3] else 10 ** 9 + 1 if f[4:] and f[4] else 10 ** 9 - 1 if f[2:] and f[2] else
                      n[id(f)] if f[1] or any(x[0] in alike for x in f[0]) else 10 ** 9)
            hits = [_hit(rows, lang, form) for rows, form, *_ in hits[:limit]]
            return (raw, hits) if found else hits
    return ("", []) if found else []
