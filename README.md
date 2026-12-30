# Bento

Bento learns which kanji you already know from your own Anki reviews and hides the furigana over them, so readings only show where you still need them. Tap any word on the answer side to look it up, or add it to the card. It works with the deck you've already got, and gives Anki a quieter paper-and-ink look.

Japanese first, and 15 more languages too. Free, works offline, no account.

![Tapping 傘 on the answer side opens its meaning, and Add to card puts it under the sentence. 雨 and 降 have no furigana because they're known.](images/hero.gif)

## Getting it

1. Download `bento.ankiaddon` from the [latest release](https://github.com/ManuManabou/Bento/releases/latest) (about 2 MB).
2. Double-click it. Anki opens and asks to install it.
3. Restart Anki and pick the languages you're learning.

You'll need Anki 24.11 or newer on a computer. It's tested on Windows. Mac and Linux should work but haven't been tested yet, so let me know how it goes in [Issues](https://github.com/ManuManabou/Bento/issues).

## On your phone

AnkiMobile and AnkiDroid can't run add-ons, so Bento does the work on your computer. It writes the readings, meanings and pop-ups into your cards, and a sync carries them over to your phone. Then you can tap a word in the sentence for its reading and meaning, offline, in every language Bento sets up. Grammar you haven't learned yet gets its dotted line, furigana follows your setting, and Bento's own cards wear the look you picked.

It works on your own note types too, like a Sentence Farming or Kaishi deck, as long as the deck has a language picked in Bento. Bento adds its bit to the end of their card templates and leaves the rest just as you had it, look and all. Switch Bento off or remove it, and that bit comes out again.

To get it going:

1. Update Bento on your computer.
2. Sync your computer.
3. Sync your phone.

You don't need to update AnkiMobile or AnkiDroid. If tapping a word on your phone only opens Jisho, your computer's still on an older Bento, or it hasn't synced since you updated.

New or edited cards take one extra sync. Bento adds their pop-ups after your computer syncs, and they reach your phone with your computer's sync after that.

Flag a card purple on your phone, and after the next sync your computer offers to add its new words to the card, mark them known or make new cards for them.

## Your own deck, as it is

- Bento works out your deck's fields by itself: the sentence, meaning, reading, audio and picture. There's nothing to set up.
- It never writes to audio, picture or reading fields. If it can't tell what a field holds, it leaves that note type alone.
- If your cards already have furigana, Bento hides it over the kanji you know. A deck with no readings stays that way, but tapping a word still shows its reading.
- A kanji counts as known once its cards average an interval of 21 days. You can show furigana over every kanji instead, or turn it off.
- Use a deck that's already in Anki, or import one through Bento. An import keeps its review history and deck options.
- Anything Bento writes to a card can be undone with **Edit > Undo**, and your scheduling is left alone.

Starting from scratch? Bento makes a card type for you: the sentence up big, and a tile under it for each word you're learning. Each language comes with 12 sample cards to try straight away.

## For when you're further along

The more you've reviewed, the less Bento gets in your way, and a tap tells you a lot more than what a word means.

![A newspaper-style sentence with readings only over the hard words, and a tap on いかん showing the grammar point with its JLPT level](images/grammar-popup.png)

- **How a word is built.** Tap a conjugated word to see its dictionary form and what was done to it: 見た is 見る · past.
- **How common it is.** Each entry is tagged top 1k, 5k, 10k or 20k, from a frequency list of everyday Japanese.
- **Grammar with its level.** New grammar gets a dotted underline. Tap it for the grammar point and its JLPT level, like ～いかんで · N1.
- **Tricky spellings.** 追い込まれる is looked up as one word, and katakana written for effect still finds its usual spelling: ツノ finds 角.
- **Easy wins.** On each deck's page, Next best finds the new cards with just one new word each, and Leeches rounds up the cards you keep missing.

## 16 languages

Japanese, Chinese, Korean, Russian, Spanish, French, German, Italian, Portuguese, Dutch, Swedish, Polish, Turkish, Vietnamese, Indonesian and English each get their own dictionary. Each one downloads once, the first time you pick that language (2 to 32 MB), and works offline after that.

![Cards in Chinese, Korean and Russian with readings over the new words, and mesa open on a Spanish card, showing it's feminine](images/languages.png)

- Nouns show their gender with the article, and how they're said. In Spanish, French, German, Italian, Portuguese, Dutch, Swedish, Polish and Russian, nouns you don't know yet are tinted by gender on the card.
- Pinyin over Chinese, and romanisation over Korean and Russian. They only show over words you don't know yet. The word a Chinese card teaches gets a small tone graph, and you can tint pinyin by tone in **Settings**.
- Bento's own menus come in 55 languages and follow Anki's language setting.

## A quieter Anki

![The same card in stock Anki on the left, and with Bento on the right](images/before-after.png)

- A paper-and-ink look for your decks, reviews, Browse and the editor, in six colour themes, light or dark. Pick yours under **Settings** in the top toolbar.
- Two answer buttons, Fail and Pass. No more agonising over Hard or Easy.
- A heatmap of your reviews on the home page, with your streak and your pace.

![The home page: decks, and a heatmap of six months of reviews](images/home.png)

![One card in all six themes, two of them dark](images/themes.png)

## Seeing where you're at

Each deck's page shows how many words you know and how much everyday text they cover. The Kanji Grid shows every kanji in your deck, coloured by how well you know it, and grouped by JLPT level or school grade so the gaps stand out. Chinese decks get a Hanzi Grid.

![The Kanji Grid, grouped by JLPT level](images/kanji-grid.png)

## Three add-ons included

Bento comes with three other people's add-ons, under their own licences. If you've already got one, Bento uses yours, and you can switch any of them off in **Settings**.

| Add-on | What it does | AnkiWeb code |
|---|---|---|
| Study Stats | Time and review numbers | 1247171202 |
| FSRS Helper | Tools for Anki's FSRS scheduler | 759844606 |
| PassFail | The two answer buttons | 876946123 |

Bento tweaks Study Stats a little: its week is the last 7 days, times show in plain hours, and the total counts study time you've imported.

## If something's up

- **Check it loaded:** open **Tools > Bento > Status**. If one part plays up, the rest keep working.
- **Double-click did nothing:** use **Tools > Add-ons > Install from file**.
- **Updating:** open the newer file the same way. Your dictionaries and settings stay. Still on 0.2.4? Update this once from inside Anki: **Tools > Add-ons > Install from file**.
- **Want Hard and Easy back:** set `"again_good": false` in Bento's config (**Tools > Add-ons**, pick Bento, then **Config**), switch PassFail off in **Settings**, and restart Anki.
- **Turning it off:** switch Bento off in **Tools > Add-ons** and restart Anki. The card type and decks it made stay put.

## Privacy

Bento collects nothing. There are no accounts and no servers, and Bento never sends your cards or reviews anywhere.

Each dictionary downloads once from GitHub, the first time you pick its language. A word that isn't in it goes to Wiktionary, which gets only the word you tapped. The Jisho button opens jisho.org in your browser.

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

## Thanks

Bento stands on a lot of other people's generous work. Thank you all.

**Anki and the add-ons inside Bento**

- [Anki](https://github.com/ankitects/anki) by Damien Elmes and its contributors, which all of this sits on.
- [Study Stats](https://github.com/iamjustkoi/StudyTimeStats) by iamjustkoi (MIT).
- [FSRS Helper](https://github.com/open-spaced-repetition/fsrs4anki-helper) by the Open Spaced Repetition team (MIT).
- [Pass/Fail 2](https://github.com/lambdadog/passfail2) by lambdadog (GPL-3.0).
- The [Kanji Grid](https://github.com/Kuuuube/kanjigrid) add-on, whose list format Bento's own grid reads.

**Dictionaries**

- [JMdict](https://www.edrdg.org/wiki/index.php/JMdict-EDICT_Dictionary_Project) from the Electronic Dictionary Research and Development Group, started by Jim Breen (CC BY-SA 4.0).
- Pitch accents from [Kanjium](https://github.com/mifunetoshiro/kanjium) by mifunetoshiro (CC BY-SA 4.0).
- [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict) from MDBG, based on CEDICT by Paul Andrew Denisowski (CC BY-SA 4.0).
- Every other language comes from [Wiktionary](https://en.wiktionary.org) and its many editors (CC BY-SA 4.0), through [kaikki.org](https://kaikki.org/dictionary/) and [Wiktextract](https://github.com/tatuylonen/wiktextract) by Tatu Ylonen.
- English with Japanese meanings from [EJDict-hand](https://github.com/kujirahand/EJDict) by kujirahand (public domain) and [ECDICT](https://github.com/skywind3000/ECDICT) by Linwei (MIT).

**Word lists and levels**

- Japanese word frequency from [Jiten](https://jiten.moe/frequency-dictionaries) (CC BY-SA 4.0), and every other language's from [wordfreq](https://github.com/rspeer/wordfreq) by Robyn Speer (CC BY-SA 4.0).
- JLPT vocabulary by [Jonathan Waller](https://www.tanos.co.uk/jlpt/) (CC BY 4.0), by way of [jlpt-word-list](https://github.com/elzup/jlpt-word-list) by elzup.
- HSK words from [complete-hsk-vocabulary](https://github.com/drkameleon/complete-hsk-vocabulary) by Yanis Zafirópulos (MIT).
- Korean word levels from the National Institute of Korean Language's [learner word list](https://www.korean.go.kr/front_eng/down/down_02V.do?etc_seq=70) (KOGL Type 1).
- Kanji Grid levels from [Kanji Pal](https://www.nihongo-pro.com/kanji-pal/list/jlpt), Japan's Ministry of Education, Japanese Wikipedia (CC BY-SA), [HanziDB](http://hanzidb.org/character-list/hsk) and [mteh](https://github.com/becky82/mteh) by becky82.

**Type**

- [Murecho](https://github.com/positype/Murecho-Project) by the Murecho Project authors (SIL Open Font Licence).

Each data file in `helper/data/` has a `*_CREDIT.txt` with its full source and licence, and the Kanji Grid's lists are credited in `theme/kanji_data/CREDIT.txt`. Spotted something missing? Tell me in [Issues](https://github.com/ManuManabou/Bento/issues) and I'll fix it.

## Licence

Bento's own code is under the GNU Affero General Public License v3.0 (AGPL-3.0), the same as Anki. See `LICENSE`.

Study Stats and FSRS Helper are MIT, and PassFail is GPL-3.0 (`mods/passfail/LICENSE-GPL-3.0.txt`). Their authors keep their copyright. Each word list and dictionary in `helper/data/` has a `*_CREDIT.txt` with its source and licence, and the Kanji Grid's level lists are credited in `theme/kanji_data/CREDIT.txt`.
