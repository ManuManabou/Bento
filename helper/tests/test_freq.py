import os, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "addon"))
import freq

fx = os.path.join(os.path.dirname(__file__), "freq_fixture.txt")
assert freq.rank("見る", fx) == 1 and freq.rank("呉れる", fx) == 4
assert freq.rank("無い", fx) is None
assert freq.rank("見る", fx + ".nope") is None
for r, b in ((None, None), (1, "top 1k"), (1000, "top 1k"), (1001, "top 5k"), (5000, "top 5k"),
             (5001, "top 10k"), (10000, "top 10k"), (10001, "top 20k"), (20000, "top 20k"), (20001, "rare")):
    assert freq.band(r) == b, (r, b)
t = freq.tag("見る")  # works with or without the local list
assert set(t) == {"freq", "band"} and t["band"] == freq.band(t["freq"])
print("ok")
