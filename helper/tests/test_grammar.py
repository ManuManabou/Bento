import json, pathlib, shutil, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "addon"))
import grammar
from known import plain

P = grammar.load()
labels = [p["label"] for p in P]
assert len(P) >= 90 and len(set(labels)) == len(labels), "labels must be unique"
assert {p["level"] for p in P} == {"N5", "N4", "N3"}

f = lambda s: grammar.found(s, P)
hits = f(plain('誰でもコスプレが楽しめるって<b>後押し</b>してくれてるみたいでなんか<ruby>嬉<rt>うれ</rt></ruby>しいんだ'))
for want in ("～って", "～てくれる", "～ている", "～みたい", "～んだ / のだ"):
    assert want in hits, (want, hits)
assert "～たい" not in hits      # みたい isn't 〜たい
assert "～ても" not in hits      # 誰でも isn't 〜ても
assert "～んだ / のだ" not in f("本を読んだ")
assert "～たい" in f("映画を見たい") and "～たい" in f("読みたい")
assert "～なければならない" in f("行かなきゃ")
assert "～ほど" not in f("先ほど") and "～ほど" in f("死ぬほど")
assert "～てしまう / ちゃう" in f("食べちゃった")

# C: level guess
n5 = {p["label"] for p in P if p["level"] == "N5"}
some = set(list(n5)[: int(len(n5) * 0.6) + 1])
k = grammar.known_labels(some, [], P)
assert n5 <= k and not any(p["label"] in k for p in P if p["level"] == "N3")
assert grammar.known_labels(set(), ["～べき"], P) == {"～べき"}  # B: user list counts as known

# Every regex also compiles in JS (the card runs them there)
node = shutil.which("node")
if node:
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as t:
        json.dump([p["rx"] for p in P], t, ensure_ascii=False)
    js = f"const r=JSON.parse(require('fs').readFileSync({json.dumps(t.name)},'utf8'));r.forEach(x=>new RegExp(x,'g'));console.log(r.length)"
    out = subprocess.run([node, "-e", js], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
else:
    print("node not found: JS compile check skipped")
print("ok")
