"""Today dashboard: greeting, quick actions, reminders, care corner, and activity."""

from kivy.metrics import dp, sp

from ..dialogs import snooze_dialog
from ..models import (
    first_name, fmt_date_long, greeting, human_datetime, now_local, relative_moment,
)
from ..theme import (
    ACCENT, ACCENT_DARK, ACCENT_SOFT, DANGER, DANGER_DARK, DANGER_SOFT, FONT_BOLD, FONT_EXTRABOLD,
    FONT_MEDIUM, FONT_SEMIBOLD, GOLD, INFO, INFO_SOFT, INK, INK_SOFT, LINE, MUTED, MUTED_LIGHT, NEUTRAL_SOFT,
    PRIMARY, PRIMARY_DARK, PRIMARY_SOFT, PURPLE, PURPLE_SOFT, SUCCESS, SUCCESS_SOFT, SURFACE,
    SURFACE_ALT, TRANSPARENT, WHITE, avatar_colors, care_meta, reminder_meta, with_alpha,
)
from ..widgets import (
    Avatar, Badge, Card, Divider, HeroCard, Icon, IconBadge, PillButton, Txt, TouchCard, WrapLabel,
    banner, empty_state, flexible, hbox, one_line, section_header, vbox,
)
from .base import BaseScreen, root_scroll


def _quick_action(icon_name, label, on_release, icon_color, icon_bg):
    card = TouchCard(padding=[dp(4), dp(10), dp(4), dp(9)], radius=16, spacing=dp(5), shadow=True)
    card.size_hint_x = 1
    badge = IconBadge(icon_name, diameter=42, icon_size=21, radius=14, bg_color=icon_bg, fg_color=icon_color)
    badge.pos_hint = {"center_x": 0.5}
    card.add_widget(badge)
    lbl = Txt(text=label, font_name=FONT_SEMIBOLD, font_size=sp(10.8), color=INK_SOFT, size_hint_y=None, height=dp(16),
              size_hint_x=1, halign="center", valign="middle")
    lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], dp(16))))
    card.add_widget(lbl)
    card.bind(on_release=on_release)
    return card


def _stat_column(value, label, accent=None):
    col = vbox(spacing=1)
    col.size_hint_x = 1
    col.add_widget(Txt(text=str(value), font_name=FONT_EXTRABOLD, font_size=sp(22), color=accent or WHITE,
                       size_hint_y=None, height=dp(29), halign="center", valign="middle"))
    lbl = Txt(text=label, font_name=FONT_MEDIUM, font_size=sp(10.5), color=with_alpha(WHITE, 0.66), size_hint_y=None,
              height=dp(15), size_hint_x=1, halign="center", valign="middle")
    lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], dp(15))))
    col.add_widget(lbl)
    return col


def _hero_divider():
    from kivy.uix.widget import Widget
    from kivy.graphics import Color, RoundedRectangle
    w = Widget(size_hint=(None, None), size=(dp(1), dp(34)), pos_hint={"center_y": 0.5})
    with w.canvas.before:
        Color(1, 1, 1, 0.14)
        rect = RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(0.5)])
    w.bind(pos=lambda inst, val: setattr(rect, "pos", val), size=lambda inst, val: setattr(rect, "size", val))
    return w


class DashboardScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.scroll, self.content = root_scroll(padding=[dp(18), dp(10), dp(18), dp(28)], spacing=dp(14))
        self.add_widget(self.scroll)

    def refresh(self):
        if not self.app or not self.db:
            return
        self.content.clear_widgets()
        now = now_local()
        settings = self.settings
        counts = self.db.dashboard_counts()
        self.content.add_widget(self._hero(now, settings, counts))

        info = self.scheduler.permission_info()
        if info.get("android") and not info.get("notifications"):
            self.content.add_widget(banner(
                "notifications_off", "Phone notifications are off. Turn them on so reminders can reach you.",
                DANGER_DARK, DANGER_SOFT, action_text="Open", on_action=self.scheduler.open_notification_settings,
            ))

        self.content.add_widget(self._quick_actions())
        self._schedule_section(now)
        self._care_section(counts)
        self._activity_section()

    def _hero(self, now, settings, counts):
        hero = HeroCard()
        name = (settings.get("pastor_name") or "Pastor").strip() or "Pastor"
        church = (settings.get("church_name") or "").strip()

        top = hbox(spacing=8)
        date_lbl = Txt(text=fmt_date_long(now.date()).upper(), font_name=FONT_BOLD, font_size=sp(10.2),
                       color=with_alpha(WHITE, 0.70), size_hint_y=None, height=dp(18), pos_hint={"center_y": 0.5})
        top.add_widget(date_lbl)
        avatar = Avatar(name, 36)
        avatar.bg_color = with_alpha(WHITE, 0.14)
        avatar.fg_color = GOLD
        avatar.font_size = 12
        top.add_widget(avatar)
        hero.add_widget(top)

        hero.add_widget(WrapLabel(text="%s, %s" % (greeting(now), name), font_name=FONT_EXTRABOLD, font_size=sp(23),
                                  color=WHITE))
        subtitle = "Here is the care and work waiting for you today."
        if church:
            subtitle = "%s · %s" % (church, subtitle)
        hero.add_widget(WrapLabel(text=subtitle, font_size=sp(12.3), color=with_alpha(WHITE, 0.76)))

        stats = hbox(spacing=8)
        stats.add_widget(_stat_column(counts["tasks_today"], "Due today"))
        stats.add_widget(_hero_divider())
        stats.add_widget(_stat_column(counts["tasks_overdue"], "Overdue", accent=GOLD if counts["tasks_overdue"] else WHITE))
        stats.add_widget(_hero_divider())
        stats.add_widget(_stat_column(counts["members"], "In your care"))
        hero.add_widget(stats)
        return hero

    def _quick_actions(self):
        app = self.app
        row = hbox(spacing=8)
        row.add_widget(_quick_action("person_add", "Add member", lambda *_: app.open_member_form(),
                                     PRIMARY, PRIMARY_SOFT))
        row.add_widget(_quick_action("room", "Log visit", lambda *_: app.log_care_for(kind="Visitation"),
                                     ACCENT_DARK, ACCENT_SOFT))
        row.add_widget(_quick_action("payments", "Add giving", lambda *_: app.open_tithe_form(),
                                     INFO, INFO_SOFT))
        row.add_widget(_quick_action("notifications_active", "New reminder", lambda *_: app.open_reminder_form(),
                                     PURPLE, PURPLE_SOFT))
        return row

    def _schedule_section(self, now):
        app = self.app
        self.content.add_widget(section_header("Today's work", action_text="All reminders",
                                               on_action=lambda: app.show_tab("reminders")))
        active = self.db.list_active_reminders()
        today = now.date()
        focus = [r for r in active if r["due_dt"].date() <= today]
        if focus:
            for reminder in focus[:3]:
                self.content.add_widget(self._task_card(reminder))
            remaining = len(active) - min(3, len(focus))
            if remaining > 0:
                upcoming = [r for r in active if r["due_dt"].date() > today]
                next_text = ""
                if upcoming:
                    next_text = " · Next: %s" % human_datetime(upcoming[0]["due_at"])
                note = Txt(text="%d more reminder%s in your list%s" % (remaining, "" if remaining == 1 else "s", next_text),
                           font_size=sp(11.5), color=MUTED, font_name=FONT_MEDIUM, size_hint_y=None, height=dp(18))
                self.content.add_widget(note)
            return
        upcoming = active[0] if active else None
        if upcoming and upcoming["due_dt"] > now:
            message = "Next up: %s. %s." % (human_datetime(upcoming["due_at"]), upcoming["title"])
        else:
            message = "No reminders are waiting. Add one when something needs a gentle nudge."
        self.content.add_widget(empty_state(
            "task_alt", "Nothing due today", message, button_text="New reminder",
            on_button=lambda *_: app.open_reminder_form(), compact=True,
        ))

    def _task_card(self, reminder):
        app = self.app
        meta = reminder_meta(reminder.get("category", "Other"))
        overdue = reminder.get("due_state") == "overdue"
        card = TouchCard(padding=[dp(12), dp(11), dp(10), dp(10)], radius=16, spacing=dp(8))
        main = hbox(spacing=10)
        main.add_widget(IconBadge(meta["icon"], diameter=40, icon_size=20, radius=13, bg_color=meta["bg"], fg_color=meta["fg"]))
        texts = vbox(spacing=2)
        texts.size_hint_x = 1
        texts.add_widget(WrapLabel(text=reminder["title"], font_name=FONT_SEMIBOLD, font_size=sp(13.5), color=INK))
        when = human_datetime(reminder["due_at"])
        meta_bits = [when, reminder.get("category") or "Reminder"]
        if reminder.get("member_name"):
            meta_bits.append(first_name(reminder["member_name"]))
        if overdue:
            meta_bits.append("overdue")
        texts.add_widget(one_line(" · ".join(meta_bits), font_size=11.3, color=DANGER if overdue else MUTED,
                                  font_name=FONT_MEDIUM, height=17))
        main.add_widget(texts)
        card.add_widget(main)

        actions = hbox(spacing=6)
        actions.add_widget(flexible())
        snooze_btn = PillButton(text="Snooze", icon_name="snooze", label_size=11.3, bg_color=INFO_SOFT, fg_color=INFO,
                                fixed_height=32, radius=16, size_hint=(None, None))
        snooze_btn.width = dp(94)
        snooze_btn.bind(on_release=lambda *_: app.snooze_reminder(reminder))
        done_btn = PillButton(text="Done", icon_name="check", label_size=11.3, bg_color=SUCCESS_SOFT, fg_color=SUCCESS,
                              fixed_height=32, radius=16, size_hint=(None, None))
        done_btn.width = dp(76)
        done_btn.bind(on_release=lambda *_: app.complete_reminder(reminder["id"]))
        actions.add_widget(snooze_btn)
        actions.add_widget(done_btn)
        card.add_widget(actions)
        card.bind(on_release=lambda *_: app.open_reminder_form(reminder_id=reminder["id"]))
        return card

    def _care_section(self, counts):
        app = self.app
        self.content.add_widget(section_header("Care corner", action_text="All members",
                                               on_action=lambda: app.show_tab("members")))
        needy = self.db.needs_attention(limit=3)
        if needy:
            for member in needy:
                self.content.add_widget(self._care_card(member))
        elif counts["members"] == 0:
            self.content.add_widget(empty_state(
                "group_add", "Start with your church family",
                "Add your first member. Then track visits, check-ups, giving, and attendance right from your phone.",
                button_text="Add first member", on_button=lambda *_: app.open_member_form(),
            ))
        else:
            self.content.add_widget(banner(
                "verified", "Care is up to date. Every member has recent follow-up.", SUCCESS, SUCCESS_SOFT,
            ))

    def _care_card(self, member):
        app = self.app
        card = TouchCard(padding=[dp(11), dp(10), dp(10), dp(10)], radius=16, spacing=0)
        row = hbox(spacing=10)
        row.add_widget(Avatar(member["full_name"], 42))
        texts = vbox(spacing=1)
        texts.size_hint_x = 1
        texts.add_widget(one_line(member["full_name"], font_size=13.5, color=INK, font_name=FONT_SEMIBOLD, height=20))
        texts.add_widget(WrapLabel(text=member["care_reason"], font_size=sp(11.3), color=DANGER_DARK, font_name=FONT_MEDIUM))
        row.add_widget(texts)
        kind = member.get("care_kind") or "Visitation"
        label = "Check-up" if kind == "Check-up" else "Log visit"
        btn = PillButton(text=label, icon_name=None, label_size=11.2, bg_color=DANGER_SOFT, fg_color=DANGER_DARK,
                         fixed_height=32, radius=16, size_hint=(None, None))
        btn.width = dp(84 if kind == "Check-up" else 86)
        btn.bind(on_release=lambda *_: app.log_care_for(member_id=member["id"], kind=kind))
        row.add_widget(btn)
        card.add_widget(row)
        card.bind(on_release=lambda *_: app.open_member(member["id"]))
        return card

    def _activity_section(self):
        events = self.db.recent_activity(limit=4)
        if not events:
            self.content.add_widget(section_header("Recent activity"))
            card = Card(padding=[dp(14), dp(12), dp(14), dp(12)], spacing=dp(6), radius=16, shadow=False)
            card.add_widget(WrapLabel(text="Your latest visits, giving, attendance, and new members will show up here.",
                                      font_size=sp(12), color=MUTED))
            self.content.add_widget(card)
            return
        self.content.add_widget(section_header("Recent activity"))
        card = Card(padding=[dp(13), dp(3), dp(13), dp(3)], spacing=0, radius=18)
        for index, event in enumerate(events):
            if index > 0:
                card.add_widget(Divider())
            card.add_widget(self._activity_row(event))
        self.content.add_widget(card)

    def _activity_row(self, event):
        kind = event["kind"]
        if kind == "care":
            meta = care_meta(event.get("ref"))
            icon_name, fg, bg = meta["icon"], meta["fg"], meta["bg"]
        elif kind == "giving":
            icon_name, fg, bg = "payments", ACCENT_DARK, ACCENT_SOFT
        elif kind == "attendance":
            icon_name, fg, bg = "fact_check", INFO, INFO_SOFT
        else:
            icon_name, fg, bg = "person_add", PRIMARY, PRIMARY_SOFT
        row = hbox(spacing=10, padding=[0, dp(10), 0, dp(10)])
        row.add_widget(IconBadge(icon_name, diameter=34, icon_size=17, radius=11, bg_color=bg, fg_color=fg))
        texts = vbox(spacing=1)
        texts.size_hint_x = 1
        texts.add_widget(one_line(event["title"], font_size=12.5, color=INK, font_name=FONT_SEMIBOLD, height=19))
        subtitle = event.get("subtitle") or ""
        if kind == "giving" and event.get("amount") is not None:
            subtitle = "%s · %s" % (subtitle, self.money(event["amount"]))
        texts.add_widget(one_line(subtitle, font_size=11.2, color=MUTED, font_name=FONT_MEDIUM, height=16))
        row.add_widget(texts)
        when = Txt(text=relative_moment(event["at"]), font_size=sp(10.5), color=MUTED_LIGHT, font_name=FONT_MEDIUM,
                   size_hint_y=None, height=dp(16), pos_hint={"center_y": 0.5})
        row.add_widget(when)
        return row
