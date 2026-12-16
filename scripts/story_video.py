#!/usr/bin/env python3
"""story_video.py <topic.json> <project>  ->  <project>/video.mp4

Illustrated "storybook" picture for a Short: warm hand-drawn style sets and RARK's own characters, slow camera moves,
cross-fades, drifting dust, and short captions that appear word by word with one coloured keyword.
Reads the voice timing from <project>/timing.json. Needs no API key: pip install cairocffi numpy opencv-python-headless.

A scene is chosen for each beat from its words. A beat can override it:
  "story": {"set": "home|courtyard|office|night", "shot": "single|duo|phone|lock", "mood": "happy|worried|surprised|calm"}
"""
import json, math, os, random, re, subprocess, sys
import cairocffi as cairo
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, FADE = 1080, 1920, 30, 0.35
FONT = os.environ.get("RARK_FONT", "Noto Sans")


def rgb(h, a=1.0):
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def fill(c, col, a=1.0):
    c.set_source_rgba(*rgb(col, a))
    c.fill()


def oval(c, x, y, rx, ry, col, a=1.0):
    c.save(); c.translate(x, y); c.scale(rx, ry); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
    fill(c, col, a)


def box(c, x, y, w, h, r, col, a=1.0):
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()
    fill(c, col, a)


def line(c, pts, width, col, a=1.0):
    c.set_line_width(width); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(*pts[0])
    if len(pts) == 3:  # quadratic curve through a control point
        (x0, y0), (qx, qy), (x1, y1) = pts
        c.curve_to(x0 + 2 / 3 * (qx - x0), y0 + 2 / 3 * (qy - y0), x1 + 2 / 3 * (qx - x1), y1 + 2 / 3 * (qy - y1), x1, y1)
    else:
        for p in pts[1:]:
            c.line_to(*p)
    c.set_source_rgba(*rgb(col, a)); c.stroke()


def gradient(c, top, bottom, y0=0, y1=H):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgba(0, *rgb(top)); g.add_color_stop_rgba(1, *rgb(bottom))
    c.set_source(g); c.rectangle(0, y0, W, y1 - y0); c.fill()


# ---------------------------------------------------------------- sets
def palm(c, x, y, s, col):
    line(c, [(x, y), (x + 30 * s, y - 220 * s), (x + 10 * s, y - 430 * s)], 26 * s, col)
    tx, ty = x + 10 * s, y - 430 * s
    for ang in (-170, -135, -100, -60, -20, 15, 190):
        a = math.radians(ang)
        ex, ey = tx + 230 * s * math.cos(a), ty + 170 * s * math.sin(a) + 70 * s
        line(c, [(tx, ty), ((tx + ex) / 2, min(ty, ey) - 80 * s), (ex, ey)], 22 * s, col)


def bush(c, x, y, s, col):
    for dx, dy, r in ((-90, 10, 80), (0, -35, 110), (95, 5, 85), (20, 30, 100)):
        oval(c, x + dx * s, y + dy * s, r * s, r * .82 * s, col)


def jars(c, x, y, n):
    box(c, x - 30, y, n * 105 + 40, 20, 6, "7a4a28")
    for i in range(n):
        box(c, x + i * 105, y - 92, 74, 92, 16, ("d8d3c4", "c9b89a", "b9744a")[i % 3])
        box(c, x + i * 105 + 8, y - 106, 58, 18, 6, "8d8676")


def window(c, x, y, w, h, sky0, sky1, frame="6b3f22"):
    box(c, x - 22, y - 22, w + 44, h + 44, 14, frame)
    c.save(); c.rectangle(x, y, w, h); c.clip()
    gradient(c, sky0, sky1, y, y + h)
    palm(c, x + w * .7, y + h + 60, .55, "4f5a35")
    c.restore()
    line(c, [(x + w / 2, y), (x + w / 2, y + h)], 14, frame)
    line(c, [(x, y + h / 2), (x + w, y + h / 2)], 14, frame)


def set_courtyard(c):
    gradient(c, "f9e9bd", "efc983", 0, 1250)
    oval(c, 830, 330, 260, 260, "fff6d8", .55)
    for x, y, s in ((60, 1090, 1.15), (330, 1060, .8), (820, 1070, 1.0), (1030, 1110, 1.25)):
        palm(c, x, y, s, "cfa45c")
    bush(c, 920, 1010, 1.5, "8e9a4c"); bush(c, 90, 1070, 1.1, "7f8b42")
    box(c, 0, 1070, W, 200, 0, "d9a866")
    for row in range(4):
        for i in range(-1, 9):
            box(c, i * 150 + (row % 2) * 75, 1076 + row * 48, 142, 42, 6, "c8955a")
    gradient(c, "d29a5c", "8a552d", 1262, H)
    for _ in range(260):
        oval(c, random.uniform(0, W), random.uniform(1280, H), random.uniform(3, 9), 3, "b07a42", .6)


def set_home(c):
    gradient(c, "8a5530", "c98f55", 0, 1300)
    window(c, 660, 420, 300, 380, "4c5d86", "e99a5e")
    jars(c, 90, 520, 4); jars(c, 130, 760, 3)
    box(c, 70, 880, 420, 26, 8, "7a4a28")
    for i, col in enumerate(("a83f34", "d7a640", "3f6f62", "c96d3c", "55719a")):
        box(c, 100 + i * 70, 760 + (i % 2) * 18, 52, 120 - (i % 2) * 18, 6, col)
    glow = cairo.RadialGradient(540, 180, 10, 540, 180, 720)
    glow.add_color_stop_rgba(0, *rgb("ffd98a", .55)); glow.add_color_stop_rgba(1, *rgb("ffd98a", 0))
    c.set_source(glow); c.paint()
    line(c, [(540, 0), (540, 170)], 8, "4a2c18"); oval(c, 540, 200, 70, 46, "ffe4a0")
    gradient(c, "8c3f2b", "4a2014", 1300, H)


def set_office(c):
    gradient(c, "f0d9a8", "d9ac6c", 0, 1300)
    box(c, 90, 380, 520, 360, 16, "7a4a28"); box(c, 112, 402, 476, 316, 8, "3f5f4a")
    for i, w in enumerate((300, 380, 240)):
        line(c, [(160, 480 + i * 70), (160 + w, 480 + i * 70)], 12, "cfe0c8", .7)
    window(c, 720, 400, 260, 420, "ffe9b8", "f4c57c")
    jars(c, 110, 940, 3)
    gradient(c, "a9713f", "5d371d", 1300, H)


def set_night(c):
    gradient(c, "241d3c", "5a3b4f", 0, 1300)
    window(c, 110, 380, 420, 520, "0f1733", "33406b", "3a2418")
    oval(c, 380, 500, 58, 58, "f6edc8"); oval(c, 405, 482, 52, 52, "17213f")
    for _ in range(40):
        oval(c, random.uniform(130, 510), random.uniform(400, 700), 3, 3, "fff6d0", .8)
    glow = cairo.RadialGradient(850, 820, 10, 850, 820, 620)
    glow.add_color_stop_rgba(0, *rgb("ffb765", .6)); glow.add_color_stop_rgba(1, *rgb("ffb765", 0))
    c.set_source(glow); c.paint()
    line(c, [(850, 1180), (850, 860)], 16, "3a2418")
    c.move_to(760, 880); c.line_to(940, 880); c.line_to(900, 740); c.line_to(800, 740); c.close_path(); fill(c, "f0b25a")
    gradient(c, "4a2c2a", "1f1216", 1300, H)


def set_kitchen(c):
    gradient(c, "f3d9a4", "d99c5f", 0, 1300)
    window(c, 90, 400, 320, 380, "bfe3ee", "fbe8b0")
    jars(c, 560, 500, 4); jars(c, 600, 750, 3)
    for i in range(12):
        for j in range(3):
            box(c, i * 92 + 4, 1000 + j * 92, 84, 84, 8, ("e9c58c", "f0d3a0")[(i + j) % 2])
    gradient(c, "9a5a32", "4f2a16", 1280, H)


def set_forest(c):
    gradient(c, "cfe8e4", "f6e3a8", 0, 1200)
    oval(c, 820, 320, 200, 200, "fff3c4", .7)
    for i in range(9):
        bush(c, i * 140, 930 + (i % 2) * 40, 1.25, "9db56a")
    for i in range(6):
        x = i * 220 + 30
        box(c, x - 18, 850, 36, 340, 14, "7a5130"); bush(c, x, 830, 1.0, "5f8a48")
    gradient(c, "8fae52", "3f5a28", 1190, H)
    for _ in range(90):
        x, y = random.uniform(0, W), random.uniform(1220, H)
        oval(c, x, y, 9, 9, random.choice(("f6d365", "f29bb0", "fff6e2")))


def set_space(c):
    gradient(c, "121a3a", "3d2f63", 0, 1300)
    for _ in range(170):
        oval(c, random.uniform(0, W), random.uniform(0, 1250), *([random.uniform(1.5, 5)] * 2), "fff6d0", .85)
    oval(c, 820, 470, 150, 150, "d9824f"); line(c, [(610, 540), (820, 640), (1035, 400)], 20, "f2c98a", .9)
    oval(c, 200, 700, 70, 70, "7fb8d8")
    gradient(c, "4a4466", "1d1a30", 1300, H)


SETS = {"courtyard": set_courtyard, "home": set_home, "office": set_office, "night": set_night,
        "kitchen": set_kitchen, "forest": set_forest, "space": set_space}
CATEGORY_SETS = {"food": ["kitchen", "home", "courtyard"], "nature": ["forest", "courtyard", "forest"],
                 "science": ["space", "office", "night"], "kids": ["home", "courtyard", "forest"],
                 "space": ["space", "night", "space"], "history": ["courtyard", "home", "night"],
                 "geography": ["forest", "courtyard", "office"], "language": ["office", "home", "courtyard"],
                 "life": ["home", "kitchen", "office"]}

# ---------------------------------------------------------------- characters (RARK's own: Anu and Appu)
CAST = {
    "anu": {"skin": "c68660", "shade": "a96d4b", "hair": "24140f", "top": "2f8578", "trim": "e9c46a", "bottom": "7b3b4c"},
    "appu": {"skin": "b9764e", "shade": "9a5e3b", "hair": "1c100b", "top": "d9a03f", "trim": "8a3d27", "bottom": "3f4f6e"},
}


def person(c, who, x, y, s, mood, t, look=0.0, phone=False, talk=0.0, speaking=False):
    """(x, y) is the point between the feet; height is about 900*s."""
    p = CAST[who]
    bob = math.sin(t * 2.2 + len(who)) * 5
    blink = ((t + len(who) * .7) % 3.4) < .13
    c.save(); c.translate(x, y); c.scale(s, s)
    oval(c, 0, 0, 210, 36, "3b1f10", .28)
    for d in (-1, 1):
        box(c, d * 62 - 34, -230, 68, 215, 30, p["bottom"])
        oval(c, d * 70, -14, 62, 30, "3b241a")
    c.translate(0, bob)
    breath = math.sin(t * 2.2) * .007
    c.translate(0, -200); c.scale(1 - breath, 1 + breath); c.translate(0, 200)
    g = min(1.0, max(0.0, t * 2 - .4)) * (.5 + .5 * math.sin(t * 2.6)) if speaking else 0.0  # hand gesture while talking
    # arms behind the body
    hand_r = (128, -360) if not phone else (58, -340)
    for d in (-1, 1):
        hx, hy = (-150 - 75 * g, -250 - 170 * g) if d < 0 else (hand_r if phone else (150, -250))
        line(c, [(d * 105, -440), (d * (185 + (30 * g if d < 0 else 0)), -340), (hx, hy)], 62, p["top"])
        oval(c, hx, hy, 34, 34, p["skin"])
    c.move_to(-95, -480); c.curve_to(-150, -440, -150, -260, -140, -200)
    c.curve_to(-60, -170, 60, -170, 140, -200); c.curve_to(150, -260, 150, -440, 95, -480); c.close_path()
    fill(c, p["top"])
    line(c, [(-55, -470), (0, -415), (55, -470)], 16, p["trim"])
    line(c, [(-134, -212), (0, -188), (134, -212)], 14, p["trim"])
    if phone:
        line(c, [(-105, -440), (-150, -330), (0, -328)], 62, p["top"])
        box(c, -38, -420, 112, 176, 18, "20242f"); box(c, -28, -408, 92, 150, 10, "9fe3d0")
        oval(c, -12, -320, 34, 30, p["skin"]); oval(c, 66, -322, 30, 28, p["skin"])
    box(c, -36, -520, 72, 70, 20, p["shade"])
    hx, hy = look * 14, -665
    c.translate(hx, hy + talk * 6)
    c.translate(0, 150); c.rotate(.045 * math.sin(t * 1.3 + len(who)) + look * .02); c.translate(0, -150)
    if who == "anu":
        oval(c, 0, 18, 212, 214, p["hair"])
        oval(c, 168, -120, 74, 74, p["hair"]); oval(c, 122, -150, 20, 20, p["trim"])
    for d in (-1, 1):
        oval(c, d * 170, 25, 34, 44, p["skin"])
        if who == "anu":
            oval(c, d * 178, 72, 13, 13, "f2c14e")
    oval(c, 0, 10, 172, 180, p["skin"])
    # hair front
    c.new_path(); c.arc(0, 0, 184, math.pi * 1.02, math.pi * 1.98)
    if who == "anu":
        c.curve_to(140, -40, 40, -55, -30, -115); c.curve_to(-60, -50, -130, -20, -183, -12)
    else:
        for px, py in ((140, -95), (95, -62), (55, -115), (5, -70), (-45, -118), (-95, -66), (-140, -100)):
            c.line_to(px, py)
        c.line_to(-183, -12)
    c.close_path(); fill(c, p["hair"])
    if who == "appu":
        oval(c, -20, -175, 70, 40, p["hair"]); oval(c, 55, -170, 55, 34, p["hair"])
    ex = look * 12 + (0, 0, 5, 0, -5, 0)[int(t / .9 + len(who)) % 6]  # small glances
    brow = {"worried": (-18, 8), "surprised": (-24, -20), "happy": (-4, -2), "calm": (0, 0)}[mood]
    for d in (-1, 1):
        cx = d * 66 + ex
        oval(c, d * 112, 78, 30, 17, "d9604f", .38)
        line(c, [(cx - d * 36, -34 + brow[0]), (cx, -48 + (brow[0] + brow[1]) / 2), (cx + d * 34, -34 + brow[1])], 13, p["hair"])
        if blink:
            line(c, [(cx - 30, 24), (cx, 42), (cx + 30, 24)], 11, p["hair"])
        else:
            oval(c, cx, 24, 34, 41 if mood == "surprised" else 37, "fdf6ec")
            oval(c, cx + ex * .5, 28, 23, 28, "3a2012")
            oval(c, cx + ex * .5 + 9, 16, 9, 10, "ffffff")
        if who == "appu":
            c.arc(cx, 25, 52, 0, 2 * math.pi); c.set_line_width(9); c.set_source_rgba(*rgb("33241c")); c.stroke()
    if who == "appu":
        line(c, [(ex - 14, 20), (ex + 14, 20)], 9, "33241c")
    line(c, [(ex - 6, 70), (ex + 6, 82), (ex + 14, 68)], 8, p["shade"])
    if talk > .08:
        oval(c, ex, 128, 30 - 6 * talk, 6 + 26 * talk, "6e2620")
        if talk > .45:
            oval(c, ex, 128 + 17 * talk, 17, 9 * talk, "d9604f")
    elif mood == "happy":
        c.new_path(); c.move_to(ex - 46, 108); c.curve_to(ex - 30, 172, ex + 30, 172, ex + 46, 108); c.close_path(); fill(c, "6e2620")
        oval(c, ex, 143, 22, 11, "d9604f")
    elif mood == "worried":
        line(c, [(ex - 32, 136), (ex, 112), (ex + 32, 136)], 12, "6e2620")
    elif mood == "surprised":
        oval(c, ex, 126, 21, 27, "6e2620")
    else:
        line(c, [(ex - 32, 118), (ex, 140), (ex + 32, 118)], 12, "6e2620")
    c.restore()


# ---------------------------------------------------------------- close-up props
def fit_text(c, text, x, y, size, maxw, col):
    if not text.isascii():  # Indian scripts need real text shaping, which cairo's simple text call lacks
        return shaped_text(c, text, x, y, size, maxw, col)
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(size)
    w = c.text_extents(text)[2]
    if w > maxw:
        c.set_font_size(size * maxw / w); w = maxw
    c.move_to(x - w / 2, y); c.set_source_rgba(*rgb(col)); c.show_text(text)


def shaped_text(c, text, x, y, size, maxw, col):
    script = "Tamil" if any("\u0b80" <= ch <= "\u0bff" for ch in text) else "Malayalam" if any("\u0d00" <= ch <= "\u0d7f" for ch in text) else "Devanagari"
    font = ImageFont.truetype(f"/usr/share/fonts/truetype/noto/NotoSans{script}-Bold.ttf", int(size), layout_engine=ImageFont.Layout.RAQM)
    l, t, r, b = font.getbbox(text)
    img = Image.new("RGBA", (r - l + 8, b - t + 8), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((4 - l, 4 - t), text, font=font, fill=tuple(int(col[i:i + 2], 16) for i in (0, 2, 4)) + (255,))
    a = np.array(img, np.float32)
    bgra = np.dstack([a[:, :, 2::-1] * a[:, :, 3:] / 255, a[:, :, 3]]).astype(np.uint8)
    h, w = bgra.shape[:2]
    surf = cairo.ImageSurface.create_for_data(memoryview(bgra).cast("B"), cairo.FORMAT_ARGB32, w, h)
    k = min(1.0, maxw / w)
    c.save(); c.translate(x - w * k / 2, y - size * .36 - h * k / 2); c.scale(k, k)
    c.set_source_surface(surf, 0, 0); c.paint(); c.restore()
    surf.finish()


def prop_phone(c, t, title, mood):
    rise = 60 * max(0, 1 - t * 2.5) ** 2
    y = 330 + rise + math.sin(t * 1.6) * 7
    oval(c, 560, 1400, 330, 60, "2b1608", .35)
    box(c, 270, y, 540, 1000, 80, "1d212c"); box(c, 292, y + 24, 496, 952, 60, "f7ecd2")
    box(c, 450, y + 44, 180, 36, 18, "1d212c")
    warn = mood == "worried"
    box(c, 322, y + 130, 436, 130, 34, "b9483a" if warn else "2f8578")
    fit_text(c, title, 540, y + 214, 56, 390, "fff6e2")
    pulse = 1 + .04 * math.sin(t * 6)
    oval(c, 540, y + 450, 135 * pulse, 135 * pulse, "f0b84a" if warn else "8fbf6a")
    if warn:
        line(c, [(540, y + 385), (540, y + 470)], 36, "4a2014"); oval(c, 540, y + 525, 22, 22, "4a2014")
    else:
        line(c, [(478, y + 452), (522, y + 500)], 36, "fff6e2")
        line(c, [(522, y + 500), (606, y + 402)], 36, "fff6e2")
    for i in range(4):
        a = min(1, max(0, (t - .35 - i * .22) * 4))
        box(c, 332, y + 650 + i * 76, 416, 56, 18, "e3d1a8", a)
        oval(c, 366, y + 678 + i * 76, 16, 16, "c96d3c", a)
        box(c, 400, y + 667 + i * 76, 300 - i * 38, 22, 11, "a58a62", a)
    for d in (-1, 1):  # thumbs holding the phone
        oval(c, 540 + d * 292, y + 800, 58, 110, "c68660"); oval(c, 540 + d * 262, y + 735, 40, 62, "c68660")


def prop_lock(c, t, mood):
    closed = min(1, max(0, (t - .6) * 2.2))
    y = 760 + math.sin(t * 1.6) * 8
    glow = cairo.RadialGradient(540, y + 80, 20, 540, y + 80, 560)
    glow.add_color_stop_rgba(0, *rgb("ffe19a", .55 + .2 * closed)); glow.add_color_stop_rgba(1, *rgb("ffe19a", 0))
    c.set_source(glow); c.paint()
    lift = 90 * (1 - closed)
    c.set_line_width(64); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*rgb("cfc8b8"))
    c.move_to(405, y + 40 - lift); c.line_to(405, y - 90 - lift); c.arc(540, y - 90 - lift, 135, math.pi, 2 * math.pi)
    c.line_to(675, y + 40 - (lift if closed >= 1 else lift + 40)); c.stroke()
    box(c, 320, y, 440, 390, 66, "d9993a"); box(c, 346, y + 24, 388, 130, 46, "f0bd5c", .7)
    oval(c, 540, y + 180, 48, 48, "5a3414"); box(c, 516, y + 190, 48, 100, 20, "5a3414")


def prop_card(c, t, title, category):
    y = 420 + 60 * max(0, 1 - t * 2.5) ** 2 + math.sin(t * 1.6) * 8
    box(c, 196, y + 16, 700, 860, 60, "2b1608", .3); box(c, 180, y, 700, 860, 60, "f7ecd2")
    words, rows = title.split(), [""]
    for w in words:
        if rows[-1] and len(rows[-1]) + len(w) > 13:
            rows.append(w)
        else:
            rows[-1] = (rows[-1] + " " + w).strip()
    for i, row in enumerate(rows[:3]):
        fit_text(c, row, 530, y + 130 + i * 88, 78, 620, "4a2a14")
    cy, pulse = y + 580, 1 + .03 * math.sin(t * 5)
    c.save(); c.translate(530, cy); c.scale(pulse, pulse)
    if category == "food":
        for dx in (-70, 0, 70):
            line(c, [(dx, -110), (dx + 30, -150), (dx, -200)], 14, "c9b89a")
        c.new_path(); c.arc(0, -40, 200, 0, math.pi); c.close_path(); fill(c, "c96d3c")
        oval(c, 0, -40, 200, 46, "f0bd5c")
        for dx, col in ((-90, "5f8a48"), (0, "b9483a"), (90, "5f8a48")):
            oval(c, dx, -55, 36, 24, col)
    elif category == "nature":
        c.move_to(-150, 130); c.curve_to(-210, -90, -20, -220, 180, -180); c.curve_to(190, 30, 40, 180, -150, 130); fill(c, "5f8a48")
        line(c, [(-200, 185), (-20, 20), (130, -130)], 18, "f7ecd2")
    elif category == "science":
        for ang in (0, 60, 120):
            c.save(); c.rotate(math.radians(ang)); c.scale(230, 80); c.new_path(); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
            c.set_line_width(14); c.set_source_rgba(*rgb("3f5f8a")); c.stroke()
        oval(c, 0, 0, 52, 52, "d9993a")
        oval(c, 230 * math.cos(t * 3), 80 * math.sin(t * 3), 24, 24, "b9483a")
    else:
        for k in range(10):
            a, r = -math.pi / 2 + k * math.pi / 5, 210 if k % 2 == 0 else 95
            (c.line_to if k else c.move_to)(r * math.cos(a), r * math.sin(a))
        c.close_path(); fill(c, "f0b84a")
    c.restore()


# ---------------------------------------------------------------- directing
def direct(beat, i, n, warm_set, category="tech"):
    say = str(beat.get("say_en") or beat.get("say", "")).lower()
    has = lambda pat: re.search(r"\b(" + pat + r")", say)  # noqa: E731
    mood = "calm"
    if has("scam|warn|fake|steal|stolen|risk|danger|attack|breach|leak|hack|catch|careful|suspicious|never|don't|lost|problem|flaw|bug"):
        mood = "worried"
    elif i == 0 or has("surpris|imagine|did you|what if"):
        mood = "surprised"
    if i == n - 1 or has("today|safe|protect|fix|easy|enjoy"):
        mood = "happy"
    if i == 0:
        shot = "single"
    elif i == n - 1:
        shot = "duo"
    elif has("password|passkey|lock|encrypt|private|secur|protect|code|sign in|log in"):
        shot = "lock"
    else:
        shot = ("phone", "duo", "phone", "single")[(i - 1) % 4]
    st = {"set": "night" if mood == "worried" and i % 2 else warm_set[i % len(warm_set)], "shot": shot, "mood": mood}
    if category != "tech":  # everyday topics: no phone screens, and warning words don't turn the scene dark
        st = {"set": warm_set[i % len(warm_set)], "shot": ("single", "card", "duo", "card", "single", "duo")[i % 6],
              "mood": "surprised" if i == 0 else "happy" if i >= n - 2 else "calm"}
    st.update({k: v for k, v in (beat.get("story") or {}).items() if v})
    return st


class Scene:
    def __init__(self, st, beat, i, start, end, category="tech", words=()):
        self.st, self.i, self.start, self.end, self.category, self.words = st, i, start, end, category, words
        self.title = str(beat.get("headline") or (beat.get("visual") or {}).get("title") or "RARK").upper()
        if self.title.isascii():
            self.title = self.title[:22]
        random.seed(i * 97 + 5)
        self.bg = np.zeros((H, W, 4), np.uint8)
        surf = cairo.ImageSurface.create_for_data(memoryview(self.bg).cast('B'), cairo.FORMAT_ARGB32, W, H)
        SETS.get(st["set"], set_home)(cairo.Context(surf))
        surf.flush()
        blur = 9 if st["shot"] in ("phone", "lock", "card") else 2
        self.bg = cv2.GaussianBlur(self.bg, (0, 0), blur)
        self.buf = self.bg.copy()
        self.surf = cairo.ImageSurface.create_for_data(memoryview(self.buf).cast('B'), cairo.FORMAT_ARGB32, W, H)
        self.dust = [(random.uniform(0, W), random.uniform(0, H), random.uniform(2, 7), random.uniform(.2, 6.3)) for _ in range(46)]

    def mouth(self, now):
        for w in self.words:
            if w["s"] <= now < w["e"]:
                d = max(.05, w["e"] - w["s"])
                beats = max(1, round(d / .17))  # roughly one opening per syllable
                return (.35 + .65 * abs(math.sin(math.pi * beats * (now - w["s"]) / d)))
        return 0.0

    def frame(self, now):
        t = now - self.start
        drift = 22 * math.sin(now * .35 + self.i)  # the background moves apart from the people, for depth
        cv2.warpAffine(self.bg, np.float32([[1.05, 0, -27 + drift], [0, 1.05, -48]]), (W, H), dst=self.buf,
                       flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        self.surf.mark_dirty()
        c = cairo.Context(self.surf)
        shot, mood = self.st["shot"], self.st["mood"]
        lead, friend = ("anu", "appu") if (self.i // 2) % 2 == 0 else ("appu", "anu")
        talk = self.mouth(now)
        enter = (1 - min(1.0, t / .6)) ** 3  # ease in at the start of each scene
        if shot == "phone":
            prop_phone(c, t, self.title, mood)
        elif shot == "card":
            prop_card(c, t, self.title, self.category)
        elif shot == "lock":
            prop_lock(c, t, mood)
        elif shot == "duo":
            person(c, lead, 320, 1540, .96, mood, t, look=1, phone=self.category == "tech", talk=talk, speaking=True)
            person(c, friend, 790 + 260 * enter, 1540, .9, "happy" if mood == "happy" else "surprised", t, look=-1)
        else:
            person(c, lead, 540, 1680 + 90 * enter, 1.34, mood, t, phone=self.category == "tech" and mood != "happy", talk=talk, speaking=True)
        for x, y, r, ph in self.dust:
            a = .18 + .22 * (0.5 + 0.5 * math.sin(now * 1.3 + ph))
            oval(c, (x + 26 * math.sin(now * .4 + ph)) % W, (y - now * 14 * (r / 5)) % H, r, r, "fff0c4", a)
        if self.st["set"] in ("forest", "courtyard"):  # falling leaves
            for j in range(7):
                ly = (now * (70 + j * 9) + j * 330) % 1500
                lx = (j * 167 + 60 * math.sin(now * 1.4 + j)) % W
                c.save(); c.translate(lx, ly); c.rotate(math.sin(now * 2 + j)); c.scale(1, .45)
                c.new_path(); c.arc(0, 0, 17, 0, 2 * math.pi); c.restore(); fill(c, "8e9a3c", .85)
        self.surf.flush()
        k = min(1.0, max(0.0, t / max(.1, self.end - self.start)))
        k = k * k * (3 - 2 * k)
        zoom = 1.02 + .09 * (k if self.i % 2 == 0 else 1 - k)
        fx, fy = W / 2 + (30 if self.i % 3 == 0 else -30) * (k - .5), H * .46
        m = np.float32([[zoom, 0, W / 2 - zoom * fx], [0, zoom, H * .46 - zoom * fy]])
        return cv2.warpAffine(self.buf, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[:, :, :3]


def make_vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1 - .42 * np.clip((((x - W / 2) / (W * .72)) ** 2 + ((y - H * .44) / (H * .6)) ** 2) - .25, 0, 1)
    v *= 1 - .55 * np.clip((y - H * .62) / (H * .26), 0, 1)  # darker floor so captions read
    return cv2.merge([(v * 255).astype(np.uint8)] * 3)


# ---------------------------------------------------------------- captions
def ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def esc(s):
    return str(s).replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ").strip()


COLOURS = ["&H4FD2FF&", "&HA98CFF&", "&H8CE6A6&", "&HF2C58F&"]  # yellow, pink, green, blue (ASS is BGR)


FONTS = {"ta": "Noto Sans Tamil", "ml": "Noto Sans Malayalam", "hi": "Noto Sans Devanagari"}


def build_ass(topic, timing):
    D = timing["duration"]
    FONT_ = FONTS.get(topic.get("language"), FONT)
    head = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "ScaledBorderAndShadow: yes", "",
            "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
            f"Style: Cap,{FONT_},76,&H00F4FBFF,&H00F4FBFF,&H00101C30,&H78000000,-1,0,0,0,100,100,0,0,1,5,3,8,110,110,1400,1",
            f"Style: Tag,{FONT},34,&H50F4FBFF,&H50F4FBFF,&H80101C30,&H00000000,-1,0,0,0,100,100,6,0,1,2,0,8,60,60,110,1",
            f"Style: Src,{FONT},32,&H30F4FBFF,&H30F4FBFF,&H00101C30,&H00000000,0,0,0,0,100,100,0,0,1,3,0,2,90,90,250,1",
            "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    ev = [f"Dialogue: 1,{ts(0)},{ts(D)},Tag,,0,0,0,,RARK"]
    for n, chunk in enumerate(timing.get("chunks", [])):
        words = chunk["words"]
        key = next((j for j, w in enumerate(words) if w.get("hot")), None)
        if key is None:
            key = max(range(len(words)), key=lambda j: len(words[j]["w"]))
        for j, w in enumerate(words):
            s = chunk["s"] if j == 0 else w["s"]
            e = words[j + 1]["s"] if j + 1 < len(words) else chunk["e"]
            if e - s < .02:
                continue
            parts = []
            for k, x in enumerate(words):
                col = "{\\c" + COLOURS[n % 4] + "}" if k == key else ""
                if k > j:  # not spoken yet: keep its place, invisible
                    parts.append("{\\alpha&HFF&}" + esc(x["w"]) + "{\\r}")
                else:
                    parts.append(col + esc(x["w"]) + "{\\r}")
            ev.append(f"Dialogue: 3,{ts(s)},{ts(e)},Cap,,0,0,0,,{' '.join(parts)}")
    src = esc(topic.get("source", ""))
    if src:
        ev.append(f"Dialogue: 1,{ts(max(0, D - 3.6))},{ts(D)},Src,,0,0,0,,Source: {src}")
    return "\n".join(head + ev) + "\n"


def main(topic_path, project):
    topic = json.load(open(topic_path, encoding="utf-8"))
    timing = json.load(open(os.path.join(project, "timing.json"), encoding="utf-8"))
    D, tb = timing["duration"], timing["beats"]
    rnd = random.Random(topic.get("id", ""))
    category = topic.get("category", "tech")
    warm = CATEGORY_SETS.get(category) or rnd.sample(["courtyard", "home", "office"], 3)
    scenes = []
    for i, b in enumerate(tb):
        start = 0.0 if i == 0 else b["start"]
        end = tb[i + 1]["start"] if i + 1 < len(tb) else D
        beat = topic["beats"][i]
        scenes.append(Scene(direct(beat, i, len(tb), warm, category), beat, i, start, end, category, b.get("words", [])))
    open(os.path.join(project, "sub.ass"), "w", encoding="utf-8").write(build_ass(topic, timing))
    vig = make_vignette()
    enc = subprocess.Popen(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-vf", "ass=sub.ass:shaping=complex,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                            "-movflags", "+faststart", "video.mp4"], stdin=subprocess.PIPE, cwd=project)
    cur = 0
    for f in range(math.ceil(D * FPS)):
        now = f / FPS
        while cur + 1 < len(scenes) and now >= scenes[cur + 1].start:
            cur += 1
        img = scenes[cur].frame(now)
        since = now - scenes[cur].start
        if cur and since < FADE:
            a = since / FADE
            img = cv2.addWeighted(img, a, scenes[cur - 1].frame(now), 1 - a, 0)
        enc.stdin.write(cv2.multiply(img, vig, scale=1 / 255).tobytes())
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError("ffmpeg failed")
    print(f"story: video.mp4 written, {D:.1f}s, " + ", ".join(f"{s.st['set']}/{s.st['shot']}" for s in scenes))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
