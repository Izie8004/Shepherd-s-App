"""Records: attendance, giving, and pastoral care history with their entry forms."""

from datetime import date, datetime, time, timedelta

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView

from ..dialogs import confirm_dialog, date_time_dialog, member_picker_dialog
from ..models import (
    first_name, fmt_date_short, fmt_money, human_datetime, now_local, parse_date, parse_dt,
)
from ..theme import (
    ACCENT_DARK, ACCENT_SOFT, CARE_KINDS, DANGER, DANGER_DARK, DANGER_SOFT, FONT_BOLD, FONT_EXTRABOLD,
    FONT_MEDIUM, FONT_REGULAR, FONT_SEMIBOLD, FUND_OPTIONS, INFO, INFO_SOFT, INK, INK_SOFT, LINE,
    METHOD_OPTIONS, MUTED, MUTED_LIGHT, NEUTRAL_SOFT, PRIMARY, PRIMARY_DARK, PRIMARY_SOFT, PRIMARY_TINT,
    SERVICE_OPTIONS, SUCCESS, SUCCESS_SOFT, SURFACE, SURFACE_ALT, TRANSPARENT, WHITE, GOLD, care_meta,
    with_alpha,
)
from ..widgets import (
    AppInput, Avatar, Badge, Card, Chip, Divider, Icon, IconBadge, IconButton, PillButton, PickerField,
    SearchField, Txt, TouchCard, WrapLabel, banner, empty_state, flexible, form_field, hbox, one_line,
    section_header, show_toast, stat_tile, vbox,
)
from .base import BaseScreen, build_form_base, root_scroll, tab_header

TABS = [("attendance", "Attendance"), ("giving", "Giving"), ("care", "Care")]


def _chip_strip(options, selected, on_select, spacing=8):
    scroll = ScrollView(size_hint_y=None, height=dp(40), do_scroll_y=False, bar_width=0)
    row = hbox(spacing=spacing, padding=[0, dp(2), 0, dp(2)])
    row.size_hint_x = None
    row.bind(minimum_width=row.setter("width"))
    chips = {}
    for key, label in options:
        chip = Chip(text=label, selected=(key == selected))
        chip.bind(on_release=lambda inst, k=key: on_select(k))
        chips[key] = chip
        row.add_widget(chip)
    scroll.add_widget(row)
    return scroll, chips


def _date_field_text(d):
    return d.strftime("%a, %d %b %Y")


def _right_text(text, font_size=11.2, color=None, font_name=None, height=17):
    lbl = Txt(text=text, font_size=sp(font_size), color=color if color is not None else WHITE,
              font_name=font_name or FONT_MEDIUM, size_hint_x=1, size_hint_y=None, height=dp(height),
              halign="right", valign="middle")
    lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], dp(height))))
    return lbl


class RecordsScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.tab = "attendance"
        root = BoxLayout(orientation="vertical")
        top = vbox(spacing=10, padding=[dp(18), dp(10), dp(18), dp(6)])
        head = hbox(spacing=10)
        texts = vbox(spacing=2)
        texts.size_hint_x = 1
        title_lbl = Txt(text="Records", font_name=FONT_EXTRABOLD, font_size=sp(24), color=INK, size_hint_y=None,
                        height=dp(33), halign="left", valign="middle")
        title_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], dp(33))))
        texts.add_widget(title_lbl)
        texts.add_widget(WrapLabel(text="Attendance, giving, and care at a glance.", font_size=sp(12.5), color=MUTED))
        head.add_widget(texts)
        top.add_widget(head)

        tabs = hbox(spacing=8)
        self.tab_chips = {}
        for key, label in TABS:
            chip = Chip(text=label, selected=(key == self.tab))
            chip.bind(on_release=lambda inst, k=key: self._set_tab(k))
            self.tab_chips[key] = chip
            tabs.add_widget(chip)
        top.add_widget(tabs)
        root.add_widget(top)

        self.list_scroll, self.list_content = root_scroll(padding=[dp(18), dp(4), dp(18), dp(24)], spacing=dp(10))
        root.add_widget(self.list_scroll)
        self.add_widget(root)

    def _set_tab(self, key):
        self.tab = key
        self.refresh()

    def refresh(self):
        if not self.app or not self.db:
            return
        for key, chip in self.tab_chips.items():
            chip.selected = (key == self.tab)
        self.list_content.clear_widgets()
        if self.tab == "attendance":
            self._attendance_tab()
        elif self.tab == "giving":
            self._giving_tab()
        else:
            self._care_tab()

    # Attendance -------------------------------------------------------------
    def _attendance_tab(self):
        app = self.app
        stats = self.db.attendance_stats()
        sessions = self.db.list_attendance_sessions(limit=80)
        row = hbox(spacing=8)
        row.add_widget(stat_tile("Last service", str(stats["last_total"]) if sessions else "—", fg_color=PRIMARY,
                                 bg_color=PRIMARY_SOFT))
        row.add_widget(stat_tile("This month avg", str(stats["month_avg"]) if stats["month_count"] else "—",
                                 fg_color=INFO, bg_color=INFO_SOFT))
        self.list_content.add_widget(row)
        btn = PillButton(text="Record attendance", icon_name="add_task", label_size=13.5, fixed_height=46)
        btn.bind(on_release=lambda *_: app.open_attendance_form())
        self.list_content.add_widget(btn)
        if not sessions:
            self.list_content.add_widget(empty_state(
                "event_available", "No attendance recorded yet",
                "Record each service to see attendance totals, trends this month, and who was present.",
                compact=True,
            ))
            return
        self.list_content.add_widget(section_header("Recent services"))
        for session in sessions:
            self.list_content.add_widget(self._session_card(session))

    def _session_card(self, session):
        card = TouchCard(padding=[dp(12), dp(11), dp(10), dp(11)], radius=16, spacing=0)
        row = hbox(spacing=10)
        row.add_widget(IconBadge("event_available", diameter=40, icon_size=20, radius=13, bg_color=INFO_SOFT, fg_color=INFO))
        texts = vbox(spacing=2)
        texts.size_hint_x = 1
        texts.add_widget(one_line(session["service_type"], font_size=14, color=INK, font_name=FONT_SEMIBOLD, height=21))
        try:
            when = fmt_date_short(parse_date(session["date"]))
        except ValueError:
            when = session["date"]
        texts.add_widget(one_line(when, font_size=11.3, color=MUTED, height=17))
        summary = "%d present · %d members + %d guests" % (session["total"], session["members_present"], session["guests"])
        texts.add_widget(one_line(summary, font_size=11.8, color=PRIMARY, font_name=FONT_SEMIBOLD, height=18))
        row.add_widget(texts)
        row.add_widget(IconBadge("chevron_right", diameter=28, icon_size=18, radius=14, bg_color=TRANSPARENT, fg_color=MUTED_LIGHT))
        card.add_widget(row)
        card.bind(on_release=lambda *_: self.app.open_attendance_form(session["id"]))
        return card

    # Giving -----------------------------------------------------------------
    def _giving_tab(self):
        app = self.app
        stats = self.db.giving_stats()
        entries = self.db.list_tithes(limit=100)

        summary = Card(bg_color=PRIMARY, border_color=TRANSPARENT, shadow=True, radius=20,
                       padding=[dp(17), dp(15), dp(17), dp(15)], spacing=dp(3))
        summary.add_widget(Txt(text="THIS MONTH", font_name=FONT_BOLD, font_size=sp(10.2), color=with_alpha(WHITE, 0.66),
                               size_hint_y=None, height=dp(15)))
        summary.add_widget(Txt(text=self.money(stats["this_month"]), font_name=FONT_EXTRABOLD, font_size=sp(26),
                               color=WHITE, size_hint_y=None, height=dp(35)))
        compare = hbox(spacing=8)
        compare.add_widget(Txt(text="Last month %s" % self.money(stats["last_month"]), font_name=FONT_MEDIUM,
                               font_size=sp(11.2), color=with_alpha(WHITE, 0.72), size_hint_y=None, height=dp(17)))
        if stats["change_pct"] is not None:
            pct = stats["change_pct"]
            change_text = "%s%d%% vs last month" % ("+" if pct >= 0 else "", pct)
            change_color = GOLD if pct > 0 else with_alpha(WHITE, 0.86)
        else:
            change_text = "No giving last month"
            change_color = with_alpha(WHITE, 0.62)
        compare.add_widget(_right_text(change_text, font_size=11.2, color=change_color, font_name=FONT_SEMIBOLD))
        summary.add_widget(compare)
        year_row = hbox(spacing=8)
        year_row.add_widget(Txt(text="This year", font_name=FONT_MEDIUM, font_size=sp(11.5), color=with_alpha(WHITE, 0.72),
                                size_hint_y=None, height=dp(18)))
        year_row.add_widget(_right_text(self.money(stats["this_year"]), font_size=12.5, color=GOLD,
                                        font_name=FONT_BOLD, height=18))
        summary.add_widget(year_row)
        self.list_content.add_widget(summary)

        btn = PillButton(text="Record giving", icon_name="payments", label_size=13.5, fixed_height=46)
        btn.bind(on_release=lambda *_: app.open_tithe_form())
        self.list_content.add_widget(btn)
        if not entries:
            self.list_content.add_widget(empty_state(
                "payments", "No giving recorded yet",
                "Record tithes and offerings to see this month's totals and each giver's history.",
                compact=True,
            ))
            return
        self.list_content.add_widget(section_header("Recent giving"))
        for entry in entries:
            self.list_content.add_widget(self._giving_card(entry))

    def _giving_card(self, entry):
        card = Card(padding=[dp(12), dp(10), dp(12), dp(10)], spacing=dp(5), radius=15, shadow=False)
        row = hbox(spacing=9)
        row.add_widget(IconBadge("payments", diameter=34, icon_size=17, radius=11, bg_color=ACCENT_SOFT, fg_color=ACCENT_DARK))
        name = Txt(text=entry.get("member_name") or "General / Anonymous", font_size=sp(13), color=INK,
                   font_name=FONT_SEMIBOLD, size_hint_y=None, height=dp(20), pos_hint={"center_y": 0.5})
        row.add_widget(name)
        amount = Txt(text=self.money(entry["amount"]), font_name=FONT_BOLD, font_size=sp(13), color=ACCENT_DARK,
                     size_hint=(None, None), width=dp(92), height=dp(20), halign="right", valign="middle")
        amount.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], dp(20))))
        amount.pos_hint = {"center_y": 0.5}
        row.add_widget(amount)
        delete_btn = IconButton("delete_outline", size=28, icon_size=15, bg_color=TRANSPARENT, fg_color=MUTED_LIGHT)
        delete_btn.bind(on_release=lambda inst, item=entry: self._confirm_delete_tithe(item))
        row.add_widget(delete_btn)
        card.add_widget(row)
        try:
            when = fmt_date_short(parse_date(entry["date"]))
        except ValueError:
            when = entry["date"]
        details = "%s · %s · %s" % (entry.get("fund") or "Tithe", entry.get("method") or "Cash", when)
        note = (entry.get("notes") or "").strip()
        if note:
            details += " · " + note
        card.add_widget(WrapLabel(text=details, font_size=sp(11.2), color=MUTED, font_name=FONT_MEDIUM))
        return card

    def _confirm_delete_tithe(self, entry):
        try:
            when = fmt_date_short(parse_date(entry["date"]))
        except ValueError:
            when = entry["date"]
        confirm_dialog(
            "Delete giving entry?",
            "Remove %s (%s on %s) for %s?" % (
                self.money(entry["amount"]), entry.get("fund") or "Tithe", when,
                entry.get("member_name") or "General / Anonymous",
            ),
            "Delete", danger=True, icon_name="delete_outline",
            on_confirm=lambda: self._delete_tithe(entry["id"]),
        )

    def _delete_tithe(self, tithe_id):
        self.db.delete_tithe(tithe_id)
        self.refresh()
        show_toast("Giving entry removed.")

    # Care -------------------------------------------------------------------
    def _care_tab(self):
        app = self.app
        stats = self.db.care_stats_this_month()
        counts = self.db.dashboard_counts()
        row = hbox(spacing=8)
        row.add_widget(stat_tile("Visits this month", str(stats.get("Visitation", 0)), fg_color=PRIMARY, bg_color=PRIMARY_SOFT))
        row.add_widget(stat_tile("Check-ups", str(stats.get("Check-up", 0)), fg_color=INFO, bg_color=INFO_SOFT))
        row.add_widget(stat_tile("New converts", str(counts["new_converts"]), fg_color=ACCENT_DARK, bg_color=ACCENT_SOFT))
        self.list_content.add_widget(row)
        btn = PillButton(text="Log a care entry", icon_name="volunteer_activism", label_size=13.5, fixed_height=46)
        btn.bind(on_release=lambda *_: app.log_care_for())
        self.list_content.add_widget(btn)
        logs = self.db.list_care_logs(limit=100)
        if not logs:
            self.list_content.add_widget(empty_state(
                "volunteer_activism", "No care entries yet",
                "Log visits, check-ups, calls, prayer, and notes to build a clear record of your pastoral care.",
                compact=True,
            ))
            return
        self.list_content.add_widget(section_header("Care history"))
        for log in logs:
            self.list_content.add_widget(self._care_card(log))

    def _care_card(self, log):
        meta = care_meta(log.get("kind"))
        card = TouchCard(padding=[dp(12), dp(10), dp(12), dp(10)], radius=15, spacing=dp(6), shadow=False,
                         bg_color=SURFACE, border_color=LINE)
        top = hbox(spacing=9)
        top.add_widget(IconBadge(meta["icon"], diameter=34, icon_size=17, radius=11, bg_color=meta["bg"], fg_color=meta["fg"]))
        texts = vbox(spacing=1)
        texts.size_hint_x = 1
        texts.add_widget(one_line(log.get("member_name") or "Member", font_size=13, color=INK, font_name=FONT_SEMIBOLD, height=19))
        texts.add_widget(one_line("%s · %s" % (meta["label"], human_datetime(log["occurred_at"])), font_size=11, color=MUTED, height=16))
        top.add_widget(texts)
        delete_btn = IconButton("delete_outline", size=30, icon_size=16, bg_color=TRANSPARENT, fg_color=MUTED_LIGHT)
        delete_btn.bind(on_release=lambda inst, entry=log: self._confirm_delete_care(entry))
        top.add_widget(delete_btn)
        card.add_widget(top)
        notes = (log.get("notes") or "").strip()
        if notes:
            card.add_widget(WrapLabel(text=notes, font_size=sp(12.2), color=INK_SOFT))
        if log.get("member_id"):
            card.bind(on_release=lambda *_: self.app.open_member(log["member_id"]))
        return card

    def _confirm_delete_care(self, log):
        meta = care_meta(log.get("kind"))
        confirm_dialog(
            "Delete care entry?",
            "Remove this %s entry for %s?" % (meta["label"].lower(), log.get("member_name") or "this member"),
            "Delete", danger=True, icon_name="delete_outline",
            on_confirm=lambda: self._delete_care(log["id"]),
        )

    def _delete_care(self, care_id):
        self.db.delete_care(care_id)
        self.refresh()
        show_toast("Care entry removed.")


class AttendanceFormScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.session_id = None
        self.service_type = "Sunday Service"
        self.session_date = date.today()
        self.present_ids = set()
        self.members = []
        self.member_search = ""

        root, self.scroll, self.content, self.header, self.save_btn = build_form_base(
            self, save_text="Save attendance", save_icon="check", on_save=self._save,
        )
        self._error_holder = vbox(spacing=0)
        self.content.add_widget(self._error_holder)
        self.content.add_widget(section_header("Service details"))

        details = Card(padding=dp(14), spacing=dp(10), radius=18)
        details.add_widget(Txt(text="Service type", font_name=FONT_SEMIBOLD, font_size=sp(12), color=INK_SOFT,
                               size_hint_y=None, height=dp(17)))
        svc_scroll, self.service_chips = _chip_strip([(s, s) for s in SERVICE_OPTIONS], self.service_type,
                                                     self._select_service)
        details.add_widget(svc_scroll)
        self.date_field = PickerField(glyph="calendar_today")
        self.date_field.bind(on_release=self._pick_date)
        details.add_widget(form_field("Date", self.date_field))
        self.guests_input = AppInput(hint_text="0", input_type="number", input_filter="int")
        details.add_widget(form_field("Guests / visitors", self.guests_input,
                                      helper="Count visitors who are not yet in your member list."))
        self.notes_input = AppInput(hint_text="Sermon title, highlights, or anything to remember (optional)",
                                    multiline=True, input_height=86)
        details.add_widget(form_field("Notes", self.notes_input))
        self.content.add_widget(details)

        self.content.add_widget(section_header("Who was present?"))
        members_card = Card(padding=dp(14), spacing=dp(10), radius=18)
        tools = hbox(spacing=8)
        self.count_label = Txt(text="0 marked present", font_name=FONT_SEMIBOLD, font_size=sp(12.5), color=PRIMARY,
                               size_hint=(None, None), width=dp(150), height=dp(20), pos_hint={"center_y": 0.5})
        tools.add_widget(self.count_label)
        tools.add_widget(flexible())
        all_btn = PillButton(text="Select all", icon_name=None, label_size=11.2, bg_color=PRIMARY_SOFT, fg_color=PRIMARY,
                             fixed_height=30, radius=15, size_hint=(None, None))
        all_btn.width = dp(82)
        all_btn.bind(on_release=lambda *_: self._select_all())
        clear_btn = PillButton(text="Clear", icon_name=None, label_size=11.2, bg_color=NEUTRAL_SOFT, fg_color=INK_SOFT,
                               fixed_height=30, radius=15, size_hint=(None, None))
        clear_btn.width = dp(62)
        clear_btn.bind(on_release=lambda *_: self._clear_present())
        tools.add_widget(all_btn)
        tools.add_widget(clear_btn)
        members_card.add_widget(tools)
        self.search = SearchField(hint_text="Find a member by name or phone")
        self.search.input.bind(text=self._on_member_search)
        members_card.add_widget(self.search)
        self.rows_holder = vbox(spacing=dp(6))
        members_card.add_widget(self.rows_holder)
        self.content.add_widget(members_card)

        self._delete_holder = vbox(spacing=0)
        self.content.add_widget(self._delete_holder)

    def load(self, session_id=None, **kwargs):
        self._error_holder.clear_widgets()
        self.session_id = session_id
        self._delete_holder.clear_widgets()
        self.member_search = ""
        if self.search.input.text:
            self.search.input.text = ""
        if session_id:
            session = self.db.get_attendance(session_id)
            if not session:
                self.app.show_tab("records")
                return
            self.header.set_text("Edit attendance", "Update who was present or the service details")
            self._set_save_text("Save changes")
            self.service_type = session["service_type"] if session["service_type"] in SERVICE_OPTIONS else "Other"
            try:
                self.session_date = parse_date(session["date"])
            except ValueError:
                self.session_date = date.today()
            self.guests_input.text = str(session.get("guests") or 0)
            self.notes_input.text = session.get("notes") or ""
            self.present_ids = set(int(x) for x in session.get("present_ids", []))
            delete_btn = PillButton(text="Delete attendance record", icon_name="delete_outline", label_size=13,
                                    bg_color=DANGER_SOFT, fg_color=DANGER_DARK, fixed_height=46)
            delete_btn.bind(on_release=lambda *_: self._confirm_delete())
            self._delete_holder.add_widget(delete_btn)
        else:
            self.header.set_text("Record attendance", "Mark who was present and add any guests")
            self._set_save_text("Save attendance")
            self.service_type = "Sunday Service"
            self.session_date = date.today()
            self.guests_input.text = "0"
            self.notes_input.text = ""
            self.present_ids = set()
        self.members, _ = self.db.list_members("", "all")
        valid = set(m["id"] for m in self.members)
        self.present_ids = set(x for x in self.present_ids if x in valid)
        self._refresh_fields()
        self._rebuild_rows()
        Clock.schedule_once(lambda *_: setattr(self.scroll, "scroll_y", 1), 0)

    def _set_save_text(self, text):
        self.save_btn._label_text = text
        if self.save_btn._text_label is not None:
            self.save_btn._text_label.text = text

    def _refresh_fields(self):
        for key, chip in self.service_chips.items():
            chip.selected = (key == self.service_type)
        self.date_field.text = _date_field_text(self.session_date)

    def _select_service(self, key):
        self.service_type = key
        for name, chip in self.service_chips.items():
            chip.selected = (name == key)

    def _pick_date(self, *_):
        date_time_dialog(initial=self.session_date, include_time=False, allow_clear=False, title="Service date",
                         on_apply=self._apply_date)

    def _apply_date(self, value):
        if value:
            self.session_date = value
            self._refresh_fields()

    def _on_member_search(self, inst, value):
        self.member_search = value or ""
        self._rebuild_rows()

    def _update_count(self):
        self.count_label.text = "%d marked present" % len(self.present_ids)

    def _rebuild_rows(self):
        self.rows_holder.clear_widgets()
        needle = self.member_search.strip().lower()
        shown = 0
        for member in self.members:
            hay = ((member.get("full_name") or "") + " " + (member.get("phone") or "")).lower()
            if needle and needle not in hay:
                continue
            shown += 1
            selected = member["id"] in self.present_ids
            row_card = TouchCard(padding=[dp(8), dp(6), dp(8), dp(6)], radius=12, shadow=False,
                                 bg_color=PRIMARY_TINT if selected else SURFACE_ALT,
                                 border_color=PRIMARY if selected else LINE, spacing=0)
            row = hbox(spacing=8)
            row.add_widget(Avatar(member["full_name"], 32))
            texts = vbox(spacing=0)
            texts.size_hint_x = 1
            texts.add_widget(one_line(member["full_name"], font_size=12.8, color=INK, font_name=FONT_SEMIBOLD, height=19))
            meta = member.get("status") or "Member"
            if member.get("care_reason"):
                meta = "%s · %s" % (meta, member["care_reason"])
            texts.add_widget(one_line(meta, font_size=10.8, color=MUTED, height=15))
            row.add_widget(texts)
            row.add_widget(IconBadge(
                "check_circle" if selected else "radio_button_unchecked", diameter=26, icon_size=18, radius=13,
                bg_color=TRANSPARENT, fg_color=PRIMARY if selected else MUTED_LIGHT,
            ))
            row_card.add_widget(row)
            row_card.bind(on_release=lambda inst, mid=member["id"]: self._toggle_member(mid))
            self.rows_holder.add_widget(row_card)
        if shown == 0:
            message = "No member matches your search." if needle else (
                "No members yet. Enter the number of guests above, or add members from the Members tab."
            )
            self.rows_holder.add_widget(WrapLabel(text=message, font_size=sp(12), color=MUTED,
                                                  halign="center"))
        self._update_count()

    def _toggle_member(self, member_id):
        if member_id in self.present_ids:
            self.present_ids.discard(member_id)
        else:
            self.present_ids.add(member_id)
        self._rebuild_rows()

    def _select_all(self):
        self.present_ids = set(m["id"] for m in self.members)
        self._rebuild_rows()

    def _clear_present(self):
        self.present_ids = set()
        self._rebuild_rows()

    def _show_error(self, message):
        self._error_holder.clear_widgets()
        self._error_holder.add_widget(banner("error_outline", message, DANGER_DARK, DANGER_SOFT))
        Clock.schedule_once(lambda *_: setattr(self.scroll, "scroll_y", 1), 0)

    def _save(self, *_):
        self._error_holder.clear_widgets()
        raw_guests = (self.guests_input.text or "").strip() or "0"
        try:
            guests = int(raw_guests)
            if guests < 0:
                raise ValueError
        except ValueError:
            self._show_error("Enter the number of guests as a whole number, for example 3.")
            return
        valid = set(m["id"] for m in self.members)
        present = [mid for mid in self.present_ids if mid in valid]
        if len(present) + guests <= 0:
            self._show_error("Mark at least one member present, or enter the number of guests.")
            return
        if not self.session_date:
            self._show_error("Please choose the service date.")
            return
        editing = bool(self.session_id)
        self.db.save_attendance(self.session_id, self.session_date, self.service_type, guests,
                                self.notes_input.text.strip(), present)
        self.app.pop_screen()
        show_toast("Attendance updated." if editing else "Attendance saved.")

    def _confirm_delete(self):
        confirm_dialog(
            "Delete attendance record?",
            "This removes this service and its present-member marks. Member profiles will no longer show attendance for it.",
            "Delete", danger=True, icon_name="delete_outline", on_confirm=self._delete_session,
        )

    def _delete_session(self):
        self.db.delete_attendance(self.session_id)
        self.app.pop_screen()
        show_toast("Attendance record deleted.")


class TitheFormScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.member = None
        self.fund = "Tithe"
        self.method = "Cash"
        self.entry_date = date.today()

        root, self.scroll, self.content, self.header, self.save_btn = build_form_base(
            self, save_text="Save giving", save_icon="check", on_save=self._save,
        )
        self._error_holder = vbox(spacing=0)
        self.content.add_widget(self._error_holder)
        self.content.add_widget(section_header("Giving details"))

        details = Card(padding=dp(14), spacing=dp(11), radius=18)
        self.member_field = PickerField(glyph="person_outline")
        self.member_field.bind(on_release=self._pick_member)
        details.add_widget(form_field("From", self.member_field,
                                      helper="Leave as General / Anonymous when the giver is unknown."))
        self.amount_input = AppInput(hint_text="0.00", input_type="number", input_filter="float")
        details.add_widget(form_field("Amount", self.amount_input, required=True,
                                      helper="Enter the amount received in %s." % self.symbol()))
        details.add_widget(Txt(text="Fund", font_name=FONT_SEMIBOLD, font_size=sp(12), color=INK_SOFT,
                               size_hint_y=None, height=dp(17)))
        fund_scroll, self.fund_chips = _chip_strip([(f, f) for f in FUND_OPTIONS], self.fund, self._select_fund)
        details.add_widget(fund_scroll)
        details.add_widget(Txt(text="Method", font_name=FONT_SEMIBOLD, font_size=sp(12), color=INK_SOFT,
                               size_hint_y=None, height=dp(17)))
        method_scroll, self.method_chips = _chip_strip([(m, m) for m in METHOD_OPTIONS], self.method, self._select_method)
        details.add_widget(method_scroll)
        self.date_field = PickerField(glyph="calendar_today")
        self.date_field.bind(on_release=self._pick_date)
        details.add_widget(form_field("Date received", self.date_field))
        self.notes_input = AppInput(hint_text="Reference number, pledge, or note (optional)", multiline=True,
                                    input_height=80)
        details.add_widget(form_field("Notes", self.notes_input))
        self.content.add_widget(details)

    def load(self, member_id=None, **kwargs):
        self._error_holder.clear_widgets()
        self.header.set_text("Record giving", "Tithes, offerings, and other gifts")
        self.fund = "Tithe"
        self.method = "Cash"
        self.entry_date = date.today()
        self.amount_input.text = ""
        self.notes_input.text = ""
        self.member = None
        if member_id:
            member = self.db.get_member(member_id)
            if member:
                self.member = {"id": member["id"], "full_name": member["full_name"]}
        self._refresh_fields()
        Clock.schedule_once(lambda *_: setattr(self.scroll, "scroll_y", 1), 0)

    def _refresh_fields(self):
        for key, chip in self.fund_chips.items():
            chip.selected = (key == self.fund)
        for key, chip in self.method_chips.items():
            chip.selected = (key == self.method)
        self.date_field.text = _date_field_text(self.entry_date)
        if self.member:
            self.member_field.text = self.member["full_name"]
            self.member_field.text_color = INK
        else:
            self.member_field.text = "General / Anonymous"
            self.member_field.text_color = INK_SOFT

    def _select_fund(self, key):
        self.fund = key
        for name, chip in self.fund_chips.items():
            chip.selected = (name == key)

    def _select_method(self, key):
        self.method = key
        for name, chip in self.method_chips.items():
            chip.selected = (name == key)

    def _pick_member(self, *_):
        members, _ = self.db.list_members("", "all")
        member_picker_dialog(
            members, self._apply_member, title="Who gave this gift?", allow_none=True,
            none_label="General / Anonymous", selected_id=self.member["id"] if self.member else None,
        )

    def _apply_member(self, member):
        if member is None:
            self.member = None
        else:
            self.member = {"id": member["id"], "full_name": member["full_name"]}
        self._refresh_fields()

    def _pick_date(self, *_):
        date_time_dialog(initial=self.entry_date, include_time=False, allow_clear=False, title="Date received",
                         on_apply=self._apply_date)

    def _apply_date(self, value):
        if value:
            self.entry_date = value
            self._refresh_fields()

    def _show_error(self, message):
        self._error_holder.clear_widgets()
        self._error_holder.add_widget(banner("error_outline", message, DANGER_DARK, DANGER_SOFT))
        Clock.schedule_once(lambda *_: setattr(self.scroll, "scroll_y", 1), 0)

    def _save(self, *_):
        self._error_holder.clear_widgets()
        raw = (self.amount_input.text or "").strip()
        cleaned = raw.replace(",", "").replace(" ", "").replace(self.symbol(), "")
        try:
            amount = float(cleaned)
        except ValueError:
            self._show_error("Enter the amount received, for example 250 or 250.50.")
            return
        if amount <= 0:
            self._show_error("The amount must be greater than zero.")
            return
        amount = round(amount, 2)
        self.db.add_tithe(
            self.member["id"] if self.member else None, amount, self.entry_date, self.fund, self.method,
            self.notes_input.text.strip(),
        )
        self.app.pop_screen()
        show_toast("Giving record saved.")


class CareFormScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.member = None
        self.kind = "Visitation"
        self.occurred_at = now_local()
        self.followup = "none"

        root, self.scroll, self.content, self.header, self.save_btn = build_form_base(
            self, save_text="Save care entry", save_icon="check", on_save=self._save,
        )
        self._error_holder = vbox(spacing=0)
        self.content.add_widget(self._error_holder)
        self.content.add_widget(section_header("Care details"))

        details = Card(padding=dp(14), spacing=dp(11), radius=18)
        self.member_field = PickerField(glyph="person_outline")
        self.member_field.bind(on_release=self._pick_member)
        details.add_widget(form_field("Member", self.member_field, required=True))
        details.add_widget(Txt(text="Type of care", font_name=FONT_SEMIBOLD, font_size=sp(12), color=INK_SOFT,
                               size_hint_y=None, height=dp(17)))
        kind_scroll, self.kind_chips = _chip_strip([(k, k) for k in CARE_KINDS], self.kind, self._select_kind)
        details.add_widget(kind_scroll)
        self.when_field = PickerField(glyph="schedule")
        self.when_field.bind(on_release=self._pick_when)
        details.add_widget(form_field("Date & time", self.when_field))
        self.notes_input = AppInput(hint_text="What happened, what you discussed, prayer points...", multiline=True,
                                    input_height=110)
        details.add_widget(form_field("Notes", self.notes_input))
        self.content.add_widget(details)

        follow_card = Card(bg_color=PRIMARY_TINT, border_color=PRIMARY_SOFT, shadow=False, radius=16,
                           padding=dp(14), spacing=dp(8))
        follow_card.add_widget(Txt(text="Follow-up reminder", font_name=FONT_SEMIBOLD, font_size=sp(12.8), color=INK,
                                   size_hint_y=None, height=dp(19)))
        follow_card.add_widget(WrapLabel(
            text="Optional. We'll add a reminder at 10:00 AM on the chosen day so this care continues.",
            font_size=sp(11.5), color=MUTED,
        ))
        follow_scroll, self.follow_chips = _chip_strip(
            [("none", "No reminder"), ("7", "In 7 days"), ("14", "In 14 days"), ("30", "In 30 days")],
            self.followup, self._select_followup,
        )
        follow_card.add_widget(follow_scroll)
        self.content.add_widget(follow_card)

    def load(self, member_id=None, kind=None, **kwargs):
        self._error_holder.clear_widgets()
        self.kind = kind if kind in CARE_KINDS else "Visitation"
        self.occurred_at = now_local()
        self.followup = "none"
        self.notes_input.text = ""
        self.member = None
        if member_id:
            member = self.db.get_member(member_id)
            if member:
                self.member = {"id": member["id"], "full_name": member["full_name"]}
        subtitle = self.member["full_name"] if self.member else "Record a visit, check-up, call, or note"
        self.header.set_text("Log care", subtitle)
        self._refresh_fields()
        Clock.schedule_once(lambda *_: setattr(self.scroll, "scroll_y", 1), 0)

    def _refresh_fields(self):
        for key, chip in self.kind_chips.items():
            chip.selected = (key == self.kind)
        for key, chip in self.follow_chips.items():
            chip.selected = (key == self.followup)
        self.when_field.text = human_datetime(self.occurred_at, year=True)
        if self.member:
            self.member_field.text = self.member["full_name"]
            self.member_field.text_color = INK
        else:
            self.member_field.text = "Select a member"
            self.member_field.text_color = MUTED_LIGHT

    def _select_kind(self, key):
        self.kind = key
        for name, chip in self.kind_chips.items():
            chip.selected = (name == key)

    def _select_followup(self, key):
        self.followup = key
        for name, chip in self.follow_chips.items():
            chip.selected = (name == key)

    def _pick_member(self, *_):
        members, _ = self.db.list_members("", "all")
        member_picker_dialog(
            members, self._apply_member, title="Who did you care for?", allow_none=False,
            selected_id=self.member["id"] if self.member else None,
        )

    def _apply_member(self, member):
        if member is None:
            self.member = None
        else:
            self.member = {"id": member["id"], "full_name": member["full_name"]}
            self.header.set_text("Log care", self.member["full_name"])
        self._refresh_fields()

    def _pick_when(self, *_):
        date_time_dialog(initial=self.occurred_at, include_time=True, title="When did this happen?",
                         on_apply=self._apply_when)

    def _apply_when(self, value):
        if value:
            self.occurred_at = value
            self._refresh_fields()

    def _show_error(self, message):
        self._error_holder.clear_widgets()
        self._error_holder.add_widget(banner("error_outline", message, DANGER_DARK, DANGER_SOFT))
        Clock.schedule_once(lambda *_: setattr(self.scroll, "scroll_y", 1), 0)

    def _save(self, *_):
        self._error_holder.clear_widgets()
        if not self.member:
            self._show_error("Select the member this care entry is for.")
            return
        self.db.add_care(self.member["id"], self.kind, self.occurred_at, self.notes_input.text.strip())
        created_reminder = False
        if self.followup in ("7", "14", "30"):
            days = int(self.followup)
            base_day = max(self.occurred_at.date(), date.today())
            due = datetime.combine(base_day + timedelta(days=days), time(10, 0))
            if self.kind == "Visitation":
                note = "Follow up after your visit. Check in and pray together."
            elif self.kind == "Check-up":
                note = "See how they are doing after their check-up."
            else:
                note = "Check in and see how they are doing."
            self.db.create_reminder({
                "title": "Follow up with %s" % first_name(self.member["full_name"]),
                "notes": note,
                "category": "Follow-up",
                "due_at": due,
                "repeat": "none",
                "member_id": self.member["id"],
            })
            created_reminder = True
        self.scheduler.sync_all()
        self.app.pop_screen()
        if created_reminder:
            show_toast("Care entry saved. Follow-up reminder set.")
        else:
            show_toast("Care entry saved.")
