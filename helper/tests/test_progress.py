import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "addon"))
from progress import coverage, panel_html

ranks = {"a": 1, "b": 2, "c": 50000}
assert coverage({"a", "b"}, ranks.get, top=2) == 1.0
assert 0.66 < coverage({"a"}, ranks.get, top=2) < 0.67
assert coverage({"c"}, ranks.get, top=2) == 0.0
assert coverage({"zzz"}, lambda w: None) is None
assert coverage(set(), ranks.get) is None

st = {"known": 3524, "cov": 0.784, "week": ["見る", "<b>"], "grammar": [("N5", 18, 22), ("N4", 5, 40), ("N3", 0, 0)]}
h = panel_html(st)
assert "3,524" in h and "78%" in h and "23<small> / 62</small>" in h and "This week: 見る、&lt;b&gt;" in h
assert "width:82%" in h and "width:0%" in h  # N3 with no points doesn't divide by zero
h = panel_html(dict(st, cov=None, week=[str(i) for i in range(35)]))
assert "–" in h and "and 5 more" in h
assert "Nothing new this week yet." in panel_html(dict(st, week=[]))
# Subdeck settings row
assert 'class="ah-subs"' not in panel_html(st)  # no cfg, no row
h = panel_html(dict(st, cfg={"particle_sub": False, "particle_name": "Particles", "grammar_sub": True, "grammar_name": 'G"<x>', "smart_furigana": False}))
assert 'data-k="particle_sub" onchange' in h and 'data-k="grammar_sub" onchange=' in h
assert h.count(" checked") == 1 and h.index(" checked") > h.index('data-k="grammar_sub"')
assert 'data-k="smart_furigana" onchange' in h  # smart furigana row, unticked here
assert 'value="G&quot;&lt;x&gt;"' in h and "pycmd(&#x27;" not in h and "pycmd('ah:cfg:'" in h
# Where grammar cards go: a link only when the subdeck exists
assert "grammar points</div>" in panel_html(st)
h = panel_html(dict(st, gram_deck=("Grammar", True)))
assert "grammar points · in <a href=\"#\" onclick=\"pycmd('ah:open:grammar');return false\">Grammar</a> subdeck" in h
h = panel_html(dict(st, gram_deck=("JP::G<x>", False)))
assert "· in JP › G&lt;x&gt; subdeck" in h and "ah:open" not in h
assert "<details><summary>Subdecks</summary>" in panel_html(dict(st, cfg={"particle_sub": False, "particle_name": "P", "grammar_sub": True, "grammar_name": "G"}))
print("ok")

# ruled subdeck rows: where the cards go ("Test ›"), escaped
h = panel_html(dict(st, cfg={"particle_sub": True, "particle_name": "P", "grammar_sub": False, "grammar_name": "G"}, top="Te<st"))
assert h.count('class="ah-sub"') == 3 and "Te&lt;st ›" in h and 'aria-label="Grammar subdeck name"' in h  # 2 subdecks + smart furigana
assert "› <input" not in panel_html(dict(st, cfg={"particle_sub": True, "particle_name": "P", "grammar_sub": False, "grammar_name": "G"}))

# JLPT readiness: share of each level's list you know, any written form counts once
from progress import jlpt, jlpt_words
lists = (("N5", ("会う",)), ("N5", ("足", "脚")), ("N5", ("青",)), ("N4", ("脚",)), ("N3", ("期待",)))
assert jlpt({"会う", "脚"}, lists) == [("N5", 2, 3), ("N4", 1, 1), ("N3", 0, 1)]
real = jlpt_words()
assert [lv for lv, *_ in jlpt(set(), real)] == ["N5", "N4", "N3", "N2", "N1"] and len(real) > 7000
h = panel_html(dict(st, jlpt=[("N5", 2, 3), ("N1", 0, 0)]))
assert "JLPT words you know" in h and "67%<small> of 3</small>" in h and "You know about 0% of N1 words" in h
assert "JLPT words" not in panel_html(st)  # no numbers yet, no tile
