# Bento

A calmer look for Anki, plus a handful of add-ons that play nicely together. One install, one settings sheet. Each add-on loads on its own, so if one breaks, the rest keep going.

**Getting Bento:** download `bento.ankiaddon` (about 15 MB) from the [latest release](https://github.com/ManuManabou/Bento/releases/latest), then open it with Anki.

## What you get

### The look

- A quiet paper-and-ink theme for the deck list, deck page, reviews, toolbars, Browse and the editor.
- Six palettes (Sumi, Washi, Slate, Matcha, Sakura and Fuji), six accent colours or your own, light or dark, soft fades or none.
- The deck list has a heat map of your reviews, a Today row (cards, this week, momentum and streak) and an All stats view. Each deck can have its own icon.
- It only reads your reviews to draw all this. It never changes cards or scheduling.

![The deck list with its heat map](images/decks.png)

![The All stats view](images/stats.png)

### The deck page

- Study Now up top, with a small chart and your study time.
- When your last sync was more than 6 hours ago, a "Last synced" line and a Sync button show up. Bento also offers once to turn on sync when Anki opens and closes.
- Language decks add words you know, grammar points, JLPT progress, Next best and leeches (see Bento Helper).

![The deck page](images/deck-page.png)

### Reviews

- Just Again and Good. Hard and Easy are gone (set `"again_good": false` in Bento's config to bring them back).
- Language decks get a calm card back: the sentence up big, each word the card teaches under it with its reading and meaning, and the picture sized so Pass stays on screen. Grammar lesson cards show their grammar point in a tile under the sentence.
- Long sentences wrap in even lines, and the card's word never splits across two of them.

![A card, question side](images/review-question.png)

![The same card, answer side](images/review-answer.png)

### Bento Helper

Built here, for language decks.

- Tap a word on the answer side to look it up, or drag over a phrase. Tap it again to close. The popup opens right under the word. Japanese uses an offline dictionary. Other languages use Wiktionary.
- From the popup: Add to card puts the word on the note, Remove from card takes it off, New card makes a card just for that word, and I know this marks it as known. Undo takes back the last one.
- Furigana only over kanji you don't know yet (or over all of them, or none).
- Grammar points you haven't met yet get a dotted underline. Tap one for its meaning.
- Pitch graphs for Japanese, pinyin over Chinese characters you don't know yet, romanisation for Korean and Russian, and gender tints for nouns.
- Next best: your easiest new cards, each with just one new word. Pick how many and hit Study.
- Leeches: the cards you keep missing, worst first. Add a memory hook, study them again or reset them. Each leech is paired with its closest look-alike, and both cards show a "Don't mix up" note.
- New particle and grammar cards can go to their own subdecks.
- First run: pick each deck's language. Bento sets up a Bento note type, and it looks the same on your phone, because the look lives in the card itself (AnkiMobile runs no add-ons).

![Tapping a word on the answer side](images/word-popup.png)

![A grammar point with its dotted underline](images/grammar-popup.png)

### Kanji Grid

Every kanji in a deck, coloured by how well you know it (Mature, Young, Learned, Ahead). Group them by JLPT level or deck order, see the ones that keep failing, and click one to browse its cards. It opens straight onto the deck you're in. Chinese decks get a Hanzi Grid.

![The Kanji Grid](images/kanji-grid.png)

### Settings

One sheet, opened from **Settings** in the top toolbar: the look, text size, motion, what shows on the deck list, reviews and reading options, the Browse sidebar, and an on/off switch for each bundled add-on.

![The Settings sheet](images/settings.png)

![The Add-ons section of Settings](images/addons.png)

### Languages

Japanese, Chinese, Korean, Russian, Spanish, French and German all work, with example cards below. Gender tints also work for Italian, Portuguese, Dutch, Swedish and Polish. Any other language gets Wiktionary lookups.

![Example cards in seven languages](images/languages.png)

### The other add-ons

Bundled unchanged, under their own licences:

| Add-on | AnkiWeb code |
|---|---|
| Study Stats | 1247171202 |
| FSRS Helper | 759844606 |
| PassFail | 876946123 |

## Install it

Bento needs Anki 23.10 or newer (check **Help > About**).

1. Double-click `bento.ankiaddon`. Anki asks if you want to install it. Say yes.
2. Restart Anki.

If double-clicking doesn't open Anki, use **Tools > Add-ons > Install from file**.

Got one of the bundled add-ons already? No worries. Bento leaves its own copy off and uses yours, so you never end up with two. Bento installed twice turns one copy off by itself and tells you.

To check it's all working, open **Tools > Bento > Status**. Each line should say "loaded", or "skipped" for an add-on you already had. If part of Bento doesn't load, Anki tells you once when it starts, and the rest keeps working.

![The Status window](images/status.png)

Nervous? Back up first with **File > Export**. Bento doesn't touch your cards, but a backup never hurt anyone.

## Updating

Got a newer `bento.ankiaddon`? Open it the same way. Anki swaps the old one out and keeps your settings, including each bundled add-on's.

## Go back

1. Turn off **Bento** in **Tools > Add-ons**.
2. Turn your own copies of the add-ons back on, if you had any.
3. Restart Anki.

The **Bento** note type and any decks the setup made stay behind, so your cards keep working. Delete them yourself if you don't want them.

## Settings

- Everything in one place: **Settings** in the top toolbar.
- Each add-on's own settings: **Tools > Bento > Add-on settings**. Add-ons with their own window open it. The rest get a simple form.
- Turn a bundled add-on on or off: the Add-ons section of Settings, or **Config** for Bento in **Tools > Add-ons**.

## How it works

Anki finds an add-on's folder from the first part of its module name, so inside the bundle every add-on would look like `bento` and share one config. `core/shim.py` tells Anki that `bento.mods.study_stats` lives in `bento/mods/study_stats`, so config, saved files and web files work as before.

| Folder | What's in it |
|---|---|
| `core/` | The loader: shim, load order, Again/Good buttons, the sync reminder and the self-update |
| `theme/` | The look, the Settings sheet and the Kanji Grid |
| `helper/` | Bento Helper |
| `mods/` | The other bundled add-ons |
| `tools/` | The build script, the dictionary builders, the phone card templates and two one-off fixers for imported NativShark notes (`mark_lessons.py`, `mark_phrases.js`) |

## Build it yourself

`tools/sync.py` makes the package from the add-ons installed in your own Anki (`%APPDATA%\Anki2\addons21`). It only reads them, so Anki can stay open. Bento Helper comes from `helper/` in this repo, so build its offline dictionary first (below).

- `python tools/sync.py` builds the public version, with each add-on's default settings, into `dist/bento.ankiaddon`.
- `python tools/sync.py --private` keeps your own settings, in `dist/bento-private.ankiaddon`. It also writes them into `mods/*/config.json`, so don't commit those.

With `--private`, the build also goes to `My Drive\Bento` on Google Drive. Your other computers pick it up as Anki starts and install it straight away, settings and all.

AnkiWeb updates don't reach the bundle by themselves, so run it again when an add-on updates.

### Build the offline dictionary

**Just downloading Bento? Skip this.** The release file already has the dictionaries built in.

The dictionary files are too big for the repo. Build them before you run `tools/sync.py`:

1. Download `JMdict_e.gz` from https://www.edrdg.org/pub/Nihongo/JMdict_e.gz.
2. Run `python -X utf8 -I tools/build_jmdict.py <path to JMdict_e.gz> helper/data/jmdict.db`.
3. For pitch accent, download `accents.txt` from https://github.com/mifunetoshiro/kanjium (in `data/source_files/raw/`).
4. Run `python -X utf8 -I tools/build_pitch.py <path to accents.txt> helper/data/jmdict.db`.
5. For pinyin over Chinese, download `cedict_1_0_ts_utf-8_mdbg.txt.gz` from https://www.mdbg.net/chinese/dictionary?page=cc-cedict.
6. Run `python -X utf8 -I tools/build_cedict.py <path to the .gz> helper/data/cedict.db`.
7. For word frequency, download the Global CSV from https://jiten.moe/frequency-dictionaries.
8. Run `python -X utf8 -I tools/build_freq.py <path to frequency_list_global.csv> helper/data/freq_ja.txt`.

Without steps 1 and 2, Japanese lookups find nothing. Without steps 3 and 4, the pitch line is left out. Without steps 5 and 6, Chinese cards show no pinyin. Without steps 7 and 8, words aren't ranked by how common they are.

## Privacy

Bento collects nothing. It has no accounts and no servers, and it never sends your cards or review history anywhere.

The one online lookup is Wiktionary, for anything other than Japanese. It sends only the word you tapped to Wikimedia. Japanese lookups run offline. The Jisho button just opens jisho.org in your browser. The self-update only reads your own Google Drive folder, and only in a private build.

## No warranty

Bento is free and comes as is, with no warranty. Back up your collection first (**File > Export**). The licence below has the full wording.

## Security

Found a security problem? See [SECURITY.md](SECURITY.md).

## Licence

Bento's own code is under the GNU Affero General Public License v3.0 (AGPL-3.0), the same as Anki. See `LICENSE`.

Bento Helper's code is in `helper/`. The other bundled add-ons are in `mods/`, copied from their AnkiWeb versions by `tools/sync.py`. Each one keeps its own licence: Study Stats and FSRS Helper are MIT, and PassFail is GPL-3.0 (`mods/passfail/LICENSE-GPL-3.0.txt`). All the original authors keep their copyright.

The word lists and dictionaries in `helper/data/` each come with a `*_CREDIT.txt` that names the source and its licence.
