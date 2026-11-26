# Subdeck routing — plan

**Spec:** `docs/superpowers/specs/2026-11-27-subdeck-routing-design.md`. Run natively (Manu said go).

1. **Pure helpers** — `addon/decks.py`: `target(deck_name, kind, cfg) -> str | None` (kind "particle" / "grammar"; None when off). `addon/notes.py`: `gram_note_fields(front, back, match, label, meaning)`. `addon/jisho.py`: `particle` flag. Tests: `tests/test_decks.py`, `tests/test_new_card.py`, `tests/test_jisho.py`.
2. **Anki side** — `addon/config.json`; in `__init__.py`: `route(did, kind)` (find or make the deck, copy the options preset), route `make_new`, add `make_gram`, inject `window.ahSubs`, handle `ah:newgram:` and Overview `ah:cfg:`.
3. **Card JS** — store each grammar match's text; grammar **New card** button; "New card → X" labels. Test: `tests/lookup.html`.
4. **Deck screen** — settings row in `progress.panel_html` from `s["cfg"]`. Test: `tests/test_progress.py`.
5. **Real Anki** — Test deck only: toggle settings, make one grammar card and check it lands in `Test::Grammar` with Test's preset.
