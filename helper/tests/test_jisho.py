import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "addon"))
import jisho
from jisho import parse

d = {"data": [{"japanese": [{"word": "嬉しい", "reading": "うれしい"}],
               "senses": [{"english_definitions": ["happy", "glad", "pleasant", "joyful"]}, {"english_definitions": ["other"]}]},
              {"japanese": [{"reading": "これ"}], "senses": [{"english_definitions": ["this"]}]}]}
assert parse(d) == [{"word": "嬉しい", "reading": "うれしい", "meaning": "happy; glad; pleasant"},
                    {"word": "これ", "reading": "これ", "meaning": "this"}]
pd = {"data": [{"japanese": [{"reading": "を"}], "senses": [{"english_definitions": ["object marker"], "parts_of_speech": ["Particle"]}]}]}
assert parse(pd)[0]["particle"] is True and "particle" not in parse(d)[0]
assert parse(d, limit=1) == parse(d)[:1]
assert parse({"data": []}) == [] and parse({}) == []

def fake(table):
    calls.clear()
    jisho._get = lambda t: calls.append(t) or table.get(t, [])

calls = []
H = lambda w, r="": {"word": w, "reading": r}
# Trims the end until a hit fits
fake({"楽し": [H("楽しい", "たのしい")]})
assert jisho.lookup("楽しめる") == [H("楽しい", "たのしい")] and calls == ["楽しめる", "楽しめ", "楽し"]
fake({})
assert jisho.lookup("ああああああ") == [] and len(calls) == 3
# Ending sent along: 見 + ました finds 見る, junk that doesn't fit is dropped
fake({"見ました": [H("見る", "みる"), H("見る見る", "みるみる"), H("見る目", "みるめ")]})
assert jisho.lookup("見", "ました") == [H("見る", "みる")]
fake({"映画を": [H("映画", "えいが"), H("映画館", "えいがかん")]})
assert jisho.lookup("映画", "を") == [H("映画", "えいが")]
# Kana text matches on the reading: くれてる -> 暮れる/呉れる
fake({"くれてる": [H("暮れる", "くれる"), H("呉れる", "くれる"), H("クレルモン", "クレルモン")]})
assert [h["word"] for h in jisho.lookup("くれ", "てる")] == ["暮れる", "呉れる"]
# Nothing fits anywhere: fall back to the first hits rather than nothing
fake({"読んで": [H("読んで字のごとく", "よんでじのごとく")]})
assert jisho.lookup("読", "んで") == [H("読んで字のごとく", "よんでじのごとく")]
# Bases from the page win: 持っていき tries 持う (no exact hit), then 持つ, and never trims
fake({"持う": [H("持つ", "もつ")], "持つ": [H("持つ", "もつ"), H("持つ者", "もつもの")]})
assert jisho.lookup("持っていき", "な", ["持う", "持つ"]) == [H("持つ", "もつ")] and calls == ["持う", "持つ"]
# No base Jisho knows: back to trimming
fake({"持っていき": [H("持つ", "もつ")]})
assert jisho.lookup("持っていき", "", ["持う"]) == [H("持つ", "もつ")]
print("ok")
