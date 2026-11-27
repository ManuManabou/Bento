"""The shim against a fake add-on manager that copies how Anki 26 resolves names and serves web files."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bundle"))
import shim  # noqa: E402


class FakeManager:
    """Same name rules as aqt.addons.AddonManager."""
    def __init__(self):
        self._webExports = {}

    def addonFromModule(self, module):
        return module.split(".")[0]

    def setWebExports(self, module, pattern):
        self._webExports[self.addonFromModule(module)] = pattern

    def getWebExports(self, addon):
        return self._webExports.get(addon)


def served(mgr, path):
    """Like aqt.mediasrv: /_addons/<addon>/<sub_path>, allowed if the pattern fully matches."""
    addon, sub = path[len("/_addons/"):].split("/", 1)
    pattern = mgr.getWebExports(addon)
    return bool(pattern and re.fullmatch(pattern, sub))


class ShimTest(unittest.TestCase):
    def setUp(self):
        self.mgr = FakeManager()
        shim.install(self.mgr, "anki_bundle")

    def test_mod_gets_its_own_folder(self):
        self.assertEqual(self.mgr.addonFromModule("anki_bundle.mods.kanji_grid"), "anki_bundle/mods/kanji_grid")
        self.assertEqual(self.mgr.addonFromModule("anki_bundle.mods.heatmap.libaddon.platform"), "anki_bundle/mods/heatmap")

    def test_folder_name_maps_to_itself(self):  # FSRS Helper passes the folder back in
        self.assertEqual(self.mgr.addonFromModule("anki_bundle/mods/fsrs_helper"), "anki_bundle/mods/fsrs_helper")

    def test_others_unchanged(self):
        self.assertEqual(self.mgr.addonFromModule("anki_bundle"), "anki_bundle")
        self.assertEqual(self.mgr.addonFromModule("1771074083.web_content"), "1771074083")
        self.assertEqual(self.mgr.addonFromModule("anki_bundle_other.mods.x"), "anki_bundle_other")

    def test_web_exports_from_two_mods(self):
        self.mgr.setWebExports("anki_bundle.mods.heatmap", r"web.*")
        self.mgr.setWebExports("anki_bundle.mods.anki_helper", r"web/.*")
        self.assertTrue(served(self.mgr, "/_addons/anki_bundle/mods/heatmap/web/heatmap.css"))
        self.assertTrue(served(self.mgr, "/_addons/anki_bundle/mods/anki_helper/web/lookup.js"))
        self.assertFalse(served(self.mgr, "/_addons/anki_bundle/mods/anki_helper/__init__.py"))
        self.assertFalse(served(self.mgr, "/_addons/anki_bundle/config.json"))

    def test_heatmap_patch_gives_web_base(self):
        name = "anki_bundle.mods.heatmap.libaddon.platform"
        addon = self.mgr.addonFromModule(name.rsplit(".", 2)[0])
        self.mgr.setWebExports("anki_bundle.mods.heatmap", r"web.*")
        self.assertTrue(served(self.mgr, f"/_addons/{addon}/web/x.js"))

    def test_bundle_own_exports_keep_the_mods(self):  # the theme loads after the mods
        self.mgr.setWebExports("anki_bundle.mods.heatmap", r"web.*")
        self.mgr.setWebExports("anki_bundle.theme", r"theme/.*\.css")
        self.assertTrue(served(self.mgr, "/_addons/anki_bundle/mods/heatmap/web/assets/left.svg"))
        self.assertTrue(served(self.mgr, "/_addons/anki_bundle/theme/sumi.css"))
        self.assertFalse(served(self.mgr, "/_addons/anki_bundle/config.json"))

    def test_plain_addon_web_exports_untouched(self):
        self.mgr.setWebExports("mimitori", r"web/.*")
        self.assertEqual(self.mgr.getWebExports("mimitori"), r"web/.*")


if __name__ == "__main__":
    unittest.main()
