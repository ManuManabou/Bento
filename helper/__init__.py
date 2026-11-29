"""Bento Helper: tap a word on the answer side to look it up (JMdict, offline), + Add puts it on the note."""
import json
import time

from anki.collection import SearchNode
from anki.utils import ids2str
from aqt import gui_hooks, mw
from aqt.operations.scheduling import add_or_update_filtered_deck
from aqt.utils import tooltip
from aqt.deckbrowser import DeckBrowser
from aqt.operations import CollectionOp, QueryOp
from aqt.operations.note import update_note
from aqt.overview import Overview
from aqt.reviewer import Reviewer

from . import decks, freq, grammar, jmdict, kanji, known, notes, progress, wiktionary

mw.addonManager.setWebExports(__name__, r"web/.*")
WEB = f"/_addons/{mw.addonManager.addonFromModule(__name__)}/web/"


# --- Subdeck settings (config.json, edited on the deck screen) ---
def cfg():
    return dict(decks.DEFAULTS, **(mw.addonManager.getConfig(__name__) or {}))


def set_cfg(d):
    mw.addonManager.writeConfig(__name__, decks.merge(cfg(), d))


def route(col, did, kind, conf):
    """Deck for a new card: the subdeck for this kind (made if missing), else the card's own deck."""
    name = decks.target(col.decks.name(did), kind, conf)
    if not name:
        return did
    found = col.decks.id_for_name(name)
    if found:
        return did if col.decks.is_filtered(found) else found
    new = col.decks.id(name, create=True)
    d = col.decks.get(new)
    d["conf"] = col.decks.get(did)["conf"]  # same options preset, so scheduling doesn't change
    col.decks.save(d)
    return new


def add_new(col, note, did, kind, conf):
    """Subdeck (if new) and note as one undo step, so Undo takes both away."""
    pos = col.add_custom_undo_entry("Add Note")
    col.add_note(note, route(col, did, kind, conf))
    return col.merge_undo_entries(pos)


def warm(*_):
    """Scan for known words and kanji off the main thread, so a card never waits on it."""
    if mw.col and not (known.fresh(mw.col) and kanji.fresh(mw.col)):
        QueryOp(parent=mw, op=lambda col: (known.known_words(col), kanji.known_kanji(col)),
                success=lambda _: None).failure(lambda e: None).run_in_background()


def _js(name, value):
    return f"<script>window.{name} = " + json.dumps(value, ensure_ascii=False).replace("</", "<\\/") + ";</script>"


def sample(col, did=None):
    """Up to 50 notes' field text from this deck (default: the one open), subdecks included."""
    dids = col.decks.deck_and_child_ids(did or col.decks.get_current_id())
    return col.db.list(f"select n.flds from cards c join notes n on n.id = c.nid where c.did in {ids2str(dids)} limit 50")


def japanese(col, did=None):
    """Is this deck (default: the one open) Japanese?"""
    return decks.is_japanese(sample(col, did))


def sentence_notes(col, deck, search):
    """[(note id, Front, Back)] in a deck and its subdecks."""
    out = []
    for nid in col.find_notes(col.build_search_string(SearchNode(deck=deck), search)):
        n = col.get_note(nid)
        if "Front" in n and "Back" in n:
            out.append((nid, n["Front"], n["Back"]))
    return out


# Decks that aren't Japanese: known words come from the deck's own mature notes, not the Japanese lists.
_lang = {}  # (collection, top deck) -> (time, target words, known units)


def lang_fresh(col, top):
    hit = _lang.get((id(col), top))
    return bool(hit) and time.time() - hit[0] < 1800  # ponytail: 30 min, like known.py


def lang_words(col, top):
    """(target words, known units) for a top-level deck. Words marked "I know this" count right away."""
    if not lang_fresh(col, top):
        _lang[(id(col), top)] = (time.time(), *known.lang_known((f, b) for _, f, b in sentence_notes(col, top, "prop:ivl>=21")))
    _, targets, units = _lang[(id(col), top)]
    return targets, units | known.tokens(" ".join(known.user_words()))


def prefs_html(keys):
    """The gear with these settings, plus known kanji for smart furigana (only from a finished scan: until then every reading stays)."""
    c = cfg()
    ks = _js("ahCfg", {k: c[k] for k in keys})
    try:
        if "furigana" in keys and kanji.fresh(mw.col):
            ks += _js("ahKanji", "".join(sorted(kanji.known_kanji(mw.col))))
    except Exception:
        pass
    return ks + f'<link rel="stylesheet" href="{WEB}prefs.css"><script src="{WEB}prefs.js"></script>'


def inject(text, card, kind):
    if kind not in ("reviewQuestion", "reviewAnswer"):
        return text
    try:
        # a card: just the reading settings (JLPT readiness lives on the deck page)
        ja = japanese(mw.col, card.odid or card.did)
        gear = prefs_html(tuple(k for k in decks.gear_keys(ja) if k != "jlpt"))
    except Exception:
        ja, gear = True, ""
    if kind == "reviewQuestion":  # Anki keeps the page between sides, so drop the answer-side popup and listeners
        return text + gear + "<script>document.querySelectorAll('.ah-pop').forEach(e => e.remove()); window.ahOff && ahOff()</script>"
    if cfg()["lookup"] == "off":
        return text + gear
    ks = gear + _js("ahJa", ja)  # off: the card template's Jisho links give way to the popup
    try:
        c = cfg()
        ks += _js("ahSubs", {k: c[k + "_name"] if c[k + "_sub"] else None for k in ("particle", "grammar")})
        # known words and grammar only from a finished scan: until then no underlines rather than wrong ones
        if not ja:
            top = mw.col.decks.name(card.odid or card.did).split("::")[0]
            if lang_fresh(mw.col, top):
                ks += _js("ahKnown", sorted(lang_words(mw.col, top)[1]))
            else:
                QueryOp(parent=mw, op=lambda col: lang_words(col, top), success=lambda _: None).failure(lambda e: None).run_in_background()
        elif known.fresh(mw.col):
            have = known.known_grammar(mw.col)
            ks += _js("ahKnown", sorted(known.known_words(mw.col)))
            ks += _js("ahGrammar", [{k: p[k] for k in ("label", "level", "meaning", "rx")}
                                    for p in grammar.load() if p["label"] not in have])
        warm()  # no-op once both scans are fresh
    except Exception:
        pass
    return text + ks + f'<link rel="stylesheet" href="{WEB}lookup.css"><script src="{WEB}lookup.js"></script>'


def show(res):
    mw.reviewer.web.eval(f"window.ahShow && ahShow({json.dumps(res)})")


def lookup(surface, tail="", bases=()):
    card = mw.reviewer.card
    note = card.note()
    # Japanese: JMdict, offline. Chinese and anything else: Wiktionary. Han alone goes by the card's deck (see wiktionary.pick).
    kind = wiktionary.pick(surface, japanese(mw.col, card.odid or card.did))
    tag = freq.tag if kind == "ja" else (lambda w: {})  # the frequency list is Japanese

    def done(fut):
        try:
            hits = fut.result()
        except Exception:
            return show({"surface": surface, "error": "Couldn't reach the dictionary"})
        if not hits:
            return show({"surface": surface, "error": "No match"})
        back = note["Back"] if "Back" in note else ""
        show({"surface": surface, "items": [dict(h, exists=notes.has_row(back, h["word"]), **tag(h["word"])) for h in hits]})

    if kind == "ja":
        run = lambda: jmdict.lookup(surface, tail, bases)
    else:
        run = lambda: wiktionary.lookup(surface, lang="Chinese" if kind == "zh" else "")
    mw.taskman.run_in_background(run, done)


def add(d):
    note = mw.reviewer.card.note()
    if "Back" not in note or "Front" not in note:
        return show({"surface": d["surface"], "error": "This note type has no Front and Back fields"})
    if notes.has_row(note["Back"], d["word"]):
        return show({"surface": d["surface"], "error": "Already on card"})
    note["Back"] = notes.add_row(note["Back"], d["word"], d["reading"], d["meaning"])
    note["Front"] = notes.bold_word(note["Front"], d["surface"])
    # Undoable; the reviewer redraws the answer by itself when note text changes.
    update_note(parent=mw, note=note).run_in_background()


# --- New card (feature 2) ---
def new_done(word, error=None, deck=None):
    r = {"word": word, "ok": not error, "error": error, "deck": deck and deck.replace("::", " › ")}
    mw.reviewer.web.eval(f"window.ahNewDone && ahNewDone({json.dumps(r)})")


def make_new(d, kind=None):
    """New card from this one. kind "grammar": d has label/meaning/match; else a word (maybe a particle)."""
    key = d["label"] if kind == "grammar" else d["word"]
    card = mw.reviewer.card
    old = card.note()
    if "Front" not in old or "Back" not in old:
        return new_done(key, "This note type has no Front and Back fields")
    note = mw.col.new_note(old.note_type())
    if kind == "grammar":
        note["Front"], note["Back"] = notes.gram_note_fields(old["Front"], old["Back"], d["match"], d["label"], d["meaning"])
    else:
        note["Front"], note["Back"] = notes.new_note_fields(old["Front"], old["Back"], d["surface"], d["word"], d["reading"], d["meaning"])
        kind = "particle" if d.get("particle") else None
    for f in ("Audio", "Screenshot"):
        if f in note and f in old:
            note[f] = old[f]
    note.tags = ["bento"]
    did, conf = card.odid or card.did, cfg()  # odid is set while the card sits in a filtered deck
    CollectionOp(parent=mw, op=lambda col: add_new(col, note, did, kind, conf)).success(
        lambda _: new_done(key, deck=mw.col.decks.name(note.cards()[0].did))).failure(lambda e: new_done(key, str(e))).run_in_background()


def on_message(handled, message, context):
    if message.startswith("ah:cfg:") and isinstance(context, (DeckBrowser, Overview, Reviewer)):  # deck-screen settings and the gear
        set_cfg(json.loads(message[len("ah:cfg:"):]))
        return (True, None)
    if message == "ah:open:grammar" and isinstance(context, Overview):  # the "in Grammar subdeck" link
        did = gram_deck_id(mw.col)
        if did:
            mw.col.decks.select(did)
            mw.moveToState("overview")
        return (True, None)
    if message == "ah:nextbest" and isinstance(context, Overview):  # Study these
        next_best()
        return (True, None)
    if not message.startswith("ah:") or not isinstance(context, Reviewer):
        return handled
    if mw.reviewer.card:
        if message.startswith("ah:lookup:"):
            d = json.loads(message[len("ah:lookup:"):])
            lookup(d["surface"], d.get("tail", ""), d.get("bases") or ())
        elif message.startswith("ah:add:"):
            add(json.loads(message[len("ah:add:"):]))
        elif message.startswith("ah:new:"):
            make_new(json.loads(message[len("ah:new:"):]))
        elif message.startswith("ah:newgram:"):
            make_new(json.loads(message[len("ah:newgram:"):]), "grammar")
        elif message.startswith("ah:know:"):  # "I know this"
            known.mark_known(json.loads(message[len("ah:know:"):])["word"])
        elif message.startswith("ah:knowgram:"):  # "I know this" on a grammar point
            known.mark_known(json.loads(message[len("ah:knowgram:"):])["label"], grammar.USER)
    return (True, None)


gui_hooks.card_will_show.append(inject)
gui_hooks.webview_did_receive_js_message.append(on_message)
gui_hooks.profile_did_open.append(warm)


# --- Progress panel on the deck screen (under Study Now) ---
def stats(col):  # read-only, runs in a QueryOp
    since = (col.sched.day_cutoff - 7 * 86400) * 1000
    nids = col.db.list(
        "select distinct c.nid from cards c join (select cid, min(id) f from revlog group by cid) r "
        "on r.cid = c.id where r.f >= ?", since)
    week = set()
    for nid in nids:
        n = col.get_note(nid)
        if "Front" in n and "Back" in n and known.KANA.search(n["Front"]):
            week |= known.words_from_fields(n["Front"], n["Back"])
    words, have, points = known.known_words(col), known.known_grammar(col), grammar.load()
    levels = sorted({p["level"] for p in points}, reverse=True)  # N5, N4, N3
    cur, easy = col.decks.current(), []
    if not cur["dyn"]:  # new cards in this deck with just one word you don't know yet
        vocab = freq.table()
        # ponytail: reads every new note each time the deck opens; fine for a few thousand, cache per note if it drags
        for nid in col.find_notes(col.build_search_string(SearchNode(deck=cur["name"]), "is:new -is:suspended -is:buried")):
            n = col.get_note(nid)
            if "Front" in n and "Back" in n and len(known.unknown(n["Front"], n["Back"], words, vocab)) <= 1:
                easy.append(nid)
    _easy[:] = easy
    return {
        "easy": len(easy),
        "known": len(words), "cov": progress.coverage(words, freq.rank), "week": sorted(week),
        "grammar": [(lv, sum(p["label"] in have for p in points if p["level"] == lv),
                     sum(p["level"] == lv for p in points)) for lv in levels],
        "jlpt": progress.jlpt(words),
    }


def stats_other(col):  # read-only, runs in a QueryOp. The same panel for any other language, minus the Japanese lists.
    cur = col.decks.current()
    top = cur["name"].split("::")[0]
    targets, units = lang_words(col, top)
    week = set()
    for _, f, b in sentence_notes(col, top, "introduced:7"):
        week |= known.words_from_fields(f, b)
    easy = [] if cur["dyn"] else [nid for nid, f, b in sentence_notes(col, cur["name"], "is:new -is:suspended -is:buried")
                                  if len(known.lang_unknown(f, b, units)) <= 1]
    _easy[:] = easy
    return {"easy": len(easy), "known": len(targets), "week": sorted(week)}


_easy = []  # note ids of the deck on screen's i+1 cards, from the last stats() run
NEXT = "Next best"


def next_best():
    """Gather the i+1 cards into a filtered deck. Deck options and card order stay as they are; Empty sends them home."""
    col = mw.col
    did = col.decks.id_for_name(NEXT)
    if not _easy or (did and not col.decks.is_filtered(did)):  # a normal deck already has the name: leave it alone
        return tooltip(f'There\'s already a deck called "{NEXT}". Rename it and try again.' if _easy else "No cards to study.")
    d = col.sched.get_or_create_filtered_deck(did or 0)
    d.name = NEXT
    del d.config.search_terms[1:]
    t = d.config.search_terms[0] if d.config.search_terms else d.config.search_terms.add()
    t.search, t.limit, t.order = f"nid:{','.join(map(str, _easy))} is:new", len(_easy), t.ADDED
    d.config.reschedule = True  # answers count, the same as studying in the home deck

    def done(out):
        col.decks.select(out.id)
        mw.moveToState("overview")

    add_or_update_filtered_deck(parent=mw, deck=d).success(done).run_in_background()


def gram_deck_id(col):
    """The Grammar subdeck for the deck on screen, if it exists and isn't the deck on screen."""
    cur = col.decks.current()
    name = decks.target(cur["name"], "grammar", cfg())
    did = name and col.decks.id_for_name(name)
    return did if did and did != cur["id"] else None


def on_overview(overview, content):
    seen = sample(mw.col)
    ja = decks.is_japanese(seen)
    content.table += prefs_html(decks.gear_keys(ja))
    if not ja and not decks.has_targets(seen):  # a word count means nothing in a medicine deck
        return
    content.table += '<div id="ah-stats"></div>'
    name = ja and decks.target(mw.col.decks.current()["name"], "grammar", cfg())
    where = name and (name.split("::", 1)[1], bool(gram_deck_id(mw.col)))
    top = mw.col.decks.current()["name"].split("::")[0]

    def done(res):
        page = progress.panel_html(dict(res, cfg=cfg() if ja else None, gram_deck=where, top=top))
        overview.web.eval(f"(d => d && (d.innerHTML = {json.dumps(page)}))(document.getElementById('ah-stats'))")

    QueryOp(parent=mw, op=stats if ja else stats_other, success=done).failure(lambda e: None).run_in_background()


gui_hooks.overview_will_render_content.append(on_overview)
gui_hooks.deck_browser_will_render_content.append(
    lambda browser, content: setattr(content, "stats", content.stats + prefs_html(decks.GENERAL)))
