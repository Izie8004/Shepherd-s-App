"""Reminders list and reminder form."""

from datetime import datetime, timedelta

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView

from ..dialogs import confirm_dialog, date_time_dialog, member_picker_dialog
from ..models import (
    REPEAT_LABELS, REPEAT_OPTIONS, REPEAT_SHORT, first_name, fmt_time, human_datetime, now_local,
    parse_dt,
)
from ..theme import (
    ACCENT_DARK, ACCENT_SOFT, DANGER, DANGER_DARK, DANGER_SOFT, FONT_BOLD, FONT_EXTRABOLD, FONT_MEDIUM,
    FONT_REGULAR, FONT_SEMIBOLD, INFO, INFO_SOFT, INK, INK_SOFT, LINE, MUTED, MUTED_LIGHT, NEUTRAL_SOFT,
    PRIMARY, PRIMARY_SOFT, REMINDER_CATEGORIES, SUCCESS, SUCCESS_SOFT, SURFACE, SURFACE_ALT, TRANSPARENT,
    WHITE, reminder_meta, with_alpha,
)
from ..widgets import (
    AppInput, Badge, Card, Chip, Icon, IconBadge, IconButton, PillButton, PickerField, Txt, TouchCard,
    WrapLabel, banner, empty_state, flexible, form_field, hbox, one_line, section_header, show_toast,
    stat_tile, vbox,
)
from .base import BaseScreen, PageHeader, build_form_base, root_scroll, tab_header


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


def _default_due():
    base = now_local() + timedelta(hours=1)
    minute = ((base.minute + 4) // 5) * 5
    if minute >= 60:
        base = base.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    else:
        base = base.replace(minute=minute, second=0, microsecond=0)
    return base


class RemindersScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.tab = "active"
        root = BoxLayout(orientation="vertical")
        top = vbox(spacing=10, padding=[dp(18), dp(10), dp(18), dp(6)])
        head = hbox(spacing=10)
        texts = vbox(spacing=2)
        texts.size_hint_x = 1
        title_lbl = Txt(text="Reminders", font_name=FONT_EXTRABOLD, font_size=sp(24), color=INK, size_hint_y=None,
                        height=dp(33), halign="left", valign="middle")
        title_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], dp(33))))
        texts.add_widget(title_lbl)
        texts.add_widget(WrapLabel(text="Gentle nudges for visits, check-ups, and follow-ups.", font_size=sp(12.5), color=MUTED))
        head.add_widget(texts)
        new_btn = PillButton(text="New", icon_name="add", label_size=12.5, fixed_height=38, radius=19, size_hint=(None, None))
        new_btn.width = dp(82)
        new_btn.bind(on_release=lambda *_: self.app.open_reminder_form())
        head.add_widget(new_btn)
        top.add_widget(head)

        self.stats_holder = vbox(spacing=0)
        top.add_widget(self.stats_holder)

        tabs = hbox(spacing=8)
        self.tab_chips = {}
        for key, label in (("active", "Active"), ("completed", "Completed")):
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
        stats = self.db.reminder_stats()
        self.stats_holder.clear_widgets()
        row = hbox(spacing=8)
        row.add_widget(stat_tile("Overdue", str(stats["overdue"]), fg_color=DANGER if stats["overdue"] else MUTED,
                                 bg_color=DANGER_SOFT if stats["overdue"] else NEUTRAL_SOFT))
        row.add_widget(stat_tile("Due today", str(stats["today"]), fg_color=ACCENT_DARK, bg_color=ACCENT_SOFT))
        row.add_widget(stat_tile("Upcoming", str(stats["upcoming"]), fg_color=INFO, bg_color=INFO_SOFT))
        self.stats_holder.add_widget(row)
        self.tab_chips["active"].text = "Active · %d" % stats["active"]
        self.tab_chips["completed"].text = "Completed"
        for key, chip in self.tab_chips.items():
            chip.selected = (key == self.tab)
        self._reload_list()

    def _reload_list(self):
        app = self.app
        self.list_content.clear_widgets()
        if self.tab == "active":
            active = self.db.list_active_reminders()
            if not active:
                self.list_content.add_widget(empty_state(
                    "notifications_none", "All clear for now",
                    "Create a reminder for visits, check-ups, services, or follow-ups. We'll nudge you on time and let you snooze or mark it done.",
                    button_text="New reminder", on_button=lambda: app.open_reminder_form(),
                ))
                return
            now = now_local()
            groups = [
                ("OVERDUE", [r for r in active if r["due_state"] == "overdue"], DANGER),
                ("TODAY", [r for r in active if r["due_state"] == "today" and r["due_dt"].date() == now.date()], ACCENT_DARK),
                ("UPCOMING", [r for r in active if r["due_state"] == "upcoming"], MUTED),
            ]
            for title, items, color in groups:
                if not items:
                    continue
                header = hbox(spacing=6, padding=[dp(2), dp(4), dp(2), dp(0)])
                header.add_widget(Txt(text="%s · %d" % (title, len(items)), font_name=FONT_BOLD, font_size=sp(10.8),
                                      color=color, size_hint_y=None, height=dp(16)))
                self.list_content.add_widget(header)
                for reminder in items:
                    self.list_content.add_widget(self._reminder_card(reminder))
            return

        logs = self.db.list_completed_reminders(limit=80)
        if not logs:
            self.list_content.add_widget(empty_state(
                "task_alt", "Nothing completed yet",
                "When you mark a reminder as done, it will be saved here as a record of your faithful follow-up.",
            ))
            return
        for log in logs:
            self.list_content.add_widget(self._completed_card(log))

    def _reminder_card(self, reminder):
        app = self.app
        meta = reminder_meta(reminder.get("category", "Other"))
        overdue = reminder.get("due_state") == "overdue"
        card = TouchCard(padding=[dp(13), dp(12), dp(12), dp(11)], radius=16, spacing=dp(8),
                         border_color=with_alpha(DANGER, 0.38) if overdue else LINE)
        main = hbox(spacing=10)
        main.add_widget(IconBadge(meta["icon"], diameter=40, icon_size=20, radius=13, bg_color=meta["bg"], fg_color=meta["fg"]))
        texts = vbox(spacing=2)
        texts.size_hint_x = 1
        texts.add_widget(WrapLabel(text=reminder["title"], font_name=FONT_SEMIBOLD, font_size=sp(14), color=INK))
        bits = [human_datetime(reminder["due_at"]), reminder.get("category") or "Reminder"]
        if reminder.get("member_name"):
            bits.append(first_name(reminder["member_name"]))
        if overdue:
            bits.append(reminder["due_text"])
        texts.add_widget(one_line(" · ".join(bits), font_size=11.3, color=DANGER if overdue else MUTED,
                                  font_name=FONT_MEDIUM, height=17))
        notes = (reminder.get("notes") or "").strip()
        if notes:
            texts.add_widget(one_line(notes, font_size=11.5, color=INK_SOFT, font_name=FONT_REGULAR, height=17))
        main.add_widget(texts)
        card.add_widget(main)

        actions = hbox(spacing=6)
        snooze_btn = PillButton(text="Snooze", icon_name="snooze", label_size=11.3, bg_color=INFO_SOFT, fg_color=INFO,
                                fixed_height=32, radius=16, size_hint=(None, None))
        snooze_btn.width = dp(94)
        snooze_btn.bind(on_release=lambda *_: app.snooze_reminder(reminder))
        actions.add_widget(snooze_btn)
        repeat = reminder.get("repeat") or "none"
        if repeat != "none":
            actions.add_widget(Badge(text=REPEAT_SHORT.get(repeat, repeat), fg_color=MUTED, bg_color=NEUTRAL_SOFT,
                                     icon_name="repeat", font_size=10.5, height=26))
        actions.add_widget(flexible())
        done_btn = PillButton(text="Done", icon_name="check", label_size=11.3, bg_color=SUCCESS_SOFT, fg_color=SUCCESS,
                              fixed_height=32, radius=16, size_hint=(None, None))
        done_btn.width = dp(76)
        done_btn.bind(on_release=lambda *_: app.complete_reminder(reminder["id"]))
        actions.add_widget(done_btn)
        card.add_widget(actions)
        card.bind(on_release=lambda *_: app.open_reminder_form(reminder_id=reminder["id"]))
        return card

    def _completed_card(self, log):
        meta = reminder_meta(log.get("category", "Other"))
        card = Card(padding=[dp(12), dp(10), dp(12), dp(10)], spacing=0, radius=15, shadow=False)
        row = hbox(spacing=10)
        row.add_widget(IconBadge("check_circle", diameter=36, icon_size=19, radius=12, bg_color=SUCCESS_SOFT, fg_color=SUCCESS))
        texts = vbox(spacing=2)
        texts.size_hint_x = 1
        texts.add_widget(one_line(log["title"], font_size=13.5, color=INK_SOFT, font_name=FONT_SEMIBOLD, height=20))
        bits = [log.get("category") or "Reminder",
                "Completed %s" % human_datetime(log["completed_at"])]
        if log.get("member_name"):
            bits.append(first_name(log["member_name"]))
        texts.add_widget(one_line(" · ".join(bits), font_size=11.2, color=MUTED, height=16))
        row.add_widget(texts)
        card.add_widget(row)
        return card


class ReminderFormScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.reminder_id = None
        self.category = "Other"
        self.due_dt = _default_due()
        self.repeat = "none"
        self.member = None

        root, self.scroll, self.content, self.header, self.save_btn = build_form_base(
            self, save_text="Create reminder", save_icon="check", on_save=self._save,
        )
        self._error_holder = vbox(spacing=0)
        self.content.add_widget(self._error_holder)

        self.content.add_widget(section_header("What needs doing?"))
        what = Card(padding=dp(14), spacing=dp(11), radius=18)
        self.title_input = AppInput(hint_text="e.g. Visit Sister Grace")
        self.notes_input = AppInput(hint_text="Details to remember (optional)", multiline=True, input_height=86)
        what.add_widget(form_field("Reminder title", self.title_input, required=True))
        what.add_widget(form_field("Notes", self.notes_input))
        self.content.add_widget(what)

        self.content.add_widget(section_header("When and what kind?"))
        when = Card(padding=dp(14), spacing=dp(10), radius=18)
        when.add_widget(Txt(text="Category", font_name=FONT_SEMIBOLD, font_size=sp(12), color=INK_SOFT, size_hint_y=None,
                            height=dp(17)))
        cat_scroll, self.category_chips = _chip_strip([(c, c) for c in REMINDER_CATEGORIES], self.category,
                                                      self._select_category)
        when.add_widget(cat_scroll)
        self.due_field = PickerField(glyph="calendar_today")
        self.due_field.bind(on_release=self._pick_due)
        when.add_widget(form_field("Date & time", self.due_field))
        when.add_widget(Txt(text="Repeat", font_name=FONT_SEMIBOLD, font_size=sp(12), color=INK_SOFT, size_hint_y=None,
                            height=dp(17)))
        rep_scroll, self.repeat_chips = _chip_strip([(key, label) for key, label in REPEAT_OPTIONS], self.repeat,
                                                    self._select_repeat)
        when.add_widget(rep_scroll)
        self.content.add_widget(when)

        self.content.add_widget(section_header("Link to a member"))
        self.member_field = PickerField(glyph="person_outline")
        self.member_field.bind(on_release=self._pick_member)
        self.content.add_widget(self.member_field)
        self.content.add_widget(banner(
            "notifications_active",
            "We'll notify you on this phone at the chosen time. You can snooze or mark it done from the notification.",
            PRIMARY, PRIMARY_SOFT,
        ))

        self._delete_holder = vbox(spacing=0)
        self.content.add_widget(self._delete_holder)

    def load(self, reminder_id=None, **preset):
        self._error_holder.clear_widgets()
        self.reminder_id = reminder_id
        self._delete_holder.clear_widgets()
        if reminder_id:
            reminder = self.db.get_reminder(reminder_id)
            if not reminder:
                self.app.show_tab("reminders")
                return
            self.header.set_text("Edit reminder", "Adjust the time, details, or repeat")
            self._set_save_text("Save changes")
            self.title_input.text = reminder.get("title") or ""
            self.notes_input.text = reminder.get("notes") or ""
            self.category = reminder.get("category") if reminder.get("category") in REMINDER_CATEGORIES else "Other"
            self.due_dt = reminder["due_dt"]
            self.repeat = reminder.get("repeat") or "none"
            mid = reminder.get("member_id")
            if mid:
                member = self.db.get_member(mid)
                if member:
                    self.member = {"id": member["id"], "full_name": member["full_name"], "status": member["status"]}
                elif reminder.get("member_name"):
                    self.member = {"id": mid, "full_name": reminder["member_name"], "status": "Member"}
                else:
                    self.member = None
            else:
                self.member = None
            delete_btn = PillButton(text="Delete reminder", icon_name="delete_outline", label_size=13,
                                    bg_color=DANGER_SOFT, fg_color=DANGER_DARK, fixed_height=46)
            delete_btn.bind(on_release=lambda *_: self._confirm_delete())
            self._delete_holder.add_widget(delete_btn)
        else:
            self.header.set_text("New reminder", "We'll nudge you at the right time")
            self._set_save_text("Create reminder")
            self.title_input.text = preset.get("title") or ""
            self.notes_input.text = preset.get("notes") or ""
            self.category = preset.get("category") if preset.get("category") in REMINDER_CATEGORIES else "Other"
            self.due_dt = parse_dt(preset["due_at"]) if preset.get("due_at") else _default_due()
            self.repeat = preset.get("repeat") if preset.get("repeat") in REPEAT_LABELS else "none"
            self.member = None
            if preset.get("member_id"):
                member = self.db.get_member(preset["member_id"])
                if member:
                    self.member = {"id": member["id"], "full_name": member["full_name"], "status": member["status"]}
        self._refresh_fields()
        Clock.schedule_once(lambda *_: setattr(self.scroll, "scroll_y", 1), 0)

    def _set_save_text(self, text):
        self.save_btn._label_text = text
        if self.save_btn._text_label is not None:
            self.save_btn._text_label.text = text

    def _refresh_fields(self):
        for key, chip in self.category_chips.items():
            chip.selected = (key == self.category)
        for key, chip in self.repeat_chips.items():
            chip.selected = (key == self.repeat)
        self.due_field.text = human_datetime(self.due_dt, year=True)
        self.due_field.text_color = INK
        if self.member:
            self.member_field.text = self.member["full_name"]
            self.member_field.text_color = INK
        else:
            self.member_field.text = "No member linked"
            self.member_field.text_color = MUTED_LIGHT

    def _select_category(self, key):
        self.category = key
        for name, chip in self.category_chips.items():
            chip.selected = (name == key)

    def _select_repeat(self, key):
        self.repeat = key
        for name, chip in self.repeat_chips.items():
            chip.selected = (name == key)

    def _pick_due(self, *_):
        date_time_dialog(initial=self.due_dt, include_time=True, title="Reminder time", on_apply=self._apply_due)

    def _apply_due(self, value):
        if value:
            self.due_dt = value
            self._refresh_fields()

    def _pick_member(self, *_):
        members, _ = self.db.list_members("", "all")
        member_picker_dialog(
            members, self._apply_member, title="Link reminder to a member", allow_none=True,
            none_label="No member linked", selected_id=self.member["id"] if self.member else None,
        )

    def _apply_member(self, member):
        if member is None:
            self.member = None
        else:
            self.member = {"id": member["id"], "full_name": member["full_name"], "status": member.get("status", "Member")}
        self._refresh_fields()

    def _show_error(self, message):
        self._error_holder.clear_widgets()
        self._error_holder.add_widget(banner("error_outline", message, DANGER_DARK, DANGER_SOFT))
        Clock.schedule_once(lambda *_: setattr(self.scroll, "scroll_y", 1), 0)

    def _save(self, *_):
        self._error_holder.clear_widgets()
        title = self.title_input.text.strip()
        if not title:
            self._show_error("Please enter a short title for the reminder.")
            self.title_input.focus = True
            return
        if self.repeat == "none" and self.due_dt <= now_local():
            self._show_error("Choose a time in the future for a one-time reminder. You can also set it to repeat.")
            return
        data = {
            "title": title,
            "notes": self.notes_input.text.strip(),
            "category": self.category,
            "due_at": self.due_dt,
            "repeat": self.repeat,
            "member_id": self.member["id"] if self.member else None,
        }
        if self.reminder_id:
            self.db.update_reminder(self.reminder_id, data)
            self.scheduler.sync_all()
            self.app.pop_screen()
            show_toast("Reminder updated.")
            return
        self.db.create_reminder(data)
        self.scheduler.sync_all()
        self.app.pop_screen()
        show_toast("Reminder created. We'll nudge you on time.")

    def _confirm_delete(self):
        confirm_dialog(
            "Delete reminder?",
            "This removes the reminder and cancels its notification. Completed history stays in your records.",
            "Delete", danger=True, icon_name="delete_outline", on_confirm=self._delete_reminder,
        )

    def _delete_reminder(self):
        self.db.delete_reminder(self.reminder_id)
        self.scheduler.sync_all()
        self.app.pop_screen()
        show_toast("Reminder deleted.")
