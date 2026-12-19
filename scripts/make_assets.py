"""Generate the Shepherd's Desk icon, adaptive icon layers, and splash screen."""

import math
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
FONTS = os.path.join(ASSETS, "fonts")

PRIMARY = (31, 75, 67, 255)
PRIMARY_DEEP = (22, 56, 50, 255)
PRIMARY_LIGHT = (44, 97, 86, 255)
GOLD = (228, 179, 99, 255)
GOLD_LIGHT = (243, 206, 148, 255)
IVORY = (244, 241, 235, 255)
INK = (24, 40, 45, 255)
MUTED = (110, 125, 130, 255)


def crook_points(scale, cx, cy):
    """Return points for a shepherd's crook drawn around a 512 design space."""
    pts = []
    # Staff: bottom to the hook start.
    for y in range(392, 194, -3):
        pts.append((cx + (240 - 256) * scale, cy + (y - 256) * scale))
    # Hook: sweep over the top and curl inward.
    hook_cx, hook_cy, radius = 283, 194, 43
    steps = 80
    for i in range(steps + 1):
        angle = math.radians(180 - (270 + 198) * i / steps)
        x = hook_cx + radius * math.cos(angle)
        y = hook_cy - radius * math.sin(angle)
        pts.append((cx + (x - 256) * scale, cy + (y - 256) * scale))
    return pts


def draw_crook(draw, scale, cx, cy, color=GOLD, width=25):
    pts = crook_points(scale, cx, cy)
    w = max(2, int(round(width * scale)))
    draw.line(pts, fill=color, width=w, joint="curve")
    r = w / 2.0
    for x, y in (pts[0], pts[-1]):
        draw.ellipse((x - r, y - r, x + r, y + r), fill=color)
    # A soft highlight runs along the left edge of the staff.
    hl_x = pts[0][0] - w * 0.22
    draw.line([(hl_x + 3 * scale, pts[0][1] - 10 * scale), (pts[0][0] - w * 0.22, cy + (200 - 256) * scale)],
              fill=GOLD_LIGHT, width=max(2, int(3 * scale)))


def make_icon(size=512):
    ss = 4
    big = size * ss
    img = Image.new("RGBA", (big, big), PRIMARY)
    d = ImageDraw.Draw(img, "RGBA")
    # Quiet decorative shapes in the upper-right.
    d.ellipse((big * 0.68, -big * 0.16, big * 1.20, big * 0.36), fill=(41, 84, 76, 255))
    d.ellipse((big * 0.80, big * 0.02, big * 1.04, big * 0.26), fill=(38, 80, 72, 255))
    # Soft darker base band for depth.
    d.ellipse((-big * 0.3, big * 0.74, big * 1.1, big * 1.42), fill=(21, 56, 49, 255))
    scale = size / 512.0 * ss
    cx = cy = big / 2.0
    draw_crook(d, scale, cx, cy, GOLD, 25)
    # A small star / glint above the crook, echoing "guiding light".
    star_cx, star_cy = cx + 118 * scale, cy - 128 * scale
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        d.line([(star_cx + dx * 13 * scale, star_cy + dy * 13 * scale),
                (star_cx - dx * 13 * scale, star_cy - dy * 13 * scale)], fill=GOLD_LIGHT, width=max(2, int(4 * scale)))
    for dx, dy in ((-0.7, -0.7), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7)):
        d.line([(star_cx + dx * 7 * scale, star_cy + dy * 7 * scale),
                (star_cx - dx * 7 * scale, star_cy - dy * 7 * scale)], fill=GOLD_LIGHT, width=max(2, int(3 * scale)))
    return img.resize((size, size), Image.LANCZOS)


def make_adaptive_foreground(size=432):
    ss = 4
    big = size * ss
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    # Keep the mark inside the central safe zone.
    scale = 0.68 * ss
    cx = cy = big / 2.0
    draw_crook(d, scale, cx - 8 * scale, cy + 2 * scale, GOLD, 25)
    star_cx, star_cy = cx + 118 * scale, cy - 128 * scale
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        d.line([(star_cx + dx * 13 * scale, star_cy + dy * 13 * scale),
                (star_cx - dx * 13 * scale, star_cy - dy * 13 * scale)], fill=GOLD_LIGHT, width=max(2, int(4 * scale)))
    return img.resize((size, size), Image.LANCZOS)


def make_adaptive_background(size=432):
    ss = 2
    big = size * ss
    img = Image.new("RGBA", (big, big), PRIMARY)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse((big * 0.64, -big * 0.20, big * 1.25, big * 0.40), fill=(41, 84, 76, 255))
    d.ellipse((big * 0.80, big * 0.00, big * 1.08, big * 0.28), fill=(38, 80, 72, 255))
    d.ellipse((-big * 0.3, big * 0.72, big * 1.15, big * 1.46), fill=(21, 56, 49, 255))
    return img.resize((size, size), Image.LANCZOS)


def make_presplash(width=1080, height=1920):
    img = Image.new("RGB", (width, height), IVORY)
    d = ImageDraw.Draw(img, "RGBA")
    # Subtle warm gold halo behind the mark.
    d.ellipse((width / 2 - 360, height * 0.30, width / 2 + 360, height * 0.30 + 720), fill=(251, 240, 221, 180))
    icon = make_icon(420)
    mask = Image.new("L", (420, 420), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 420, 420), radius=104, fill=255)
    img.paste(icon, (int(width / 2 - 210), int(height * 0.34)), mask)
    title_font = ImageFont.truetype(os.path.join(FONTS, "Manrope-ExtraBold.ttf"), 86)
    sub_font = ImageFont.truetype(os.path.join(FONTS, "Manrope-Medium.ttf"), 38)
    title = "Shepherd's Desk"
    tagline = "Care for every member."
    bbox = d.textbbox((0, 0), title, font=title_font)
    d.text(((width - (bbox[2] - bbox[0])) / 2, int(height * 0.62)), title, font=title_font, fill=INK)
    bbox2 = d.textbbox((0, 0), tagline, font=sub_font)
    d.text(((width - (bbox2[2] - bbox2[0])) / 2, int(height * 0.62) + 118), tagline, font=sub_font, fill=MUTED)
    # Thin gold rule beneath.
    y = int(height * 0.62) + 190
    d.rounded_rectangle((width / 2 - 46, y, width / 2 + 46, y + 7), radius=4, fill=GOLD)
    return img


def main():
    os.makedirs(ASSETS, exist_ok=True)
    make_icon(512).convert("RGB").save(os.path.join(ASSETS, "icon.png"))
    make_adaptive_foreground(432).save(os.path.join(ASSETS, "icon_adaptive_fg.png"))
    make_adaptive_background(432).save(os.path.join(ASSETS, "icon_adaptive_bg.png"))
    make_presplash().save(os.path.join(ASSETS, "presplash.png"))
    print("Assets written to", ASSETS)


if __name__ == "__main__":
    main()
