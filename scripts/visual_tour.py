"""Visual tour: drives the real app under Xvfb and captures screenshots with ImageMagick."""

import os
import subprocess
import sys
import traceback

os.environ["KIVY_NO_ARGS"] = "1"
os.environ["SHEPHERD_NO_POLL"] = "1"
DB_PATH = "/tmp/sd_tour.db"
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)
os.environ["SHEPHERD_DB"] = DB_PATH

from kivy.config import Config
Config.set("graphics", "width", "412")
Config.set("graphics", "height", "892")
Config.set("graphics", "resizable", "0")

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.modalview import ModalView

ROOT = "/mnt/c/Users/Israel/.config/freebuff-desktop/local-projects/d45401ff-391f-4edd-9d28-d3d8159618b7"
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "screenshots")
os.makedirs(OUT, exist_ok=True)

from shepherd.app import ShepherdsDeskApp
from shepherd.demo import seed_sample_data

ONLY = set(sys.argv[1:])


def close_modals(*_):
    for child in list(Window.children):
        if isinstance(child, ModalView):
            try:
                child.dismiss(force=True, animation=False)
            except Exception:
                pass


class TourApp(ShepherdsDeskApp):
    def _startup(self, *_):
        if self.db.is_empty():
            seed_sample_data(self.db)
            self.scheduler.sync_all()
        self.refresh_current()
        Clock.schedule_once(self._begin, 1.0)

    def _begin(self, *_):
        app = self
        dash = self.sm.get_screen("dashboard")
        members_scr = self.sm.get_screen("members")
        records = self.sm.get_screen("records")
        members, _counts = self.db.list_members()
        grace = next((m for m in members if m["full_name"].startswith("Grace")), members[0])
        reminders = self.db.list_active_reminders()
        first_reminder = reminders[0] if reminders else None
        active = self.db.list_active_reminders()

        def go_members():
            app.show_tab("members")

        def go_member_detail():
            app.open_member(grace["id"])

        def member_care_tab():
            app.sm.get_screen("member")._set_tab("care")

        def member_giving_tab():
            app.sm.get_screen("member")._set_tab("giving")

        def member_form():
            app.show_tab("members")
            app.open_member_form(None)

        def edit_member_form():
            app.open_member_form(grace["id"])

        def go_reminders():
            app.show_tab("reminders")

        def reminders_completed():
            app.sm.get_screen("reminders")._set_tab("completed")

        def new_reminder():
            app.open_reminder_form()

        def reminders_scroll_bottom():
            scr = app.sm.get_screen("reminders")
            scr.list_scroll.scroll_y = 0

        def go_records():
            app.show_tab("records")

        def records_giving():
            records._set_tab("giving")

        def records_care():
            records._set_tab("care")

        def records_attendance():
            records._set_tab("attendance")

        def scroll_records_bottom():
            records.list_scroll.scroll_y = 0

        def go_settings():
            app.show_tab("settings")

        def scroll_settings_bottom():
            app.sm.get_screen("settings").scroll.scroll_y = 0

        def attendance_form():
            app.open_attendance_form(None)

        def attendance_form_bottom():
            app.sm.get_screen("attendance_form").scroll.scroll_y = 0

        def care_form():
            app.log_care_for(grace["id"], "Visitation")

        def tithe_form():
            app.open_tithe_form(grace["id"])

        def open_snooze_soon():
            if first_reminder:
                Clock.schedule_once(lambda *_: app._open_snooze(first_reminder), 2.8)

        def date_dialog():
            from shepherd.dialogs import date_time_dialog
            from shepherd.models import now_local
            from datetime import timedelta
            date_time_dialog(initial=now_local() + timedelta(hours=1), include_time=True, allow_clear=False,
                             title="Snooze until", on_apply=lambda v: None)

        def due_dialog():
            if first_reminder:
                from shepherd.dialogs import reminder_due_dialog
                app._on_desktop_due(first_reminder)

        def search_members():
            # Focus is not needed for filtering; set text directly.
            scr = app.sm.get_screen("members")
            scr.search.input.text = "Grace"

        def clear_search():
            scr = app.sm.get_screen("members")
            scr.search.input.text = ""

        def scroll_dash_bottom():
            dash.scroll.scroll_y = 0

        def scroll_dash_mid():
            dash.scroll.scroll_y = 0.45

        def scroll_member_bottom():
            app.sm.get_screen("member").scroll.scroll_y = 0

        steps = [
            ("01_dashboard", lambda: None, 1.0),
            ("02_dashboard_mid", scroll_dash_mid, 0.8),
            ("03_dashboard_lower", scroll_dash_bottom, 0.8),
            ("04_members", go_members, 0.8),
            ("05_members_search", search_members, 0.7),
            ("06_member_detail", lambda: (clear_search(), go_member_detail())[-1], 0.9),
            ("07_member_detail_lower", scroll_member_bottom, 0.8),
            ("08_member_care_tab", lambda: (go_member_detail(), member_care_tab())[-1], 0.8),
            ("09_member_giving_tab", lambda: (go_member_detail(), member_giving_tab())[-1], 0.8),
            ("10_member_form_new", member_form, 0.9),
            ("11_member_form_edit", lambda: (app.show_tab("members"), edit_member_form())[-1], 0.9),
            ("12_reminders", go_reminders, 0.9),
            ("13_reminders_lower", reminders_scroll_bottom, 0.8),
            ("14_reminders_completed", reminders_completed, 0.8),
            ("15_reminder_form", new_reminder, 0.9),
            ("16_records_attendance", go_records, 0.9),
            ("17_records_giving", records_giving, 0.8),
            ("18_records_giving_lower", scroll_records_bottom, 0.8),
            ("19_records_care", records_care, 0.8),
            ("20_records_attendance_back", records_attendance, 0.8),
            ("21_settings", go_settings, 0.9),
            ("22_settings_lower", scroll_settings_bottom, 0.8),
            ("23_attendance_form", attendance_form, 0.9),
            ("24_attendance_form_lower", attendance_form_bottom, 0.8),
            ("25_care_form", lambda: (app.pop_screen(), care_form())[-1], 0.9),
            ("26_tithe_form", lambda: (app.pop_screen(), tithe_form())[-1], 0.9),
            ("27_snooze_dialog", lambda: (go_reminders(), open_snooze_soon())[-1], 3.9),
            ("28_date_time_dialog", lambda: (close_modals(), go_reminders(), date_dialog())[-1], 1.0),
            ("29_due_dialog", lambda: (close_modals(), go_reminders(), due_dialog())[-1], 1.0),
        ]
        if ONLY:
            steps = [s for s in steps if s[0] in ONLY]
        self._steps = steps
        self._run_next()

    def _run_next(self, *_):
        if not self._steps:
            Clock.schedule_once(lambda *_: self.stop(), 0.3)
            return
        name, action, wait = self._steps.pop(0)
        try:
            action()
        except Exception:
            print("ACTION_ERROR", name)
            traceback.print_exc()
            close_modals()
        # Software rendering under Xvfb is slow, so give frames extra time to settle.
        effective_wait = 3.0 + wait * 1.8
        Clock.schedule_once(lambda *_: self._finish_step(name, wait), effective_wait)

    def _finish_step(self, name, wait):
        path = os.path.join(OUT, name + ".png")
        try:
            subprocess.run(["import", "-window", "root", path], check=False, timeout=15)
            print("SHOT_OK", name)
        except Exception as exc:
            print("SHOT_FAIL", name, exc)
        try:
            close_modals()
        except Exception:
            pass
        Clock.schedule_once(self._run_next, 0.25)

    def _finish(self, *_):
        pass


TourApp().run()
print("TOUR_DONE")
