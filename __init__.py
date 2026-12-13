"""Bento: all of Manu's add-ons in one. Each mod loads on its own, so one failure doesn't stop the rest."""
import importlib
import json
import os
import time
import traceback

from aqt import gui_hooks, mw
from aqt.qt import (QAction, QCheckBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QLineEdit, QMenu,
                     QScrollArea, Qt, QVBoxLayout, QWidget)
from aqt.utils import askUser, showInfo, showWarning, tooltip

from .core import modlist, shim, update

BUNDLE = __name__
mgr = mw.addonManager
HERE = os.path.dirname(__file__)
# Bento installed twice (a file install in "bento" and the AnkiWeb one in its number folder): both would add every
# menu, hook and script. The first one loaded stays; this one turns itself off from the next start.
# (Not "conflicts" in manifest.json: the file install's own folder is "bento", so it would switch itself off.)
_twin = getattr(mw, "bento_bundle", None)
if _twin and _twin != BUNDLE:
    mgr.toggleEnabled(BUNDLE, enable=False)
    _say = (f"Bento is installed twice. This copy (add-on folder {BUNDLE}) is now off, and the one in folder {_twin} "
            f"carries on.\n\nRestart Anki, then delete this copy (folder {BUNDLE}) in Tools > Add-ons.")
    mw.progress.single_shot(1000, lambda: showWarning(_say), requires_collection=False)  # once the window is up, even at the profile chooser
    try:  # stops this copy's import quietly, without Anki's "failed to load" error
        from aqt.addons import AbortAddonImport
    except ImportError:
        AbortAddonImport = ImportError
    raise AbortAddonImport()
mw.bento_bundle = BUNDLE
# Before the update below: Anki's backup then also keeps each mod's settings and files (shim.keep)
shim.install(mgr, BUNDLE)

# --- self-update from Google Drive (tools/sync.py --private puts builds in My Drive\Bento) ---
# Only the file install in "bento" on the normal Anki2 folder: never Test Anki (-b), never an AnkiWeb copy.
_LIVE = BUNDLE == "bento" and update.is_live_base(mgr.addonsFolder(), os.environ.get("APPDATA", ""))
_STAGED = os.path.join(os.path.dirname(mgr.addonsFolder()), "bento-update.ankiaddon")
if _LIVE:  # a build fetched last time goes in now, before any Bento file is open; the rest loads the new files
    _was = update.read_stamp(os.path.join(HERE, update.STAMP))
    _err = update.apply(mgr, _STAGED)
    if _err:
        mw.progress.single_shot(1500, lambda: showWarning("Bento couldn't update:\n" + _err), requires_collection=False)
    elif update.read_stamp(os.path.join(HERE, update.STAMP)) != _was:
        # this start still runs the old core/ next to the new theme and mods: one more restart puts it all on the new build
        mw.progress.single_shot(1500, lambda: tooltip("Bento updated. Restart Anki once more to finish.", period=8000),
                                requires_collection=False)


def _check_update():
    """In the background: a newer build on Drive is copied next to addons21, to go in at the next start."""
    if not _LIVE:
        return
    from aqt.operations import QueryOp

    def find(_col):
        have = update.read_stamp(os.path.join(HERE, update.STAMP))
        return any(update.fetch(f, have, _STAGED) for f in update.drive_folders())
    QueryOp(parent=mw, op=find, success=lambda got: got and tooltip(
        "Bento update ready. Restart Anki to use it.", period=6000)).failure(print).without_collection().run_in_background()


gui_hooks.profile_did_open.append(_check_update)


def _offer_auto_sync():
    """Once per computer: logged in to AnkiWeb but not syncing on open and close? Offer to turn it on."""
    def ask():
        try:
            if not mw.pm.sync_auth() or mw.pm.auto_syncing_enabled() or mw.pm.profile.get("bentoSyncAsked"):
                return
            mw.pm.profile["bentoSyncAsked"] = True  # a No is remembered too
            if askUser("Turn on sync when Anki opens and closes?"):
                mw.pm.profile["autoSync"] = True
        except Exception as e:
            print("bento auto sync offer:", e)
    mw.progress.single_shot(2000, ask)


gui_hooks.profile_did_open.append(_offer_auto_sync)
try:
    shim.restore(HERE)  # after an update: each mod's settings and files come back
except Exception:
    traceback.print_exc()

conf = shim.bundle_config(mgr.getConfig(BUNDLE))  # a hand-edited config with the wrong types can't stop the load
on = conf["mods"]
status = {}  # key -> "loaded" or why not
for key, orig, name in modlist.MODS:
    if on.get(key, True) is not True:
        status[key] = "off in the bundle's config"
    elif os.path.isdir(mgr.addonsFolder(orig)) and mgr.isEnabled(orig):
        status[key] = f"skipped: the original ({orig}) is still on"  # two copies would clash
    elif not os.path.isdir(os.path.join(HERE, "mods", key)):
        status[key] = "missing from the bundle (run sync.py)"
    else:
        try:
            importlib.import_module(f"{BUNDLE}.mods.{key}")
            status[key] = "loaded"
        except Exception:
            status[key] = "FAILED:\n" + traceback.format_exc()

# FSRS Helper pops "Please enable FSRS" after every answer when FSRS is off,
# even with its per-answer feature turned off. Only let it run with FSRS on.
if status.get("fsrs_helper") == "loaded":
    try:
        from .mods.fsrs_helper.schedule.disperse_siblings import disperse_siblings_when_review as disperse
        gui_hooks.reviewer_did_answer_card.remove(disperse)
        gui_hooks.reviewer_did_answer_card.append(lambda r, c, e: mw.col.get_config("fsrs") and disperse(r, c, e))
    except Exception:
        traceback.print_exc()

# Study Stats' "Past week" counts from the start of the calendar week, so it can
# read 0 min after a busy week. New users get a rolling 7 days. Saved settings win.
# Plain times too: "746 hours", not "746.32 hrs". Whole hours for the total, one decimal for the week
if status.get("study_stats") == "loaded":
    try:
        from .mods.study_stats.src.consts import Config as StudyStats
        cells = StudyStats.DEFAULT_CONFIG[StudyStats.CELLS_DATA]
        for cell in (StudyStats.DEFAULT_CELL_DATA, *cells):
            cell[StudyStats.USE_CALENDAR] = False
            cell[StudyStats.HRS_UNIT] = "hours"
            cell[StudyStats.OUTPUT] = "%range_hrs:p{1}"
        cells[0][StudyStats.OUTPUT] = "%range_hrs:p{0}"  # the Total cell
    except Exception:
        traceback.print_exc()

# Again and Good only: here, not in the theme, so turning the theme off doesn't bring Hard and Easy back.
# "again_good": false in the config brings them back
try:
    if not conf["again_good"]:
        raise LookupError("off in the bundle's config")
    from .core import answers
    gui_hooks.reviewer_will_init_answer_buttons.append(lambda btns, rev, card: answers.buttons(btns, rev._defaultEase()))
    gui_hooks.state_shortcuts_will_change.append(lambda state, keys: state == "review" and answers.drop_keys(keys))
    from anki.hooks import wrap
    from aqt.reviewer import Reviewer
    from aqt.utils import tr

    def _good_title(rev):  # PassFail titles Pass "key 2", a key dropped above: show the real one
        key = answers.good_key(mw.pm, rev._defaultEase())
        rev.bottom.web.eval(f"document.getElementById('defease')?.setAttribute('title', {json.dumps(tr.actions_shortcut_key(val=key))})")
    Reviewer._showEaseButtons = wrap(Reviewer._showEaseButtons, _good_title, "after")
    status["again_good"] = "loaded"
except LookupError as e:
    status["again_good"] = str(e)
except Exception:
    status["again_good"] = "FAILED:\n" + traceback.format_exc()

if conf["theme"]:
    try:
        importlib.import_module(f"{BUNDLE}.theme")
        status["theme"] = "loaded"
    except Exception:
        status["theme"] = "FAILED:\n" + traceback.format_exc()

try:
    with open(os.path.join(HERE, "load_log.txt"), "w", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n")
        f.write(json.dumps(status, indent=1, ensure_ascii=False) + "\n")
except OSError:
    pass

# a part that failed used to show only in Tools > Bento > Status: say so once, when the window is up
_failed = [k for k, s in status.items() if s.startswith("FAILED")]
if _failed:
    mw.progress.single_shot(1500, requires_collection=False, func=lambda: showWarning(
        "Part of Bento didn't load. The rest is working fine.\n\n"
        "Tools > Bento > Status shows which part, and load_log.txt in the Bento folder has the details."))


# --- Tools > Bento ---
def show_status():
    names = {"theme": "Theme", "again_good": "Again and Good only", **{k: n for k, _, n in modlist.MODS}}
    lines = [f"{names.get(key, key)}: {s.splitlines()[0]}" for key, s in status.items()]
    showInfo("\n".join(lines) + "\n\nFull errors: load_log.txt in the bundle folder.")


class Num(QDoubleSpinBox):
    """A number box that shows 7, not 7.000, takes 0.05 even where the default was 0, and ignores the mouse wheel
    until clicked, so scrolling the form can't change a value."""
    def __init__(self):
        super().__init__()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def textFromValue(self, v):
        return f"{v:.3f}".rstrip("0").rstrip(".")

    def wheelEvent(self, e):
        if self.hasFocus():
            super().wheelEvent(e)
        else:
            e.ignore()


def settings(key, name):
    addon = mgr.addonFromModule(f"{BUNDLE}.mods.{key}")
    action = mgr.configAction(addon)
    if action:  # the add-on's own settings window
        if action() is not False:
            return
    # no window of its own: a plain form, one row per setting (a tick box, a number or text).
    # Only lists and { } blocks stay as a line of JSON, which few add-ons have.
    old = mgr.getConfig(addon) or {}
    dlg = QDialog(mw)
    dlg.setWindowTitle(f"{name} settings")
    form_box, form = QWidget(), QFormLayout()
    form_box.setLayout(form)
    fields = {}
    for k, v in old.items():
        if isinstance(v, bool):
            w = QCheckBox()
            w.setChecked(v)
        elif isinstance(v, (int, float)):
            w = Num()
            w.setRange(-1e9, 1e9)
            w.setDecimals(3)
            w.setValue(v)
        elif isinstance(v, str):
            w = QLineEdit(v)
        else:
            w = QLineEdit(json.dumps(v, ensure_ascii=False))
            w.setToolTip("A list or block, written as JSON, for example [] or [\"2026-12-25\"].")
        fields[k] = w
        form.addRow(shim.pretty_key(k), w)
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setWidget(form_box)
    btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
    lay = QVBoxLayout(dlg)
    lay.addWidget(scroll)
    lay.addWidget(btns)
    dlg.resize(520, 480)

    def value(k, w):
        if isinstance(w, QCheckBox):
            return w.isChecked()
        if isinstance(w, Num):  # a whole number stays an int, so 7 isn't saved as 7.0
            return int(w.value()) if isinstance(old[k], int) and w.value().is_integer() else w.value()
        if isinstance(old[k], str):
            return w.text()
        return json.loads(w.text())

    def save():
        try:
            conf = {k: value(k, w) for k, w in fields.items()}
        except ValueError:
            return showWarning("A list setting isn't written right. Put it back as it was, for example [], and try again.")
        bad = shim.config_problems(old, conf)
        if bad:
            return showWarning("Not saved:\n" + "\n".join(bad))
        try:  # the last good settings, in user_files so an update keeps them
            keep = os.path.join(mgr.addonsFolder(addon), "user_files")
            os.makedirs(keep, exist_ok=True)
            with open(os.path.join(keep, "config-backup.json"), "w", encoding="utf-8") as f:
                json.dump(old, f, indent=2, ensure_ascii=False)
        except OSError:
            pass
        mgr.writeConfig(addon, conf)
        done = mgr.configUpdatedAction(addon)
        if done:
            done(conf)
        dlg.accept()

    btns.accepted.connect(save)
    btns.rejected.connect(dlg.reject)
    dlg.exec()


menu = QMenu("Bento", mw)
act = QAction("Status", mw)
act.triggered.connect(show_status)
menu.addAction(act)
sub = menu.addMenu("Add-on settings")
for key, _, name in modlist.MODS:
    if status[key] == "loaded":
        a = QAction(name, mw)
        a.triggered.connect(lambda _=False, k=key, n=name: settings(k, n))
        sub.addAction(a)
mw.form.menuTools.addMenu(menu)
