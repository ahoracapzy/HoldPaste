"""Creates holdpaste.ico for the .exe build:  python tools/make_icon.py holdpaste.ico"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from holdpaste import icon  # noqa: E402

target = sys.argv[1] if len(sys.argv) > 1 else "holdpaste.ico"
if not icon.save_ico(target):
    sys.exit("Pillow is needed to draw the icon (pip install Pillow)")
print("wrote", target)
