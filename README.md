# Anki Bundle

All of Manu's Anki add-ons in one add-on. Each one still loads on its own, so if one breaks, the others keep going.

| In the bundle | Original folder |
|---|---|
| Study Stats | 1247171202 |
| Kanji Grid | 1610304449 |
| Review Heatmap | 1771074083 |
| AnkiConnect | 2055492159 |
| FSRS Helper | 759844606 |
| PassFail | 876946123 |
| Anki Helper | anki_helper |
| Mimitori | mimitori |

## Build it

1. Run `python sync.py`. It only reads your add-ons, so Anki can stay open.
2. Find the package in `dist/anki_bundle.ankiaddon`.

`sync.py` copies each add-on from `%APPDATA%\Anki2\addons21` into `bundle/mods`. It keeps your current settings and builds the package. Run it again when an original add-on updates. AnkiWeb updates don't reach the bundle by themselves.

## Install it

Back up first: **File > Export**, or copy the `Anki2` folder.

1. Open **Tools > Add-ons**.
2. Turn off each original add-on in the table. Don't delete them.
3. Click **Install from file** and pick `anki_bundle.ankiaddon`.
4. Restart Anki.
5. Open **Tools > Anki Bundle > Status**. Each line should say "loaded".

A bundled add-on stays off while its original is still on, so you never get two copies fighting over the same port or hook. Status tells you when that happens.

## Go back

1. Turn off **Anki Bundle** in **Tools > Add-ons**.
2. Turn the originals back on.
3. Restart Anki.

## Settings

- Each add-on's own settings: **Tools > Anki Bundle > Settings**. Add-ons with their own settings window open that. The rest get a small JSON editor.
- Turn a bundled add-on on or off: the **Config** button for Anki Bundle in **Tools > Add-ons**.

## How it works

Anki finds an add-on's folder from the first part of its module name. Inside the bundle every add-on would look like `anki_bundle`, so they'd share one config. `bundle/shim.py` tells Anki that `anki_bundle.mods.kanji_grid` lives in `anki_bundle/mods/kanji_grid`. Config, saved files and web files then work the same as before.

Review Heatmap works out its own folder name in a way the shim can't reach. `sync.py` changes those two lines in the copy so it asks Anki instead. If a heatmap update changes them, the sync stops and says so.

## Tests

```
python -m unittest discover -s tests
```

## Licences

Each add-on keeps its own licence file. Review Heatmap is AGPL. This bundle is for personal use only: don't publish it.
