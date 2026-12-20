"""Checks the first-launch name prompt and light/dark modes by driving the real app under Xvfb.

Run (needs a display; on a headless machine use Xvfb):
    xvfb-run -a -s "-screen 0 412x892x24" python -u scripts/theme_welcome_test.py

Set SHEPHERD_SHOT_DIR to keep screenshots of each screen in both themes.
"""

import os
import sys
import tempfile
import traceback

os.environ["KIVY_NO_ARGS"] = "1"
os.environ["SHEPHERD_NO_POLL"] = "1"
TMP = tempfile.mkdtemp(prefix="sd_theme_")
DB_PATH = os.path.join(TMP, "theme_test.db")
os.environ["SHEPHERD_DB"] = DB_PATH
OUT = os.environ.get("SHEPHERD_SHOT_DIR") or TMP
os.makedirs(OUT, exist_ok=True)

from kivy.config import Config

Config.set("graphics", "width", "412")
Config.set("graphics", "height", "892")
Config.set("graphics", "resizable", "0")

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.label import Label

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from shepherd import theme
from shepherd.app import ShepherdsDeskApp
from shepherd.database import Database
from shepherd.dialogs import AppModal
from shepherd.widgets import AppInput

RESULTS = []


def check(name, condition, detail=""):
    ok = bool(condition)
    RESULTS.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name + ((" :: " + str(detail)) if detail and not ok else ""))


def walk(widget):
    yield widget
    for child in widget.children:
        yield from walk(child)


def open_modals():
    return [w for w in Window.children if isinstance(w, AppModal)]


def close_to(a, b, tol=1e-4):
    return all(abs(x - y) < tol for x, y in zip(a, b))


class ThemeTestApp(ShepherdsDeskApp):
    def on_start(self):
        self.steps = [
            self.s_welcome_shown, self.s_empty_name_rejected, self.s_name_saved, self.s_sample_light,
            self.s_switch_dark, self.s_dark_tabs, self.s_back_to_light, self.s_persistence_and_erase,
            self.s_welcome_again,
        ]
        Clock.schedule_once(self.run_next, 1.3)

    def run_next(self, *_):
        if not self.steps:
            self.finish()
            return
        step = self.steps.pop(0)
        delay = 0.6
        try:
            delay = step() or delay
        except Exception:
            traceback.print_exc()
            check(step.__name__, False, "raised")
        Clock.schedule_once(self.run_next, delay)

    def shot(self, name):
        path = os.path.join(OUT, name + ".png")
        try:
            Window.screenshot(name=path)
        except Exception as exc:
            print("SHOT failed", name, exc)

    def texts(self, root):
        return [w.text for w in walk(root) if isinstance(w, Label)]

    # Steps ------------------------------------------------------------------
    def s_welcome_shown(self):
        check("starts in light mode", theme.current_theme() == "light")
        check("welcome prompt opens on first launch", len(open_modals()) == 1)
        check("onboarded flag starts unset", self.db.settings().get("onboarded") == "0")
        self.shot("01_welcome_light")

    def s_empty_name_rejected(self):
        inp = next(w for m in open_modals() for w in walk(m) if isinstance(w, AppInput))
        inp.text = "   "
        inp.dispatch("on_text_validate")
        check("blank name keeps the prompt open", len(open_modals()) == 1)
        check("blank name is not saved", self.db.settings().get("onboarded") == "0")

    def s_name_saved(self):
        inp = next(w for m in open_modals() for w in walk(m) if isinstance(w, AppInput))
        inp.text = "  Pastor   Ada "
        inp.dispatch("on_text_validate")
        return 0.8

    def s_sample_light(self):
        settings = self.db.settings()
        check("name is saved tidied up", settings.get("pastor_name") == "Pastor Ada", settings.get("pastor_name"))
        check("onboarded flag set", settings.get("onboarded") == "1")
        check("prompt closes after saving", len(open_modals()) == 0)
        hero = self.texts(self.sm.get_screen("dashboard"))
        check("dashboard greets the saved name", any("Pastor Ada" in t for t in hero), hero[:6])
        # Existing installs with a name or data must not be asked again.
        self.db.update_settings({"onboarded": "0"})
        check("existing named install is not prompted", self._needs_welcome() is False)
        check("...and is marked onboarded", self.db.settings().get("onboarded") == "1")
        self.load_sample_data()
        return 0.9

    def s_switch_dark(self):
        self.shot("02_dashboard_light")
        light_surface = list(theme.SURFACE)
        old_shell = self.shell
        self.set_theme("dark")
        self._old_shell = old_shell
        self._light_surface = light_surface
        return 0.9

    def s_dark_tabs(self):
        check("theme saved as dark", self.db.settings().get("theme_mode") == "dark")
        check("current theme is dark", theme.current_theme() == "dark")
        check("surface colour changed", not close_to(theme.SURFACE, self._light_surface))
        check("window background is dark", close_to(list(Window.clearcolor), theme.BG))
        check("screens were rebuilt", self.shell is not self._old_shell and self._old_shell.parent is None)
        check("lands on settings after switching", self.sm.current == "settings")
        chip_states = {k: c.selected for k, c in self.sm.get_screen("settings").theme_chips.items()}
        check("dark chip is selected", chip_states == {"light": False, "dark": True}, chip_states)
        self.shot("03_settings_dark")
        self._tabs = ["dashboard", "members", "reminders", "records"]
        self._next_tab()
        return 0.7 * len(self._tabs) + 0.8

    def _next_tab(self):
        if not self._tabs:
            return
        tab = self._tabs.pop(0)
        self.show_tab(tab)
        Clock.schedule_once(lambda *_: (self.shot("04_%s_dark" % tab), self._next_tab()), 0.7)

    def s_back_to_light(self):
        self.show_tab("settings")
        Clock.schedule_once(lambda *_: self.set_theme("light"), 0.3)
        return 1.4

    def s_persistence_and_erase(self):
        check("switching back restores the light surface", close_to(theme.SURFACE, self._light_surface))
        check("theme saved as light", self.db.settings().get("theme_mode") == "light")
        self.shot("05_settings_light")
        self.set_theme("dark")
        Clock.schedule_once(self._after_second_dark, 0.8)
        return 2.2

    def _after_second_dark(self, *_):
        reopened = Database(DB_PATH)
        check("a restarted app would read dark", reopened.get_setting("theme_mode") == "dark")
        reopened.close()
        self.erase_all_data()

    def s_welcome_again(self):
        settings = self.db.settings()
        check("erase keeps the theme choice", settings.get("theme_mode") == "dark", settings.get("theme_mode"))
        check("erase resets the name", settings.get("pastor_name") == "Pastor")
        check("name prompt returns after erase", len(open_modals()) == 1)
        self.shot("06_welcome_dark")

    def finish(self):
        failed = [name for name, ok in RESULTS if not ok]
        print("RESULTS total=%d passed=%d failed=%d" % (len(RESULTS), len(RESULTS) - len(failed), len(failed)))
        print("SCREENSHOTS", OUT)
        print("THEME_TEST_DONE")
        self.stop()


if __name__ == "__main__":
    ThemeTestApp().run()
