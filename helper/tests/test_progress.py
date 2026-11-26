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
print("ok")
