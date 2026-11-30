"""Two-minute setup: the Bento note type, a language deck's subdecks, and the welcome seen once per profile.
No Anki imports: col is duck-typed, so it's testable."""
try:
    from . import decks
except ImportError:
    import decks

NAME = "Bento"
WELCOMED = "bentoWelcomed"  # in the collection's config: one per profile, and it syncs


def note_type(col) -> int:
    """The Bento note type's id (Front, Back: what Bento reads), made if missing."""
    m = col.models.by_name(NAME)
    if m:
        return m["id"]
    mm = col.models
    m = mm.new(NAME)
    for f in ("Front", "Back"):
        mm.add_field(m, mm.new_field(f))
    t = mm.new_template("Card 1")
    t["qfmt"], t["afmt"] = "{{Front}}", "{{FrontSide}}<hr id=answer>{{Back}}"
    mm.add_template(m, t)
    return mm.add(m).id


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


def ready(col, did, lang, conf):
    """A language deck ready to add to: Add Cards opens on Bento, and Japanese gets its Grammar subdeck. Safe to run again."""
    mid = note_type(col)
    col.decks.select(did)                             # Add Cards opens on this deck, not Default
    col.set_config("curModel", mid)                   # "change deck depending on note type" mode
    col.set_config(f"_deck_{did}_lastNotetype", mid)  # "default to current deck" mode
    if lang == "Japanese":
        route(col, did, "grammar", conf)


def welcomed(col, old=False) -> bool:
    """Has this profile had the welcome? old: the shared add-on flag from before; it moves to this profile."""
    if old:
        welcome(col)
    return bool(col.get_config(WELCOMED, False))


def welcome(col):
    col.set_config(WELCOMED, True)
