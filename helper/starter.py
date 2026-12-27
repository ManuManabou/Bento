"""Two-minute setup: the Bento note type, a language deck's subdecks, and the welcome seen once per profile.
No Anki imports: col is duck-typed, so it's testable."""
import hashlib
import pathlib
import re
import sys

try:
    from . import decks
    from .i18n import t
except ImportError:
    import decks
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


def _stamp(css):
    return hashlib.sha1(_ACC.sub("--accent: #000000;", _MARK.sub("", css).rstrip()).encode("utf-8")).hexdigest()[:12]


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


def look(accent=None):
    """(front, back, styling) for the Bento note type, from web/card-phone.*, with the picked accent written in.
    Phones have no add-on, so the colour has to live in the note type's own styling (light block first, then dark)."""
    web = HERE / "web"
    js = (web / "card-phone.js").read_text(encoding="utf-8")
    clauses = (web / "card-clauses.js").read_text(encoding="utf-8")  # clause lines and phrase breaks, both sides
    css = (web / "card-phone.css").read_text(encoding="utf-8")
    pair = accent or _accent()
    if pair:
        it = iter(pair)
        css = _ACC.sub(lambda m: "--accent: %s;" % next(it), css, count=2)
    # one script on the back (ours() allows one): the line breaks in a try, so if they ever throw on an old phone the
    # back's layout (tiles, Jisho links, row order) still runs
    back = f"{BACK}\n<script>\ntry {{\n{clauses}}} catch (e) {{}}\n{js}</script>"
    return f"{FRONT}\n<script>\n{clauses}</script>", back, stamped(css)


def restyle(col, accent=None) -> bool:
    """The accent pick, written into the Bento note type's styling so phones show it after a sync.
    Only the two --accent values change: a rule the user added stays. Only when the note type is there and still
    Bento's own; never makes one. True if it changed."""
    m = col.models.by_name(NAME)
    pair = accent or _accent()
    if not pair or not m or not m["tmpls"] or not ours(m["tmpls"][0]) or not isinstance(m.get("css"), str):
        return False
    it = iter(pair)
    css = _ACC.sub(lambda _: "--accent: %s;" % next(it), m["css"], count=2)
    if m["css"] == css:
        return False
    m["css"] = css
    col.models.update_dict(m)
    return True


def note_type(col, accent=None) -> int:
    """The Bento note type's id (Front, Back: what Bento reads), made if missing, with the phone look and font.
    A template the user changed is left alone. accent: the (light, dark) pair to write, default the picked one."""
    mm = col.models
    m = mm.by_name(NAME)
    if not accent and not _accent() and m:
        # with the theme off there's no picked accent: keep the one the Styling has, not the file's own Brass
        have = tuple(h.lower() for h in re.findall(r"#[0-9a-fA-F]{6}", " ".join(_ACC.findall(m.get("css") or ""))))
        accent = have if len(have) == 2 else None
    front, back, css = look(accent)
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
    ("駅まで<b>歩いて</b>十分です。", "歩く", "あるく", "to walk"),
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
SAMPLES_FOR = {"Japanese": SAMPLES, "English": EN_SAMPLES, "Chinese": ZH_SAMPLES}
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
