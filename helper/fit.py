"""Which field of each note type holds the sentence and where looked-up words go. Bento reads it from the deck
itself (field names and what the notes hold) the first time it meets a note type: at setup, after an import, after
a sync, or at the first Add to card. It keeps the reading in the collection's config, so it syncs. When it can't
tell for sure, it keeps nothing and writes nothing to that note type."""
from . import known, notes, starter

KEY = "bento_fields"  # {note type id: [sentence field, meaning field]}


def _saved(col):
    v = col.get_config(KEY, {})
    return v if isinstance(v, dict) else {}


def pair(col, mid):
    """The kept reading for this note type while both fields still exist (a rename reads it again), else None."""
    m = col.models.get(mid)
    if not m:
        return None
    names = col.models.field_names(m)
    if m["name"] == starter.NAME and "Front" in names and "Back" in names:  # Bento's own
        return "Front", "Back"
    p = _saved(col).get(str(mid))
    return tuple(p) if isinstance(p, list) and len(p) == 2 and p[0] != p[1] and all(x in names for x in p) else None


def load(col):
    """notes.PICKS from the kept readings, so cards show and scan with them too."""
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
    """Note types of the cards in these decks and their subdecks."""
    ids = set()
    for did in dids:
        if col.decks.have(did):  # a picked deck deleted since
            ids |= set(col.decks.deck_and_child_ids(did))
    if not ids:
        return []
    s = ",".join(map(str, ids))
    return [mid for (mid,) in col.db.all(
        f"select distinct n.mid from cards c join notes n on n.id = c.nid where c.did in ({s}) or c.odid in ({s})")]


def learn(col, todo):
    """Read the fields of these note types from up to 50 of their notes, spread through the deck, and keep the
    readings that are sure. {note type id: (sentence, meaning)} for the ones kept now."""
    saved, kept = _saved(col), {}
    for mid in todo:
        m = col.models.get(mid)
        if not m or pair(col, mid):
            continue
        nids = col.find_notes(f"mid:{mid}")
        samples = [col.get_note(n) for n in nids[::max(1, len(nids) // 50)][:50]]
        g = notes.guess(col.models.field_names(m), samples)
        if g["sure"]:
            saved[str(mid)] = [g["sentence"], g["meaning"]]
            kept[mid] = (g["sentence"], g["meaning"])
    if kept:
        col.set_config(KEY, saved)  # no undo step of its own, and Anki's undo history stays
        load(col)
    return kept
