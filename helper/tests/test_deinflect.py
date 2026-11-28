"""The lookup.js deinflector undoes endings back to the dictionary form (runs it in node)."""
import json, pathlib, re, shutil, subprocess, sys

src = (pathlib.Path(__file__).parent.parent / "addon/web/lookup.js").read_text(encoding="utf-8")
fn = re.search(r"// <deinflect>.*?// </deinflect>", src, re.S).group(0)
cases = {
    "持っていき": "持つ", "持って": "持つ", "降っている": "降る", "食べました": "食べる", "歩いて": "歩く",
    "泳いだ": "泳ぐ", "読んで": "読む", "話した": "話す", "勉強して": "勉強する", "行って": "行く",
    "見たい": "見る", "書かない": "書く", "高かった": "高い", "待たれる": "待つ", "飲める": "飲む",
    "忘れちゃった": "忘れる", "来て": "来る", "使っておく": "使う", "帰りました": "帰る",
}
node = shutil.which("node")
if not node:
    sys.exit("node not found")
js = fn + "\nconst c=" + json.dumps(cases, ensure_ascii=False) + ";const bad=[];" \
    "for(const [w,b] of Object.entries(c)){const r=ahDeinflect(w).map(x=>x.base);if(!r.includes(b))bad.push(w+' -> '+r.slice(0,6).join(','));}" \
    "const p=ahDeinflect('持っていき').find(x=>x.base==='持つ');console.log(JSON.stringify({bad,why:p&&p.why}));"
out = subprocess.run([node, "-e", js], capture_output=True, text=True, encoding="utf-8")
assert out.returncode == 0, out.stderr
res = json.loads(out.stdout)
assert not res["bad"], res["bad"]
assert res["why"] == ["stem", "ていく", "て-form"], res["why"]
print(f"ok: {len(cases)} words deinflect")
