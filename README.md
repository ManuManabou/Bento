# Bento

Bento works out which kanji you already know from your own Anki reviews, and hides the furigana over them, so readings only show where you still need them. Tap a word on the answer side to look it up, or add it to the card. It works with the deck you've already got, and gives Anki a quieter paper-and-ink look. Japanese first, and 15 more languages too.

**[Grab the latest release](https://github.com/ManuManabou/Bento/releases/latest)**, download `bento.ankiaddon` (about 15 MB) and double-click it. You'll need Anki 24.11 or newer on a computer. It's tested on Windows. Mac and Linux should work but haven't been tested yet, so let me know how it goes in [Issues](https://github.com/ManuManabou/Bento/issues).

![Tapping 傘 on the answer side: its meaning opens under the word, Add to card gives it a tile. 雨 and 降 have no furigana because they're known.](images/hero.gif)

## Bringing your own deck

- Bento reads your deck's fields by itself: the sentence, meaning, reading, audio and picture. You don't have to tell it which is which.
- It never writes to audio, picture or reading fields. If it can't tell what a field holds, it writes nothing to that note type.
- If your cards already have furigana, Bento hides it over the kanji you know. It doesn't add readings to a deck that has none, but tapping a word still shows its reading.
- Use a deck that's already in Anki, or import one through Bento. An import keeps its review history and deck options, so you pick up where you left off.
- Anything Bento writes to a card can be undone with **Edit > Undo**.
- What it has worked out about your fields is kept in your collection, so it syncs with AnkiWeb along with everything else.

On first run you pick each deck's language. For your own decks Bento remembers that and reads the fields, and your cards and note types stay as they are. Starting from scratch? It makes a card type for you, and those cards look much the same on your phone.

## For advanced learners

Already some way into Japanese, or another language? The more you've reviewed, the less Bento gets in your way, and a tap tells you a lot more than what a word means.

![A newspaper-style sentence with four N1 grammar points: readings only over 未曾有, 不況, 従業員 and 交渉, and a tap on いかん showing the grammar point with its level and the word's frequency](images/grammar-popup.png)

In Japanese:

- **How a word is built.** Tap a conjugated word and you see its dictionary form and what was done to it: 見た is 見る · past.
- **How common it is.** Each entry is tagged top 1k, 5k, 10k or 20k, or less common, from a frequency list of everyday Japanese.
- **Grammar with its level.** New grammar gets a dotted underline. Tap it and you get the point and its JLPT level, like ～いかんで · N1.
- **Compound verbs and casual spellings.** 追い込まれる reads as one word, and a word written in katakana for effect still finds its usual spelling: ツノ finds 角.
- **Where you're at.** Each deck's page shows how many words you know and how much everyday text they cover. Next best picks the new cards with just one new word, and the Kanji Grid grouped by JLPT level shows the gaps.

In other languages the pop-up comes from the language's own dictionary, built from Wiktionary. It downloads once and works offline after that:

- **Gender and pronunciation.** Nouns show their gender with the article (el, la, der, die, das) and the IPA. In Spanish, French, German, Italian, Portuguese, Dutch, Swedish, Polish and Russian, nouns you don't know yet are tinted by gender on the card.
- **Readings only where you need them.** Pinyin over Chinese, with the tones in colour, and romanisation over Korean and Russian, only over words you don't know yet.
- Chinese decks get a Hanzi Grid.

## What's in the box

### Looking words up

- **Tap a word** on the answer side to look it up. Add it to the card, make a new card from it, or mark it as known.
- **Furigana** only over the kanji you don't know yet. Bento's own cards get readings added; on your own deck it hides the ones already there. A kanji counts as known once its cards average an interval of 21 days or more. You can also show furigana over every kanji, or turn it off.
- **New grammar** gets a dotted underline. Tap it to see what it means.
- **Next best** finds your easiest new cards, with just one new word each.
- **Leeches** rounds up the cards you keep missing and helps you sort them out.
- Pinyin for Chinese, romanisation for Korean and Russian.

Japanese, Chinese, English, Korean, Russian, Spanish, French, German, Italian, Portuguese, Dutch, Swedish, Vietnamese, Indonesian, Turkish and Polish all have their own dictionary, so lookups work offline. Pick anything else and the pop-up uses Wiktionary online.

![Cards in Japanese, Chinese, Korean, Russian and Spanish, with a word open on the Spanish one](images/languages.png)

### Cards Bento makes

When you start from scratch, Bento makes its own card type:

- The sentence sits up big, with a tile under it for each word you're learning.
- Grammar cards get their own tile, and readings over the kanji on the back.
- Pictures size themselves to your window.

### A quieter Anki

![The answer side of a plain Basic card in stock Anki on the left, and Bento's own card type on the right](images/before-after.png)

- A paper-and-ink look for your decks, reviews, Browse and the editor.
- Two buttons, Fail and Pass. No more agonising over Hard or Easy.
- Each deck's page shows how many words you know, how much everyday text that covers, and how many easy new cards are waiting.
- A heatmap of your reviews, with your card count, streak and how your pace is going under it. Pick 3 months, 6 months, a year or the lot.

It only reads your reviews to draw all this. Your cards and scheduling are left alone.

![A deck's page: words you know, how much everyday text that covers, and easy new cards](images/deck-page.png)

### Kanji Grid

Every kanji in your deck, coloured by how well you know it. Group it by JLPT level or school grade to see where the gaps are. Click one to see its cards. Chinese decks get a Hanzi Grid.

![The Kanji Grid](images/kanji-grid.png)

### Other people's add-ons, in the same install

These are other people's add-ons, under their own licences. If you've already got one, Bento uses yours. Bento tweaks Study Stats a little: its week is the last 7 days, and times show in plain hours. Its total also counts study time you've imported. FSRS Helper's menu stops suggesting PassFail, since Bento already includes it, and with FSRS off it says where to turn FSRS on.

| Add-on | AnkiWeb code |
|---|---|
| Study Stats | 1247171202 |
| FSRS Helper | 759844606 |
| PassFail | 876946123 |

## Settings

Everything's under **Settings** in the top toolbar: six colour themes, your own accent colour, light or dark. You can switch the extra add-ons off there too.

![One card in all six themes, two of them dark](images/themes.png)

## If something's up

- **Check it loaded:** open **Tools > Bento > Status**. If one part plays up, the rest keep working.
- **Double-click did nothing:** use **Tools > Add-ons > Install from file**.
- **Updating:** open the newer file the same way. Your settings stay.
- **Going back:** turn Bento off in **Tools > Add-ons** and restart Anki. The card type and decks it made stay put.
- **Want Hard and Easy back:** set `"again_good": false` in Bento's config, and switch PassFail off in **Settings**. Restart Anki.

## Privacy

Bento collects nothing. No accounts, no servers, and your cards and reviews never leave your computer through it.

Each language's dictionary downloads once from GitHub, the first time you pick that language. After that your lookups stay on your computer. A word that isn't in it goes to Wiktionary, which gets only the word you tapped. The Jisho button opens jisho.org in your browser.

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
5. For Chinese, get `cedict_1_0_ts_utf-8_mdbg.txt.gz` from https://www.mdbg.net/chinese/dictionary?page=cc-cedict, and the word frequency list with `pip install wordfreq`, then `python -X utf8 tools/build_freq.py --wordfreq zh freq_zh.txt`
6. `python -X utf8 -I tools/build_cedict.py <the .gz> helper/data/cedict.db freq_zh.txt`
7. For word frequency, get the Global CSV from https://jiten.moe/frequency-dictionaries
8. `python -X utf8 -I tools/build_freq.py <frequency_list_global.csv> helper/data/freq_ja.txt`
9. For English with Japanese meanings, put EJDict's `src/a.txt`–`z.txt` (https://github.com/kujirahand/EJDict) in `<folder>/ejdict/` and ECDICT's `ecdict.csv` (https://github.com/skywind3000/ECDICT) in `<folder>/`
10. `python -X utf8 -I tools/build_english.py <folder>`
11. For the other languages, get each one's `kaikki.org-dictionary-<Language>.jsonl.gz` from https://kaikki.org/dictionary/ (Korean, Spanish, French, German, Italian, Portuguese, Russian, Dutch, Swedish, Vietnamese, Indonesian, Turkish, Polish), with wordfreq installed as in step 5
12. `python -X utf8 tools/build_wikt.py <code> <the .jsonl.gz> helper/data/<code>.db` for each (codes: `ko es fr de it pt ru nl sv vi id tr pl`)
13. For the Korean word levels, get `한국어 학습용 어휘 목록.txt` from https://www.korean.go.kr/front_eng/down/down_02V.do?etc_seq=70, then `python -X utf8 -I tools/build_nikl.py <the .txt> helper/data/ko_levels.tsv` (already in the repo)

**Then build.** `tools/sync.py` packs the add-ons installed in your own Anki. It only reads them.

- `python tools/sync.py` makes the public build, `dist/bento.ankiaddon`. It leaves the dictionaries out: Bento downloads each one only for the languages someone picks. They go in `dist/dictionaries/`, named by their hash, ready to upload to the `dictionaries` release.
- `python tools/sync.py --private` is the maintainer's own build, so you won't need it. It keeps personal settings and copies the build to a synced folder, so other computers update themselves. It also writes those settings into `mods/*/config.json`, which shouldn't be committed.

AnkiWeb updates don't reach the bundle on their own. Build again when an add-on updates.

</details>

## Licence

Bento's own code is under the GNU Affero General Public License v3.0 (AGPL-3.0), the same as Anki. See `LICENSE`.

Study Stats and FSRS Helper are MIT, and PassFail is GPL-3.0 (`mods/passfail/LICENSE-GPL-3.0.txt`). Their authors keep their copyright. Each word list and dictionary in `helper/data/` has a `*_CREDIT.txt` with its source and licence, and the Kanji Grid's level lists are credited in `theme/kanji_data/CREDIT.txt`.
