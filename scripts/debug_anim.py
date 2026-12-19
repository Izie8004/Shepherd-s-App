"""Check whether screen animations complete without external screenshots."""

import os
import sys

os.environ["KIVY_NO_ARGS"] = "1"
os.environ["SHEPHERD_NO_POLL"] = "1"
DB_PATH = "/tmp/sd_debug2.db"
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)
os.environ["SHEPHERD_DB"] = DB_PATH

from kivy.config import Config
Config.set("graphics", "width", "412")
Config.set("graphics", "height", "892")
Config.set("graphics", "resizable", "0")

from kivy.clock import Clock

ROOT = "/mnt/c/Users/Israel/.config/freebuff-desktop/local-projects/d45401ff-391f-4edd-9d28-d3d8159618b7"
sys.path.insert(0, ROOT)

from shepherd.app import ShepherdsDeskApp
from shepherd.demo import seed_sample_data


class DebugApp(ShepherdsDeskApp):
    def _startup(self, *_):
        seed_sample_data(self.db)
        self.scheduler.sync_all()
        self.refresh_current()
        Clock.schedule_once(self.step1, 0.5)

    def state(self, label):
        sm = self.sm
        print("STATE", label, sm.current, [c.name for c in sm.children],
              "active=", sm.transition.is_active, type(sm.transition).__name__)

    def step1(self, *_):
        self.show_tab("members")
        Clock.schedule_once(self.step2, 0.5)

    def step2(self, *_):
        self.state("before push")
        self.open_member_form(None)
        Clock.schedule_once(self.step3, 0.5)

    def step3(self, *_):
        self.state("after push")
        self.pop_screen()
        Clock.schedule_once(self.step4, 0.5)

    def step4(self, *_):
        self.state("after pop")
        self.show_tab("settings")
        Clock.schedule_once(self.step5, 0.5)

    def step5(self, *_):
        self.state("after settings")
        self.open_member_form(None)
        Clock.schedule_once(self.step6, 0.5)

    def step6(self, *_):
        self.state("after push2")
        self.pop_screen()
        self.show_tab("records")
        Clock.schedule_once(self.step7, 0.8)

    def step7(self, *_):
        self.state("after pop+tab")
        Clock.schedule_once(lambda *_: self.stop(), 0.3)


DebugApp().run()
