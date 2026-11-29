"""Smart furigana: which kanji count as known, and which ruby bases lose their reading (lookup.js in node)."""
import collections, json, pathlib, re, shutil, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "addon"))
from decks import DEFAULTS, merge
from kanji import known_from_units

Unit = collections.namedtuple("unit", "idx value avg_interval seen_cards_count unseen_cards_count")  # Kanji Grid's shape


def test_only_mature_seen_kanji_are_known():
    units = {"傘": Unit(0, "傘", 40.0, 2, 0), "約": Unit(0, "約", 3.0, 1, 0), "嬉": Unit(0, "嬉", 0.0, 0, 3)}
    assert known_from_units(units) == {"傘"}


def test_ruby_base_needs_every_kanji_known():
    src = (pathlib.Path(__file__).parent.parent / "addon/web/lookup.js").read_text(encoding="utf-8")
    fn = re.search(r"// <furigana>.*?// </furigana>", src, re.S).group(0)
    cases = {"傘": True, "約束": False, "傘々": True, "うれ": False, "": False}
    node = shutil.which("node")
    assert node, "node not found"
    js = fn + "\nconst c=" + json.dumps(cases, ensure_ascii=False) + \
        ";console.log(JSON.stringify(Object.keys(c).filter(b=>ahKnownBase(b,'傘束')!==c[b])));"
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == [], out.stdout


def test_toggle_is_a_bool_and_on_by_default():
    assert DEFAULTS["smart_furigana"] is True
    assert merge(DEFAULTS, {"smart_furigana": False})["smart_furigana"] is False
    assert merge(DEFAULTS, {"smart_furigana": "false"})["smart_furigana"] is False  # a string "false" stays off


if __name__ == "__main__":
    test_only_mature_seen_kanji_are_known()
    test_ruby_base_needs_every_kanji_known()
    test_toggle_is_a_bool_and_on_by_default()
    print("ok: smart furigana")
