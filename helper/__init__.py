"""Anki Helper: tap a word on the answer side to look it up on Jisho, + Add puts it on the note."""
import json

from aqt import gui_hooks, mw
from aqt.operations.note import update_note
from aqt.overview import Overview
from aqt.reviewer import Reviewer

from . import decks, freq, grammar, jisho, known, notes, progress, wiktionary

mw.addonManager.setWebExports(__name__, r"web/.*")
WEB = f"/_addons/{mw.addonManager.addonFromModule(__name__)}/web/"


# --- Subdeck settings (config.json, edited on the deck screen) ---
def cfg():
    return dict(decks.DEFAULTS, **(mw.addonManager.getConfig(__name__) or {}))


def set_cfg(d):
    c = cfg()
    for k, v in d.items():
        if k in decks.DEFAULTS:
            c[k] = bool(v) if k.endswith("_sub") else str(v).strip()[:60]
    mw.addonManager.writeConfig(__name__, c)


def route(did, kind):
    """Deck for a new card: the subdeck for this kind (made if missing), else the card's own deck."""
    name = decks.target(mw.col.decks.name(did), kind, cfg())
    if not name:
        return did
    found = mw.col.decks.id_for_name(name)
    if found:
        return did if mw.col.decks.is_filtered(found) else found
    new = mw.col.decks.id(name, create=True)
    d = mw.col.decks.get(new)
    d["conf"] = mw.col.decks.get(did)["conf"]  # same options preset, so scheduling doesn't change
    mw.col.decks.save(d)
    return new


def inject(text, card, kind):
    if kind == "reviewQuestion":  # Anki keeps the page between sides, so drop the answer-side popup
        return text + "<script>document.querySelectorAll('.ah-pop').forEach(e => e.remove())</script>"
    if kind != "reviewAnswer":
        return text
    # known-words block
    try:
        words = json.dumps(sorted(known.known_words(mw.col)), ensure_ascii=False).replace("</", "<\\/")
        ks = "<script>window.ahKnown = " + words + ";</script>"
    except Exception:
        ks = ""
    # grammar block: only the points not known yet
    try:
        have = known.known_grammar(mw.col)
        todo = [{k: p[k] for k in ("label", "level", "meaning", "rx")} for p in grammar.load() if p["label"] not in have]
        c = cfg()
        subs = {k: c[k + "_name"] if c[k + "_sub"] else None for k in ("particle", "grammar")}
        ks += "<script>window.ahSubs = " + json.dumps(subs, ensure_ascii=False).replace("</", "<\\/") + ";</script>"
        ks += "<script>window.ahGrammar = " + json.dumps(todo, ensure_ascii=False).replace("</", "<\\/") + ";</script>"
    except Exception:
        pass
    return text + ks + f'<link rel="stylesheet" href="{WEB}lookup.css"><script src="{WEB}lookup.js"></script>'


def show(res):
    mw.reviewer.web.eval(f"window.ahShow && ahShow({json.dumps(res)})")


def lookup(surface, tail=""):
    note = mw.reviewer.card.note()

    def done(fut):
        try:
            hits = fut.result()
        except Exception:
            return show({"surface": surface, "error": "Couldn't reach the dictionary"})
        if not hits:
            return show({"surface": surface, "error": "No match"})
        back = note["Back"] if "Back" in note else ""
        show({"surface": surface, "items": [dict(h, exists=notes.has_row(back, h["word"]), **freq.tag(h["word"])) for h in hits]})

    # Any language: Jisho for Japanese, Wiktionary for the rest.
    source = jisho if wiktionary.pick(surface) == "ja" else wiktionary
    mw.taskman.run_in_background(lambda: source.lookup(surface, tail), done)


def add(d):
    note = mw.reviewer.card.note()
    if "Back" not in note or "Front" not in note:
        return show({"surface": d["surface"], "error": "This note type has no Front and Back fields"})
    if notes.has_row(note["Back"], d["word"]):
        return
    note["Back"] = notes.add_row(note["Back"], d["word"], d["reading"], d["meaning"])
    note["Front"] = notes.bold_word(note["Front"], d["surface"])
    # Undoable; the reviewer redraws the answer by itself when note text changes.
    update_note(parent=mw, note=note).run_in_background()


# --- New card (feature 2) ---
def new_done(word, error=None):
    mw.reviewer.web.eval(f"window.ahNewDone && ahNewDone({json.dumps({'word': word, 'ok': not error, 'error': error})})")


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
    note.tags = ["anki-helper"]
    try:
        did = route(card.odid or card.did, kind)  # odid is set while the card sits in a filtered deck
    except Exception as e:
        return new_done(key, f"Couldn't make the subdeck: {e}")
    try:
        from aqt.operations.note import add_note
        add_note(parent=mw, note=note, target_deck_id=did).success(lambda _: new_done(key)).failure(
            lambda e: new_done(key, str(e))).run_in_background()
    except ImportError:  # older Anki: not undoable
        mw.col.add_note(note, did)
        new_done(key)


def on_message(handled, message, context):
    if message.startswith("ah:cfg:") and isinstance(context, Overview):  # deck-screen settings
        set_cfg(json.loads(message[len("ah:cfg:"):]))
        return (True, None)
    if not message.startswith("ah:") or not isinstance(context, Reviewer):
        return handled
    if mw.reviewer.card:
        if message.startswith("ah:lookup:"):
            d = json.loads(message[len("ah:lookup:"):])
            lookup(d["surface"], d.get("tail", ""))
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


# --- Progress panel on the deck screen (under Study Now) ---
def stats():  # read-only
    since = (mw.col.sched.day_cutoff - 7 * 86400) * 1000
    nids = mw.col.db.list(
        "select distinct c.nid from cards c join (select cid, min(id) f from revlog group by cid) r "
        "on r.cid = c.id where r.f >= ?", since)
    week = set()
    for nid in nids:
        n = mw.col.get_note(nid)
        if "Front" in n and "Back" in n:
            week |= known.words_from_fields(n["Front"], n["Back"])
    words, have, points = known.known_words(mw.col), known.known_grammar(mw.col), grammar.load()
    levels = sorted({p["level"] for p in points}, reverse=True)  # N5, N4, N3
    return {
        "known": len(words), "cov": progress.coverage(words, freq.rank), "week": sorted(week),
        "grammar": [(lv, sum(p["label"] in have for p in points if p["level"] == lv),
                     sum(p["level"] == lv for p in points)) for lv in levels],
    }


def on_overview(overview, content):
    content.table += '<div id="ah-stats"></div>'

    def done(fut):
        try:
            page = progress.panel_html(dict(fut.result(), cfg=cfg()))
        except Exception:
            return
        overview.web.eval(f"(d => d && (d.innerHTML = {json.dumps(page)}))(document.getElementById('ah-stats'))")

    mw.taskman.run_in_background(stats, done)


gui_hooks.overview_will_render_content.append(on_overview)
