"""Application shell: screen manager and bottom navigation."""

from kivy.app import App
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import ScreenManager

from .theme import LINE, SURFACE
from .widgets import NavButton

NAV_ITEMS = [
    ("dashboard", "home", "Today"),
    ("members", "people", "Members"),
    ("reminders", "notifications", "Reminders"),
    ("records", "fact_check", "Records"),
    ("settings", "settings", "Settings"),
]


class BottomNav(BoxLayout):
    def __init__(self, **kwargs):
        kwargs.setdefault("size_hint_y", None)
        kwargs.setdefault("height", dp(66))
        kwargs.setdefault("padding", [dp(5), dp(2), dp(5), dp(2)])
        kwargs.setdefault("spacing", dp(1))
        super().__init__(orientation="horizontal", **kwargs)
        self.buttons = {}
        for key, icon_name, label in NAV_ITEMS:
            btn = NavButton(icon_name=icon_name, label=label, active=False)
            btn.bind(on_release=lambda inst, k=key: App.get_running_app().show_tab(k))
            self.buttons[key] = btn
            self.add_widget(btn)
        with self.canvas.before:
            Color(0.05, 0.12, 0.11, 0.06)
            self._shadow = Rectangle(pos=self.pos, size=self.size)
            Color(*SURFACE)
            self._bg = Rectangle(pos=self.pos, size=self.size)
            Color(*LINE)
            self._line = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync, size=self._sync)
        self._sync()

    def _sync(self, *_):
        self._shadow.pos = (self.x, self.top - dp(1))
        self._shadow.size = (self.width, dp(4))
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._line.pos = (self.x, self.top - dp(1))
        self._line.size = (self.width, dp(1))

    def set_active(self, key):
        for name, btn in self.buttons.items():
            btn.active = (name == key)


class AppShell(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", **kwargs)
        self.sm = ScreenManager()
        self.sm.size_hint_y = 1
        self.nav = BottomNav()
        self.add_widget(self.sm)
        self.add_widget(self.nav)
        self.nav_visible = True

    def set_active(self, key):
        self.nav.set_active(key)

    def set_nav_visible(self, visible):
        self.nav_visible = bool(visible)
        self.nav.opacity = 1.0 if visible else 0.0
        self.nav.height = dp(66) if visible else 0
        self.nav.size_hint_y = None
        for btn in self.nav.buttons.values():
            btn.disabled = not visible
