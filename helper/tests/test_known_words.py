import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "addon"))
from known import words_from_fields as w

assert w('なんか<b>後押し</b>してくれてる', '後押し (あとおし) = backing<br>嬉しい (うれしい) = happy') == {'後押し', '嬉しい'}
assert w('', '映画（えいが）＝movie<br>見る (みる) = to see; to look') == {'映画', '見る'}
# Farming: media lines and meaning-only lines are ignored
back = '眺め (ながめ)<br><br>英語：scene<br>[sound:x.mp3]<br><img src="a.png">'
assert w('', back) == {'眺め'}
assert w('<b>嬉<rt>うれ</rt>しい</b>と<b>楽しい</b>', '') == {'嬉しい', '楽しい'}
assert w('plain', '') == set() and w('', '') == set()
print('ok')
