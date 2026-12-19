"""Visual identity for Shepherd's Desk: colours, fonts, and icon helpers."""

import os

from kivy.core.text import LabelBase

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(BASE_DIR, "assets", "fonts")
ASSET_DIR = os.path.join(BASE_DIR, "assets")


def rgba(hex_value, alpha=1.0):
    """Turn '#RRGGBB' or '#AARRGGBB' into a Kivy colour list."""
    value = hex_value.lstrip("#")
    if len(value) == 8:
        r, g, b, a = (int(value[i:i + 2], 16) / 255.0 for i in (2, 4, 6, 0))
        return [r, g, b, a * alpha]
    r, g, b = (int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return [r, g, b, alpha]


def with_alpha(colour, alpha):
    return [colour[0], colour[1], colour[2], alpha]


# Core palette: deep evergreen, warm ivory, and quiet gold.
BG = rgba("#F4F1EB")
SURFACE = rgba("#FFFFFF")
SURFACE_ALT = rgba("#FAF8F4")
INK = rgba("#18282D")
INK_SOFT = rgba("#34474C")
MUTED = rgba("#6E7D82")
MUTED_LIGHT = rgba("#99A5A8")
LINE = rgba("#E8E2D7")
LINE_DARK = rgba("#D6CEC1")

PRIMARY = rgba("#1F4B43")
PRIMARY_DARK = rgba("#163832")
PRIMARY_MID = rgba("#2C6156")
PRIMARY_SOFT = rgba("#E6F0ED")
PRIMARY_TINT = rgba("#F1F7F5")

ACCENT = rgba("#D79A46")
ACCENT_DARK = rgba("#A97024")
ACCENT_SOFT = rgba("#FBF0DD")
GOLD = rgba("#E4B363")

DANGER = rgba("#BD553F")
DANGER_DARK = rgba("#9E4030")
DANGER_SOFT = rgba("#FBEAE4")
INFO = rgba("#3D6F95")
INFO_SOFT = rgba("#E9F1F8")
SUCCESS = rgba("#2C7A5B")
SUCCESS_SOFT = rgba("#E5F3EC")
PURPLE = rgba("#6A5A9E")
PURPLE_SOFT = rgba("#EFECF8")
NEUTRAL_SOFT = rgba("#F0EEEA")
WHITE = rgba("#FFFFFF")
TRANSPARENT = [0.0, 0.0, 0.0, 0.0]
OVERLAY = [0.04, 0.10, 0.10, 0.48]

# Fonts ---------------------------------------------------------------------
FONT_REGULAR = "Manrope-Regular"
FONT_MEDIUM = "Manrope-Medium"
FONT_SEMIBOLD = "Manrope-SemiBold"
FONT_BOLD = "Manrope-Bold"
FONT_EXTRABOLD = "Manrope-ExtraBold"
ICON_FONT = "MaterialIcons"

_FONT_FILES = {
    FONT_REGULAR: "Manrope-Regular.ttf",
    FONT_MEDIUM: "Manrope-Medium.ttf",
    FONT_SEMIBOLD: "Manrope-SemiBold.ttf",
    FONT_BOLD: "Manrope-Bold.ttf",
    FONT_EXTRABOLD: "Manrope-ExtraBold.ttf",
    ICON_FONT: "MaterialIcons-Regular.ttf",
}


def register_fonts():
    for name, filename in _FONT_FILES.items():
        LabelBase.register(name=name, fn_regular=os.path.join(FONT_DIR, filename))


register_fonts()

# Deterministic avatar colours (background, foreground).
AVATAR_PALETTE = [
    (rgba("#E1EFEA"), rgba("#1F4B43")),
    (rgba("#FBEED8"), rgba("#8A5A15")),
    (rgba("#E4EEF7"), rgba("#2C5B7E")),
    (rgba("#FAE6DF"), rgba("#8F3C29")),
    (rgba("#ECE8F7"), rgba("#544581")),
    (rgba("#EAF1DE"), rgba("#45602B")),
    (rgba("#F7E4EE"), rgba("#7D3B5C")),
]


def avatar_colors(name):
    key = sum(ord(ch) for ch in (name or "?"))
    return AVATAR_PALETTE[key % len(AVATAR_PALETTE)]


CARE_META = {
    "Visitation": {"icon": "room", "label": "Visitation", "fg": PRIMARY, "bg": PRIMARY_SOFT},
    "Check-up": {"icon": "medical_services", "label": "Check-up", "fg": INFO, "bg": INFO_SOFT},
    "Call / Text": {"icon": "call", "label": "Call / text", "fg": PURPLE, "bg": PURPLE_SOFT},
    "Prayer": {"icon": "self_improvement", "label": "Prayer", "fg": ACCENT_DARK, "bg": ACCENT_SOFT},
    "Note": {"icon": "notes", "label": "Note", "fg": MUTED, "bg": NEUTRAL_SOFT},
}

REMINDER_META = {
    "Visitation": {"icon": "room", "fg": PRIMARY, "bg": PRIMARY_SOFT},
    "Check-up": {"icon": "medical_services", "fg": INFO, "bg": INFO_SOFT},
    "Follow-up": {"icon": "phone_in_talk" if False else "call", "fg": PURPLE, "bg": PURPLE_SOFT},
    "Service": {"icon": "church", "fg": ACCENT_DARK, "bg": ACCENT_SOFT},
    "Meeting": {"icon": "groups", "fg": INFO, "bg": INFO_SOFT},
    "Admin": {"icon": "task_alt", "fg": MUTED, "fg_soft": NEUTRAL_SOFT, "bg": NEUTRAL_SOFT},
    "Other": {"icon": "notifications", "fg": PRIMARY, "bg": PRIMARY_SOFT},
}

MEMBER_STATUS_META = {
    "Member": {"fg": PRIMARY, "bg": PRIMARY_SOFT},
    "New Convert": {"fg": ACCENT_DARK, "bg": ACCENT_SOFT},
    "Visitor": {"fg": INFO, "bg": INFO_SOFT},
}

FUND_OPTIONS = ["Tithe", "Offering", "Building Fund", "Missions", "Welfare", "Other"]
METHOD_OPTIONS = ["Cash", "Mobile Money", "Bank Transfer", "Card", "Other"]
SERVICE_OPTIONS = ["Sunday Service", "Midweek Service", "Prayer Meeting", "Special Service", "Other"]
CARE_KINDS = ["Visitation", "Check-up", "Call / Text", "Prayer", "Note"]
REMINDER_CATEGORIES = ["Visitation", "Check-up", "Follow-up", "Service", "Meeting", "Admin", "Other"]
MEMBER_STATUSES = ["Member", "New Convert", "Visitor"]


def reminder_meta(category):
    return REMINDER_META.get(category, REMINDER_META["Other"])


def care_meta(kind):
    return CARE_META.get(kind, CARE_META["Note"])
