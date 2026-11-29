import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "addon"))
from decks import DEFAULTS, gear_keys, is_japanese, target

on = dict(DEFAULTS, particle_sub=True)
assert target("日本語一般で", "particle", on) == "日本語一般で::Particles"
assert target("Test::Grammar", "particle", on) == "Test::Particles"   # hangs off the top deck
assert target("Test::Particles", "particle", on) == "Test::Particles"  # never Particles::Particles
assert target("Test", "particle", DEFAULTS) is None                   # particles off by default
assert target("Test", "grammar", DEFAULTS) == "Test::Grammar"         # grammar on by default
assert target("Test", "grammar", dict(DEFAULTS, grammar_name="  ")) == "Test::Grammar"  # blank -> default
assert target("Test", "grammar", dict(DEFAULTS, grammar_name=" Words::文法 ")) == "Test::Words::文法"
assert target("Test", "grammar", dict(DEFAULTS, grammar_name="::x::")) == "Test::x"
assert target("Test", "word", on) is None
assert target("Test", "grammar", {}) == "Test::Grammar"  # missing keys use defaults
# Which gear rows a deck gets: Japanese ones only where most notes have kana
assert is_japanese(["傘を忘れた。umbrella", "傘かさ", "heartcardiac muscle"])
assert not is_japanese(["heartcardiac", "lungpulmonary", "傘umbrella"])  # one kanji word isn't enough
assert not is_japanese(["我爱你wǒ ài nǐ"]) and not is_japanese([])  # Chinese has no kana; an empty deck is not Japanese
assert gear_keys(False) == ("lookup",) and set(gear_keys(True)) == {"lookup", "furigana", "jlpt"}
print("ok")
