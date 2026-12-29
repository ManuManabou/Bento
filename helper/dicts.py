"""The big dictionaries come down one language at a time, only for the languages someone picks (Manu, 27/12/2026).

The public package ships without them and data/dicts.json (written by tools/sync.py) names each file, its sha256 and
size. They download from the "dictionaries" GitHub release into user_files/dicts/, which an update keeps (core/shim.py).
A copy in data/ wins: the repo and the private build still carry them.
"""
import hashlib
import json
import os
import pathlib
import threading
import urllib.request

try:
    from .decks import lang_name
    from .i18n import t
except ImportError:  # tests import this folder as top-level modules
    from decks import lang_name
    from i18n import t

HERE = pathlib.Path(__file__).parent
DATA = HERE / "data"


def save_dir(here):
    """bento/user_files/dicts in the bundle: Anki keeps that folder through any update, even one opened with Anki
    closed, which installs before Bento loads and so before Bento can keep its mods' own files (28/12/2026)."""
    return here.parent.parent / "user_files" / "dicts" if here.parent.name == "mods" else here / "user_files" / "dicts"


def move_old(old, new):
    """Downloads from before (the mod's own user_files/dicts) move to where an update keeps them."""
    if not old.is_dir() or old == new:
        return
    new.mkdir(parents=True, exist_ok=True)
    for f in old.iterdir():
        if not (new / f.name).exists():
            os.replace(f, new / f.name)
    import shutil
    shutil.rmtree(old, ignore_errors=True)


SAVE = save_dir(HERE)
try:
    move_old(HERE / "user_files" / "dicts", SAVE)
except OSError as e:  # a locked file stays where it was this time; path() still finds the new place's copies
    print("bento dicts move:", e)
URL = os.environ.get("BENTO_DICT_URL") or "https://github.com/ManuManabou/Bento/releases/download/dictionaries/"
# the languages with a file of their own; any other language (one typed in) looks words up on Wiktionary
FOR = {"Japanese": "jmdict.db", "Chinese": "cedict.db", "English": "english.db", "Korean": "ko.db", "Spanish": "es.db",
       "French": "fr.db", "German": "de.db", "Italian": "it.db", "Portuguese": "pt.db", "Russian": "ru.db", "Dutch": "nl.db",
       "Swedish": "sv.db", "Vietnamese": "vi.db", "Indonesian": "id.db", "Turkish": "tr.db", "Polish": "pl.db"}
SIZE_MB = {"jmdict.db": 32, "cedict.db": 18, "english.db": 8, "ko.db": 11, "es.db": 9, "fr.db": 7, "de.db": 9, "it.db": 9,
           "pt.db": 8, "ru.db": 14, "nl.db": 6, "sv.db": 7, "vi.db": 4, "id.db": 2, "tr.db": 3, "pl.db": 11}  # measured 27/12/2026
_lock = threading.Lock()
done = []  # called with a file's name once it's down (wikt_db looks for it again at once)
_busy = set()
failed = set()  # the last try at these didn't come down: the popup says so instead of "getting" (28/12/2026)


def manifest(data=DATA):
    try:
        return json.loads((data / "dicts.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def path(name, data=DATA, save=SAVE) -> pathlib.Path:
    """Where name is, or will be once it's down: data/ when it ships there, else its user_files copy."""
    if (data / name).is_file():
        return data / name
    entry = manifest(data).get(name)
    return save / entry["file"] if entry else data / name


def have(name, data=DATA, save=SAVE) -> bool:
    return path(name, data, save).is_file()


def missing(langs, data=DATA, save=SAVE) -> list:
    """The files these languages need that aren't here yet, each once."""
    out = []
    for lang in langs:
        name = FOR.get(lang)
        if name and name not in out and not have(name, data, save):
            out.append(name)
    return out


def fetch(name, data=DATA, save=SAVE, url=None, opener=urllib.request.urlopen):
    """Download name, check its sha256, then move it into place (a broken download never counts as there).
    Older copies of it go. Raises OSError or ValueError."""
    entry = manifest(data)[name]
    save.mkdir(parents=True, exist_ok=True)
    part, h = save / (entry["file"] + ".part"), hashlib.sha256()
    req = urllib.request.Request((url or URL) + entry["file"], headers={"User-Agent": "bento"})
    with opener(req, timeout=60) as r, open(part, "wb") as f:
        while chunk := r.read(1 << 16):
            h.update(chunk)
            f.write(chunk)
    if h.hexdigest() != entry["sha256"]:
        part.unlink(missing_ok=True)
        raise ValueError(f"{name}: the download didn't match")
    os.replace(part, save / entry["file"])
    stem = name.rsplit(".", 1)[0] + "-"
    for old in save.glob(stem + "*"):
        if old.name != entry["file"]:
            old.unlink(missing_ok=True)


def ensure(langs, say=lambda text: None, data=DATA, save=SAVE):
    """Download what these languages still need, one file after another, off the main thread.
    say: a short line for the person (called from the download thread: the caller moves it to the main thread)."""
    names = [n for n in missing(langs, data, save) if n in manifest(data)]
    with _lock:
        names = [n for n in names if n not in _busy]
        _busy.update(names)
    if not names:
        return None

    def run():
        try:
            for n in names:
                lang = lang_name(next(k for k, v in FOR.items() if v == n))
                say(t("Getting the {lang} dictionary ({mb} MB)…", lang=lang, mb=SIZE_MB.get(n, 1)))
                try:
                    fetch(n, data, save)
                    failed.discard(n)
                    for f in done:
                        f(n)
                    say(t("The {lang} dictionary is ready.", lang=lang))
                except Exception:  # a cut-off reply (http.client.IncompleteRead) is no OSError
                    failed.add(n)
                    say(t("Bento couldn’t get the {lang} dictionary. Check you’re online. It’ll try again next time Anki opens.", lang=lang))
        finally:
            with _lock:
                _busy.difference_update(names)
    th = threading.Thread(target=run, daemon=True)
    th.start()
    return th


def busy(name) -> bool:
    return name in _busy
