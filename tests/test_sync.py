"""sync.py on a fake addons21 folder: settings kept."""
import json
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import sync  # noqa: E402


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

    def test_keep_settings_never_ships_key_or_origins(self):  # AnkiConnect: your key and dev-server sites stay yours
        src, dst = os.path.join(self.src, "a"), os.path.join(self.src, "b")
        self.write("a/meta.json", json.dumps({"config": {"apiKey": "secret", "webCorsOriginList": ["http://localhost:5173"], "port": 1}}))
        self.write("b/config.json", json.dumps({"apiKey": None, "webCorsOriginList": ["http://localhost"]}))
        sync.keep_settings(src, dst)
        with open(os.path.join(dst, "config.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"apiKey": None, "webCorsOriginList": ["http://localhost"], "port": 1})

    def test_keep_settings_without_meta_leaves_config(self):
        src, dst = os.path.join(self.src, "a"), os.path.join(self.src, "b")
        self.write("b/config.json", '{"x": 1}')
        os.makedirs(src)
        sync.keep_settings(src, dst)
        with open(os.path.join(dst, "config.json"), encoding="utf-8") as f:
            self.assertEqual(f.read(), '{"x": 1}')

    def test_package_leaves_out_personal_files(self):  # your known words and FSRS exports stay yours
        self.write("bundle/__init__.py", "")
        self.write("bundle/mods/bento_helper/known.py", "")
        self.write("bundle/mods/bento_helper/meta.json", "{}")
        self.write("bundle/mods/bento_helper/user_files/known.txt", "猫")
        self.write("bundle/mods/fsrs_helper/user_files/me.revlog", "x")
        old = sync.ROOT, sync.BUNDLE
        sync.ROOT, sync.BUNDLE = self.src, os.path.join(self.src, "bundle")
        try:
            with zipfile.ZipFile(sync.build()) as z:
                names = z.namelist()
        finally:
            sync.ROOT, sync.BUNDLE = old
        self.assertEqual(sorted(names), ["__init__.py", "mods/bento_helper/known.py"])


if __name__ == "__main__":
    unittest.main()
