"""Self-update from Google Drive. tools/sync.py --private drops the build and a stamp file in My Drive\\Bento;
Bento fetches a newer one as Anki starts and installs it right then, before any of its files are open
(Windows locks the open dictionary, so an install while Anki runs fails). No Anki imports: sync.py uses this too."""
import json
import os
import shutil
import sys
import zipfile

NAME = "bento-private"
STAMP = "build.txt"


def drive_folders(create=False):
    """<X>:\\My Drive\\Bento (or マイドライブ) on each drive labelled "Google Drive" (the letter differs between computers)."""
    if sys.platform != "win32":
        return []
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        mask, out = k32.GetLogicalDrives(), []
        for i in range(26):
            if not mask >> i & 1:
                continue
            root = chr(65 + i) + ":\\"
            if k32.GetDriveTypeW(root) not in (2, 3, 4):  # removable, fixed, network: skips CD drives that would wait
                continue
            label = ctypes.create_unicode_buffer(261)
            if not k32.GetVolumeInformationW(root, label, 261, None, None, None, None, 0) or label.value != "Google Drive":
                continue
            for mine in ("My Drive", "マイドライブ"):  # Drive names it in its display language
                folder = os.path.join(root, mine, "Bento")
                if create and os.path.isdir(os.path.join(root, mine)):
                    os.makedirs(folder, exist_ok=True)
                if os.path.isdir(folder):
                    out.append(folder)
        return out
    except Exception as e:
        print("bento update: drive lookup:", e)
        return []


def read_stamp(path):
    try:
        with open(path, encoding="utf-8") as f:
            return int(f.read().strip())
    except (OSError, ValueError):
        return 0


def zip_stamp(path):
    try:
        with zipfile.ZipFile(path) as z:
            return int(z.read(STAMP).decode().strip())
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        return 0


def is_live_base(addons_folder, appdata):
    """Only the normal Anki2 folder updates itself: a -b base (Test Anki) never does."""
    norm = lambda p: os.path.normcase(os.path.normpath(p))
    return norm(os.path.dirname(addons_folder)) == norm(os.path.join(appdata, "Anki2"))


def sound(path):
    """Every file in the zip reads back and it installs as "bento": a broken or wrong build never gets staged."""
    try:
        with zipfile.ZipFile(path) as z:
            return z.testzip() is None and json.loads(z.read("manifest.json")).get("package") == "bento"
    except Exception:
        return False


def fetch(folder, installed, staged):
    """Copy a newer build from folder to staged. False when there's none, or the zip doesn't match its stamp yet
    (Drive still uploading it): the next start tries again."""
    want = read_stamp(os.path.join(folder, NAME + ".txt"))
    src = os.path.join(folder, NAME + ".ankiaddon")
    if want <= installed or zip_stamp(src) != want:
        return False
    part = staged + ".part"
    try:
        shutil.copyfile(src, part)
        if zip_stamp(part) != want or not sound(part):  # changed while copying, or broken
            os.remove(part)
            return False
        os.replace(part, staged)
        return True
    except OSError as e:
        print("bento update: fetch:", e)
        if os.path.exists(part):
            os.remove(part)
        return False


def apply(mgr, staged):
    """Install a staged build with Anki's own installer (settings in meta.json stay). The staged file goes either
    way, so a bad one can't fail on every start. None when fine or nothing staged, else the error."""
    if not os.path.isfile(staged):
        return None
    meta = os.path.join(mgr.addonsFolder("bento"), "meta.json")  # Bento's own settings: Anki writes it back only on success
    try:
        with open(meta, "rb") as f:
            saved = f.read()
    except OSError:
        saved = None
    err = None
    try:
        result = mgr.install(staged)
        if type(result).__name__ != "InstallOk":
            err = str(getattr(result, "errmsg", result))
    except Exception as e:
        err = str(e) or type(e).__name__
    if err and saved and not os.path.exists(meta):  # a half-done install: keep the settings for the next try
        try:
            os.makedirs(os.path.dirname(meta), exist_ok=True)
            with open(meta, "wb") as f:
                f.write(saved)
        except OSError:
            pass
    try:
        os.remove(staged)
    except OSError:
        pass
    return err
