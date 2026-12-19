"""Main application: navigation, shared actions, and lifecycle."""

import os
import time
import webbrowser
from datetime import timedelta

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.logger import Logger
from kivy.metrics import dp
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import NoTransition, SlideTransition
from kivy.utils import platform

from .database import Database
from .demo import seed_sample_data
from .dialogs import date_time_dialog, reminder_due_dialog, snooze_dialog
from .models import first_name, human_datetime, now_local
from .scheduler import ReminderScheduler
from .shell import AppShell
from .screens.dashboard import DashboardScreen
from .screens.members import MemberDetailScreen, MemberFormScreen, MembersScreen
from .screens.records import AttendanceFormScreen, CareFormScreen, RecordsScreen, TitheFormScreen
from .screens.reminders import ReminderFormScreen, RemindersScreen
from .screens.settings import SettingsScreen
from .theme import BG
from .widgets import show_toast

ROOT_TABS = ("dashboard", "members", "reminders", "records", "settings")


class ShepherdsDeskApp(App):
    name = "ShepherdsDesk"
    title = "Shepherd's Desk"

    def build(self):
        Window.clearcolor = BG
        self.db_path = os.environ.get("SHEPHERD_DB") or os.path.join(self.user_data_dir, "shepherds_desk.db")
        self.db = Database(self.db_path)
        self.scheduler = ReminderScheduler(self.db, on_due=self._on_desktop_due)
        self.scheduler.reconcile()

        self.shell = AppShell()
        self.sm = self.shell.sm
        self._stack = []
        self._screen_params = {}
        self._due_modal_open = False

        screens = [
            DashboardScreen(name="dashboard"),
            MembersScreen(name="members"),
            RemindersScreen(name="reminders"),
            RecordsScreen(name="records"),
            SettingsScreen(name="settings"),
            MemberDetailScreen(name="member"),
            MemberFormScreen(name="member_form"),
            ReminderFormScreen(name="reminder_form"),
            CareFormScreen(name="care_form"),
            TitheFormScreen(name="tithe_form"),
            AttendanceFormScreen(name="attendance_form"),
        ]
        for screen in screens:
            self.sm.add_widget(screen)
        self.sm.current = "dashboard"
        self.shell.set_active("dashboard")
        self.shell.set_nav_visible(True)
        Window.bind(on_keyboard=self._on_keyboard)
        Clock.schedule_once(self._startup, 0.15)
        return self.shell

    def _startup(self, *_):
        try:
            self.scheduler.start()
        except Exception as exc:
            Logger.warning("ShepherdsDesk: scheduler start failed: %s" % exc)
        self.refresh_current()
        if platform == "android":
            # Ask once for notification permission on Android 13 and newer.
            Clock.schedule_once(lambda *_: self.scheduler.request_notification_permission(), 0.8)

    # Navigation -------------------------------------------------------------
    def _when_idle(self, callback, attempt=0, started=None):
        """Run a navigation step after any screen animation has fully finished."""
        if started is None:
            started = time.time()
        if self.sm.transition.is_active and (time.time() - started) < 1.2 and attempt < 500:
            Clock.schedule_once(lambda *_: self._when_idle(callback, attempt + 1, started), 0.03)
            return
        if self.sm.transition.is_active:
            try:
                self.sm.transition.stop()
            except Exception:
                pass
        callback()

    def show_tab(self, key):
        if key not in ROOT_TABS:
            return
        self._when_idle(lambda: self._show_tab_now(key))

    def _show_tab_now(self, key):
        self._stack.clear()
        self._screen_params[key] = None
        self.sm.transition = NoTransition()
        self.sm.current = key
        self.shell.set_nav_visible(True)
        self.shell.set_active(key)
        screen = self.sm.get_screen(key)
        if hasattr(screen, "refresh"):
            screen.refresh()

    def push_screen(self, name, **params):
        self._when_idle(lambda: self._push_now(name, params))

    def _push_now(self, name, params):
        current = self.sm.current
        target = self.sm.get_screen(name)
        if hasattr(target, "load"):
            target.load(**params)
        if self.sm.current != current:
            return
        self._stack.append((current, self._screen_params.get(current)))
        self._screen_params[name] = params
        self.shell.set_nav_visible(False)
        self.sm.transition = SlideTransition(direction="left", duration=0.14)
        self.sm.current = name

    def pop_screen(self):
        self._when_idle(self._pop_now)

    def _pop_now(self):
        if not self._stack:
            if self.sm.current != "dashboard":
                self._show_tab_now("dashboard")
            return
        previous, params = self._stack.pop()
        target = self.sm.get_screen(previous)
        self._screen_params[previous] = params
        if params is not None and hasattr(target, "load"):
            target.load(**params)
        elif hasattr(target, "refresh"):
            target.refresh()
        is_root = previous in ROOT_TABS
        self.shell.set_nav_visible(is_root)
        if is_root:
            self.shell.set_active(previous)
        self.sm.transition = SlideTransition(direction="right", duration=0.14)
        self.sm.current = previous

    def refresh_current(self):
        try:
            screen = self.sm.current_screen
        except Exception:
            screen = None
        if screen is not None and hasattr(screen, "refresh"):
            try:
                screen.refresh()
            except Exception as exc:
                Logger.exception("ShepherdsDesk: refresh failed: %s" % exc)

    def _on_keyboard(self, window, key, *args):
        if key != 27:
            return False
        # Let an open dialog consume Escape/Back first.
        for child in list(Window.children):
            if isinstance(child, ModalView):
                return False
        if self._stack:
            self.pop_screen()
            return True
        if self.sm.current != "dashboard":
            self.show_tab("dashboard")
            return True
        return False

    # Screen shortcuts -------------------------------------------------------
    def open_member(self, member_id):
        self.push_screen("member", member_id=member_id)

    def open_member_form(self, member_id=None):
        self.push_screen("member_form", member_id=member_id)

    def open_reminder_form(self, reminder_id=None, **preset):
        self.push_screen("reminder_form", reminder_id=reminder_id, **preset)

    def open_attendance_form(self, session_id=None):
        self.push_screen("attendance_form", session_id=session_id)

    def open_tithe_form(self, member_id=None, **kwargs):
        self.push_screen("tithe_form", member_id=member_id)

    def log_care_for(self, member_id=None, kind=None, **kwargs):
        self.push_screen("care_form", member_id=member_id, kind=kind)

    def open_url(self, url):
        try:
            webbrowser.open(url)
        except Exception:
            show_toast("Could not open that link on this device.")

    # Reminder actions -------------------------------------------------------
    def complete_reminder(self, reminder_id):
        reminder = self.db.get_reminder(reminder_id)
        if not reminder:
            return
        next_due = self.db.complete_reminder(reminder_id)
        self.scheduler.sync_all()
        self.refresh_current()
        if next_due:
            show_toast("Done. Next: %s." % human_datetime(next_due))
        else:
            show_toast("Reminder marked as done.")

    def snooze_reminder(self, reminder):
        self._open_snooze(reminder)

    def _open_snooze(self, reminder):
        def chosen(target):
            if target is None:
                date_time_dialog(
                    initial=now_local() + timedelta(hours=1), include_time=True, allow_clear=False,
                    title="Snooze until", on_apply=lambda value: self._apply_snooze(reminder["id"], value),
                )
            else:
                self._apply_snooze(reminder["id"], target)

        snooze_dialog(reminder, chosen)

    def _apply_snooze(self, reminder_id, target):
        if target is None:
            return
        if target <= now_local():
            show_toast("Pick a time later than now to snooze.")
            return
        reminder = self.db.get_reminder(reminder_id)
        if not reminder:
            return
        self.db.snooze_reminder(reminder_id, target)
        self.scheduler.sync_all()
        self.refresh_current()
        show_toast("Snoozed until %s." % human_datetime(target))

    def _on_desktop_due(self, reminder):
        if self._due_modal_open:
            return

        def done():
            self.complete_reminder(reminder["id"])

        def snooze():
            self._open_snooze(reminder)

        modal = reminder_due_dialog(reminder, on_done=done, on_snooze=snooze)
        self._due_modal_open = True
        modal.bind(on_dismiss=lambda *_: setattr(self, "_due_modal_open", False))

    # Data actions -----------------------------------------------------------
    def load_sample_data(self):
        if not self.db.is_empty():
            show_toast("Sample data can only be loaded into an empty database.")
            return
        seed_sample_data(self.db)
        self.scheduler.sync_all()
        self.show_tab("dashboard")
        show_toast("Sample data loaded. Explore each tab.")

    def erase_all_data(self):
        self.db.erase_all()
        self.scheduler.reset()
        self.show_tab("dashboard")
        show_toast("All data erased.")

    # Lifecycle --------------------------------------------------------------
    def on_resume(self):
        if hasattr(self, "scheduler"):
            try:
                self.scheduler.on_resume()
            except Exception as exc:
                Logger.warning("ShepherdsDesk: resume sync failed: %s" % exc)
            self.refresh_current()
        return True

    def on_pause(self):
        return True

    def on_stop(self):
        try:
            self.scheduler.sync_all()
        except Exception:
            pass
        try:
            self.db.close()
        except Exception:
            pass
