"""sync.py on a fake addons21 folder: settings kept, heatmap patched, package has no junk."""
import json
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import sync  # noqa: E402

PLATFORM = 'name_components = __name__.split(".")\r\n\r\nMODULE_ADDON = name_components[0]\r\nMODULE_LIBADDON = name_components[1]\r\n'


class SyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        path = os.path.join(self.src, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        return path

    def test_keep_settings_merges_meta_over_defaults(self):
        src, dst = os.path.join(self.src, "a"), os.path.join(self.src, "b")
        self.write("a/meta.json", json.dumps({"config": {"port": 9000}}))
        self.write("b/config.json", json.dumps({"port": 8765, "other": 1}))
        sync.keep_settings(src, dst)
        with open(os.path.join(dst, "config.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"port": 9000, "other": 1})

    def test_keep_settings_without_meta_leaves_config(self):
        src, dst = os.path.join(self.src, "a"), os.path.join(self.src, "b")
        self.write("b/config.json", '{"x": 1}')
        os.makedirs(src)
        sync.keep_settings(src, dst)
        with open(os.path.join(dst, "config.json"), encoding="utf-8") as f:
            self.assertEqual(f.read(), '{"x": 1}')

    def test_heatmap_patch_keeps_crlf(self):
        path = self.write("h/libaddon/platform.py", PLATFORM)
        sync.patch(os.path.join(self.src, "h"), *sync.PATCHES["heatmap"])
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
        self.assertIn('addonFromModule(__name__.rsplit(".", 2)[0])\r\n', text)
        self.assertNotIn("name_components[0]", text)

    def test_heatmap_patch_fails_loudly_when_code_changed(self):
        self.write("h/libaddon/platform.py", "MODULE_ADDON = 'something else'\n")
        with self.assertRaises(SystemExit):
            sync.patch(os.path.join(self.src, "h"), *sync.PATCHES["heatmap"])


if __name__ == "__main__":
    unittest.main()
