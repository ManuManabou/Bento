"""Anki Helper: tap a word on the answer side to look it up on Jisho, + Add puts it on the note."""
import json

from aqt import gui_hooks, mw
from aqt.operations.note import update_note
from aqt.reviewer import Reviewer

from . import jisho, known, notes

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
            return show({"surface": surface, "error": "Couldn't reach Jisho"})
        if not hits:
            return show({"surface": surface, "error": "No match"})
        back = note["Back"] if "Back" in note else ""
        show({"surface": surface, "items": [dict(h, exists=notes.has_row(back, h["word"])) for h in hits]})

    mw.taskman.run_in_background(lambda: jisho.lookup(surface, tail), done)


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


def on_message(handled, message, context):
    if not message.startswith("ah:") or not isinstance(context, Reviewer):
        return handled
    if mw.reviewer.card:
        if message.startswith("ah:lookup:"):
            d = json.loads(message[len("ah:lookup:"):])
            lookup(d["surface"], d.get("tail", ""))
        elif message.startswith("ah:add:"):
            add(json.loads(message[len("ah:add:"):]))
    return (True, None)


gui_hooks.card_will_show.append(inject)
gui_hooks.webview_did_receive_js_message.append(on_message)
