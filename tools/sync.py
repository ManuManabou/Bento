"""Copy the installed add-ons (Bento Helper from helper/) into mods/ and build dist/bento.ankiaddon.

Run it again whenever an original add-on updates: AnkiWeb updates don't reach the bundle.
Usage: python sync.py [--private] [addons21 folder]
The default is the public package: each add-on's default settings, and only data we may share.
--private keeps your own settings, and builds dist/bento-private.ankiaddon instead,
so it can't be mistaken for the public one. It writes your settings into mods/*/config.json: don't commit those.
"""
import hashlib
import json
import os
import shutil
import sys
import sqlite3
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# what goes in the package: the add-on at the repo root, not the README, tests or dev files
PARTS = ("__init__.py", "manifest.json", "config.json", "config.md", "core", "mods", "theme")
HELPER = os.path.join(ROOT, "helper")  # ours, so it builds from this repo
sys.path.insert(0, os.path.join(ROOT, "core"))
from modlist import MODS  # noqa: E402
import update  # noqa: E402

# meta.json and user_files are personal: settings, word lists, review logs. They never ship
SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", "meta.json", "user_files")
NOT_IN_PACKAGE = {"__pycache__", "meta.json", "load_log.txt", "user_files"}
# never shipped from your own setup: an AnkiConnect key, or the extra sites you let talk to it
PRIVATE = {"apiKey", "webCorsOriginList"}
# add-ons kept at the version already in mods/: newer upstream releases need a read first
# (FSRS Helper's newer "campaign" code uploads data to an outside server; Study Stats carries Bento's own edits,
# like imported history in its Total, that a fresh copy would wipe)
PINNED = {"fsrs_helper", "study_stats"}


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


def sync(src_root, clean=True):
    mods = os.path.join(ROOT, "mods")
    os.makedirs(mods, exist_ok=True)
    open(os.path.join(mods, "__init__.py"), "w").close()
    for key, orig, name in MODS:
        src, dst = HELPER if key == "bento_helper" else os.path.join(src_root, orig), os.path.join(mods, key)
        # your settings live in the installed bundle (Tools > Bento writes them there), not in the old originals
        mine = os.path.join(src_root, "bento", "mods", key)
        if key in PINNED:  # no settings either: nothing resets a pinned copy, so the public build would ship them
            print(f"keep {name}: pinned, not copied from {orig}")
            continue
        if not os.path.isdir(src):
            print(f"SKIP {name}: not installed ({orig}), skipped")
            continue
        # licence texts we added ourselves (LICENSE-*) aren't in the installed copy: keep them
        kept = {f: open(os.path.join(dst, f), "rb").read() for f in os.listdir(dst) if f.startswith("LICENSE-")} if os.path.isdir(dst) else {}
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(src, dst, ignore=SKIP)
        for f, data in kept.items():
            with open(os.path.join(dst, f), "wb") as out:
                out.write(data)
        if not clean:
            keep_settings(mine, dst)
        print(f"ok   {name}")


# built from downloads, not in git (README: Build the offline dictionary). Without them every Japanese tap finds
# nothing and Chinese gets no pinyin, so a package without them is no package
NEEDED = ("mods/bento_helper/data/jmdict.db", "mods/bento_helper/data/cedict.db", "mods/bento_helper/data/english.db",
          # the other setup languages (tools/build_wikt.py, helper/wikt_db.py)
          *(f"mods/bento_helper/data/{c}.db" for c in "ko es fr de it pt ru nl sv vi id tr pl".split()))
# the public package leaves them out: each downloads only for the languages picked (helper/dicts.py), from the
# "dictionaries" GitHub release. The private build keeps them in, so your own computers never wait on a download
DICTS = "mods/bento_helper/data/"


def dict_files(out_dir):
    """data/dicts.json (name -> the file to download, its sha256 and size) and a copy of each named by its hash in
    out_dir, ready to upload to the dictionaries release. A rebuilt dictionary gets a new name, so an older package
    still finds the file it knows."""
    entries = {}
    os.makedirs(out_dir, exist_ok=True)
    for need in NEEDED:
        src = os.path.join(ROOT, need)
        with open(src, "rb") as f:
            sha = hashlib.file_digest(f, "sha256").hexdigest()
        name = os.path.basename(need)
        file = f"{name.rsplit('.', 1)[0]}-{sha[:10]}.db"
        entries[name] = {"file": file, "sha256": sha, "size": os.path.getsize(src)}
        if not os.path.isfile(os.path.join(out_dir, file)):
            shutil.copyfile(src, os.path.join(out_dir, file))
    with open(os.path.join(ROOT, DICTS, "dicts.json"), "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=1)
    return entries


def build(clean=True, stamp=None):
    missing = [p for p in NEEDED if not os.path.isfile(os.path.join(ROOT, p))]
    if missing:
        sys.exit("Not built: missing " + ", ".join(missing) + ". Build the dictionaries first (README: Build the offline dictionary).")
    jd = sqlite3.connect(os.path.join(ROOT, NEEDED[0]))
    try:  # a build from before 27/12/2026 lacks the reading order (本 is ほん) and the kana spellings (このたび)
        old = (jd.execute("select max(rank) from k").fetchone()[0] or 0) <= 2 or jd.execute("pragma user_version").fetchone()[0] < 2
    except sqlite3.Error:
        old = False  # not a dictionary this can read (the tests' stand-in file)
    finally:
        jd.close()
    if old:
        sys.exit("Not built: jmdict.db is an old build. Rebuild it (README: Build the offline dictionary).")
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    dict_files(os.path.join(ROOT, "dist", "dictionaries"))
    leave_out = {os.path.normpath(os.path.join(ROOT, p)) for p in NEEDED} if clean else set()
    out = os.path.join(ROOT, "dist", "bento.ankiaddon" if clean else "bento-private.ankiaddon")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for part in PARTS:
            top = os.path.join(ROOT, part)
            walk = [(os.path.dirname(top), [], [part])] if os.path.isfile(top) else os.walk(top)
            for here, dirs, files in walk:
                dirs[:] = [d for d in dirs if d not in NOT_IN_PACKAGE]
                for f in files:
                    if f in NOT_IN_PACKAGE or f.endswith(".pyc"):
                        continue
                    full = os.path.join(here, f)
                    if os.path.normpath(full) in leave_out:
                        continue
                    z.write(full, os.path.relpath(full, ROOT).replace(os.sep, "/"))
        z.write(os.path.join(ROOT, "LICENSE"), "LICENSE")
        if stamp is not None:  # the build time: Bento on the other computer installs it when it's newer
            z.writestr(update.STAMP, str(stamp))
    return out


def publish(out, stamp, folders):
    """Copy the private build to the first Google Drive folder: the zip first, the stamp last, so a stamp never
    points at a zip that isn't there yet. Returns the folder, or None without one."""
    if not folders:
        return None
    folder = folders[0]
    dst = os.path.join(folder, update.NAME + ".ankiaddon")
    shutil.copyfile(out, dst + ".part")
    os.replace(dst + ".part", dst)
    with open(os.path.join(folder, update.NAME + ".txt"), "w", encoding="utf-8") as f:
        f.write(str(stamp))
    return folder


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")  # the Drive folder can be named in Japanese: never die printing it
    args = [a for a in sys.argv[1:] if a not in ("--clean", "--private")]  # --clean: the old flag, now the default
    clean = "--private" not in sys.argv
    src = args[0] if args else os.path.join(os.environ["APPDATA"], "Anki2", "addons21")
    sync(src, clean)
    if clean:
        print("Built", build(clean))
    else:
        stamp = int(time.time())
        out = build(clean, stamp)
        print("Built", out)
        folder = publish(out, stamp, update.drive_folders(create=True))
        print(f"Copied to {folder}" if folder else "Google Drive not found: copy dist/bento-private.ankiaddon by hand")
