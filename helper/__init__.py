"""Bento Helper: tap a word on the answer side to look it up (JMdict, offline), + Add puts it on the note."""
import html
import json
import pathlib
import re
import time
import sys
import urllib.parse
from anki.collection import SearchNode
from anki.utils import ids2str
from aqt import gui_hooks, mw
from aqt.operations.deck import remove_decks
from aqt.operations.scheduling import add_or_update_filtered_deck
from aqt.utils import tooltip
from aqt.deckbrowser import DeckBrowser, DeckBrowserBottomBar
from aqt.operations import CollectionOp, QueryOp
from aqt.operations.note import update_note
from aqt.overview import Overview
from aqt.qt import QEvent, QObject, Qt
from aqt.reviewer import Reviewer

from . import fit, gate, i18n
from . import decks, dicts, english, freq, grammar, jmdict, kanji, known, gender, notes, phone, progress, reading, starter, wiktionary, wikt_db
from .i18n import t

mw.addonManager.setWebExports(__name__, r"web/.*")
WEB = f"/_addons/{mw.addonManager.addonFromModule(__name__)}/web/"


# --- Subdeck settings (config.json, edited on the deck screen) ---
def cfg():
    c = mw.addonManager.getConfig(__name__) or {}
    if "mixup" not in c and c.get("leeches") == "off":  # Don't mix up went with Leeches until it got its own row (28/12/2026)
        c = dict(c, mixup="off")
    return dict(decks.DEFAULTS, **c)


def set_cfg(d):
    mw.addonManager.writeConfig(__name__, decks.merge(cfg(), d))
    if "known" in d:
        set_days()


def set_days(*_):
    """Known after (Settings): known words, known kanji, the leech list and Kanji Grid's mature colour all move with it."""
    n = cfg().get("known")
    n = n if n in decks.KNOWN_DAYS else decks.DEFAULTS["known"]
    known.DAYS = kanji.MATURE = n  # every scan notes the days it counted with: a new number makes it stale (fresh())


def save(**kw):
    """Config Bento writes itself (welcomed), not the deck-screen settings set_cfg filters."""
    mw.addonManager.writeConfig(__name__, dict(cfg(), **kw))


def _ui(*_):
    """Bento's own words in Anki's language (Preferences > Language, the computer's by default). No setting of its own,
    so Bento, Anki and the bundled add-ons always speak the same language."""
    i18n.use(getattr(sys.modules.get("anki.lang"), "current_lang", ""))  # aqt has it loaded


_ui()


def _top(col, did):
    return col.decks.id_for_name(col.decks.name(did).split("::")[0])


def deck_langs(col):
    """The languages picked for this collection's decks (decks.langs: in the collection, so they sync)."""
    return decks.langs(col, cfg().get("deck_langs"))


def set_langs(col, picks):
    decks.set_langs(col, picks)
    get_dicts(picks.values())


def get_dicts(langs):
    """Download the dictionaries these languages need and don't have yet (dicts.py), saying so in a tooltip."""
    say = lambda text: mw.taskman.run_on_main(lambda: tooltip(text, period=5000))
    try:
        dicts.ensure([l for l in langs if l], say)
    except Exception as e:  # never in the way of picking a language
        print("bento helper dicts:", e)


def _dicts_on_open(*_):
    """An update ships without the dictionaries: get the ones this profile's languages need."""
    try:
        get_dicts(deck_langs(mw.col).values())
    except Exception as e:
        print("bento helper dicts:", e)


def lang_home(col, did=None):
    """(deck id, language) of the nearest deck, this one or one above it, with a language picked. (None, None): none picked.
    "" means picked as not a language deck."""
    decks.move(col, cfg().get("deck_langs"))
    for name in decks.parents(col.decks.name(did or col.decks.get_current_id())):
        d = col.decks.id_for_name(name)
        if d and (lang := decks.lang(col, d)) is not None:
            return d, lang
    return None, None


def deck_lang(col, did=None):
    return lang_home(col, did)[1]


_guess = {}  # (collection, deck id) -> (time, language guessed from its notes)


def lang_of(col, did=None):
    """The deck's language: picked (here or on a deck above), else guessed from its notes. "" or None: not a language deck."""
    did = did or col.decks.get_current_id()
    lang = deck_lang(col, did)
    if lang is not None:
        return lang
    hit = _guess.get((id(col), did))
    if not hit or time.time() - hit[0] > 1800:  # ponytail: 30 min, like known.py
        hit = _guess[(id(col), did)] = (time.time(), decks.guess(sample(col, did)))
    return hit[1]


def lang_deck(col, did):
    """The deck whose cards count as known words: where the language was picked, else the top-level deck."""
    home = lang_home(col, did)[0]
    return col.decks.name(home) if home else col.decks.name(did).split("::")[0]


def set_lang(did, lang, new=False):
    """The language picked for a deck: remember it. new: a deck Bento just made, so also give it the Bento note type
    and subdecks. Someone's own deck keeps its note types and cards as they are. Safe to run again."""
    set_langs(mw.col, {str(did): lang})
    starter.welcome(mw.col)
    if new:
        starter.ready(mw.col, did, lang, cfg())


def is_welcomed(col):
    old = cfg().get("welcomed")
    if old:
        save(welcomed=False)  # the shared flag from before moves to this profile; other profiles get the welcome once
    return starter.welcomed(col, old)


route = starter.route


def add_new(col, note, did, kind, conf):
    """Subdeck (if new) and note as one undo step, so Undo takes both away."""
    pos = col.add_custom_undo_entry(t("Add Note"))
    col.add_note(note, route(col, did, kind, conf))
    return col.merge_undo_entries(pos)


def warm(*_):
    """Scan for known words and kanji off the main thread, so a card never waits on it."""
    if mw.col and not (known.fresh(mw.col) and kanji.fresh(mw.col)):
        QueryOp(parent=mw, op=lambda col: (known.known_words(col), kanji.known_kanji(col)),
                success=lambda _: None).failure(lambda e: print("bento helper:", e)).run_in_background()
    if mw.col:  # each deck language's own file into memory now (0.1-0.25 s), not on the first card or tap
        langs = {l for l in deck_langs(mw.col).values() if l in wikt_db.CODE and wikt_db.have(l)} - _warmed
        if langs:
            _warmed.update(langs)  # once each: warm() runs on every card
            QueryOp(parent=mw, op=lambda col: [wikt_db.ranks(l) for l in langs],
                    success=lambda _: None).failure(lambda e: print("bento helper:", e)).run_in_background()


_warmed = set()  # languages whose file warm() has already loaded
_WEB_DIR = pathlib.Path(__file__).parent / "web"
_inlined = {}


def _inline(name):
    """A web file written into the card itself. Anki fetches every <link> and <script src> again on each card side and
    keeps the old side on screen until they load (80-200 ms each), so fast Pass presses showed the last card's back."""
    if name not in _inlined:
        t = (_WEB_DIR / name).read_text(encoding="utf-8")  # only "</script" ends a <script> early ("</" alone is in regexes)
        _inlined[name] = f"<style>{t}</style>" if name.endswith(".css") else "<script>" + re.sub(r"</(script)", r"<\\/\1", t, flags=re.I) + "</script>"
    return _inlined[name]


def _js(name, value):
    return f"<script>window.{name} = " + json.dumps(value, ensure_ascii=False).replace("</", "<\\/") + ";</script>"


def sample(col, did=None):
    """Up to 50 notes' field text from this deck (default: the one open), subdecks included."""
    dids = col.decks.deck_and_child_ids(did or col.decks.get_current_id())
    return col.db.list(f"select n.flds from cards c join notes n on n.id = c.nid where c.did in {ids2str(dids)} limit 50")


def japanese(col, did=None):
    """Is this deck (default: the one open) Japanese? The language picked wins over a guess."""
    return lang_of(col, did) == "Japanese"


_texts = {}  # (collection, note id) -> (note mod time, (Front, Back) or None): a deck page reads each note once, not on every open


def sentence_notes(col, deck, search):
    """[(note id, Front, Back)] in a deck and its subdecks. Only notes changed since the last read are loaded again."""
    nids = col.find_notes(col.build_search_string(SearchNode(deck=deck), search))
    mods = dict(col.db.all(f"select id, mod from notes where id in {ids2str(nids)}")) if nids else {}
    out = []
    for nid in nids:
        key = (id(col), nid)
        hit = _texts.get(key)
        ver = (mods.get(nid), notes.picks_version())  # a new field pick reads other fields
        if not hit or hit[0] != ver:
            hit = _texts[key] = (ver, notes.texts(col.get_note(nid)))
        if hit[1]:
            out.append((nid, *hit[1]))
    return out


# Decks that aren't Japanese: known words come from the deck's own mature notes, not the Japanese lists.
_lang = {}  # (collection, top deck, Known after days) -> (time, target words, known units, ...)


def lang_fresh(col, top):
    hit = _lang.get((id(col), top, known.DAYS))
    # ponytail: 30 min, like known.py. A scan made before the language's file was down is stale once it is
    return bool(hit) and time.time() - hit[0] < 1800 and (hit[3] is not None or not wikt_db.have(hit[4]))


def lang_words(col, top):
    """(target words, known units) for a language's deck (see lang_deck). Words marked "I know this" count right away."""
    if not lang_fresh(col, top):
        # a word's dictionary form counts too (the language's file, wikt_db): a known hablo makes hablamos known
        lang = lang_of(col, col.decks.id_for_name(top)) or ""
        base = wikt_db.base(lang)
        wikt_db.ranks(lang)  # off the main thread: the file's first use (copied into memory, 0.1-0.5 s) isn't on a card
        # the whole deck's text, once per scan: "I know this" words count when they're in it (stats_other). Its words
        # by dictionary form, and the text itself for languages without spaces between words (你好, 학교에, học sinh)
        text = "\n".join(known.plain(f) for _, f, _ in sentence_notes(col, top, "")).lower()
        _lang[(id(col), top, known.DAYS)] = (time.time(), *known.lang_known(((f, b) for _, f, b in sentence_notes(col, top, known.query())), base, wikt_db.has_word(lang)),
                                 base, lang, (known.tokens(text, base), text))
    _, targets, units, base, _l, _d = _lang[(id(col), top, known.DAYS)]
    return targets, units | known.tokens(" ".join(known.user_words(col)), base)


def _lang_bg(top):
    """Rescan a non-Japanese deck's known words off the main thread, once the last scan is old."""
    if not lang_fresh(mw.col, top):
        QueryOp(parent=mw, op=lambda col: lang_words(col, top), success=lambda _: None).failure(lambda e: print("bento helper:", e)).run_in_background()


def prefs_html(keys):
    """These settings (window.ahCfg) and prefs.js to apply them, plus known kanji for smart furigana (only from a finished scan: until then every reading stays)."""
    c = cfg()
    ks = _js("ahCfg", {k: c[k] for k in keys})
    try:
        if "furigana" in keys and kanji.fresh(mw.col):
            ks += _js("ahKanji", "".join(sorted(kanji.known_kanji(mw.col))))
    except Exception as e:  # the card still shows, just without this
        print("bento helper:", e)
    return ks + _inline("prefs.css") + _inline("prefs.js")


def inject(text, card, kind):
    if kind not in ("reviewQuestion", "reviewAnswer"):
        return text
    try:
        # a card: just the reading settings (JLPT readiness is the deck page's)
        ja = japanese(mw.col, card.odid or card.did)
        gear = prefs_html(tuple(k for k in decks.gear_keys(ja) if k not in ("jlpt", "nextbest", "leeches")))
    except Exception:
        ja, gear = True, ""
    if kind == "reviewQuestion":  # Anki keeps the page between sides, so drop the answer-side popup and listeners
        return text + gear + "<script>document.querySelectorAll('.ah-pop').forEach(e => e.remove()); window.ahOff && ahOff()</script>"
    if cfg()["lookup"] == "off":
        try:  # no popup, but smart furigana and the readings still need fresh known kanji and words
            warm() if ja else _lang_bg(lang_deck(mw.col, card.odid or card.did))
        except Exception as e:
            print("bento helper:", e)
        return text + gear
    ks = gear + _js("ahJa", ja)  # off: the card template's Jisho links give way to the popup
    try:
        c = cfg()
        ks += _js("ahSubs", {k: c[k + "_name"] if c[k + "_sub"] else None for k in ("particle", "grammar")})
        # known words and grammar only from a finished scan: until then no underlines rather than wrong ones
        if not ja:
            top = lang_deck(mw.col, card.odid or card.did)
            if lang_fresh(mw.col, top):
                ks += _js("ahKnown", sorted(lang_words(mw.col, top)[1]))
            else:
                _lang_bg(top)
        elif known.fresh(mw.col):
            have = known.known_grammar(mw.col)
            ks += _js("ahKnown", sorted(known.known_words(mw.col)))
            ks += _js("ahGrammar", [{k: p[k] for k in ("label", "level", "meaning", "rx")}
                                    for p in grammar.load() if p["label"] not in have])
        warm()  # no-op once both scans are fresh
    except Exception as e:  # the card still shows, just without this
        print("bento helper:", e)
    try:
        if not mw.col.get_config(starter.HINTED, False):  # the one-time "tap a word" line
            ks += _js("ahHint", True)
    except Exception as e:
        print("bento helper:", e)
    return text + ks + _inline("lookup.css") + _inline("lookup.js")


def show(res):
    mw.reviewer.web.eval(f"window.ahShow && ahShow({json.dumps(res)})")


_net_at = 0.0  # when the last Wiktionary look-up went out


def lookup(surface, tail="", bases=(), scan=(), scan0=(), skip=0, glue=False, cuts=(), after="", before=None):
    card = mw.reviewer.card
    note = card.note()
    # Japanese: JMdict, offline. Chinese: CC-CEDICT, offline. The other setup languages: their own file (wikt_db), offline.
    # Anything else, or a word those lack: Wiktionary. Han alone goes by the card's deck (see wiktionary.pick).
    did = card.odid or card.did
    if not re.search(r"[^\W\d_]", surface):  # 10 in 10分: a number has no entry, and Wiktionary's "10" is slang
        return show({"surface": surface, "error": t("Not in the dictionary.")})
    kind, lang = wiktionary.pick(surface, japanese(mw.col, did)), lang_of(mw.col, did) or ""
    tag = freq.tag if kind == "ja" else (lambda w: {"freq": r, "band": freq.band(r)} if (r := reading.zh_ranks().get(w)) else {}) \
        if kind == "zh" else (lambda w: {})  # frequency: Japanese's list, Chinese's ranks in cedict.db

    def done(fut):
        try:
            hits = fut.result()
            match, hits = hits if isinstance(hits, tuple) else (None, hits)  # the read-ahead gives (text, hits)
        except Exception:
            return show({"surface": surface, "error": t("Couldn’t look that up. Tap the word again in a moment.")})
        if not hits:
            need = "jmdict.db" if kind == "ja" else None
            if need and not dicts.have(need):  # not downloaded yet, not a missing word
                # the last try failed and none is running: say so (this tap tries again); one running is "getting"
                gone = need in dicts.failed and not dicts.busy(need)
                get_dicts(["Japanese"])
                return show({"surface": surface, "error": t("Bento couldn’t get the Japanese dictionary. Check you’re online, then tap the word again.")
                             if gone else t("Bento is getting the Japanese dictionary. Tap the word again in a minute.")})
            # a shorter part is only a help in a language written without spaces
            return show({"surface": surface, "error": t("Not in the dictionary. Try tapping a shorter part of the word.") if kind in ("ja", "zh")
                         else t("Not in the dictionary.")})
        back = (notes.texts(note) or ("", ""))[1]
        mine = known.user_words(mw.col)  # "I know this" already: the popup says Known, and a tap takes it back
        # match: the text the read-ahead found (ちょ|ろかった is ちょろかった), what Add to card bolds
        # more: the Wiktionary section the popup links to, when the meanings came from a file (Chinese links by itself)
        more = {"more": lang} if offline else {}
        items = [dict(h, exists=notes.has_row(back, h["word"]), known=h["word"] in mine, **tag(h["word"])) for h in hits]
        # the word the card already teaches first: 걸어서 on a card about 걷다 (to walk) is that, not 걸다 (to hang)
        items.sort(key=lambda h: not h["exists"])
        if items and items[0]["exists"] and match and match != items[0]["word"] and match.startswith(items[0]["word"]):
            match = items[0]["word"]  # 雨 lifted over 雨が降る: underline and bold 雨 alone
        show({"surface": surface, "match": match, **more, "items": items})

    # until it's down, Wiktionary answers; asked once a session, not on every tap (each would say so in a tooltip)
    if lang not in _said and (lang == "English" and not english.available() or lang in wikt_db.CODE and not wikt_db.have(lang)):
        _said.add(lang)
        get_dicts([lang])
    q = surface.replace("\u0301", "")  # page titles have no stress marks (the card may show them)
    net = lambda: gender.after_lookup(q, lang, wiktionary.lookup(q, lang="Chinese" if kind == "zh" else "", hint=lang))
    offline = False
    if kind == "ja":
        # read ahead from the compound the tapped word ends (心|細かった is 心細い), then from the tapped word;
        # the old tail-and-forms guess for a drag or when both find nothing
        run = lambda: jmdict.tap_lookup(surface, tail, bases, scan, scan0, skip, glue, rank=freq.table(), cuts=cuts)
    elif kind == "zh" and (zh := reading.zh_lookup(surface)):
        # 早点|儿: the segmenter cuts the 儿 off, and 早点 alone is breakfast (早点儿 is a bit earlier)
        rest = str(scan[0][0])[len(surface):] if scan and isinstance(scan[0], list) else ""
        er = rest.startswith("儿") and len((reading.zh_lookup(rest) or [{"word": ""}])[0]["word"]) == 1 \
            and reading.zh_lookup(surface + "儿")  # not 小|儿子 (son)
        if er and er[0]["word"] == surface + "儿":
            zh = (surface + "儿", er)
        run = lambda: zh  # CC-CEDICT, offline; the popup links to Wiktionary for more
    elif lang == "English" and (en := english.available() and english.lookup(surface)):
        run = lambda: en  # offline and quick, Japanese meanings; a word it lacks goes to Wiktionary below
    elif kind == "other" and wikt_db.have(lang) and len(surface) <= 40:
        def run():  # off the main thread: a file's first use copies it into memory (0.1-0.25 s)
            # meanings, the dictionary form of an inflected word, gender, IPA, frequency; found as more or less than the
            # tapped word (Vietnamese học + sinh, école in l'école): the popup's match, what Add to card bolds
            global _net_at
            wd = wikt_db.lookup(surface, lang, after, found=True, before=before)
            if wd[1]:
                return wd if wd[0] != surface else wd[1]
            if time.monotonic() - _net_at < 0.5:  # a word it lacks: Wiktionary, at most two a second, as below
                return []
            _net_at = time.monotonic()
            return net()
        offline = True
    else:
        # a card's script can call this too: at most two Wiktionary look-ups a second, of a word-sized bit of text
        # ponytail: a fixed gap, a per-minute budget if a script ever hammers it anyway
        global _net_at
        if len(surface) > 40:
            return show({"surface": surface, "error": t("Not in the dictionary. Try tapping a shorter part of the word.")})
        if time.monotonic() - _net_at < 0.5:
            return show({"surface": surface, "error": t("One moment, then tap again")})
        _net_at = time.monotonic()
        # the deck's language goes first; others stay, in case the name typed in isn't Wiktionary's
        run = net
    mw.taskman.run_in_background(run, done)


def as_written(text, surface):
    """The tapped word as the note has it: Russian cards show stress marks (за́втра) the note itself may not have."""
    return surface.replace("\u0301", "") if "\u0301" in surface and surface not in notes._text(text) else surface


def unsure():  # a function, so it reads in the language picked now, not at import
    return t("Bento can’t tell which field holds the sentence on these cards, so it leaves them alone. Naming the fields Sentence and Meaning sorts it.")


def _fields(note):
    """(sentence, meaning) Bento may write to, or None. The note type's fields as Bento read them from the deck, read
    now if it hasn't met this note type yet. Unsure: None, and nothing is written. Audio, pictures and readings never."""
    f = fit.pair(mw.col, note.mid) or fit.learn(mw.col, [note.mid]).get(note.mid)
    if not f or not (notes.writable(f[0], note[f[0]]) and notes.writable(f[1], note[f[1]])):
        return None
    return f


def add(d):
    note = mw.reviewer.card.note()
    f = _fields(note)
    if not f:
        return show({"surface": d["surface"], "error": unsure()})
    s, m = f
    if notes.has_row(note[m], d["word"]):
        return show({"surface": d["surface"], "error": t("Already on this card")})
    said = as_written(note[s], d["surface"])
    note[m] = notes.add_row(note[m], d["word"], d["reading"], d["meaning"], note[s], said)  # in sentence order
    note[s] = notes.bold_word(note[s], said)
    # Undoable; the reviewer redraws the answer by itself when note text changes.
    update_note(parent=mw, note=note).success(remember).run_in_background()


def remove(d):
    note = mw.reviewer.card.note()
    f = _fields(note)
    if not f:
        return show({"surface": d["surface"], "error": unsure()})
    s, m = f
    front, back = notes.remove_focus(note[s], note[m], as_written(note[s], d["surface"]), d.get("words") or ())
    if front == note[s]:
        return show({"surface": d["surface"], "error": t("Couldn’t find that word in the sentence")})
    note[s], note[m] = front, back
    update_note(parent=mw, note=note).success(remember).run_in_background()


# --- Undo in the popup, after Add to card, Remove from card or New card ---
_undo = {}


def remember(*_):
    """Keep the undo step of the change just made, so the popup's Undo takes back only that."""
    _undo["step"] = mw.col.undo_status().last_step


def undo_last():
    """Undo it while it's still the last change; after anything else, leave it and say so."""
    ok = mw.col.undo_status().last_step == _undo.pop("step", None)
    if ok:
        mw.undo()
    mw.reviewer.web.eval(f"window.ahUndone && ahUndone({json.dumps(ok)})")


# --- New card (feature 2) ---
def new_done(word, error=None, deck=None):
    r = {"word": word, "ok": not error, "error": error, "deck": deck and deck.replace("::", " › ")}
    mw.reviewer.web.eval(f"window.ahNewDone && ahNewDone({json.dumps(r)})")


def make_new(d, kind=None):
    """New card from this one. kind "grammar": d has label/meaning/match; else a word (maybe a particle)."""
    key = d["label"] if kind == "grammar" else d["word"]
    card = mw.reviewer.card
    old = card.note()
    f = _fields(old)
    if not f:
        return new_done(key, unsure())
    s, m = f
    note = mw.col.new_note(old.note_type())
    if kind == "grammar":
        note[s], note[m] = notes.gram_note_fields(old[s], old[m], d["match"], d["label"], d["meaning"])
    else:
        note[s], note[m] = notes.new_note_fields(old[s], old[m], as_written(old[s], d["surface"]), d["word"], d["reading"], d["meaning"])
        kind = "particle" if d.get("particle") else None
    for f in ("Audio", "Screenshot"):
        if f in note and f in old:
            note[f] = old[f]
    note.tags = ["bento"]
    did, conf = card.odid or card.did, cfg()  # odid is set while the card sits in a filtered deck
    CollectionOp(parent=mw, op=lambda col: add_new(col, note, did, kind, conf)).success(
        lambda _: mw.col and (remember(), new_done(key, deck=mw.col.decks.name(note.cards()[0].did)))).failure(lambda e: new_done(key, str(e))).run_in_background()


SUB_KEYS = {"particle_sub", "particle_name", "grammar_sub", "grammar_name"}  # progress.subs_html, on the deck page


def on_message(handled, message, context):
    if message.startswith("ah:cfg:"):  # from Bento's Settings and the deck page; never a card's script
        try:
            d = json.loads(message[len("ah:cfg:"):])
        except ValueError:
            d = None
        if isinstance(d, dict) and isinstance(context, Overview):  # the deck page shows its description, HTML from whoever made the deck:
            d = {k: v for k, v in d.items() if k in SUB_KEYS}       # only its own subdeck boxes go through
        if isinstance(d, dict) and isinstance(context, (DeckBrowser, Overview)):
            set_cfg(d)
        return (True, None)
    if message == "ah:open:grammar" and isinstance(context, Overview):  # the "in Grammar subdeck" link
        did = gram_deck_id(mw.col)
        if did:
            mw.col.decks.select(did)
            mw.moveToState("overview")
        return (True, None)
    if message.startswith("ah:leech:") and isinstance(context, Overview):  # the Leeches section's buttons
        what, _, nid = message[len("ah:leech:"):].partition(":")
        nid, _, arg = nid.partition(":")  # hint:<nid>:<the line, URI-encoded>
        nid = int(nid) if re.fullmatch(r"[0-9]{1,19}", nid) else 0
        if nid not in _leeches:  # only a leech on screen; the deck description can't name any other note
            return (True, None)
        if what == "edit":
            import aqt
            aqt.dialogs.open("Browser", mw, search=(f"nid:{nid}",))
        elif what == "hint":  # writes to the collection, so it needs a real click too
            if gate.GATE.allow():
                save_hint(nid, urllib.parse.unquote(arg))
            else:
                tooltip(t("Click Save to keep it"))
        elif what in ("study", "reset"):  # these move cards, so they need a real click
            if not gate.GATE.allow():
                tooltip(t("Click the button to start"))
            elif what == "study":
                leech_study(nid)
            else:
                leech_reset(nid)
        return (True, None)
    if message.startswith("ah:nextbest:") and isinstance(context, Overview):  # Study: moves cards, so it needs a real click
        n = message[len("ah:nextbest:"):]
        if not n.isdigit() or int(n) < 1:
            tooltip(t("Pick how many cards to study"))
        elif gate.GATE.allow():
            save(next_pick=int(n))
            next_best(int(n))
        else:
            tooltip(t("Click Study to start"))
        return (True, None)
    if message == "create" and isinstance(context, DeckBrowserBottomBar):  # Anki's Create Deck opens Bento's setup
        global _open
        _open = True
        mw.deckBrowser.refresh()
        return (True, None)
    if message.startswith("ah:setup:") and isinstance(context, DeckBrowser):  # the welcome
        try:
            d = gate.parse(message, "ah:setup:")
        except ValueError:  # a bad message: ignore it, don't pop an Anki error
            return (True, None)
        setup(d)
        return (True, None)
    if not message.startswith("ah:") or not isinstance(context, Reviewer):
        return handled
    if mw.reviewer.card:
        try:
            reviewer_message(message)
        except (ValueError, KeyError, TypeError, AttributeError):  # a bad message from the card: say so, don't pop an Anki error
            show({"surface": None, "error": t("Something went wrong there. Try again, or restart Anki if it keeps happening.")})
    return (True, None)


def reviewer_message(message):
    if message.startswith("ah:lookup:"):
        d = gate.parse(message, "ah:lookup:")
        return lookup(d["surface"], d.get("tail", ""), d.get("bases") or (), d.get("scan") or (), d.get("scan0") or (), d.get("skip") or 0,
                      d.get("glue") is True, d.get("cuts") or (), str(d.get("after") or "")[:60],
                      d["before"][-60:] if isinstance(d.get("before"), str) else None)  # None: not known (a drag, a card script)
    if message == "ah:hinted":  # the tap hint showed: never again in this profile
        return mw.col.set_config(starter.HINTED, True)
    if message.startswith("ah:furi:"):  # readings over a lesson sentence's kanji: read-only, so no click needed
        d = gate.parse(message, "ah:furi:")
        units, rid = d.get("units"), d.get("id")
        if isinstance(units, list) and isinstance(rid, (int, float)):
            mw.taskman.run_in_background(lambda: jmdict.furigana(units, rank=freq.table()),
                                         lambda fut: fut.exception() or mw.reviewer.web.eval(
                                             f"window.ahFuriDone && ahFuriDone({json.dumps(rid)}, {json.dumps(fut.result())})"))
        return
    if message in ("ah:pair:off", "ah:pair:on"):  # Dismiss / Undo under the answer: writes, so a real click
        if gate.GATE.allow():
            dismiss_pair(message.endswith("off"))
        return
    if message == "ah:undo":  # Undo in the popup: deletes a note, so it needs a real click too
        if gate.GATE.allow():
            undo_last()
        return
    for prefix in ("ah:add:", "ah:remove:", "ah:new:", "ah:newgram:", "ah:know:", "ah:unknow:", "ah:knowgram:"):
        if message.startswith(prefix):
            break
    else:
        return
    d = gate.parse(message, prefix)
    if not gate.GATE.allow():  # a note write needs a real click; card scripts can call pycmd too
        if prefix in ("ah:new:", "ah:newgram:"):
            return new_done(d.get("label") if prefix == "ah:newgram:" else d.get("word"), t("Click the button itself to do that."))
        return show({"surface": None, "error": t("Click the button itself to do that.")})
    if prefix in ("ah:add:", "ah:new:", "ah:newgram:"):  # this text goes into the note as HTML: a card script could send tags
        d.update({k: html.escape(d[k], quote=False) for k in ("word", "reading", "meaning", "label") if isinstance(d.get(k), str)})
    if prefix == "ah:add:":
        add(d)
    elif prefix == "ah:remove:":
        remove(d)
    elif prefix == "ah:new:":
        make_new(d)
    elif prefix == "ah:newgram:":
        make_new(d, "grammar")
    elif prefix == "ah:know:":  # "I know this"
        known.mark_known(mw.col, d["word"])
    elif prefix == "ah:unknow:":  # a second tap on Known takes it back
        known.unmark_known(mw.col, d["word"])
    else:  # "I know this" on a grammar point
        known.mark_known(mw.col, d["label"], grammar.KEY)


class ClickWatch(QObject):
    """Notes real clicks, Enter and Space on the main window's page, for gate.GATE."""
    def eventFilter(self, obj, ev):
        t = ev.type()
        if t == QEvent.Type.MouseButtonRelease or (
                t == QEvent.Type.KeyPress and ev.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space)):
            gate.GATE.clicked()
        return False


_watch = ClickWatch()


def watch_clicks(*_):
    gate.GATE.reset()  # the click or Enter that showed this page was on the last one
    w = mw.reviewer.web  # the main window's page: deck list, deck page and review screen
    for target in (w, w.focusProxy()):  # the page's clicks land on its focus proxy
        if target:
            target.installEventFilter(_watch)  # installing twice just moves it to the front


# --- Bento card look for any note type in a language deck (notes and note types aren't touched) ---
CARD_CSS = (pathlib.Path(__file__).parent / "web" / "card.css").read_text(encoding="utf-8")
PLAY = re.compile(r"<a\b[^>]*replay-button.*?</a>", re.S)


def bento_look(text, card, kind):
    text = phone.strip(text)  # the phone's word list: the PC has its own pop-up
    # the Bento note type draws itself; reversed (card 2+), cloze and type-the-answer cards keep their own layout
    if not kind.startswith(("review", "preview")):
        return text
    try:
        nt = card.note_type()
        lang = deck_lang(mw.col, card.odid or card.did)  # picked in setup only: a guess never redraws someone's cards
        if notes.keeps_look(nt["name"]) or not lang:
            return text
        back = kind.endswith("Answer")
        tmpl = nt["tmpls"][card.ord]
        if (card.ord or "typeans" in text or nt["type"] == 1
                or not notes.safe_to_redraw(card.note(), tmpl["qfmt"], tmpl["afmt"])):  # a field would go missing
            # their layout stays. A deck Bento knows the sentence field of (fit) gets its frame and the tap look-up
            # (shared.js marks the sentence); else Anki's stock look gets Bento's type, a deck's own CSS is left alone
            if fit.pair(mw.col, nt["id"]):
                return (f"{notes.shared(text, back, lang)}<style>{CARD_CSS}</style>{_inline('shared.css')}"
                        + _js("ahSentText", notes.sentence_letters(card.note())) + _inline("shared.js"))
            return f"{notes.skin(text, lang)}<style>{CARD_CSS}</style>" if notes.stock_css(nt.get("css")) else text
        # each side as its own template shows it: the front's {{kanji:Front}} must not get the back's readings.
        # The back also shows the front's fields through {{FrontSide}}, so its own filters win over the front's
        how = notes.field_filters(tmpl["qfmt"])
        if back:
            how.update(notes.field_filters(tmpl["afmt"]))
        html = notes.draw(card.note(), back, "".join(PLAY.findall(text)), lang, how)
        if html is None:
            return text
        html = mw.col.media.escape_media_filenames(html)
    except Exception:
        return text
    return f"<style>{CARD_CSS}</style>{html}" + (_inline("card.js") if back else "")


_said = set()  # languages whose missing dictionary was asked for this session
# both sides of a Chinese, Korean or Russian card: room over each line for the readings the answer adds, so the
# sentence doesn't drop when they land (Japanese does the same for furigana)
ROOM = "<style>.e4 .sent { line-height: 2.2; }</style>"
# Korean breaks a line between words, never inside one (a word too long for the line still wraps)
KEEP = "<style>.e4 .sent { word-break: keep-all; overflow-wrap: anywhere; }</style>"
# Vietnamese: a font with all its stacked marks (ộ, ữ), not Japanese ones with a fallback letter by letter
VI = "<style>.e4 .sent, .e4 .tiles { font-family: \"Segoe UI\", \"Helvetica Neue\", Arial, sans-serif; }</style>"
# Settings' Tone colours off: pinyin and tone graphs in the ink, told apart by their marks and shapes alone
# no tone colours: the pinyin in the card's soft ink, as Korean and Russian readings are (reading.css ruby.ah-ro rt)
MONO = "<style>.ah-t1, .ah-t2, .ah-t3, .ah-t4, .ah-t5 { color: var(--muted, var(--soft, #6b6b66)); } .ah-tw, .ah-pop { --t1: currentColor; --t2: currentColor; --t3: currentColor; --t4: currentColor; }</style>"
room = lambda lang: (ROOM if lang in reading.LANGS and cfg().get("pinyin") != "off" else "") + (KEEP if lang == "Korean" else "") + (VI if lang == "Vietnamese" else "")


def readings(text, card, kind):
    """Pinyin over Chinese characters, romanisation over Korean and Russian words, gender tints on nouns, not known yet.
    Until the known-words scan is fresh every reading shows, like smart furigana.
    Answer side only, like furigana: on the question a reading or a gender tint would give the answer away."""
    if not kind.startswith(("review", "preview")):
        return text
    if not kind.endswith("Answer"):
        try:
            did = card.odid or card.did
            lang = deck_lang(mw.col, did) or ("Korean" if lang_of(mw.col, did) == "Korean" else None)
        except Exception:
            return text
        return text + room(lang)
    try:
        did = card.odid or card.did
        # the language picked for the deck; a guess only when the script can't be anything else (Korean). A guess of
        # Chinese can be a kanji-only Japanese deck, which must not get pinyin
        lang = deck_lang(mw.col, did)
        if lang is None:
            lang = "Korean" if lang_of(mw.col, did) == "Korean" else None
        if lang not in reading.LANGS + gender.LANGS:
            return text + room(lang)
        # not downloaded yet: get it, once a session per language (Chinese for pinyin, the others for stress and tints)
        if lang not in _said and not (reading.DB.is_file() if lang == "Chinese" else wikt_db.have(lang) or lang not in wikt_db.CODE):
            _said.add(lang)
            get_dicts([lang])
        top = lang_deck(mw.col, did)
        known_units = lang_words(mw.col, top)[1] if lang_fresh(mw.col, top) else set()
        c = cfg()
        if lang in gender.LANGS and c.get("gender") == "off":  # Settings' Gender colours off: no tints, no Wiktionary fill
            pass
        elif lang in gender.LANGS and wikt_db.available(lang):  # the language's own file knows every noun: no Wiktionary fill
            g = gender.genders(lang)
            text = gender.colour(text, lang, known_units, lambda w, start, prev: wikt_db.gender_of(w, lang, start, prev) or g.get(gender.key(w), ""))
        elif lang in gender.LANGS:  # first, so Russian romanisation sits inside the tint
            text = gender.colour(text, lang, known_units, gender.genders(lang))
            if cfg()["lookup"] != "off" and gender.claim(top, lang):  # lookup off: no Wiktionary calls at all  # the deck's bold words, found off the main thread, then a slow fill
                QueryOp(parent=mw, op=lambda col: [notes._text(notes.READING.sub("", m.group(2))).strip() for _, f, _ in sentence_notes(col, top, "") for m in known.BOLD.finditer(f)],
                        success=lambda ws: gender.start(ws, lang)).failure(lambda e: print("bento helper:", e)).run_in_background()
        # Chinese: tone graphs for the bold words and the popup's word, drawn on the page (tones.js), never kept in the note
        tones = _js("ahTones", reading.tone_words(text)) + _inline("tones.js") if lang == "Chinese" and c.get("tones") != "off" else ""
        mono = MONO if lang == "Chinese" and c.get("tone_colour") != "on" else ""  # off unless picked (Manu, 29/12/2026)
        return (reading.annotate(text, lang, known_units, ruby=c.get("pinyin") != "off", stress=c.get("stress") != "off")
                + _inline("reading.css") + mono + tones + room(lang))
    except Exception:
        return text


gui_hooks.card_will_show.append(bento_look)  # before inject, which adds the look-up to this layout
gui_hooks.card_will_show.append(readings)  # on the Bento look, before the look-up splits the words
gui_hooks.card_will_show.append(inject)
gui_hooks.webview_did_receive_js_message.append(on_message)
gui_hooks.reviewer_did_show_question.append(watch_clicks)
gui_hooks.reviewer_did_show_answer.append(watch_clicks)
gui_hooks.overview_did_refresh.append(watch_clicks)  # Study these needs a real click too
def _load_fields(*_):
    try:
        fit.load(mw.col)  # before warm(): its scan reads the fields picked; again after the sync
    except Exception as e:
        print("bento helper fields:", e)


gui_hooks.profile_did_open.append(_ui)
gui_hooks.profile_did_open.append(_load_fields)
gui_hooks.profile_did_open.append(set_days)  # before warm, which scans with it
gui_hooks.profile_did_open.append(warm)
gui_hooks.profile_did_open.append(_dicts_on_open)


_refresh_wait = False  # the note type refresh waits for the sync Anki runs when a profile opens


def _refresh_now():
    try:
        fit.load(mw.col)  # each note type's fields, as the sync left them
        fit.learn(mw.col, fit.mids(mw.col, [int(d) for d, l in deck_langs(mw.col).items() if l]))  # new ones: after the sync, so it can't win over the phone's config
    except Exception as e:
        print("bento helper fields:", e)
    try:
        starter.refresh(mw.col)
    except Exception as e:  # the cards keep their last templates
        print("bento helper note type:", e)
    try:  # "I know this" words kept on disk that a sync dropped from the config: back in, after the sync
        known.write_back(mw.col)
    except Exception as e:
        print("bento helper known words:", e)
    try:
        _phone_words()
    except Exception as e:
        print("bento helper phone words:", e)


_phone_wait = None  # a word list built while a card was up: written once the review ends, so Ctrl+Z stays the answer's


def _own_types(col):
    """[(note type id, sentence field index)] for the person's own note types Bento treats as language cards: in a deck
    with a language picked, with the sentence field Bento read from the deck (fit), as the PC's look-up has them."""
    out = []
    for mid in fit.mids(col, [int(d) for d, l in deck_langs(col).items() if l]):
        m, f = col.models.get(mid), fit.pair(col, mid)
        if m and f and not notes.keeps_look(m["name"]):
            out.append((mid, col.models.field_names(m).index(f[0])))
    return out


def _live():
    """Bento still on in Tools > Add-ons: switched off, it runs on until the restart, and must not write the phone
    part back after core took it out (core's _toggled). A helper on its own (dev) always counts as on."""
    bundle = __name__.split(".mods.")[0] if ".mods." in __name__ else None
    return not bundle or mw.addonManager.isEnabled(bundle)


def _phone_words():
    """What a phone needs with no add-on (phone.py): the words a tap looks up and the grammar not met yet, written into
    the Bento note type and, between marks at the end of each template, into the person's own language note types. In
    the background (a first build takes seconds). After a sync, never before it: a template edited on the phone comes
    in first and stays the user's (see _refresh_note_type). So a new card's words reach the phone with the sync after
    next."""
    col = mw.col
    if not col or not _live():
        return
    m = col.models.by_name(starter.NAME)
    bento = m if m and m["tmpls"] and starter.ours(m["tmpls"][0]) else None
    accent = starter._accent()

    def op(col):
        langs = {}  # deck → its language, as picked in setup
        have = known.known_grammar(col)  # the known-words scan, here off the main thread when it isn't fresh
        points = [p for p in grammar.load() if p["label"] not in have]
        marked, kj, furi = known.user_words(col), kanji.known_kanji(col), cfg().get("furigana") or "all"

        def build(mid, field):
            pairs = [(s, langs.setdefault(did, deck_lang(col, did))) for s, did in phone.by_deck(col, mid, field)]
            # Japanese: its decks, and a deck with no language picked when the sentence has kana (影響 alone has none)
            ss = [s for s, lang in pairs if lang == "Japanese" or (not lang and phone.KANA_ANY.search(s))]
            data = phone.words(ss, marked)  # "I know this": what the PC's pop-up marks Known
            if data is False:  # a build still running writes the same list: this one's would have no Japanese
                return None
            used = len(json.dumps(data, ensure_ascii=False).encode("utf-8")) if data else 0  # one CAP for all languages
            return data, phone.grammar(ss, points), phone.others(pairs, phone.CAP - used), pairs

        out = {"own": {}}
        if bento:
            got = build(bento["id"], 0)
            if got is None:
                return None
            out["bento"] = phone.block(got[0], got[1], kj, furi, got[2])
        for mid, field in _own_types(col):
            got = build(mid, field)
            if got is None:
                return None
            ours = [s for s, lang in got[3] if lang or phone.KANA_ANY.search(s)]
            # a note type mostly used for other things (stock Basic for maths and a little Japanese): its every card
            # would carry a megabyte of script, so it gets none
            if len(ours) * 2 >= len(got[3]):
                out["own"][mid] = phone.mine(got[0], got[1], kj, furi, got[2], ours, accent)
        return out

    def write(out):
        global _phone_wait
        if mw.col is not col or not out:
            return
        if mw.state == "review":
            _phone_wait = (col, out)
        else:
            _phone_write(col, out)
    QueryOp(parent=mw, op=op, success=write).failure(lambda e: print("bento helper phone words:", e)).run_in_background()


def _phone_write(col, out):
    if not _live():
        return
    if out.get("bento"):
        starter.note_type(col, words=out["bento"])  # writes only on a change
    _own_write(col, out["own"])


def _own_write(col, parts):
    """Each own note type's phone part into its templates (front: furigana; back: the rest, where the side shows the
    sentence field); a note type that no longer counts loses it. Templates only, never fields: no full sync."""
    for nt in col.models.all_names_and_ids():
        m = col.models.get(nt.id)
        front, back = parts.get(nt.id, ("", ""))
        f = fit.pair(col, nt.id) if nt.id in parts else None
        changed = False
        for t in m["tmpls"]:
            shows = notes.shown_fields(t["qfmt"])
            q = phone.splice(t["qfmt"], front if f and f[0] in shows else "")
            a = phone.splice(t["afmt"], back if f and (f[0] in notes.shown_fields(t["afmt"]) or
                                                     ("FrontSide" in t["afmt"] and f[0] in shows)) else "")
            if (q, a) != (t["qfmt"], t["afmt"]):
                t["qfmt"], t["afmt"], changed = q, a, True
        if changed:
            col.models.update_dict(m)


def _phone_after_review(new, old):
    global _phone_wait
    if _phone_wait and new != "review":
        col, out = _phone_wait
        _phone_wait = None
        try:
            if mw.col is col:
                _phone_write(col, out)
        except Exception as e:
            print("bento helper phone words:", e)


gui_hooks.state_did_change.append(_phone_after_review)


def _refresh_note_type():
    """After the sync on open, when there is one: a template or Styling edited on the phone comes in first, so it
    counts as the user's. Before it, this rewrite was newer and won the sync, dropping the phone's edit."""
    global _refresh_wait
    try:
        _refresh_wait = bool(mw.can_auto_sync())
    except Exception:
        _refresh_wait = False
    if not _refresh_wait:
        _refresh_now()


def _after_sync():
    global _refresh_wait
    try:
        mw.col and fit.load(mw.col)  # a pick made on another computer
    except Exception as e:
        print("bento helper fields:", e)
    if _refresh_wait and mw.col:
        _refresh_wait = False
        # after every sync hook: the theme's "synced" check reads the collection as the sync left it, before this writes
        mw.progress.single_shot(0, _refresh_now)
    elif mw.col:
        mw.progress.single_shot(0, _phone_words)  # new cards' words, after what the sync brought in
    if mw.col:  # cards flagged purple on the phone: what to do with their new words
        mw.progress.single_shot(300, _flags)


def _flags():
    try:
        from . import flags  # its Qt widgets load only when needed
        flags.check(deck_lang)
    except Exception as e:  # never in the way of a sync
        print("bento helper flags:", e)


gui_hooks.profile_did_open.append(_refresh_note_type)
gui_hooks.sync_did_finish.append(_after_sync)

# "collection|deck" -> the panel last shown there, so the page isn't blank while it recounts. Kept on disk too:
# the theme holds the stats back until this panel is in, and an empty cache after every restart meant a second's wait
LAST_FILE = pathlib.Path(__file__).parent / "user_files" / "deck_pages.json"
try:
    _last = json.loads(LAST_FILE.read_text(encoding="utf-8"))
    _last = _last if isinstance(_last, dict) else {}
except (OSError, ValueError):
    _last = {}


def save_last():
    try:
        LAST_FILE.parent.mkdir(exist_ok=True)
        LAST_FILE.write_text(json.dumps(_last, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass  # only a cache: the page still recounts


# --- Progress panel on the deck screen (under Study Now) ---
def stats(col):  # read-only, runs in a QueryOp
    since = (col.sched.day_cutoff - 7 * 86400) * 1000
    nids = col.db.list(
        "select distinct c.nid from cards c join (select cid, min(id) f from revlog group by cid) r "
        "on r.cid = c.id where r.f >= ?", since)
    week = set()
    for e in known.note_words(col, nids).values():
        if len(e) > 1 and e[1]:  # a Japanese sentence
            week.update(e[2])
    words, have, points = known.known_words(col), known.known_grammar(col), grammar.load()
    levels = sorted({p["level"] for p in points}, reverse=True)  # N5, N4, N3
    cur, easy = col.decks.current(), []
    if not cur["dyn"]:  # new cards in this deck with just one word you don't know yet
        vocab = freq.table()
        new = col.find_notes(col.build_search_string(SearchNode(deck=cur["name"]), "is:new -is:suspended -is:buried"))
        for nid, e in known.note_words(col, new).items():  # each note's words are cached: only edited notes are read
            if len(e) > 1 and len(known.unknown_of(e, words)) <= 1:
                easy.append((known.rank_of(e, vocab), nid))
    _easy[:] = [nid for _, nid in sorted(easy)]  # most common word first
    return {
        "easy": len(easy),
        "known": len(words), "cov": progress.coverage(words, freq.rank), "week": sorted(week),
        "grammar": [(lv, sum(p["label"] in have for p in points if p["level"] == lv),
                     sum(p["level"] == lv for p in points)) for lv in levels],
        "jlpt": progress.jlpt(words),
        "leeches": [] if cur["dyn"] else leech_items(col, cur["name"]),
    }


_leeches = {}  # leech nid -> (look-alikes' nids, its leech card ids), for the deck on screen. Cleared on every deck page.
_leech_page = [0]  # counts deck pages, so a slow run for a page already left doesn't fill _leeches


def leech_items(col, name):
    """Leeches in this deck, worst first: still under Known after (21 days), not reset to new. Anki's tag stays as it is."""
    page, deck = _leech_page[0], SearchNode(deck=name)
    cids = col.find_cards(col.build_search_string(deck, f"tag:leech -is:new prop:ivl<{known.DAYS}"))
    if not cids or cfg().get("leeches") == "off":
        return []
    lapses = dict(col.db.all(f"select nid, max(lapses) from cards where id in {ids2str(cids)} group by nid"))
    by_nid = {}
    for cid, nid in col.db.all(f"select id, nid from cards where id in {ids2str(cids)}"):
        by_nid.setdefault(nid, []).append(cid)
    names = {}  # note type id -> field names
    rows = []  # (nid, word, reading, meaning) for every note in the deck
    # ponytail: one query for the deck's fields, parsed each deck-page open; cache per note if a big deck drags
    dids = ids2str(col.decks.deck_and_child_ids(col.decks.id_for_name(name)))
    for nid, mid, flds in col.db.all(
            f"select id, mid, flds from notes where id in (select nid from cards where did in {dids} or odid in {dids})"):
        if mid not in names:
            names[mid] = col.models.field_names(col.models.get(mid))
        t = notes.texts(dict(zip(names[mid], flds.split("\x1f"))), mid)
        if t:
            rows += [(nid,) + r for r in progress.back_rows(t[1])]
    index = progress.alike_index(rows)
    mine = {}
    for n, w, r, m in rows:
        if n in lapses:
            mine.setdefault(n, []).append((w, r, m))
    out, found, hints = [], {}, col.get_config(HINTS, {})
    for nid, n in sorted(lapses.items(), key=lambda x: -x[1]):
        words = []
        bold = known.words_from_fields((notes.texts(col.get_note(nid)) or ("",))[0], "") if nid not in mine else ()
        for w, r, m in mine.get(nid) or [(w, "", "") for w in sorted(bold)]:  # no back rows: its bold words
            if not r and progress.KANJI.search(w):  # "成し遂げる = …": the dictionary has the reading. Kana needs none
                hit = next((h for h in jmdict.lookup(w) if h["word"] == w), {})  # lookup falls back to a shorter word
                r, m = hit.get("reading", ""), m or hit.get("meaning", "")
            words.append((w, r, m))
        if not words:  # no word on the card to break down
            continue
        own, like = {w for w, _, _ in words}, {}
        for w, r, _ in words:
            for a in progress.alike(nid, w, r, index, skip=own):
                like.setdefault(a[1], a)
        like = list(like.values())[:4]
        found[nid] = ([a[0] for a in like], by_nid[nid])
        near = progress.closest(words[0][0], like, words[0][1])
        out.append({"nid": nid, "words": words, "lapses": n, "alike": [a[1:] for a in like], "hint": hints.get(str(nid), ""),
                    "near": list(near) if near else None})
    if page == _leech_page[0]:  # whole, at the end, and only if this deck page is still the one on screen
        _leeches.update(found)
    return out


def stats_other(col):  # read-only, runs in a QueryOp. The same panel for any other language, minus the Japanese lists.
    cur = col.decks.current()
    # a filtered deck counts its cards' home deck: on its own it held only the few cards pulled in ("4 words you know")
    home = col.db.scalar("select odid from cards where did = ? and odid group by odid order by count() desc limit 1",
                         cur["id"]) if cur["dyn"] else None
    did = home if home and col.decks.have(home) else cur["id"]
    lang = lang_of(col, did) or ""
    top, zh, base = lang_deck(col, did), lang == "Chinese", wikt_db.base(lang)
    targets, units = lang_words(col, top)
    week = set()
    for _, f, b in sentence_notes(col, top, "introduced:7"):  # bebo and beber are one word: by the dictionary form
        week |= {base(w) for w in known.lang_targets(f, b)} if base else known.lang_targets(f, b)
    # "I know this" words count too, the ones in this deck's sentences (the marks aren't kept per language)
    hit = _lang.get((id(col), top, known.DAYS)) or ()
    toks, text = hit[5] if len(hit) > 5 else (set(), "")
    spaced = lang not in ("Chinese", "Korean", "Vietnamese", "Japanese")  # 학교 is in 학교에, học sinh in two pieces
    mine = {w for w in known.user_words(col) if (w.lower() in toks if spaced else w.lower() in text)}
    easy = [] if cur["dyn"] else [(nid, f, b) for nid, f, b in sentence_notes(col, cur["name"], "is:new -is:suspended -is:buried")
                                  if len(known.lang_unknown(f, b, units, base)) <= 1]
    # the most common word first, like Japanese's frequency list: Chinese by the ranks in cedict.db, the other
    # languages by their own file's (an inflected target by its dictionary form's rank)
    rank = reading.zh_ranks().get if zh else (lambda w: wikt_db.rank(w, lang)) if base else None
    if rank:
        miss = 10 ** 9
        easy.sort(key=lambda e: min((rank(w) or miss for w in known.lang_targets(e[1], e[2])), default=miss))
    _easy[:] = [nid for nid, _, _ in easy]
    out = {"easy": len(easy), "known": len({base(w) for w in targets} | {base(w) for w in mine} if base else targets | mine), "week": sorted(week)}
    if zh:  # HSK readiness: words you know, "I know this" ones too, against the HSK 3.0 lists
        out["hsk"] = progress.jlpt(targets | known.user_words(col), progress.jlpt_words(progress.HSK))
    if lang == "Korean":  # the same against NIKL's learner word list (dictionary forms: 먹었어요 counts as 먹다)
        have = targets | known.user_words(col)
        # short names, like N5 and HSK 1: the list's own Korean ones
        said = {"Beginner": "초급", "Intermediate": "중급", "Advanced": "고급"}
        out["ko"] = [(said.get(lv, lv), k, n) for lv, k, n in progress.jlpt(have | {base(w) for w in have} if base else have,
                                                                  progress.jlpt_words(progress.KO_LEVELS))]
    return out


_easy = []  # note ids of the deck on screen's i+1 cards, best first, from the last stats() run
_home = None  # the deck Study these was pressed in: Next best sends you back there when it runs out
# the filtered decks' names, in the language Bento is shown in; one made in English before still counts (ours)
NEXT = lambda: t("Next best")


LEECH = lambda: t("Leech rescue")
ours = lambda name: name in ("Next best", "Leech rescue", NEXT(), LEECH())
# the deck already made under the English name (before a language change) is reused, not joined by a second one
named = lambda now, en: next((n for n in (now, en) if mw.col.decks.id_for_name(n)), now)


def filtered(name, search, limit, then=None):
    """Gather cards into a filtered deck. Deck options and card order stay as they are; Empty sends them home."""
    col = mw.col
    did = col.decks.id_for_name(name)
    if did and not col.decks.is_filtered(did):  # a normal deck already has the name: leave it alone
        return tooltip(t('There’s already a deck called "{name}". Rename it and try again.', name=name))
    d = col.sched.get_or_create_filtered_deck(did or 0)
    d.name = name
    del d.config.search_terms[1:]
    term = d.config.search_terms[0] if d.config.search_terms else d.config.search_terms.add()
    term.search, term.limit, term.order = search, limit, term.ADDED
    d.config.reschedule = True  # answers count, the same as studying in the home deck
    global _home
    _home = col.decks.current()["id"]

    def opened(out):
        col.decks.select(out.id)
        mw.moveToState("overview")

    add_or_update_filtered_deck(parent=mw, deck=d).success(then or opened).run_in_background()


def leech_study(nid):
    """Study together: the leech and its look-alikes, back to back. A suspended leech comes back first."""
    col = mw.col
    alike, cids = _leeches.get(nid, ([], []))
    name = named(LEECH(), "Leech rescue")
    did = col.decks.id_for_name(name)
    if did and not col.decks.is_filtered(did):  # filtered() says so; check first so nothing is unsuspended for nothing
        return filtered(name, "", 0)
    col.sched.unsuspend_cards(cids)  # only the leech cards: a sibling suspended on purpose stays so
    filtered(name, f"nid:{','.join(map(str, [nid] + alike))}", 100)


HINTS = "bentoHints"  # {nid: Tell apart line}, in the collection's config: it syncs, and no note type changes


def save_hint(nid, text):
    hints = dict(mw.col.get_config(HINTS, {}))
    text = " ".join(text.split())[:progress.HINT_MAX]
    if text:
        hints[str(nid)] = text
    else:
        hints.pop(str(nid), None)
    mw.col.set_config(HINTS, hints)
    tooltip(t("Saved. It shows under the Don’t mix up pair.") if text else t("Removed."))
    mw.overview.refresh()  # the sheet comes back open, with the line saved


PAIRS = "bentoPairs"  # {deck name: progress.pairs()}, saved when its deck page loads, so a card can find its pair fast


OFF = "bentoPairsOff"  # pairs dismissed on a card; in the collection, so it syncs


def card_pair(nid):
    return next((d[str(nid)] for d in mw.col.get_config(PAIRS, {}).values() if str(nid) in d), None)


def dismiss_pair(off):
    p = card_pair(mw.reviewer.card.nid)
    if not p:
        return
    key, keys = progress.pair_key(p["a"], p["b"]), set(mw.col.get_config(OFF, []))
    keys.add(key) if off else keys.discard(key)
    mw.col.set_config(OFF, sorted(keys))


def save_pairs(deck, items):
    """Keep this deck's Don't mix up pairs; write only when they changed, so opening a deck doesn't dirty the collection.
    ponytail: a deck's pairs refresh only when its page opens; a stale pair lingers until then."""
    new = json.loads(json.dumps(progress.pairs(items)))
    old = mw.col.get_config(PAIRS, {})
    if old.get(deck, {}) != new:
        mw.col.set_config(PAIRS, {**{k: v for k, v in old.items() if k != deck and mw.col.decks.id_for_name(k)},  # renamed or deleted decks go
                                   **({deck: new} if new else {})})


def hint(text, card, kind):
    """Don't mix up: the leech or its look-alike next to the other, plus the leech's own hook, under the answer."""
    if kind not in ("reviewAnswer", "previewAnswer") or cfg().get("mixup") == "off":  # its own row in Settings' Deck page
        return text
    p = card_pair(card.nid)
    if not p or progress.pair_key(p["a"], p["b"]) in mw.col.get_config(OFF, []):
        return text
    return text + progress.pair_html(p["a"], p["b"], mw.col.get_config(HINTS, {}).get(p["hook"], ""),
                                     dismiss=kind == "reviewAnswer")  # the previewer can't answer the button


gui_hooks.card_will_show.append(hint)  # after inject: plain text under everything else


def leech_reset(nid):
    cids = _leeches.get(nid, ([], []))[1]  # only the leech cards: a healthy sibling keeps its schedule
    CollectionOp(parent=mw, op=lambda col: col.sched.schedule_cards_as_new(cids, restore_position=True, reset_counts=True)) \
        .success(lambda _: tooltip(t("Reset. It starts over as a new card. Edit > Undo brings it back."))).run_in_background()


def next_best(n):
    """Gather the n best i+1 cards into the Next best filtered deck, most common word first."""
    col = mw.col
    pick = _easy[:n]
    if not pick:
        return tooltip(t("No cards to study."))
    order = {nid: i for i, nid in enumerate(pick)}

    def done(out):
        if not mw.col:  # the profile closed while the deck was built
            return
        build = col.undo_status().last_step  # the reorder joins the build's undo step: one Undo takes both back
        # No filtered-deck order is "most common word first", so hand the build's own slots out in _easy's order.
        # Only the filtered deck's slots move: Empty puts each card back at its home position.
        cards = [col.get_card(cid) for cid in col.decks.cids(out.id)]
        slots = sorted(c.due for c in cards)
        cards.sort(key=lambda c: (order.get(c.nid, len(order)), c.ord))
        for c, due in zip(cards, slots):
            c.due = due
        col.update_cards(cards)
        col.merge_undo_entries(build)
        col.decks.select(out.id)
        mw.moveToState("overview")

    # no limit of n: the search already holds just the picked notes, and n counted cards, so a note with two new
    # cards pushed the last picks out
    filtered(named(NEXT(), "Next best"), f"nid:{','.join(map(str, pick))} is:new", 9999, done)


def back_home(new, old):
    """Next best ran out: drop the empty filtered deck (any card still in it goes home) and open the deck it came from."""
    col = mw.col
    if new != "overview" or old != "review" or not col:
        return
    cur = col.decks.current()
    if not ours(cur["name"]) or not cur["dyn"] or any(col.sched.counts()):
        return
    # nothing shows, but a daily limit can hide new or due cards that are still left: keep the deck for tomorrow.
    # Learning cards waiting on a step aren't counted: they go home with the rest and carry on there
    left = col.db.scalar("select count() from cards where did = ? and (queue = 0 or (queue = 2 and due <= ?))",
                         cur["id"], col.sched.today)
    if left:
        return tooltip(t("Daily limit reached. {n} {deck} card left for tomorrow.", n=left, deck=cur["name"]) if left == 1
                       else t("Daily limit reached. {n} {deck} cards left for tomorrow.", n=left, deck=cur["name"]))
    home = _home if _home and col.decks.get(_home, default=False) else None

    def gone(_):
        if home:
            col.decks.select(home)
        mw.moveToState("overview" if home else "deckBrowser")
        tooltip(t("That’s the {deck} cards done.", deck=cur["name"]))

    remove_decks(parent=mw, deck_ids=[cur["id"]], deck_name=cur["name"]).success(gone).run_in_background()


gui_hooks.state_did_change.append(back_home)


def forget_sheet(new_state, _old):
    """An open sheet comes back only after a redraw or Study together's round trip, not hours later: leaving for the
    deck list or a normal review forgets it."""
    if new_state == "deckBrowser" or (new_state == "review" and mw.col.decks.current()["name"] not in ("Leech rescue", LEECH())):
        mw.web.eval("try { sessionStorage.removeItem('ah-sheet') } catch (e) {}")  # a page with no storage throws


gui_hooks.state_did_change.append(forget_sheet)


def gram_deck_id(col):
    """The Grammar subdeck for the deck on screen, if it exists and isn't the deck on screen."""
    cur = col.decks.current()
    name = decks.target(cur["name"], "grammar", cfg())
    did = name and col.decks.id_for_name(name)
    return did if did and did != cur["id"] else None


def on_overview(overview, content):
    col = mw.col
    _leeches.clear()  # a new deck page: only the leeches it lists (if any) can be acted on
    _leech_page[0] += 1
    lang = lang_of(col)
    ja = lang == "Japanese"
    content.table += prefs_html(decks.gear_keys(ja))
    targets = lang or decks.has_targets(sample(col))
    if lang == "" or not targets:  # a word count means nothing in a medicine deck
        return
    deck = mw.col.decks.current()["name"]
    key = f"{mw.col.path}|{deck}"
    old = _last.get(key, "")
    old = old if isinstance(old, str) else ""
    # inert until recounted: the buttons act on lists from the count, which may still be another deck's
    content.table += f'<div id="ah-stats"{" inert" if old else ""}>{old}</div>'
    name = ja and decks.target(mw.col.decks.current()["name"], "grammar", cfg())
    where = name and (name.split("::", 1)[1], bool(gram_deck_id(mw.col)))
    top = deck.split("::")[0]

    def done(res):
        if not mw.col or mw.col.decks.current()["name"] != deck:  # profile closed, or on another deck by now
            return
        if "leeches" in res and not mw.col.decks.is_filtered(mw.col.decks.current()["id"]):
            save_pairs(deck, res["leeches"])
        page = progress.panel_html(dict(res, pick=cfg().get("next_pick"), cfg=cfg() if ja else None, gram_deck=where, top=top, deck=deck, lang=lang))
        if page != old:
            _last[key] = page
            save_last()
        # a sheet open before the page redrew (Reset, Study together's way back) opens again, on the same deck only
        overview.web.eval(f"""(d => {{ if (!d) return; if ({json.dumps(page != old)}) d.innerHTML = {json.dumps(page)}; d.inert = false;
            let k = ''; try {{ k = sessionStorage.getItem('ah-sheet') || '' }} catch (e) {{}}  // a page with no storage throws
            const [id, at] = k.split('|'), s = id && document.getElementById(id);
            if (s && s.dataset.deck === at) s.showModal(); }})(document.getElementById('ah-stats'))""")

    QueryOp(parent=mw, op=stats if ja else stats_other, success=done).failure(lambda e: print("bento helper:", e)).run_in_background()


gui_hooks.overview_will_render_content.append(on_overview)


# --- First-run welcome on the deck list: pick a language, then make a deck or bring your own ---
_made = None   # {"did", "lang"} right after "Make my deck", for the "ready" view
_open = False  # Create Deck was clicked: show the setup again
_armed = None  # (time, {top deck id: card count}, language) while an import started from the welcome may still finish


def _counts(col):
    out = {}
    for did, n in col.db.all("select case when odid then odid else did end, count() from cards group by 1"):
        if col.decks.have(did):
            top = _top(col, did)
            out[top] = out.get(top, 0) + n
    return out


def on_browser(browser, content):
    # Bento's Settings opens over the deck list and lists every setting, Japanese ones too (they only act on a Japanese deck)
    names = [d for d in mw.col.decks.all_names_and_ids(skip_empty_default=True, include_filtered=False) if "::" not in d.name]
    html = prefs_html(decks.gear_keys(True))
    try:  # the languages of this collection's decks: Settings shows only the Readings rows that fit one of them. Picks on
        # decks still here, and each top deck's own language, picked or guessed from its notes (readings() guesses Korean too)
        picked = {l for d, l in deck_langs(mw.col).items() if l and str(d).isdigit() and mw.col.decks.get(int(d), default=False)}
        html += _js("ahLangs", sorted(picked | {l for d in names if (l := lang_of(mw.col, d.id))}))
    except Exception as e:
        print("bento helper:", e)
    solo = bool(_made or _open or not is_welcomed(mw.col))
    if solo:  # the setup is its own screen: setup.js hides the deck list, and Create Deck's bar goes until it's done
        n = _counts(mw.col)
        tops = []
        for d in names:
            s = sample(mw.col, d.id)
            tops.append([d.id, d.name, lang_of(mw.col, d.id), n.get(d.id, 0), decks.has_targets(s)])
        feats = {k: cfg().get(k, decks.DEFAULTS[k]) for k in decks.CHOICES}
        # sample cards: offered on a new Japanese deck that's still empty
        made = _made and dict(_made, samples=len(starter.SAMPLES_FOR.get(_made["lang"], ())) if not n.get(_made["did"]) else 0)
        html += _js("ahSetup", {"decks": [t for t in tops if t[3]], "made": made, "open": _open, "feats": feats,
                                "level": mw.col.get_config(kanji.LEVEL, "new"),
                                # each language's own dictionary download, in MB, for the setup's "Downloads once" line
                                "mb": {l: dicts.SIZE_MB.get(wikt_db.file(l), 0) for l in wikt_db.CODE}})
        html += f'<link rel="stylesheet" href="{WEB}setup.css"><script src="{WEB}langs.js"></script><script src="{WEB}setup.js"></script>'
    global _solo
    _solo = solo
    content.stats += html


_backed_up = None  # the collection the setup backup was made for, this session


def setup(d):
    global _made, _armed, _open, _backed_up
    _open = False
    col, do = mw.col, d.get("do")
    # first setup in this profile: a backup first, so Open Backup undoes all of Bento. Once a session: Import, then
    # Cancel, used to freeze Anki for a fresh full backup each time
    if not starter.welcomed(col) and _backed_up != id(col):
        try:
            col.create_backup(backup_folder=mw.pm.backupFolder(), force=True, wait_for_completion=True)
            _backed_up = id(col)
        except Exception:
            pass  # ponytail: no backup is no reason to block setup; Anki's own timed backups still run
    clean = lambda s: (s or "").strip()[:60].replace("::", " ")
    lang = clean(d.get("lang"))
    if isinstance(d.get("feats"), dict):  # the ticks: word lookup, furigana, JLPT
        set_cfg(d["feats"])
    if d.get("level") in kanji.LEVELS:  # Japanese: kanji they know already get no furigana from the start
        col.set_config(kanji.LEVEL, d["level"])
        kanji.forget()
        warm()  # scanned before the first card, so its readings already skip those kanji
    if do == "make" and lang:
        did = col.decks.id(lang)  # the existing deck if there's one by that name
        set_lang(did, lang, new=True)
        _made = {"did": did, "lang": lang}
    elif do == "use":  # their own decks: only the language is remembered, cards and note types stay as they are
        rows = [(x[0], clean(x[1])) for x in d.get("decks") or [] if col.decks.have(x[0] or 0)]
        set_langs(col, {str(did): l for did, l in rows})  # "": a plain deck
        starter.welcome(col)
        picked = [r for r in rows if r[1]]
        if picked:
            col.decks.select(picked[0][0])
            fit.learn(col, fit.mids(col, [r[0] for r in picked]))  # each note type's fields, read from the decks themselves
    elif do == "import" and lang:
        from aqt.import_export.importing import get_file_path, import_file
        path = get_file_path(mw)
        if not path:  # cancelled: nothing to watch, or the next card added anywhere would set its deck's language
            return
        _armed = (time.time(), _counts(col), lang, id(col))
        # their own deck: its review history and deck options come along, so they carry on where they were. Anki's
        # import page starts with both unticked; these are its own remembered defaults, and they can still untick them
        col.set_config("withScheduling", True)
        col.set_config("withDeckConfigs", True)
        return import_file(mw, path)
    elif do == "later":
        starter.welcome(col)
    elif do == "add" and _made:
        col.decks.select(_made["did"])
        _made = None
        mw.deckBrowser.refresh()
        import aqt
        return aqt.dialogs.open("AddCards", mw)
    elif do == "samples" and _made:  # a few cards to try it on, then the deck's page with Study now
        did = _made["did"]
        starter.samples(col, did, _made["lang"])
        _made = None
        col.decks.select(did)
        return mw.moveToState("overview")
    elif do == "close":
        _made = None
    elif do == "plain":  # not a language deck: Anki's own Create Deck, and the setup is done
        starter.welcome(col)
        mw.deckBrowser.refresh()
        return mw.deckBrowser._on_create()
    mw.deckBrowser.refresh()


# ponytail: "the deck that grew most" is a guess. A card added to another deck while the import dialog is open could win.
def on_op(changes, handler):
    global _armed
    if not _armed or not changes.card or not mw.col:
        return
    if type(handler).__name__ in ("AddCards", "NewAddCards"):  # a card typed in by hand (either Add window) isn't the import
        return
    if mw.state == "review":  # an import runs from the deck list; New card or Undo while reviewing isn't it
        return
    at, before, lang, owner = _armed
    if time.time() - at > 900 or owner != id(mw.col):  # never happened (cancelled), or a .colpkg swapped the collection
        _armed = None
        return
    grew = {k: n - before.get(k, 0) for k, n in _counts(mw.col).items()}
    top = max(grew, key=grew.get, default=None)
    if top is None or grew[top] <= 0:
        return
    _armed = None
    if deck_lang(mw.col, top) is not None:  # a deck already picked (even as not a language deck) keeps its pick
        return
    set_lang(top, lang)
    mw.col.decks.select(top)
    tooltip(t("{deck} is set up for {lang}.", deck=mw.col.decks.name(top), lang=decks.lang_name(lang)))
    fit.learn(mw.col, fit.mids(mw.col, [top]))  # the imported note types' fields, read from the deck itself
    mw.progress.single_shot(0, lambda: mw.moveToState("overview"))  # after Anki's own refresh for this op


def forget_profile(*_):
    """A profile is closing: an import watched, a deck just made or a Next best home belong to it, not the next one."""
    global _armed, _made, _open, _home, _refresh_wait
    _armed = _made = _home = None
    _open = _refresh_wait = False
    _lang.clear()  # keyed by id(collection): the next profile's collection can get the same id
    _texts.clear()
    notes.PICKS.clear()  # the next profile's own picks load when it opens


gui_hooks.deck_browser_will_render_content.append(on_browser)
gui_hooks.operation_did_execute.append(on_op)
gui_hooks.profile_will_close.append(forget_profile)
_solo = False


def on_bar(web_content, context):  # the setup is its own screen: Create Deck's bar draws empty, and Anki sizes it to nothing
    if _solo and isinstance(context, DeckBrowserBottomBar):
        web_content.body = ""
        web_content.head += "<style>html, body { height: 0; margin: 0; padding: 0; overflow: hidden; }</style>"


gui_hooks.webview_will_set_content.append(on_bar)
