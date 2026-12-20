"""Members list, member profile, and add/edit form."""

import os
from datetime import date, datetime, time, timedelta

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.utils import platform

from ..dialogs import AppModal, confirm_dialog, date_time_dialog
from ..member_import import normalize_import_rows, open_access_database, read_access_table, read_xlsx
from ..models import (
    days_ago_text, first_name, fmt_date, fmt_date_long, fmt_date_medium, fmt_date_short, fmt_time,
    human_date, now_local, parse_date, parse_dt, relative_moment,
)
from ..theme import (
    ACCENT, ACCENT_DARK, ACCENT_SOFT, DANGER, DANGER_DARK, DANGER_SOFT, FONT_BOLD, FONT_EXTRABOLD,
    FONT_MEDIUM, FONT_SEMIBOLD, INFO, INFO_SOFT, INK, INK_SOFT, LINE, MEMBER_STATUSES, MUTED,
    MUTED_LIGHT, NEUTRAL_SOFT, PRIMARY, PRIMARY_DARK, PRIMARY_SOFT, PRIMARY_TINT, PURPLE, PURPLE_SOFT,
    SUCCESS, SUCCESS_SOFT, SURFACE, SURFACE_ALT, TRANSPARENT, WHITE, care_meta, with_alpha,
)
from ..widgets import (
    AppInput, Avatar, Badge, Card, Chip, Divider, Icon, IconBadge, IconButton, PillButton, PickerField,
    ProgressBar, SearchField, ToggleSwitch, Txt, TouchCard, WrapLabel, banner, empty_state, flexible,
    form_field, hbox, one_line, section_header, show_toast, stat_tile, vbox,
)
from .base import BaseScreen, PageHeader, build_form_base, root_scroll, tab_header

FILTERS = [
    ("all", "All"),
    ("needs", "Needs care"),
    ("new", "New converts"),
    ("member", "Members"),
    ("visitor", "Visitors"),
]
DETAIL_TABS = [("overview", "Overview"), ("care", "Care"), ("giving", "Giving"), ("attendance", "Attendance")]


def _centered_label(text, font_size=10.5, color=None, font_name=None, height=15):
    lbl = Txt(text=text, font_size=sp(font_size), color=color if color is not None else MUTED,
              font_name=font_name or FONT_MEDIUM, size_hint_y=None, height=dp(height), size_hint_x=1,
              halign="center", valign="middle")
    lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], dp(height))))
    return lbl


class MembersScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.search_text = ""
        self.filter_key = "all"

        root = BoxLayout(orientation="vertical")
        top = vbox(spacing=10, padding=[dp(18), dp(10), dp(18), dp(6)])
        head = hbox(spacing=10)
        texts = vbox(spacing=2)
        texts.size_hint_x = 1
        title_lbl = Txt(text="Members", font_name=FONT_EXTRABOLD, font_size=sp(24), color=INK,
                        size_hint_y=None, height=dp(33), halign="left", valign="middle")
        title_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], dp(33))))
        texts.add_widget(title_lbl)
        self.subtitle_label = WrapLabel(text="", font_size=sp(12.5), color=MUTED)
        texts.add_widget(self.subtitle_label)
        head.add_widget(texts)
        import_btn = PillButton(text="Import", icon_name="file_upload", label_size=12.5, fixed_height=38, radius=19,
                                bg_color=PRIMARY_SOFT, fg_color=PRIMARY, size_hint=(None, None))
        import_btn.width = dp(94)
        import_btn.bind(on_release=self._start_import)
        head.add_widget(import_btn)
        add_btn = PillButton(text="Add", icon_name="add", label_size=12.5, fixed_height=38, radius=19,
                             size_hint=(None, None))
        add_btn.width = dp(82)
        add_btn.bind(on_release=lambda *_: self.app.open_member_form())
        head.add_widget(add_btn)
        top.add_widget(head)

        self.search = SearchField(hint_text="Search by name, phone, or email")
        self.search.input.bind(text=self._on_search)
        top.add_widget(self.search)

        chip_scroll = ScrollView(size_hint_y=None, height=dp(40), do_scroll_y=False, bar_width=0)
        chip_row = hbox(spacing=8, padding=[0, dp(2), 0, dp(2)])
        chip_row.size_hint_x = None
        chip_row.bind(minimum_width=chip_row.setter("width"))
        self.chips = {}
        for key, label in FILTERS:
            chip = Chip(text=label)
            chip.bind(on_release=lambda inst, k=key: self._set_filter(k))
            self.chips[key] = chip
            chip_row.add_widget(chip)
        chip_scroll.add_widget(chip_row)
        top.add_widget(chip_scroll)
        root.add_widget(top)

        self.list_scroll, self.list_content = root_scroll(padding=[dp(18), dp(4), dp(18), dp(24)], spacing=dp(10))
        root.add_widget(self.list_scroll)
        self.add_widget(root)

    def refresh(self):
        if not self.app or not self.db:
            return
        rows, counts = self.db.list_members("", "all")
        total = counts["all"]
        needs = counts["needs"]
        if total == 0:
            subtitle = "Add the people you shepherd, then keep their care in one place."
        elif needs:
            subtitle = "%d people · %d need%s attention" % (total, needs, "s" if needs == 1 else "")
        else:
            subtitle = "%d people · everyone is cared for" % total
        self.subtitle_label.text = subtitle
        self._reload_list()

    def _on_search(self, inst, value):
        self.search_text = value or ""
        self._reload_list()

    def _set_filter(self, key):
        self.filter_key = key
        self._reload_list()

    def _reload_list(self):
        if not self.app or not self.db:
            return
        rows, counts = self.db.list_members(self.search_text, self.filter_key)
        labels = {
            "all": "All · %d" % counts["all"],
            "needs": "Needs care · %d" % counts["needs"],
            "new": "New converts · %d" % counts["new"],
            "member": "Members · %d" % counts["member"],
            "visitor": "Visitors · %d" % counts["visitor"],
        }
        for key, chip in self.chips.items():
            chip.text = labels[key]
            chip.selected = (key == self.filter_key)

        self.list_content.clear_widgets()
        if not rows:
            search = self.search_text.strip()
            if search:
                empty = empty_state("search_off", "No match found",
                                    'No member matches "%s". Try another name or clear the search.' % search,
                                    button_text="Clear search", on_button=self._clear_search)
            elif self.filter_key != "all":
                empty = empty_state("inbox", "No members in this view",
                                    "Try another filter to see the rest of your church family.",
                                    button_text="Show everyone", on_button=lambda: self._set_filter("all"))
            else:
                empty = empty_state("group_add", "Your church family starts here",
                                    "Add your first member. You can then track visits, check-ups, giving, and attendance.",
                                    button_text="Add first member", on_button=lambda: self.app.open_member_form())
            self.list_content.add_widget(empty)
            return
        for member in rows:
            self.list_content.add_widget(self._member_card(member))

    def _clear_search(self):
        self.search.input.text = ""

    def _start_import(self, *_):
        if platform == "android":
            self._start_android_import()
            return

        try:
            from plyer import filechooser
            self._import_selection_seen = False
            selection = filechooser.open_file(on_selection=self._on_import_file)
            if selection and not self._import_selection_seen:
                self._on_import_file(selection)
        except Exception as exc:
            show_toast("Could not open the file chooser: %s" % exc)

    def _start_android_import(self):
        if getattr(self, "_android_import_pending", False):
            return
        from android import activity
        from jnius import autoclass

        self._android_import_pending = True
        self._android_activity = activity
        self._android_import_request_code = 37281
        activity.bind(on_activity_result=self._on_android_import_result)
        try:
            intent_class = autoclass("android.content.Intent")
            intent = intent_class(intent_class.ACTION_OPEN_DOCUMENT)
            intent.addCategory(intent_class.CATEGORY_OPENABLE)
            intent.setType("*/*")
            autoclass("org.kivy.android.PythonActivity").mActivity.startActivityForResult(
                intent, self._android_import_request_code,
            )
        except Exception as exc:
            activity.unbind(on_activity_result=self._on_android_import_result)
            self._android_import_pending = False
            show_toast("Could not open the file picker: %s" % exc)

    def _on_android_import_result(self, request_code, result_code, data):
        if request_code != self._android_import_request_code:
            return
        self._android_activity.unbind(on_activity_result=self._on_android_import_result)
        self._android_import_pending = False
        if data is None:
            return

        from jnius import autoclass

        if result_code != autoclass("android.app.Activity").RESULT_OK:
            return
        # This callback runs on Android's UI thread. Copy the file here, then hand
        # everything that touches Kivy widgets (dialogs, toasts) to Kivy's main thread.
        cached_path = None
        try:
            bridge = autoclass("org.shepherdsdesk.app.importer.MemberImportBridge")
            cached_path = str(bridge.copyUriToCache(data.getData()))
        except Exception as exc:
            message = "Could not read the selected file: %s" % exc
            Clock.schedule_once(lambda *_: show_toast(message), 0)
            return

        def run_import(*_):
            try:
                self._on_import_file([cached_path])
            finally:
                if os.path.exists(cached_path):
                    os.remove(cached_path)

        Clock.schedule_once(run_import, 0)

    def _on_import_file(self, selection):
        self._import_selection_seen = True
        if not selection:
            return
        path = selection[0] if isinstance(selection, (list, tuple)) else selection
        if not isinstance(path, str) or not path:
            return
        extension = os.path.splitext(path)[1].lower()
        try:
            if extension in (".xlsx", ".xlsm"):
                headers, records = read_xlsx(path)
                self._prepare_member_import(headers, records, os.path.basename(path), "first worksheet")
            elif extension == ".accdb":
                database = open_access_database(path)
                tables = sorted(
                    name for name in database.catalog
                    if not str(name).casefold().startswith("msys")
                )
                if not tables:
                    raise ValueError("No user tables were found in this Access database.")
                self._choose_import_table(path, database, tables)
            else:
                raise ValueError("Choose an .xlsx Excel workbook or an .accdb Access database.")
        except Exception as exc:
            show_toast("Import failed: %s" % exc)

    def _choose_import_table(self, path, database, tables):
        card = Card(padding=dp(16), spacing=dp(9), radius=20, auto_height=False,
                    fixed_height=min(Window.height * 0.84, dp(620)))
        card.add_widget(Txt(text="Choose a member table", font_name=FONT_EXTRABOLD, font_size=sp(17), color=INK,
                            size_hint_y=None, height=dp(25)))
        card.add_widget(WrapLabel(
            text="Select the Access table that contains your member records.",
            font_size=sp(12), color=MUTED,
        ))
        scroll = ScrollView(bar_width=dp(3), do_scroll_x=False)
        options = vbox(spacing=dp(7))
        scroll.add_widget(options)
        for table_name in tables:
            button = PillButton(text=table_name, icon_name="table_view", label_size=12.5, fixed_height=42,
                                bg_color=PRIMARY_SOFT, fg_color=PRIMARY)
            button.bind(on_release=lambda *_args, name=table_name: self._import_access_table(
                path, database, name, modal,
            ))
            options.add_widget(button)
        card.add_widget(scroll)
        cancel = PillButton(text="Cancel", label_size=12.5, fixed_height=40, bg_color=SURFACE_ALT, fg_color=INK_SOFT)
        cancel.bind(on_release=lambda *_: modal.dismiss())
        card.add_widget(cancel)
        modal = AppModal(card, width_ratio=0.92, max_width=420)
        modal.open()

    def _import_access_table(self, path, database, table_name, modal):
        modal.dismiss()
        try:
            headers, records = read_access_table(database, table_name)
            self._prepare_member_import(headers, records, os.path.basename(path), "table %s" % table_name)
        except Exception as exc:
            show_toast("Import failed: %s" % exc)

    def _prepare_member_import(self, headers, records, filename, source):
        members, invalid = normalize_import_rows(headers, records)
        if not members:
            show_toast("No valid members found. Check the name column and source rows.")
            return
        confirm_dialog(
            "Import members?",
            "%d rows are ready from %s in %s. %d row%s with a missing name or invalid email will be skipped. "
            "Existing contacts will not be added again. Imported records do not schedule follow-up reminders." % (
                len(members), source, filename, invalid, "" if invalid == 1 else "s",
            ),
            "Import %d members" % len(members),
            icon_name="file_upload",
            on_confirm=lambda: self._save_import(members, invalid),
        )

    def _save_import(self, members, invalid):
        added, duplicates = self.db.import_members(members)
        self.scheduler.sync_all()
        self.refresh()
        message = "Imported %d member%s" % (added, "" if added == 1 else "s")
        if duplicates:
            message += " · %d duplicate%s skipped" % (duplicates, "" if duplicates == 1 else "s")
        if invalid:
            message += " · %d invalid row%s skipped" % (invalid, "" if invalid == 1 else "s")
        show_toast(message + ".")

    def _member_card(self, member):
        card = TouchCard(padding=[dp(12), dp(11), dp(10), dp(11)], radius=16, spacing=0)
        row = hbox(spacing=11)
        row.add_widget(Avatar(member["full_name"], 46))
        texts = vbox(spacing=2)
        texts.size_hint_x = 1
        texts.add_widget(one_line(member["full_name"], font_size=14.2, color=INK, font_name=FONT_SEMIBOLD, height=21))
        joined = member.get("joined_date")
        meta = member.get("status") or "Member"
        if joined:
            try:
                meta += " · joined %s" % fmt_date_medium(parse_date(joined))
            except ValueError:
                pass
        texts.add_widget(one_line(meta, font_size=11.3, color=MUTED, font_name=FONT_MEDIUM, height=17))
        if member["needs_care"]:
            needs = hbox(spacing=4)
            needs.add_widget(Icon(text=icon_warning(), font_size=sp(13), color=DANGER, size_hint=(None, None),
                                  size=(dp(14), dp(14)), pos_hint={"center_y": 0.5}))
            lbl = WrapLabel(text=member["care_reason"], font_size=sp(11.3), color=DANGER_DARK, font_name=FONT_MEDIUM)
            lbl.size_hint_x = 1
            needs.add_widget(lbl)
            texts.add_widget(needs)
        else:
            if member.get("last_visit"):
                text = "Last visit %s" % days_ago_text(member["last_visit"])
            else:
                text = "Care is up to date"
            texts.add_widget(one_line(text, font_size=11.3, color=SUCCESS, font_name=FONT_MEDIUM, height=17))
        row.add_widget(texts)
        row.add_widget(IconBadge("chevron_right", diameter=28, icon_size=18, radius=14, bg_color=TRANSPARENT, fg_color=MUTED_LIGHT))
        card.add_widget(row)
        card.bind(on_release=lambda *_: self.app.open_member(member["id"]))
        return card


def icon_warning():
    from ..icons import icon
    return icon("warning_amber")


class MemberDetailScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.member_id = None
        self.member = None
        self.stats = None
        self.tab = "overview"
        root = BoxLayout(orientation="vertical")
        edit_btn = IconButton("edit", size=38, icon_size=19, bg_color=PRIMARY_SOFT, fg_color=PRIMARY)
        edit_btn.bind(on_release=lambda *_: self.app.open_member_form(self.member_id))
        self.header = PageHeader(on_back=lambda: self.app.pop_screen(), right=edit_btn)
        root.add_widget(self.header)
        self.scroll, self.content = root_scroll(padding=[dp(18), dp(4), dp(18), dp(28)], spacing=dp(14))
        root.add_widget(self.scroll)
        self.add_widget(root)

    def load(self, member_id=None, **kwargs):
        changed = (self.member_id != member_id)
        self.member_id = member_id
        if changed:
            self.tab = "overview"
            Clock.schedule_once(lambda *_: setattr(self.scroll, "scroll_y", 1), 0)
        self.refresh()

    def refresh(self):
        if not self.member_id or not self.app or not self.db:
            return
        member = self.db.get_member(self.member_id)
        if not member:
            return
        self.member = member
        self.stats = self.db.member_stats(self.member_id)
        self.header.set_text("Member profile", "%s · joined %s" % (
            member.get("status", "Member"),
            fmt_date_medium(member["joined_date"]) if member.get("joined_date") else "recently",
        ))
        self.content.clear_widgets()
        self.content.add_widget(self._profile_card(member))
        self.content.add_widget(self._care_banner(member))
        self.content.add_widget(self._quick_log())
        self.content.add_widget(self._stats_row())
        self.content.add_widget(self._tabs_row())
        self._fill_tab(member)

    def _profile_card(self, member):
        card = Card(padding=[dp(16), dp(16), dp(16), dp(12)], spacing=dp(7), radius=20)
        avatar = Avatar(member["full_name"], 68)
        avatar.pos_hint = {"center_x": 0.5}
        card.add_widget(avatar)
        name = WrapLabel(text=member["full_name"], font_name=FONT_EXTRABOLD, font_size=sp(20), color=INK, halign="center")
        card.add_widget(name)
        status = member.get("status", "Member")
        colors = {"Member": (PRIMARY, PRIMARY_SOFT), "New Convert": (ACCENT_DARK, ACCENT_SOFT), "Visitor": (INFO, INFO_SOFT)}
        fg, bg = colors.get(status, (PRIMARY, PRIMARY_SOFT))
        badge = Badge(text=status, fg_color=fg, bg_color=bg, font_size=11, height=26)
        badge.pos_hint = {"center_x": 0.5}
        card.add_widget(badge)
        details = []
        if member.get("joined_date"):
            details.append("Joined %s" % fmt_date_medium(member["joined_date"]))
        if member.get("birthday"):
            try:
                details.append("Birthday %s" % parse_date(member["birthday"]).strftime("%d %B"))
            except ValueError:
                pass
        if details:
            card.add_widget(_centered_label("  ·  ".join(details), font_size=11.5, color=MUTED, height=17))

        contacts = hbox(spacing=6)
        phone = (member.get("phone") or "").strip()
        email = (member.get("email") or "").strip()
        contacts.add_widget(self._contact_col("phone", "Call", bool(phone),
                                              lambda *_: self.app.open_url("tel:" + phone)))
        contacts.add_widget(self._contact_col("sms", "Text", bool(phone),
                                              lambda *_: self.app.open_url("sms:" + phone)))
        contacts.add_widget(self._contact_col("email", "Email", bool(email),
                                              lambda *_: self.app.open_url("mailto:" + email)))
        card.add_widget(contacts)
        if not phone and not email:
            card.add_widget(_centered_label("No phone or email on file yet.", font_size=11, color=MUTED_LIGHT, height=15))
        return card

    def _contact_col(self, icon_name, label, enabled, on_release):
        col = vbox(spacing=3)
        col.size_hint_x = 1
        btn = IconButton(icon_name, size=42, icon_size=20,
                         bg_color=PRIMARY_SOFT if enabled else NEUTRAL_SOFT,
                         fg_color=PRIMARY if enabled else MUTED_LIGHT)
        btn.pos_hint = {"center_x": 0.5}
        btn.disabled = not enabled
        if enabled:
            btn.bind(on_release=on_release)
        col.add_widget(btn)
        col.add_widget(_centered_label(label, font_size=10.8, color=INK_SOFT if enabled else MUTED_LIGHT,
                                       font_name=FONT_SEMIBOLD))
        return col

    def _care_banner(self, member):
        if member["needs_care"]:
            card = Card(bg_color=DANGER_SOFT, border_color=TRANSPARENT, shadow=False, radius=16,
                        padding=[dp(12), dp(11), dp(12), dp(11)], spacing=0)
            row = hbox(spacing=10)
            row.add_widget(IconBadge("warning_amber", diameter=36, icon_size=19, radius=12,
                                     bg_color=with_alpha(DANGER, 0.12), fg_color=DANGER))
            texts = vbox(spacing=1)
            texts.size_hint_x = 1
            texts.add_widget(Txt(text="Follow-up needed", font_name=FONT_SEMIBOLD, font_size=sp(13), color=DANGER_DARK,
                                 size_hint_y=None, height=dp(20)))
            texts.add_widget(WrapLabel(text=member["care_reason"], font_size=sp(11.8), color=DANGER_DARK,
                                       font_name=FONT_MEDIUM))
            row.add_widget(texts)
            card.add_widget(row)
            return card
        message = "Care is up to date."
        if member.get("last_visit"):
            message += " Last visit %s." % days_ago_text(member["last_visit"])
        if member.get("last_checkup"):
            message += " Last check-up %s." % days_ago_text(member["last_checkup"])
        return banner("verified", message, SUCCESS, SUCCESS_SOFT)

    def _quick_log(self):
        row = hbox(spacing=8)
        visit = PillButton(text="Visit", icon_name="room", label_size=12, bg_color=PRIMARY_SOFT, fg_color=PRIMARY,
                           fixed_height=40, radius=13, size_hint_x=1)
        check = PillButton(text="Check-up", icon_name="medical_services", label_size=12, bg_color=INFO_SOFT,
                           fg_color=INFO, fixed_height=40, radius=13, size_hint_x=1)
        note = PillButton(text="Note", icon_name="notes", label_size=12, bg_color=ACCENT_SOFT, fg_color=ACCENT_DARK,
                          fixed_height=40, radius=13, size_hint_x=1)
        visit.bind(on_release=lambda *_: self.app.log_care_for(member_id=self.member_id, kind="Visitation"))
        check.bind(on_release=lambda *_: self.app.log_care_for(member_id=self.member_id, kind="Check-up"))
        note.bind(on_release=lambda *_: self.app.log_care_for(member_id=self.member_id, kind="Note"))
        row.add_widget(visit)
        row.add_widget(check)
        row.add_widget(note)
        return row

    def _stats_row(self):
        stats = self.stats
        rate = "—" if stats["attendance_rate"] is None else "%d%%" % stats["attendance_rate"]
        row = hbox(spacing=8)
        row.add_widget(stat_tile("Total giving", self.money(stats["total_giving"]), fg_color=ACCENT_DARK, bg_color=ACCENT_SOFT))
        row.add_widget(stat_tile("Visits", str(stats["visits"]), fg_color=PRIMARY, bg_color=PRIMARY_SOFT))
        row.add_widget(stat_tile("Attendance", rate, fg_color=INFO, bg_color=INFO_SOFT))
        return row

    def _tabs_row(self):
        row = hbox(spacing=6)
        for key, label in DETAIL_TABS:
            chip = Chip(text=label, selected=(self.tab == key))
            chip.bind(on_release=lambda inst, k=key: self._set_tab(k))
            row.add_widget(chip)
        return row

    def _set_tab(self, key):
        if self.tab == key:
            return
        self.tab = key
        self.refresh()

    def _fill_tab(self, member):
        if self.tab == "overview":
            self._overview_tab(member)
        elif self.tab == "care":
            self._care_tab()
        elif self.tab == "giving":
            self._giving_tab()
        else:
            self._attendance_tab()

    def _detail_row(self, icon_name, label, value):
        row = hbox(spacing=9)
        row.add_widget(IconBadge(icon_name, diameter=30, icon_size=15, radius=10, bg_color=PRIMARY_TINT, fg_color=PRIMARY))
        texts = vbox(spacing=0)
        texts.size_hint_x = 1
        texts.add_widget(Txt(text=label, font_name=FONT_MEDIUM, font_size=sp(10.5), color=MUTED, size_hint_y=None,
                             height=dp(14)))
        has_value = bool(value and str(value).strip())
        texts.add_widget(WrapLabel(text=str(value).strip() if has_value else "Not recorded", font_size=sp(12.5),
                                   color=INK if has_value else MUTED_LIGHT, font_name=FONT_MEDIUM))
        row.add_widget(texts)
        return row

    def _overview_tab(self, member):
        about = Card(padding=[dp(14), dp(13), dp(14), dp(13)], spacing=dp(9), radius=18)
        about.add_widget(Txt(text="CONTACT & DETAILS", font_name=FONT_BOLD, font_size=sp(10.3), color=MUTED,
                             size_hint_y=None, height=dp(15)))
        about.add_widget(self._detail_row("phone", "Phone", member.get("phone")))
        about.add_widget(Divider())
        about.add_widget(self._detail_row("email", "Email", member.get("email")))
        about.add_widget(Divider())
        about.add_widget(self._detail_row("location_on", "Address", member.get("address")))
        if (member.get("notes") or "").strip():
            about.add_widget(Divider())
            about.add_widget(self._detail_row("notes", "Notes", member.get("notes")))
        self.content.add_widget(about)

        milestones = Card(padding=[dp(14), dp(13), dp(14), dp(13)], spacing=dp(9), radius=18)
        milestones.add_widget(Txt(text="MILESTONES", font_name=FONT_BOLD, font_size=sp(10.3), color=MUTED,
                                  size_hint_y=None, height=dp(15)))
        joined = member.get("joined_date")
        joined_text = fmt_date_long(parse_date(joined)) if joined else "Not recorded"
        milestones.add_widget(self._detail_row("calendar_today", "Joined the church family", joined_text))
        milestones.add_widget(Divider())
        birthday = member.get("birthday")
        if birthday:
            try:
                bday = parse_date(birthday)
                birthday_text = bday.strftime("%d %B %Y")
            except ValueError:
                birthday_text = birthday
        else:
            birthday_text = ""
        milestones.add_widget(self._detail_row("cake", "Birthday", birthday_text))
        self.content.add_widget(milestones)

    def _care_tab(self):
        logs = self.db.list_care_logs(member_id=self.member_id, limit=80)
        if not logs:
            self.content.add_widget(empty_state(
                "volunteer_activism", "No care logged yet",
                "Use the quick buttons above to record a visit, check-up, or note. Every entry builds the story of your care.",
                compact=True,
            ))
            return
        now = now_local()
        for log in logs:
            meta = care_meta(log.get("kind"))
            card = Card(padding=[dp(12), dp(10), dp(12), dp(11)], spacing=dp(6), radius=15, shadow=False,
                        bg_color=SURFACE, border_color=LINE)
            top = hbox(spacing=9)
            top.add_widget(IconBadge(meta["icon"], diameter=34, icon_size=17, radius=11, bg_color=meta["bg"], fg_color=meta["fg"]))
            texts = vbox(spacing=1)
            texts.size_hint_x = 1
            texts.add_widget(Txt(text=meta["label"], font_name=FONT_SEMIBOLD, font_size=sp(12.8), color=INK,
                                 size_hint_y=None, height=dp(19)))
            occurred = parse_dt(log["occurred_at"])
            when = human_date(occurred, now)
            if when in ("Today", "Tomorrow", "Yesterday"):
                when = "%s, %s" % (when, fmt_time(occurred))
            else:
                when = fmt_date_short(occurred) + ", " + fmt_time(occurred)
                if occurred.year != now.year:
                    when = "%s %d, %s" % (occurred.strftime("%a"), occurred.day, occurred.strftime("%b %Y, ") + fmt_time(occurred))
            texts.add_widget(one_line(when, font_size=11, color=MUTED, height=16))
            top.add_widget(texts)
            delete_btn = IconButton("delete_outline", size=30, icon_size=16, bg_color=TRANSPARENT, fg_color=MUTED_LIGHT)
            delete_btn.bind(on_release=lambda inst, entry=log: self._confirm_delete_care(entry))
            top.add_widget(delete_btn)
            card.add_widget(top)
            notes = (log.get("notes") or "").strip()
            if notes:
                note = WrapLabel(text=notes, font_size=sp(12.2), color=INK_SOFT)
                note.padding = [dp(43), 0, 0, 0] if hasattr(note, "padding") else None
                card.add_widget(note)
            self.content.add_widget(card)

    def _confirm_delete_care(self, log):
        meta = care_meta(log.get("kind"))
        confirm_dialog(
            "Delete care entry?", "Remove this %s entry from %s?" % (meta["label"].lower(), log.get("member_name") or "this member"),
            "Delete", danger=True, icon_name="delete_outline",
            on_confirm=lambda: self._delete_care(log["id"]),
        )

    def _delete_care(self, care_id):
        self.db.delete_care(care_id)
        self.refresh()
        show_toast("Care entry removed.")

    def _giving_tab(self):
        app = self.app
        self.content.add_widget(section_header("Giving history", action_text="Add giving",
                                               on_action=lambda: app.open_tithe_form(member_id=self.member_id)))
        entries = self.db.list_tithes(limit=80, member_id=self.member_id)
        if not entries:
            self.content.add_widget(empty_state(
                "payments", "No giving recorded yet",
                "Record tithes and offerings to keep a clear history for this member.",
                button_text="Add giving", on_button=lambda: app.open_tithe_form(member_id=self.member_id), compact=True,
            ))
            return
        for entry in entries:
            card = Card(padding=[dp(12), dp(10), dp(12), dp(10)], spacing=0, radius=15, shadow=False)
            row = hbox(spacing=9)
            row.add_widget(IconBadge("payments", diameter=34, icon_size=17, radius=11, bg_color=ACCENT_SOFT, fg_color=ACCENT_DARK))
            texts = vbox(spacing=1)
            texts.size_hint_x = 1
            texts.add_widget(one_line(entry.get("fund") or "Tithe", font_size=13, color=INK, font_name=FONT_SEMIBOLD, height=19))
            try:
                when = fmt_date_medium(parse_date(entry["date"]))
            except ValueError:
                when = entry["date"]
            texts.add_widget(one_line("%s · %s" % (when, entry.get("method") or "Cash"), font_size=11, color=MUTED, height=16))
            row.add_widget(texts)
            amount = Txt(text=self.money(entry["amount"]), font_name=FONT_BOLD, font_size=sp(13), color=ACCENT_DARK,
                         size_hint_y=None, height=dp(19), pos_hint={"center_y": 0.5})
            row.add_widget(amount)
            delete_btn = IconButton("delete_outline", size=28, icon_size=15, bg_color=TRANSPARENT, fg_color=MUTED_LIGHT)
            delete_btn.bind(on_release=lambda inst, item=entry: self._confirm_delete_tithe(item))
            row.add_widget(delete_btn)
            card.add_widget(row)
            self.content.add_widget(card)

    def _confirm_delete_tithe(self, entry):
        try:
            when = fmt_date_medium(parse_date(entry["date"]))
        except ValueError:
            when = entry["date"]
        confirm_dialog(
            "Delete giving entry?",
            "Remove %s (%s on %s) from this member's giving history?" % (self.money(entry["amount"]), entry.get("fund") or "Tithe", when),
            "Delete", danger=True, icon_name="delete_outline",
            on_confirm=lambda: self._delete_tithe(entry["id"]),
        )

    def _delete_tithe(self, tithe_id):
        self.db.delete_tithe(tithe_id)
        self.refresh()
        show_toast("Giving entry removed.")

    def _attendance_tab(self):
        stats = self.stats
        if not stats["session_count"]:
            self.content.add_widget(empty_state(
                "fact_check", "No attendance records yet",
                "Record a service from the Records tab. This member's attendance will then appear here.",
                compact=True,
            ))
            return
        rate = stats["attendance_rate"] or 0
        card = Card(padding=[dp(14), dp(13), dp(14), dp(13)], spacing=dp(7), radius=18)
        top = hbox(spacing=8)
        top.add_widget(Txt(text="Attendance since joining", font_name=FONT_SEMIBOLD, font_size=sp(13), color=INK,
                           size_hint_y=None, height=dp(20)))
        top.add_widget(flexible())
        top.add_widget(Txt(text="%d%%" % rate, font_name=FONT_BOLD, font_size=sp(13.5), color=PRIMARY,
                           size_hint_y=None, height=dp(20)))
        card.add_widget(top)
        card.add_widget(ProgressBar(value=rate / 100.0, fg_color=PRIMARY, bg_color=LINE, height=dp(8)))
        caption = "%d of %d recorded services attended" % (stats["attended"], stats["session_count"])
        if stats.get("last_attended"):
            caption += " · last present %s" % fmt_date_medium(stats["last_attended"])
        card.add_widget(WrapLabel(text=caption, font_size=sp(11.5), color=MUTED))
        self.content.add_widget(card)

        self.content.add_widget(section_header("Recent services"))
        sessions = self.db.member_attendance(self.member_id, limit=14)
        list_card = Card(padding=[dp(13), dp(2), dp(13), dp(2)], spacing=0, radius=18)
        for index, session in enumerate(sessions):
            if index > 0:
                list_card.add_widget(Divider())
            row = hbox(spacing=9, padding=[0, dp(8), 0, dp(8)])
            present = bool(session["present"])
            row.add_widget(IconBadge(
                "check_circle" if present else "radio_button_unchecked", diameter=30, icon_size=17, radius=15,
                bg_color=TRANSPARENT, fg_color=SUCCESS if present else MUTED_LIGHT,
            ))
            texts = vbox(spacing=0)
            texts.size_hint_x = 1
            texts.add_widget(one_line(session["service_type"], font_size=12.5, color=INK, font_name=FONT_SEMIBOLD, height=19))
            texts.add_widget(one_line(fmt_date_short(parse_date(session["date"])), font_size=11, color=MUTED, height=16))
            row.add_widget(texts)
            row.add_widget(Txt(text="Present" if present else "Absent", font_size=sp(11.2), color=SUCCESS if present else MUTED_LIGHT,
                               font_name=FONT_SEMIBOLD, size_hint_y=None, height=dp(18), pos_hint={"center_y": 0.5}))
            list_card.add_widget(row)
        self.content.add_widget(list_card)


class MemberFormScreen(BaseScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.member_id = None
        self.status = "Member"
        self.joined_date = date.today()
        self.birthday = None
        self.followup = True

        root, self.scroll, self.content, self.header, self.save_btn = build_form_base(
            self, save_text="Save member", save_icon="check", on_save=self._save,
        )
        self._error_holder = vbox(spacing=0)
        self.content.add_widget(self._error_holder)
        self.content.add_widget(section_header("Basic information"))

        basic = Card(padding=dp(14), spacing=dp(11), radius=18)
        self.name_input = AppInput(hint_text="e.g. Grace Adeyemi")
        self.phone_input = AppInput(hint_text="Phone number", input_type="tel")
        self.email_input = AppInput(hint_text="Email address", input_type="mail")
        self.address_input = AppInput(hint_text="Home address or area")
        basic.add_widget(form_field("Full name", self.name_input, required=True))
        basic.add_widget(form_field("Phone number", self.phone_input))
        basic.add_widget(form_field("Email address", self.email_input))
        basic.add_widget(form_field("Address", self.address_input))
        self.content.add_widget(basic)

        self.content.add_widget(section_header("Church life"))
        church = Card(padding=dp(14), spacing=dp(11), radius=18)
        church.add_widget(Txt(text="Membership status", font_name=FONT_SEMIBOLD, font_size=sp(12), color=INK_SOFT,
                              size_hint_y=None, height=dp(17)))
        status_row = hbox(spacing=8)
        self.status_chips = {}
        for key in MEMBER_STATUSES:
            chip = Chip(text=key, selected=(key == self.status))
            chip.bind(on_release=lambda inst, k=key: self._select_status(k))
            self.status_chips[key] = chip
            status_row.add_widget(chip)
        church.add_widget(status_row)
        self.joined_field = PickerField(glyph="calendar_today")
        self.joined_field.bind(on_release=self._pick_joined)
        church.add_widget(form_field("Joined date", self.joined_field))
        self.birthday_field = PickerField(glyph="cake")
        self.birthday_field.bind(on_release=self._pick_birthday)
        church.add_widget(form_field("Birthday", self.birthday_field, helper="Optional. Tap to choose a date; use Clear to remove it."))
        self.notes_input = AppInput(hint_text="Prayer requests, family details, or anything to remember", multiline=True,
                                    input_height=96)
        church.add_widget(form_field("Notes", self.notes_input))
        self.content.add_widget(church)

        self._followup_holder = vbox(spacing=0)
        self.content.add_widget(self._followup_holder)
        self._delete_holder = vbox(spacing=0)
        self.content.add_widget(self._delete_holder)

    def load(self, member_id=None, **kwargs):
        self._error_holder.clear_widgets()
        self.member_id = member_id
        self.followup = True
        if member_id:
            member = self.db.get_member(member_id)
            if not member:
                self.app.show_tab("members")
                return
            self.header.set_text("Edit member", member["full_name"])
            self.save_btn._label_text = "Save changes"
            if self.save_btn._text_label is not None:
                self.save_btn._text_label.text = "Save changes"
            self.name_input.text = member.get("full_name") or ""
            self.phone_input.text = member.get("phone") or ""
            self.email_input.text = member.get("email") or ""
            self.address_input.text = member.get("address") or ""
            self.notes_input.text = member.get("notes") or ""
            self.status = member.get("status") or "Member"
            try:
                self.joined_date = parse_date(member.get("joined_date")) if member.get("joined_date") else date.today()
            except ValueError:
                self.joined_date = date.today()
            try:
                self.birthday = parse_date(member.get("birthday")) if member.get("birthday") else None
            except ValueError:
                self.birthday = None
            self._delete_holder.clear_widgets()
            delete_btn = PillButton(text="Delete member", icon_name="delete_outline", label_size=13,
                                    bg_color=DANGER_SOFT, fg_color=DANGER_DARK, fixed_height=46)
            delete_btn.bind(on_release=lambda *_: self._confirm_delete())
            self._delete_holder.add_widget(delete_btn)
        else:
            self.header.set_text("Add member", "New person in your church family")
            self.save_btn._label_text = "Save member"
            if self.save_btn._text_label is not None:
                self.save_btn._text_label.text = "Save member"
            for inp in (self.name_input, self.phone_input, self.email_input, self.address_input, self.notes_input):
                inp.text = ""
            self.status = "Member"
            self.joined_date = date.today()
            self.birthday = None
            self._delete_holder.clear_widgets()
        for key, chip in self.status_chips.items():
            chip.selected = (key == self.status)
        self._refresh_date_fields()
        self._update_followup_panel()
        Clock.schedule_once(lambda *_: setattr(self.scroll, "scroll_y", 1), 0)

    def _select_status(self, key):
        self.status = key
        for name, chip in self.status_chips.items():
            chip.selected = (name == key)
        self._update_followup_panel()

    def _update_followup_panel(self):
        self._followup_holder.clear_widgets()
        if self.member_id is not None or self.status not in ("New Convert", "Visitor"):
            return
        card = Card(bg_color=PRIMARY_TINT, border_color=PRIMARY_SOFT, shadow=False, radius=16,
                    padding=[dp(12), dp(11), dp(12), dp(11)], spacing=0)
        row = hbox(spacing=10)
        row.add_widget(IconBadge("notifications_active", diameter=36, icon_size=18, radius=12,
                                 bg_color=PRIMARY_SOFT, fg_color=PRIMARY))
        texts = vbox(spacing=2)
        texts.size_hint_x = 1
        texts.add_widget(Txt(text="Schedule a follow-up reminder", font_name=FONT_SEMIBOLD, font_size=sp(12.5), color=INK,
                             size_hint_y=None, height=dp(19)))
        if self.status == "New Convert":
            helper = "We'll remind you in 3 days at 10:00 AM to check in."
        else:
            helper = "We'll remind you in 2 days at 10:00 AM to thank them for visiting."
        texts.add_widget(WrapLabel(text=helper, font_size=sp(11.2), color=MUTED))
        row.add_widget(texts)
        switch = ToggleSwitch(active=self.followup)
        switch.bind(active=lambda inst, val: setattr(self, "followup", bool(val)))
        row.add_widget(switch)
        card.add_widget(row)
        self._followup_holder.add_widget(card)

    def _refresh_date_fields(self):
        if self.joined_date:
            self.joined_field.text = self.joined_date.strftime("%a, %d %b %Y")
            self.joined_field.text_color = INK
        else:
            self.joined_field.text = "Choose a date"
            self.joined_field.text_color = MUTED_LIGHT
        if self.birthday:
            self.birthday_field.text = self.birthday.strftime("%d %B %Y")
            self.birthday_field.text_color = INK
        else:
            self.birthday_field.text = "Not set"
            self.birthday_field.text_color = MUTED_LIGHT

    def _pick_joined(self, *_):
        date_time_dialog(initial=self.joined_date or date.today(), include_time=False, allow_clear=False,
                         title="Joined date", on_apply=self._apply_joined)

    def _apply_joined(self, value):
        if value:
            self.joined_date = value
            self._refresh_date_fields()

    def _pick_birthday(self, *_):
        initial = self.birthday or date(1990, 1, 1)
        date_time_dialog(initial=initial, include_time=False, allow_clear=True, title="Birthday",
                         on_apply=self._apply_birthday)

    def _apply_birthday(self, value):
        self.birthday = value
        self._refresh_date_fields()

    def _show_error(self, message):
        self._error_holder.clear_widgets()
        self._error_holder.add_widget(banner("error_outline", message, DANGER_DARK, DANGER_SOFT))
        Clock.schedule_once(lambda *_: setattr(self.scroll, "scroll_y", 1), 0)

    @staticmethod
    def _valid_email(email):
        if "@" not in email:
            return False
        local, _, domain = email.partition("@")
        return bool(local) and "." in domain and not domain.startswith(".") and not domain.endswith(".")

    def _save(self, *_):
        self._error_holder.clear_widgets()
        full_name = self.name_input.text.strip()
        if not full_name:
            self._show_error("Please enter the member's full name.")
            self.name_input.focus = True
            return
        email = self.email_input.text.strip()
        if email and not self._valid_email(email):
            self._show_error("Enter a valid email address, or leave the field blank.")
            self.email_input.focus = True
            return
        if not self.joined_date:
            self._show_error("Please choose the date this person joined.")
            return
        data = {
            "full_name": full_name,
            "phone": self.phone_input.text.strip(),
            "email": email,
            "address": self.address_input.text.strip(),
            "status": self.status,
            "joined_date": self.joined_date,
            "birthday": self.birthday,
            "notes": self.notes_input.text.strip(),
        }
        if self.member_id:
            self.db.update_member(self.member_id, data)
            self.scheduler.sync_all()
            self.app.pop_screen()
            show_toast("Member details updated.")
            return

        new_id = self.db.create_member(data)
        created_followup = False
        if self.followup and self.status in ("New Convert", "Visitor"):
            if self.status == "New Convert":
                due = datetime.combine(date.today() + timedelta(days=3), time(10, 0))
                title = "Follow up with %s" % first_name(full_name)
                notes = "Check in, pray together, and help them feel at home."
                category = "Follow-up"
            else:
                due = datetime.combine(date.today() + timedelta(days=2), time(10, 0))
                title = "Thank %s for visiting" % first_name(full_name)
                notes = "Thank them for worshiping with us and see how you can serve them."
                category = "Follow-up"
            self.db.create_reminder({
                "title": title, "notes": notes, "category": category, "due_at": due, "repeat": "none",
                "member_id": new_id,
            })
            created_followup = True
        self.scheduler.sync_all()
        self.app.pop_screen()
        if created_followup:
            show_toast("Member added. Follow-up reminder set.")
        else:
            show_toast("Member added to your church family.")

    def _confirm_delete(self):
        name = self.name_input.text.strip() or "this member"
        confirm_dialog(
            "Delete member?",
            "This permanently removes %s, their care logs, attendance marks, and giving records. Linked reminders stay, but are no longer linked." % name,
            "Delete member", danger=True, icon_name="delete_outline", on_confirm=self._delete_member,
        )

    def _delete_member(self):
        self.db.delete_member(self.member_id)
        self.scheduler.sync_all()
        self.app.show_tab("members")
        show_toast("Member removed.")
