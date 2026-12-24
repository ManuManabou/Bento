# Bento

An Anki add-on for people learning a language, Japanese first. Tap a word on a card to look it up, and get readings only over the kanji you don't know yet. Anki gets a calmer look too, and a few handy add-ons come in the same install. If one part breaks, the rest keep going.

**[Grab the latest release](https://github.com/ManuManabou/Bento/releases/latest)**, download `bento.ankiaddon` (about 15 MB) and double-click it. You'll need Anki 23.10 or newer on a computer.

![A Japanese card, answer side: readings over the kanji, a tile for each new word, and Fail and Pass at the bottom](images/review-answer.png)

Tap a word you don't know, and add it to the card:

![Tapping 雨 opens its meaning, and Add to card gives it a tile](images/tap-word.gif)

## What you get

### A quieter Anki

![Stock Anki on the left, the same decks with Bento on the right](images/before-after.png)

- A paper-and-ink look for your decks, reviews, Browse and the editor.
- Six colour themes, your own accent colour, light or dark.
- A heat map of your reviews, with your cards, momentum and streak under it. Pick 3 months, 6 months, a year or the lot.
- Two buttons, Fail and Pass. No more agonising over Hard or Easy.

It only reads your reviews to draw all this. Your cards and scheduling are left alone.

![The deck list with its heat map](images/decks.png)

![The same deck list in dark mode](images/decks-dark.png)

![A deck's page](images/deck-page.png)

![The All stats view](images/stats.png)

### Cards that are easy to read

- The sentence sits up big, with a tile under it for each word you're learning.
- Grammar cards get their own tile, and readings over the kanji on the back.
- Pictures size themselves to your window.

![A card, question side](images/review-question.png)

### Help with languages

- **Tap a word** on the answer side to look it up. Add it to the card, make a new card from it, or mark it as known.
- **Furigana** only over the kanji you don't know yet. You can have all of it or none.
- **Katakana** used for effect is fine. ツノ and ワカッタ still turn up.
- **New grammar** gets a dotted line. Tap it to see what it means.
- **Next best** finds your easiest new cards, with just one new word each.
- **Leeches** rounds up the cards you keep missing and helps you sort them out.
- Pitch accent for Japanese, pinyin for Chinese, romanisation for Korean and Russian.

Japanese, Chinese, Korean, Russian, Spanish, French and German all work. Japanese lookups work offline. The others use Wiktionary.

![Tapping a word on the answer side](images/word-popup.png)

![A grammar point with its dotted underline](images/grammar-popup.png)

![Cards in Japanese, Chinese, Korean, Russian and Spanish](images/languages.png)

On first run you pick each deck's language and Bento sets up a card type. Those cards look much the same on your phone too.

### Kanji Grid

Every kanji in your deck, coloured by how well you know it. Click one to see its cards. Chinese decks get a Hanzi Grid.

![The Kanji Grid](images/kanji-grid.png)

### Extra add-ons

These come along under their own licences. If you've already got one, Bento uses yours. Study Stats has a couple of small tweaks: its week is the last 7 days, and times show in plain hours. Its total also counts study time you've imported. FSRS Helper's menu stops suggesting PassFail, since it's already here, and with FSRS off it says where to turn it on.

| Add-on | AnkiWeb code |
|---|---|
| Study Stats | 1247171202 |
| FSRS Helper | 759844606 |
| PassFail | 876946123 |

## Settings

Everything's under **Settings** in the top toolbar. You can switch the extra add-ons off there too.

![The Settings sheet](images/settings.png)

## If something's up

- **Check it loaded:** open **Tools > Bento > Status**.
- **Double-click did nothing:** use **Tools > Add-ons > Install from file**.
- **Updating:** open the newer file the same way. Your settings stay.
- **Going back:** turn Bento off in **Tools > Add-ons** and restart Anki. The card type and decks it made stay put.
- **Want Hard and Easy back:** set `"again_good": false` in Bento's config, and switch PassFail off in **Settings**. Restart Anki.

## Privacy

Bento collects nothing. No accounts, no servers, and your cards and reviews never leave your computer through it.

The one online lookup is Wiktionary, for languages other than Japanese. It sends only the word you tapped. The Jisho button opens jisho.org in your browser.

It's free and comes with no warranty, so back up first (**File > Export**). Found a security problem? See [SECURITY.md](SECURITY.md).

## For tinkerers

<details>
<summary>How it's put together, and how to build it</summary>

| Folder | What's in it |
|---|---|
| `core/` | The loader and the self-update |
| `theme/` | The look, Settings and the Kanji Grid |
| `helper/` | Bento Helper, the language side |
| `mods/` | The bundled add-ons |
| `tools/` | Build scripts, dictionary builders, phone card templates, and the made-up learner behind these pictures |

Anki names an add-on after the first part of its module name, so `core/shim.py` keeps each bundled add-on's config separate.

**Build the dictionaries first.** They're too big for the repo. (The release download already has them.)

1. Get `JMdict_e.gz` from https://www.edrdg.org/pub/Nihongo/JMdict_e.gz
2. `python -X utf8 -I tools/build_jmdict.py <JMdict_e.gz> helper/data/jmdict.db`
3. For pitch accent, get `accents.txt` from https://github.com/mifunetoshiro/kanjium (in `data/source_files/raw/`)
4. `python -X utf8 -I tools/build_pitch.py <accents.txt> helper/data/jmdict.db`
5. For pinyin, get `cedict_1_0_ts_utf-8_mdbg.txt.gz` from https://www.mdbg.net/chinese/dictionary?page=cc-cedict
6. `python -X utf8 -I tools/build_cedict.py <the .gz> helper/data/cedict.db`
7. For word frequency, get the Global CSV from https://jiten.moe/frequency-dictionaries
8. `python -X utf8 -I tools/build_freq.py <frequency_list_global.csv> helper/data/freq_ja.txt`

**Then build.** `tools/sync.py` packs the add-ons installed in your own Anki. It only reads them.

- `python tools/sync.py` makes the public build, `dist/bento.ankiaddon`.
- `python tools/sync.py --private` is the maintainer's own build, so you won't need it. It keeps personal settings and copies the build to a synced folder, so other computers update themselves. It also writes those settings into `mods/*/config.json`, which shouldn't be committed.

AnkiWeb updates don't reach the bundle on their own. Build again when an add-on updates.

</details>

## Licence

Bento's own code is under the GNU Affero General Public License v3.0 (AGPL-3.0), the same as Anki. See `LICENSE`.

Study Stats and FSRS Helper are MIT, and PassFail is GPL-3.0 (`mods/passfail/LICENSE-GPL-3.0.txt`). Their authors keep their copyright. Each word list and dictionary in `helper/data/` has a `*_CREDIT.txt` with its source and licence, and the Kanji Grid's level lists are credited in `theme/kanji_data/CREDIT.txt`.
