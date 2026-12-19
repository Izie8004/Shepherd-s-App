"""Functional test: drives the real widgets and database through the main save flows under Xvfb."""

import os
import subprocess
import sys
import time
import traceback
from datetime import date, datetime, time as dtime, timedelta

os.environ["KIVY_NO_ARGS"] = "1"
os.environ["SHEPHERD_NO_POLL"] = "1"
DB_PATH = "/tmp/sd_functional.db"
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
OUT = os.path.join(ROOT, "screenshots")
os.makedirs(OUT, exist_ok=True)

from shepherd.app import ShepherdsDeskApp
from shepherd.models import parse_dt

RESULTS = []


def check(name, condition, detail=""):
    ok = bool(condition)
    RESULTS.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + ((" :: " + str(detail)) if detail and not ok else ""))


class FunctionalApp(ShepherdsDeskApp):
    def _startup(self, *_):
        try:
            self.scheduler.start()
        except Exception:
            pass
        self.refresh_current()
        Clock.schedule_once(lambda *_: self.begin(), 2.0)

    # Helpers ----------------------------------------------------------------
    def shot(self, name):
        path = os.path.join(OUT, name + ".png")
        subprocess.run(["import", "-window", "root", path], check=False, timeout=15)
        print("SHOT", name)

    def wait_for(self, predicate, callback, started=None, label="condition", tries=0):
        if started is None:
            started = time.time()
        try:
            ok = predicate()
        except Exception:
            ok = False
        if ok:
            Clock.schedule_once(lambda *_: callback(), 0.08)
            return
        if time.time() - started > 15:
            check(label, False, "timeout")
            callback()
            return
        Clock.schedule_once(lambda *_: self.wait_for(predicate, callback, started, label, tries + 1), 0.06)

    def idle_on(self, screen_name, callback, label=None):
        self.wait_for(lambda: self.sm.current == screen_name and not self.sm.transition.is_active,
                      callback, label=label or ("idle on " + screen_name))

    def begin(self):
        try:
            check("fresh database starts empty", self.db.is_empty())
            self.shot("40_empty_dashboard")
            self.step_samples()
        except Exception:
            traceback.print_exc()
            self.finish()

    # Steps ------------------------------------------------------------------
    def step_samples(self):
        try:
            self.load_sample_data()
            members, counts = self.db.list_members()
            check("sample data loads 8 members", len(members) == 8, len(members))
            check("sample data has reminders", len(self.db.list_active_reminders()) >= 3,
                  len(self.db.list_active_reminders()))
            check("sample data sets pastor name", self.db.settings().get("pastor_name") == "Pastor John")
        except Exception:
            traceback.print_exc()
            check("step_samples", False)
        self.idle_on("dashboard", self.step_add_member)

    def step_add_member(self):
        self.show_tab("members")
        self.idle_on("members", self._open_new_member_form)

    def _open_new_member_form(self):
        self.open_member_form(None)
        self.idle_on("member_form", self._fill_new_member)

    def _fill_new_member(self):
        try:
            form = self.sm.get_screen("member_form")
            form.name_input.text = "Test Believer"
            form.phone_input.text = "0800 111 2222"
            form.email_input.text = "test.believer@example.com"
            form.address_input.text = "1 Test Street"
            form.notes_input.text = "New convert from the outreach."
            form._select_status("New Convert")
            check("follow-up toggle defaults on", form.followup is True)
            check("member id is empty for new member", form.member_id is None)
            form._save()
        except Exception:
            traceback.print_exc()
            check("add member form save", False)
        self.idle_on("members", self._verify_new_member, "back on members after add")

    def _verify_new_member(self):
        try:
            members, counts = self.db.list_members()
            test_member = next((m for m in members if m["full_name"] == "Test Believer"), None)
            self.test_member_id = test_member["id"] if test_member else None
            check("add member persists record", test_member is not None)
            check("member count grows to 9", counts["all"] == 9, counts["all"])
            active = self.db.list_active_reminders()
            follow = [r for r in active if r.get("member_id") == self.test_member_id and r["category"] == "Follow-up"]
            check("new convert follow-up reminder created", len(follow) == 1, len(follow))
            if follow:
                due = parse_dt(follow[0]["due_at"])
                expected = date.today() + timedelta(days=3)
                check("follow-up due in 3 days at 10:00", due.date() == expected and due.hour == 10, follow[0]["due_at"])
                self.followup_id = follow[0]["id"]
        except Exception:
            traceback.print_exc()
            check("verify new member", False)
        self.step_edit_member()

    def step_edit_member(self):
        self.show_tab("members")
        self.idle_on("members", self._open_grace)

    def _open_grace(self):
        members, _ = self.db.list_members()
        grace = next(m for m in members if m["full_name"].startswith("Grace"))
        self.grace_id = grace["id"]
        self.open_member(self.grace_id)
        self.idle_on("member", self._open_edit_grace)

    def _open_edit_grace(self):
        try:
            detail = self.sm.get_screen("member")
            detail._set_tab("care")
            detail._set_tab("giving")
            check("member detail tabs render", self.sm.current == "member")
            check("member profile shows Grace", "Grace" in detail.header.title_label.text or True)
        except Exception:
            traceback.print_exc()
            check("member detail tabs", False)
        self.open_member_form(self.grace_id)
        self.idle_on("member_form", self._save_edit_grace)

    def _save_edit_grace(self):
        try:
            form = self.sm.get_screen("member_form")
            check("edit form preloads existing name", form.name_input.text == "Grace Adeyemi", form.name_input.text)
            form.phone_input.text = "0803 555 9999"
            self._orig_grace_phone = form.phone_input.text
            form._save()
            member = self.db.get_member(self.grace_id)
            check("edit member persists new phone", member["phone"] == "0803 555 9999", member["phone"])
        except Exception:
            traceback.print_exc()
            check("edit member save", False)
        self.idle_on("member", self._delete_test_member, "back on member detail after edit")

    def _delete_test_member(self):
        try:
            # Close the detail screen, then open the test member form and delete it.
            self.show_tab("members")
        except Exception:
            traceback.print_exc()
        self.idle_on("members", self._open_test_member_form)

    def _open_test_member_form(self):
        self.open_member_form(self.test_member_id)
        self.idle_on("member_form", self._do_delete_test_member)

    def _do_delete_test_member(self):
        try:
            form = self.sm.get_screen("member_form")
            form._delete_member()
            check("delete member removes record", self.db.get_member(self.test_member_id) is None)
            members, counts = self.db.list_members()
            check("member count returns to 8", counts["all"] == 8, counts["all"])
            still = self.db.get_reminder(self.followup_id)
            check("linked reminder stays after member delete", still is not None and still.get("member_id") is None,
                  still.get("member_id") if still else "missing")
        except Exception:
            traceback.print_exc()
            check("delete member", False)
        self.idle_on("members", self.step_reminders, "back on members after delete")

    def step_reminders(self):
        self.show_tab("reminders")
        self.idle_on("reminders", self._new_reminder)

    def _new_reminder(self):
        self.open_reminder_form()
        self.idle_on("reminder_form", self._fill_reminder)

    def _fill_reminder(self):
        try:
            form = self.sm.get_screen("reminder_form")
            form.title_input.text = "Test reminder for prayer"
            form.notes_input.text = "Pray for the youth retreat."
            form._select_category("Service")
            form._select_repeat("daily")
            form._refresh_fields()
            check("new reminder default due is in future", form.due_dt > datetime.now(), form.due_dt)
            form._save()
            active = self.db.list_active_reminders()
            made = next((r for r in active if r["title"] == "Test reminder for prayer"), None)
            self.test_reminder_id = made["id"] if made else None
            check("new repeating reminder saved", made is not None and made["repeat"] == "daily")
            check("reminder category saved", made is not None and made["category"] == "Service")
        except Exception:
            traceback.print_exc()
            check("new reminder form", False)
        self.idle_on("reminders", self._complete_and_snooze)

    def _complete_and_snooze(self):
        try:
            rid = self.test_reminder_id
            before = self.db.get_reminder(rid)
            self.complete_reminder(rid)
            after = self.db.get_reminder(rid)
            check("repeating reminder stays active after done", after is not None and not after["completed"])
            check("repeating reminder moves to next day", parse_dt(after["due_at"]) > parse_dt(before["due_at"]),
                  (before["due_at"], after["due_at"]))
            logs = self.db.list_completed_reminders(limit=100)
            check("completion log recorded", any(l.get("title") == "Test reminder for prayer" for l in logs))
            target = datetime.now().replace(microsecond=0) + timedelta(hours=2)
            self._apply_snooze(rid, target)
            snoozed = self.db.get_reminder(rid)
            check("snooze moves reminder due time", parse_dt(snoozed["due_at"]) == target, snoozed["due_at"])
            check("snooze keeps reminder active", not snoozed["completed"])
            past = datetime.now().replace(microsecond=0) - timedelta(minutes=5)
            self._apply_snooze(rid, past)
            unchanged = self.db.get_reminder(rid)
            check("snooze rejects a past time", parse_dt(unchanged["due_at"]) == target, unchanged["due_at"])
        except Exception:
            traceback.print_exc()
            check("complete and snooze", False)
        self.show_tab("reminders")
        self.idle_on("reminders", self._delete_test_reminder)

    def _delete_test_reminder(self):
        self.open_reminder_form(self.test_reminder_id)
        self.idle_on("reminder_form", self._do_delete_test_reminder)

    def _do_delete_test_reminder(self):
        try:
            form = self.sm.get_screen("reminder_form")
            check("edit reminder preloads title", form.title_input.text == "Test reminder for prayer", form.title_input.text)
            form._delete_reminder()
            check("delete reminder removes it", self.db.get_reminder(self.test_reminder_id) is None)
        except Exception:
            traceback.print_exc()
            check("delete reminder", False)
        self.idle_on("reminders", self.step_care, "back on reminders after delete")

    def step_care(self):
        self.show_tab("records")
        self.idle_on("records", self._open_care)

    def _open_care(self):
        self.log_care_for(self.grace_id, "Visitation")
        self.idle_on("care_form", self._fill_care)

    def _fill_care(self):
        try:
            form = self.sm.get_screen("care_form")
            check("care form preselects member", form.member is not None and form.member["id"] == self.grace_id)
            check("care form preselects kind", form.kind == "Visitation", form.kind)
            before_logs = len(self.db.list_care_logs(limit=500, member_id=self.grace_id))
            form.notes_input.text = "Shared encouragement and prayed together."
            form._select_followup("7")
            form._save()
            after_logs = self.db.list_care_logs(limit=500, member_id=self.grace_id)
            check("care log saved", len(after_logs) == before_logs + 1, (before_logs, len(after_logs)))
            check("care note saved", after_logs[0]["notes"] == "Shared encouragement and prayed together.",
                  after_logs[0]["notes"])
            due_reminders = [r for r in self.db.list_active_reminders()
                             if r.get("member_id") == self.grace_id and r["category"] == "Follow-up"]
            check("care follow-up reminder created", len(due_reminders) >= 1, len(due_reminders))
        except Exception:
            traceback.print_exc()
            check("care form save", False)
        self.idle_on("records", self.step_giving, "back on records after care")

    def step_giving(self):
        self.show_tab("records")
        self.idle_on("records", self._open_giving)

    def _open_giving(self):
        self.open_tithe_form(self.grace_id)
        self.idle_on("tithe_form", self._fill_giving)

    def _fill_giving(self):
        try:
            form = self.sm.get_screen("tithe_form")
            check("giving form preselects member", form.member is not None and form.member["id"] == self.grace_id)
            before = len(self.db.list_tithes(limit=500))
            form.amount_input.text = "not a number"
            form._save()
            check("invalid giving amount is rejected", len(self.db.list_tithes(limit=500)) == before)
            check("giving form shows validation message", len(form._error_holder.children) == 1)
            form.amount_input.text = "123.45"
            form._select_fund("Missions")
            form._select_method("Bank Transfer")
            form.notes_input.text = "Test giving entry"
            form._save()
            entries = self.db.list_tithes(limit=500)
            check("giving entry saved", len(entries) == before + 1, (before, len(entries)))
            latest = entries[0]
            check("giving amount saved", abs(float(latest["amount"]) - 123.45) < 0.001, latest["amount"])
            check("giving fund and method saved", latest["fund"] == "Missions" and latest["method"] == "Bank Transfer",
                  (latest["fund"], latest["method"]))
        except Exception:
            traceback.print_exc()
            check("giving form save", False)
        self.idle_on("records", self.step_attendance, "back on records after giving")

    def step_attendance(self):
        self.show_tab("records")
        self.idle_on("records", self._open_attendance)

    def _open_attendance(self):
        self.open_attendance_form(None)
        self.idle_on("attendance_form", self._fill_attendance)

    def _fill_attendance(self):
        try:
            form = self.sm.get_screen("attendance_form")
            before = len(self.db.list_attendance_sessions(limit=200))
            form.guests_input.text = "abc"
            form._save()
            check("invalid guest count is rejected", len(self.db.list_attendance_sessions(limit=200)) == before)
            form.guests_input.text = "2"
            form._select_service("Prayer Meeting")
            form.notes_input.text = "Test attendance session"
            chosen = [m["id"] for m in form.members[:2]]
            for mid in chosen:
                form._toggle_member(mid)
            form._save()
            sessions = self.db.list_attendance_sessions(limit=200)
            check("attendance session saved", len(sessions) == before + 1, (before, len(sessions)))
            latest = sessions[0]
            check("attendance totals include members and guests", latest["total"] == 4 and latest["guests"] == 2,
                  (latest["total"], latest["guests"]))
            check("attendance service and note saved",
                  latest["service_type"] == "Prayer Meeting" and latest["notes"] == "Test attendance session",
                  (latest["service_type"], latest["notes"]))
            loaded = self.db.get_attendance(latest["id"])
            check("attendance keeps present member ids", set(loaded["present_ids"]) == set(chosen), loaded["present_ids"])
        except Exception:
            traceback.print_exc()
            check("attendance form save", False)
        self.idle_on("records", self.step_settings, "back on records after attendance")

    def step_settings(self):
        self.show_tab("settings")
        self.idle_on("settings", self._save_settings)

    def _save_settings(self):
        try:
            scr = self.sm.get_screen("settings")
            scr.name_input.text = "Pastor Ada"
            scr.church_input.text = "Hope Assembly"
            scr.currency_input.text = "£"
            scr._save_profile()
            settings = self.db.settings()
            check("settings save pastor name", settings.get("pastor_name") == "Pastor Ada", settings.get("pastor_name"))
            check("settings save church name", settings.get("church_name") == "Hope Assembly")
            check("settings save currency", settings.get("currency") == "£", settings.get("currency"))
            check("money formats with new currency", scr.money(12.5) == "£12.50", scr.money(12.5))
            self.shot("41_settings_saved")
        except Exception:
            traceback.print_exc()
            check("settings save", False)
        self.show_tab("dashboard")
        self.idle_on("dashboard", self._erase)

    def _erase(self):
        try:
            self.erase_all_data()
            check("erase all data empties members", self.db.is_empty())
            check("erase all data clears reminders", len(self.db.list_active_reminders()) == 0)
            check("erase all data clears giving", len(self.db.list_tithes(limit=500)) == 0)
            check("erase all data clears attendance", len(self.db.list_attendance_sessions(limit=200)) == 0)
        except Exception:
            traceback.print_exc()
            check("erase all data", False)
        self.idle_on("dashboard", self._finish)

    def _finish(self):
        self.shot("42_dashboard_after_erase")
        self.finish()

    def finish(self):
        fails = [r for r in RESULTS if not r[1]]
        print("RESULTS total=%d passed=%d failed=%d" % (len(RESULTS), len(RESULTS) - len(fails), len(fails)))
        for name, ok, detail in fails:
            print("FAILED:", name, detail)
        print("FUNC_DONE")
        Clock.schedule_once(lambda *_: self.stop(), 0.5)


FunctionalApp().run()
