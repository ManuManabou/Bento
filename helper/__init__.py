"""Anki Helper: tap a word on the answer side to look it up on Jisho, + Add puts it on the note."""
import json

from aqt import gui_hooks, mw
from aqt.operations.note import update_note
from aqt.reviewer import Reviewer

from . import freq, jisho, known, notes, wiktionary

mw.addonManager.setWebExports(__name__, r"web/.*")
WEB = f"/_addons/{mw.addonManager.addonFromModule(__name__)}/web/"


def inject(text, card, kind):
    if kind != "reviewAnswer":
        return text
    # known-words block
    try:
        words = json.dumps(sorted(known.known_words(mw.col)), ensure_ascii=False).replace("</", "<\\/")
        ks = "<script>window.ahKnown = " + words + ";</script>"
    except Exception:
        ks = ""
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


def make_new(d):
    card = mw.reviewer.card
    old = card.note()
    if "Front" not in old or "Back" not in old:
        return new_done(d["word"], "This note type has no Front and Back fields")
    note = mw.col.new_note(old.note_type())
    note["Front"], note["Back"] = notes.new_note_fields(old["Front"], old["Back"], d["surface"], d["word"], d["reading"], d["meaning"])
    for f in ("Audio", "Screenshot"):
        if f in note and f in old:
            note[f] = old[f]
    note.tags = ["anki-helper"]
    did = card.odid or card.did  # odid is set while the card sits in a filtered deck
    try:
        from aqt.operations.note import add_note
        add_note(parent=mw, note=note, target_deck_id=did).success(lambda _: new_done(d["word"])).failure(
            lambda e: new_done(d["word"], str(e))).run_in_background()
    except ImportError:  # older Anki: not undoable
        mw.col.add_note(note, did)
        new_done(d["word"])


def on_message(handled, message, context):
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
        elif message.startswith("ah:know:"):  # "I know this"
            known.mark_known(json.loads(message[len("ah:know:"):])["word"])
    return (True, None)


gui_hooks.card_will_show.append(inject)
gui_hooks.webview_did_receive_js_message.append(on_message)


# --- Progress (Tools menu) ---
def show_progress():
    from aqt.utils import showText
    from . import progress
    from .known import known_words, words_from_fields
    from .freq import rank

    def work():  # read-only
        since = (mw.col.sched.day_cutoff - 7 * 86400) * 1000
        nids = mw.col.db.list(
            "select distinct c.nid from cards c join (select cid, min(id) f from revlog group by cid) r "
            "on r.cid = c.id where r.f >= ?", since)
        learned = set()
        for nid in nids:
            n = mw.col.get_note(nid)
            if "Front" in n and "Back" in n:
                learned |= words_from_fields(n["Front"], n["Back"])
        known = known_words(mw.col)
        return sorted(learned), len(known), progress.coverage(known, rank)

    mw.taskman.run_in_background(
        work, lambda fut: showText(progress.summary_text(*fut.result()), title="Anki Helper progress"))


def _add_progress_menu():
    from aqt.qt import QAction
    a = QAction("Anki Helper progress", mw)
    a.triggered.connect(show_progress)
    mw.form.menuTools.addAction(a)


_add_progress_menu()
