# Bento

## Test Anki
- Never copy `core/` (`modlist.py`) into `Test Anki/addons21/bento`. HEAD's modlist drops AnkiConnect, so port 8798 dies and the NativShark import breaks. Copy only `theme/` and the helper files, or ask Manu first.
- Only one chat drives Test Anki at a time. When another chat restarts Anki mid-run, the deck page reloads every ~5 s and screenshots come out wrong.
