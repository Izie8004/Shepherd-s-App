"""Modal dialogs: confirmations, snooze choices, calendar, and member picker."""

import calendar
from datetime import date, datetime, time, timedelta
from functools import partial

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.gridlayout import GridLayout
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView

from .icons import icon
from .models import (
    fmt_date_short, fmt_time, human_date, human_datetime, now_local, parse_date, parse_dt,
)
from .theme import (
    ACCENT, ACCENT_DARK, ACCENT_SOFT, DANGER, DANGER_SOFT, FONT_BOLD, FONT_EXTRABOLD, FONT_MEDIUM,
    FONT_SEMIBOLD, INFO, INFO_SOFT, INK, INK_SOFT, LINE, LINE_DARK, MUTED, MUTED_LIGHT, NEUTRAL_SOFT,
    OVERLAY, PRIMARY, PRIMARY_SOFT, PRIMARY_TINT, SUCCESS, SUCCESS_SOFT, SURFACE, SURFACE_ALT,
    TRANSPARENT, WHITE, reminder_meta, with_alpha,
)
from .widgets import (
    AppButton, AppInput, Avatar, Badge, Card, Chip, DayCell, Icon, IconBadge, IconButton, PillButton,
    PickerField, SearchField, Txt, TouchCard, WrapLabel, form_field, hbox, show_toast, vbox,
)


class AppModal(ModalView):
    """Centered, rounded modal card over a dimmed background."""

    def __init__(self, card, width_ratio=0.9, max_width=420, **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        kwargs.setdefault("background_color", [0, 0, 0, 0])
        kwargs.setdefault("background", "")
        kwargs.setdefault("overlay_color", OVERLAY)
        kwargs.setdefault("auto_dismiss", True)
        super().__init__(**kwargs)
        self.card = card
        self.width_ratio = width_ratio
        self.max_width = max_width
        self.add_widget(card)
        self._bound = False

    def on_pre_open(self):
        self._apply_width()
        if not self._bound:
            self.card.bind(height=self._sync_height)
            Window.bind(size=self._on_window_resize)
            self._bound = True
        self._sync_height()
        Clock.schedule_once(lambda *_: self._sync_height(), 0)

    def _apply_width(self):
        self.width = min(Window.width * self.width_ratio, dp(self.max_width))

    def _on_window_resize(self, *_):
        if self._is_open:
            self._apply_width()
            Clock.schedule_once(lambda *_: self._sync_height(), 0)

    def _sync_height(self, *_):
        self.height = max(dp(60), min(self.card.height, Window.height * 0.92))

    def dismiss(self, *args, **kwargs):
        if self._bound:
            try:
                self.card.unbind(height=self._sync_height)
                Window.unbind(size=self._on_window_resize)
            except Exception:
                pass
            self._bound = False
        super().dismiss(*args, **kwargs)


def _modal_header(title, modal, subtitle=None):
    row = hbox(spacing=10)
    texts = vbox(spacing=2)
    texts.size_hint_x = 1
    texts.add_widget(Txt(text=title, font_name=FONT_EXTRABOLD, font_size=sp(17.5), color=INK, size_hint_y=None,
                         height=dp(24)))
    if subtitle:
        texts.add_widget(WrapLabel(text=subtitle, font_size=sp(12), color=MUTED))
    row.add_widget(texts)
    close = IconButton("close", size=34, icon_size=18, bg_color=PRIMARY_TINT, fg_color=INK_SOFT)
    close.bind(on_release=lambda *_: modal.dismiss())
    row.add_widget(close)
    return row


def _action_row(primary_text, on_primary, secondary_text="Cancel", on_secondary=None, danger=False, primary_icon=None):
    row = hbox(spacing=10)
    second = PillButton(text=secondary_text, icon_name=None, label_size=13, bg_color=SURFACE, fg_color=INK_SOFT,
                        border_color=LINE, fixed_height=44, size_hint_x=1)
    first = PillButton(text=primary_text, icon_name=primary_icon, label_size=13, bg_color=DANGER if danger else PRIMARY,
                       fg_color=WHITE, fixed_height=44, size_hint_x=1)
    second.bind(on_release=lambda *_: on_secondary() if on_secondary else None)
    first.bind(on_release=lambda *_: on_primary())
    row.add_widget(second)
    row.add_widget(first)
    return row


def _option_row(title, on_release, icon_name=None, subtitle=None, fg_color=None, bg_color=None, trailing="chevron_right"):
    fg = fg_color if fg_color is not None else PRIMARY
    bg = bg_color if bg_color is not None else PRIMARY_SOFT
    row = TouchCard(padding=[dp(11), dp(9), dp(10), dp(9)], spacing=0, radius=14, shadow=False,
                    bg_color=SURFACE_ALT, border_color=LINE)
    content = hbox(spacing=10)
    if icon_name:
        content.add_widget(IconBadge(icon_name, diameter=34, icon_size=18, radius=11, bg_color=bg, fg_color=fg))
    texts = vbox(spacing=1)
    texts.size_hint_x = 1
    texts.add_widget(Txt(text=title, font_name=FONT_SEMIBOLD, font_size=sp(13.5), color=INK, size_hint_y=None,
                         height=dp(21)))
    if subtitle:
        texts.add_widget(WrapLabel(text=subtitle, font_size=sp(11.5), color=MUTED))
    content.add_widget(texts)
    if trailing:
        content.add_widget(Icon(text=icon(trailing), font_size=sp(20), color=MUTED_LIGHT, size_hint=(None, None),
                                size=(dp(20), dp(20))))
    row.add_widget(content)
    row.bind(on_release=on_release)
    return row


def confirm_dialog(title, message, confirm_text="Confirm", cancel_text="Cancel", danger=False,
                   icon_name="help_outline", on_confirm=None, on_cancel=None):
    card = Card(padding=dp(20), spacing=dp(12), radius=22)
    modal = AppModal(card, width_ratio=0.88, max_width=400)

    top = hbox(spacing=12)
    top.add_widget(IconBadge(icon_name, diameter=44, icon_size=22, radius=14, bg_color=DANGER_SOFT if danger else PRIMARY_SOFT,
                             fg_color=DANGER if danger else PRIMARY))
    title_lbl = WrapLabel(text=title, font_name=FONT_EXTRABOLD, font_size=sp(17), color=INK)
    title_lbl.size_hint_x = 1
    top.add_widget(title_lbl)
    card.add_widget(top)
    card.add_widget(WrapLabel(text=message, font_size=sp(13), color=MUTED))

    def cancel(*_):
        modal.dismiss(animation=False)
        if on_cancel:
            on_cancel()

    def confirm(*_):
        modal.dismiss(animation=False)
        if on_confirm:
            on_confirm()

    card.add_widget(_action_row(confirm_text, confirm, cancel_text, cancel, danger=danger))
    modal.open()
    return modal


def welcome_dialog(on_save):
    """First-launch prompt asking for the user's name. Calls on_save(name) once a name is entered."""
    card = Card(padding=dp(22), spacing=dp(13), radius=24)
    modal = AppModal(card, width_ratio=0.9, max_width=400, auto_dismiss=False)

    card.add_widget(IconBadge("church", diameter=52, icon_size=26, radius=16, bg_color=PRIMARY_SOFT, fg_color=PRIMARY))
    card.add_widget(WrapLabel(text="Welcome to Shepherd's Desk", font_name=FONT_EXTRABOLD, font_size=sp(19), color=INK))
    card.add_widget(WrapLabel(
        text="Your reminders, members, visits, and giving stay private on this device. First, what should we call you?",
        font_size=sp(13), color=MUTED,
    ))
    name_input = AppInput(hint_text="e.g. Pastor John")
    card.add_widget(form_field("Your name", name_input, helper="Used in your daily greeting. You can change it later in Settings."))

    def submit(*_):
        name = " ".join(name_input.text.split())
        if not name:
            show_toast("Please enter your name to continue.")
            return
        modal.dismiss(animation=False)
        on_save(name)

    name_input.bind(on_text_validate=submit)
    button = PillButton(text="Get started", icon_name="arrow_forward", label_size=13.5, fixed_height=46)
    button.bind(on_release=submit)
    card.add_widget(button)
    modal.open()
    Clock.schedule_once(lambda *_: setattr(name_input, "focus", True), 0.35)
    return modal


class DateTimeModal(AppModal):
    def __init__(self, initial=None, include_time=True, allow_clear=False, title=None, on_apply=None, **kwargs):
        self.include_time = include_time
        self.allow_clear = allow_clear
        self.on_apply = on_apply
        now = now_local()
        if isinstance(initial, datetime):
            start = initial
        elif isinstance(initial, date):
            start = datetime.combine(initial, time(9, 0))
        elif initial:
            start = parse_dt(initial)
        else:
            start = now
        self.sel_date = start.date()
        self.sel_hour12 = start.hour % 12 or 12
        self.sel_minute = start.minute
        self.sel_period = "AM" if start.hour < 12 else "PM"
        self.view_year = self.sel_date.year
        self.view_month = self.sel_date.month
        self._today = now.date()

        card = Card(padding=dp(18), spacing=dp(10), radius=22)
        self._header_title = title or ("Choose date & time" if include_time else "Choose date")
        header = _modal_header(self._header_title, self, subtitle=None)
        card.add_widget(header)

        month_row = hbox(spacing=8)
        prev_btn = IconButton("chevron_left", size=36, icon_size=22, bg_color=PRIMARY_TINT, fg_color=PRIMARY)
        next_btn = IconButton("chevron_right", size=36, icon_size=22, bg_color=PRIMARY_TINT, fg_color=PRIMARY)
        self.month_label = Txt(text="", font_name=FONT_BOLD, font_size=sp(14.5), color=INK, size_hint_y=None, height=dp(22),
                               halign="center", valign="middle")
        self.month_label.size_hint_x = 1
        self.month_label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], val[1])))
        month_row.add_widget(prev_btn)
        month_row.add_widget(self.month_label)
        month_row.add_widget(next_btn)
        prev_btn.bind(on_release=lambda *_: self._shift_month(-1))
        next_btn.bind(on_release=lambda *_: self._shift_month(1))
        card.add_widget(month_row)

        week_row = hbox(spacing=2)
        for label in ("M", "T", "W", "T", "F", "S", "S"):
            lbl = Txt(text=label, font_name=FONT_SEMIBOLD, font_size=sp(11), color=MUTED_LIGHT, size_hint_y=None,
                      height=dp(18), size_hint_x=1, halign="center", valign="middle")
            lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], dp(18))))
            week_row.add_widget(lbl)
        card.add_widget(week_row)

        self.days_grid = GridLayout(cols=7, rows=6, spacing=dp(2), size_hint_y=None, height=dp(6 * 36))
        card.add_widget(self.days_grid)

        quick = hbox(spacing=8)
        today_btn = PillButton(text="Today", icon_name=None, label_size=12, bg_color=PRIMARY_SOFT, fg_color=PRIMARY,
                               fixed_height=32, radius=16, size_hint=(None, None))
        today_btn.width = dp(82)
        today_btn.bind(on_release=lambda *_: self._goto_today())
        quick.add_widget(today_btn)
        quick.add_widget(WrapLabel(text="", size_hint_x=1))
        if allow_clear:
            clear_btn = PillButton(text="Clear", icon_name=None, label_size=12, bg_color=NEUTRAL_SOFT, fg_color=INK_SOFT,
                                   fixed_height=32, radius=16, size_hint=(None, None))
            clear_btn.width = dp(76)
            clear_btn.bind(on_release=lambda *_: self._clear())
            quick.add_widget(clear_btn)
        card.add_widget(quick)

        self._time_labels = {}
        if include_time:
            caption = Txt(text="TIME", font_name=FONT_SEMIBOLD, font_size=sp(10.5), color=MUTED, size_hint_y=None, height=dp(14))
            card.add_widget(caption)
            time_row = hbox(spacing=8)
            time_row.add_widget(self._stepper("Hour", "hour", lambda: self._step_hour(-1), lambda: self._step_hour(1)))
            time_row.add_widget(self._stepper("Minute", "minute", lambda: self._step_minute(-5), lambda: self._step_minute(5)))
            time_row.add_widget(self._stepper("Period", "period", lambda: self._toggle_period(), lambda: self._toggle_period()))
            card.add_widget(time_row)
            self._sync_time()

        def cancel(*_):
            modal.dismiss()

        def apply(*_):
            modal.dismiss(animation=False)
            if self.on_apply:
                if self.include_time:
                    hour24 = (self.sel_hour12 % 12) + (12 if self.sel_period == "PM" else 0)
                    self.on_apply(datetime.combine(self.sel_date, time(hour24, self.sel_minute)))
                else:
                    self.on_apply(self.sel_date)

        card.add_widget(_action_row("Set", apply, "Cancel", cancel, primary_icon="check"))

        modal = self
        super().__init__(card, width_ratio=0.93, max_width=390)
        self._build_days()

    def _stepper(self, caption, key, on_minus, on_plus):
        wrap = vbox(spacing=3)
        wrap.size_hint_x = 1
        cap = Txt(text=caption, font_name=FONT_MEDIUM, font_size=sp(10.5), color=MUTED, size_hint_y=None, height=dp(14),
                  halign="center", valign="middle")
        wrap.add_widget(cap)
        box = Card(orientation="horizontal", bg_color=SURFACE_ALT, border_color=LINE, shadow=False, radius=12,
                   padding=[dp(3), dp(2), dp(3), dp(2)], spacing=dp(2), auto_height=False, fixed_height=dp(36))
        minus = IconButton("remove", size=28, icon_size=17, bg_color=TRANSPARENT, fg_color=PRIMARY)
        plus = IconButton("add", size=28, icon_size=17, bg_color=TRANSPARENT, fg_color=PRIMARY)
        # Recolor the glyph because IconButtons draw their glyph with fg_color.
        self._recolor_icon_button(minus, PRIMARY)
        self._recolor_icon_button(plus, PRIMARY)
        value = Txt(text="", font_name=FONT_BOLD, font_size=sp(13.5), color=INK, size_hint_x=1, size_hint_y=1,
                    halign="center", valign="middle", text_size=(dp(20), dp(30)))
        value.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], val[1])))
        self._time_labels[key] = value
        minus.bind(on_release=lambda *_: on_minus())
        plus.bind(on_release=lambda *_: on_plus())
        box.add_widget(minus)
        box.add_widget(value)
        box.add_widget(plus)
        wrap.add_widget(box)
        return wrap

    @staticmethod
    def _recolor_icon_button(button, color):
        button.fg_color = color
        button.color = color

    def _sync_time(self):
        if not self.include_time:
            return
        self._time_labels["hour"].text = "%02d" % self.sel_hour12
        self._time_labels["minute"].text = "%02d" % self.sel_minute
        self._time_labels["period"].text = self.sel_period

    def _step_hour(self, delta):
        self.sel_hour12 = ((self.sel_hour12 - 1 + delta) % 12) + 1
        self._sync_time()

    def _step_minute(self, delta):
        self.sel_minute = (self.sel_minute + delta) % 60
        self._sync_time()

    def _toggle_period(self):
        self.sel_period = "PM" if self.sel_period == "AM" else "AM"
        self._sync_time()

    def _shift_month(self, delta):
        index = self.view_year * 12 + (self.view_month - 1) + delta
        self.view_year, self.view_month = divmod(index, 12)
        self.view_month += 1
        self._build_days()

    def _goto_today(self):
        self.sel_date = self._today
        self.view_year, self.view_month = self._today.year, self._today.month
        self._build_days()

    def _clear(self):
        self.dismiss(animation=False)
        if self.on_apply:
            self.on_apply(None)

    def _pick_day(self, day):
        self.sel_date = date(self.view_year, self.view_month, day)
        self._build_days()

    def _build_days(self):
        self.month_label.text = "%s %d" % (calendar.month_name[self.view_month], self.view_year)
        self.days_grid.clear_widgets()
        cal = calendar.Calendar(firstweekday=0)
        weeks = cal.monthdayscalendar(self.view_year, self.view_month)
        while len(weeks) < 6:
            weeks.append([0] * 7)
        for week in weeks[:6]:
            for day in week:
                if day == 0:
                    cell = DayCell(day_text="", muted=True, disabled=True)
                else:
                    current = date(self.view_year, self.view_month, day)
                    cell = DayCell(day_text=str(day), selected=(current == self.sel_date), is_today=(current == self._today))
                    cell.bind(on_release=partial(self._on_day_release, day))
                self.days_grid.add_widget(cell)

    def _on_day_release(self, day, *_):
        self._pick_day(day)


def date_time_dialog(initial=None, include_time=True, allow_clear=False, title=None, on_apply=None):
    modal = DateTimeModal(initial=initial, include_time=include_time, allow_clear=allow_clear, title=title, on_apply=on_apply)
    modal.open()
    return modal


def snooze_dialog(reminder, on_snooze):
    """on_snooze receives a target datetime."""
    card = Card(padding=dp(18), spacing=dp(10), radius=22)
    modal = AppModal(card, width_ratio=0.92, max_width=410)
    card.add_widget(_modal_header("Snooze reminder", modal, subtitle=reminder.get("title", "")))

    now = now_local()

    def choose(moment):
        modal.dismiss(animation=False)
        on_snooze(moment)

    presets = [
        ("10 minutes", "A short pause", "10 min", "schedule", INFO, INFO_SOFT),
        ("30 minutes", "Back to it shortly", "30 min", "snooze", PRIMARY, PRIMARY_SOFT),
        ("1 hour", "Give yourself an hour", "1 hour", "schedule", PRIMARY, PRIMARY_SOFT),
        ("3 hours", "Later today", "3 hours", "schedule", PRIMARY, PRIMARY_SOFT),
        ("Tomorrow morning", "8:00 AM", "tomorrow", "wb_sunny", ACCENT_DARK, ACCENT_SOFT),
    ]
    for title, subtitle, key, icon_name, fg, bg in presets:
        if key == "tomorrow":
            target = datetime.combine(now.date() + timedelta(days=1), time(8, 0))
        elif key == "10 min":
            target = now + timedelta(minutes=10)
        elif key == "30 min":
            target = now + timedelta(minutes=30)
        elif key == "1 hour":
            target = now + timedelta(hours=1)
        else:
            target = now + timedelta(hours=3)
        card.add_widget(_option_row(title, partial(lambda *_, t=target: choose(t)), icon_name=icon_name,
                                    subtitle=subtitle, fg_color=fg, bg_color=bg))
    card.add_widget(_option_row("Pick a custom time", lambda *_: choose(None), icon_name="edit_calendar",
                                subtitle="Choose any date and time", fg_color=INK_SOFT, bg_color=NEUTRAL_SOFT,
                                trailing="chevron_right"))
    modal.open()
    return modal


class MemberPickerModal(AppModal):
    def __init__(self, members, on_select, title="Select member", allow_none=False, none_label="General / Anonymous",
                 selected_id=None, **kwargs):
        self._members = list(members)
        self._on_select = on_select
        self._allow_none = allow_none
        self._none_label = none_label
        self._selected_id = selected_id

        height = min(Window.height * 0.82, dp(580))
        card = Card(padding=dp(16), spacing=dp(10), radius=22, auto_height=False, fixed_height=height)
        modal = self
        card.add_widget(_modal_header(title, modal, subtitle="%d people in your database" % len(self._members)))
        self.search = SearchField(hint_text="Search by name or phone")
        self.search.input.bind(text=lambda inst, value: self._rebuild(value))
        card.add_widget(self.search)
        scroll = ScrollView(bar_width=0, do_scroll_x=False, size_hint_y=1)
        self.list_box = vbox(spacing=7, padding=[0, 0, 0, 2])
        self.list_box.size_hint_y = None
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        scroll.add_widget(self.list_box)
        scroll.bind(width=lambda inst, value: setattr(self.list_box, "width", value))
        card.add_widget(scroll)
        super().__init__(card, width_ratio=0.93, max_width=420)
        self._rebuild("")

    def _pick(self, member, *_):
        self.dismiss(animation=False)
        if self._on_select:
            self._on_select(member)

    def _rebuild(self, query):
        self.list_box.clear_widgets()
        needle = (query or "").strip().lower()
        if self._allow_none and not needle:
            self.list_box.add_widget(_option_row(self._none_label, partial(self._pick, None), icon_name="group",
                                                 subtitle="No member linked", fg_color=INK_SOFT, bg_color=NEUTRAL_SOFT,
                                                 trailing="check_circle" if self._selected_id is None else None))
        count = 0
        for member in self._members:
            hay = ((member.get("full_name") or "") + " " + (member.get("phone") or "")).lower()
            if needle and needle not in hay:
                continue
            count += 1
            selected = self._selected_id == member.get("id")
            row = TouchCard(padding=[dp(9), dp(8), dp(10), dp(8)], spacing=0, radius=14, shadow=False,
                            bg_color=PRIMARY_SOFT if selected else SURFACE_ALT, border_color=PRIMARY if selected else LINE)
            content = hbox(spacing=9)
            content.add_widget(Avatar(member.get("full_name", ""), 34))
            texts = vbox(spacing=1)
            texts.size_hint_x = 1
            texts.add_widget(Txt(text=member.get("full_name", ""), font_name=FONT_SEMIBOLD, font_size=sp(13), color=INK,
                                 size_hint_y=None, height=dp(20), shorten=True, shorten_from="right"))
            meta = member.get("status", "Member")
            if member.get("care_reason"):
                meta = "%s · %s" % (meta, member["care_reason"])
            texts.add_widget(Txt(text=meta, font_size=sp(11), color=MUTED, size_hint_y=None, height=dp(16), shorten=True,
                                 shorten_from="right"))
            content.add_widget(texts)
            if selected:
                content.add_widget(IconBadge("check_circle", diameter=26, icon_size=16, radius=13, bg_color=TRANSPARENT, fg_color=PRIMARY))
            row.add_widget(content)
            row.bind(on_release=partial(self._pick, member))
            self.list_box.add_widget(row)
        if count == 0 and not (self._allow_none and not needle):
            empty = vbox(spacing=6, padding=[10, 24, 10, 24])
            empty.add_widget(IconBadge("search_off", diameter=44, icon_size=22, radius=22, bg_color=NEUTRAL_SOFT, fg_color=MUTED))
            empty.add_widget(Txt(text="No member found" if needle else "No members yet", font_name=FONT_SEMIBOLD, font_size=sp(13.5),
                                 color=INK_SOFT, size_hint_y=None, height=dp(22), halign="center"))
            empty.add_widget(WrapLabel(text="Try another name, or add the person from the Members tab.", font_size=sp(12), color=MUTED,
                                       halign="center"))
            self.list_box.add_widget(empty)


def member_picker_dialog(members, on_select, **kwargs):
    modal = MemberPickerModal(members, on_select, **kwargs)
    modal.open()
    return modal


def reminder_due_dialog(reminder, on_done, on_snooze):
    card = Card(padding=dp(20), spacing=dp(12), radius=22)
    modal = AppModal(card, width_ratio=0.9, max_width=410)
    meta = reminder_meta(reminder.get("category", "Other"))
    top = hbox(spacing=12)
    top.add_widget(IconBadge(meta["icon"], diameter=46, icon_size=23, radius=15, bg_color=meta["bg"], fg_color=meta["fg"]))
    texts = vbox(spacing=2)
    texts.size_hint_x = 1
    texts.add_widget(Txt(text="REMINDER", font_name=FONT_BOLD, font_size=sp(10), color=ACCENT_DARK, size_hint_y=None, height=dp(14)))
    texts.add_widget(WrapLabel(text=reminder.get("title", "Reminder"), font_name=FONT_EXTRABOLD, font_size=sp(18), color=INK))
    top.add_widget(texts)
    card.add_widget(top)
    meta_row = hbox(spacing=6)
    meta_row.add_widget(Icon(text=icon("schedule"), font_size=sp(16), color=MUTED, size_hint=(None, None), size=(dp(17), dp(17))))
    meta_row.add_widget(Txt(text=human_datetime(reminder.get("due_at"), year=True), font_size=sp(12), color=MUTED, font_name=FONT_MEDIUM,
                            size_hint_y=None, height=dp(19)))
    card.add_widget(meta_row)
    notes = (reminder.get("notes") or "").strip()
    if notes:
        note_card = Card(bg_color=SURFACE_ALT, border_color=LINE, shadow=False, radius=12, padding=[dp(12), dp(10), dp(12), dp(10)], spacing=0)
        note_card.add_widget(WrapLabel(text=notes, font_size=sp(12.5), color=INK_SOFT))
        card.add_widget(note_card)
    if reminder.get("member_name"):
        who = hbox(spacing=6)
        who.add_widget(Icon(text=icon("person"), font_size=sp(16), color=MUTED, size_hint=(None, None), size=(dp(17), dp(17))))
        who.add_widget(Txt(text=reminder["member_name"], font_size=sp(12), color=INK_SOFT, font_name=FONT_MEDIUM,
                           size_hint_y=None, height=dp(19)))
        card.add_widget(who)

    def done(*_):
        modal.dismiss(animation=False)
        if on_done:
            on_done()

    def snooze(*_):
        modal.dismiss(animation=False)
        if on_snooze:
            on_snooze()

    btn_row = hbox(spacing=10)
    snooze_btn = PillButton(text="Snooze", icon_name="snooze", label_size=13, bg_color=PRIMARY_SOFT, fg_color=PRIMARY,
                            fixed_height=46, size_hint_x=1)
    done_btn = PillButton(text="Mark done", icon_name="check", label_size=13, bg_color=PRIMARY, fg_color=WHITE,
                          fixed_height=46, size_hint_x=1)
    snooze_btn.bind(on_release=snooze)
    done_btn.bind(on_release=done)
    btn_row.add_widget(snooze_btn)
    btn_row.add_widget(done_btn)
    card.add_widget(btn_row)
    modal.open()
    return modal
