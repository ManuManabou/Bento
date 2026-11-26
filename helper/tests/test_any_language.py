import sys, json, pathlib
here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "addon"))
import wiktionary
from wiktionary import parse, pick

assert pick("running") == "other" and pick("Haus") == "other" and pick("привет") == "other"
assert pick("見る") == "ja" and pick("ひらがな") == "ja" and pick("カタカナ") == "ja" and pick("漢字") == "ja"

d = json.load(open(here / "fixtures" / "wiktionary_run.json", encoding="utf8"))
r = parse(d)
assert [x["lang"] for x in r] == ["English", "English", "French"]  # empty German section dropped
assert r[0]["meaning"] == "To move quickly on foot.; To flow along.; To operate."  # tags stripped, nbsp, max 3
assert r[0]["reading"] == "" and parse(d, limit=1) == r[:1]
assert parse(d, hint="French")[0]["lang"] == "French"
assert parse({}) == []

calls = []
wiktionary._get = lambda q: calls.append(q) or (d if q == "run" else {})
assert wiktionary.lookup("Run")[0]["word"] == "run" and calls == ["Run", "run"]  # lowercase fallback
calls.clear()
assert wiktionary.lookup("xyz") == [] and calls == ["xyz"]
print("ok")
