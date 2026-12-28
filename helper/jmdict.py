"""Offline Japanese lookup in addon/data/jmdict.db (built by tools/build_jmdict.py). Results: [{word, reading, meaning, particle?, pitch?}]."""
import os, pathlib, re, sqlite3

try:
    from . import dicts
except ImportError:  # tests import this folder as top-level modules
    import dicts

PATH = str(dicts.path("jmdict.db"))  # downloaded for Japanese decks (dicts.py)
SQL = ("select coalesce(k.word, k.key), coalesce(k.reading, k.key), e.meaning, e.prt from k join e on e.id = k.id"
       " where k.key = ? order by k.rank, k.id limit ?")


KATAKANA = re.compile("[ァ-ヺー]+")


# Spoken spellings the dictionary doesn't list (or lists as something rarer), keyed in hiragana
CASUAL = {spoken: word for word, forms in {
    "本当": "ほんと", "あまり": "あんまし", "寒い": "さみい さみぃ さみー", "早い": "はえー はええ はえぇ",
    "遅い": "おせえ おせー おっせえ おっせー", "暑い": "あちー", "痛い": "いてえ いてー", "眠い": "ねみい ねみー ねみぃ",
}.items() for spoken in forms.split()}

# JMdict's first sense is often the textbook one. reading: (how the stored meaning starts, the everyday sense)
SLANG = {
    "すごい": ("terrible", "amazing; great"),
    "やばい": ("dangerous", "awesome; crazy good (slang)"),
    "やはり": ("as expected", "after all; I knew it"),
    "やっぱり": ("as expected", "after all; I knew it"),
    "やっぱ": ("too;", "after all; I knew it"),
    "まじ": ("serious", "really?; for real"),
    "びみょう": ("subtle", "meh; not great (casual)"),
    "てきとう": ("suitable", "whatever; half-hearted (casual)"),
}


def _get(db, key, limit=3):
    out = []
    casual = CASUAL.get(_hira(key))
    rows = db.execute(SQL, (casual or key, limit)).fetchall()
    # ツノ is 角, listed only as つの: a katakana word with no entry of its own is looked up in hiragana
    if not rows and len(key) > 1 and KATAKANA.fullmatch(key):
        rows = db.execute(SQL, (_hira(key), limit)).fetchall()
    # すごーーい, すごいぃ: drop the stretch. Never with katakana, where ー is part of the word
    if not rows and not re.search("[ァ-ヺ]", key):
        plain = re.sub("ー+|(?<=..)[ぁぃぅぇぉ]+$", "", key)
        if plain != key and len(plain) > 1:
            rows = db.execute(SQL, (plain, limit)).fetchall()
            casual = plain
    for word, reading, meaning, prt in rows:
        note = SLANG.get(_hira(reading))
        if note and meaning.startswith(note[0]):
            meaning = note[1] + " · " + meaning
        out.append({"word": word, "reading": reading, "meaning": meaning})
        if casual:
            out[-1]["casual"] = True
        if prt and prt & 1:
            out[-1]["particle"] = True
        FLAGS[(word, reading, meaning)] = prt or 0
        try:  # pitch accent (Kanjium, tools/build_pitch.py): the mora the pitch drops after, 0 = no drop
            a = db.execute("select a from p where w = ? and r = ? limit 1", (word, reading)).fetchone()
        except sqlite3.Error:  # no pitch table: the lookup still works
            a = None
        if a:
            out[-1]["pitch"] = a[0]
    return out


def lookup(text: str, tail: str = "", bases=(), path=None) -> list:
    """Exact matches only: the page's dictionary forms first, then the longest start of text + tail
    (映画 + を見 finds 映画). [] when nothing matches or the file is missing."""
    try:
        db = sqlite3.connect(pathlib.Path(path or PATH).as_uri() + "?mode=ro", uri=True)  # ro: missing stays missing
    except sqlite3.Error:
        return []
    try:
        for b in bases:
            hits = _get(db, b)
            if hits:
                return hits
        # JMdict lists a する verb under its noun: 麻痺してる is 麻痺. Not when the text is itself a word (残す), nor onto one kanji (少しず).
        if not _get(db, text):
            for b in bases:
                hits = b.endswith("する") and len(b) > 3 and _get(db, b[:-2])
                if hits:
                    return hits
        q = text + tail[:4]
        for n in range(len(q), max(len(text) - 3, 0), -1):
            hits = _get(db, q[:n])
            # いたずらに is also a word, but before した/して/せよ the に is grammar (いたずらにしたって): plain word first
            plain = hits and q[n - 1] == "に" and n > 2 and _get(db, q[:n - 1])
            if plain:
                return plain + hits if q[n:n + 1] in ("し", "せ", "す") else hits + plain
            if hits:
                return hits
        # last try, shorter still but keeping its kanji: 当たり前なんで is 当たり前, 邪魔なんだ is 邪魔
        head = len(re.match("[㐀-鿿々]*", text).group())
        # a lone kanji only before a particle: 男がいた is 男, but 見つかった is not 見
        for n in range(len(text) - 3, 0, -1) if head else ():
            if n < head or (n == 1 and text[1:2] not in "がをはにでともの"):
                break
            hits = _get(db, text[:n])
            if hits:
                return hits
        return []
    except sqlite3.Error:
        return []
    finally:
        db.close()


KANA = re.compile("[ぁ-ゖァ-ヺー]+")
ONE_KANJI = re.compile("[㐀-鿿々]")  # one kanji (KANJI further down is a run, for furigana)


_A = dict(zip("うくぐすつぬぶむる", "わかがさたなばまら"))


def _su(w):
    """減る → 減らす, 待つ → 待たす: the す-verb whose passive looks like w's short causative-passive."""
    return w[:-1] + _A[w[-1]] + "す" if len(w) > 1 and w[-1] in _A else None


E_ROW = "えけげせぜてでねべぺめれ"


# e.prt of each entry _get returned (tools/build_jmdict.py, user_version 2): bit 2 a verb or -い adjective, bit 4 a
# suffix or counter, bit 8 only an auxiliary. ponytail: grows with every entry looked up (a few thousand); key on the entry id if it matters
FLAGS = {}


def _new(db):
    """A db with the bits: one built before them (user_version 0) has none, and then nothing is filtered."""
    return db.execute("pragma user_version").fetchone()[0] >= 2


def _inflects(db, h):
    """Whether an undone ending may land on h: よい is 良い, not よう (a noun) by the stem rule."""
    return not _new(db) or bool(FLAGS.get((h["word"], h["reading"], h["meaning"]), 2) & 2)


# after a number (3|日, 10|分): JMdict tags counters too unevenly (度 たび is one, 杯 はい isn't). The plain reading,
# before any sound change (3本 is さんぼん, shown as ほん)
COUNTERS = {"日": "か", "月": "がつ", "分": "ふん", "人": "にん", "時": "じ", "年": "ねん", "度": "ど", "回": "かい",
            "本": "ほん", "杯": "はい", "歳": "さい", "枚": "まい", "円": "えん", "個": "こ", "階": "かい", "番": "ばん",
            "台": "だい", "週": "しゅう", "秒": "びょう", "冊": "さつ", "匹": "ひき", "頭": "とう", "件": "けん", "軒": "けん",
            "点": "てん", "位": "い", "割": "わり", "倍": "ばい", "号": "ごう", "名": "めい", "代": "だい", "時間": "じかん",
            "目": "め", "期": "き", "条": "じょう", "項": "こう", "章": "しょう", "通": "つう", "社": "しゃ", "校": "こう"}


def _suffix_first(hits, digit=False):
    """法律|上 is じょう: after a noun a lone kanji reads as its suffix. After a number, its counter reading (5|人 にん)."""
    if digit:
        return sorted(hits, key=lambda h: h["reading"] != COUNTERS.get(h["word"]))
    return sorted(hits, key=lambda h: not FLAGS.get((h["word"], h["reading"], h["meaning"]), 0) & 4)


def _transitive(cands, text, rank):
    """進めて is 進める, not 進む made potential. An e-row verb spelled as text starts (進め|る) goes first when it is
    about as common as its godan partner (進む): a transitive pair. A potential is far rarer (言える is 20 times
    rarer than 言う), so 書けて stays 書く. Passives and causatives (呼ばれ, 困らせ) never count."""
    out = set()
    for h in cands:
        w = h["word"]
        if len(w) < 3 or w[-1] != "る" or w[-2] not in E_ROW or not text.startswith(w[:-1]) or re.search("(?:[あかがさたなばまらわ][れせ]|れ)る$", w):
            continue
        r = rank.get(w)
        if r and any(g["word"][0] == w[0] and g["word"] != w and rank.get(g["word"]) and r <= 3.3 * rank[g["word"]] for g in cands):
            out.add(w)
    return out


# a past form or a passive (来た, やった, 呼ばれる, 見られる), not an adverb in て (改めて) or a verb of its own (現れる)
ENDS = re.compile("(?:(?<=[^ぁ-ゖ])た|(?<=[っんい])[ただ]|(?<=[㐀-鿿][えけせてねべめれげ])た|(?<![生産分][まか])(?<=[わかがさたなばまら])れる|られる)$")


def _verbs(db, text, bases, rank):
    """The dictionary forms text undoes to (verbs and adjectives in the dictionary), closest and most common first."""
    out = []
    for b in [b for b in bases[:12] if isinstance(b, str) and b and b != text]:
        out += [h for h in _get(db, b[:20], 10) if h["word"][-1:] == b[-1:] and not h.get("particle") and h not in out
                and _inflects(db, h)]
    return sorted(out, key=lambda h: rank.get(h["word"], 10 ** 9))


def _with_wo(bases):
    """Casual speech drops を: 二の足踏む is 二の足を踏む. Each place a kanji verb follows a noun, with を put back."""
    out = []
    for b in bases[:4]:
        for i in range(2, min(len(b), 10) - 1):
            if ONE_KANJI.match(b[i]) and b[i - 1] not in "をがはにでともの":
                out.append(b[:i] + "を" + b[i:])
    return out


CORE = set("がをはにでともへかよねわぞさのて")
SMALL = set("ゃゅょぁぃぅぇぉゎャュョァィゥェォヮー")  # a text never ends before one: が|ちょっと is not がち (apt to)
HIRA = re.compile("[ぁ-ゖ]+")
NUMERAL = re.compile("[0-9０-９〇一二三四五六七八九十百千万何数幾]")
HELPER = re.compile("(?:し[まてたな]|さ[せれ]|す[るれ]|いた[しす])")  # する and いたす after a verb stem
# 抑え, 深く, 問い合わせ: one or two kana after the last kanji (not 改めて, 知らない, 食べたい, 楽しい)
STEMLIKE = re.compile("[㐀-鿿々](?!ない$|たい$|しい$)[ぁ-ゖ]?(?:[いきしちにひびみりぎじえけせねべめれげ]|く)$")
NOUN_NEXT = set("をがはのにもでとへやかね。」』）!?！？") | {""}  # 考えを, 多くの, 備え。: the word as written
# and after a stem: 構えだ, お変わりなく, 支払済みまで, 受け入れ拡大, 及び懲戒 (a verb goes on in kana or after 、)
AS_NOUN = re.compile("$|[をがはのにもでとへやかねなだ。」』）!?！？]|まで|より|じゃ|って|しか|さえ|ばかり|くらい|ぐらい|ほど|なんて|など|だけ|こそ")
NOUN2 = re.compile("[㐀-鿿々]{2}")  # a kanji noun after a stem (受け入れ拡大), not a verb (示し得る, 守り続け)
CONT = re.compile("(?:かっ|かろ|けれ|く[てな]|る|れ[るたてば]|っ[たて]|ん[だで])")  # the rest of a word that was cut: しかな|かった  # particles that stay particles: 猫は|いない is not はいる
CONJ = re.compile("(?:て|で|た|だ|ない|なかった|なく|ず|ぬ|ます|ました|ません|たら|れば|よう|ろう|たい|れる|く)$")
GREETINGS = ("今日は", "今晩は")  # written like a word + は, which is what they usually are mid-sentence


def scan_lookup(scan, own, path=None, rank=None, past=0):
    """Read-ahead lookup, Yomitan style. scan: [[text, [dictionary forms]], ...] from lookup.js, every start of the
    sentence from the tapped word on, longest first. Returns (text, hits) for the longest one that is a word, or None.
    Per length: the word as written wins; else its dictionary forms (持ってる is 持つ) and matches on the reading,
    particles first (の is the particle, not 乗る), then the most common (rank: {word: rank}, freq.table()).
    A reading match never runs past the tapped kana word: in 堀さんが, さん is not 参賀 (さんが).
    past: only texts longer than this count (a scan from the start of a compound: 心|細かった must reach past 心)."""
    scan = [s for s in scan if isinstance(s, list) and len(s) == 2 and isinstance(s[0], str) and isinstance(s[1], list)]
    rank = rank or {}
    try:
        db = sqlite3.connect(pathlib.Path(path or PATH).as_uri() + "?mode=ro", uri=True)
    except sqlite3.Error:
        return None
    try:
        full = scan[0][0] if scan else ""
        # a tapped particle stays the particle: の in のこと doesn't read on into のこ(る)
        stop = own if KANA.fullmatch(full[:own]) and any(h.get("particle") for h in _get(db, full[:own], 10)) else 99
        # な|って, い|ない: the segmenter cuts kana verbs, and な, い, し are particles too. Past one such letter (not
        # が, を, は...) the read-ahead goes on when the longer text ends like a verb form (なって is なる) or is a common word (なに)
        loose = stop == own == 1 and full[:1] not in CORE
        for text, bases in scan[:16]:
            text = text[:16]
            if len(text) <= past:
                break
            if full[len(text):len(text) + 1] in SMALL:
                continue
            # a lone kanji inside a longer kanji run is not that word: 古賀 (a name) is not 古 (いにしえ)
            if len(text) == 1 and ONE_KANJI.match(text) and ONE_KANJI.match(full[1:2] or " "):
                continue
            hits = _get(db, text, 10)
            # a common word, and common in this kana spelling too: なに is 何, but てい is not 体 (in している)
            common = loose and len(text) > 1 and rank.get(text, 10 ** 9) < 20000 \
                and [h for h in hits if _hira(h["reading"]) == text and rank.get(h["word"], 10 ** 9) < 3000]
            if len(text) > stop and not any(h["word"] == text for h in hits):  # のに, のです: whole words still go
                if not (common or loose and CONJ.search(text)):
                    continue
                hits = common or hits
            # いたずら|にしたって: before した/して/せよ the に is grammar, so the tapped plain word wins
            if text[-1:] == "に" and len(text) - 1 <= own and full[len(text):len(text) + 1] in ("し", "せ", "す"):
                plain = _get(db, text[:-1], 10)
                if plain:
                    return text[:-1], (plain + [h for h in hits if h not in plain])[:4]
            # 今日|は雨: with more sentence after it, the は is the particle, not こんにちは. Only the greetings: 誰も, 急に,
            # 確かに are words of their own (the punctuation ends full, so 今日は。 is still the greeting)
            if text in GREETINGS and len(text) == own + 1 and len(full) > len(text):
                continue
            # 彼|の is he + の, not 彼の (あの, a rare spelling): a kanji word and the particle の, unless that is common
            if len(text) == own + 1 and text[-1] == "の" and ONE_KANJI.match(text) and rank.get(text, 10 ** 9) > 20000 \
                    and rank.get(text[:-1], 10 ** 9) < 20000:  # 其の stays: 其 alone is no everyday word
                continue
            # past a tapped kana word, a rare word that stops inside the next one is no answer: 夜しか|なかった is not
            # しかな (I wish) + かった
            if len(text) > own and HIRA.fullmatch(full[:own]) and CONT.match(full[len(text):]) \
                    and any(h["word"] == text for h in hits) \
                    and not any(rank.get(h["word"], 10 ** 9) < 20000 for h in hits if h["word"] == text):
                continue
            if any(h["word"] == text or h.get("casual") for h in hits):
                exact = sorted(hits, key=lambda h: h["word"] != text)
                rare = not any(rank.get(h["word"], 10 ** 9) < 20000 for h in exact if h["word"] == text)
                # 説明し|ます is 説明 + する, not 説き明かし; 私か|ら is 私 + から, not ひそか: a rare word that is a common
                # one plus one kana, with more kana after it, gives way to the common one (kept second)
                if rare and len(text) > 1 and ONE_KANJI.match(text) and text[-1] in "しすかい" \
                        and (full[len(text):len(text) + 1] or " ") in "まてたなよらるれろずさ":
                    short = [h for h in _get(db, text[:-1], 10) if rank.get(h["word"], 10 ** 9) < 20000]
                    if short:
                        return text[:-1], (short[:2] + exact)[:4]
                # 来た is 来る before "all right!", やった is やる before "hooray": a conjugated verb with an entry of its own
                if rare and ONE_KANJI.match(text) and ENDS.search(text):  # kana しまった, やった, たった are more often the word itself
                    verbs = _verbs(db, text, bases, rank)
                    if verbs:
                        return text, (verbs[:2] + [h for h in exact if h not in verbs])[:4]
                # 抑え|つつ is 抑える and 深く|関与 is 深い: a stem or -く form used as a verb or adjective (no particle or
                # full stop after it) lists the dictionary form first, and the word as written (抑え, a weight) second
                after = full[len(text):]
                if ONE_KANJI.match(text) and STEMLIKE.search(text) and not AS_NOUN.match(after) \
                        and not (text[-1] != "く" and NOUN2.match(after)):
                    # only a verb more common than the word as written: 好き, 及び and 締め切り stay themselves
                    top = min([rank.get(h["word"], 10 ** 9) for h in exact if h["word"] == text] or [10 ** 9]) \
                        if text[-1] != "く" else 10 ** 9  # 早く来て is 早い: no guard for an -く form
                    verbs = [h for h in _verbs(db, text, bases, rank) if rank.get(h["word"], 10 ** 9) < min(top, 50000)]
                    verbs.sort(key=lambda h: h["word"] != text + "る")  # 入れ、 is 入れる, not 入る
                    if verbs:
                        return text, (verbs[:2] + [h for h in exact if h not in verbs])[:4]
                # やったこと is やる, but やった！ and たった一人 are words of their own: only the everyday kana verbs
                # (やる, いる, くる, ある), and not before a full stop or comma
                nxt = full[len(text):len(text) + 1]
                if KANA.fullmatch(text) and ENDS.search(text) and nxt and nxt not in "、。！？!?…」』）":
                    verbs = [h for h in _verbs(db, text, bases, rank)
                             if any(rank.get(b, 10 ** 9) < 200 for b in bases[:12] if b == _hira(h["reading"]))]
                    if verbs:
                        return text, (verbs[:2] + [h for h in exact if h not in verbs])[:4]
                return text, exact[:4]
            if len(text) > own and KANA.fullmatch(text) and not common:
                hits = []
            # inside a tapped kana word, a shorter reading match is no answer: にわたり is not 庭 (にわ) + たり
            if len(text) < own and KANA.fullmatch(full[:own]):
                hits = [h for h in hits if h["word"] == text]
            seen, cands = set(), []
            # a dictionary form keeps its ending in the written word: ないんだ undone to ないぶ is not 内部
            bases = [b for b in bases[:12] if isinstance(b, str) and b]
            # 悔いなき is 悔いなし: a classical -し word may be an expression, with no verb bit
            forms = [h for b in bases + _with_wo(bases) for h in _get(db, b[:20], 10) if h["word"][-1:] == b[-1:] and not h.get("particle")
                     and (_inflects(db, h) or text[-1:] == "き" and h["word"][-1:] == "し")]
            for h in forms + hits:
                if (h["word"], h["reading"]) not in seen:
                    seen.add((h["word"], h["reading"]))
                    cands.append(h)
            # past a tapped kana word into する or いたす, a rare verb is no answer: おかけしました is かける, not かけす (a jay)
            if rank and cands and len(text) > own and KANA.fullmatch(text) and HELPER.match(full[own:]) \
                    and not any(rank.get(h["word"], 10 ** 9) < 20000 for h in cands):
                continue
            if cands:
                # 減らされた is 減らす made passive, not 減る made to: when the す-verb is a word too, it goes first
                words = {h["word"] for h in cands}
                # 進めて is 進める, not 進む made potential: the dictionary form closest to the written word first
                ichi = _transitive(cands, text, rank)
                # 得なかった is え-, only 得る itself is read うる
                # しるし|として, おそれ|のある: before a particle, a word spelled so goes before a verb undone to it
                # not when a basic verb is in play: なくした|かぎ is する, not 下
                noun = KANA.fullmatch(text) and full[len(text):len(text) + 1] in "のをがはとも" \
                    and not any(rank.get(h["word"], 10 ** 9) < 200 for h in forms)
                cands.sort(key=lambda h: (not h.get("particle"), bool(noun) and _hira(h["reading"]) != _hira(text),
                                          bool(FLAGS.get((h["word"], h["reading"], h["meaning"]), 0) & 8),  # よう after 良い
                                          _su(h["word"]) in words, h["word"] not in ichi,
                                          h["reading"] == "うる" and text != "得る",
                                          rank.get(h["word"], 10 ** 9)))
                # いたずらに is also a word, but before した/して/せよ the に is grammar: plain word first
                plain = text[-1:] == "に" and len(text) > 2 and full[len(text):len(text) + 1] in ("し", "せ", "す") \
                    and _get(db, text[:-1])
                return text, ((plain or []) + cands)[:4]
        return None
    except sqlite3.Error:
        return None
    finally:
        db.close()


def tap_lookup(surface, tail="", bases=(), scan=(), scan0=(), skip=0, glue=False, path=None, rank=None, cuts=()):
    """What a tap or drag in lookup.js finds: (text, hits), or hits, or []. First the read-ahead from the compound the
    tapped word ends (心|細かった is 心細い) or the kanji word it's glued to, then from the tapped word itself, then the
    old tail-and-forms guess. glue (kana left after a kanji word, 恐ろし|かっ): only when the two are that word conjugated
    (恐ろしかった is 恐ろしい), not a longer phrase it happens to start (言っとく|けど stays けど)."""
    # the compound must reach over the tapped word's kanji: 本|症例 is not 本症 (this disease) + 例
    kanji = len(re.match("[㐀-鿿々]*", surface).group()) if isinstance(surface, str) else 0
    # a kana piece (な|まけ|て) is read as part of the whole only when the whole covers all of it: ない|です is not ないで
    if isinstance(surface, str) and KANA.fullmatch(surface or " "):
        kanji = len(surface)
    first = isinstance(scan0, list) and isinstance(skip, int) and 0 < skip < 16 \
        and scan_lookup(scan0, skip + len(surface), path=path, rank=rank, past=skip + max(kanji, 1) - 1)
    if first and glue and all(h["word"] == first[0] for h in first[1]):
        first = None
    whole = scan0[0][0] if isinstance(scan0, list) and scan0 and isinstance(scan0[0], list) and isinstance(scan0[0][0], str) else ""
    # もう|した is もう + する, not 申す; また|した is not 股下: a kana run that starts with an everyday word of its own
    # (a word written in kana, and more common than what the run makes: なま|け|て is still 怠ける, かえり|たい 帰る)
    head = whole[:skip] if isinstance(skip, int) else ""
    if first and KANA.fullmatch(surface or " ") and len(head) > 1 and rank and rank.get(head, 10 ** 9) < 5000 \
            and any(h["word"] == head for h in lookup(head, path=path)) \
            and min(rank.get(h["word"], 10 ** 9) for h in first[1]) > rank[head]:
        first = None
    # 政府|関係|者: no 政府関係者, so read from a later start too (関係者). The forms only change a word's end, so they
    # hold for the shorter text as well
    starts = [j for j in (cuts if isinstance(cuts, (list, tuple)) else ()) if isinstance(j, int) and 0 < j < skip]
    for j in (starts if not first and not glue and isinstance(skip, int) and ONE_KANJI.match(surface or " ") else ()):
        # only at a piece's start (食事|前 is not 事前) where a kanji run was cut (政府|関係), never in a verb (評価し|得る)
        if not (ONE_KANJI.match(whole[j - 1:j]) and ONE_KANJI.match(whole[j:j + 1])) or NUMERAL.match(whole[j - 1:j]):
            continue  # nor after a number: 三|人|目 is a count, not 人目 (ひとめ)
        sub = [[t[j:], [b[j:] for b in bs if isinstance(b, str) and len(b) > j]]
               for t, bs in scan0 if isinstance(t, str) and isinstance(bs, list) and len(t) > j]
        first = sub and scan_lookup(sub, skip - j + len(surface), path=path, rank=rank, past=skip - j + max(kanji, 1) - 1)
        if first:
            break
    own = isinstance(scan, list) and scan_lookup(scan, len(surface), path=path, rank=rank)
    # 雨|が降る: a phrase that runs on past a particle also lists the tapped word itself, last (to rain, then rain), so
    # a card that teaches 雨 can put it first (lookup in __init__). Never first: 分|かりません is 分かる, 気をつけて the phrase
    if own and isinstance(surface, str) and not KANA.fullmatch(surface or " ") and len(own[0]) > len(surface) \
            and own[0][len(surface)] in CORE and (alone := [h for h in lookup(surface, path=path) if h["word"] == surface]):
        own = own[0], own[1][:3] + [h for h in alone[:1] if h not in own[1]]
    if first and own and not glue and len(own[0]) > 1 and ONE_KANJI.match(surface):  # 疫学|調査, not い|けない
        if len(re.match("[㐀-鿿々]*", own[0]).group()) > 1 and len(own[0]) >= len(surface):
            # 疫学|調査: a whole word was tapped, so it comes first and the compound it ends second
            first = own[0], (own[1][:3] + [h for h in first[1][:1] if h not in own[1]])[:4]
        else:
            # 関係|者, 追い|込まれて: the piece alone is a suffix or half a verb, so the compound first, the piece after
            first = first[0], (first[1] + [h for h in own[1][:1] if h not in first[1]])[:4]
    # 法律|上 with no word 法律上: the piece reads as a suffix (じょう, not うえ)
    if not first and own and isinstance(skip, int) and skip > 0 and len(own[0]) == 1 == len(surface) and ONE_KANJI.match(surface) \
            and scan0 and isinstance(scan0[0], list) and re.match("[㐀-鿿々0-9０-９]", str(scan0[0][0])[skip - 1:skip]):
        own = own[0], _suffix_first(own[1], bool(NUMERAL.match(str(scan0[0][0])[skip - 1:skip])))
    found = first or own
    # ご査収: the honorific prefix alone is no answer for a longer tapped word, so read on from the word after it
    # を通じて, に関する, もかかわらず: the segmenter keeps a particle on the word after it. When the read-ahead finds
    # only that particle, read on from the word after it (a one-letter answer there is no better)
    lead = found and len(found[0]) == 1 and found[0] in PREFIX + LEAD and isinstance(surface, str) and len(surface) > 1 and surface[0] == found[0]
    if lead:
        rest = [[t[1:], [b[1:] for b in bs if isinstance(b, str) and b[:1] == found[0]]] for t, bs in
                (s for s in scan if isinstance(s, list) and len(s) == 2 and isinstance(s[0], str) and isinstance(s[1], list))
                if len(t) > 1]
        more = scan_lookup(rest, len(surface) - 1, path=path, rank=rank)
        if more and (found[0] in PREFIX or len(more[0]) > 1):
            found = more
    found = found or lookup(surface, tail, bases, path=path)
    # 先生 read シーサン (Chinese for man): a kanji word's katakana reading only when it has no other
    hits = found[1] if isinstance(found, tuple) else found
    hira = {h["word"] for h in hits if not KANA.fullmatch(h["word"]) and not re.search("[ァ-ヺ]", h["reading"])}
    keep = [h for h in hits if not (h["word"] in hira and re.fullmatch("[ァ-ヺー]+", h["reading"]))]
    return (found[0], keep) if isinstance(found, tuple) else keep


PREFIX = "ごお御"
LEAD = "をにがでとはもへの"  # の通り is 通り


# <furigana> readings over a sentence's kanji (lesson cards: lookup.js asks, from the same match a tap shows)
KANJI = re.compile("([㐀-鿿々〆ヶ]+)")


def _hira(s):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)


def align(text, word, reading):
    """Readings over the kanji runs of text (as written, maybe conjugated), from its dictionary word and reading:
    ("差し上げます", "差し上げる", "さしあげる") -> [(0, 1, "さ"), (2, 1, "あ")] as (start, length, reading).
    [] when they don't line up (other kanji, or a reading the kana in the word can't split)."""
    parts = KANJI.split(word)  # odd pieces are kanji runs
    runs = parts[1::2]
    if not runs or [m.group() for m in KANJI.finditer(text)] != runs:
        return []
    rx = "".join("(.+?)" if i % 2 else re.escape(_hira(p)) for i, p in enumerate(parts))
    m = re.fullmatch(rx, _hira(reading))
    if not m:
        return []
    return [(t.start(), len(t.group()), r) for t, r in zip(KANJI.finditer(text), m.groups())]


def furigana(units, path=None, rank=None):
    """units: [{a: where the scan starts in the sentence, scan: as for scan_lookup}] -> [[start, length, reading]],
    the first dictionary hit that lines up with the text it matched. Overlaps are lookup.js's to sort out."""
    out = []
    for u in units[:40]:
        if not isinstance(u, dict) or not isinstance(u.get("a"), int) or not isinstance(u.get("scan"), list):
            continue
        r = scan_lookup(u["scan"], 1, path=path, rank=rank)
        if not r:
            continue
        text, hits = r
        if u.get("after") and len(text) == 1 and ONE_KANJI.match(text):
            hits = _suffix_first(hits, u.get("after") == "digit")
        for h in hits:
            al = align(text, h["word"], h["reading"])
            if al:
                out += [[u["a"] + s, n, rd] for s, n, rd in al]
                break
    return out
# </furigana>
