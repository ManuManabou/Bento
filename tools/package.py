"""Build dist/bento_helper.ankiaddon from addon/, without your own settings or data.

Usage: python tools/package.py
"""
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADDON = os.path.join(ROOT, "addon")
# personal (settings, known words) or not ours to share (freq_ja.txt has no stated licence)
SKIP = {"__pycache__", "meta.json", "user_files", "freq_ja.txt"}

os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
out = os.path.join(ROOT, "dist", "bento_helper.ankiaddon")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for here, dirs, files in os.walk(ADDON):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for f in files:
            if f in SKIP or f.endswith(".pyc"):
                continue
            full = os.path.join(here, f)
            z.write(full, os.path.relpath(full, ADDON).replace(os.sep, "/"))
    z.write(os.path.join(ROOT, "LICENSE"), "LICENSE")
print("Built", out)
