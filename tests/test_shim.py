"""The shim against a fake add-on manager that copies how Anki 26 resolves names and serves web files."""
import os
import re
import shutil
import sys
import tempfile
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

    def addonsFolder(self, addon):
        return os.path.join(self.root, addon)

    def backupUserFiles(self, sid):
        self.backed_up = sid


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



def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class UpdateTest(unittest.TestCase):
    """Anki keeps only <addon>/user_files on an update, so each mod's settings and files must ride along there."""
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.mgr = FakeManager()
        self.mgr.root = self.root
        shim.install(self.mgr, "bento")
        self.b = os.path.join(self.root, "bento")
        write(os.path.join(self.b, "mods", "bento_helper", "meta.json"), '{"config": {"a": 1}}')
        write(os.path.join(self.b, "mods", "bento_helper", "user_files", "known.txt"), "猫")

    def tearDown(self):
        shutil.rmtree(self.root)

    def update(self):
        """What Anki does: back up, delete the folder but user_files, unpack the new copy."""
        self.mgr.backupUserFiles("bento")
        self.assertEqual(self.mgr.backed_up, "bento")  # Anki's own backup still runs
        shutil.rmtree(os.path.join(self.b, "mods"))
        write(os.path.join(self.b, "mods", "bento_helper", "config.json"), '{"a": 0}')

    def test_settings_and_files_survive_an_update(self):
        self.update()
        shim.restore(self.b)
        self.assertEqual(read(os.path.join(self.b, "mods", "bento_helper", "meta.json")), '{"config": {"a": 1}}')
        self.assertEqual(read(os.path.join(self.b, "mods", "bento_helper", "user_files", "known.txt")), "猫")
        self.assertEqual(read(os.path.join(self.b, "mods", "bento_helper", "config.json")), '{"a": 0}')
        self.assertFalse(os.path.exists(os.path.join(self.b, "user_files", "mods", "bento_helper")))

    def test_other_addons_untouched(self):
        self.mgr.backupUserFiles("1234567890")
        self.assertFalse(os.path.exists(os.path.join(self.b, "user_files")))

    def test_restore_with_nothing_kept(self):
        shim.restore(self.b)  # a normal start
        self.assertEqual(read(os.path.join(self.b, "mods", "bento_helper", "user_files", "known.txt")), "猫")

    def test_kept_files_of_a_removed_mod_stay(self):
        write(os.path.join(self.b, "mods", "gone", "meta.json"), "{}")
        self.update()
        shim.restore(self.b)
        self.assertTrue(os.path.exists(os.path.join(self.b, "user_files", "mods", "gone", "meta.json")))


if __name__ == "__main__":
    unittest.main()
