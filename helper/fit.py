"""The once-per-note-type OK: which field holds the sentence and where looked-up words go. Bento writes to no
note of a type before it. The pick lives in the collection's config, so it syncs."""
from aqt import mw
from aqt.qt import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QInputDialog, QLabel, QVBoxLayout

from . import known, notes, starter

KEY = "bento_fields"  # {note type id: [sentence field, meaning field]}
_open = []  # the window showing, kept alive while it's up


def _saved(col):
    v = col.get_config(KEY, {})
    return v if isinstance(v, dict) else {}


def pair(col, mid):
    """The saved pick for this note type while both fields still exist (a rename asks again), else None."""
    m = col.models.get(mid)
    if not m:
        return None
    names = col.models.field_names(m)
    if m["name"] == starter.NAME and "Front" in names and "Back" in names:  # Bento's own: nothing to ask
        return "Front", "Back"
    p = _saved(col).get(str(mid))
    return tuple(p) if isinstance(p, list) and len(p) == 2 and p[0] != p[1] and all(x in names for x in p) else None


def load(col):
    """notes.PICKS from the saved picks, so cards show and scan with them too."""
    was = notes.picks_version()
    notes.PICKS.clear()
    for mid in _saved(col):
        try:
            p = pair(col, int(mid))
        except (ValueError, TypeError):
            continue
        if p:
            notes.PICKS[int(mid)] = p
    if notes.picks_version() != was:
        known._cache = (0.0, None, set(), set())  # the known words read the old fields: scan again


def mids(col, dids):
    """Note types of the cards in these decks and their subdecks, most cards first."""
    ids = set()
    for did in dids:
        ids |= set(col.decks.deck_and_child_ids(did))
    if not ids:
        return []
    rows = col.db.all(f"select n.mid, count() from cards c join notes n on n.id = c.nid where c.did in "
                      f"({','.join(map(str, ids))}) or c.odid in ({','.join(map(str, ids))}) group by n.mid order by 2 desc")
    return [mid for mid, _ in rows]


def ask_all(col, todo):
    """The OK for each note type not picked yet, one after another."""
    todo = [m for m in todo if not pair(col, m)]
    if todo:
        nxt = lambda: ask_all(mw.col, todo[1:])
        ask(todo[0], nxt, on_skip=nxt)


def ask(mid, then=None, on_skip=None):
    """The summary for one note type. OK saves the pick (and loads it), then runs then(); Not now runs on_skip().
    False when it can't show (one is up already, or the note type is gone): nothing runs then."""
    col = mw.col
    model = col.models.get(mid)
    if not model or _open:
        return False
    names = col.models.field_names(model)
    samples = [col.get_note(n) for n in col.find_notes(f"mid:{mid}")[:30]]
    g = notes.guess(names, samples)
    # pickable: all but audio, pictures and fields named as readings. A kana-only field the guess took for a
    # reading can still be picked: it may be a kana sentence
    free = [k for k in names if notes.named(k) not in notes.OFF and g["off"].get(k) in (None, "reading")]
    s0, m0 = pair(col, mid) or (g["sentence"], g["meaning"])  # asked again: the last pick shows

    d = QDialog(mw)
    d.setWindowTitle("Bento")
    lay = QVBoxLayout(d)
    head = QLabel(f"Note type: {model['name']}")
    head.setStyleSheet("font-weight: 600;")
    text, example = QLabel(), QLabel()
    text.setWordWrap(True)
    example.setWordWrap(True)
    form = QFormLayout()
    sent, mean = QComboBox(), QComboBox()
    sent.addItems(free)
    sent.setCurrentIndex(free.index(s0) if s0 in free else -1)
    form.addRow("Sentence", sent)
    form.addRow("Words go in", mean)
    box = QDialogButtonBox()
    yes = box.addButton("OK", QDialogButtonBox.ButtonRole.AcceptRole)
    yes.setObjectName("sumiMain")
    box.addButton("Not now", QDialogButtonBox.ButtonRole.RejectRole)
    for w in (head, text, example):
        lay.addWidget(w)
    lay.addLayout(form)
    note = QLabel("Every change Bento makes can be undone.")
    note.setWordWrap(True)
    lay.addWidget(note)
    lay.addWidget(box)

    def fill_meaning(keep=None):
        s = sent.currentText()
        mean.blockSignals(True)
        mean.clear()
        rest = [k for k in free if k != s]
        mean.addItems(rest)
        mean.setCurrentIndex(rest.index(keep) if keep in rest else -1)
        mean.blockSignals(False)
        redo()

    def redo():
        s, m = sent.currentText() or None, mean.currentText() or None
        text.setText(notes.summary(s, m, {k: v for k, v in g["off"].items() if k not in (s, m)}))
        texts = [notes._text(n[s] or "") for n in samples if s]
        # one with kanji if there is: a deck's first note is often its welcome card, or a word like ああ
        first = next((t for k in ("jp", "kana", "en", "") for t in texts if t and notes._kind(t) == k), "")
        example.setText(f"For example: {first if len(first) <= 60 else first[:58] + '…'}" if first else "")
        example.setVisible(bool(first))
        yes.setEnabled(bool(s and m))

    sent.currentIndexChanged.connect(lambda _: fill_meaning(mean.currentText()))
    mean.currentIndexChanged.connect(lambda _: redo())
    fill_meaning(m0)

    def done(result):
        _open.clear()
        if mw.col is not col:  # the profile closed or changed while it was up: its answer is for a collection gone
            return
        if result and sent.currentText() and mean.currentText():
            saved = _saved(mw.col)
            saved[str(mid)] = [sent.currentText(), mean.currentText()]
            mw.col.set_config(KEY, saved)
            load(mw.col)
            then and then()
        elif on_skip:
            on_skip()

    box.accepted.connect(d.accept)
    box.rejected.connect(d.reject)
    d.finished.connect(done)
    d.setMinimumWidth(420)
    _open.append(d)
    d.open()
    return True


def pick():
    """Tools › Bento › Fields Bento uses: the summary again for a note type, the card being studied's first."""
    col = mw.col
    if not col:
        return
    rows = col.db.all("select n.mid, count() from cards c join notes n on n.id = c.nid group by n.mid order by 2 desc")
    # Bento's own note type always reads Front and adds to Back: nothing to pick
    types = [(mid, col.models.get(mid)["name"]) for mid, _ in rows
             if col.models.get(mid) and col.models.get(mid)["name"] != starter.NAME]
    if not types:
        return
    card = mw.state == "review" and mw.reviewer.card
    now = next((i for i, (mid, _) in enumerate(types) if card and mid == card.note().mid), 0)
    name, picked = QInputDialog.getItem(mw, "Bento", "Note type", [n for _, n in types], now, False)
    if picked:
        mid = types[[n for _, n in types].index(name)][0]
        ask(mid)
