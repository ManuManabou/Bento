"""Furigana modes: which kanji count as known, and which ruby bases lose their reading (prefs.js in node)."""
import collections, json, pathlib, re, shutil, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "addon"))
from decks import DEFAULTS, merge
from kanji import known_from_units

Unit = collections.namedtuple("unit", "idx value avg_interval seen_cards_count unseen_cards_count")  # Kanji Grid's shape


def test_only_mature_seen_kanji_are_known():
    units = {"傘": Unit(0, "傘", 40.0, 2, 0), "約": Unit(0, "約", 3.0, 1, 0), "嬉": Unit(0, "嬉", 0.0, 0, 3)}
    assert known_from_units(units) == {"傘"}


def test_ruby_base_needs_every_kanji_known():
    src = (pathlib.Path(__file__).parent.parent / "addon/web/prefs.js").read_text(encoding="utf-8")
    fn = re.search(r"// <furigana>.*?// </furigana>", src, re.S).group(0)
    cases = {"傘": True, "約束": False, "傘々": True, "うれ": False, "": False}
    node = shutil.which("node")
    assert node, "node not found"
    js = fn + "\nconst c=" + json.dumps(cases, ensure_ascii=False) + \
        ";console.log(JSON.stringify(Object.keys(c).filter(b=>ahKnownBase(b,'傘束')!==c[b])));"
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == [], out.stdout


def test_furigana_mode_is_smart_by_default_and_only_takes_known_modes():
    assert DEFAULTS["furigana"] == "smart"
    assert merge(DEFAULTS, {"furigana": "off"})["furigana"] == "off"
    assert merge(DEFAULTS, {"furigana": "all"})["furigana"] == "all"
    assert merge(dict(DEFAULTS, furigana="off"), {"furigana": "loud"})["furigana"] == "off"  # junk keeps the old mode

if __name__ == "__main__":
    test_only_mature_seen_kanji_are_known()
    test_ruby_base_needs_every_kanji_known()
    test_furigana_mode_is_smart_by_default_and_only_takes_known_modes()
    print("ok: smart furigana")
