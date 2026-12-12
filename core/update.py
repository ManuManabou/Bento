"""Self-update from Google Drive. tools/sync.py --private drops the build and a stamp file in My Drive\\Bento;
Bento fetches a newer one on profile open and installs it at the next start, before any of its files are open
(Windows locks the open dictionary, so an install while Anki runs fails). No Anki imports: sync.py uses this too."""
import os
import shutil
import sys
import zipfile

NAME = "bento-private"
STAMP = "build.txt"


def drive_folders(create=False):
    """<X>:\\My Drive\\Bento on each drive labelled "Google Drive" (the letter differs between computers)."""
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
            folder = os.path.join(root, "My Drive", "Bento")
            if create:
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
        if zip_stamp(part) != want:  # changed while copying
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
    try:
        result = mgr.install(staged)
        return None if type(result).__name__ == "InstallOk" else str(getattr(result, "errmsg", result))
    except Exception as e:
        return str(e) or type(e).__name__
    finally:
        try:
            os.remove(staged)
        except OSError:
            pass
