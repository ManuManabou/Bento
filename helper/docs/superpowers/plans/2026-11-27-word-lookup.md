# Word Lookup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** In Anki's reviewer, tap a word on the answer side to see its meaning, and press + Add to put it on the same note.

**Architecture:** An Anki add-on lives in `addon/`, and a junction loads it into Anki as `anki_helper`. Python hooks inject JS and CSS into the reviewer on the answer side. The JS uses `pycmd` to send `ah:lookup:` and `ah:add:` messages. Python fetches Jisho on a background thread, then calls `ahShow(...)` back in the webview. Pure helpers in `notes.py` and `jisho.py` are tested without Anki.

**Tech Stack:** Python 3 stdlib (urllib, json, re), aqt `gui_hooks` and `aqt.operations.note.update_note`, plain JS and CSS.

**Spec:** `docs/superpowers/specs/2026-11-27-word-lookup-design.md`

## Global Constraints
- Add a row in this exact form: `{word} ({reading}) = {meaning}`, with a `<br>` line break.
- Meaning is the first sense, with up to 3 glosses joined by `"; "`.
- Inject only when `kind == "reviewAnswer"`. Don't change the card template.
- Use no third-party dependencies. Tests are plain `assert` scripts run with `python tests/<file>.py`, because pytest isn't installed.
- The network call has an 8 s timeout and must never run on the main thread.

## Review Focus
1. Jisho has no match, or the network is down. The popup says "No match" or "Couldn't reach Jisho", and nothing is added.
2. The word is already a row on the card. **+ Add** shows as "Already on card" and is disabled.
3. Back has no row lines yet (the screenshot and sound only). The new row goes at the very top.
4. Back uses full-width brackets `（）` or the `英語：` meaning-on-next-line style. The insert point is still found after the last row block.
5. The tapped text isn't found in Front outside tags (it's split by `<b>` or ruby). The row is still added and the bolding is skipped.

---

### Task 1: Note helpers

**Files:** Create `addon/notes.py`, `tests/test_notes.py`

**Interfaces:**
- Produces:
  - `add_row(back: str, word: str, reading: str, meaning: str) -> str`
  - `has_row(back: str, word: str) -> bool`
  - `bold_word(front: str, surface: str) -> str`

- [ ] Write `tests/test_notes.py`:
  - `add_row('後押し (あとおし) = backing.<br><br>[sound:a.mp3]', '嬉しい', 'うれしい', 'happy; glad')` == `'後押し (あとおし) = backing.<br>嬉しい (うれしい) = happy; glad<br><br>[sound:a.mp3]'`
  - The farming style `'眺め (ながめ)<br><br>英語：scene<br>[sound:x.mp3]'` puts the new row after the `英語：` line.
  - No rows: `add_row('<img src="a.jpg">', ...)` starts with `'嬉しい (うれしい) = happy; glad<br>'`.
  - `has_row(back, '後押し')` is True, and `has_row(back, '嬉しい')` is False.
  - `bold_word('なんか 嬉しいんだ', '嬉しい')` == `'なんか <b>嬉しい</b>んだ'`
  - `bold_word('<b>後押し</b>して', '後押し')` is unchanged, because it's already bold.
  - `bold_word('a<br>b', 'zz')` is unchanged.
- [ ] Run `python tests/test_notes.py`. It fails with ImportError.
- [ ] Implement the helpers. A row line matches the same pattern as back.html `LINE`: `^(\S+?)\s*[=＝]?\s*[（(]\s*([ぁ-んァ-ヶー・ ]+?)\s*[）)]`. Split on `<br>`. Find the last row line in the first run of row lines. A non-empty, non-media line straight after a meaning-less row (the `英語：` style) counts as part of that row. Insert after it. `bold_word` only matches text outside tags and outside existing `<b>`.
- [ ] Run `python tests/test_notes.py`. It prints `ok`.
- [ ] Commit: `Add note row helpers`

### Task 2: Jisho lookup

**Files:** Create `addon/jisho.py`, `tests/test_jisho.py`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `parse(data: dict) -> dict | None` returns `{"word", "reading", "meaning"}`.
  - `lookup(text: str) -> dict | None` raises `OSError` on network failure.

- [ ] Write `tests/test_jisho.py`. Use a trimmed real payload for 嬉しい: `{"data":[{"japanese":[{"word":"嬉しい","reading":"うれしい"}],"senses":[{"english_definitions":["happy","glad","pleasant","joyful"]}]}]}`. `parse` → `{"word":"嬉しい","reading":"うれしい","meaning":"happy; glad; pleasant"}`. A kana-only entry with no `word` uses the reading as the word. `parse({"data":[]})` is None.
- [ ] Run it. It fails.
- [ ] Implement it. `lookup` GETs `https://jisho.org/api/v1/search/words?keyword=<quoted>` with `User-Agent: anki-helper`, `timeout=8`, and returns `parse(json)`.
- [ ] Run it. It prints `ok`. Run one live check: `python -c "from addon import jisho; print(jisho.lookup('嬉しい'))"` from the project root, with the `addon` folder as a package.
- [ ] Commit: `Add Jisho lookup`

### Task 3: Reviewer popup (JS and CSS)

**Files:** Create `addon/web/lookup.js`, `addon/web/lookup.css`, `tests/lookup.html` (a browser check page)

**Interfaces:**
- Consumes: Anki's `pycmd(str)`.
- Produces:
  - JS globals `ahShow(res)`, where `res` = `{surface, word, reading, meaning, exists}` or `{surface, error}`.
  - `ahAdded()`
  - It sends `pycmd('ah:lookup:' + surface)` and `pycmd('ah:add:' + JSON.stringify({surface, word, reading, meaning}))`.

- [ ] Write `tests/lookup.html`. It loads a saved preview back page's `.e4 .sent` markup and stubs `pycmd` to record calls. Then it asserts that:
  - Every `isWordLike` segment is wrapped in `span.ah-w`.
  - The text inside `rt` is untouched.
  - Clicking a span sends `ah:lookup:<text>`.
  - `ahShow({... exists:true})` disables + Add.
  - `ahShow({error:'No match'})` shows the message.
  - It prints PASS or FAIL in `document.title`.
- [ ] Open it on localhost in the browser pane. The title is FAIL.
- [ ] Implement it. Walk the text nodes in `.e4 .sent`, skipping `rt` and `rp`. Split them with `Intl.Segmenter('ja',{granularity:'word'})` and wrap the word-like segments. One popup element sits under the tapped word. Esc or a click outside closes it. Words get a subtle dotted underline on hover. Use the `--accent` colour, and support night mode through the existing `.night_mode` variables.
- [ ] Reload. The title is PASS. Take one screenshot of the popup in night mode.
- [ ] Commit: `Add reviewer word popup`

### Task 4: Add-on glue and install

**Files:** Create `addon/__init__.py`, `addon/manifest.json` (`{"package":"anki_helper","name":"Anki Helper"}`), `install.bat`

**Interfaces:**
- Consumes: `notes.add_row`, `notes.has_row`, `notes.bold_word`, `jisho.lookup`, and the JS globals from Task 3.

- [ ] Implement `__init__.py`:
  - `mw.addonManager.setWebExports(__name__, r"web/.*")`.
  - `gui_hooks.card_will_show` adds `<link>` and `<script>` for `/_addons/anki_helper/web/...` when `kind == "reviewAnswer"`.
  - `gui_hooks.webview_did_receive_js_message` handles the `ah:` prefix and returns `(True, None)`.
  - Lookup uses `mw.taskman.run_in_background(lambda: jisho.lookup(s), on_done)`. `on_done` calls `mw.reviewer.web.eval("ahShow(" + json.dumps(res) + ")")` with `exists = has_row(note['Back'], word)`. On errors it uses "No match" or "Couldn't reach Jisho".
  - Add updates `note['Back']` and `note['Front']`, then runs `update_note(parent=mw, note=note).success(lambda _: mw.reviewer._redraw_current_card()).run_in_background()`.
- [ ] `install.bat` runs `mklink /J "%APPDATA%\Anki2\addons21\anki_helper" "%~dp0addon"`. Run it once.
- [ ] Ask Manu to restart Anki, then check by hand on one card. Tap a word, see the popup, and press + Add. The row appears, and Edit > Undo removes it. Mark it UNVERIFIED until Manu confirms or a computer-use screenshot shows it.
- [ ] Commit: `Wire add-on into the reviewer`

### Task 5: Bigger back side

**Files:** Modify `anki-mockup/template/style.css` (session folder). Apply it with `apply_e4.py`.

- [ ] Append the back-size CSS from `template/back-size.py`: `.e4.back .japanese` 60px with max-width `min(1500px, 94vw)`, `.rows` 960px wide and 20px, `.w` 26px and 160px, `.r` 24px and 190px, and the 600px media rules.
- [ ] Run `python apply_e4.py template backups --apply`. It prints `ALL OK`.
