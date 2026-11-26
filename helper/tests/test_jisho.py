import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "addon"))
from jisho import parse

d = {"data": [{"japanese": [{"word": "嬉しい", "reading": "うれしい"}],
               "senses": [{"english_definitions": ["happy", "glad", "pleasant", "joyful"]}, {"english_definitions": ["other"]}]}]}
assert parse(d) == {"word": "嬉しい", "reading": "うれしい", "meaning": "happy; glad; pleasant"}
assert parse({"data": [{"japanese": [{"reading": "これ"}], "senses": [{"english_definitions": ["this"]}]}]}) == {"word": "これ", "reading": "これ", "meaning": "this"}
assert parse({"data": []}) is None
assert parse({}) is None
print("ok")
