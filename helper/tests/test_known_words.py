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
assert w('<b>。</b>', '') == set()  # punctuation isn't a word

# A: sentence words
from known import sentence_words as sw, frontier, user_words, mark_known
V = {'誰': 1, 'でも': 2, 'なんか': 3, '嬉しい': 4, '食べる': 5, '書く': 6, 'た': 7, '見': 8, '見る': 9, '。': 10, 'て': 11}
assert sw('誰でも<b>後押し</b>なんか嬉しいんだ。', V) == {'誰', 'でも', 'なんか', '嬉しい'}
assert sw('食べた<br>書いた', V) >= {'食べる', '書く', 'た'}
assert '見る' in sw('見て', V) and '見' in sw('見。', V)  # stem form wins before kana
assert sw('<ruby>嬉<rt>うれ</rt></ruby>しい', V) == {'嬉しい'} and sw('', V) == set()

# C: level guess
assert frontier(list(range(100, 200))) == 110
assert frontier([5, None] * 10) == 0  # too few to guess

# B: user list
import tempfile, os
f = os.path.join(tempfile.mkdtemp(), 'sub', 'known.txt')
assert user_words(f) == set()
mark_known('なんか', f); mark_known(' 嬉しい ', f)
assert user_words(f) == {'なんか', '嬉しい'}
print('ok')
