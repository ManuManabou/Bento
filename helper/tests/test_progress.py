import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "addon"))
from progress import coverage, summary_text

ranks = {"a": 1, "b": 2, "c": 50000}
assert coverage({"a", "b"}, ranks.get, top=2) == 1.0
assert 0.66 < coverage({"a"}, ranks.get, top=2) < 0.67
assert coverage({"c"}, ranks.get, top=2) == 0.0
assert coverage({"zzz"}, lambda w: None) is None
assert coverage(set(), ranks.get) is None

t = summary_text(["見る", "食べる"], 843, 0.714)
assert "2 words learned this week: 見る、食べる" in t and "About 843 known words" in t and "About 4,200" in summary_text([], 4200, 0.5) and "about 71%" in t
assert "Add a frequency list" in summary_text([], 0, None)
assert "(and 5 more)" in summary_text([str(i) for i in range(25)], 1, 0.5)
print("ok")
