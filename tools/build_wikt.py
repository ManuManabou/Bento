"""kaikki.org's English-Wiktionary extract for one language (kaikki.org-dictionary-<Language>.jsonl.gz, CC BY-SA 4.0)
plus wordfreq ranks -> helper/data/<code>.db, the offline popup for that language (helper/wikt_db.py):
e: word -> part of speech, gender, IPA, meanings, stressed form (Russian); f: inflected form -> dictionary form and a
short label (hablo -> hablar, 1st person singular present); r: frequency rank, top 50k.
Run: python -X utf8 tools/build_wikt.py <code> <the .jsonl.gz> [out.db]   (needs pip install wordfreq; data CC BY-SA 4.0)"""
import gzip, json, os, re, sqlite3, sys, unicodedata

SENSES, KEEP = 3, 200_000  # meanings kept per entry; forms kept only when among this many most common words
GENDER = {"masculine": "m", "feminine": "f", "neuter": "n", "common": "c", "common-gender": "c"}  # Swedish says common-gender
HEAD_G = re.compile(r"(?:^|\s)(m|f|n|c)(?=\s|$|,|\))")  # the head line's first gender: fin m or f is m
# the tags a label is made of, in the order they're said; anything else (indicative, table names) is left out
LABEL = ("first-person", "second-person", "third-person", "singular", "plural", "masculine", "feminine", "neuter",
         "nominative", "genitive", "dative", "accusative", "instrumental", "prepositional", "locative", "vocative",
         "definite", "indefinite", "present", "past", "preterite", "imperfect", "perfect", "future", "conditional",
         "subjunctive", "imperative", "infinitive", "participle", "gerund", "comparative", "superlative", "diminutive",
         "formal", "informal", "polite")
SAY = {"first-person": "1st person", "second-person": "2nd person", "third-person": "3rd person"}
SKIP = {"romanization", "table-tags", "inflection-template", "class", "canonical", "hanja", "alternative",
        "obsolete", "archaic", "dialectal", "misspelling", "abbreviation"}
STRESS = "\u0301"
OLD = {"obsolete", "archaic", "dated", "misspelling", "nonstandard", "rare"}
# a pronoun's table lists the other persons too (er, sie under ich): only its own person's forms are its (mich, mir).
# The cases of этот (эта, этой) and dieser are its own, so the table stays
PERSON = {"first-person", "second-person", "third-person"}
NEUTRAL = re.compile(r"[:*_]in(nen)?$")  # Lehrer:in, German's gender-neutral spelling: its forms are Lehrer's
LETTER = re.compile(r"name of the .*letter|letter-case form of|\(the \w+ letter\b|^Audio\b", re.I)  # eta (the Greek letter)  # a, the letter's name; recording notes
DROP = {"name", "prefix", "suffix", "infix", "interfix", "circumfix", "character", "symbol", "punct", "romanization", "phrase", "proverb"}


def LABEL_ANY(tags, order=LABEL):
    tags = set(tags)
    return " ".join(SAY.get(t, t) for t in order if t in tags)


def LABEL_KO(tags):
    """Korean tables tag every ending "formal" or "informal" (speech levels, often wrong for a connective like 먹고):
    the tense and politeness are what's sure."""
    return LABEL_ANY(tags, ("past", "future", "imperative", "polite"))


def gloss(sense):
    g = sense.get("glosses") or sense.get("raw_glosses") or []
    return g[-1] if g else ""  # the last gloss is the sense itself; earlier ones are its heading


def entry(d, code=""):
    """(lemma row or None, [(form, lemma, label, stressed form or "")]) for one kaikki line."""
    word, forms, means, alts, g = NEUTRAL.sub("", d.get("word", "")), [], [], [], ""
    # a tap is one word (Vietnamese words are spaced syllables: học sinh); names and affixes are Wiktionary's, online
    if (word.count(" ") > 3 if code == "vi" else " " in word) or d.get("pos") in DROP:
        return None, []
    label = LABEL_KO if code == "ko" else LABEL_ANY
    stressed = next((f["form"] for f in d.get("forms", ()) if "canonical" in (f.get("tags") or ()) and STRESS in f["form"]), "")
    for s in d.get("senses", ()):
        tags = s.get("tags") or ()
        if s.get("form_of") and "form-of" in tags:
            for f in s["form_of"]:
                # ho is "of avere and (obsolete) havere": kaikki reads the lemma as "avere and"
                # Lehrerin is "feminine of Lehrer:in", the gender-neutral spelling: its word is Lehrer
                to = NEUTRAL.sub("", re.sub(r" (and|or)$", "", (f.get("word") or "").strip()))
                if to and to != word:
                    forms.append((word.lower(), to, label(tags), stressed))
            continue
        to = [a["word"] for a in s.get("alt_of") or () if a.get("word") and a["word"] != word]
        if to and set(tags) & OLD:  # Hauß, an old spelling of Haus: the popup shows Haus
            continue
        if to and " " not in to[0]:  # sono, an alternative form of suono: a pointer, not a meaning
            alts += to
            continue  # (della, "contraction of di la; of the": a meaning of its own)
        m = gloss(s)
        if LETTER.search(m):
            continue
        if m and m not in means:
            means.append(m)
        if not g:  # kaikki sorts the tags, so fin (m or f) would read f: the head line keeps Wiktionary's order
            said = [GENDER[t] for t in tags if t in GENDER]
            head = " ".join(h.get("expansion", "") for h in d.get("head_templates", ())[:1]).replace(word, " ", 1)
            g = (HEAD_G.findall(head) or said)[0] if len(set(said)) > 1 else (said[0] if said else "")
    own = next((set(f.get("tags") or ()) & PERSON for f in d.get("forms", ()) if f.get("form") == word), set())
    for f in d.get("forms", ()):  # the lemma's own table: forms with no page of their own
        tags = set(f.get("tags") or ())
        if d.get("pos") == "pron" and ("error-unrecognized-form" in tags or tags & PERSON != own):
            continue
        if f.get("form") and not tags & SKIP and f["form"] != word and " " not in f["form"]:
            forms.append((f["form"].replace(STRESS, "").lower(), word, label(tags), f["form"] if STRESS in f["form"] else ""))
    if not means:  # only an alternative form: it leads to the word it stands for
        return None, forms + [(word.lower(), a, "alternative form", stressed) for a in alts]
    if not g:  # Russian keeps it on the headword's own form (кни́га: canonical, feminine)
        canon = {t for f in d.get("forms", ()) if "canonical" in (f.get("tags") or ()) for t in f["tags"]}
        g = next((GENDER[t] for t in GENDER if t in canon), "")
    ipa = next((s["ipa"] for s in d.get("sounds", ()) if s.get("ipa")), "")
    return (word, d.get("pos", ""), g, ipa, "; ".join(means[:SENSES]), stressed), forms


def mark(stressed):
    """Where a stressed form's mark sits, as the index of its vowel in the plain word (за́втра: 1), or None.
    A position, not a second copy of the word: Russian's file is 3 MB smaller."""
    i = (stressed or "").replace("\u0300", "").find(STRESS)  # a grave (secondary stress) before it would shift it
    return i - 1 if i > 0 else None


def script(word):
    """The writing system of a word's first letter (CYRILLIC, LATIN, HANGUL...)."""
    c = next((c for c in word if c.isalpha()), "")
    return unicodedata.name(c, " ").split()[0] if c else ""


def build(code, src, out, ranks=None, common=None):
    """ranks: {word: rank} for r; common: words whose forms are worth keeping (None: all)."""
    rows, forms = [], {}
    opener = gzip.open if str(src).endswith(".gz") else open
    with opener(src, "rt", encoding="utf-8") as f:
        for line in f:
            row, fs = entry(json.loads(line), code)
            if row:
                rows.append(row)
            for form, lemma, lab, st in fs:
                if (common is None or form in common) and script(form) == script(lemma):  # not a romanised я (ja)
                    forms.setdefault((form, lemma), (lab, st or None))  # the form's own page (first) beats the lemma's table
    if common is not None:  # a word past the most common ones goes to Wiktionary online, unless a kept form needs it
        need = common | {k[1].lower() for k in forms}
        rows = [r for r in rows if r[0].lower() in need]
    if os.path.exists(out):
        os.remove(out)
    db = sqlite3.connect(out)
    db.execute("create table e (w text, n int, word text, pos text, g text, ipa text, m text, s int, primary key (w, n)) without rowid")
    db.executemany("insert into e values (?, ?, ?, ?, ?, ?, ?, ?)",
                   ((r[0].lower(), i, r[0], *r[1:5], mark(r[5])) for i, r in enumerate(rows)))
    have = {r[0] for r in rows}
    ranks = dict(ranks or {})
    if code in ("ko", "vi"):  # wordfreq counts pieces: a word goes by them (ponytail: a rough rank, not a counted one)
        for w in have:
            lw = w.lower()
            if lw in ranks:
                continue
            if code == "ko" and lw.endswith("하다") and lw[:-2] in ranks:  # 공부하다 by 공부
                ranks[lw] = ranks[lw[:-2]]
            elif code == "ko" and lw.endswith("다") and lw[:-1] in ranks:  # 먹다 by 먹, the stem wordfreq counts
                ranks[lw] = ranks[lw[:-1]]
            elif code == "vi" and " " in lw and all(p in ranks for p in lw.split()):  # học sinh by its rarer syllable
                ranks[lw] = max(ranks[p] for p in lw.split())
    db.execute("create table f (form text, lemma text, label text, s int, primary key (form, lemma)) without rowid")
    is_form = {k[0] for k in forms}  # dies, an alternative form of dieses, itself a form of dieser: kept
    db.executemany("insert into f values (?, ?, ?, ?)", ((*k, v[0], mark(v[1])) for k, v in forms.items()
                                                   if (k[1] in have or v[0] == "alternative form" and k[1].lower() in is_form)
                                                   and (code != "ko" or k[1].lower() in ranks)))  # ko: size
    db.execute("create table r (w text primary key, r int) without rowid")
    db.executemany("insert or ignore into r values (?, ?)", ((w.lower(), r) for w, r in ranks.items()))
    db.commit()
    db.execute("vacuum")
    n = {t: db.execute(f"select count() from {t}").fetchone()[0] for t in ("e", "f", "r")}
    db.close()
    return n


def wordfreq_ranks(code, n=50_000):
    import wordfreq
    return {w: i for i, w in enumerate(wordfreq.top_n_list(code, n), 1) if not re.fullmatch(r"[\d\W_]+", w)}


if __name__ == "__main__":
    code, src = sys.argv[1], sys.argv[2]
    here = os.path.dirname(os.path.abspath(__file__))
    out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(here, "..", "helper", "data", f"{code}.db")
    import wordfreq
    # Korean and Vietnamese: wordfreq counts pieces (먹, học), not the words a dictionary lists, so every word stays
    common = None if code in ("ko", "vi") else set(wordfreq.top_n_list(code, KEEP))
    print(code, build(code, src, out, wordfreq_ranks(code), common), f"{os.path.getsize(out) / 1e6:.1f} MB")
