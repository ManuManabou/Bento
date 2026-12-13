**theme**: the Sumi look for the deck list, overview and review screens (`true`) or stock Anki (`false`). Restart Anki after a change.

**again_good**: `true` shows only Again and Good when you answer a card (keys 2 and 4 do nothing). `false` brings Hard and Easy back, once PassFail is off too (`mods` below): PassFail shows Again and Pass by itself. Restart Anki after a change.

**mods**: turn a bundled add-on on (`true`) or off (`false`). Restart Anki after a change.

A bundled add-on also stays off while its original copy is still installed and on, so the two don't clash.

**motion**: `"on"` gives soft fades between screens, `"reduced"` turns every fade and glide off.

**look**: the colours. `palette` is `"sumi"`, `"washi"`, `"slate"`, `"matcha"`, `"sakura"` or `"fuji"`. `accent` is `"brass"` (the default), `"ash"`, `"clay"`, `"wisteria"`, `"indigo"`, `"sage"` or `"custom"` (then `custom` holds the colour, for example `"#c0392b"`). Older names (`"amber"`, `"vermilion"`, `"plum"`, `"teal"`, `"moss"`) still work and become their calm partner.

**icons**: the icon picked for each deck, by deck id. Pick them on the deck list.

**font**: `"system"` (the font Windows uses), `"murecho"` or `"mincho"`.

**card_size**: card text size in percent, 80 to 130.

**goal**: reviews a day to aim for, 0 to 999. `0` is off.

**timer**: `"on"` shows Anki's answer timer, `"off"` hides it.

**browse**: `"trim"` hides Flags, Card State and Note Types in the Browse sidebar, `"full"` keeps all of them.

**Settings** in the top bar holds all of this in one place: Look (theme, colours, motion), Text (font, card text size), Deck list (the chart, stats row and Momentum), Reviews (word lookup, furigana, daily goal, answer timer) and Add-ons (the `mods` above).

Each add-on's own settings also live under **Tools > Bento > Add-on settings**.

**Bento Helper** settings: change them in **Settings > Reviews**, or under **Tools > Bento > Add-on settings > Bento Helper**. The Japanese ones (furigana, JLPT, leeches) show once you have a Japanese deck.
- `lookup`: `"on"` lets you tap a word on the answer side to look it up, `"off"` leaves the words plain.
- `furigana` (Japanese decks): `"off"` shows no readings, `"smart"` shows them only over kanji you don't know yet, `"all"` shows every reading.
- `jlpt` (Japanese decks): `"on"` shows the JLPT words you know on the deck page, `"off"` hides that tile.
- `leeches` (Japanese decks): `"on"` lists your leeches on the deck page with look-alike words, `"off"` hides them.
- `nextbest`: `"on"` offers Next best on the deck page (new cards with just one word you don't know yet), `"off"` hides it.
- `particle_sub` and `grammar_sub`: `true` puts new particle or grammar cards in their own subdeck, named by `particle_name` and `grammar_name`.