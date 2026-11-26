# Word lookup: design

**Why:** while reviewing, Manu sees other words in the sentence he wants to check, and sometimes keep. Today that means leaving Anki and opening the editor.

**Goal:** on the answer side in Anki desktop, tap any word in the sentence, see its reading and meaning, and press **+ Add** to put it on the same card.

**Done when:** a tap shows the popup, and + Add puts a new row on that card straight away. Phones and scheduling stay as they are.

## Approaches

| Approach | Trade-off | Picked |
|---|---|---|
| Card template JS only | Jisho has no CORS, and AnkiConnect blocks the card's origin. Opening AnkiConnect to `*` would let any website edit Anki. | No |
| Add it to Mimitori | It already talks to Anki, but Manu wants Mimitori kept separate. | No |
| New add-on, **Anki Helper** | Desktop only. It's a home for every future desktop extra. | **Yes (Manu)** |

## Decisions

- The add-on injects into the reviewer only. The card template stays in the note type, so phones keep the look.
- It runs on the answer side only, so the front never gives the answer away. (My call.)
- Words come from `Intl.Segmenter('ja', {granularity: 'word'})`, which is built into Anki's Chromium.
- Look-ups go to the Jisho API from Python (`jisho.org/api/v1/search/words`) on a background thread. This needs the internet.
- The popup shows the dictionary form, the reading, and the first sense (up to 3 glosses).
- + Add adds `word (reading) = meaning` as a new line after the last row line already in Back. It uses the same format the template parses (`LINE` regex in back.html).
- + Add also bolds the tapped text in Front, if it can be found outside tags.
- The note is saved with the undoable `update_note` op, then the card redraws.
- Bigger back side: the sentence is 60px, the reading 24px, the word 26px, and rows are 960px wide. These come from the `back-size` mockup and go into the note type CSS.

## Non-goals

- No offline dictionary.
- No phone support.
- No changes to fields, scheduling or deck settings.

## Left to the builder

- Popup placement and styling. It should match the E4 look: the `--accent` colour, thin rules, and night mode.
