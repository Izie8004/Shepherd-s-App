import os
import tempfile

os.environ["KIVY_NO_ARGS"] = "1"
from kivy.config import Config
Config.set("graphics", "width", "412")
Config.set("graphics", "height", "892")
Config.set("graphics", "resizable", "0")

from kivy.app import App
from kivy.lang import Builder
from kivy.clock import Clock

KV = """
BoxLayout:
    canvas.before:
        Color:
            rgba: 1, 0.95, 0.9, 1
        Rectangle:
            pos: self.pos
            size: self.size
    Label:
        text: 'HELLO SHEPHERD'
        color: 0.1, 0.2, 0.2, 1
        font_size: 30
"""


class Probe(App):
    def build(self):
        return Builder.load_string(KV)

    def on_start(self):
        Clock.schedule_once(self.shot, 1.0)

    def shot(self, *args):
        out = os.path.join(tempfile.gettempdir(), "sd_xvfb_probe.png")
        self.root_window.screenshot(name=out)
        print("PROBE_SHOT", out)
        Clock.schedule_once(lambda *_: self.stop(), 0.3)


Probe().run()
