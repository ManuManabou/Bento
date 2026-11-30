# Bento

A handful of Anki add-ons rolled into one, with a calm theme on top. Each one still loads on its own, so if one breaks, the others keep going.

Everything below comes in one file, so you don't need any of them installed first.

| In the bundle | AnkiWeb code |
|---|---|
| Study Stats | 1247171202 |
| Kanji Grid | 1610304449 |
| AnkiConnect | 2055492159 |
| FSRS Helper | 759844606 |
| PassFail | 876946123 |
| [Bento Helper](helper/) | built here |

## Install it

**[Download Bento](https://github.com/ManuManabou/Bento/releases/latest/download/bento.ankiaddon)** (about 15 MB)

1. Double-click `bento.ankiaddon`. Anki opens and asks if you want to install it. Say yes.
2. Restart Anki.

That's it. Got any of the add-ons in the table already? No worries, you don't need to remove them. Bento leaves its own copy of that one off and uses yours, so you never end up with two.

To check it's all working, open **Tools > Bento > Status**. Each line should say "loaded", or "skipped" for any add-on you already had.

If double-clicking doesn't open Anki, open **Tools > Add-ons**, click **Install from file** and pick `bento.ankiaddon`.

Nervous? Back up first with **File > Export**. Bento doesn't touch your cards, but a backup never hurt anyone.

### A note on AnkiConnect

AnkiConnect lets tools like Yomitan add cards for you. It only listens on your own PC, and Anki asks you first before any website can use it. Browser add-ons and programs on your PC can use it without asking, though.

Want a password on it? Open **Tools > Add-ons**, pick **AnkiConnect**, click **Config**, and set `apiKey` to something only you know. Then put the same key in Yomitan's Anki settings.

## Go back

1. Turn off **Bento** in **Tools > Add-ons**.
2. Turn your own copies of the add-ons back on, if you had any.
3. Restart Anki.

## Settings

- Each add-on's own settings: **Tools > Bento > Settings**. Add-ons with their own settings window open that. The rest get a small JSON editor.
- Turn a bundled add-on on or off: the **Config** button for Bento in **Tools > Add-ons**.

## How it works

Anki finds an add-on's folder from the first part of its module name. Inside the bundle every add-on would look like `bento`, so they'd share one config. `bundle/shim.py` tells Anki that `bento.mods.kanji_grid` lives in `bento/mods/kanji_grid`. Config, saved files and web files then work the same as before.

## Build it yourself

`sync.py` makes the package from the add-ons installed in your own Anki (`%APPDATA%\Anki2\addons21`). It only reads them, so Anki can stay open. Bento Helper comes from `helper/addon` in this repo instead, so build its offline dictionary first (see [helper/README.md](helper/README.md)).

- `python sync.py --clean` builds the public version, with each add-on's default settings.
- `python sync.py` keeps your own settings in the package.

The package lands in `dist/bento.ankiaddon`. AnkiWeb updates don't reach the bundle by themselves, so run it again when an add-on updates.

## Licence

Bento's own code is under the GNU Affero General Public License v3.0 (AGPL-3.0), the same as Anki. See `LICENSE`.

Bento Helper's code is in `helper/`. The other bundled add-ons are in `bundle/mods/`, copied from their AnkiWeb versions by `sync.py`. Each one keeps its own licence: Study Stats and FSRS Helper are MIT, Kanji Grid is AGPL-3.0, and AnkiConnect and PassFail are GPL-3.0 (`bundle/LICENSE-GPL-3.0.txt`).

The Murecho font is under the SIL Open Font License (`bundle/theme/fonts/OFL-Murecho.txt`).

Bento Helper's offline dictionary (`mods/bento_helper/data/jmdict.db`) is built from JMdict, the property of the Electronic Dictionary Research and Development Group (EDRDG), used under CC BY-SA 4.0 in conformance with the Group's licence (https://www.edrdg.org/edrdg/licence.html). The shortened copy is shared under the same licence. Full credit: `mods/bento_helper/data/JMDICT_CREDIT.txt`.

Its Chinese readings come from CC-CEDICT (https://www.mdbg.net/chinese/dictionary?page=cc-cedict), CC BY-SA 4.0. Full credit: `mods/bento_helper/data/CEDICT_CREDIT.txt`.

Its pitch accent marks come from Kanjium (https://github.com/mifunetoshiro/kanjium), CC BY-SA 4.0. Full credit: `mods/bento_helper/data/PITCH_CREDIT.txt`.

Bento Helper's JLPT word lists (`mods/bento_helper/data/jlpt.tsv`) come from Jonathan Waller's JLPT lists (https://www.tanos.co.uk/jlpt/, CC BY 4.0), via the CSV copy at https://github.com/elzup/jlpt-word-list (MIT). Full credit: `mods/bento_helper/data/JLPT_CREDIT.txt`.
