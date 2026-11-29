# Bento

A handful of Anki add-ons rolled into one, with a calm theme on top. Each one still loads on its own, so if one breaks, the others keep going.

Bento is built from the add-ons you already have installed. Get the ones in the table from AnkiWeb first. Bento Helper comes from its own repo: https://github.com/ManuManabou/bento-helper.

| In the bundle | Original folder |
|---|---|
| Study Stats | 1247171202 |
| Kanji Grid | 1610304449 |
| AnkiConnect | 2055492159 |
| FSRS Helper | 759844606 |
| PassFail | 876946123 |
| Bento Helper | bento_helper |

## Build it

1. Run `python sync.py`. It only reads your add-ons, so Anki can stay open.
2. Find the package in `dist/bento.ankiaddon`.

`sync.py` copies each add-on from `%APPDATA%\Anki2\addons21` into `bundle/mods`. It keeps your current settings and builds the package. Run it again when an original add-on updates. AnkiWeb updates don't reach the bundle by themselves.

## Install it

Back up first: **File > Export**, or copy the `Anki2` folder.

1. Open **Tools > Add-ons**.
2. Turn off each original add-on in the table. Don't delete them.
3. Click **Install from file** and pick `bento.ankiaddon`.
4. Restart Anki.
5. Open **Tools > Bento > Status**. Each line should say "loaded".

A bundled add-on stays off while its original is still on, so you never get two copies fighting over the same port or hook. Status tells you when that happens.

## Go back

1. Turn off **Bento** in **Tools > Add-ons**.
2. Turn the originals back on.
3. Restart Anki.

## Settings

- Each add-on's own settings: **Tools > Bento > Settings**. Add-ons with their own settings window open that. The rest get a small JSON editor.
- Turn a bundled add-on on or off: the **Config** button for Bento in **Tools > Add-ons**.

## How it works

Anki finds an add-on's folder from the first part of its module name. Inside the bundle every add-on would look like `bento`, so they'd share one config. `bundle/shim.py` tells Anki that `bento.mods.kanji_grid` lives in `bento/mods/kanji_grid`. Config, saved files and web files then work the same as before.

## Tests

```
python -m unittest discover -s tests
```

## Licence

Bento's own code is under the GNU Affero General Public License v3.0 (AGPL-3.0), the same as Anki. See `LICENSE`.

The bundled add-ons aren't in this repo. Each one keeps its own licence, and `sync.py` copies it in with the add-on.

The Murecho font is under the SIL Open Font License (`bundle/theme/fonts/OFL-Murecho.txt`).

Bento Helper's offline dictionary (`mods/bento_helper/data/jmdict.db`) is built from JMdict, the property of the Electronic Dictionary Research and Development Group (EDRDG), used under CC BY-SA 4.0 in conformance with the Group's licence (https://www.edrdg.org/edrdg/licence.html). The shortened copy is shared under the same licence. Full credit: `mods/bento_helper/data/JMDICT_CREDIT.txt`.

Bento Helper's JLPT word lists (`mods/bento_helper/data/jlpt.tsv`) come from Jonathan Waller's JLPT lists (https://www.tanos.co.uk/jlpt/, CC BY 4.0), via the CSV copy at https://github.com/elzup/jlpt-word-list (MIT). Full credit: `mods/bento_helper/data/JLPT_CREDIT.txt`.
