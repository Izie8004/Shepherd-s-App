"""Debug shell + screen geometry when switching from a full-screen form back to a tab."""

import os
import subprocess
import sys

os.environ["KIVY_NO_ARGS"] = "1"
os.environ["SHEPHERD_NO_POLL"] = "1"
DB_PATH = "/tmp/sd_debug3.db"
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


class DebugApp(ShepherdsDeskApp):
    def _startup(self, *_):
        seed_sample_data(self.db)
        self.scheduler.sync_all()
        self.refresh_current()
        Clock.schedule_once(self.step1, 0.6)

    def dump(self, label):
        sm = self.sm
        print("==", label, "| current:", sm.current, "children:", [c.name for c in sm.children],
              "| transition:", type(sm.transition).__name__, "active=", sm.transition.is_active)
        print("  window:", Window.size, "shell:", self.shell.pos, self.shell.size,
              "nav:", self.shell.nav.pos, self.shell.nav.size, "opacity:", self.shell.nav.opacity)
        print("  sm:", sm.pos, sm.size)
        for name in ("dashboard", "members", "reminders", "records", "settings", "member_form"):
            scr = sm.get_screen(name)
            if scr.parent is not None:
                print("  screen", name, "pos=", scr.pos, "size=", scr.size,
                      "bg_rect pos=", scr._bg_rect.pos, "bg size=", scr._bg_rect.size)
                if name == "reminders":
                    root = scr.children[0]
                    top = root.children[-1]
                    print("    root pos/size", root.pos, root.size, "| top pos/size", top.pos, top.size,
                          "| list_scroll pos/size", scr.list_scroll.pos, scr.list_scroll.size)

    def shot(self, name):
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False, timeout=15)
        print("SHOT", name)

    def step1(self, *_):
        self.show_tab("members")
        Clock.schedule_once(self.step2, 3.0)

    def step2(self, *_):
        self.open_member_form(None)
        Clock.schedule_once(self.step3, 3.0)

    def step3(self, *_):
        self.dump("on member form")
        self.show_tab("reminders")
        Clock.schedule_once(self.step4, 3.5)

    def step4(self, *_):
        self.dump("on reminders after form")
        self.shot("layout_reminders_1")
        scr = self.sm.get_screen("reminders")
        scr.list_scroll.scroll_y = 0
        Clock.schedule_once(self.step5, 2.5)

    def step5(self, *_):
        self.dump("reminders scrolled bottom")
        self.shot("layout_reminders_2")
        self.show_tab("settings")
        Clock.schedule_once(self.step6, 3.5)

    def step6(self, *_):
        self.dump("on settings after tab")
        self.shot("layout_settings")
        settings = self.sm.get_screen("settings")
        for inp in (settings.name_input, settings.church_input, settings.currency_input):
            print("  INPUT", inp.text, "fg=", inp.foreground_color, "hint_color=", inp.hint_text_color,
                  "disabled=", inp.disabled, "opacity=", inp.opacity, "size=", inp.size)
        Clock.schedule_once(lambda *_: self.stop(), 0.3)


DebugApp().run()
