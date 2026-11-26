import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "addon"))
from notes import new_note_fields as nf

# Basic note, no media
assert nf("私は<b>猫</b>です", "猫 (ねこ) = cat", "です", "です", "です", "is") == ("私は猫<b>です</b>", "です (です) = is")
# Sentence farming with media: rows dropped, media kept after <br><br>
f, b = nf("見<b>ました</b>", "見る (みる) = to see<br>ました (ました) = x<br><br>[sound:a.mp3]<br><img src=\"a.jpg\">", "見", "見る", "みる", "to see")
assert f == "<b>見</b>ました", f
assert b == "見る (みる) = to see<br><br>[sound:a.mp3]<br><img src=\"a.jpg\">", b
# Two bold words: only the tapped one stays bold
f, _ = nf("<b>私</b>は<b>猫</b>だ", "x", "猫", "猫", "ねこ", "cat")
assert f == "私は<b>猫</b>だ", f
assert "<br>" in nf("a<br>b<b>c</b>", "", "b", "b", "b", "b")[0]  # <br> survives bold stripping
# Grammar card: matched text bold, label row, media kept
from notes import gram_note_fields as gf
f, b = gf("雨の<b>せい</b>で遅れた", "x (x) = y<br><br>[sound:a.mp3]", "せいで", "～せいで", "because of (blame)")
assert f == "雨の<b>せいで</b>遅れた", f
assert b == "～せいで ＝ because of (blame)<br><br>[sound:a.mp3]", b
assert gf("a", "", "zz", "～z", "m") == ("a", "～z ＝ m")
print("ok")
