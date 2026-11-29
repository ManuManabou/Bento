import gzip, os, sys, pathlib, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "addon"), str(ROOT / "tools")]
import build_jmdict, jmdict

# Tiny JMdict with the real file's shape: DTD entities for pos/misc, priority tags, re_restr
XML = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE JMdict [
<!ENTITY prt "particle">
<!ENTITY uk "word usually written using kana alone">
<!ENTITY v1 "Ichidan verb">
]>
<JMdict>
<entry><ent_seq>1</ent_seq><k_ele><keb>見る</keb><ke_pri>ichi1</ke_pri></k_ele>
 <r_ele><reb>みる</reb><re_pri>ichi1</re_pri></r_ele>
 <sense><pos>&v1;</pos><gloss>to see</gloss><gloss>to look</gloss><gloss>to watch</gloss><gloss>to view</gloss></sense>
 <sense><gloss>to try</gloss></sense></entry>
<entry><ent_seq>2</ent_seq><r_ele><reb>を</reb><re_pri>spec1</re_pri></r_ele>
 <sense><pos>&prt;</pos><gloss>object marker</gloss></sense></entry>
<entry><ent_seq>3</ent_seq><k_ele><keb>為る</keb></k_ele><r_ele><reb>する</reb><re_pri>ichi1</re_pri></r_ele>
 <sense><misc>&uk;</misc><gloss>to do</gloss></sense></entry>
<entry><ent_seq>4</ent_seq><k_ele><keb>綺麗</keb><ke_pri>news1</ke_pri></k_ele><k_ele><keb>奇麗</keb></k_ele>
 <r_ele><reb>きれい</reb><re_pri>news1</re_pri></r_ele><sense><gloss>pretty</gloss></sense></entry>
<entry><ent_seq>5</ent_seq><k_ele><keb>映画</keb><ke_pri>news1</ke_pri></k_ele><r_ele><reb>えいが</reb></r_ele>
 <sense><gloss>movie</gloss></sense></entry>
<entry><ent_seq>6</ent_seq><k_ele><keb>擦る</keb></k_ele><r_ele><reb>する</reb></r_ele>
 <sense><gloss>to rub</gloss></sense></entry>
<entry><ent_seq>7</ent_seq><k_ele><keb>日本</keb><ke_pri>news1</ke_pri></k_ele><k_ele><keb>日本国</keb></k_ele>
 <r_ele><reb>にほん</reb><re_restr>日本</re_restr><re_pri>news1</re_pri></r_ele><r_ele><reb>にほんこく</reb><re_restr>日本国</re_restr></r_ele>
 <sense><gloss>Japan</gloss></sense></entry>
<entry><ent_seq>8</ent_seq><r_ele><reb>ない</reb></r_ele><sense><gloss xml:lang="dut">niet</gloss></sense></entry>
</JMdict>"""

tmp = tempfile.mkdtemp()
src, db = os.path.join(tmp, "JMdict_e.gz"), os.path.join(tmp, "jm.db")
with gzip.open(src, "wt", encoding="utf-8") as f:
    f.write(XML)
assert build_jmdict.build(src, db) == 8  # every entry has a gloss here (lang filter is the source file's job)

look = lambda *a: jmdict.lookup(*a, path=db)
W = lambda w, r, m: {"word": w, "reading": r, "meaning": m}
# First sense, first 3 glosses
assert look("見る") == [W("見る", "みる", "to see; to look; to watch")]
# Bases from the page win; the trim never runs
assert look("見", "ました", ["見る"]) == [W("見る", "みる", "to see; to look; to watch")]
# Longest start of text + tail: 映画 + を見 -> 映画
assert look("映画", "を見") == [W("映画", "えいが", "movie")]
# Particle flag from the expanded &prt; entity
assert look("を")[0]["particle"] is True and "particle" not in look("映画")[0]
# Kana spelling: usually-kana words stay kana, others show kanji; common before rare; rare kana key dropped
assert [h["word"] for h in look("する")] == ["する"]  # 擦る has no priority on its reading: not keyed by kana
assert look("擦る") == [W("擦る", "する", "to rub")]
assert look("きれい") == [W("綺麗", "きれい", "pretty")]
# Alternative kanji spelling keeps its own form; re_restr picks the right reading
assert look("奇麗")[0]["word"] == "奇麗"
assert look("日本国") == [W("日本国", "にほんこく", "Japan")] and look("日本")[0]["reading"] == "にほん"
# Misses and a missing file give [], never an error (the caller falls back to Jisho)
assert look("ぬぬぬ") == []
assert jmdict.lookup("見る", path=os.path.join(tmp, "nope.db")) == [] and not os.path.exists(os.path.join(tmp, "nope.db"))
print("ok")
