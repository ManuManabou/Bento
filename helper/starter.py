"""Two-minute setup: the Bento note type, a language deck's subdecks, and the welcome seen once per profile.
No Anki imports: col is duck-typed, so it's testable."""
import hashlib
import pathlib
import re
import sys

try:
    from . import decks, phone
    from .i18n import t
except ImportError:
    import decks
    import phone
    from i18n import t

NAME = "Bento"
WELCOMED = "bentoWelcomed"  # in the collection's config: one per profile, and it syncs
HINTED = "bentoTapHint"  # the one-time "tap a word" line on the first answer has shown
HERE = pathlib.Path(__file__).parent
FONT = "_Murecho.woff2"  # the underscore keeps Check Media from deleting it
FONTS = (HERE.parents[1] / "theme" / "fonts" / "Murecho.woff2", HERE.parent / "theme" / "fonts" / "Murecho.woff2")  # bento/theme when installed, the repo root in dev
# The card's own markup, so phones (no add-on) draw the Bento look. On the computer the add-on sees class="e4"
# and leaves it be; the Styling borrows the picked theme there.
FRONT = '<div class="e4 front"><div class="japanese"><span class="sent">{{Front}}</span></div></div>'
BACK = ('<div class="e4 back"><div class="japanese"><span class="sent">{{Front}}</span></div>'
        '<table class="rows"></table><div class="extra">{{Back}}</div></div>')
CLAUSES_HEAD = "// One clause per line on AnkiMobile and AnkiDroid"  # card-clauses.js's first line, how ours() knows it
OLD = ("{{Front}}", "{{FrontSide}}<hr id=answer>{{Back}}")  # the first plain template, upgraded once


def ours(t) -> bool:
    """Still Bento's own template (the old plain one, or ours with any script), not one the user changed: anything
    added after the script, or a second script, makes it theirs."""
    a, q = t["afmt"], t["qfmt"]
    one = lambda h, head: h.startswith(head + "\n<script>") and h.rstrip().endswith("</script>") and h.count("<script") == 1
    # the front: as before it had a script, or with Bento's own card-clauses.js only (a script of the user's makes it theirs)
    front = q == FRONT or (one(q, FRONT) and q[len(FRONT):].lstrip("\n").startswith("<script>\n" + CLAUSES_HEAD))
    return (q, a) == OLD or (front and one(a, BACK))


_ACC = re.compile(r"--accent: #[0-9a-fA-F]{6};")
_HEX = re.compile(r"#[0-9a-f]{6}")
# The Styling Bento writes ends with a stamp of its own text (the accent left out, since restyle changes that). A
# Styling whose stamp no longer matches was edited by its owner, so an update leaves it alone. No stamp: a copy from
# before the stamp, Bento's own only if it's a version Bento shipped (_SHIPPED).
_MARK = re.compile(r"\n?/\* bento-css ([0-9a-f]{12}) \*/")  # anywhere: CSS added after it is the owner's


# The picked look's page colours on the phone (light line first, then dark), the accent aside: Sumi's as shipped
TINT = ("page", "ink", "soft", "muted", "rule")
SUMI = ({"page": "#f2f2f0", "ink": "#1a1b1c", "soft": "#64666a", "muted": "#64666a", "rule": "rgb(26 27 28 / .30)"},
        {"page": "#151617", "ink": "#ecebe8", "soft": "#a2a3a1", "muted": "#a2a3a1", "rule": "rgb(236 235 232 / .32)"})
_VAL = re.compile(r"#[0-9a-f]{6}|rgb\(\d{1,3} \d{1,3} \d{1,3} / \.\d\d\)")


def _paint(css, tint):
    """css with the two page-colour lines (light, dark) as tint gives them; count=2 leaves the PC's own rules be."""
    for name in TINT:
        it = iter((tint[0][name], tint[1][name]))
        css = re.sub(r"--%s: [^;]+;" % name, lambda _: "--%s: %s;" % (name, next(it)), css, count=2)
    return css


def _tint_of(css):
    """The page colours a Styling has now (its two lines), or None."""
    out = ({}, {})
    for name in TINT:
        vals = re.findall(r"--%s: ([^;]+);" % name, css or "")[:2]
        if len(vals) < 2:
            return None
        out[0][name], out[1][name] = vals
    return out


TINT_KEY = "bento_phone_tint"  # the page colours Bento last wrote (synced): any others in the Styling are the owner's


def _bentos(col, css) -> bool:
    """The Styling's page colours are Bento's to repaint: Sumi's as shipped, or the ones Bento wrote last. Colours its
    owner typed in stay (the stamp can't tell: it reads every look as Sumi's)."""
    have = _tint_of(css)
    return have is None or [dict(m) for m in have] in ([dict(m) for m in SUMI], col.get_config(TINT_KEY, None))


def _wrote(col, tint):
    """Note the page colours Bento writes, only when they change (a config write marks the collection for sync)."""
    v = [dict(x) for x in tint]
    if col.get_config(TINT_KEY, None) != v:
        col.set_config(TINT_KEY, v)


def _stamp(css):
    # the accent and the look are Bento's to rewrite (restyle), so the stamp reads them as shipped
    return hashlib.sha1(_ACC.sub("--accent: #000000;", _paint(_MARK.sub("", css).rstrip(), SUMI)).encode("utf-8")).hexdigest()[:12]


def stamped(css):
    css = _MARK.sub("", css).rstrip()
    return f"{css}\n/* bento-css {_stamp(css)} */"


# Each card-phone.css Bento shipped before the stamp (v0.1.0 to v0.2.2), as _stamp() reads it. An unstamped Styling is
# Bento's own only when it's one of these: one with the owner's rules added stays theirs (0.2.4 wiped those on open)
_SHIPPED = {"0518c30efee5", "0aa365b6aaf5", "101493a23839", "1d2405fe7eee", "2bae05abf2e1", "365b6e3b7133",
            "4aff86c789cb", "69fdc2d5a2d3", "6e2eb7bd15ce", "6ee324b2ae23", "77b7fd202e1a", "a92980149529",
            "a99cd860e37e", "ae4f72f3bd7c", "b781800b5c28", "d07306db7bf5", "ed21d132c57a", "ed7bc731bc27",
            "f219755a8845"}


def css_ours(css) -> bool:
    """Bento's own Styling, as written (any accent): stamped and unchanged, or an old unstamped copy as shipped."""
    if not isinstance(css, str):
        return False
    m = [*_MARK.finditer(css)]
    if not m:
        return _stamp(css) in _SHIPPED
    return not css[m[-1].end():].strip() and m[-1].group(1) == _stamp(css)


def _accent():
    """The picked accent as (light, dark) for the phone's Sumi pages, from Bento's theme when it runs, else None."""
    theme = sys.modules.get(__name__.split(".mods.")[0] + ".theme") if ".mods." in __name__ else None
    try:
        pair = theme.phone_accent()
    except Exception:  # theme off or not loaded: the file's own Brass stays
        return None
    ok = isinstance(pair, tuple) and len(pair) == 2 and all(isinstance(h, str) and _HEX.fullmatch(h) for h in pair)
    return pair if ok else None


def _tint():
    """The picked look's page colours for phones, (light, dark), from Bento's theme when it runs, else None."""
    theme = sys.modules.get(__name__.split(".mods.")[0] + ".theme") if ".mods." in __name__ else None
    try:
        t = theme.phone_look()
    except Exception:  # theme off or not loaded: Sumi's, as the file has them
        return None
    ok = isinstance(t, tuple) and len(t) == 2 and all(isinstance(m, dict) and all(isinstance(m.get(n), str) and _VAL.fullmatch(m[n]) for n in TINT) for m in t)
    return t if ok else None


def look(accent=None, words="", tint=None):
    """(front, back, styling) for the Bento note type, from web/card-phone.*, with the picked accent written in.
    Phones have no add-on, so the colour has to live in the note type's own styling (light block first, then dark).
    words: phone.block(), the words a tap on a phone looks up, first in the back's script."""
    web = HERE / "web"
    js = (web / "card-phone.js").read_text(encoding="utf-8")
    clauses = (web / "card-clauses.js").read_text(encoding="utf-8")  # clause lines and phrase breaks, both sides
    css = (web / "card-phone.css").read_text(encoding="utf-8")
    pair = accent or _accent()
    if pair:
        it = iter(pair)
        css = _ACC.sub(lambda m: "--accent: %s;" % next(it), css, count=2)
    tint = tint or _tint()
    if tint:  # the picked look's page colours, light and dark
        css = _paint(css, tint)
    # one script on the back (ours() allows one): the line breaks in a try, so if they ever throw on an old phone the
    # back's layout (tiles, Jisho links, row order) still runs
    # furigana as picked, on the front too (the question is where a reading matters most): the pick's line from words
    furi = (web / "card-furi.js").read_text(encoding="utf-8")
    pick = re.search(r"^window\.bentoFuri = .*;$", words or "", re.M)
    taps = (web / "card-taps.js").read_text(encoding="utf-8")  # grammar marks and word taps, shared with card-mine.js
    back = f"{BACK}\n<script>\n{words}try {{\n{clauses}}} catch (e) {{}}\n{furi}{taps}{js}</script>"
    return f"{FRONT}\n<script>\n{clauses}{pick.group(0) + chr(10) + furi if pick else ''}</script>", back, stamped(css)


def restyle(col, accent=None, tint=None) -> bool:
    """The accent and look picks, written into the Bento note type's styling so phones show them after a sync.
    Only the two --accent values and the two page-colour lines change: a rule the user added stays. Only when the
    note type is there and still Bento's own; never makes one. True if it changed."""
    m = col.models.by_name(NAME)
    pair, tint = accent or _accent(), tint or _tint()
    if not (pair or tint) or not m or not m["tmpls"] or not ours(m["tmpls"][0]) or not isinstance(m.get("css"), str):
        return False
    css = m["css"]
    if pair:
        it = iter(pair)
        css = _ACC.sub(lambda _: "--accent: %s;" % next(it), css, count=2)
    if tint and _bentos(col, css):
        css = _paint(css, tint)
        _wrote(col, tint)
    if m["css"] == css:
        return False
    m["css"] = css
    col.models.update_dict(m)
    return True


def note_type(col, accent=None, words=None) -> int:
    """The Bento note type's id (Front, Back: what Bento reads), made if missing, with the phone look and font.
    A template the user changed is left alone. accent: the (light, dark) pair to write, default the picked one.
    words: a new phone.block(); None keeps the one the template has."""
    mm = col.models
    m = mm.by_name(NAME)
    if words is None:
        words = phone.part(m["tmpls"][0]["afmt"]) if m and m["tmpls"] else ""
    tint = None
    if not accent and not _accent() and m:
        # with the theme off there's no picked accent or look: keep the ones the Styling has, not the file's own Sumi
        have = tuple(h.lower() for h in re.findall(r"#[0-9a-fA-F]{6}", " ".join(_ACC.findall(m.get("css") or ""))))
        accent = have if len(have) == 2 else None
        tint = _tint_of(m.get("css"))
    elif m and not _bentos(col, m.get("css")):
        tint = _tint_of(m.get("css"))  # page colours the owner typed in stay through an update
    elif _tint():
        _wrote(col, _tint())  # what look() paints now
    front, back, css = look(accent, words, tint)
    if not m:
        m = mm.new(NAME)
        for f in ("Front", "Back"):
            mm.add_field(m, mm.new_field(f))
        t = mm.new_template("Card 1")
        t["qfmt"], t["afmt"] = front, back
        mm.add_template(m, t)
        m["css"] = css
        m["id"] = mm.add(m).id
    elif m["tmpls"] and ours(m["tmpls"][0]):
        # the templates follow each update; the Styling only while it's still Bento's own (a rule the user added stays)
        t, css = m["tmpls"][0], css if css_ours(m.get("css")) else m.get("css")
        if (t["qfmt"], t["afmt"], m.get("css")) != (front, back, css):
            t["qfmt"], t["afmt"], m["css"] = front, back, css
            mm.update_dict(m)
    src = next((p for p in FONTS if p.exists()), None)
    if src and not col.media.have(FONT):
        col.media.write_data(FONT, src.read_bytes())
    return m["id"]


def route(col, did, kind, conf):
    """Deck for a new card: the subdeck for this kind (made if missing), else the card's own deck."""
    name = decks.target(col.decks.name(did), kind, conf)
    if not name:
        return did
    found = col.decks.id_for_name(name)
    if found:
        return did if col.decks.is_filtered(found) else found
    new = col.decks.id(name, create=True)
    d = col.decks.get(new)
    d["conf"] = col.decks.get(did)["conf"]  # same options preset, so scheduling doesn't change
    col.decks.save(d)
    return new


def refresh(col):
    """A Bento note type that's still Bento's own takes this version's templates when the profile opens, so a fix in
    the card script reaches phones without setting up a new deck. Never makes one; writes only on a change."""
    m = col.models.by_name(NAME)
    if m and m["tmpls"] and ours(m["tmpls"][0]):
        note_type(col)  # keeps the Styling's accent when the theme is off


def ready(col, did, lang, conf):
    """A language deck ready to add to: Add Cards opens on Bento, and Japanese gets its Grammar subdeck. Safe to run again."""
    mid = note_type(col)
    col.decks.select(did)                             # Add Cards opens on this deck, not Default
    col.set_config("curModel", mid)                   # "change deck depending on note type" mode
    col.set_config(f"_deck_{did}_lastNotetype", mid)  # "default to current deck" mode
    if lang == "Japanese":
        route(col, did, "grammar", conf)


def welcomed(col, old=False) -> bool:
    """Has this profile had the welcome? old: the shared add-on flag from before; it moves to this profile."""
    if old:
        welcome(col)
    return bool(col.get_config(WELCOMED, False))


def welcome(col):
    col.set_config(WELCOMED, True)


# Starter cards for a new Japanese deck, so the first review shows a word tile and the tap pop-up straight away.
# (sentence with the word in bold, word, reading, meaning). Our own sentences, everyday N5-N4.
SAMPLES = (
    ("毎朝コーヒーを<b>飲みます</b>。", "飲む", "のむ", "to drink"),
    ("駅まで<b>歩いて</b>10分です。", "歩く", "あるく", "to walk"),  # 十分 would read じゅうぶん, enough
    ("この<b>本</b>はとても面白い。", "本", "ほん", "book"),
    ("明日は<b>雨</b>が降るそうです。", "雨", "あめ", "rain"),
    ("週末は友達と<b>映画</b>を見ました。", "映画", "えいが", "movie; film"),
    ("<b>窓</b>を開けてもいいですか。", "窓", "まど", "window"),
    ("毎日、日本語を<b>勉強</b>しています。", "勉強", "べんきょう", "study"),
    ("部屋がちょっと<b>暑い</b>ね。", "暑い", "あつい", "hot (weather)"),
    ("新しい<b>靴</b>を買いました。", "靴", "くつ", "shoes"),
    ("電車が<b>遅れて</b>います。", "遅れる", "おくれる", "to be late; to be delayed"),
    ("先生に<b>質問</b>があります。", "質問", "しつもん", "question"),
    ("今日は<b>早く</b>寝ます。", "早い", "はやい", "early"),
)
# The same for a new English deck, for Japanese speakers: everyday A1-A2 sentences of our own, meanings in Japanese
EN_SAMPLES = (
    ("I drink <b>coffee</b> every morning.", "coffee", "", "コーヒー"),
    ("We <b>walked</b> to the station.", "walk", "", "歩く"),
    ("This <b>book</b> is really interesting.", "book", "", "本"),
    ("It might <b>rain</b> tomorrow.", "rain", "", "雨が降る；雨"),
    ("Can I <b>open</b> the window?", "open", "", "開ける"),
    ("She <b>bought</b> new shoes yesterday.", "buy", "", "買う"),
    ("The train is <b>late</b> again.", "late", "", "遅れた、遅い"),
    ("I'm <b>learning</b> English every day.", "learn", "", "学ぶ、習う"),
    ("It's a bit <b>hot</b> in here.", "hot", "", "暑い、熱い"),
    ("Let's <b>meet</b> at the café.", "meet", "", "会う"),
    ("He <b>forgot</b> his umbrella.", "forget", "", "忘れる"),
    ("Could you <b>help</b> me?", "help", "", "手伝う、助ける"),
)
# The same for a new Chinese deck: everyday HSK 1-2 sentences of our own, Simplified, a few words whose tones change in
# speech (你好, 不客气, 一起) so the tone graphs show it from the first card
ZH_SAMPLES = (
    ("<b>你好</b>，我叫小明。", "你好", "nǐ hǎo", "hello"),
    ("我每天早上喝<b>咖啡</b>。", "咖啡", "kā fēi", "coffee"),
    ("我们<b>走路</b>去车站吧。", "走路", "zǒu lù", "to walk; to go on foot"),
    ("这本<b>书</b>很有意思。", "书", "shū", "book"),
    ("明天可能会下<b>雨</b>。", "雨", "yǔ", "rain"),
    ("周末我和朋友看了一部<b>电影</b>。", "电影", "diàn yǐng", "movie; film"),
    ("可以开一下<b>窗户</b>吗？", "窗户", "chuāng hu", "window"),
    ("我每天都<b>学习</b>中文。", "学习", "xué xí", "to study; to learn"),
    ("我们<b>一起</b>吃饭吧。", "一起", "yī qǐ", "together"),
    ("老师，我有一个<b>问题</b>。", "问题", "wèn tí", "question; problem"),
    ("今天我想早点儿<b>睡觉</b>。", "睡觉", "shuì jiào", "to sleep; to go to bed"),
    ("谢谢你！<b>不客气</b>。", "不客气", "bù kè qi", "you're welcome"),
)
# The same for the other setup languages: everyday A1-A2 sentences of our own, meanings in English. Some targets are
# inflected (bebo, Pencereyi), so the first tap shows the dictionary form it comes from
OTHER_SAMPLES = {
    "Korean": (
        ("저는 매일 아침 <b>커피</b>를 마셔요.", "커피", "", "coffee"),
        ("역까지 <b>걸어서</b> 가요.", "걷다", "", "to walk"),
        ("이 <b>책</b>은 정말 재미있어요.", "책", "", "book"),
        ("내일 <b>비</b>가 올 것 같아요.", "비", "", "rain"),
        ("주말에 친구하고 <b>영화</b>를 봤어요.", "영화", "", "movie; film"),
        ("<b>창문</b>을 열어도 돼요?", "창문", "", "window"),
        ("매일 한국어를 <b>공부해요</b>.", "공부하다", "", "to study"),
        ("오늘 날씨가 정말 <b>더워요</b>.", "덥다", "", "to be hot"),
        ("어제 새 <b>신발</b>을 샀어요.", "신발", "", "shoes"),
        ("기차가 또 <b>늦었어요</b>.", "늦다", "", "to be late"),
        ("선생님, <b>질문</b>이 있어요.", "질문", "", "question"),
        ("오늘은 일찍 <b>자고</b> 싶어요.", "자다", "", "to sleep"),
    ),
    "Spanish": (
        ("Cada mañana <b>bebo</b> café.", "beber", "", "to drink"),
        ("Vamos <b>caminando</b> a la estación.", "caminar", "", "to walk"),
        ("Este <b>libro</b> es muy interesante.", "libro", "", "book"),
        ("Mañana va a <b>llover</b>.", "llover", "", "to rain"),
        ("El fin de semana vi una <b>película</b> con mis amigos.", "película", "", "movie; film"),
        ("¿Puedo abrir la <b>ventana</b>?", "ventana", "", "window"),
        ("<b>Estudio</b> español todos los días.", "estudiar", "", "to study"),
        ("Hace mucho <b>calor</b> aquí.", "calor", "", "heat"),
        ("Ayer me <b>compré</b> unos zapatos nuevos.", "comprar", "", "to buy"),
        ("El tren <b>llega</b> tarde otra vez.", "llegar", "", "to arrive"),
        ("Tengo una <b>pregunta</b> para la profesora.", "pregunta", "", "question"),
        ("Hoy quiero <b>dormir</b> temprano.", "dormir", "", "to sleep"),
    ),
    "French": (
        ("Je <b>bois</b> un café chaque matin.", "boire", "", "to drink"),
        ("Nous <b>marchons</b> jusqu’à la gare.", "marcher", "", "to walk"),
        ("Ce <b>livre</b> est très intéressant.", "livre", "", "book"),
        ("Il va <b>pleuvoir</b> demain.", "pleuvoir", "", "to rain"),
        ("Ce week-end, j’ai vu un <b>film</b> avec des amis.", "film", "", "movie; film"),
        ("Est-ce que je peux ouvrir la <b>fenêtre</b> ?", "fenêtre", "", "window"),
        ("J’<b>apprends</b> le français tous les jours.", "apprendre", "", "to learn"),
        ("Il fait très <b>chaud</b> ici.", "chaud", "", "hot"),
        ("Elle a <b>acheté</b> de nouvelles chaussures.", "acheter", "", "to buy"),
        ("Le train est encore en <b>retard</b>.", "retard", "", "delay; lateness"),
        ("J’ai une <b>question</b> pour le professeur.", "question", "", "question"),
        ("Ce soir, je vais me <b>coucher</b> tôt.", "coucher", "", "to go to bed (se coucher)"),
    ),
    "German": (
        ("Ich <b>trinke</b> jeden Morgen Kaffee.", "trinken", "", "to drink"),
        ("Wir <b>gehen</b> zu Fuß zum Bahnhof.", "gehen", "", "to go; to walk"),
        ("Dieses <b>Buch</b> ist sehr interessant.", "Buch", "", "book"),
        ("Morgen soll es <b>regnen</b>.", "regnen", "", "to rain"),
        ("Am Wochenende habe ich mit Freunden einen <b>Film</b> gesehen.", "Film", "", "movie; film"),
        ("Darf ich das <b>Fenster</b> aufmachen?", "Fenster", "", "window"),
        ("Ich <b>lerne</b> jeden Tag Deutsch.", "lernen", "", "to learn"),
        ("Hier ist es ziemlich <b>warm</b>.", "warm", "", "warm"),
        ("Sie hat neue <b>Schuhe</b> gekauft.", "Schuh", "", "shoe"),
        ("Der Zug hat schon wieder <b>Verspätung</b>.", "Verspätung", "", "delay"),
        ("Ich habe eine <b>Frage</b> an die Lehrerin.", "Frage", "", "question"),
        ("Heute will ich früh <b>schlafen</b>.", "schlafen", "", "to sleep"),
    ),
    "Italian": (
        ("Ogni mattina <b>bevo</b> un caffè.", "bere", "", "to drink"),
        ("<b>Andiamo</b> a piedi alla stazione.", "andare", "", "to go"),
        ("Questo <b>libro</b> è molto interessante.", "libro", "", "book"),
        ("Domani forse <b>piove</b>.", "piovere", "", "to rain"),
        ("Nel fine settimana ho visto un <b>film</b> con gli amici.", "film", "", "movie; film"),
        ("Posso aprire la <b>finestra</b>?", "finestra", "", "window"),
        ("<b>Studio</b> l’italiano ogni giorno.", "studiare", "", "to study"),
        ("Qui fa davvero <b>caldo</b>.", "caldo", "", "hot; heat"),
        ("Ha <b>comprato</b> delle scarpe nuove.", "comprare", "", "to buy"),
        ("Il treno è di nuovo in <b>ritardo</b>.", "ritardo", "", "delay"),
        ("Ho una <b>domanda</b> per la professoressa.", "domanda", "", "question"),
        ("Stasera vado a <b>dormire</b> presto.", "dormire", "", "to sleep"),
    ),
    "Portuguese": (
        ("Eu <b>bebo</b> café todas as manhãs.", "beber", "", "to drink"),
        ("Gosto de <b>caminhar</b> no parque.", "caminhar", "", "to walk"),
        ("Este <b>livro</b> é muito interessante.", "livro", "", "book"),
        ("Amanhã vai <b>chover</b>.", "chover", "", "to rain"),
        ("No fim de semana vi um <b>filme</b> com amigos.", "filme", "", "movie; film"),
        ("Posso abrir a <b>janela</b>?", "janela", "", "window"),
        ("<b>Estudo</b> português todos os dias.", "estudar", "", "to study"),
        ("Faz muito <b>calor</b> aqui.", "calor", "", "heat"),
        ("Ela <b>comprou</b> sapatos novos.", "comprar", "", "to buy"),
        ("Ele está <b>atrasado</b> outra vez.", "atrasado", "", "late"),
        ("Tenho uma <b>pergunta</b> para a professora.", "pergunta", "", "question"),
        ("Hoje quero <b>dormir</b> cedo.", "dormir", "", "to sleep"),
    ),
    "Russian": (
        ("Каждое утро я <b>пью</b> кофе.", "пить", "", "to drink"),
        ("Мы <b>идём</b> на вокзал пешком.", "идти", "", "to go (on foot)"),
        ("Эта <b>книга</b> очень интересная.", "книга", "", "book"),
        ("<b>Завтра</b> будет дождь.", "завтра", "", "tomorrow"),
        ("В выходные я посмотрел <b>фильм</b> с друзьями.", "фильм", "", "movie; film"),
        ("Можно открыть <b>окно</b>?", "окно", "", "window"),
        ("Я каждый день <b>учу</b> русский язык.", "учить", "", "to learn; to study"),
        ("Здесь очень <b>жарко</b>.", "жарко", "", "hot"),
        ("Она <b>купила</b> новые туфли.", "купить", "", "to buy"),
        ("Поезд опять <b>опаздывает</b>.", "опаздывать", "", "to be late"),
        ("У меня есть <b>вопрос</b>.", "вопрос", "", "question"),
        ("Сегодня я хочу пораньше лечь <b>спать</b>.", "спать", "", "to sleep"),
    ),
    "Dutch": (
        ("Ik <b>drink</b> elke ochtend koffie.", "drinken", "", "to drink"),
        ("We <b>lopen</b> naar het station.", "lopen", "", "to walk"),
        ("Dit <b>boek</b> is heel interessant.", "boek", "", "book"),
        ("Morgen gaat het <b>regenen</b>.", "regenen", "", "to rain"),
        ("In het weekend heb ik met vrienden een <b>film</b> gezien.", "film", "", "movie; film"),
        ("Mag ik het <b>raam</b> opendoen?", "raam", "", "window"),
        ("Ik <b>leer</b> elke dag Nederlands.", "leren", "", "to learn"),
        ("Het is hier erg <b>warm</b>.", "warm", "", "warm"),
        ("Ze heeft nieuwe <b>schoenen</b> gekocht.", "schoen", "", "shoe"),
        ("De trein heeft weer <b>vertraging</b>.", "vertraging", "", "delay"),
        ("Ik heb een <b>vraag</b> voor de docent.", "vraag", "", "question"),
        ("Vanavond ga ik vroeg <b>slapen</b>.", "slapen", "", "to sleep"),
    ),
    "Swedish": (
        ("Jag <b>dricker</b> kaffe varje morgon.", "dricka", "", "to drink"),
        ("Vi <b>går</b> till stationen.", "gå", "", "to go; to walk"),
        ("Den här <b>boken</b> är väldigt intressant.", "bok", "", "book"),
        ("I morgon ska det <b>regna</b>.", "regna", "", "to rain"),
        ("I helgen såg jag en <b>film</b> med vänner.", "film", "", "movie; film"),
        ("Får jag öppna <b>fönstret</b>?", "fönster", "", "window"),
        ("Jag <b>lär</b> mig svenska varje dag.", "lära", "", "to learn (lära sig)"),
        ("Det är väldigt <b>varmt</b> här.", "varm", "", "warm"),
        ("Hon <b>köpte</b> nya skor.", "köpa", "", "to buy"),
        ("Tåget är <b>försenat</b> igen.", "försenad", "", "delayed; late"),
        ("Jag har en <b>fråga</b> till läraren.", "fråga", "", "question"),
        ("Jag är trött och vill <b>sova</b>.", "sova", "", "to sleep"),
    ),
    "Vietnamese": (
        ("Mỗi sáng tôi <b>uống</b> cà phê.", "uống", "", "to drink"),
        ("Chúng ta <b>đi bộ</b> ra ga nhé.", "đi bộ", "", "to walk"),
        ("Quyển <b>sách</b> này rất hay.", "sách", "", "book"),
        ("Ngày mai có thể sẽ có <b>mưa</b>.", "mưa", "", "rain"),
        ("Cuối tuần tôi xem <b>phim</b> với bạn bè.", "phim", "", "movie; film"),
        ("Tôi mở <b>cửa sổ</b> được không?", "cửa sổ", "", "window"),
        ("Ngày nào tôi cũng <b>học</b> tiếng Việt.", "học", "", "to study; to learn"),
        ("Ở đây <b>nóng</b> quá.", "nóng", "", "hot"),
        ("Hôm qua chị ấy <b>mua</b> giày mới.", "mua", "", "to buy"),
        ("Tàu lại bị <b>muộn</b> rồi.", "muộn", "", "late"),
        ("Em có một <b>câu hỏi</b> ạ.", "câu hỏi", "", "question"),
        ("Tối nay tôi muốn <b>ngủ</b> sớm.", "ngủ", "", "to sleep"),
    ),
    "Indonesian": (
        ("Setiap pagi saya <b>minum</b> kopi.", "minum", "", "to drink"),
        ("Kita <b>berjalan</b> ke stasiun.", "berjalan", "", "to walk"),
        ("<b>Buku</b> ini sangat menarik.", "buku", "", "book"),
        ("Besok mungkin akan <b>hujan</b>.", "hujan", "", "rain"),
        ("Akhir pekan lalu saya menonton <b>film</b> dengan teman.", "film", "", "movie; film"),
        ("Boleh saya buka <b>jendela</b>?", "jendela", "", "window"),
        ("Saya <b>belajar</b> bahasa Indonesia setiap hari.", "belajar", "", "to study; to learn"),
        ("Di sini <b>panas</b> sekali.", "panas", "", "hot"),
        ("Kemarin dia <b>membeli</b> sepatu baru.", "membeli", "", "to buy"),
        ("Keretanya <b>terlambat</b> lagi.", "terlambat", "", "late"),
        ("Saya punya <b>pertanyaan</b>.", "pertanyaan", "", "question"),
        ("Malam ini saya mau <b>tidur</b> lebih awal.", "tidur", "", "to sleep"),
    ),
    "Turkish": (
        ("Her sabah kahve <b>içerim</b>.", "içmek", "", "to drink"),
        ("İstasyona <b>yürüyelim</b>.", "yürümek", "", "to walk"),
        ("Bu <b>kitap</b> çok ilginç.", "kitap", "", "book"),
        ("Yarın <b>yağmur</b> yağabilir.", "yağmur", "", "rain"),
        ("Hafta sonu arkadaşlarımla bir <b>film</b> izledim.", "film", "", "movie; film"),
        ("<b>Pencereyi</b> açabilir miyim?", "pencere", "", "window"),
        ("Her gün Türkçe <b>çalışıyorum</b>.", "çalışmak", "", "to study; to work"),
        ("Burası çok <b>sıcak</b>.", "sıcak", "", "hot"),
        ("Dün yeni bir <b>ayakkabı</b> aldım.", "ayakkabı", "", "shoe"),
        ("Tren yine <b>geç</b> kaldı.", "geç", "", "late"),
        ("Öğretmene bir <b>soru</b> sormak istiyorum.", "soru", "", "question"),
        ("Bu akşam erken <b>uyumak</b> istiyorum.", "uyumak", "", "to sleep"),
    ),
    "Polish": (
        ("Codziennie rano <b>piję</b> kawę.", "pić", "", "to drink"),
        ("<b>Idziemy</b> pieszo na dworzec.", "iść", "", "to go (on foot)"),
        ("Ta <b>książka</b> jest bardzo ciekawa.", "książka", "", "book"),
        ("Jutro ma <b>padać</b> deszcz.", "padać", "", "to fall (of rain)"),
        ("W weekend obejrzałem <b>film</b> z przyjaciółmi.", "film", "", "movie; film"),
        ("Czy mogę otworzyć <b>okno</b>?", "okno", "", "window"),
        ("Codziennie <b>uczę</b> się polskiego.", "uczyć", "", "to teach (uczyć się: to learn)"),
        ("Tu jest bardzo <b>gorąco</b>.", "gorąco", "", "hot"),
        ("Kupiła nowe <b>buty</b>.", "but", "", "shoe"),
        ("Pociąg znowu się <b>spóźnia</b>.", "spóźniać", "", "to be late (spóźniać się)"),
        ("Mam <b>pytanie</b> do nauczycielki.", "pytanie", "", "question"),
        ("Dziś chcę wcześnie pójść <b>spać</b>.", "spać", "", "to sleep"),
    ),
}
SAMPLES_FOR = {"Japanese": SAMPLES, "English": EN_SAMPLES, "Chinese": ZH_SAMPLES, **OTHER_SAMPLES}
SAMPLE_TAG = "bento-sample"


def samples(col, did, lang="Japanese") -> int:
    """The starter cards into deck did, as one undo step, tagged so they're easy to find and delete."""
    try:
        from .notes import row
    except ImportError:
        from notes import row
    model = col.models.get(note_type(col))
    pos = col.add_custom_undo_entry(t("Add Sample Cards"))
    cards = SAMPLES_FOR.get(lang, ())
    for front, word, reading, meaning in cards:
        note = col.new_note(model)
        note["Front"], note["Back"] = front, row(word, reading, meaning)
        note.tags = [SAMPLE_TAG]
        col.add_note(note, did)
    col.merge_undo_entries(pos)
    return len(cards)
