"""Make add-ons inside the bundle act as if they were installed on their own.

Anki finds an add-on's folder from the first part of its module name. A mod at
bento.mods.study_stats would look like "bento", so it would share
the bundle's config. The patch maps it to "bento/mods/study_stats", the
real folder, so config.json, meta.json and user_files all work as before.

No Anki imports: it patches the manager it gets, so tests can pass a fake one.
"""
import os
import re
import shutil

SAVED = ("meta.json", "user_files")  # what Anki would keep for an add-on of its own


def install(mgr, bundle):
    prefix = bundle + ".mods."
    from_module = mgr.addonFromModule
    set_exports = mgr.setWebExports
    exports = {}  # "mods/<key>" -> pattern

    def addonFromModule(module):
        if module.startswith(prefix):
            return f"{bundle}/mods/{module[len(prefix):].split('.')[0]}"
        return from_module(module)

    # Anki serves /_addons/<first folder>/<rest>, so web files of every mod go
    # under one pattern for the bundle folder. The bundle's own files (the theme)
    # join that pattern too, or they'd replace the mods' one.
    def setWebExports(module, pattern):
        addon = addonFromModule(module)
        if addon != bundle and not addon.startswith(bundle + "/"):
            return set_exports(module, pattern)
        exports[addon[len(bundle) + 1:]] = pattern
        set_exports(bundle, "|".join(f"(?:{re.escape(rel)}/(?:{p}))" if rel else f"(?:{p})"
                                     for rel, p in exports.items()))

    # An update deletes the bundle folder and keeps only bento/user_files. So each
    # mod's settings and files move in there first, and restore() puts them back.
    backup = mgr.backupUserFiles

    def backupUserFiles(sid):
        if sid == bundle:
            keep(mgr.addonsFolder(bundle))
        return backup(sid)

    mgr.addonFromModule = addonFromModule
    mgr.setWebExports = setWebExports
    mgr.backupUserFiles = backupUserFiles


def keep(root):
    """Copy mods/<key>/{meta.json,user_files} to user_files/mods/<key>/, exactly: a file the mod removed leaves the
    copy too, or restore() would put it back at every start. Built beside the old copy, then swapped in."""
    mods = os.path.join(root, "mods")
    for key in os.listdir(mods) if os.path.isdir(mods) else []:
        if not os.path.isdir(os.path.join(mods, key)):
            continue
        kept = os.path.join(root, "user_files", "mods", key)
        new, old = kept + ".new", kept + ".old"
        shutil.rmtree(new, ignore_errors=True)
        for name in SAVED:
            src = os.path.join(mods, key, name)
            dst = os.path.join(new, name)
            if os.path.isdir(src):
                shutil.copytree(src, dst)
            elif os.path.isfile(src):
                os.makedirs(new, exist_ok=True)
                shutil.copy2(src, dst)
        shutil.rmtree(old, ignore_errors=True)
        if os.path.isdir(kept):
            os.replace(kept, old)
        if os.path.isdir(new):
            os.replace(new, kept)
        shutil.rmtree(old, ignore_errors=True)


def restore(root):
    """After an update, put kept files back: only the ones the mod lacks, so a normal start never writes the last
    close's copy over newer files. The copy stays (keep() refreshes it at each close): an update opened with Anki
    closed, before any profile closed, still finds one. A removed mod's files stay kept."""
    kept = os.path.join(root, "user_files", "mods")
    for key in os.listdir(kept) if os.path.isdir(kept) else []:
        dst = os.path.join(root, "mods", key)
        if not os.path.isdir(dst):
            continue
        src = os.path.join(kept, key)
        for d, _dirs, files in os.walk(src):
            to = os.path.join(dst, os.path.relpath(d, src))
            for f in files:
                if not os.path.exists(os.path.join(to, f)):
                    os.makedirs(to, exist_ok=True)
                    shutil.copy2(os.path.join(d, f), os.path.join(to, f))


def bundle_config(conf):
    """The bundle's config with safe types: a hand-edited null, list or "false" can't break the load.
    Switches count as on only when they are true (missing means on)."""
    conf = conf if isinstance(conf, dict) else {}
    mods = conf.get("mods")
    return {**conf, "mods": mods if isinstance(mods, dict) else {},
            "theme": conf.get("theme", True) is True, "again_good": conf.get("again_good", True) is True}


KIND = ((bool, "true or false"), ((int, float), "a number"), (str, "text"), (list, "a list"), (dict, "a { ... } block"))


_WORDS = {"fsrs": "FSRS", "jlpt": "JLPT levels", "ivl": "interval", "sub": "subdeck", "nextbest": "next best", "lookup": "word lookup"}


def pretty_key(key):
    """A config key as a form label: "days_to_reschedule" -> "Days to reschedule", "fsrs_stats" -> "FSRS stats"."""
    words = [_WORDS.get(w, w) for w in str(key).replace("-", "_").split("_") if w]
    return " ".join(words)[:1].upper() + " ".join(words)[1:] if words else str(key)


def config_problems(old, new):
    """What's wrong with a hand-edited config, in plain words. Each key keeps its type; null takes anything."""
    if not isinstance(new, dict):
        return ["The settings must be one { ... } block."]
    out = []
    for k, v in (old or {}).items():
        if k not in new:
            out.append(f'"{k}" is missing.')
            continue
        for t, say in KIND:
            if isinstance(v, t):  # bool is an int in Python: true never passes as a number, or 1 as true
                if not isinstance(new[k], t) or isinstance(new[k], bool) != isinstance(v, bool):
                    out.append(f'"{k}" should be {say}.')
                break
    return out
