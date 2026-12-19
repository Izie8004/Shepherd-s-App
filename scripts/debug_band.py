"""Find what causes the black band above the bottom navigation."""

import os
import subprocess
import sys

os.environ["KIVY_NO_ARGS"] = "1"
os.environ["SHEPHERD_NO_POLL"] = "1"
DB_PATH = "/tmp/sd_debug4.db"
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)
os.environ["SHEPHERD_DB"] = DB_PATH

from kivy.config import Config
Config.set("graphics", "width", "412")
Config.set("graphics", "height", "892")
Config.set("graphics", "resizable", "0")

from kivy.clock import Clock
from kivy.core.window import Window

ROOT = "/mnt/c/Users/Israel/.config/freebuff-desktop/local-projects/d45401ff-391f-4edd-9d28-d3d8159618b7"
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "screenshots", "debug")
os.makedirs(OUT, exist_ok=True)

from shepherd.app import ShepherdsDeskApp
from shepherd.demo import seed_sample_data


def sample(path):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    out = {}
    for y in (200, 700, 759, 770, 800, 825, 826, 850, 891):
        out[y] = im.getpixel((3, y))
    return out


class DebugApp(ShepherdsDeskApp):
    def _startup(self, *_):
        seed_sample_data(self.db)
        self.scheduler.sync_all()
        self.refresh_current()
        Clock.schedule_once(self.step1, 0.6)

    def shot(self, name):
        path = os.path.join(OUT, name + ".png")
        subprocess.run(["import", "-window", "root", path], check=False, timeout=15)
        print("SHOT", name, sample(path))

    def step1(self, *_):
        self.show_tab("settings")
        Clock.schedule_once(self.step2, 3.5)

    def step2(self, *_):
        self.shot("band_1_normal")
        self.shell.nav.opacity = 0
        Clock.schedule_once(self.step3, 2.0)

    def step3(self, *_):
        self.shot("band_2_nav_opacity0")
        self.shell.nav.opacity = 1
        self.sm.get_screen("settings")._bg_rect.pos = (0, 0)
        self.sm.get_screen("settings")._bg_rect.size = (412, 892)
        Clock.schedule_once(self.step4, 2.0)

    def step4(self, *_):
        self.shot("band_3_bg_full")
        Clock.schedule_once(lambda *_: self.stop(), 0.3)


DebugApp().run()
