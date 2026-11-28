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
        shim.install(self.mgr, "bento")

    def test_mod_gets_its_own_folder(self):
        self.assertEqual(self.mgr.addonFromModule("bento.mods.kanji_grid"), "bento/mods/kanji_grid")
        self.assertEqual(self.mgr.addonFromModule("bento.mods.study_stats.web.view"), "bento/mods/study_stats")

    def test_folder_name_maps_to_itself(self):  # FSRS Helper passes the folder back in
        self.assertEqual(self.mgr.addonFromModule("bento/mods/fsrs_helper"), "bento/mods/fsrs_helper")

    def test_others_unchanged(self):
        self.assertEqual(self.mgr.addonFromModule("bento"), "bento")
        self.assertEqual(self.mgr.addonFromModule("1234567890.web_content"), "1234567890")
        self.assertEqual(self.mgr.addonFromModule("bento_other.mods.x"), "bento_other")

    def test_web_exports_from_two_mods(self):
        self.mgr.setWebExports("bento.mods.study_stats", r"web.*")
        self.mgr.setWebExports("bento.mods.bento_helper", r"web/.*")
        self.assertTrue(served(self.mgr, "/_addons/bento/mods/study_stats/web/stats.css"))
        self.assertTrue(served(self.mgr, "/_addons/bento/mods/bento_helper/web/lookup.js"))
        self.assertFalse(served(self.mgr, "/_addons/bento/mods/bento_helper/__init__.py"))
        self.assertFalse(served(self.mgr, "/_addons/bento/config.json"))

    def test_bundle_own_exports_keep_the_mods(self):  # the theme loads after the mods
        self.mgr.setWebExports("bento.mods.study_stats", r"web.*")
        self.mgr.setWebExports("bento.theme", r"theme/.*\.css")
        self.assertTrue(served(self.mgr, "/_addons/bento/mods/study_stats/web/assets/left.svg"))
        self.assertTrue(served(self.mgr, "/_addons/bento/theme/sumi.css"))
        self.assertFalse(served(self.mgr, "/_addons/bento/config.json"))

    def test_plain_addon_web_exports_untouched(self):
        self.mgr.setWebExports("other_addon", r"web/.*")
        self.assertEqual(self.mgr.getWebExports("other_addon"), r"web/.*")


if __name__ == "__main__":
    unittest.main()
