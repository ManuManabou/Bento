# Bento

A calmer look for Anki, with a few add-ons that work well together. One install, one settings sheet. Each add-on still loads on its own, so if one breaks, the others keep going.

**Getting Bento:** it's a private pre-release for now. Ask Manu for `bento.ankiaddon` (about 15 MB), then open it with Anki.

## What you get

**The theme.** A quiet paper-and-ink look for the deck list, deck page, review screen and toolbars. The deck list has a heat map and an All stats view. The deck page has a small chart and your study time. It only reads your collection and never changes cards or scheduling.

![The deck list with its heat map](images/decks.png)

![The All stats view](images/stats.png)

![The deck page](images/deck-page.png)

The review screen gets the same look:

![A card, question side](images/review-question.png)

![The same card, answer side](images/review-answer.png)

**Settings.** One sheet, opened from **Settings** in the top toolbar. It holds the look, motion, what shows on the page, reading options, the Browse sidebar and an on/off switch for each bundled add-on.

![The Settings sheet](images/settings.png)

![The Add-ons section of Settings](images/addons.png)

**Kanji Grid.** Every kanji in a deck, coloured by how well you know it. It opens straight onto the deck you're in, with no options dialog.

![The Kanji Grid](images/kanji-grid.png)

**Bento Helper.** Built here, for language decks.
- Tap a word on the answer side to look it up. Japanese uses an offline dictionary. Other languages use Wiktionary.
- Furigana only over kanji you don't know yet (or over all of them, or none).
- Grammar points you haven't met yet get a dotted underline. Tap one for its meaning.
- Pitch graphs, and pinyin over Chinese characters you don't know yet.
- Add a word to the current note, make a card for it, or mark it as known.
- The deck page shows words you know, grammar points and JLPT progress.

![Tapping a word on the answer side](images/word-popup.png)

![A grammar point with its dotted underline](images/grammar-popup.png)

### Languages

Japanese, Chinese, Korean, Russian, Spanish, French and German all work, with example cards below. Gender tints also work for Italian, Portuguese, Dutch, Swedish and Polish. Any other language gets Wiktionary lookups.

![Example cards in seven languages](images/languages.png)

**The other add-ons**, bundled unchanged under their own licences:

| Add-on | AnkiWeb code |
|---|---|
| Study Stats | 1247171202 |
| FSRS Helper | 759844606 |
| PassFail | 876946123 |

## Install it

1. Double-click `bento.ankiaddon`. Anki opens and asks if you want to install it. Say yes.
2. Restart Anki.

If double-clicking doesn't open Anki, open **Tools > Add-ons**, click **Install from file** and pick `bento.ankiaddon`.

Got any of the add-ons in the table already? No worries, you don't need to remove them. Bento leaves its own copy of that one off and uses yours, so you never end up with two.

To check it's all working, open **Tools > Bento > Status**. Each line should say "loaded", or "skipped" for any add-on you already had.

![The Status window](images/status.png)

If part of Bento doesn't load, Anki tells you once when it starts. The rest keeps working.

Nervous? Back up first with **File > Export**. Bento doesn't touch your cards, but a backup never hurt anyone.

## Updating

Got a newer `bento.ankiaddon`? Open it the same way. Anki swaps the old one out and keeps your settings. Restart Anki when it asks.

Bento needs Anki 23.10 or newer. Check your version in Help > About before you install.

## Go back

1. Turn off **Bento** in **Tools > Add-ons**.
2. Turn your own copies of the add-ons back on, if you had any.
3. Restart Anki.

A few things stay behind, so your cards keep working: the **Bento** note type and any decks the setup made for you. Delete them yourself if you don't want them.

## Settings

- Everything in one place: **Settings** in the top toolbar.
- Each add-on's own settings: **Tools > Bento > Add-on settings**. Add-ons with their own settings window open that. The rest get a simple form: a tick box, number or text for each setting.
- Turn a bundled add-on on or off: the Add-ons section of Settings, or the **Config** button for Bento in **Tools > Add-ons**.

## How it works

Anki finds an add-on's folder from the first part of its module name. Inside the bundle every add-on would look like `bento`, so they'd share one config. `core/shim.py` tells Anki that `bento.mods.study_stats` lives in `bento/mods/study_stats`. Config, saved files and web files then work the same as before.

| Folder | What's in it |
|---|---|
| `core/` | The loader: shim, load order, and the Again/Good answer buttons |
| `theme/` | The look, the Settings sheet and the Kanji Grid |
| `helper/` | Bento Helper |
| `mods/` | The other bundled add-ons |
| `tools/` | The build script and the dictionary builders |

## Build it yourself

`tools/sync.py` makes the package from the add-ons installed in your own Anki (`%APPDATA%\Anki2\addons21`). It only reads them, so Anki can stay open. Bento Helper comes from `helper/` in this repo instead, so build its offline dictionary first (below).

- `python tools/sync.py` builds the public version, with each add-on's default settings.
- `python tools/sync.py --private` keeps your own settings, in `dist/bento-private.ankiaddon`. It also writes them into `mods/*/config.json`, so don't commit those.

The package lands in `dist/bento.ankiaddon`. AnkiWeb updates don't reach the bundle by themselves, so run it again when an add-on updates.

### Build the offline dictionary

**Just downloading Bento? Skip this.** The release file already has the dictionaries built in. This is only for building from source.

The dictionary files are too big for the repo. Build them before you run `tools/sync.py`:

1. Download `JMdict_e.gz` from https://www.edrdg.org/pub/Nihongo/JMdict_e.gz.
2. Run `python -X utf8 -I tools/build_jmdict.py <path to JMdict_e.gz> helper/data/jmdict.db`.
3. For pitch accent, download `accents.txt` from https://github.com/mifunetoshiro/kanjium (in `data/source_files/raw/`).
4. Run `python -X utf8 -I tools/build_pitch.py <path to accents.txt> helper/data/jmdict.db`.
5. For pinyin over Chinese, download `cedict_1_0_ts_utf-8_mdbg.txt.gz` from https://www.mdbg.net/chinese/dictionary?page=cc-cedict.
6. Run `python -X utf8 -I tools/build_cedict.py <path to the .gz> helper/data/cedict.db`.

Without steps 1 and 2, Japanese lookups find nothing. Without steps 3 and 4, the pitch line is left out. Without steps 5 and 6, Chinese cards show no pinyin.

## Privacy

Bento collects nothing. It has no accounts and no servers, and it never sends your cards or review history anywhere.

The one online lookup is Wiktionary, for anything other than Japanese. It sends only the word you tapped to Wikimedia. Japanese lookups run offline.

## No warranty

Bento is free and comes as is, with no warranty. Back up your collection first (**File > Export**). The licence below has the full wording.

## Security

Found a security problem? See [SECURITY.md](SECURITY.md).

## Licence

Bento's own code is under the GNU Affero General Public License v3.0 (AGPL-3.0), the same as Anki. See `LICENSE`.

Bento Helper's code is in `helper/`. The other bundled add-ons are in `mods/`, copied from their AnkiWeb versions by `tools/sync.py`. Each one keeps its own licence: Study Stats and FSRS Helper are MIT, and PassFail is GPL-3.0 (`mods/passfail/LICENSE-GPL-3.0.txt`). All the original authors keep their copyright.

The Murecho font is under the SIL Open Font License (`theme/fonts/OFL-Murecho.txt`).

Bento Helper's offline dictionary (`helper/data/jmdict.db`) is built from JMdict, the property of the Electronic Dictionary Research and Development Group (EDRDG), used under CC BY-SA 4.0 in conformance with the Group's licence (https://www.edrdg.org/edrdg/licence.html). The shortened copy is shared under the same licence. Full credit: `helper/data/JMDICT_CREDIT.txt`.

Its Chinese readings come from CC-CEDICT (https://www.mdbg.net/chinese/dictionary?page=cc-cedict), CC BY-SA 4.0. Full credit: `helper/data/CEDICT_CREDIT.txt`.

Its pitch accent marks come from Kanjium (https://github.com/mifunetoshiro/kanjium), CC BY-SA 4.0. Full credit: `helper/data/PITCH_CREDIT.txt`.

Its JLPT word lists (`helper/data/jlpt.tsv`) come from Jonathan Waller's JLPT lists (https://www.tanos.co.uk/jlpt/, CC BY 4.0), via the CSV copy at https://github.com/elzup/jlpt-word-list (MIT). Full credit: `helper/data/JLPT_CREDIT.txt`.
