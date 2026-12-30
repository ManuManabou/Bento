# Bento

Bento is a free Anki add-on for learning languages from sentences. Tap any word on a card for its reading and meaning, see the grammar you haven't learned yet, and let furigana fade away over the kanji you already know. It works with the decks you've already got, on your computer and your phone, and gives Anki a calm paper-and-ink look.

Japanese first, and 15 more languages too. Free, works offline, no account.

![A mined sentence, 頭が真っ白になって無我夢中でそれで気がついたら相手は倒れてた, with 無我夢中 in furigana and 倒れてた tapped: the pop-up breaks it back down to 倒れる](images/hero.png)

## Setting it up

It takes about five minutes, most of it waiting for a dictionary to download.

### 1. Install it

1. Download `bento.ankiaddon` from the [latest release](https://github.com/ManuManabou/Bento/releases/latest) (about 2 MB).
2. Double-click it. Anki opens and asks to install it. (If nothing happens, use **Tools > Add-ons > Install from file**.)
3. Restart Anki.

You'll need Anki 24.11 or newer on a computer. It's tested on Windows. Mac and Linux should work but haven't been tested yet, so let me know how it goes in [Issues](https://github.com/ManuManabou/Bento/issues).

### 2. Pick your languages

The first time Anki opens with Bento, it asks which languages you're learning. Each one gets its own offline dictionary, which downloads once (2 to 32 MB) and works without the internet after that. Not learning a language? Skip this step, and you still get the new look and the stats.

### 3. Tell Bento about your decks

Next it asks if you've got decks already.

- **Got some:** tick the decks that are for learning a language and pick each one's language. Your cards and review history stay exactly as they are. Bento works out which field holds the sentence and which holds the meaning by itself.
- **Starting fresh:** Bento makes you a deck and a card type, with 12 sample cards to try straight away.
- **Got a deck file:** pick **No, start me a new deck**, then **Import a file**. It keeps its review history and deck options.

You can change any of this later under **Settings** in the top toolbar.

### 4. Get it on your phone

![The same card on a phone, with 見る tapped and its meaning docked under the sentence](images/phone.png)

AnkiMobile and AnkiDroid can't run add-ons, so Bento does the work on your computer. It writes the readings, meanings and pop-ups into your cards, and a sync carries them over. Then you can tap a word on your phone for its reading and meaning, offline, in every language you picked. Grammar you haven't learned yet gets its dotted line too, and furigana follows your setting.

1. Install or update Bento on your computer.
2. Sync your computer, wait a moment, then sync it again. The first sync brings your cards in and Bento writes their pop-ups. The second sends them to AnkiWeb.
3. Sync your phone.

You don't need to update AnkiMobile or AnkiDroid. If tapping a word on your phone only opens Jisho, your computer's still on an older Bento, or it hasn't synced twice since you updated.

It works on your own note types too, like Sentence Farming or Kaishi, as long as the deck has a language picked. Bento adds its bit to the end of their card templates and leaves the rest just as you had it, look and all. Switch Bento off or remove it, and that bit comes out again.

New or edited cards take one extra sync: Bento adds their pop-ups after your computer syncs, and they reach your phone with the sync after that.

Spot a card on your phone with words you want to keep? Flag it purple. After the next sync your computer lists its new words and offers to add them to the card, mark them known, or make new cards for them to learn next.

## On every card

- **Tap a word** on the answer side for its reading, meaning and pitch accent. **Add to card** puts it under the sentence, **New card** makes a card for it, and **I know this** marks it known.
- **Furigana only where you need it.** Bento learns which kanji you know from your own reviews (a kanji counts once its cards average 21 days) and hides the reading over them. You can show every reading instead, or none.
- **Grammar you haven't met yet** gets a dotted underline. Tap it for what it means and its JLPT level.
- If your cards already have furigana, Bento hides it over the kanji you know. A deck with no readings stays that way, but tapping a word still shows its reading.
- Bento never writes to audio, picture or reading fields, and if it can't tell what a field holds, it leaves that note type alone. Anything it writes to a card can be undone with **Edit > Undo**, and your scheduling is left alone.

## For when you're further along

The more you've reviewed, the less Bento gets in your way, and a tap tells you a lot more than what a word means.

![寒くなってくるとはらはらしっ放しで。 with っ放し tapped: the grammar point ～っぱなし, left on or keeps on, at N3](images/grammar-popup.png)

- **How a word is built.** Tap a conjugated word to see its dictionary form and what was done to it: 見た is 見る · past.
- **How common it is.** Each entry is tagged top 1k, 5k, 10k or 20k, from a frequency list of everyday Japanese.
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

![The home page after a busy year: decks, the review heatmap, a 402-day streak and numbers for the week ahead](images/home.png)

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
- **No pop-ups on your phone:** sync your computer twice, then your phone. New cards get theirs one sync later. Your own note types need a deck with a language picked.
- **Updating:** open the newer file the same way. Your dictionaries and settings stay. Still on 0.2.4? This once, update from inside Anki: **Tools > Add-ons > Install from file**.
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
| `tools/` | Build scripts, dictionary builders, phone card templates, and the made-up learner behind some of these pictures |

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
