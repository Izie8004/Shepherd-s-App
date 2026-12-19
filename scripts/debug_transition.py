"""Debug screen switching and AppInput layout under Xvfb."""

import os
import subprocess
import sys
import traceback

os.environ["KIVY_NO_ARGS"] = "1"
os.environ["SHEPHERD_NO_POLL"] = "1"
DB_PATH = "/tmp/sd_debug.db"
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
        Clock.schedule_once(self.step1, 0.8)

    def dump(self, label):
        sm = self.sm
        print("STATE", label, "current=", sm.current, "children=", [getattr(c, "name", "?") for c in sm.children],
              "screens=", [s.name for s in sm.screens])
        print("  transition=", type(sm.transition).__name__, "active=", sm.transition.is_active,
              "in=", sm.transition.screen_in, "out=", sm.transition.screen_out)
        try:
            cs = sm.current_screen
            print("  current_screen=", cs.name, "pos=", cs.pos, "size=", cs.size, "parent=", cs.parent)
        except Exception as exc:
            print("  current_screen error", exc)
        for name in ("members", "member_form", "settings", "records"):
            scr = sm.get_screen(name)
            print("   ", name, "pos=", scr.pos, "size=", scr.size, "parent=", scr.parent, "opacity=", scr.opacity)
        print("  shell size=", self.shell.size, "sm size=", sm.size, "sm pos=", sm.pos, "nav height=", self.shell.nav.height,
              "window=", Window.size)

    def shot(self, name):
        subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False, timeout=15)
        print("SHOT", name)

    def step1(self, *_):
        print("--- step1 show_tab members")
        self.show_tab("members")
        Clock.schedule_once(self.step2, 0.6)

    def step2(self, *_):
        self.dump("after members")
        print("--- step2 open_member_form")
        try:
            self.open_member_form(None)
        except Exception:
            traceback.print_exc()
        Clock.schedule_once(self.step3, 0.1)

    def step3(self, *_):
        self.dump("0.1s after push form")
        Clock.schedule_once(self.step4, 1.0)

    def step4(self, *_):
        self.dump("1.1s after push form")
        self.shot("debug_form")
        Clock.schedule_once(self.step5, 0.2)

    def step5(self, *_):
        form = self.sm.get_screen("member_form")
        print("FORM content heights:", [(type(c).__name__, round(c.height, 1)) for c in form.content.children])
        def walk(w, depth=0):
            if depth > 6:
                return
            for c in w.children:
                cls = type(c).__name__
                if cls in ("AppInput", "TextInput", "SearchField"):
                    print("  INPUT", cls, "size=", c.size, "pos=", c.pos, "width=", c.width, "height=", c.height,
                          "text_layout=", getattr(c, "_label", None) and c._label.size,
                          "padding=", c.padding, "multiline=", getattr(c, "multiline", None))
                walk(c, depth + 1)
        walk(form)
        print("--- step5 settings")
        self.pop_screen()
        self.show_tab("settings")
        Clock.schedule_once(self.step6, 0.7)

    def step6(self, *_):
        self.dump("after settings")
        self.shot("debug_settings")
        settings = self.sm.get_screen("settings")
        def walk(w, depth=0):
            if depth > 6:
                return
            for c in w.children:
                cls = type(c).__name__
                if cls in ("AppInput", "TextInput", "SearchField"):
                    print("  SET INPUT", cls, "size=", c.size, "pos=", c.pos, "width=", c.width, "height=", c.height,
                          "text_layout=", getattr(c, "_label", None) and c._label.size,
                          "padding=", c.padding, "multiline=", getattr(c, "multiline", None))
                walk(c, depth + 1)
        walk(settings)
        Clock.schedule_once(lambda *_: self.stop(), 0.3)


DebugApp().run()
