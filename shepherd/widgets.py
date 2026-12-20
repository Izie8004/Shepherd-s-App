"""Reusable visual building blocks for Shepherd's Desk."""

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.lang.parser import global_idmap
from kivy.metrics import dp, sp
from kivy.properties import (
    BooleanProperty,
    ListProperty,
    NumericProperty,
    StringProperty,
)
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button, ButtonBehavior
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from . import theme as _theme
from .icons import icon
from .models import initials
from .theme import (
    ACCENT, ACCENT_DARK, ACCENT_SOFT, BG, DANGER, DANGER_SOFT, FONT_BOLD, FONT_EXTRABOLD,
    FONT_MEDIUM, FONT_REGULAR, FONT_SEMIBOLD, HERO_BG, ICON_FONT, INFO, INFO_SOFT, INK, INK_SOFT,
    LINE, LINE_DARK, MUTED, MUTED_LIGHT, NEUTRAL_SOFT, PRIMARY, PRIMARY_DARK, PRIMARY_MID,
    PRIMARY_SOFT, PRIMARY_TINT, PURPLE, PURPLE_SOFT, SUCCESS, SUCCESS_SOFT, SURFACE,
    SURFACE_ALT, TOAST_BG, TRANSPARENT, WHITE, avatar_colors, with_alpha,
)

KV = """
<Card>:
    orientation: 'vertical'
    size_hint_y: None
    padding: dp(16)
    spacing: dp(10)
    height: self.minimum_height if self.auto_height else self.fixed_height
    canvas.before:
        Color:
            rgba: (0.05, 0.12, 0.11, 0.05) if self.shadow else (0, 0, 0, 0)
        RoundedRectangle:
            pos: self.x, self.y - dp(3)
            size: self.width, self.height
            radius: [dp(self.radius)]
        Color:
            rgba: self.bg_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(self.radius)]
        Color:
            rgba: self.border_color
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, dp(self.radius))
            width: dp(0.8)

<TouchCard>:
    canvas.after:
        Color:
            rgba: 0, 0, 0, 0.035 if self.state == 'down' else 0
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(self.radius)]

<HeroCard>:
    orientation: 'vertical'
    size_hint_y: None
    padding: dp(20)
    spacing: dp(12)
    height: self.minimum_height
    canvas.before:
        Color:
            rgba: 0.05, 0.12, 0.11, 0.10
        RoundedRectangle:
            pos: self.x, self.y - dp(5)
            size: self.width, self.height
            radius: [dp(self.radius)]
        Color:
            rgba: self.bg_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(self.radius)]
        Color:
            rgba: 1, 1, 1, 0.055
        Ellipse:
            pos: self.right - dp(118), self.top - dp(108)
            size: dp(96), dp(96)
        Color:
            rgba: 1, 1, 1, 0.045
        Ellipse:
            pos: self.right - dp(54), self.top - dp(46)
            size: dp(44), dp(44)

<Avatar>:
    orientation: 'vertical'
    size_hint: None, None
    size: dp(self.diameter), dp(self.diameter)
    canvas.before:
        Color:
            rgba: self.bg_color
        Ellipse:
            pos: self.pos
            size: self.size
    Txt:
        text: root.glyph
        font_name: FONT_BOLD
        font_size: sp(root.font_size)
        color: root.fg_color
        halign: 'center'
        valign: 'middle'
        text_size: self.size

<IconBadge>:
    orientation: 'vertical'
    size_hint: None, None
    size: dp(self.diameter), dp(self.diameter)
    canvas.before:
        Color:
            rgba: self.bg_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(self.radius)]
    Icon:
        text: root.glyph
        font_size: sp(root.icon_size)
        color: root.fg_color

<AppButton>:
    background_normal: ''
    background_down: ''
    background_color: 0, 0, 0, 0
    color: self.fg_color if not self.disabled else [self.fg_color[0], self.fg_color[1], self.fg_color[2], 0.45]
    font_name: FONT_BOLD
    font_size: sp(13)
    halign: 'center'
    valign: 'middle'
    size_hint_y: None
    height: dp(self.fixed_height) if self.fixed_height > 0 else dp(48)
    canvas.before:
        Color:
            rgba: self.bg_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(self.radius)]
        Color:
            rgba: self.border_color
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, dp(self.radius))
            width: dp(self.border_width)
        Color:
            rgba: 0, 0, 0, 0.07 if self.state == 'down' else 0
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(self.radius)]

<Chip>:
    orientation: 'horizontal'
    size_hint: None, None
    height: dp(36)
    padding: dp(14), 0, dp(14), 0
    width: self.minimum_width
    canvas.before:
        Color:
            rgba: PRIMARY if self.selected else SURFACE
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(18)]
        Color:
            rgba: PRIMARY if self.selected else LINE
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, dp(18))
            width: dp(1)
    Txt:
        text: root.text
        font_name: FONT_SEMIBOLD if root.selected else FONT_MEDIUM
        font_size: sp(12.5)
        color: WHITE if root.selected else INK_SOFT
        size_hint: None, None
        size: self.texture_size
        pos_hint: {'center_y': 0.5}

<NavButton>:
    orientation: 'vertical'
    size_hint_y: 1
    padding: dp(4), dp(8), dp(4), dp(6)
    spacing: dp(2)
    canvas.before:
        Color:
            rgba: self.active_bg if self.active else (0, 0, 0, 0)
        RoundedRectangle:
            pos: self.x + dp(13), self.y + dp(6)
            size: self.width - dp(26), self.height - dp(12)
            radius: [dp(16)]
    Icon:
        text: root.glyph
        font_size: sp(22)
        color: PRIMARY if root.active else MUTED
        size_hint_y: None
        height: dp(24)
    Txt:
        text: root.label
        font_name: FONT_BOLD if root.active else FONT_MEDIUM
        font_size: sp(10.5)
        color: PRIMARY if root.active else MUTED
        size_hint_y: None
        height: dp(16)
        halign: 'center'
        valign: 'middle'
        text_size: self.size

<AppInput>:
    background_normal: ''
    background_active: ''
    background_color: 0, 0, 0, 0
    foreground_color: INK
    cursor_color: PRIMARY
    hint_text_color: MUTED_LIGHT
    font_name: FONT_REGULAR
    font_size: sp(14)
    padding: dp(13), dp(12), dp(13), dp(12)
    size_hint_y: None
    height: dp(self.input_height) if self.input_height > 0 else (dp(104) if self.multiline else dp(48))
    canvas.before:
        Color:
            rgba: self.bg_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(self.radius)]
        Color:
            rgba: self.focus_border if self.focus else self.border_color
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, dp(self.radius))
            width: dp(1.4) if self.focus else dp(1)
        Color:
            rgba: self.disabled_foreground_color if self.disabled else (self.hint_text_color if not self.text else self.foreground_color)
    canvas.after:
        Color:
            rgba: self.cursor_color if (self.focus and not self._cursor_blink) else (0, 0, 0, 0)
        Rectangle:
            pos: self._cursor_visual_pos
            size: self.cursor_width, -self._cursor_visual_height

<SearchField>:
    orientation: 'horizontal'
    size_hint_y: None
    height: dp(48)
    padding: dp(13), 0, dp(10), 0
    spacing: dp(6)
    canvas.before:
        Color:
            rgba: SURFACE
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]
        Color:
            rgba: LINE
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, dp(14))
            width: dp(1)
    Icon:
        text: icon('search')
        font_size: sp(21)
        color: MUTED
        size_hint_x: None
        width: dp(22)
        size_hint_y: 1
    TextInput:
        id: inp
        hint_text: root.hint_text
        background_normal: ''
        background_active: ''
        background_color: 0, 0, 0, 0
        foreground_color: INK
        cursor_color: PRIMARY
        hint_text_color: MUTED_LIGHT
        font_name: FONT_REGULAR
        font_size: sp(14)
        multiline: False
        write_tab: False
        padding: 0, dp(13), 0, 0

<PickerField>:
    orientation: 'horizontal'
    size_hint_y: None
    height: dp(48)
    padding: dp(13), 0, dp(10), 0
    spacing: dp(8)
    canvas.before:
        Color:
            rgba: self.bg_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(self.radius)]
        Color:
            rgba: self.border_color
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, dp(self.radius))
            width: dp(1)
    Icon:
        text: root.glyph
        font_size: sp(20)
        color: MUTED
        size_hint_x: None
        width: dp(21)
        size_hint_y: 1
    Txt:
        text: root.text
        color: root.text_color
        font_size: sp(14)
        font_name: FONT_MEDIUM
        size_hint_x: 1
        size_hint_y: 1
        halign: 'left'
        valign: 'middle'
        shorten: True
        shorten_from: 'right'
        text_size: self.size
    Icon:
        text: icon('expand_more')
        font_size: sp(21)
        color: MUTED_LIGHT
        size_hint_x: None
        width: dp(21)
        size_hint_y: 1

<DayCell>:
    orientation: 'horizontal'
    canvas.before:
        Color:
            rgba: PRIMARY if self.selected else ((0, 0, 0, 0) if not self.is_today else PRIMARY_TINT)
        RoundedRectangle:
            pos: self.x + dp(3), self.y + dp(3)
            size: self.width - dp(6), self.height - dp(6)
            radius: [dp(10)]
        Color:
            rgba: (0, 0, 0, 0) if not self.is_today else PRIMARY
        Line:
            rounded_rectangle: (self.x + dp(3), self.y + dp(3), self.width - dp(6), self.height - dp(6), dp(10))
            width: dp(1.2)
    Txt:
        text: root.day_text
        font_name: FONT_BOLD if (root.selected or root.is_today) else FONT_MEDIUM
        font_size: sp(12.5)
        color: WHITE if root.selected else (MUTED_LIGHT if root.muted else INK)
        halign: 'center'
        valign: 'middle'
        text_size: self.size
"""


# Typography ----------------------------------------------------------------
class Txt(Label):
    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", FONT_REGULAR)
        kwargs.setdefault("color", INK)
        kwargs.setdefault("font_size", sp(14))
        auto_align = "text_size" not in kwargs and kwargs.get("halign", "left") == "left"
        super().__init__(**kwargs)
        if auto_align:
            self.halign = "left"
            self.bind(size=self._fit_text_width)
            self._fit_text_width()

    def _fit_text_width(self, *_):
        # Labels that size themselves to their texture (chips, buttons) must keep an unconstrained text area.
        if self.size_hint_x is None or self.size_hint_x == 0:
            if list(self.text_size) != [None, None]:
                self.text_size = (None, None)
            return
        width = max(0, self.width)
        if list(self.text_size) != [width, None]:
            self.text_size = (width, None)


class WrapLabel(Txt):
    """A left-aligned label that wraps and reports its own height."""

    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("halign", "left")
        kwargs.setdefault("valign", "top")
        super().__init__(**kwargs)
        self.bind(width=self._sync_width, texture_size=self._sync_height)
        self._sync_width()

    def _sync_width(self, *_):
        self.text_size = (max(0, self.width), None)
        self.height = self.texture_size[1]

    def _sync_height(self, *_):
        self.height = self.texture_size[1]


class Icon(Label):
    def __init__(self, **kwargs):
        kwargs.setdefault("font_name", ICON_FONT)
        kwargs.setdefault("color", INK)
        kwargs.setdefault("font_size", sp(20))
        kwargs.setdefault("halign", "center")
        kwargs.setdefault("valign", "middle")
        kwargs.setdefault("markup", False)
        super().__init__(**kwargs)
        self.bind(size=self._sync)
        self._sync()

    def _sync(self, *_):
        self.text_size = self.size


# Small helpers -------------------------------------------------------------
def _pad4(padding):
    if padding is None:
        return [0, 0, 0, 0]
    if isinstance(padding, (int, float)):
        return [dp(padding)] * 4
    return [dp(v) for v in padding]


def vbox(spacing=10, padding=None, auto=True, **kwargs):
    kwargs.setdefault("spacing", dp(spacing))
    kwargs.setdefault("padding", _pad4(padding))
    if auto:
        kwargs.setdefault("size_hint_y", None)
    box = BoxLayout(orientation="vertical", **kwargs)
    if auto:
        box.height = 0
        box.bind(minimum_height=box.setter("height"))
    return box


def hbox(spacing=10, padding=None, auto=True, **kwargs):
    kwargs.setdefault("spacing", dp(spacing))
    kwargs.setdefault("padding", _pad4(padding))
    if auto:
        kwargs.setdefault("size_hint_y", None)
    box = BoxLayout(orientation="horizontal", **kwargs)
    if auto:
        box.height = 0
        box.bind(minimum_height=box.setter("height"))
    return box


def flexible(width=True, height=False):
    """A blank widget that takes up remaining space in a row or column."""
    return Widget(size_hint_x=1 if width else None, size_hint_y=1 if height else None,
                  height=0 if not height else 0)


def one_line(text, font_size=12, color=None, font_name=None, height=18, **kwargs):
    """A single-line label that shortens with an ellipsis when it runs out of room."""
    lbl = Txt(
        text=text, font_size=sp(font_size), color=color if color is not None else MUTED,
        font_name=font_name or FONT_MEDIUM, size_hint_y=None, height=dp(height), shorten=True,
        shorten_from="right", halign="left", **kwargs
    )
    lbl.bind(width=lambda inst, val: setattr(inst, "text_size", (val, None)))
    return lbl


def section_header(title, action_text=None, on_action=None, subtitle=None):
    row = hbox(spacing=8)
    texts = vbox(spacing=1)
    title_lbl = Txt(text=title, font_name=FONT_EXTRABOLD, font_size=sp(16.5), color=INK, size_hint_y=None, height=dp(24),
                    halign="left", valign="middle")
    title_lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], dp(24))))
    texts.add_widget(title_lbl)
    if subtitle:
        texts.add_widget(WrapLabel(text=subtitle, font_size=sp(12), color=MUTED))
    texts.size_hint_x = 1
    row.add_widget(texts)
    if action_text:
        btn = PillButton(
            text=action_text, icon_name=None, label_size=12, bg_color=PRIMARY_SOFT, fg_color=PRIMARY,
            fixed_height=32, radius=16, size_hint=(None, None),
        )
        btn.bind(on_release=lambda *_: on_action() if on_action else None)
        btn.width = dp(8 + len(action_text) * 7 + 18)
        btn.padding = [dp(10), 0, dp(10), 0]
        row.add_widget(btn)
    return row


# Core widgets --------------------------------------------------------------
class Card(BoxLayout):
    bg_color = ListProperty(SURFACE)
    border_color = ListProperty(LINE)
    radius = NumericProperty(18)
    auto_height = BooleanProperty(True)
    fixed_height = NumericProperty(0)
    shadow = BooleanProperty(True)

    def __init__(self, **kwargs):
        kwargs.setdefault("padding", dp(16))
        kwargs.setdefault("spacing", dp(10))
        super().__init__(**kwargs)


class TouchCard(ButtonBehavior, Card):
    pass


class HeroCard(BoxLayout):
    bg_color = ListProperty(HERO_BG)
    radius = NumericProperty(24)

    def __init__(self, **kwargs):
        kwargs.setdefault("padding", dp(20))
        kwargs.setdefault("spacing", dp(12))
        super().__init__(**kwargs)


class Avatar(BoxLayout):
    glyph = StringProperty("?")
    diameter = NumericProperty(44)
    font_size = NumericProperty(15)
    bg_color = ListProperty(PRIMARY_SOFT)
    fg_color = ListProperty(PRIMARY)

    def __init__(self, name="", diameter=44, **kwargs):
        bg, fg = avatar_colors(name)
        kwargs.setdefault("glyph", initials(name))
        kwargs.setdefault("diameter", diameter)
        kwargs.setdefault("font_size", max(11, diameter * 0.34))
        kwargs.setdefault("bg_color", bg)
        kwargs.setdefault("fg_color", fg)
        super().__init__(**kwargs)


class IconBadge(BoxLayout):
    glyph = StringProperty("")
    diameter = NumericProperty(40)
    icon_size = NumericProperty(20)
    radius = NumericProperty(13)
    bg_color = ListProperty(PRIMARY_SOFT)
    fg_color = ListProperty(PRIMARY)

    def __init__(self, name="notifications", diameter=40, icon_size=None, radius=None, bg_color=None, fg_color=None, **kwargs):
        kwargs.setdefault("glyph", icon(name))
        kwargs.setdefault("diameter", diameter)
        kwargs.setdefault("icon_size", diameter * 0.5 if icon_size is None else icon_size)
        kwargs.setdefault("radius", diameter * 0.34 if radius is None else radius)
        if bg_color is not None:
            kwargs.setdefault("bg_color", bg_color)
        if fg_color is not None:
            kwargs.setdefault("fg_color", fg_color)
        super().__init__(**kwargs)


class AppButton(Button):
    bg_color = ListProperty(PRIMARY)
    fg_color = ListProperty(WHITE)
    border_color = ListProperty(TRANSPARENT)
    radius = NumericProperty(14)
    border_width = NumericProperty(1)
    fixed_height = NumericProperty(0)

    def __init__(self, **kwargs):
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_down", "")
        kwargs.setdefault("background_color", [0, 0, 0, 0])
        kwargs.setdefault("font_name", FONT_BOLD)
        kwargs.setdefault("font_size", sp(13))
        super().__init__(**kwargs)


class IconButton(AppButton):
    def __init__(self, name, size=40, icon_size=20, bg_color=None, fg_color=None, **kwargs):
        kwargs.setdefault("text", icon(name))
        kwargs.setdefault("font_name", ICON_FONT)
        kwargs.setdefault("font_size", sp(icon_size))
        kwargs.setdefault("fixed_height", size)
        kwargs.setdefault("size_hint", (None, None))
        kwargs.setdefault("size", (dp(size), dp(size)))
        kwargs.setdefault("width", dp(size))
        kwargs.setdefault("radius", size / 2.0)
        if bg_color is not None:
            kwargs.setdefault("bg_color", bg_color)
        if fg_color is not None:
            kwargs.setdefault("fg_color", fg_color)
        super().__init__(**kwargs)


class PillButton(AppButton):
    """A rounded button with a Material icon and a Manrope label."""

    def __init__(self, text="", icon_name=None, label_size=13, **kwargs):
        super().__init__(text="", **kwargs)
        self._label_text = text
        self._icon_name = icon_name
        self._label_size = label_size
        self._build_content()
        self.bind(fg_color=self._sync_colors, disabled=self._sync_colors)

    def _build_content(self):
        holder = AnchorLayout(anchor_x="center", anchor_y="center", size_hint=(None, None), size=self.size, pos=self.pos)
        box = BoxLayout(orientation="horizontal", size_hint=(None, None), spacing=dp(7), height=dp(max(24, self._label_size + 11)))
        box.bind(minimum_width=box.setter("width"))
        self._icon_label = None
        if self._icon_name:
            self._icon_label = Icon(
                text=icon(self._icon_name), font_size=sp(self._label_size + 4), color=self.fg_color,
                size_hint=(None, None), size=(dp(self._label_size + 8), dp(self._label_size + 8)),
                pos_hint={"center_y": 0.5},
            )
            box.add_widget(self._icon_label)
        self._text_label = Txt(
            text=self._label_text, font_name=FONT_BOLD, font_size=sp(self._label_size), color=self.fg_color,
            size_hint=(None, None), pos_hint={"center_y": 0.5},
        )
        self._text_label.bind(texture_size=lambda inst, sz: setattr(inst, "size", (sz[0], sz[1])))
        self._text_label.size = self._text_label.texture_size
        box.add_widget(self._text_label)
        holder.add_widget(box)
        self._holder = holder
        self.add_widget(holder)
        self.bind(pos=self._sync_holder, size=self._sync_holder)
        self._sync_holder()

    def _sync_holder(self, *_):
        self._holder.pos = self.pos
        self._holder.size = self.size

    def _sync_colors(self, *_):
        color = self.fg_color if not self.disabled else with_alpha(self.fg_color, 0.45)
        self._text_label.color = color
        if self._icon_label is not None:
            self._icon_label.color = color


class Chip(ButtonBehavior, BoxLayout):
    text = StringProperty("")
    selected = BooleanProperty(False)

    def __init__(self, text="", selected=False, **kwargs):
        kwargs.setdefault("text", text)
        kwargs.setdefault("selected", selected)
        super().__init__(**kwargs)


class Badge(BoxLayout):
    """A small non-clickable status pill with optional icon."""

    def __init__(self, text="", fg_color=None, bg_color=None, icon_name=None, font_size=11, height=26, **kwargs):
        super().__init__(orientation="horizontal", size_hint=(None, None), height=dp(height), spacing=dp(4), **kwargs)
        self.padding = [dp(9) if icon_name else dp(10), 0, dp(10), 0]
        self._bg = bg_color if bg_color is not None else PRIMARY_SOFT
        self._fg = fg_color if fg_color is not None else PRIMARY
        with self.canvas.before:
            self._bg_color = Color(*self._bg)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(height / 2.0)])
        self.bind(pos=self._sync_bg, size=self._sync_bg, minimum_width=self.setter("width"))
        if icon_name:
            ic = Icon(text=icon(icon_name), font_size=sp(font_size + 3), color=self._fg, size_hint=(None, None),
                      size=(dp(font_size + 4), dp(font_size + 4)), pos_hint={"center_y": 0.5})
            self.add_widget(ic)
        lbl = Txt(text=text, font_name=FONT_SEMIBOLD, font_size=sp(font_size), color=self._fg, size_hint=(None, None),
                  pos_hint={"center_y": 0.5})
        lbl.bind(texture_size=lambda inst, sz: setattr(inst, "size", (sz[0], sz[1])))
        lbl.size = lbl.texture_size
        self.add_widget(lbl)
        self.width = self.minimum_width

    def _sync_bg(self, *_):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bg_rect.radius = [dp(self.height / 2.0)]


class Divider(Widget):
    def __init__(self, color=None, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(1))
        super().__init__(**kwargs)
        with self.canvas:
            self._color = Color(*(color if color is not None else LINE))
            self._rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size


class ProgressBar(Widget):
    value = NumericProperty(0)
    fg_color = ListProperty(PRIMARY)
    bg_color = ListProperty(LINE)

    def __init__(self, value=0, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(8))
        super().__init__(**kwargs)
        self.value = max(0.0, min(1.0, float(value)))
        with self.canvas.before:
            self._bg_color = Color(*self.bg_color)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(self.height / 2.0)])
            self._fg_color = Color(*self.fg_color)
            self._fg_rect = RoundedRectangle(pos=self.pos, size=(0, self.height), radius=[dp(self.height / 2.0)])
        self.bind(pos=self._draw, size=self._draw, value=self._draw, fg_color=self._draw, bg_color=self._draw)
        self._draw()

    def _draw(self, *_):
        self._bg_color.rgba = self.bg_color
        self._fg_color.rgba = self.fg_color
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bg_rect.radius = [dp(self.height / 2.0)]
        fill = max(0.0, min(1.0, float(self.value)))
        width = max(dp(8), self.width * fill) if fill > 0 else 0
        self._fg_rect.pos = self.pos
        self._fg_rect.size = (width, self.height)
        self._fg_rect.radius = [dp(self.height / 2.0)]


class ToggleSwitch(ButtonBehavior, Widget):
    active = BooleanProperty(False)
    active_bg = ListProperty(PRIMARY)
    inactive_bg = ListProperty(LINE_DARK)
    knob_color = ListProperty(WHITE)

    def __init__(self, active=False, **kwargs):
        kwargs.setdefault("size_hint", (None, None))
        kwargs.setdefault("size", (dp(46), dp(26)))
        super().__init__(**kwargs)
        self.active = active
        with self.canvas.before:
            self._track_color = Color(*self.inactive_bg)
            self._track = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(13)])
            self._knob_color = Color(*self.knob_color)
            self._knob = Ellipse(pos=self.pos, size=(dp(20), dp(20)))
        self.bind(pos=self._draw, size=self._draw, active=self._draw, active_bg=self._draw,
                  inactive_bg=self._draw, knob_color=self._draw, on_release=self._toggle)
        self._draw()

    def _toggle(self, *_):
        self.active = not self.active

    def _draw(self, *_):
        self._track_color.rgba = self.active_bg if self.active else self.inactive_bg
        self._track.pos = self.pos
        self._track.size = self.size
        self._track.radius = [dp(self.height / 2.0)]
        knob = self.height - dp(6)
        x = self.right - knob - dp(3) if self.active else self.x + dp(3)
        self._knob_color.rgba = self.knob_color
        self._knob.pos = (x, self.y + dp(3))
        self._knob.size = (knob, knob)


class AppInput(TextInput):
    bg_color = ListProperty(SURFACE)
    border_color = ListProperty(LINE)
    focus_border = ListProperty(PRIMARY)
    radius = NumericProperty(12)
    input_height = NumericProperty(0)

    def __init__(self, **kwargs):
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_active", "")
        kwargs.setdefault("background_color", [0, 0, 0, 0])
        kwargs.setdefault("foreground_color", INK)
        kwargs.setdefault("cursor_color", PRIMARY)
        kwargs.setdefault("hint_text_color", MUTED_LIGHT)
        kwargs.setdefault("font_name", FONT_REGULAR)
        kwargs.setdefault("font_size", sp(14))
        kwargs.setdefault("padding", [dp(13), dp(12), dp(13), dp(12)])
        kwargs.setdefault("write_tab", False)
        kwargs.setdefault("multiline", False)
        super().__init__(**kwargs)


class SearchField(BoxLayout):
    hint_text = StringProperty("Search")

    def __init__(self, hint_text="Search", on_text_change=None, **kwargs):
        kwargs.setdefault("hint_text", hint_text)
        super().__init__(**kwargs)
        if on_text_change:
            self.bind(on_text_change=on_text_change) if hasattr(self, "on_text_change") else None
            self.input.bind(text=lambda inst, value: on_text_change(value))

    @property
    def input(self):
        return self.ids.inp


class PickerField(ButtonBehavior, BoxLayout):
    text = StringProperty("")
    glyph = StringProperty("")
    text_color = ListProperty(INK)
    bg_color = ListProperty(SURFACE)
    border_color = ListProperty(LINE)
    radius = NumericProperty(12)

    def __init__(self, text="", glyph="expand_more", on_release=None, **kwargs):
        kwargs.setdefault("text", text)
        kwargs.setdefault("glyph", icon(glyph))
        super().__init__(**kwargs)


class DayCell(ButtonBehavior, BoxLayout):
    day_text = StringProperty("")
    selected = BooleanProperty(False)
    is_today = BooleanProperty(False)
    muted = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)


class NavButton(ButtonBehavior, BoxLayout):
    glyph = StringProperty("")
    label = StringProperty("")
    active = BooleanProperty(False)
    active_bg = ListProperty(PRIMARY_SOFT)

    def __init__(self, icon_name="", label="", active=False, **kwargs):
        kwargs.setdefault("glyph", icon(icon_name))
        kwargs.setdefault("label", label)
        kwargs.setdefault("active", active)
        super().__init__(**kwargs)


# Make theme constants and icon() visible inside KV expressions.
for _name in dir(_theme):
    if _name.isupper():
        global_idmap[_name] = getattr(_theme, _name)
global_idmap["icon"] = icon

for _cls in (Txt, WrapLabel, Icon, Card, TouchCard, HeroCard, Avatar, IconBadge, AppButton, IconButton, PillButton,
             Chip, Badge, Divider, ProgressBar, ToggleSwitch, AppInput, SearchField, PickerField, DayCell, NavButton):
    Factory.register(_cls.__name__, cls=_cls)

Builder.load_string(KV, filename="shepherds_widgets.kv")


# Composite helpers ---------------------------------------------------------
def empty_state(icon_name, title, message, button_text=None, on_button=None, compact=False):
    card = Card(padding=dp(22) if not compact else dp(18), spacing=dp(8))
    card.add_widget(IconBadge(icon_name, diameter=58 if not compact else 48, bg_color=PRIMARY_SOFT, fg_color=PRIMARY,
                              radius=29 if not compact else 24))
    card.add_widget(Txt(text=title, font_name=FONT_BOLD, font_size=sp(15.5), color=INK, size_hint_y=None, height=dp(24)))
    card.add_widget(WrapLabel(text=message, font_size=sp(12.5), color=MUTED))
    if button_text and on_button:
        btn = PillButton(text=button_text, icon_name="add", label_size=13, fixed_height=42,
                         size_hint=(None, None))
        btn.bind(on_release=lambda *_: on_button())
        btn.width = dp(30 + len(button_text) * 7.4 + 24)
        card.add_widget(btn)
    return card


def banner(icon_name, text, fg_color, bg_color, action_text=None, on_action=None):
    card = Card(bg_color=bg_color, border_color=TRANSPARENT, shadow=False, padding=[dp(12), dp(10), dp(12), dp(10)],
                spacing=dp(8), radius=14)
    row = hbox(spacing=8)
    row.add_widget(IconBadge(icon_name, diameter=32, icon_size=17, radius=10, bg_color=with_alpha(fg_color, 0.12), fg_color=fg_color))
    lbl = WrapLabel(text=text, font_size=sp(12), color=fg_color, font_name=FONT_MEDIUM)
    lbl.size_hint_x = 1
    row.add_widget(lbl)
    if action_text and on_action:
        btn = PillButton(text=action_text, icon_name=None, label_size=11.5, bg_color=fg_color, fg_color=WHITE,
                         fixed_height=30, radius=15, size_hint=(None, None))
        btn.bind(on_release=lambda *_: on_action() if on_action else None)
        btn.width = dp(8 + len(action_text) * 6.6 + 18)
        row.add_widget(btn)
    card.add_widget(row)
    return card


def form_field(label_text, widget, helper=None, required=False):
    group = vbox(spacing=5)
    text = label_text + (" *" if required else "")
    group.add_widget(Txt(text=text, font_name=FONT_SEMIBOLD, font_size=sp(12), color=INK_SOFT, size_hint_y=None, height=dp(17)))
    group.add_widget(widget)
    if helper:
        group.add_widget(WrapLabel(text=helper, font_size=sp(11), color=MUTED))
    return group


def stat_tile(label, value, fg_color=None, bg_color=None, icon_name=None):
    tile = Card(bg_color=bg_color if bg_color is not None else SURFACE, border_color=LINE if bg_color is None else TRANSPARENT,
                shadow=bg_color is None, radius=16, padding=[dp(12), dp(11), dp(12), dp(11)], spacing=dp(3))
    tile.size_hint_x = 1
    top = hbox(spacing=5)
    if icon_name:
        top.add_widget(IconBadge(icon_name, diameter=24, icon_size=13, radius=8,
                                 bg_color=with_alpha(fg_color or PRIMARY, 0.12), fg_color=fg_color or PRIMARY))
    top.add_widget(Txt(text=value, font_name=FONT_EXTRABOLD, font_size=sp(19), color=fg_color or INK,
                       size_hint_y=None, height=dp(24)))
    tile.add_widget(top)
    tile.add_widget(Txt(text=label, font_size=sp(11), color=MUTED, font_name=FONT_MEDIUM, size_hint_y=None, height=dp(15)))
    return tile


# Toast notifications -------------------------------------------------------
class _Toast(BoxLayout):
    def __init__(self, message, **kwargs):
        super().__init__(orientation="horizontal", size_hint=(None, None), padding=[dp(15), dp(11), dp(17), dp(11)],
                         spacing=dp(9), **kwargs)
        self.width = min(Window.width - dp(32), dp(350))
        self.bind(minimum_height=self.setter("height"))
        self.add_widget(Icon(text=icon("check_circle"), font_size=sp(19), color=ACCENT, size_hint=(None, None),
                             size=(dp(20), dp(20)), pos_hint={"center_y": 0.5}))
        label = WrapLabel(text=message, font_name=FONT_MEDIUM, font_size=sp(12.5), color=WHITE,
                          width=self.width - dp(15 + 17 + 9 + 20), size_hint_x=None)
        self.add_widget(label)
        with self.canvas.before:
            Color(*TOAST_BG)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(14)])
        self.bind(pos=self._sync, size=self._sync)
        self._sync()

    def _sync(self, *_):
        self._rect.pos = self.pos
        self._rect.size = self.size


_toast = None


def show_toast(message, duration=2.6):
    global _toast
    if _toast is not None:
        try:
            Window.remove_widget(_toast)
        except Exception:
            pass
        _toast = None
    toast = _Toast(message)
    _toast = toast

    def place(*_):
        if toast.parent is None:
            return
        toast.x = (Window.width - toast.width) / 2.0
        toast.y = dp(88)

    def dismiss(*_):
        global _toast
        if toast.parent is not None:
            try:
                Window.remove_widget(toast)
            except Exception:
                pass
        if _toast is toast:
            _toast = None

    toast.bind(height=place)
    Window.add_widget(toast)
    place()
    Clock.schedule_once(place, 0)
    Clock.schedule_once(dismiss, duration)
    return toast
