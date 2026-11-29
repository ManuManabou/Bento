"""Copy the installed add-ons into bundle/mods and build dist/bento.ankiaddon.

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

# meta.json and user_files are personal: settings, word lists, review logs. They never ship
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", "meta.json", "user_files")
NOT_IN_PACKAGE = {"__pycache__", "meta.json", "load_log.txt", "user_files"}
# never shipped from your own setup: an AnkiConnect key, or the extra sites you let talk to it
PRIVATE = {"apiKey", "webCorsOriginList"}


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
    conf.update({k: v for k, v in mine.items() if k not in PRIVATE})
    with open(path, "w", encoding="utf-8") as f:
        json.dump(conf, f, indent=2, ensure_ascii=False)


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
        print(f"ok   {name}")


def build():
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    out = os.path.join(ROOT, "dist", "bento.ankiaddon")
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
