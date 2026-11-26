import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "addon"))
import jisho
from jisho import parse

d = {"data": [{"japanese": [{"word": "嬉しい", "reading": "うれしい"}],
               "senses": [{"english_definitions": ["happy", "glad", "pleasant", "joyful"]}, {"english_definitions": ["other"]}]},
              {"japanese": [{"reading": "これ"}], "senses": [{"english_definitions": ["this"]}]}]}
assert parse(d) == [{"word": "嬉しい", "reading": "うれしい", "meaning": "happy; glad; pleasant"},
                    {"word": "これ", "reading": "これ", "meaning": "this"}]
assert parse(d, limit=1) == parse(d)[:1]
assert parse({"data": []}) == [] and parse({}) == []

# Trims the end until Jisho matches, at most 3 tries
calls = []
jisho._get = lambda t: calls.append(t) or ([{"word": "楽しい"}] if t == "楽し" else [])
assert jisho.lookup("楽しめる") == [{"word": "楽しい"}] and calls == ["楽しめる", "楽しめ", "楽し"]
calls.clear()
assert jisho.lookup("ああああああ") == [] and len(calls) == 3
print("ok")
