"""Shepherd's Desk - entry point for desktop and Android."""

import os
import sys

from kivy.config import Config

# A phone-shaped window on desktop makes previews easy. Android ignores these.
if not sys.platform.startswith("android"):
    try:
        _w = int(os.environ.get("SHEPHERD_WINDOW_WIDTH", "390"))
        _h = int(os.environ.get("SHEPHERD_WINDOW_HEIGHT", "740"))
    except ValueError:
        _w, _h = 390, 740
    Config.set("graphics", "width", str(_w))
    Config.set("graphics", "height", str(_h))
    Config.set("graphics", "minimum_width", "320")
    Config.set("graphics", "minimum_height", "560")
    Config.set("graphics", "resizable", "1")
    if os.environ.get("SHEPHERD_ALWAYS_ON_TOP") == "1":
        Config.set("graphics", "always_on_top", "1")

from shepherd.app import ShepherdsDeskApp

if __name__ == "__main__":
    ShepherdsDeskApp().run()
