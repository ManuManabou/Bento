"""Write the phone card look (helper/web/card-phone.*) into note types over AnkiConnect, so AnkiMobile and AnkiDroid
draw the Bento back with no add-on. Adds the PC's picked accent and the grammar points not met yet (same scan as
known.py). Template text and CSS only: a normal sync, never a full one. Anki must be open on the PC.

    python tools/phone_cards.py            # Basic and Basic Sentence Farming
    python tools/phone_cards.py --dry      # show what would change, write nothing
"""
import json
import os
import pathlib
import re
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "helper"), str(ROOT / "theme")]
import grammar, known, notes, palette  # noqa: E402  (pure modules, no Anki imports)

LIVE = pathlib.Path(os.environ["APPDATA"]) / "Anki2" / "addons21" / "bento"
MODELS = ["Basic", "Basic Sentence Farming"]
FONT = "_Murecho.woff2"  # same name as starter.FONT; the underscore keeps Check Media from deleting it


def ac(action, **params):
    req = urllib.request.Request("http://localhost:8765", json.dumps({"action": action, "version": 6, "params": params}).encode())
    r = json.loads(urllib.request.urlopen(req).read())
    if r["error"]:
        raise RuntimeError(f"{action}: {r['error']}")
    return r["result"]


def accent():
    """(light, dark) accent the PC theme shows on Sumi pages, like theme.phone_accent()."""
    meta = LIVE / "meta.json"
    cfg = (json.loads(meta.read_text(encoding="utf-8")).get("config") if meta.exists() else None) \
        or json.loads((LIVE / "config.json").read_text(encoding="utf-8"))
    acc = palette.pick(cfg.get("look"))[1]
    return palette.shown("sumi", acc, False)["acc"], palette.shown("sumi", acc, True)["acc"]


def unmet():
    """Grammar points not met on a mature card yet: known._rescan's grammar half, over AnkiConnect."""
    points, seen = grammar.load(), set()
    ids = ac("findNotes", query=known.QUERY)
    for i in range(0, len(ids), 500):
        for n in ac("notesInfo", notes=ids[i:i + 500]):
            t = notes.texts({k: v["value"] for k, v in n["fields"].items()})
            if t and known.KANA.search(t[0]):
                seen |= grammar.found(known.plain(t[0]), points)
    user = known.user_words(str(LIVE / "mods" / "bento_helper" / "user_files" / "grammar.txt"))
    have = grammar.known_labels(seen, user, points)
    return [{k: p[k] for k in ("label", "level", "meaning", "rx")} for p in points if p["label"] not in have]


def build(points, pair):
    web = ROOT / "helper" / "web"
    data = json.dumps(points, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    js = f"var BENTO_GRAMMAR = {data};\n" + (web / "card-phone.js").read_text(encoding="utf-8")
    css = (web / "card-phone.css").read_text(encoding="utf-8")
    it = iter(pair)
    css, n = re.subn(r"--accent: #[0-9a-fA-F]{6};", lambda _: "--accent: %s;" % next(it), css, count=2)
    assert n == 2, "card-phone.css lost its two --accent lines"
    return js, css


def font(dry):
    """card-phone.css loads _Murecho.woff2 from media; AnkiDroid shows an error on every card when it's missing.
    Phones match names by case, so the file must be named exactly FONT. Written straight into the media folder:
    storeMediaFile can lowercase the name, and the PC's file system ignores case."""
    d = pathlib.Path(ac("getMediaDirPath"))
    names = os.listdir(d)
    if FONT in names:
        return
    old = next((n for n in names if n.lower() == FONT.lower()), None)
    print(f"{FONT} missing from media", "(dry: not changed)" if dry else f"-> {'renaming ' + old if old else 'adding'}")
    if dry:
        return
    if old:
        (d / old).rename(d / FONT)
    else:
        (d / FONT).write_bytes((ROOT / "theme" / "fonts" / "Murecho.woff2").read_bytes())


def main(dry=False):
    points, pair = unmet(), accent()
    js, css = build(points, pair)
    print(f"accent {pair}, {len(points)} unmet grammar points, script {len(js) // 1024} KB")
    font(dry)
    backup, todo = {}, []
    for m in MODELS:
        t = ac("modelTemplates", modelName=m)
        backup[m] = {"tmpls": t, "css": ac("modelStyling", modelName=m)["css"]}
        head = t["Card 1"]["Back"].split("<script>")[0].rstrip() + "\n"  # each note type keeps its own fields
        if 'class="rows"' not in head or "{{Back}}" not in head:
            sys.exit(f"{m}: back template isn't the Bento one, nothing written")
        back = f"{head}<script>\n{js}</script>"
        same = back == t["Card 1"]["Back"] and css == backup[m]["css"]
        print(m, "unchanged" if same else "will change")
        if not same:
            todo.append((m, t["Card 1"]["Front"], back))
    if dry or not todo:
        return
    out = ROOT / "anki-mockup" / "backups"  # git ignores this folder
    out.mkdir(parents=True, exist_ok=True)
    f = out / time.strftime("before-phone-cards-%Y%m%d-%H%M%S.json")
    f.write_text(json.dumps(backup, ensure_ascii=False), encoding="utf-8")
    print("backup:", f)
    for m, front, back in todo:
        ac("updateModelTemplates", model={"name": m, "templates": {"Card 1": {"Front": front, "Back": back}}})
        ac("updateModelStyling", model={"name": m, "css": css})


if __name__ == "__main__":
    main("--dry" in sys.argv)
