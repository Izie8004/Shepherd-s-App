"""Local SQLite storage for members, care, attendance, giving, and reminders."""

import os
import sqlite3
from datetime import date, datetime, time, timedelta

from .models import (
    DATE_FMT,
    DT_FMT,
    advance_occurrence,
    days_ago_text,
    fmt_date,
    fmt_dt,
    fmt_money,
    fmt_time,
    next_occurrence,
    now_local,
    parse_date,
    parse_dt,
    until_text,
)

DEFAULT_SETTINGS = {
    "pastor_name": "Pastor",
    "church_name": "",
    "currency": "$",
    "theme_mode": "light",
    "onboarded": "0",
}

CARE_RULES = {
    "New Convert": [
        ("Check-up", 14, "First check-up", "check-up"),
        ("Visitation", 30, "Visit", "visit"),
    ],
    "Member": [
        ("Visitation", 60, "Visit", "visit"),
        ("Check-up", 180, "Check-up", "check-up"),
    ],
    "Visitor": [
        ("Visitation", 14, "Follow-up visit", "visit"),
    ],
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    phone TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    address TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Member',
    joined_date TEXT NOT NULL DEFAULT '',
    birthday TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    archived INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS care_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS attendance_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    service_type TEXT NOT NULL,
    guests INTEGER NOT NULL DEFAULT 0,
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS attendance_records (
    session_id INTEGER NOT NULL REFERENCES attendance_sessions(id) ON DELETE CASCADE,
    member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    PRIMARY KEY (session_id, member_id)
);
CREATE TABLE IF NOT EXISTS tithes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER REFERENCES members(id) ON DELETE SET NULL,
    amount REAL NOT NULL CHECK (amount >= 0),
    date TEXT NOT NULL,
    fund TEXT NOT NULL DEFAULT 'Tithe',
    method TEXT NOT NULL DEFAULT 'Cash',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reminders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT 'Other',
    due_at TEXT NOT NULL,
    repeat TEXT NOT NULL DEFAULT 'none',
    member_id INTEGER REFERENCES members(id) ON DELETE SET NULL,
    completed INTEGER NOT NULL DEFAULT 0,
    completed_at TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reminder_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reminder_id INTEGER,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Other',
    due_at TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    member_id INTEGER REFERENCES members(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_care_member ON care_logs(member_id);
CREATE INDEX IF NOT EXISTS idx_care_time ON care_logs(occurred_at);
CREATE INDEX IF NOT EXISTS idx_tithes_date ON tithes(date);
CREATE INDEX IF NOT EXISTS idx_tithes_member ON tithes(member_id);
CREATE INDEX IF NOT EXISTS idx_reminders_due ON reminders(due_at);
CREATE INDEX IF NOT EXISTS idx_attendance_date ON attendance_sessions(date);
"""


class Database:
    def __init__(self, path):
        self.path = path
        parent = os.path.dirname(os.path.abspath(path))
        if parent and not os.path.isdir(parent):
            os.makedirs(parent, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)
        self.conn.commit()
        for key, value in DEFAULT_SETTINGS.items():
            self.conn.execute("INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)", (key, value))
        self.conn.commit()

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass

    # Settings ---------------------------------------------------------------
    def get_setting(self, key, default=""):
        row = self.conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key, value):
        self.conn.execute(
            "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value)),
        )
        self.conn.commit()

    def update_settings(self, values):
        for key, value in values.items():
            self.conn.execute(
                "INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, str(value)),
            )
        self.conn.commit()

    def settings(self):
        data = dict(DEFAULT_SETTINGS)
        for row in self.conn.execute("SELECT key, value FROM settings"):
            data[row["key"]] = row["value"]
        return data

    # Members ----------------------------------------------------------------
    def _member_rows(self):
        sql = """
        SELECT m.*,
            (SELECT MAX(occurred_at) FROM care_logs c WHERE c.member_id = m.id AND c.kind = 'Visitation') AS last_visit,
            (SELECT MAX(occurred_at) FROM care_logs c WHERE c.member_id = m.id AND c.kind = 'Check-up') AS last_checkup,
            (SELECT COUNT(*) FROM care_logs c WHERE c.member_id = m.id) AS care_count,
            (SELECT COALESCE(SUM(amount), 0) FROM tithes t WHERE t.member_id = m.id) AS total_giving
        FROM members m
        WHERE m.archived = 0
        ORDER BY m.full_name COLLATE NOCASE ASC
        """
        return [dict(row) for row in self.conn.execute(sql)]

    @staticmethod
    def _decorate_care(row, now=None):
        now = now or now_local()
        status = row.get("status") or "Member"
        rules = CARE_RULES.get(status, CARE_RULES["Member"])
        created = row.get("created_at") or fmt_dt(now)
        try:
            baseline_date = parse_date(row.get("joined_date")) if row.get("joined_date") else parse_dt(created).date()
        except ValueError:
            baseline_date = parse_dt(created).date()

        best = None
        for kind, interval, label, noun in rules:
            last_raw = row.get("last_visit") if kind == "Visitation" else row.get("last_checkup")
            if last_raw:
                anchor = parse_dt(last_raw)
                elapsed = max(0, (now - anchor).days)
                overdue_by = elapsed - interval
                if overdue_by >= 0:
                    text = "%s due · last %s %s" % (label, noun, days_ago_text(anchor, now))
                else:
                    text = ""
            else:
                elapsed = max(0, (now.date() - baseline_date).days)
                overdue_by = elapsed - interval
                if overdue_by >= 0:
                    if status == "New Convert" and kind == "Check-up":
                        text = "First check-up due · none yet"
                    elif kind == "Check-up":
                        text = "Check-up due · none recorded"
                    elif status == "Visitor":
                        text = "Follow-up visit due · no visit yet"
                    else:
                        text = "Visit due · no visit recorded"
                else:
                    text = ""
            if overdue_by >= 0 and (best is None or overdue_by > best[0]):
                best = (overdue_by, text, kind, label)
        row["needs_care"] = best is not None
        row["care_reason"] = best[1] if best else ""
        row["care_kind"] = best[2] if best else ""
        row["care_label"] = best[3] if best else ""
        return row

    def list_members(self, search="", filter_key="all"):
        """Return (filtered members, filter counts)."""
        rows = [self._decorate_care(row) for row in self._member_rows()]
        counts = {
            "all": len(rows),
            "needs": sum(1 for r in rows if r["needs_care"]),
            "new": sum(1 for r in rows if r["status"] == "New Convert"),
            "member": sum(1 for r in rows if r["status"] == "Member"),
            "visitor": sum(1 for r in rows if r["status"] == "Visitor"),
        }
        needle = (search or "").strip().lower()
        if needle:
            rows = [
                r for r in rows
                if needle in (r["full_name"] or "").lower()
                or needle in (r["phone"] or "").lower()
                or needle in (r["email"] or "").lower()
            ]
        if filter_key == "needs":
            rows = [r for r in rows if r["needs_care"]]
        elif filter_key == "new":
            rows = [r for r in rows if r["status"] == "New Convert"]
        elif filter_key == "member":
            rows = [r for r in rows if r["status"] == "Member"]
        elif filter_key == "visitor":
            rows = [r for r in rows if r["status"] == "Visitor"]
        rows.sort(key=lambda r: (not r["needs_care"], (r["full_name"] or "").lower()))
        return rows, counts

    def needs_attention(self, limit=4):
        rows = [self._decorate_care(row) for row in self._member_rows()]
        needy = [r for r in rows if r["needs_care"]]
        needy.sort(key=lambda r: ((r["full_name"] or "").lower()))
        return needy[:limit]

    def get_member(self, member_id):
        sql = """
        SELECT m.*,
            (SELECT MAX(occurred_at) FROM care_logs c WHERE c.member_id = m.id AND c.kind = 'Visitation') AS last_visit,
            (SELECT MAX(occurred_at) FROM care_logs c WHERE c.member_id = m.id AND c.kind = 'Check-up') AS last_checkup,
            (SELECT COUNT(*) FROM care_logs c WHERE c.member_id = m.id) AS care_count,
            (SELECT COALESCE(SUM(amount), 0) FROM tithes t WHERE t.member_id = m.id) AS total_giving
        FROM members m WHERE m.id = ? AND m.archived = 0
        """
        row = self.conn.execute(sql, (member_id,)).fetchone()
        if not row:
            return None
        member = dict(row)
        self._decorate_care(member)
        return member

    def member_stats(self, member_id):
        member = self.get_member(member_id)
        if not member:
            return None
        try:
            joined = parse_date(member.get("joined_date")) if member.get("joined_date") else parse_dt(member["created_at"]).date()
        except ValueError:
            joined = parse_dt(member["created_at"]).date()
        visits = self.conn.execute(
            "SELECT COUNT(*) AS c FROM care_logs WHERE member_id = ? AND kind = 'Visitation'", (member_id,)
        ).fetchone()["c"]
        checkups = self.conn.execute(
            "SELECT COUNT(*) AS c FROM care_logs WHERE member_id = ? AND kind = 'Check-up'", (member_id,)
        ).fetchone()["c"]
        total_giving = self.conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS s FROM tithes WHERE member_id = ?", (member_id,)
        ).fetchone()["s"]
        giving_count = self.conn.execute(
            "SELECT COUNT(*) AS c FROM tithes WHERE member_id = ?", (member_id,)
        ).fetchone()["c"]
        session_count = self.conn.execute(
            "SELECT COUNT(*) AS c FROM attendance_sessions WHERE date >= ?", (joined.isoformat(),)
        ).fetchone()["c"]
        attended = self.conn.execute(
            "SELECT COUNT(*) AS c FROM attendance_records ar JOIN attendance_sessions s ON s.id = ar.session_id "
            "WHERE ar.member_id = ? AND s.date >= ?",
            (member_id, joined.isoformat()),
        ).fetchone()["c"]
        last_attended = self.conn.execute(
            "SELECT MAX(s.date) AS d FROM attendance_records ar JOIN attendance_sessions s ON s.id = ar.session_id "
            "WHERE ar.member_id = ?",
            (member_id,),
        ).fetchone()["d"]
        rate = int(round((attended * 100.0) / session_count)) if session_count else None
        return {
            "visits": visits,
            "checkups": checkups,
            "total_giving": total_giving,
            "giving_count": giving_count,
            "session_count": session_count,
            "attended": attended,
            "attendance_rate": rate,
            "last_attended": last_attended,
        }

    def member_attendance(self, member_id, limit=12):
        sql = """
        SELECT s.id, s.date, s.service_type,
               CASE WHEN ar.member_id IS NULL THEN 0 ELSE 1 END AS present
        FROM attendance_sessions s
        LEFT JOIN attendance_records ar ON ar.session_id = s.id AND ar.member_id = ?
        ORDER BY s.date DESC, s.id DESC LIMIT ?
        """
        return [dict(r) for r in self.conn.execute(sql, (member_id, limit))]

    def create_member(self, data):
        now = fmt_dt(now_local())
        cur = self.conn.execute(
            "INSERT INTO members(full_name, phone, email, address, status, joined_date, birthday, notes, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                (data.get("full_name") or "").strip(),
                (data.get("phone") or "").strip(),
                (data.get("email") or "").strip(),
                (data.get("address") or "").strip(),
                data.get("status") or "Member",
                fmt_date(data["joined_date"]) if data.get("joined_date") else date.today().isoformat(),
                fmt_date(data["birthday"]) if data.get("birthday") else "",
                (data.get("notes") or "").strip(),
                now,
                now,
            ),
        )
        member_id = cur.lastrowid
        if (data.get("status") or "") == "New Convert":
            self.conn.execute(
                "INSERT INTO care_logs(member_id, kind, occurred_at, notes, created_at) VALUES (?, 'Note', ?, ?, ?)",
                (member_id, now, "Joined the church family as a new convert.", now),
            )
        self.conn.commit()
        return member_id

    def import_members(self, members):
        """Insert an import batch atomically, skipping identifiable duplicates."""
        now = fmt_dt(now_local())

        def duplicate_keys(member):
            name = (member.get("full_name") or "").strip().casefold()
            email = (member.get("email") or "").strip().casefold()
            phone = "".join(char for char in (member.get("phone") or "") if char.isdigit())
            keys = set()
            if email:
                keys.add(("email", email))
            if name and phone:
                keys.add(("phone", name, phone))
            return keys

        existing_keys = {
            key
            for row in self.conn.execute("SELECT full_name, phone, email FROM members")
            for key in duplicate_keys(dict(row))
        }
        added = 0
        duplicates = 0
        with self.conn:
            for data in members:
                keys = duplicate_keys(data)
                if keys.intersection(existing_keys):
                    duplicates += 1
                    continue
                status = data.get("status") or "Member"
                cur = self.conn.execute(
                    "INSERT INTO members(full_name, phone, email, address, status, joined_date, birthday, notes, created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        (data.get("full_name") or "").strip(),
                        (data.get("phone") or "").strip(),
                        (data.get("email") or "").strip(),
                        (data.get("address") or "").strip(),
                        status,
                        fmt_date(data["joined_date"]) if data.get("joined_date") else date.today().isoformat(),
                        fmt_date(data["birthday"]) if data.get("birthday") else "",
                        (data.get("notes") or "").strip(),
                        now,
                        now,
                    ),
                )
                if status == "New Convert":
                    self.conn.execute(
                        "INSERT INTO care_logs(member_id, kind, occurred_at, notes, created_at) "
                        "VALUES (?, 'Note', ?, ?, ?)",
                        (cur.lastrowid, now, "Joined the church family as a new convert.", now),
                    )
                existing_keys.update(keys)
                added += 1
        return added, duplicates

    def update_member(self, member_id, data):
        now = fmt_dt(now_local())
        self.conn.execute(
            "UPDATE members SET full_name = ?, phone = ?, email = ?, address = ?, status = ?, joined_date = ?, "
            "birthday = ?, notes = ?, updated_at = ? WHERE id = ?",
            (
                (data.get("full_name") or "").strip(),
                (data.get("phone") or "").strip(),
                (data.get("email") or "").strip(),
                (data.get("address") or "").strip(),
                data.get("status") or "Member",
                fmt_date(data["joined_date"]) if data.get("joined_date") else "",
                fmt_date(data["birthday"]) if data.get("birthday") else "",
                (data.get("notes") or "").strip(),
                now,
                member_id,
            ),
        )
        self.conn.commit()

    def delete_member(self, member_id):
        self.conn.execute("DELETE FROM members WHERE id = ?", (member_id,))
        self.conn.commit()

    # Care logs --------------------------------------------------------------
    def add_care(self, member_id, kind, occurred_at, notes=""):
        now = fmt_dt(now_local())
        cur = self.conn.execute(
            "INSERT INTO care_logs(member_id, kind, occurred_at, notes, created_at) VALUES (?, ?, ?, ?, ?)",
            (member_id, kind, fmt_dt(occurred_at), (notes or "").strip(), now),
        )
        self.conn.commit()
        return cur.lastrowid

    def delete_care(self, care_id):
        self.conn.execute("DELETE FROM care_logs WHERE id = ?", (care_id,))
        self.conn.commit()

    def list_care_logs(self, member_id=None, limit=100):
        base = """
        SELECT c.*, m.full_name AS member_name
        FROM care_logs c JOIN members m ON m.id = c.member_id
        """
        params = []
        if member_id is not None:
            base += " WHERE c.member_id = ?"
            params.append(member_id)
        base += " ORDER BY c.occurred_at DESC, c.id DESC LIMIT ?"
        params.append(limit)
        return [dict(r) for r in self.conn.execute(base, params)]

    def care_stats_this_month(self):
        start = date.today().replace(day=1).isoformat()
        rows = self.conn.execute(
            "SELECT kind, COUNT(*) AS c FROM care_logs WHERE substr(occurred_at, 1, 10) >= ? GROUP BY kind", (start,)
        ).fetchall()
        return {r["kind"]: r["c"] for r in rows}

    # Attendance -------------------------------------------------------------
    def save_attendance(self, session_id, session_date, service_type, guests, notes, present_ids):
        now = fmt_dt(now_local())
        day = fmt_date(session_date)
        guest_count = max(0, int(guests or 0))
        if session_id:
            self.conn.execute(
                "UPDATE attendance_sessions SET date = ?, service_type = ?, guests = ?, notes = ?, updated_at = ? WHERE id = ?",
                (day, service_type, guest_count, (notes or "").strip(), now, session_id),
            )
        else:
            cur = self.conn.execute(
                "INSERT INTO attendance_sessions(date, service_type, guests, notes, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (day, service_type, guest_count, (notes or "").strip(), now, now),
            )
            session_id = cur.lastrowid
        self.conn.execute("DELETE FROM attendance_records WHERE session_id = ?", (session_id,))
        self.conn.executemany(
            "INSERT OR IGNORE INTO attendance_records(session_id, member_id) VALUES (?, ?)",
            [(session_id, int(mid)) for mid in present_ids],
        )
        self.conn.commit()
        return session_id

    def list_attendance_sessions(self, limit=60):
        sql = """
        SELECT s.*, (SELECT COUNT(*) FROM attendance_records ar WHERE ar.session_id = s.id) AS members_present,
               (SELECT COUNT(*) FROM attendance_records ar WHERE ar.session_id = s.id) + s.guests AS total
        FROM attendance_sessions s ORDER BY s.date DESC, s.id DESC LIMIT ?
        """
        return [dict(r) for r in self.conn.execute(sql, (limit,))]

    def get_attendance(self, session_id):
        row = self.conn.execute("SELECT * FROM attendance_sessions WHERE id = ?", (session_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        data["present_ids"] = [
            r["member_id"] for r in self.conn.execute(
                "SELECT member_id FROM attendance_records WHERE session_id = ?", (session_id,)
            )
        ]
        return data

    def delete_attendance(self, session_id):
        self.conn.execute("DELETE FROM attendance_sessions WHERE id = ?", (session_id,))
        self.conn.commit()

    def attendance_stats(self):
        today = date.today()
        month_start = today.replace(day=1).isoformat()
        sessions = self.list_attendance_sessions(limit=200)
        this_month = [s for s in sessions if (s["date"] or "") >= month_start]
        avg = int(round(sum(s["total"] for s in this_month) / len(this_month))) if this_month else 0
        return {
            "last_total": sessions[0]["total"] if sessions else 0,
            "last_service": sessions[0]["service_type"] if sessions else "",
            "last_date": sessions[0]["date"] if sessions else "",
            "month_count": len(this_month),
            "month_avg": avg,
            "total_people": sum(s["total"] for s in sessions),
        }

    # Giving -----------------------------------------------------------------
    def add_tithe(self, member_id, amount, entry_date, fund="Tithe", method="Cash", notes=""):
        now = fmt_dt(now_local())
        cur = self.conn.execute(
            "INSERT INTO tithes(member_id, amount, date, fund, method, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (member_id, float(amount), fmt_date(entry_date), fund or "Tithe", method or "Cash", (notes or "").strip(), now),
        )
        self.conn.commit()
        return cur.lastrowid

    def delete_tithe(self, tithe_id):
        self.conn.execute("DELETE FROM tithes WHERE id = ?", (tithe_id,))
        self.conn.commit()

    def list_tithes(self, limit=100, member_id=None):
        base = """
        SELECT t.*, m.full_name AS member_name
        FROM tithes t LEFT JOIN members m ON m.id = t.member_id
        """
        params = []
        if member_id is not None:
            base += " WHERE t.member_id = ?"
            params.append(member_id)
        base += " ORDER BY t.date DESC, t.id DESC LIMIT ?"
        params.append(limit)
        return [dict(r) for r in self.conn.execute(base, params)]

    def giving_stats(self):
        today = date.today()
        month_start = today.replace(day=1)
        last_month_end = month_start - timedelta(days=1)
        last_month_start = last_month_end.replace(day=1)
        year_start = today.replace(month=1, day=1)

        def total(start, end=None):
            sql = "SELECT COALESCE(SUM(amount), 0) AS s FROM tithes WHERE date >= ?"
            params = [start.isoformat()]
            if end:
                sql += " AND date <= ?"
                params.append(end.isoformat())
            return self.conn.execute(sql, params).fetchone()["s"]

        this_month = total(month_start)
        last_month = total(last_month_start, last_month_end)
        count_month = self.conn.execute(
            "SELECT COUNT(*) AS c FROM tithes WHERE date >= ?", (month_start.isoformat(),)
        ).fetchone()["c"]
        return {
            "this_month": this_month,
            "last_month": last_month,
            "this_year": total(year_start),
            "month_count": count_month,
            "change_pct": int(round(((this_month - last_month) * 100.0) / last_month)) if last_month else None,
        }

    # Reminders --------------------------------------------------------------
    def _decorate_reminder(self, row, now=None):
        now = now or now_local()
        data = dict(row)
        due = parse_dt(data["due_at"])
        data["due_dt"] = due
        if due < now:
            data["due_state"] = "overdue"
        elif due.date() == now.date():
            data["due_state"] = "today"
        else:
            data["due_state"] = "upcoming"
        data["due_text"] = until_text(due, now)
        return data

    def list_active_reminders(self):
        sql = """
        SELECT r.*, m.full_name AS member_name FROM reminders r
        LEFT JOIN members m ON m.id = r.member_id
        WHERE r.completed = 0 ORDER BY r.due_at ASC, r.id ASC
        """
        now = now_local()
        return [self._decorate_reminder(row, now) for row in self.conn.execute(sql)]

    def get_reminder(self, reminder_id):
        sql = """
        SELECT r.*, m.full_name AS member_name FROM reminders r
        LEFT JOIN members m ON m.id = r.member_id WHERE r.id = ?
        """
        row = self.conn.execute(sql, (reminder_id,)).fetchone()
        return self._decorate_reminder(row) if row else None

    def reminder_stats(self):
        items = self.list_active_reminders()
        today = date.today()
        return {
            "overdue": sum(1 for r in items if r["due_state"] == "overdue"),
            "today": sum(1 for r in items if r["due_dt"].date() == today),
            "upcoming": sum(1 for r in items if r["due_dt"].date() > today),
            "active": len(items),
        }

    def create_reminder(self, data):
        now = fmt_dt(now_local())
        cur = self.conn.execute(
            "INSERT INTO reminders(title, notes, category, due_at, repeat, member_id, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                (data.get("title") or "").strip(),
                (data.get("notes") or "").strip(),
                data.get("category") or "Other",
                fmt_dt(data["due_at"]),
                data.get("repeat") or "none",
                data.get("member_id") or None,
                now,
                now,
            ),
        )
        self.conn.commit()
        return cur.lastrowid

    def update_reminder(self, reminder_id, data):
        now = fmt_dt(now_local())
        self.conn.execute(
            "UPDATE reminders SET title = ?, notes = ?, category = ?, due_at = ?, repeat = ?, member_id = ?, "
            "completed = 0, completed_at = '', updated_at = ? WHERE id = ?",
            (
                (data.get("title") or "").strip(),
                (data.get("notes") or "").strip(),
                data.get("category") or "Other",
                fmt_dt(data["due_at"]),
                data.get("repeat") or "none",
                data.get("member_id") or None,
                now,
                reminder_id,
            ),
        )
        self.conn.commit()

    def complete_reminder(self, reminder_id, when=None):
        row = self.conn.execute("SELECT * FROM reminders WHERE id = ?", (reminder_id,)).fetchone()
        if not row:
            return None
        now = (when or now_local()).replace(microsecond=0)
        self.conn.execute(
            "INSERT INTO reminder_logs(reminder_id, title, category, due_at, completed_at, member_id) VALUES (?, ?, ?, ?, ?, ?)",
            (row["id"], row["title"], row["category"], row["due_at"], fmt_dt(now), row["member_id"]),
        )
        if (row["repeat"] or "none") == "none":
            self.conn.execute(
                "UPDATE reminders SET completed = 1, completed_at = ?, updated_at = ? WHERE id = ?",
                (fmt_dt(now), fmt_dt(now), reminder_id),
            )
            self.conn.commit()
            return None
        next_due = advance_occurrence(parse_dt(row["due_at"]), row["repeat"], after=now)
        self.conn.execute(
            "UPDATE reminders SET due_at = ?, updated_at = ? WHERE id = ?",
            (fmt_dt(next_due), fmt_dt(now), reminder_id),
        )
        self.conn.commit()
        return next_due

    def complete_reminder_native(self, reminder_id, when=None, occurrence=None):
        """Apply a Done tap from the Android notification without skipping a repeat."""
        row = self.conn.execute("SELECT * FROM reminders WHERE id = ?", (reminder_id,)).fetchone()
        if not row or row["completed"]:
            return
        now = (when or now_local()).replace(microsecond=0)
        log_due = fmt_dt(occurrence) if occurrence else row["due_at"]
        duplicate = self.conn.execute(
            "SELECT 1 FROM reminder_logs WHERE reminder_id = ? AND due_at = ? LIMIT 1", (reminder_id, log_due)
        ).fetchone()
        if duplicate:
            return
        self.conn.execute(
            "INSERT INTO reminder_logs(reminder_id, title, category, due_at, completed_at, member_id) VALUES (?, ?, ?, ?, ?, ?)",
            (row["id"], row["title"], row["category"], log_due, fmt_dt(now), row["member_id"]),
        )
        if (row["repeat"] or "none") == "none":
            self.conn.execute(
                "UPDATE reminders SET completed = 1, completed_at = ?, updated_at = ? WHERE id = ?",
                (fmt_dt(now), fmt_dt(now), reminder_id),
            )
        else:
            # A repeating alarm has usually moved to its next turn already.
            if parse_dt(row["due_at"]) <= now:
                next_due = advance_occurrence(parse_dt(row["due_at"]), row["repeat"], after=now)
                self.conn.execute(
                    "UPDATE reminders SET due_at = ?, updated_at = ? WHERE id = ?",
                    (fmt_dt(next_due), fmt_dt(now), reminder_id),
                )
        self.conn.commit()

    def snooze_reminder(self, reminder_id, until):
        due_at = fmt_dt(until)
        self.conn.execute(
            "UPDATE reminders SET due_at = ?, completed = 0, completed_at = '', updated_at = ? WHERE id = ?",
            (due_at, fmt_dt(now_local()), reminder_id),
        )
        self.conn.commit()

    def set_reminder_due(self, reminder_id, due):
        self.conn.execute(
            "UPDATE reminders SET due_at = ?, updated_at = ? WHERE id = ?",
            (fmt_dt(due), fmt_dt(now_local()), reminder_id),
        )
        self.conn.commit()

    def handle_native_fired(self, reminder_id, fired_at=None):
        """The phone showed this reminder. Repeating tasks move to their next turn."""
        row = self.conn.execute("SELECT * FROM reminders WHERE id = ?", (reminder_id,)).fetchone()
        if not row or row["completed"] or (row["repeat"] or "none") == "none":
            return
        now = fired_at or now_local()
        next_due = advance_occurrence(parse_dt(row["due_at"]), row["repeat"], after=now)
        if next_due:
            self.conn.execute(
                "UPDATE reminders SET due_at = ?, updated_at = ? WHERE id = ?",
                (fmt_dt(next_due), fmt_dt(now), reminder_id),
            )
            self.conn.commit()

    def delete_reminder(self, reminder_id):
        self.conn.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
        self.conn.commit()

    def list_completed_reminders(self, limit=50):
        sql = """
        SELECT l.*, m.full_name AS member_name FROM reminder_logs l
        LEFT JOIN members m ON m.id = l.member_id
        ORDER BY l.completed_at DESC, l.id DESC LIMIT ?
        """
        return [dict(r) for r in self.conn.execute(sql, (limit,))]

    # Dashboard --------------------------------------------------------------
    def recent_activity(self, limit=6):
        events = []
        for r in self.conn.execute(
            "SELECT c.*, m.full_name AS member_name FROM care_logs c JOIN members m ON m.id = c.member_id "
            "ORDER BY c.created_at DESC, c.id DESC LIMIT 12"
        ):
            events.append({
                "kind": "care",
                "ref": r["kind"],
                "title": "%s · %s" % (r["kind"], r["member_name"]),
                "subtitle": (r["notes"] or "").strip() or "Care note added",
                "at": r["created_at"],
            })
        for r in self.conn.execute(
            "SELECT t.*, m.full_name AS member_name FROM tithes t LEFT JOIN members m ON m.id = t.member_id "
            "ORDER BY t.created_at DESC, t.id DESC LIMIT 8"
        ):
            events.append({
                "kind": "giving",
                "ref": r["fund"],
                "title": "Giving recorded · %s" % (r["member_name"] or "General"),
                "subtitle": "%s · %s" % (r["fund"], r["method"]),
                "amount": r["amount"],
                "at": r["created_at"],
            })
        for r in self.conn.execute(
            "SELECT date, service_type, guests, (SELECT COUNT(*) FROM attendance_records ar WHERE ar.session_id = s.id) AS members_present, "
            "created_at FROM attendance_sessions s ORDER BY created_at DESC, id DESC LIMIT 8"
        ):
            events.append({
                "kind": "attendance",
                "ref": r["service_type"],
                "title": "Attendance recorded",
                "subtitle": "%s · %d present" % (r["service_type"], r["members_present"] + r["guests"]),
                "at": r["created_at"],
            })
        for r in self.conn.execute(
            "SELECT full_name, status, created_at FROM members WHERE archived = 0 ORDER BY created_at DESC, id DESC LIMIT 8"
        ):
            events.append({
                "kind": "member",
                "ref": r["status"],
                "title": "New member added" if r["status"] != "New Convert" else "New convert welcomed",
                "subtitle": "%s · %s" % (r["full_name"], r["status"]),
                "at": r["created_at"],
            })
        events.sort(key=lambda e: e["at"], reverse=True)
        return events[:limit]

    def dashboard_counts(self):
        active = self.list_active_reminders()
        today = date.today()
        return {
            "members": self.conn.execute("SELECT COUNT(*) AS c FROM members WHERE archived = 0").fetchone()["c"],
            "new_converts": self.conn.execute(
                "SELECT COUNT(*) AS c FROM members WHERE archived = 0 AND status = 'New Convert'"
            ).fetchone()["c"],
            "needs_care": len([r for r in self._member_rows() if self._decorate_care(r)["needs_care"]]),
            "tasks_overdue": sum(1 for r in active if r["due_state"] == "overdue"),
            "tasks_today": sum(1 for r in active if r["due_dt"].date() == today),
            "next_reminder": active[0] if active else None,
        }

    # Data reset -------------------------------------------------------------
    def erase_all(self):
        for table in (
            "reminder_logs", "reminders", "tithes", "attendance_records", "attendance_sessions",
            "care_logs", "members",
        ):
            self.conn.execute("DELETE FROM %s" % table)
        # The light/dark choice is a device preference, not church data, so it survives an erase.
        theme_mode = self.get_setting("theme_mode", DEFAULT_SETTINGS["theme_mode"])
        self.conn.execute("DELETE FROM settings")
        self.conn.commit()
        for key, value in DEFAULT_SETTINGS.items():
            self.conn.execute("INSERT INTO settings(key, value) VALUES (?, ?)",
                              (key, theme_mode if key == "theme_mode" else value))
        self.conn.commit()

    def is_empty(self):
        return self.conn.execute("SELECT COUNT(*) AS c FROM members").fetchone()["c"] == 0 and self.conn.execute(
            "SELECT COUNT(*) AS c FROM reminders"
        ).fetchone()["c"] == 0 and self.conn.execute("SELECT COUNT(*) AS c FROM attendance_sessions").fetchone()["c"] == 0 and self.conn.execute(
            "SELECT COUNT(*) AS c FROM tithes"
        ).fetchone()["c"] == 0
