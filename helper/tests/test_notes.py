import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "addon"))
from notes import add_row, has_row, bold_word

NEW = "嬉しい (うれしい) = happy; glad"

# After the existing row, before the sound
back = '後押し (あとおし) = backing.<br><br>[sound:a.mp3]'
assert add_row(back, '嬉しい', 'うれしい', 'happy; glad') == f'後押し (あとおし) = backing.<br>{NEW}<br><br>[sound:a.mp3]'

# Farming style: meaning on its own line after a blank line
farm = '眺め (ながめ)<br><br>英語：scene<br>[sound:x.mp3]'
assert add_row(farm, '嬉しい', 'うれしい', 'happy; glad') == f'眺め (ながめ)<br><br>英語：scene<br>{NEW}<br>[sound:x.mp3]'

# Full-width brackets
fw = '距離感（きょりかん）＝ sense of distance<br><img src="a.jpg">'
assert add_row(fw, '嬉しい', 'うれしい', 'happy; glad') == f'距離感（きょりかん）＝ sense of distance<br>{NEW}<br><img src="a.jpg">'

# No rows yet: goes on top
assert add_row('<img src="a.jpg">', '嬉しい', 'うれしい', 'happy; glad') == f'{NEW}<br><img src="a.jpg">'
assert add_row('', '嬉しい', 'うれしい', 'happy; glad') == NEW

# Two rows
two = 'a (あ) = x<br>b (び) = y<br><br>[sound:s.mp3]'
assert add_row(two, 'c', 'し', 'z') == 'a (あ) = x<br>b (び) = y<br>c (し) = z<br><br>[sound:s.mp3]'

assert has_row(back, '後押し') and has_row(fw, '距離感') and has_row(farm, '眺め')
assert not has_row(back, '嬉しい')

assert bold_word('なんか 嬉しいんだ', '嬉しい') == 'なんか <b>嬉しい</b>んだ'
assert bold_word('<b>後押し</b>して', '後押し') == '<b>後押し</b>して'
assert bold_word('a<br>b', 'zz') == 'a<br>b'
assert bold_word('<span title="嬉しい">x</span>嬉しい', '嬉しい') == '<span title="嬉しい">x</span><b>嬉しい</b>'
print("ok")
