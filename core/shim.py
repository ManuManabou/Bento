"""Make add-ons inside the bundle act as if they were installed on their own.

Anki finds an add-on's folder from the first part of its module name. A mod at
anki_bundle.mods.kanji_grid would look like "anki_bundle", so it would share
the bundle's config. The patch maps it to "anki_bundle/mods/kanji_grid", the
real folder, so config.json, meta.json and user_files all work as before.

No Anki imports: it patches the manager it gets, so tests can pass a fake one.
"""
import re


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

    mgr.addonFromModule = addonFromModule
    mgr.setWebExports = setWebExports
