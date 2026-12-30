# Bento

Bento is a free Anki add-on for learning a language from real sentences. Tap any word on a card for its reading and meaning, spot the grammar you haven't learned yet, and let furigana fade away as you learn the kanji.

Japanese and 15 more languages. Free, offline, no account.

<a href="https://github.com/ManuManabou/Bento/releases/latest"><img alt="Download for Anki" src="images/download.png" width="260"></a>

Double-click the file, restart Anki and pick your language. Or in Anki, go to **Tools > Add-ons > Get Add-ons** and paste `1770228525` ([AnkiWeb page](https://ankiweb.net/shared/info/1770228525)). [Step by step](#setting-it-up)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/hero-dark.png">
  <img alt="A mined Japanese sentence, 心の中に疑念が生まれたはずだ, with 生まれた tapped: a pop-up gives 生まれる, to be born, with buttons to keep it, beside a box for 疑念, doubt. Tap any word. Keep it." src="images/hero-light.png">
</picture>

## Tap any word

**Tap a word** for its reading, meaning and pitch accent. A conjugated word gets broken back down to its dictionary form, and each entry says how common it is. **Add to card** puts it under the sentence, **New card** makes a card for it, and **I know this** marks it known.

**Furigana only where you need it.** Bento works out which kanji you know from your reviews and hides the reading over them. You can show every reading instead, or none.

**Grammar you haven't learned yet** gets a dotted underline. Tap it for what it means and its JLPT level.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/grammar-dark.png">
  <img alt="まあ百歩譲ってかわいいとしても, with としても tapped: the grammar point ～としても at N2, under the card's own phrase, 百歩譲って" src="images/grammar-light.png">
</picture>

<details>
<summary>The finer points</summary>

- A kanji counts as known once its cards reach a 21-day interval on average.
- If your cards already have furigana, Bento hides it over the kanji you know. A deck with no readings stays that way, but a tap still shows the reading.
- Long words like 追い込まれる are looked up whole, and katakana written for effect still finds its usual spelling: ツノ finds 角.
- On each deck's page, **Next best** finds the new cards with just one new word each, and **Leeches** rounds up the cards you keep missing.
- Bento never writes to audio, picture or reading fields. If it can't tell what a field holds, it leaves that note type alone. Anything it writes to a card can be undone with **Edit > Undo**, and your scheduling is never touched.

</details>

## 16 languages

Japanese, Chinese, Korean, Russian, Spanish, French, German, Italian, Portuguese, Dutch, Swedish, Polish, Turkish, Vietnamese, Indonesian and English each get their own dictionary.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/languages-dark.png">
  <img alt="The same sentence, every morning I drink coffee, in four languages: Chinese with pinyin in tone colours and a tone graph, Korean with romanisation, Russian with stress marks and a box for пить, and Spanish with mañana tinted as feminine and its pop-up open" src="images/languages-light.png">
</picture>

Nouns show their gender with the article, and in nine languages the ones you don't know yet are tinted by gender on the card. Chinese gets pinyin and a small tone graph, and Korean and Russian get romanisation, all only over words you don't know yet. Bento's own menus come in 55 languages and follow Anki's language setting.

## On your phone

<img alt="The same card on a phone: 生まれ tapped, its reading, pitch and meaning docked under the sentence, above the word box for 革命" src="images/phone.png" width="260">

AnkiMobile and AnkiDroid can't run add-ons, so Bento does the work on your computer and writes the readings, meanings and pop-ups into your cards. Tap a word on your phone and it all works offline, in every language you picked. You don't need to update AnkiMobile or AnkiDroid.

<details>
<summary>How the syncing works</summary>

- The first sync brings your cards in, and Bento writes their pop-ups. The second sends them to AnkiWeb, and your phone picks them up from there.
- New or edited cards take one extra sync: Bento adds their pop-ups after your computer syncs, and they reach your phone with the sync after that.
- It works on your own note types too, like Sentence Farming or Kaishi, as long as the deck has a language picked. Bento adds its bit to the end of their card templates and leaves the rest just as you had it. Switch Bento off or remove it, and that bit comes out again.
- Spot a card on your phone with words you want to keep? Flag it purple. After the next sync your computer lists its new words and offers to add them to the card, mark them known, or make new cards for them to learn next.

</details>

## A look around

<table>
<tr>
<td width="50%" valign="top">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/tour-deck-dark.png">
  <img alt="A deck page: words known, grammar points, easy new cards and leeches" src="images/tour-deck-light.png">
</picture>

<b>Your deck.</b> The words you know, how much everyday text they cover, your leeches, and new cards with just one new word each.

</td>
<td width="50%" valign="top">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/tour-kanji-dark.png">
  <img alt="The Kanji Grid with the kanji that keep failing up the top" src="images/tour-kanji-light.png">
</picture>

<b>Kanji Grid.</b> Every kanji in your deck, coloured by how well you know it. Chinese decks get a Hanzi Grid.

</td>
</tr>
<tr>
<td width="50%" valign="top">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/tour-home-dark.png">
  <img alt="A review heatmap and streak on the home page" src="images/tour-home-light.png">
</picture>

<b>Home.</b> Your decks, a review heatmap, your streak and what's coming up.

</td>
<td width="50%" valign="top">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/tour-settings-dark.png">
  <img alt="The Settings window showing six colour themes" src="images/tour-settings-light.png">
</picture>

<b>Settings.</b> Six colour themes in light or dark, your own accent, and everything else in one place.

</td>
</tr>
</table>

## A calmer Anki

A paper-and-ink look for your decks, reviews, Browse and the editor. Two answer buttons, Fail and Pass, so there's no more agonising over Hard or Easy.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/before-after-dark.png">
  <img alt="Stock Anki's plain deck list beside the same decks with Bento, with a review heatmap under them" src="images/before-after-light.png">
</picture>

## Setting it up

About five minutes, most of it waiting for a dictionary to download.

1. **Install it.** Download `bento.ankiaddon` from the [latest release](https://github.com/ManuManabou/Bento/releases/latest) (about 2 MB), double-click it, and restart Anki. Or use the AnkiWeb code, `1770228525`, under **Tools > Add-ons > Get Add-ons**. If nothing happens, use **Tools > Add-ons > Install from file**.
2. **Pick your languages.** Each one gets its own dictionary, which downloads once (2 to 32 MB) and then works offline. Not learning a language? Skip this step, and you still get the new look and the stats.
3. **Tell Bento about your decks.** Tick the decks you use to learn a language and pick each one's language. Your cards and review history stay as they are, and Bento works out which field holds the sentence by itself. Starting fresh? Pick **No, start me a new deck** for 12 sample cards to try. Got a deck file? Pick that, then **Import a file**, and it keeps its review history.
4. **Get it on your phone.** Sync your computer, wait a moment, and sync it again. Then sync your phone.

You'll need Anki 24.11 or newer on a computer. It's tested on Windows. Mac and Linux should work but haven't been tested yet, so let me know how it goes in [Issues](https://github.com/ManuManabou/Bento/issues). You can change any of this later under **Settings** in the top toolbar.

## Three add-ons included

Bento comes with three other people's add-ons, under their own licences. If you've already got one, Bento uses yours, and you can switch any of them off in **Settings**.

| Add-on | What it does | AnkiWeb code |
|---|---|---|
| Study Stats | Time and review numbers | 1247171202 |
| FSRS Helper | Tools for Anki's FSRS scheduler | 759844606 |
| PassFail | The two answer buttons | 876946123 |

Bento tweaks Study Stats a little: its week is the last 7 days, times show in plain hours, and the total counts study time you've imported.

## If something's up

<details>
<summary>Fixes for the usual snags</summary>

- **Check it loaded:** open **Tools > Bento > Status**. If one part plays up, the rest keep working.
- **No pop-ups on your phone:** sync your computer twice, then your phone. New cards get theirs one sync later. Your own note types need a deck with a language picked. If a tap only opens Jisho, your computer's still on an older Bento.
- **Updating:** open the newer file the same way. Your dictionaries and settings stay. Still on 0.2.4? This once, update from inside Anki: **Tools > Add-ons > Install from file**.
- **Want Hard and Easy back:** set `"again_good": false` in Bento's config (**Tools > Add-ons**, pick Bento, then **Config**), switch PassFail off in **Settings**, and restart Anki.
- **Turning it off:** switch Bento off in **Tools > Add-ons** and restart Anki. The card type and decks it made stay put.

</details>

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

<details>
<summary>The people and projects Bento is built on</summary>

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

</details>

## Licence

Bento's own code is under the GNU Affero General Public License v3.0 (AGPL-3.0), the same as Anki. See `LICENSE`.

Study Stats and FSRS Helper are MIT, and PassFail is GPL-3.0 (`mods/passfail/LICENSE-GPL-3.0.txt`). Their authors keep their copyright. Each word list and dictionary in `helper/data/` has a `*_CREDIT.txt` with its source and licence, and the Kanji Grid's level lists are credited in `theme/kanji_data/CREDIT.txt`.
