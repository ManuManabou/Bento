"""Copy the installed add-ons into bundle/mods and build dist/anki_bundle.ankiaddon.

Run it again whenever an original add-on updates: AnkiWeb updates don't reach the bundle.
Usage: python sync.py [addons21 folder]
"""
import json
import os
import shutil
import sys
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
BUNDLE = os.path.join(ROOT, "bundle")
sys.path.insert(0, BUNDLE)
from modlist import MODS  # noqa: E402

SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", "meta.json")
NOT_IN_PACKAGE = {"__pycache__", "meta.json", "load_log.txt"}

# Review Heatmap reads its folder name from the first part of __name__. Ask Anki instead,
# so it works inside the bundle too (same answer when installed on its own).
PATCHES = {
    "heatmap": ("libaddon/platform.py",
                'MODULE_ADDON = name_components[0]\nMODULE_LIBADDON = name_components[1]',
                'MODULE_ADDON = mw.addonManager.addonFromModule(__name__.rsplit(".", 2)[0])\n'
                'MODULE_LIBADDON = __name__.rsplit(".", 2)[1]'),
}


def keep_settings(src, dst):
    """Put the user's current settings (meta.json "config") into the copy's config.json."""
    try:
        with open(os.path.join(src, "meta.json"), encoding="utf-8") as f:
            mine = json.load(f).get("config")
    except (OSError, ValueError):
        return
    if not mine:
        return
    path = os.path.join(dst, "config.json")
    conf = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            conf = json.load(f)
    conf.update(mine)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(conf, f, indent=2, ensure_ascii=False)


def patch(dst, rel, old, new):
    path = os.path.join(dst, rel)
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    crlf = "\r\n" in text
    text = text.replace("\r\n", "\n")
    if old not in text:
        raise SystemExit(f"Patch target not found in {rel}: the add-on changed, check it by hand.")
    text = text.replace(old, new)
    with open(path, "w", encoding="utf-8", newline="\r\n" if crlf else "\n") as f:
        f.write(text)


def sync(src_root):
    mods = os.path.join(BUNDLE, "mods")
    os.makedirs(mods, exist_ok=True)
    open(os.path.join(mods, "__init__.py"), "w").close()
    for key, orig, name in MODS:
        src, dst = os.path.join(src_root, orig), os.path.join(mods, key)
        if not os.path.isdir(src):
            print(f"SKIP {name}: not installed ({orig}), skipped")
            continue
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst, ignore=SKIP)
        keep_settings(src, dst)
        if key in PATCHES:
            patch(dst, *PATCHES[key])
        print(f"ok   {name}")


def build():
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    out = os.path.join(ROOT, "dist", "anki_bundle.ankiaddon")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for here, dirs, files in os.walk(BUNDLE):
            dirs[:] = [d for d in dirs if d not in NOT_IN_PACKAGE]
            for f in files:
                if f in NOT_IN_PACKAGE or f.endswith(".pyc"):
                    continue
                full = os.path.join(here, f)
                z.write(full, os.path.relpath(full, BUNDLE).replace(os.sep, "/"))
    return out


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ["APPDATA"], "Anki2", "addons21")
    sync(src)
    print("Built", build())
