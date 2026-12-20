"""Settings: pastor details, notification status, data controls, and about."""

import os

from kivy.metrics import dp, sp
from kivy.uix.image import Image as KvImage

from ..dialogs import confirm_dialog
from ..theme import (
    ACCENT_DARK, ACCENT_SOFT, ASSET_DIR, DANGER, DANGER_DARK, DANGER_SOFT, FONT_BOLD, FONT_EXTRABOLD,
    FONT_MEDIUM, FONT_SEMIBOLD, INFO, INFO_SOFT, INK, INK_SOFT, LINE, MUTED, MUTED_LIGHT, NEUTRAL_SOFT,
    PRIMARY, PRIMARY_SOFT, PRIMARY_TINT, SUCCESS, SUCCESS_SOFT, SURFACE, SURFACE_ALT, TRANSPARENT,
    WHITE, current_theme, with_alpha,
)
from ..widgets import (
    AppInput, Badge, Card, IconBadge, PillButton, Txt, WrapLabel, banner, form_field, hbox, section_header,
    show_toast, vbox,
)
from .base import BaseScreen, make_chip_row, root_scroll, tab_header


class SettingsScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.scroll, self.content = root_scroll(padding=[dp(18), dp(10), dp(18), dp(28)], spacing=dp(14))
        self.add_widget(self.scroll)

        self.content.add_widget(tab_header("Settings", "Make Shepherd's Desk fit your ministry."))
        self.content.add_widget(section_header("Pastor's details"))
        profile = Card(padding=dp(14), spacing=dp(11), radius=18)
        self.name_input = AppInput(hint_text="e.g. Pastor John")
        self.church_input = AppInput(hint_text="e.g. Grace Chapel")
        self.currency_input = AppInput(hint_text="$")
        profile.add_widget(form_field("Your name", self.name_input, helper="Used in your daily greeting."))
        profile.add_widget(form_field("Church name", self.church_input, helper="Optional. Shown on your dashboard."))
        profile.add_widget(form_field("Currency symbol", self.currency_input,
                                      helper="Used for giving records, for example $, £, or KSh."))
        save_btn = PillButton(text="Save details", icon_name="check", label_size=13.5, fixed_height=44)
        save_btn.bind(on_release=self._save_profile)
        profile.add_widget(save_btn)
        self.content.add_widget(profile)

        self.content.add_widget(section_header("Appearance"))
        look = Card(padding=dp(14), spacing=dp(11), radius=18)
        theme_row, self.theme_chips = make_chip_row(
            [("light", "Light"), ("dark", "Dark")], current_theme(), lambda mode: self.app.set_theme(mode),
        )
        look.add_widget(form_field("Theme", theme_row, helper="Dark mode is easier on the eyes at night."))
        self.content.add_widget(look)

        self.content.add_widget(section_header("Reminders & notifications"))
        self.notify_holder = vbox(spacing=0)
        self.content.add_widget(self.notify_holder)

        self.content.add_widget(section_header("Your data"))
        self.data_card = Card(padding=dp(14), spacing=dp(10), radius=18)
        self.content.add_widget(self.data_card)

        self.content.add_widget(section_header("About"))
        self.content.add_widget(self._about_card())

    def refresh(self):
        if not self.app or not self.db:
            return
        settings = self.settings
        if not self.name_input.focus:
            self.name_input.text = settings.get("pastor_name") or ""
        if not self.church_input.focus:
            self.church_input.text = settings.get("church_name") or ""
        if not self.currency_input.focus:
            self.currency_input.text = settings.get("currency") or "$"
        for mode, chip in self.theme_chips.items():
            chip.selected = (mode == current_theme())
        self._rebuild_notifications()
        self._rebuild_data_card()

    def _save_profile(self, *_):
        name = self.name_input.text.strip() or "Pastor"
        church = self.church_input.text.strip()
        currency = self.currency_input.text.strip() or "$"
        self.db.update_settings({"pastor_name": name, "church_name": church, "currency": currency})
        self.name_input.text = name
        self.currency_input.text = currency
        self.currency_input.focus = False
        show_toast("Details saved.")

    # Notifications ----------------------------------------------------------
    def _card_title(self, text):
        lbl = Txt(text=text, font_name=FONT_SEMIBOLD, font_size=sp(13), color=INK, size_hint_y=None, height=dp(20),
                  halign="left", valign="middle")
        lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], dp(20))))
        return lbl

    def _status_row(self, icon_name, title, value, ok):
        row = hbox(spacing=10, padding=[0, dp(3), 0, dp(3)])
        row.add_widget(IconBadge(icon_name, diameter=36, icon_size=18, radius=12, bg_color=PRIMARY_SOFT, fg_color=PRIMARY))
        lbl = Txt(text=title, font_name=FONT_SEMIBOLD, font_size=sp(13), color=INK, size_hint_y=None, height=dp(20),
                  size_hint_x=1, pos_hint={"center_y": 0.5})
        row.add_widget(lbl)
        row.add_widget(Badge(text=value, fg_color=SUCCESS if ok else DANGER, bg_color=SUCCESS_SOFT if ok else DANGER_SOFT,
                             font_size=10.8, height=26))
        return row

    def _rebuild_notifications(self):
        self.notify_holder.clear_widgets()
        info = self.scheduler.permission_info()
        card = Card(padding=dp(14), spacing=dp(9), radius=18)
        if info.get("android") and info.get("native"):
            notifications_on = bool(info.get("notifications"))
            exact_on = bool(info.get("exact"))
            card.add_widget(self._status_row("notifications", "Phone notifications", "On" if notifications_on else "Off",
                                             notifications_on))
            card.add_widget(WrapLabel(
                text="Reminders ring even when the app is closed. Use the notification buttons to snooze or mark a task done.",
                font_size=sp(11.4), color=MUTED,
            ))
            card.add_widget(self._status_row("schedule", "Exact reminder timing", "Exact" if exact_on else "Approximate",
                                             exact_on))
            if exact_on:
                exact_help = "Exact timing is on. Reminders ring at the time you choose, even when the phone is resting."
            else:
                exact_help = ("Exact timing is off. Android may delay reminders by a few minutes. "
                              "Tap Exact timing and allow it for reminders at the exact minute.")
            card.add_widget(WrapLabel(text=exact_help, font_size=sp(11.4), color=MUTED))
            buttons = hbox(spacing=8)
            b1 = PillButton(text="Notification settings", icon_name="notifications", label_size=11.6,
                            bg_color=PRIMARY_SOFT, fg_color=PRIMARY, fixed_height=40, radius=13, size_hint_x=1)
            b1.bind(on_release=lambda *_: self.scheduler.open_notification_settings())
            b2 = PillButton(text="Exact timing", icon_name="schedule", label_size=11.6, bg_color=PRIMARY_SOFT,
                            fg_color=PRIMARY, fixed_height=40, radius=13, size_hint_x=1)
            b2.bind(on_release=lambda *_: self.scheduler.open_exact_alarm_settings())
            buttons.add_widget(b1)
            buttons.add_widget(b2)
            card.add_widget(buttons)
        elif info.get("android"):
            card.add_widget(banner(
                "warning_amber", "Native reminders are not available in this build. In-app alerts still work while the app is open.",
                DANGER_DARK, DANGER_SOFT,
            ))
        else:
            row = hbox(spacing=10)
            row.add_widget(IconBadge("notifications_active", diameter=36, icon_size=18, radius=12, bg_color=PRIMARY_SOFT, fg_color=PRIMARY))
            texts = vbox(spacing=2)
            texts.size_hint_x = 1
            texts.add_widget(self._card_title("In-app reminders on this computer"))
            texts.add_widget(WrapLabel(
                text="While this app is open, a due reminder shows an alert with Snooze and Done. On Android it also rings when the app is closed.",
                font_size=sp(11.5), color=MUTED,
            ))
            row.add_widget(texts)
            card.add_widget(row)
        self.notify_holder.add_widget(card)

    # Data -------------------------------------------------------------------
    def _rebuild_data_card(self):
        self.data_card.clear_widgets()
        row = hbox(spacing=10)
        row.add_widget(IconBadge("shield", diameter=36, icon_size=18, radius=12, bg_color=PRIMARY_SOFT, fg_color=PRIMARY))
        texts = vbox(spacing=2)
        texts.size_hint_x = 1
        texts.add_widget(self._card_title("Private and on this phone"))
        texts.add_widget(WrapLabel(
            text="All church records stay in a private database on this device. The app works without internet.",
            font_size=sp(11.5), color=MUTED,
        ))
        row.add_widget(texts)
        self.data_card.add_widget(row)
        if self.db.is_empty():
            sample_btn = PillButton(text="Load sample data", icon_name="auto_awesome", label_size=13,
                                    bg_color=PRIMARY_SOFT, fg_color=PRIMARY, fixed_height=44)
            sample_btn.bind(on_release=lambda *_: self._confirm_sample())
            self.data_card.add_widget(sample_btn)
        erase_btn = PillButton(text="Erase all data", icon_name="delete_outline", label_size=13,
                               bg_color=DANGER_SOFT, fg_color=DANGER_DARK, fixed_height=44)
        erase_btn.bind(on_release=lambda *_: self._confirm_erase())
        self.data_card.add_widget(erase_btn)

    def _confirm_sample(self):
        confirm_dialog(
            "Load sample data?",
            "This adds eight example members with care logs, giving, attendance, and reminders. You can erase everything later from Settings.",
            "Load samples", icon_name="auto_awesome", on_confirm=self.app.load_sample_data,
        )

    def _confirm_erase(self):
        confirm_dialog(
            "Erase all data?",
            "This permanently deletes every member, care log, giving entry, attendance record, and reminder on this phone. This cannot be undone.",
            "Erase everything", danger=True, icon_name="delete_outline", on_confirm=self.app.erase_all_data,
        )

    # About ------------------------------------------------------------------
    def _about_card(self):
        card = Card(padding=[dp(14), dp(13), dp(14), dp(13)], spacing=dp(9), radius=18)
        row = hbox(spacing=12)
        logo_path = os.path.join(ASSET_DIR, "icon.png")
        if os.path.exists(logo_path):
            logo = KvImage(source=logo_path, size_hint=(None, None), size=(dp(50), dp(50)), fit_mode="contain")
            row.add_widget(logo)
        texts = vbox(spacing=1)
        texts.size_hint_x = 1
        texts.add_widget(Txt(text="Shepherd's Desk", font_name=FONT_EXTRABOLD, font_size=sp(16), color=INK,
                             size_hint_y=None, height=dp(23)))
        texts.add_widget(WrapLabel(text="Version 1.0.0 · Care for every member, one reminder at a time.",
                                   font_size=sp(11.5), color=MUTED))
        row.add_widget(texts)
        card.add_widget(row)
        card.add_widget(WrapLabel(
            text="Built with Kivy. Manrope and Material Icons fonts are used under open licenses.",
            font_size=sp(11), color=MUTED_LIGHT,
        ))
        return card
