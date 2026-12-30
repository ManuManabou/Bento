"""Bento cards flagged purple on a phone (phone.FLAG): phones can't change notes, so after the sync the PC lists each
card's new words with what to do: add them to the card, mark them known, or make new cards to learn next."""
import re

from aqt import gui_hooks, mw
from aqt.operations import QueryOp
from aqt.qt import QCheckBox, QDialog, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from . import known, notes, phone, starter, wikt_db
from .i18n import t


def gather(col, lang_of):
    """[(card id, note id, sentence html, deck id, [{word, reading, meaning, at}])] for each flagged Bento card."""
    mine = known.known_words(col)  # the scan too (off the main thread here), not only the "I know this" marks
    out = []
    for cid in col.find_cards(f'"note:{starter.NAME}" flag:{phone.FLAG}')[:30]:
        c = col.get_card(cid)
        n, did = c.note(), c.odid or c.did
        s = known.plain(n["Front"])
        # a deck with no language picked: Japanese when the sentence has kana, as _phone_words decides
        lang = lang_of(col, did) or ("Japanese" if phone.KANA_ANY.search(s) else None)
        own = known.words_from_fields(n["Front"], n["Back"])  # the card's bold word and rows: on it already
        top = wikt_db.ranks(lang) if lang in wikt_db.CODE else {}
        words = [dict(w, common=top.get(w["word"], 10 ** 9) <= 100)  # la, a: shown, not ticked
                 for w in (phone.new_words(s, lang, mine) if lang else []) if w["word"] not in own and w["at"] not in own]
        out.append((cid, n.id, n["Front"], did, words))
    return out


_open = [None]  # the one dialog: a second sync while it's open (or still looking) doesn't open another (rows added twice)


def check(lang_of):
    """After a sync: the flagged cards, if any, in a dialog. Not during a review, where it would cover the card."""
    if not mw.col or mw.state == "review" or _open[0]:
        return
    _open[0] = "looking"

    def failed(e):
        _open[0] = None
        print("bento helper flags:", e)
    QueryOp(parent=mw, op=lambda col: gather(col, lang_of), success=_show).failure(failed).run_in_background()


def _show(found):
    _open[0] = None
    if found and mw.col:
        _open[0] = Flags(found)
        _open[0].finished.connect(lambda _: _open.__setitem__(0, None))
        _open[0].show()


def _close():
    if isinstance(_open[0], Flags):
        _open[0].reject()  # its cards belong to the profile that's closing


gui_hooks.profile_will_close.append(_close)


class Flags(QDialog):
    def __init__(self, found):
        super().__init__(mw)
        self.found, self.ticks = found, []
        self.setWindowTitle(t("Flagged on your phone"))
        self.setMinimumWidth(520)
        box = QVBoxLayout(self)
        box.addWidget(QLabel(t("The new words on the cards you flagged purple. Pick what to do with the ticked ones.")))
        body, rows = QWidget(), QVBoxLayout()
        body.setLayout(rows)
        for i, (_, _, front, _, words) in enumerate(found):
            # the sentence, its bold word kept, furigana out
            bare = re.sub(r"<(/?)strong\b[^>]*>", r"<\1b>", re.sub(r"<(rt|rp)\b.*?</\1>", "", front, flags=re.S | re.I), flags=re.I)
            s = QLabel(re.sub(r"<(?!/?b>)[^>]+>", "", bare))
            s.setWordWrap(True)
            s.setStyleSheet("font-size: 18px; margin-top: 10px;")
            rows.addWidget(s)
            if not words:
                rows.addWidget(QLabel(t("No new words.")))
            for w in words:
                cb = QCheckBox(f"{w['word']}   {w['reading'] if w['reading'] != w['word'] else ''}   {w['meaning']}")
                cb.setChecked(not w.get("common"))
                rows.addWidget(cb)
                self.ticks.append((i, w, cb))
        rows.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)
        box.addWidget(scroll)
        btns = QHBoxLayout()
        for label, act in ((t("Add to card"), self.add), (t("I know this"), self.know), (t("New cards up next"), self.next),
                           (t("Not now"), self.reject)):
            b = QPushButton(label)
            b.clicked.connect(act)
            btns.addWidget(b)
        box.addLayout(btns)

    def picked(self):
        return [(self.found[i], w) for i, w, cb in self.ticks if cb.isChecked()]

    def done_with(self, do, undo=True):
        """do(col) as one undo step with the flags coming off; then the main window redraws. undo=False: do(col) isn't
        undoable (known marks live in the config and a file), so Undo only puts the flags back."""
        col = mw.col
        pos = col.add_custom_undo_entry(t("Flagged on your phone")) if undo else None
        do(col)
        col.set_user_flag_for_cards(0, [f[0] for f in self.found])
        if undo:
            col.merge_undo_entries(pos)
        mw.reset()
        self.accept()

    def add(self):
        def do(col):
            for (cid, nid, front, did, _), w in self.picked():
                n = col.get_note(nid)
                rd = w["reading"] if w["reading"] != w["word"] else ""
                n["Back"] = notes.add_row(n["Back"], w["word"], rd, w["meaning"], front=n["Front"], surface=w["at"])
                col.update_note(n)
        self.done_with(do)

    def know(self):
        # a mark comes off again with a second tap on Known in the word's pop-up, as on any card
        self.done_with(lambda col: [known.mark_known(col, w["word"]) for _, w in self.picked()], undo=False)

    def next(self):
        from . import cfg  # as a card's "New card" button makes one (make_new): bold word, media, tag, subdeck
        conf = cfg()

        def do(col):
            cids = []
            for (cid, nid, front, did, _), w in self.picked():
                old = col.get_note(nid)
                n = col.new_note(old.note_type())
                rd = w["reading"] if w["reading"] != w["word"] else ""
                n["Front"], n["Back"] = notes.new_note_fields(old["Front"], old["Back"], w["at"], w["word"], rd, w["meaning"])
                for f in ("Audio", "Screenshot"):
                    if f in n and f in old:
                        n[f] = old[f]
                n.tags = ["bento"]
                col.add_note(n, starter.route(col, did, None, conf))  # not add_new: its own undo step won't merge into this one
                cids += [c.id for c in n.cards()]
            if cids:  # first in the new cards, so they come up next
                col.sched.reposition_new_cards(cids, starting_from=0, step_size=1, randomize=False, shift_existing=True)
        self.done_with(do)
