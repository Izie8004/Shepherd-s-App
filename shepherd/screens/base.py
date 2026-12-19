"""Shared screen scaffolding."""

from kivy.app import App
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView

from ..models import fmt_date_long, fmt_money, greeting, now_local
from ..theme import (
    ACCENT_DARK, BG, FONT_BOLD, FONT_EXTRABOLD, FONT_MEDIUM, FONT_SEMIBOLD, INK, INK_SOFT, LINE,
    MUTED, PRIMARY, PRIMARY_SOFT, PRIMARY_TINT, SURFACE, TRANSPARENT, WHITE,
)
from ..widgets import (
    IconButton, PillButton, Txt, WrapLabel, flexible, hbox, vbox,
)


class BaseScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*BG)
            self._bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync_bg, size=self._sync_bg)

    def _sync_bg(self, *_):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

    @property
    def app(self):
        return App.get_running_app()

    @property
    def db(self):
        return self.app.db

    @property
    def scheduler(self):
        return self.app.scheduler

    @property
    def settings(self):
        return self.db.settings()

    def symbol(self):
        return self.settings.get("currency", "$") or "$"

    def money(self, amount):
        return fmt_money(amount, self.symbol())

    def on_pre_enter(self, *args):
        self.refresh()

    def refresh(self):
        pass


def root_scroll(padding=None, spacing=14):
    scroll = ScrollView(bar_width=0, do_scroll_x=False)
    content = vbox(spacing=spacing, padding=padding if padding is not None else [dp(18), dp(8), dp(18), dp(28)])
    content.size_hint_y = None
    content.bind(minimum_height=content.setter("height"))
    scroll.add_widget(content)
    scroll.bind(width=lambda inst, value: setattr(content, "width", value))
    return scroll, content


class PageHeader(BoxLayout):
    def __init__(self, title="", subtitle="", on_back=None, right=None, **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(60), padding=[dp(8), dp(6), dp(14), dp(4)],
                         spacing=dp(4), **kwargs)
        if on_back is not None:
            back = IconButton("arrow_back", size=42, icon_size=23, bg_color=TRANSPARENT, fg_color=INK)
            back.bind(on_release=lambda *_: on_back())
            self.add_widget(back)
        else:
            self.padding = [dp(18), dp(6), dp(14), dp(4)]
        texts = vbox(spacing=0)
        texts.size_hint_x = 1
        self.title_label = Txt(text=title, font_name=FONT_BOLD, font_size=sp(18.5), color=INK, size_hint_y=None,
                               height=dp(26), shorten=True, shorten_from="right", halign="left", valign="middle")
        self.title_label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], dp(26))))
        self.subtitle_label = Txt(text=subtitle or "", font_name=FONT_MEDIUM, font_size=sp(11.5), color=MUTED,
                                  size_hint_y=None, height=dp(16), shorten=True, shorten_from="right",
                                  halign="left", valign="middle")
        self.subtitle_label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], dp(16))))
        texts.add_widget(self.title_label)
        texts.add_widget(self.subtitle_label)
        self.add_widget(texts)
        if right is not None:
            self.add_widget(right)

    def set_text(self, title, subtitle=""):
        self.title_label.text = title
        self.subtitle_label.text = subtitle or ""


class BottomBar(BoxLayout):
    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(74))
        kwargs.setdefault("padding", [dp(18), dp(11), dp(18), dp(13)])
        super().__init__(orientation="horizontal", **kwargs)
        with self.canvas.before:
            Color(*SURFACE)
            self._bg = Rectangle(pos=self.pos, size=self.size)
            Color(*LINE)
            self._line = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync_bar, size=self._sync_bar)
        self._sync_bar()

    def _sync_bar(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._line.pos = (self.x, self.top - dp(1))
        self._line.size = (self.width, dp(1))


def build_form_base(screen, save_text="Save", save_icon="check", on_save=None):
    root = BoxLayout(orientation="vertical")
    header = PageHeader(on_back=lambda: screen.app.pop_screen())
    scroll, content = root_scroll(padding=[dp(18), dp(6), dp(18), dp(24)], spacing=dp(14))
    bar = BottomBar()
    save_btn = PillButton(text=save_text, icon_name=save_icon, label_size=14, fixed_height=48)
    if on_save is not None:
        save_btn.bind(on_release=on_save)
    bar.add_widget(save_btn)
    root.add_widget(header)
    root.add_widget(scroll)
    root.add_widget(bar)
    screen.add_widget(root)
    return root, scroll, content, header, save_btn


def tab_header(title, subtitle, right=None, top_padding=dp(4)):
    row = hbox(spacing=10)
    texts = vbox(spacing=2)
    texts.size_hint_x = 1
    title_lbl = Txt(text=title, font_name=FONT_EXTRABOLD, font_size=sp(24), color=INK, size_hint_y=None, height=dp(33),
                    halign="left", valign="middle")
    title_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], dp(33))))
    texts.add_widget(title_lbl)
    texts.add_widget(WrapLabel(text=subtitle, font_size=sp(12.5), color=MUTED))
    row.add_widget(texts)
    if right is not None:
        row.add_widget(right)
    return row


def error_banner(label):
    card = BoxLayout(size_hint_y=None, orientation="horizontal")
    return label


def make_chip_row(options, selected, on_select, spacing=8):
    """Horizontal scrolling row of single-select chips. Returns (scroll, chip_map)."""
    from ..widgets import Chip
    scroll = ScrollView(size_hint_y=None, height=dp(40), do_scroll_y=False, bar_width=0)
    row = hbox(spacing=spacing, padding=[0, dp(2), 0, dp(2)])
    row.bind(minimum_width=row.setter("width"))
    chips = {}
    for key, text in options:
        chip = Chip(text=text, selected=(key == selected))
        chip.bind(on_release=lambda inst, k=key: on_select(k))
        chips[key] = chip
        row.add_widget(chip)
    scroll.add_widget(row)
    return scroll, chips
