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
DAYS = 21  # Known after (Settings, helper config "known"): a word counts once its card is this many days out. Set by set_days


def query():
    return f'prop:ivl>={DAYS}'  # any note type: notes.fields finds the sentence and meaning
WORDY = re.compile(r"[ぁ-ヿ㐀-鿿A-Za-z0-9]")
KANJI = re.compile(r"[㐀-鿿々]")
HIRA = re.compile(r"[ぁ-ゖ]")
KANA = re.compile(r"[ぁ-ヿ]")  # a sentence with no kana is not Japanese (a Chinese card, say), so it stays out of the Japanese counts
ENDS = "るいうくすつぬぶむぐ"  # dictionary-form endings: 食べ(た) -> 食べる, 書(いた) -> 書く
# + word: "I know this" in the popup, in the collection config, so it reaches your other devices. Each mark is also
# kept in a file for this profile (user_files/known-<profile>.txt): a sync replaces the whole config table with the
# newer side's, so a mark made here can be wiped by a device that hadn't seen it. The file puts it back.
KEY = "bentoKnown:"
GONE = "bentoUnknown:"  # + word: a mark taken back, in the collection, so a device whose file still has it skips it
USER = os.path.join(os.path.dirname(__file__), "user_files", "known.txt")  # where they lived before: shared, never synced


def words_from_fields(front: str, back: str) -> set:
    out = set()
    for m in BOLD.finditer(RT.sub("", front or "")):
        w = notes._text(notes.READING.sub("", m.group(2))).strip()  # <b>日本[にほん]</b> is 日本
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


def tokens(text: str, base=None) -> set:
    """base: a word's dictionary form (wikt_db.lemma), added beside it, so a known hablo makes hablar known too."""
    # stress marks off first (за́втра is one word, not за and втра); Turkish İ as i (lower() gives i and a dot, a split)
    out = set(TOK.findall((text or "").replace("\u0301", "").replace("İ", "i").lower()))
    return out | {base(w) for w in out} if base else out


HAN_WORD = re.compile(r"[㐀-鿿]{1,6}")
# a word card's first field in a spaced language: one to three words, no sentence marks (casa, la casa, se lever)
OTHER_SCRIPT = re.compile(r"[\u0400-\u04ff\u1100-\u11ff\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]")  # Cyrillic, Hangul, kana, Han
# one word, or a word and its article (la casa, se lever): three is a short sentence (Ich bin müde)
SPACED_WORD = re.compile(r"(?:[^\W\d_]|[\u0301'’-])+(?: (?:[^\W\d_]|[\u0301'’-])+)?")


def lang_targets(front: str, back: str, has=None) -> set:
    """A note's target words: its bold words and back rows. None, and a short first field is the word itself (a word
    card): 1-6 Han characters, or one to three words; a longer one, or one with sentence marks, is a sentence."""
    out = words_from_fields(front, back)
    word = plain(front).strip()
    if out or HAN_WORD.fullmatch(word):
        return out or {word}
    # "to walk" over 걷다 or гулять is the English side of the card, not the word
    english = word.isascii() and OTHER_SCRIPT.search(plain(back))
    if has and SPACED_WORD.fullmatch(plain(back).strip()):  # perro over dog, or dog over perro: the side the language knows
        english = english or not has(word.split()[-1])
    return {word} if not KANJI.search(word) and SPACED_WORD.fullmatch(word) and not english else set()


def lang_known(mature, base=None, has=None) -> tuple:
    """mature: [(front, back)] of a deck's mature notes -> (target words, known units). A mature sentence is known all through (A).
    base: see tokens."""
    targets, toks = set(), set()
    for front, back in mature:
        targets |= lang_targets(front, back, has)
        toks |= tokens(plain(front), base)
    return targets, toks


def lang_unknown(front: str, back: str, toks, base=None) -> set:
    """New words on a card: bold targets with an unknown unit, plus unknown units in the rest of the sentence.
    base: a unit whose dictionary form is known is known (hablamos, once hablar is)."""
    new = lambda u: u not in toks and not (base and base(u) in toks)
    targets = {w for w in words_from_fields(front, back) if any(map(new, tokens(w)))}
    return targets | {u for u in tokens(plain(BOLD.sub(" ", front or ""))) if new(u)}


def _lines(path) -> set:
    try:
        with open(path, encoding="utf-8") as f:
            return {l.strip() for l in f if l.strip()}
    except OSError:
        return set()


def _profile_file(col, key):
    """(old shared file, this profile's file), or None when the collection has no profile folder (a test's fake)."""
    old = {KEY: USER, grammar.KEY: grammar.USER}[key]
    path = getattr(col, "path", None)
    prof = os.path.basename(os.path.dirname(path)) if isinstance(path, str) else ""
    if not prof:
        return None
    base, ext = os.path.splitext(old)
    return old, f"{base}-{prof}{ext}"


def _file_words(col, key) -> set:
    """This profile's marks on disk. The first profile to find the old shared file takes it, so no other profile
    (a test one, say) gets its marks."""
    files = _profile_file(col, key)
    if not files:
        return set()
    old, mine = files
    extra = set()
    if os.path.exists(old):
        try:
            if os.path.exists(mine):
                with open(mine, "a", encoding="utf-8") as f:
                    f.write("".join(w + "\n" for w in sorted(_lines(old))))
                os.remove(old)
            else:
                os.rename(old, mine)
        except OSError:  # couldn't take it: read it this time without claiming
            extra = _lines(old)
    return _lines(mine) | extra


_user = {}  # key -> (collection, time, words): read on every card, so not from the collection each time


# B: "I know this" in the popup (key=grammar.KEY: on a grammar point): the config keys and this profile's file.
# Reading only joins the two: a write here (at profile open, before Anki's sync) made this side's config the newer
# one, and the sync then dropped other devices' changes. write_back() puts file words into the config after a sync.
# unmark_known takes one back out of both.
def user_words(col, key=KEY) -> frozenset:
    hit = _user.get(key)
    if not hit or hit[0] is not col or time.time() - hit[1] >= 1800:  # 30 min, like known words: picks up synced ones
        conf = col.all_config()
        have = {k[len(key):] for k in conf if k.startswith(key)}
        gone = {k[len(GONE):] for k in conf if k.startswith(GONE)} if key == KEY else set()
        hit = _user[key] = (col, time.time(), frozenset((have | _file_words(col, key)) - gone))
    return hit[2]


def write_back(col):
    """File words the config lacks (a sync wiped them, or the old shared file) go into the config, so they reach
    other devices. Call right after a sync (or at profile open when there is none), never just before one."""
    for key in (KEY, grammar.KEY):
        conf = col.all_config()
        have = {k[len(key):] for k in conf if k.startswith(key)}
        gone = {k[len(GONE):] for k in conf if k.startswith(GONE)} if key == KEY else set()
        for w in _file_words(col, key) - have - gone:
            col.set_config(key + w, True)
        _user.pop(key, None)  # read again, with what the sync brought


def mark_known(col, word, key=KEY):
    w = word.strip()
    if not w:
        return
    col.set_config(key + w, True)
    if key == KEY and GONE + w in col.all_config():
        col.remove_config(GONE + w)  # known again, after a take-back
    files = _profile_file(col, key)
    if files:
        try:
            os.makedirs(os.path.dirname(files[1]), exist_ok=True)
            with open(files[1], "a", encoding="utf-8") as f:
                f.write(w + "\n")
        except OSError as e:  # still in the config, just not kept against a sync
            print("bento helper: known words:", e)
    hit = _user.get(key)
    if hit and hit[0] is col:  # counts right away, without reading the collection again
        _user[key] = (col, hit[1], hit[2] | {w})


def unmark_known(col, word, key=KEY):
    """A second tap on Known: out of the config and this profile's file, so write_back can't put it back."""
    w = word.strip()
    if not w:
        return
    col.remove_config(key + w)
    if key == KEY:
        col.set_config(GONE + w, True)  # syncs: another computer's file still lists it, and write_back would add it back
    files = _profile_file(col, key)
    if files and os.path.exists(files[1]):
        try:  # a new file swapped in, so a failed write never empties the list
            keep = [l for l in _lines_list(files[1]) if l != w]
            with open(files[1] + ".tmp", "w", encoding="utf-8") as f:
                f.write("".join(l + "\n" for l in keep))
            os.replace(files[1] + ".tmp", files[1])
        except OSError as e:
            print("bento helper: known words:", e)
    hit = _user.get(key)
    if hit and hit[0] is col:
        _user[key] = (col, hit[1], hit[2] - {w})


def _lines_list(path):
    with open(path, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip()]


_cache = (0.0, None, set(), set())  # (time, collection, words, grammar labels seen)
_scan_days = None  # the Known after days the cached scan counted with
_lock = threading.Lock()  # one scan at a time; a second caller waits, then reads the fresh cache


def plain(front: str) -> str:
    return notes._text(notes.BR.sub(" ", RT.sub("", front or "")))


# ponytail: recomputed at most every 30 min, so a card that turns mature mid-session shows as new until then.
# Scans every mature note (a few thousand is fast); keep a per-note cache if the collection gets huge.
def fresh(col) -> bool:
    return _cache[1] is col and time.time() - _cache[0] < 1800 and _scan_days == DAYS


def _scan(col):
    with _lock:
        return (_cache[2], _cache[3]) if fresh(col) else _rescan(col)


# Each note's words, kept per note and on disk, so a scan or a deck page only reads the notes that changed since.
# Reading every sentence again took ~3 s at start and ~2 s on every deck page, and held the collection all that time.
NOTE_CACHE = os.path.join(os.path.dirname(__file__), "user_files", "note_words.json")
_VER = 2  # bump when what's stored per note changes (2: fields() guesses any note type)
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
    return [_VER, _mtime(freq.PATH), _mtime(grammar.DATA), notes.picks_version()]  # a new field pick reads other fields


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
                t = notes.texts(dict(zip(names[mid], flds.split("\x1f"))), mid)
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
    global _cache, _scan_days
    days, vocab = DAYS, freq.table()
    targets, seen, gseen = set(), set(), set()
    for e in note_words(col, col.find_notes(f'prop:ivl>={days}')).values():
        if len(e) == 1 or not e[1]:  # no sentence, or not Japanese
            continue
        targets.update(e[2])
        seen.update(e[4])
        gseen.update(e[5])
    cut = frontier([vocab.get(w) for w in targets])
    words = targets | seen | {w for w, r in vocab.items() if r < cut and WORDY.search(w)}
    _cache, _scan_days = (time.time(), col, words, gseen), days
    return words, gseen


def known_words(col) -> set:
    return _scan(col)[0] | user_words(col)


def known_grammar(col) -> set:
    return grammar.known_labels(_scan(col)[1], user_words(col, grammar.KEY), grammar.load())
