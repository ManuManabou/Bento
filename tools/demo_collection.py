"""The made-up learner behind the README pictures: nine months of Japanese, a bit of Chinese since August, and a
few tasters of other languages. One collection, so every picture tells the same story.

Run with Anki's own Python library (pip install anki==<your Anki version>), with Anki closed:
    python -X utf8 tools/demo_collection.py "<Anki base folder>/<profile>/collection.anki2"
The file must not exist yet. Then add the profile in Anki (or open it with anki -p <profile>)."""
import datetime as dt
import pathlib
import random
import sqlite3
import sys

from anki.collection import Collection

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "helper"))
import starter  # noqa: E402  (pure: makes the Bento note type)

random.seed(23)
TODAY = dt.date.today()  # run it on the day you take the pictures
STREAK_FROM = dt.date(2026, 11, 10)  # the last day off was the 9th
HOLIDAY = (dt.date(2026, 7, 13), dt.date(2026, 7, 21))
jd = sqlite3.connect(REPO / "helper" / "data" / "jmdict.db")


def gloss(word):
    r = jd.execute("select k.reading, e.meaning from k join e on k.id=e.id where k.key=? order by k.rank limit 1",
                   (word,)).fetchone()
    if not r or not r[1]:
        return None
    mean = "; ".join(r[1].split("|")[0].split(";")[:3]).strip()
    return f"{word} （{r[0]}）＝ {mean}" if r[0] and r[0] != word else f"{word} ＝ {mean}"


# ---- Japanese sentences: (front, back words); a back string is used as is
SENT = [
    # The hero: 雨 and 降 known, 傘 new (no tile yet, so tapping it adds one), ～ほうがいい new grammar
    ("雨が降りそうだから、傘を<b>持っていった</b>ほうがいいよ。", ["持つ"]),
    ("その<b>映画</b>を見たことがある。", ["映画"]),
    ("駅に着いたら<b>電話</b>してね。", "Call me when you get to the station.<br>電話 （でんわ）＝ telephone call; phone call"),  # the before/after: 着 is new (not bold: a bold verb stem reads ちゃく)
    ("猫が<b>窓</b>のそばで寝ている。", ["窓"]),  # the languages picture's Japanese row
    # the advanced learners picture: tap いかん (four N1 grammar points; the pop-up opens below the last line)
    ("未曾有の不況下にあって、会社の<b>存続</b>はおろか従業員の生活すら、交渉の結果いかんで決まる。",
     "In an unprecedented slump, not just the company's survival but even its staff's livelihoods hang on how the talks turn out.<br>存続 （そんぞく）＝ continuation; continued existence"),
    ("駅<b>まで</b>歩いて十分くらいかかる。", "まで ＝ until; as far as"),
    ("彼は<b>約束</b>を守る人だと思う。", ["約束"]),
    ("嬉しくて<b>眠れ</b>なかった。", ["眠る"]),
    ("もう<b>諦め</b>たんだ。", ["諦める"]),
    ("明日は早く<b>起き</b>なければならない。", ["起きる"]),
    ("週末は家で<b>ゆっくり</b>したい。", ["ゆっくり"]),
    ("この<b>店</b>のパンはいつも売り切れだ。", ["店"]),
    ("電車が<b>遅れ</b>て、会議に間に合わなかった。", ["遅れる"]),
    ("冷蔵庫に<b>牛乳</b>がもうない。", ["牛乳"]),
    ("窓を<b>開け</b>てもいいですか。", ["開ける"]),
    ("昨日は<b>疲れ</b>て、すぐ寝た。", ["疲れる"]),
    ("駅の<b>近く</b>に新しいカフェができた。", ["近く"]),
    ("彼女は<b>料理</b>がとても上手だ。", ["料理"]),
    ("来年、日本に<b>留学</b>するつもりです。", ["留学"]),
    ("子供の頃、よくこの川で<b>泳い</b>だ。", ["泳ぐ"]),
    ("財布を家に<b>忘れ</b>てきた。", ["忘れる"]),
    ("風邪を<b>引い</b>たみたい。", ["引く"]),
    ("休みの日は<b>たいてい</b>寝ている。", ["大抵"]),
    ("その話は<b>初めて</b>聞いた。", ["初めて"]),
    ("部屋を<b>片付け</b>なさい。", ["片付ける"]),
    ("試験に<b>合格</b>して、ほっとした。", ["合格"]),
    ("猫が<b>机</b>の上で寝ている。", ["机"]),
    ("今日は<b>暑く</b>て何もしたくない。", ["暑い"]),
    ("彼の<b>説明</b>はわかりやすかった。", ["説明"]),
    ("新しい<b>仕事</b>にはもう慣れた？", ["仕事"]),
    ("朝ごはんを<b>抜く</b>のは体に悪いよ。", ["抜く"]),
    ("山の上から見た<b>景色</b>が忘れられない。", ["景色"]),
    ("友達に<b>誘わ</b>れて、コンサートに行った。", ["誘う"]),
    ("宿題を<b>手伝っ</b>てくれてありがとう。", ["手伝う"]),
    ("道に<b>迷っ</b>てしまった。", ["迷う"]),
    ("母から<b>荷物</b>が届いた。", ["荷物"]),
    ("夜中に<b>地震</b>があって目が覚めた。", ["地震"]),
    ("鍵を<b>なくし</b>たかもしれない。", ["無くす"]),
    ("彼は<b>黙っ</b>て部屋を出ていった。", ["黙る"]),
    ("この<b>辺</b>は夜になると静かだ。", ["辺"]),
    ("雪で<b>道</b>が滑りやすくなっている。", ["道"]),
    ("学校には自転車で<b>通っ</b>ている。", ["通う"]),
    ("毎晩<b>日記</b>をつけている。", ["日記"]),
    ("写真を<b>撮っ</b>てもらえますか。", ["撮る"]),
    ("彼は<b>きっと</b>来ると思う。", ["きっと"]),
    ("隣の<b>犬</b>が一晩中吠えていた。", ["犬"]),
    ("<b>泥棒</b>に自転車を盗まれた。", ["泥棒"]),
    ("来週の<b>予定</b>はまだ決まっていない。", ["予定"]),
    ("子供たちが<b>公園</b>で遊んでいる。", ["公園"]),
    ("引っ越しの<b>準備</b>で忙しい。", ["準備"]),
    ("何度<b>電話</b>しても出ない。", ["電話"]),
    ("お<b>土産</b>に抹茶のお菓子を買った。", ["土産"]),
    ("彼女の<b>笑顔</b>を見ると元気になる。", ["笑顔"]),
    ("日曜日なのに<b>会社</b>に行かなきゃ。", ["会社"]),
    ("道が<b>混ん</b>でいて、一時間もかかった。", ["混む"]),
    ("この<b>薬</b>を飲めば、すぐ治るよ。", ["薬"]),
    ("なんか<b>後押し</b>してくれてる。", ["後押し"]),
    ("ペースは<b>乱され</b>たが<b>追いつい</b>たぞ。", ["乱す", "追い付く"]),
]
GRAMMAR = [
    ("音楽を<b>聞きながら</b>勉強する。", "～ながら ＝ while doing"),
    ("このラーメンは<b>辛すぎる</b>。", "～すぎる ＝ too much"),
    ("ここで写真を<b>撮ってはいけません</b>。", "～てはいけない ＝ must not"),
    ("空が暗い。雨が<b>降りそうだ</b>。", "～そうだ ＝ looks like it will"),
    ("日本語が<b>話せるようになった</b>。", "～ようになる ＝ come to be able to"),
    ("明日はたぶん<b>雨だろう</b>。", "～だろう ＝ probably"),
    ("彼は<b>来ないかもしれない</b>。", "～かもしれない ＝ might"),
    ("宿題を<b>してから</b>遊びに行く。", "～てから ＝ after doing"),
    ("毎日歩く<b>ようにしている</b>。", "～ようにしている ＝ make a point of"),
    ("試験の<b>ために</b>勉強している。", "～ために ＝ for; in order to"),
    ("いつか北海道に<b>行きたい</b>。", "～たい ＝ want to"),
    ("ケーキを全部<b>食べてしまった</b>。", "～てしまう ＝ end up doing; finish"),
    ("先生に<b>褒められた</b>。", "～られる ＝ passive"),
    ("窓を<b>開けてください</b>。", "～てください ＝ please do"),
    ("もう<b>帰らなければならない</b>。", "～なければならない ＝ must"),
    ("<b>読めば読むほど</b>面白くなる。", "～ば～ほど ＝ the more ... the more"),
    ("電気を<b>つけたまま</b>寝てしまった。", "～たまま ＝ leaving as it is"),
]
CHINESE = [
    ("这个<b>周末</b>你有空吗？", "Are you free this weekend?"), ("我<b>喜欢</b>喝茶。", "I like drinking tea."),
    ("我在<b>学习</b>中文。", "I'm learning Chinese."), ("他是我的<b>朋友</b>。", "He's my friend."),
    ("今天<b>天气</b>很好。", "The weather's nice today."), ("我<b>想</b>去北京。", "I want to go to Beijing."),
    ("你<b>吃饭</b>了吗？", "Have you eaten?"), ("<b>现在</b>几点？", "What time is it now?"),
    ("我的<b>手机</b>没电了。", "My phone's flat."), ("这本<b>书</b>很有意思。", "This book is interesting."),
    ("我们<b>明天</b>见。", "See you tomorrow."), ("她<b>会</b>说三种语言。", "She can speak three languages."),
    ("我<b>家</b>有四口人。", "There are four people in my family."), ("这件衣服太<b>贵</b>了。", "This is too expensive."),
    ("<b>医院</b>在哪儿？", "Where's the hospital?"), ("我不<b>知道</b>。", "I don't know."),
    ("他<b>每天</b>跑步。", "He runs every day."), ("我们去<b>商店</b>吧。", "Let's go to the shop."),
    ("<b>猫</b>在椅子上睡觉。", "The cat is sleeping on the chair."), ("请<b>坐</b>。", "Please sit down."),
]
TASTERS = {
    "Korean": [("오늘 <b>날씨</b>가 좋아요.", "The weather is nice today."), ("저는 <b>한국어</b>를 공부해요.", "I study Korean."),
               ("<b>커피</b> 한 잔 주세요.", "One coffee, please."), ("<b>화장실</b>이 어디예요?", "Where's the toilet?"),
               ("내일 <b>친구</b>를 만나요.", "I'm meeting a friend tomorrow.")],
    "Russian": [("Он живёт в большом <b>городе</b>.", "He lives in a big city."), ("Это моя <b>книга</b>.", "This is my book."),
                ("Я <b>люблю</b> чай.", "I love tea."), ("Где <b>вокзал</b>?", "Where's the station?"),
                ("Сегодня <b>холодно</b>.", "It's cold today.")],
    "Spanish": [("El <b>libro</b> está en la mesa.", "The book is on the table."), ("Quiero un <b>café</b>, por favor.", "A coffee, please."),
                ("¿Dónde está la <b>playa</b>?", "Where's the beach?"), ("Mi <b>hermana</b> vive en Madrid.", "My sister lives in Madrid."),
                ("Hace mucho <b>calor</b> hoy.", "It's really hot today.")],
}

# ---- build
path = pathlib.Path(sys.argv[1])
assert not path.exists(), f"{path} already exists"
path.parent.mkdir(parents=True, exist_ok=True)
col = Collection(str(path))
start = dt.date(2026, 3, 2)
col.db.execute("update col set crt=?", int(dt.datetime(2026, 3, 1, 4).timestamp()))
col.close()
col = Collection(str(path))
mid = starter.note_type(col)
model = col.models.get(mid)
col.set_config(starter.WELCOMED, True)
conf = col.decks.config_dict_for_deck_id(1)
conf["new"]["perDay"], conf["rev"]["perDay"], conf["newMix"] = 10, 9999, 1
col.decks.update_config(conf)


def deck(name, lang=None):
    did = col.decks.id(name)
    if lang is not None:
        col.set_config(starter.decks.LANG + str(did), lang)
    return did


plan = []  # (card id, first study day, deck tag)


def add(did, front, back, first, tag):
    n = col.new_note(model)
    n["Front"], n["Back"] = front, back
    col.add_note(n, did)
    plan.append((n.cards()[0].id, first, tag))


ja = deck("Japanese", "Japanese")
core = deck("Japanese::Core 2k")
words = [l.split("\t")[1] for l in (REPO / "helper/data/jlpt.tsv").read_text(encoding="utf-8").splitlines()
         if l.split("\t")[0] in ("N5", "N4", "N3")]
n = 0
for w in words:
    g = gloss(w)
    if g and n < 2000 and not set(w) & set("傘着"):  # the hero's and the before/after's new kanji
        add(core, f"<b>{w}</b>", g, start + dt.timedelta(days=n // 5), "core")  # N5, N4, then some N3 not started yet
        n += 1
sent = deck("Japanese::Sentences")
for i, (f, b) in enumerate(reversed(SENT)):  # the hero last, so it's the newest
    back = b if isinstance(b, str) else "<br>".join(filter(None, map(gloss, b)))
    add(sent, f, back, dt.date(2026, 5, 4) + dt.timedelta(days=i * 3), "sent")
gram = deck("Japanese::Grammar")
for i, (f, b) in enumerate(GRAMMAR):
    add(gram, f, b, dt.date(2026, 4, 6) + dt.timedelta(days=i * 12), "gram")
zh = deck("Chinese", "Chinese")
for i, (f, b) in enumerate(CHINESE):
    add(zh, f, b, dt.date(2026, 8, 10) + dt.timedelta(days=i * 6), "zh")
deck("Tasters", "")
for lang, cards in TASTERS.items():
    did = deck("Tasters::" + lang, lang)
    for i, (f, b) in enumerate(cards):
        add(did, f, b, dt.date(2026, 11, 16) + dt.timedelta(days=i * 4 + len(lang)), "taste:" + lang)
d = col.decks.get(col.decks.id("Tasters"))
d["collapsed"] = d["browserCollapsed"] = True
col.decks.save(d)

# ---- nine months of reviews, simulated day by day
days_off = {start + dt.timedelta(days=i) for i in range((STREAK_FROM - start).days) if random.random() < .06}
days_off |= {HOLIDAY[0] + dt.timedelta(days=i) for i in range((HOLIDAY[1] - HOLIDAY[0]).days)}
days_off |= {start + dt.timedelta(days=i) for i in range(20, (STREAK_FROM - start).days, 30)}  # so today's streak is the longest
days_off.add(STREAK_FROM - dt.timedelta(days=1))
state = {}  # cid -> [due date, ivl, reps, lapses]
rlog = []
first_of = {}  # tag -> its first card: the one each language picture opens
for cid, first, tag in plan:
    first_of.setdefault(tag, cid)
s0 = [p[2] for p in plan].index("sent") + len(SENT)
hero, film, station, cat, hard = (plan[s0 - i][0] for i in (1, 2, 3, 4, 5))
showcase = {hero, film, station, cat, hard} | {c for t, c in first_of.items() if t == "zh" or t.startswith("taste")}
readings = {c for t, c in first_of.items() if t in ("zh", "taste:Korean", "taste:Russian")}
MOOD = {m: random.uniform(.7, 1.4) for m in range(1, 13)}  # some months go better than others
day = start
while day < TODAY:
    if day not in days_off:
        t = dt.datetime.combine(day, dt.time(19, 0)) + dt.timedelta(minutes=random.randint(-120, 120))
        todo = sorted((c for c, s in state.items() if s[0] <= day), key=lambda c: state[c][0])[:150]  # a big day, not a backlog in one go
        if len(todo) < 120:
            todo += [c for c, f, _ in plan if f <= day and c not in state][:12]
        random.shuffle(todo)
        for c in todo:
            t += dt.timedelta(seconds=random.randint(5, 14))
            ms = int(t.timestamp() * 1000)
            if c not in state:  # learning steps, then a day
                ok = random.random() > .2
                rlog.append((ms, c, 3 if ok else 1, 0, 0, 0))
                rlog.append((ms + 600000 + random.randint(0, 99999), c, 3, 0, 1, 0))
                state[c] = [day + dt.timedelta(days=1), 1, 2, 0]
                continue
            s = state[c]
            fail = random.random() < (.15 if s[1] < 7 else .1 if s[1] < 21 else .06) * MOOD[day.month]
            if fail:
                ivl = max(1, int(s[1] * .4))
                rlog.append((ms, c, 1, 1, -600, s[1]))
                rlog.append((ms + 600000 + random.randint(0, 99999), c, 3, 2, ivl, -600))
                s[3] += 1
            else:
                ivl = min(220, max(s[1] + 1, round(s[1] * random.uniform(2.1, 2.6))))
                rlog.append((ms, c, 3, 1, ivl, s[1]))
            s[0], s[1], s[2] = day + dt.timedelta(days=ivl), ivl, s[2] + 2
    day += dt.timedelta(days=1)

today_n = col.sched.today
quiet = {c for c, _, t in plan if t in ("sent", "zh") or t.startswith("taste")}
for c, (due, ivl, reps, lapses) in state.items():
    if c in showcase:
        due = TODAY - dt.timedelta(days=1 if c == hero else 0)
        if c in (hero, film, station, cat, hard) or c in readings:  # still young: the film card's grammar shows as new, and the language
            ivl = 6  # pictures keep their pinyin and romanisation (a mature card counts all its words as known)
    elif due <= TODAY and c in quiet:
        due = TODAY + dt.timedelta(days=random.randint(1, 4))  # only the pictured card waits in these decks
    col.db.execute("update cards set type=2, queue=2, ivl=?, due=?, factor=2500, reps=?, lapses=? where id=?",
                   ivl, today_n + (due - TODAY).days, reps, lapses, c)
# Three kanji that keep failing, for the Kanji Grid: N3 words with a kanji no other studied card has
han = lambda c: set(ch for ch in col.get_card(c).note()["Front"] if "一" <= ch <= "鿿")
cards_of = {}
for c in state:
    for ch in han(c):
        cards_of.setdefault(ch, []).append(c)
n3 = [c for c, _, t in plan if t == "core" and c in state][-400:]
fails = [k for k in dict.fromkeys(ch for c in n3 for ch in han(c)) if len(cards_of[k]) == 1][:3]
for k in fails:
    col.db.execute("update cards set ivl=2, due=?, lapses=9 where id=?", today_n + 1, cards_of[k][0])
print("keeps failing:", "".join(fails))
rlog.sort()
for i in range(1, len(rlog)):  # ids are unique
    if rlog[i][0] <= rlog[i - 1][0]:
        rlog[i] = (rlog[i - 1][0] + 1,) + rlog[i][1:]
col.db.executemany("insert into revlog (id,cid,usn,ease,ivl,lastIvl,factor,time,type) values (?,?,-1,?,?,?,2500,?,?)",
                   [(ms, c, ease, ivl, last, random.randint(3000, 15000), typ) for ms, c, ease, typ, ivl, last in rlog])
col.close()
print(len(plan), "cards,", len(state), "studied,", len(rlog), "reviews,", len(days_off), "days off")
