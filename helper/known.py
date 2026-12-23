"""Words you already know: taught by mature notes. Pure parsing + one cached collection query."""
import os
import re
import threading
import time

try:
    from . import freq, grammar, notes
except ImportError:  # tests import this folder as top-level modules
    import freq, grammar, notes

BOLD = re.compile(r"<(b|strong)\b[^>]*>(.*?)</\1>", re.I | re.S)
RT = re.compile(r"<rt\b.*?</rt>|<rp\b.*?</rp>", re.I | re.S)
QUERY = 'prop:ivl>=21'  # any note type: notes.fields finds the sentence and meaning
WORDY = re.compile(r"[ぁ-ヿ㐀-鿿A-Za-z0-9]")
KANJI = re.compile(r"[㐀-鿿々]")
HIRA = re.compile(r"[ぁ-ゖ]")
KANA = re.compile(r"[ぁ-ヿ]")  # a sentence with no kana is not Japanese (a Chinese card, say), so it stays out of the Japanese counts
ENDS = "るいうくすつぬぶむぐ"  # dictionary-form endings: 食べ(た) -> 食べる, 書(いた) -> 書く
USER = os.path.join(os.path.dirname(__file__), "user_files", "known.txt")


def words_from_fields(front: str, back: str) -> set:
    out = set()
    for m in BOLD.finditer(RT.sub("", front or "")):
        w = notes._text(m.group(2))
        if w and WORDY.search(w):
            out.add(w)
    for line in notes.BR.split(back or ""):
        m = notes._row(line)
        if m:
            out.add(m.group(1))
    return out


# A: sentence mining picks sentences where only the target is new, so the rest of a mature sentence is known.
# ponytail: greedy longest match against the frequency list, rough on conjugations; MeCab would be exact but is a heavy install.
def sentence_words(front: str, vocab, longest=8) -> set:
    text = plain(front)
    out, i = set(), 0
    while i < len(text):
        for n in range(min(longest, len(text) - i), 0, -1):
            s = text[i:i + n]
            stems = [s + e for e in ENDS] if KANJI.search(s) else []
            cands = stems + [s] if HIRA.match(text[i + n:i + n + 1]) else [s] + stems
            hit = next((c for c in cands if c in vocab and WORDY.search(c)), None)
            if hit:
                out.add(hit)
                i += n
                break
        else:
            i += 1
    return out


# Next best card: a new card whose only unknown word is its own target (i+1). The back's rows give the
# dictionary form, so a bold 諦め on the front isn't counted apart from 諦める.
def unknown(front: str, back: str, known, vocab) -> set:
    return (words_from_fields("", back) | sentence_words(front, vocab)) - known


def rank(front: str, back: str, vocab, miss=10 ** 9) -> int:
    """Next best order: how common the card's target word is (1 = most). No target or off the list sorts last."""
    return min((vocab.get(w) or miss for w in words_from_fields(front, back)), default=miss)


# C: words more common than nearly all the words you mine are ones you already knew.
def frontier(target_ranks, pct=0.1, min_n=30) -> int:
    """Rank above which words count as known: the pct-th percentile of your mined words. 0 = too few cards to guess."""
    r = sorted(x for x in target_ranks if x)
    return r[int(len(r) * pct)] if len(r) >= min_n else 0


# Decks that aren't Japanese: no frequency list or dictionary forms, so a word is known when its units are.
# A unit is one Han character (Chinese has no spaces) or one word between spaces and punctuation.
# ponytail: Chinese by character, not word; a segmenter (jieba) would be exact but is a heavy install.
TOK = re.compile(r"[㐀-鿿]|(?:(?![㐀-鿿])[^\W\d_])+")


def tokens(text: str) -> set:
    return set(TOK.findall((text or "").lower()))


def lang_known(mature) -> tuple:
    """mature: [(front, back)] of a deck's mature notes -> (target words, known units). A mature sentence is known all through (A)."""
    targets, toks = set(), set()
    for front, back in mature:
        targets |= words_from_fields(front, back)
        toks |= tokens(plain(front))
    return targets, toks


def lang_unknown(front: str, back: str, toks) -> set:
    """New words on a card: bold targets with an unknown unit, plus unknown units in the rest of the sentence."""
    targets = {w for w in words_from_fields(front, back) if not tokens(w) <= toks}
    return targets | (tokens(plain(BOLD.sub(" ", front or ""))) - toks)


# B: "I know this" in the popup. Kept in user_files so Anki keeps it across add-on updates.
def user_words(path=USER) -> set:
    try:
        with open(path, encoding="utf-8") as f:
            return {l.strip() for l in f if l.strip()}
    except OSError:
        return set()


def mark_known(word, path=USER):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(word.strip() + "\n")


_cache = (0.0, None, set(), set())  # (time, collection, words, grammar labels seen)
_lock = threading.Lock()  # one scan at a time; a second caller waits, then reads the fresh cache


def plain(front: str) -> str:
    return notes._text(notes.BR.sub(" ", RT.sub("", front or "")))


# ponytail: recomputed at most every 30 min, so a card that turns mature mid-session shows as new until then.
# Scans every mature note (a few thousand is fast); keep a per-note cache if the collection gets huge.
def fresh(col) -> bool:
    return _cache[1] is col and time.time() - _cache[0] < 1800


def _scan(col):
    with _lock:
        return (_cache[2], _cache[3]) if fresh(col) else _rescan(col)


# Each note's words, kept per note and on disk, so a scan or a deck page only reads the notes that changed since.
# Reading every sentence again took ~3 s at start and ~2 s on every deck page, and held the collection all that time.
NOTE_CACHE = os.path.join(os.path.dirname(__file__), "user_files", "note_words.json")
_VER = 1  # bump when what's stored per note changes
_notes = {}  # nid -> [mod, kana?, targets, back words, sentence words, grammar labels]; [mod] when the note has no sentence
_nver = [None]  # data the entries were made from: (_VER, frequency list time, grammar list time)
_nlock = threading.Lock()


def _mtime(path):
    """A data file's time, 0 when it's missing: no frequency list is allowed (freq.table falls back to JMdict)."""
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0


def _data_version():
    return [_VER, _mtime(freq.PATH), _mtime(grammar.DATA)]


def note_words(col, nids, path=NOTE_CACHE) -> dict:
    """{nid: entry} for these notes (see _notes), from the cache when the note's mod time is unchanged."""
    with _nlock:
        ver = _data_version()
        if _nver[0] is None:  # first call: the copy on disk, if it was made from the same data
            try:
                import json
                with open(path, encoding="utf-8") as f:
                    d = json.load(f)
                if d.get("ver") == ver:
                    _notes.update({int(k): v for k, v in d["notes"].items()})
            except (OSError, ValueError, KeyError, AttributeError):
                pass
            _nver[0] = ver
        elif _nver[0] != ver:  # the add-on's word or grammar list changed: every entry is stale
            _notes.clear()
            _nver[0] = ver
        if not nids:
            return {}
        ids = ",".join(str(int(n)) for n in nids)
        mods = dict(col.db.all(f"select id, mod from notes where id in ({ids})"))
        miss = [n for n, m in mods.items() if n not in _notes or _notes[n][0] != m]
        if miss:
            vocab, points, names = freq.table(), grammar.load(), {}
            for nid, mid, mod, flds in col.db.all(
                    f"select id, mid, mod, flds from notes where id in ({','.join(map(str, miss))})"):
                if mid not in names:
                    names[mid] = col.models.field_names(col.models.get(mid))
                t = notes.texts(dict(zip(names[mid], flds.split("\x1f"))))
                if not t:
                    _notes[nid] = [mod]
                    continue
                front, back = t
                _notes[nid] = [mod, bool(KANA.search(front)), sorted(words_from_fields(front, back)),
                               sorted(words_from_fields("", back)), sorted(sentence_words(front, vocab)),
                               sorted(grammar.found(plain(front), points))]
            _save_notes(path, ver)
        return {n: _notes[n] for n in mods}


def _save_notes(path, ver):
    import json
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"ver": ver, "notes": _notes}, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, path)
    except OSError as e:  # the counts still work, just slower next start
        print("bento helper: note cache:", e)


def unknown_of(entry, known) -> set:
    """unknown() from a note_words entry."""
    return (set(entry[3]) | set(entry[4])) - known if len(entry) > 1 else set()


def rank_of(entry, vocab, miss=10 ** 9) -> int:
    """rank() from a note_words entry."""
    return min((vocab.get(w) or miss for w in entry[2]), default=miss) if len(entry) > 1 else miss


def _rescan(col):
    global _cache
    vocab = freq.table()
    targets, seen, gseen = set(), set(), set()
    for e in note_words(col, col.find_notes(QUERY)).values():
        if len(e) == 1 or not e[1]:  # no sentence, or not Japanese
            continue
        targets.update(e[2])
        seen.update(e[4])
        gseen.update(e[5])
    cut = frontier([vocab.get(w) for w in targets])
    words = targets | seen | {w for w, r in vocab.items() if r < cut and WORDY.search(w)}
    _cache = (time.time(), col, words, gseen)
    return words, gseen


def known_words(col) -> set:
    return _scan(col)[0] | user_words()


def known_grammar(col) -> set:
    return grammar.known_labels(_scan(col)[1], user_words(grammar.USER), grammar.load())
