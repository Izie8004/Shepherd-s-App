"""Reminder scheduling: Android AlarmManager bridge plus desktop in-app alerts."""

import json
import os
from datetime import datetime

from kivy.clock import Clock
from kivy.logger import Logger
from kivy.utils import platform

from .models import fmt_dt, now_local, parse_dt


def from_millis(value):
    try:
        return datetime.fromtimestamp(float(value) / 1000.0).replace(microsecond=0)
    except (TypeError, ValueError, OSError, OverflowError):
        return None


class AndroidBridge:
    """Thin PyJNIus wrapper around org.shepherdsdesk.app.reminders.ReminderBridge."""

    def __init__(self):
        from jnius import autoclass
        self._class = autoclass("org.shepherdsdesk.app.reminders.ReminderBridge")

    def schedule(self, reminder_id, title, body, due_ms, repeat, active=True):
        self._class.schedule(int(reminder_id), title, body, int(due_ms), repeat, bool(active))

    def cancel_all(self):
        self._class.cancelAll()

    def get_events_json(self):
        return str(self._class.getEventsJson())

    def clear_events(self):
        self._class.clearEvents()

    def notifications_enabled(self):
        return bool(self._class.areNotificationsEnabled())

    def exact_alarms_allowed(self):
        return bool(self._class.canScheduleExactAlarms())

    def open_notification_settings(self):
        self._class.openNotificationSettings()

    def open_exact_alarm_settings(self):
        self._class.openExactAlarmSettings()


class ReminderScheduler:
    def __init__(self, db, on_due=None):
        self.db = db
        self.on_due = on_due
        self.is_android = platform == "android"
        self.bridge = None
        self._notified_due = set()
        self._poll_event = None
        if self.is_android:
            try:
                self.bridge = AndroidBridge()
            except Exception as exc:  # pragma: no cover - depends on Android runtime
                Logger.warning("ShepherdsDesk: native reminder bridge unavailable: %s" % exc)
                self.bridge = None

    # Lifecycle --------------------------------------------------------------
    def start(self):
        self.reconcile()
        self.sync_all()
        if not self.is_android and os.environ.get("SHEPHERD_NO_POLL") != "1":
            self._poll_event = Clock.schedule_interval(lambda *_: self.poll_desktop(), 5)

    def on_resume(self):
        self.reconcile()
        self.sync_all()

    def reset(self):
        """Clear pending alerts after the pastor erases all data."""
        self._notified_due.clear()
        if self.bridge:
            try:
                self.bridge.cancel_all()
                self.bridge.clear_events()
            except Exception as exc:
                Logger.warning("ShepherdsDesk: could not clear native reminders: %s" % exc)
        self.sync_all()

    # Native event reconciliation -------------------------------------------
    def reconcile(self):
        if not self.bridge:
            return 0
        try:
            raw = self.bridge.get_events_json()
            events = json.loads(raw or "[]")
            self.bridge.clear_events()
        except Exception as exc:
            Logger.warning("ShepherdsDesk: could not read reminder events: %s" % exc)
            return 0
        handled = 0
        for event in events:
            try:
                if self._apply_event(event):
                    handled += 1
            except Exception as exc:
                Logger.warning("ShepherdsDesk: could not apply reminder event: %s" % exc)
        return handled

    def _apply_event(self, event):
        reminder_id = int(event.get("id", -1))
        reminder = self.db.get_reminder(reminder_id)
        if not reminder:
            return False
        kind = event.get("type")
        if kind == "fired":
            next_due = from_millis(event.get("nextDue", 0))
            if next_due and reminder["repeat"] != "none" and not reminder["completed"]:
                self.db.set_reminder_due(reminder_id, next_due)
            return True
        if kind == "snoozed":
            until = from_millis(event.get("until", 0))
            if until and not reminder["completed"]:
                self.db.set_reminder_due(reminder_id, until)
            return True
        if kind == "completed":
            when = from_millis(event.get("at", 0)) or now_local()
            occurrence = from_millis(event.get("dueAt", 0))
            self.db.complete_reminder_native(reminder_id, when=when, occurrence=occurrence)
            return True
        return False

    # Schedule everything ----------------------------------------------------
    def _body_for(self, reminder):
        note = (reminder.get("notes") or "").strip()
        if note:
            return note
        parts = [reminder.get("category") or "Reminder"]
        if reminder.get("member_name"):
            parts.append(reminder["member_name"])
        return " · ".join(parts) + ". Tap to open Shepherd's Desk."

    def sync_all(self):
        """Push the current active reminders to Android's alarm service."""
        if not self.bridge:
            return
        try:
            self.bridge.cancel_all()
            now = now_local()
            for reminder in self.db.list_active_reminders():
                due = reminder["due_dt"]
                # An overdue one-off task stays in the app as overdue. Only repeats
                # are re-armed in the past, so a missed occurrence rings at once.
                if reminder["repeat"] == "none" and due <= now:
                    continue
                due_ms = int(due.timestamp() * 1000)
                self.bridge.schedule(
                    reminder["id"],
                    reminder["title"],
                    self._body_for(reminder),
                    due_ms,
                    reminder["repeat"],
                    True,
                )
        except Exception as exc:
            Logger.warning("ShepherdsDesk: could not schedule reminders: %s" % exc)

    # Desktop preview behaviour ---------------------------------------------
    def poll_desktop(self):
        if self.is_android:
            return
        now = now_local()
        for reminder in self.db.list_active_reminders():
            if reminder["due_dt"] <= now:
                key = (reminder["id"], reminder["due_at"])
                if key in self._notified_due:
                    continue
                self._notified_due.add(key)
                if self.on_due:
                    self.on_due(reminder)
                return

    # Permission helpers -----------------------------------------------------
    def request_notification_permission(self):
        if not self.is_android:
            return
        try:
            from android.permissions import Permission, request_permissions
            permission = getattr(Permission, "POST_NOTIFICATIONS", None)
            if permission:
                request_permissions([permission])
        except Exception as exc:
            Logger.info("ShepherdsDesk: notification permission request skipped: %s" % exc)

    def permission_info(self):
        info = {"android": self.is_android, "native": bool(self.bridge)}
        if self.bridge:
            try:
                info["notifications"] = self.bridge.notifications_enabled()
                info["exact"] = self.bridge.exact_alarms_allowed()
            except Exception:
                info["notifications"] = False
                info["exact"] = False
        else:
            info["notifications"] = False
            info["exact"] = False
        return info

    def open_notification_settings(self):
        if self.bridge:
            try:
                self.bridge.open_notification_settings()
            except Exception as exc:
                Logger.warning("ShepherdsDesk: cannot open notification settings: %s" % exc)

    def open_exact_alarm_settings(self):
        if self.bridge:
            try:
                self.bridge.open_exact_alarm_settings()
            except Exception as exc:
                Logger.warning("ShepherdsDesk: cannot open exact alarm settings: %s" % exc)
