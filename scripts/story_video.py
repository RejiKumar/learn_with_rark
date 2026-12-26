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


def pine(c, x, y, s, col):
    box(c, x - 14 * s, y - 70 * s, 28 * s, 80 * s, 4, "5a3a20")
    for k in range(3):
        by, w = y - 60 * s - k * 100 * s, (135 - k * 28) * s
        c.move_to(x - w, by); c.line_to(x, by - 170 * s); c.line_to(x + w, by); c.close_path(); fill(c, col)


def set_beach(c):
    gradient(c, "bfe6f2", "fbe7b4", 0, 900)
    oval(c, 790, 300, 150, 150, "fff3c4", .85)
    gradient(c, "4fa8c4", "8fd0d8", 860, 1100)
    for i in range(7):
        y0 = 950 + (i % 3) * 36
        line(c, [(i * 170 - 40, y0), (i * 170 + 40, y0 - 16), (i * 170 + 120, y0)], 8, "e9f7f6", .75)
    box(c, 250, 880, 130, 22, 8, "7a4a28")
    c.move_to(318, 874); c.line_to(318, 720); c.line_to(404, 858); c.close_path(); fill(c, "f7ecd2")
    gradient(c, "f1d59b", "d9ac6c", 1090, H)
    palm(c, 110, 1230, 1.3, "5f8a48"); palm(c, 960, 1210, 1.0, "6b9650")
    for _ in range(140):
        oval(c, random.uniform(0, W), random.uniform(1130, H), random.uniform(3, 8), 3, "c9a064", .6)


def set_market(c):
    gradient(c, "f6d9a0", "e3a867", 0, 1300)
    line(c, [(0, 190), (540, 390), (1080, 190)], 6, "6b3f22")
    for i in range(13):
        t = i / 12
        fx, fy = t * 1080, 190 + 400 * t * (1 - t) * .98
        c.move_to(fx - 24, fy); c.line_to(fx + 24, fy); c.line_to(fx, fy + 62); c.close_path()
        fill(c, ("b9483a", "2f8578", "d9a03f", "7a5aa0")[i % 4])
    for x, cols, aw in ((30, ("c9462e", "e9a23b"), "b9483a"), (390, ("6c9a3a", "c9462e"), "2f8578"), (750, ("e9a23b", "8e4a8a"), "d9993a")):
        for j in range(6):
            box(c, x + j * 50, 520, 50, 150, 0, aw if j % 2 == 0 else "f7ecd2")
        box(c, x - 6, 668, 312, 22, 10, "7a4a28")
        box(c, x + 6, 800, 288, 330, 10, "9a6234"); box(c, x - 6, 770, 312, 44, 10, "7a4a28")
        for i in range(5):
            oval(c, x + 38 + i * 56, 742, 29, 29, cols[i % 2])
    gradient(c, "b88450", "6e4524", 1160, H)


def set_classroom(c):
    gradient(c, "f1dfb0", "dcb878", 0, 1300)
    box(c, 90, 330, 700, 420, 16, "7a4a28"); box(c, 112, 352, 656, 376, 8, "2f4a3e")
    line(c, [(170, 440), (520, 440)], 10, "f2f0e4", .85); line(c, [(170, 520), (660, 520)], 10, "f2f0e4", .7)
    c.new_path(); c.arc(640, 620, 46, 0, 2 * math.pi); c.set_line_width(8); c.set_source_rgba(*rgb("f6d365")); c.stroke()
    box(c, 112, 728, 656, 14, 4, "d9c9a0")
    window(c, 830, 380, 170, 330, "bfe3ee", "fbe8b0")
    oval(c, 500, 250, 56, 56, "7a4a28"); oval(c, 500, 250, 46, 46, "f7ecd2")
    line(c, [(500, 250), (500, 218)], 6, "3a2418"); line(c, [(500, 250), (526, 258)], 6, "3a2418")
    for x in (50, 420, 790):
        box(c, x, 1010, 240, 28, 8, "9a6234")
        box(c, x + 20, 1038, 18, 200, 6, "6b3f22"); box(c, x + 202, 1038, 18, 200, 6, "6b3f22")
    gradient(c, "b98a52", "6b4423", 1300, H)


def set_farm(c):
    gradient(c, "cfe9f0", "fdeab8", 0, 900)
    oval(c, 250, 300, 130, 130, "fff3c4", .8)
    for x, r, col in ((150, 380, "8fb27a"), (700, 460, "7da468"), (1050, 340, "8fb27a")):
        oval(c, x, 1000, r, 260, col)
    gradient(c, "9fc46a", "5f8a3a", 900, 1250)
    for i in range(10):
        y = 960 + i * 32
        line(c, [(0, y), (W, y + (i % 2) * 10)], 10 + i, "7fae52", .8)
    box(c, 700, 760, 230, 160, 6, "c9a064")
    c.move_to(670, 770); c.line_to(815, 650); c.line_to(960, 770); c.close_path(); fill(c, "8a5a30")
    box(c, 790, 830, 52, 90, 6, "5a3414")
    palm(c, 120, 1100, 1.1, "4f7a3a"); palm(c, 560, 1060, .8, "5f8a48")
    gradient(c, "8a5a30", "4a2c14", 1250, H)
    for _ in range(80):
        oval(c, random.uniform(0, W), random.uniform(1270, H), random.uniform(3, 8), 3, "6b4423", .6)


def set_mountain(c):
    gradient(c, "d6ecf4", "f6e8c4", 0, 1000)
    oval(c, 840, 300, 120, 120, "fff3c4", .8)
    for apex, col in (((300, 420), "8aa0b8"), ((760, 330), "6f89a6")):
        c.move_to(apex[0] - 460, 1000); c.line_to(*apex); c.line_to(apex[0] + 460, 1000); c.close_path(); fill(c, col)
        ax, ay = apex
        c.move_to(ax - 66, ay + 112); c.line_to(ax, ay); c.line_to(ax + 66, ay + 112)
        c.line_to(ax + 30, ay + 90); c.line_to(ax, ay + 126); c.line_to(ax - 30, ay + 90); c.close_path(); fill(c, "f7f4ec")
    c.move_to(-200, 1100); c.line_to(150, 640); c.line_to(560, 1100); c.close_path(); fill(c, "7d9a80")
    gradient(c, "7fb8d8", "a9d6e4", 1000, 1180)
    gradient(c, "8fae52", "4a6a30", 1170, H)
    for x, s in ((60, 1.0), (980, 1.15), (880, .8), (180, .7)):
        pine(c, x, 1230, s, "3f6a3a")


def set_city(c):
    gradient(c, "3c3a6e", "f4a566", 0, 1100)
    oval(c, 540, 900, 190, 190, "ffd9a0", .6)
    for x in range(-40, W, 120):
        h, w = random.randint(260, 700), random.randint(90, 130)
        box(c, x, 1180 - h, w, h, 4, "2b2748")
        for wy in range(1180 - h + 30, 1150, 56):
            for wx in range(x + 16, x + w - 20, 36):
                if random.random() < .5:
                    box(c, wx, wy, 18, 26, 3, "ffd27a", .9)
    gradient(c, "6b4a3a", "3a2420", 1180, H)
    box(c, 0, 1160, W, 30, 0, "8a6a52")


def set_library(c):
    gradient(c, "9a6234", "c98f55", 0, 1300)
    for y in (300, 560, 820):
        box(c, 40, y + 120, 1000, 22, 6, "5a3414")
        x = 60
        while x < 1000:
            w, h = random.randint(34, 62), random.randint(90, 150)
            box(c, x, y + 120 - h, w, h, 4, random.choice(("b9483a", "2f8578", "d9a03f", "3f4f6e", "8a3d27", "7a9a4a", "e9c46a")))
            x += w + 4
    glow = cairo.RadialGradient(880, 1000, 10, 880, 1000, 560)
    glow.add_color_stop_rgba(0, *rgb("ffd98a", .5)); glow.add_color_stop_rgba(1, *rgb("ffd98a", 0))
    c.set_source(glow); c.paint()
    line(c, [(880, 1200), (880, 1020)], 14, "3a2418"); oval(c, 880, 990, 66, 44, "ffe4a0")
    gradient(c, "6b3f22", "3a2010", 1300, H)


def banana(c, x, y, s):
    box(c, x - 12 * s, y - 200 * s, 24 * s, 210 * s, 8, "7a8a4a")
    for ang, ln in ((-160, 190), (-120, 170), (-60, 170), (-20, 190), (-90, 150)):
        a = math.radians(ang)
        c.save(); c.translate(x, y - 200 * s); c.rotate(a + math.pi / 2 * 0); c.scale(ln * s, 46 * s)
        c.new_path(); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); fill(c, "6fa046")


def set_backwater(c):
    gradient(c, "fbe3b0", "bfe3e0", 0, 900)
    oval(c, 760, 360, 140, 140, "fff3c4", .85)
    gradient(c, "6fb0a8", "3f8a86", 900, 1300)
    for i in range(8):
        palm(c, i * 150 + 20, 930, .55 + (i % 3) * .08, "3f6a3a")
    for i in range(8):
        line(c, [(i * 150, 1000 + (i % 3) * 60), (i * 150 + 80, 990 + (i % 3) * 60), (i * 150 + 150, 1000 + (i % 3) * 60)], 8, "d9f0ea", .55)
    box(c, 140, 960, 560, 74, 20, "5a3a20")
    c.new_path(); c.arc(420, 960, 260, math.pi, 2 * math.pi); c.close_path(); fill(c, "c9a064")
    for k in range(-3, 4):
        line(c, [(420 + k * 70, 960), (420 + k * 50, 780)], 5, "8a6a3a", .7)
    box(c, 160, 900, 520, 12, 4, "7a4a28")
    oval(c, 880, 1100, 150, 20, "5a3a20"); line(c, [(780, 1090), (990, 1060)], 8, "5a3a20")
    gradient(c, "7aa04a", "3f5a28", 1290, H)
    palm(c, 80, 1330, 1.4, "3f6a3a"); banana(c, 960, 1350, 1.0)


def set_village(c):
    gradient(c, "cfe9f0", "fbe9bd", 0, 1000)
    oval(c, 850, 300, 130, 130, "fff3c4", .8)
    gradient(c, "8fb85a", "5f8a3a", 960, 1300)
    box(c, 190, 700, 600, 310, 6, "f3ead0")
    c.move_to(130, 710); c.line_to(300, 520); c.line_to(680, 520); c.line_to(850, 710); c.close_path(); fill(c, "b9483a")
    for k in range(7):
        line(c, [(150 + k * 4 + k * 12, 700 - k * 0), (310 + k * 52, 530)], 3, "8a2f26", .5)
    for yy in (580, 640):
        line(c, [(170, yy + 40), (810, yy + 40)], 3, "8a2f26", .4)
    box(c, 210, 740, 560, 24, 4, "7a4a28")
    for x in (230, 380, 590, 740):
        box(c, x, 760, 22, 250, 4, "7a4a28")
    box(c, 440, 790, 120, 190, 8, "4a2c18")
    box(c, 250, 800, 90, 120, 6, "7a4a28"); box(c, 640, 800, 90, 120, 6, "7a4a28")
    palm(c, 90, 1090, 1.2, "3f6a3a"); palm(c, 1000, 1080, 1.0, "4f7a3a")
    banana(c, 860, 1130, 1.0); banana(c, 170, 1160, .8)
    gradient(c, "d9b480", "8a5a30", 1290, H)
    for _ in range(90):
        oval(c, random.uniform(0, W), random.uniform(1310, H), random.uniform(3, 8), 3, "a07a48", .6)


def set_tea_hills(c):
    gradient(c, "dff0f0", "f6efd0", 0, 1300)
    for k, (y0, col) in enumerate(((820, "9fc48a"), (940, "7fae6a"), (1060, "5f9a4a"), (1180, "4a8a3a"))):
        c.move_to(-20, 1300); c.line_to(-20, y0)
        c.curve_to(250, y0 - 160 + k * 20, 600, y0 + 40, W + 20, y0 - 90 - k * 10); c.line_to(W + 20, 1300); c.close_path(); fill(c, col)
        for r in range(5):
            line(c, [(0, y0 + 30 + r * 26), (W / 2, y0 - 70 + r * 26 + k * 10), (W, y0 - 20 + r * 26)], 5, darken(col, .82), .5)
    mist = cairo.LinearGradient(0, 760, 0, 1000)
    mist.add_color_stop_rgba(0, 1, 1, 1, 0); mist.add_color_stop_rgba(.5, 1, 1, 1, .35); mist.add_color_stop_rgba(1, 1, 1, 0)
    c.set_source(mist); c.rectangle(0, 760, W, 240); c.fill()
    gradient(c, "7aa04a", "3f5a28", 1260, H)
    box(c, 780, 1010, 120, 80, 4, "d9c9a0"); c.move_to(765, 1015); c.line_to(840, 960); c.line_to(915, 1015); c.close_path(); fill(c, "8a5a30")


def set_temple_street(c):
    gradient(c, "bfe3f0", "fbe3b0", 0, 1200)
    cx = 540
    cols = ("c9694a", "f3e3c0", "d9993a", "b9483a", "e9d2a0", "c9694a", "f3e3c0")
    for k in range(7):
        w = 560 - k * 62
        yb, yt = 1130 - k * 100, 1130 - (k + 1) * 100
        c.move_to(cx - w / 2, yb); c.line_to(cx + w / 2, yb); c.line_to(cx + w / 2 - 26, yt); c.line_to(cx - w / 2 + 26, yt); c.close_path(); fill(c, cols[k])
        box(c, cx - w / 2 - 8, yb - 14, w + 16, 16, 4, "8a3d27")
        for j in range(-1, 2):
            box(c, cx + j * (w / 3.6) - 14, yt + 26, 28, 44, 12, "4a2c18", .75)
    oval(c, cx, 410, 110, 40, "c9694a")
    for j in (-40, 0, 40):
        oval(c, cx + j, 360, 12, 24, "e0b030")
    box(c, cx - 78, 1000, 156, 130, 40, "2a160c")
    for side in (-1, 1):
        for i in range(3):
            xx = cx + side * (330 + i * 150)
            box(c, xx - 55, 1010, 110, 130, 0, "ffffff" if i % 2 else "c9462e")
            box(c, xx - 55, 1010, 110, 130, 0, "c9462e" if i % 2 else "ffffff", .0)
        box(c, cx + side * 250 - 12, 1000, 24, 140, 4, "d9c9a0")
    gradient(c, "d8b88a", "a8845a", 1140, H)
    for row in range(5):
        for i in range(-3, 4):
            ox = 540 + (i + (row % 2) * .5) * (150 + row * 18)
            oy = 1400 + row * 62
            oval(c, ox, oy, 5, 3, "ffffff", .9)
            if i != 3:
                line(c, [(ox, oy), (ox + 40 + row * 4, oy + 24), (ox, oy + 48)], 3, "ffffff", .55)


SETS = {"courtyard": set_courtyard, "home": set_home, "office": set_office, "night": set_night,
        "kitchen": set_kitchen, "forest": set_forest, "space": set_space, "beach": set_beach, "market": set_market,
        "classroom": set_classroom, "farm": set_farm, "mountain": set_mountain, "city": set_city, "library": set_library,
        "backwater": set_backwater, "village": set_village, "tea_hills": set_tea_hills, "temple_street": set_temple_street}
SET_POOL = {"tech": ["office", "home", "courtyard", "city", "library", "classroom"],
            "food": ["kitchen", "home", "market", "farm", "courtyard", "beach"],
            "nature": ["forest", "farm", "mountain", "beach", "courtyard"],
            "science": ["space", "classroom", "library", "night", "office", "mountain"],
            "kids": ["home", "classroom", "courtyard", "forest", "beach", "market"],
            "space": ["space", "night", "mountain", "city"],
            "history": ["courtyard", "library", "market", "night", "city"],
            "geography": ["mountain", "beach", "forest", "city", "farm", "market"],
            "language": ["classroom", "library", "office", "market", "courtyard"],
            "life": ["home", "kitchen", "market", "city", "courtyard", "beach", "office"],
            "safety": ["office", "home", "city", "night", "library", "courtyard"],
            "society": ["city", "classroom", "market", "courtyard", "library", "home", "office"]}
ADULTS = [("woman", "man"), ("man", "woman"), ("grandpa", "woman"), ("woman", "grandma")]

REGION_SETS = {"ml": ["backwater", "village", "tea_hills", "beach", "market", "home", "kitchen", "classroom", "forest"],
               "ta": ["temple_street", "farm", "beach", "tea_hills", "market", "city", "classroom", "home", "kitchen", "courtyard"]}
REGION_HOME = {"ml": ["backwater", "village", "tea_hills"], "ta": ["temple_street", "farm", "market"]}

# ---------------------------------------------------------------- characters: a new cast for every video
SKINS = ["f0c8a4", "dfaa7c", "c68660", "b9764e", "8d5a3b", "6e4630"]
HAIRS = ["24140f", "1c100b", "3a2416", "55341c"]
OUTFITS = [("2f8578", "e9c46a", "7b3b4c"), ("d9a03f", "8a3d27", "3f4f6e"), ("b9483a", "f7ecd2", "3f4f6e"),
           ("3f6f9a", "e9c46a", "5a4a3a"), ("7a5aa0", "f2c14e", "3a4a5a"), ("5f8a48", "f7ecd2", "6b4a3a"),
           ("d9648a", "f7ecd2", "3f5f7a"), ("e08a3a", "3f4f6e", "4a4a6a")]
KIND = {"girl": dict(size=.86, hs=1.1, styles=["pony", "bun", "bob", "curly"], ear=True, glasses=.2, stache=0),
        "boy": dict(size=.86, hs=1.1, styles=["short", "cap", "curly"], ear=False, glasses=.25, stache=0),
        "woman": dict(size=1.0, hs=1.0, styles=["long", "bun", "pony", "bob", "curly"], ear=True, glasses=.3, stache=0),
        "man": dict(size=1.0, hs=1.0, styles=["short", "curly", "cap"], ear=False, glasses=.25, stache=.5),
        "grandma": dict(size=.94, hs=1.0, styles=["bun"], ear=True, glasses=1, stache=0, grey=True),
        "grandpa": dict(size=.94, hs=1.0, styles=["short"], ear=False, glasses=1, stache=1, grey=True)}
PAIRS = [("girl", "boy"), ("woman", "man"), ("grandma", "girl"), ("grandpa", "boy"), ("man", "girl"), ("woman", "boy"),
         ("girl", "girl"), ("boy", "boy"), ("woman", "girl"), ("man", "boy")]
KID_PAIRS = [("girl", "boy"), ("grandma", "girl"), ("grandpa", "boy"), ("girl", "girl"), ("boy", "boy")]


def darken(h, k):
    return "".join(f"{int(int(h[i:i + 2], 16) * k):02x}" for i in (0, 2, 4))


SILK_TA = [("b3204a", "e0b030"), ("1f6f4a", "e0b030"), ("d9731f", "7a1d2a"), ("2f4fa0", "e0b030"), ("6a2a8a", "e0b030"), ("c9362a", "e8c050")]
BLOUSE = ["9b2d30", "2f6f5a", "c9a14a", "3f4f8a", "7a3a6a", "d9731f"]
SHIRTS = ["8fb0d0", "d9c7a0", "9cc0a0", "e0b8a0", "c0c8e0", "f4efe2"]
LIGHT_SKIN, BLONDE, AUBURN = "f6d3b8", "d2a24c", "8a3a1c"


def make_person(rnd, kind, taken, region="world"):
    k = KIND[kind]
    top, trim, bottom = rnd.choice([o for o in OUTFITS if o[0] not in taken] or OUTFITS)
    trim2, out, detail = trim, "casual", rnd.choice([None, None, "zip", "pocket"])
    flowers_, pottu, stache = False, False, rnd.random() < k["stache"]
    skins, hairs = SKINS, HAIRS
    if region in ("ml", "ta"):  # Kerala and Tamil Nadu: skin tones, black hair, traditional clothes
        skins, hairs, detail = SKINS[2:], HAIRS[:2], None
        female = kind in ("girl", "woman", "grandma")
        if female:
            pottu = True
            flowers_ = region == "ta" or rnd.random() < .5
            if kind != "girl" or rnd.random() < .7:
                out = "saree" if kind != "girl" else "pavada"
            if out == "saree":
                if region == "ml" or kind == "grandma":
                    bottom, trim2, top = ("f3ead0", "d4a73a", rnd.choice(BLOUSE)) if region == "ml" else (darken(rnd.choice(SILK_TA)[0], .9), "d9c9a0", "f1ede0")
                    if kind == "grandma":
                        bottom, trim2, top = "f1ece0", "b9a060", "f1ece0"
                else:
                    bottom, trim2 = rnd.choice(SILK_TA); top = rnd.choice(BLOUSE)
                trim = trim2
            elif out == "pavada":
                if region == "ml":
                    bottom, trim2, top = "f3ead0", "d4a73a", rnd.choice(BLOUSE)
                else:
                    bottom, trim2 = rnd.choice(SILK_TA); top = rnd.choice(BLOUSE)
                trim = trim2
        else:
            if kind in ("man", "grandpa") or (kind == "boy" and rnd.random() < .3):
                out = "mundu"
                bottom, trim2 = ("f6f1e4", "d4a73a") if region == "ml" else ("f6f1e4", rnd.choice(["8a2a2a", "2a4a8a", "d4a73a"]))
                top = "f6f1e4" if region == "ml" else rnd.choice(SHIRTS)
                trim = trim2
            stache = stache or (region == "ta" and kind in ("man", "grandpa"))
    else:
        skins = SKINS + [LIGHT_SKIN, LIGHT_SKIN]
        hairs = HAIRS + [BLONDE, AUBURN]
    skin = rnd.choice(skins)
    return {"kind": kind, "skin": skin, "shade": darken(skin, .84), "hair": "bdb8ae" if k.get("grey") else rnd.choice(hairs),
            "top": top, "trim": trim, "trim2": trim2, "bottom": bottom, "style": rnd.choice(k["styles"]),
            "glasses": rnd.random() < k["glasses"], "stache": stache, "ear": k["ear"], "size": k["size"], "hs": k["hs"],
            "pattern": rnd.choice([None, None, "stripes", "dots"]) if out == "casual" else None, "ph": rnd.randint(1, 9),
            "outfit": out, "detail": detail, "flowers": flowers_, "pottu": pottu}


def ell(c, x, y, rx, ry):
    c.save(); c.translate(x, y); c.scale(rx, ry); c.new_sub_path(); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()


def side_shade(c, path_fn, x0, x1, a=.3, lit=.12):
    """light from the upper left: a soft highlight on one side, a soft shadow on the other"""
    c.save(); path_fn(); c.clip()
    g = cairo.LinearGradient(x0, 0, x1, 0)
    g.add_color_stop_rgba(0, 1, 1, 1, lit); g.add_color_stop_rgba(.45, 0, 0, 0, 0); g.add_color_stop_rgba(1, .08, .03, 0, a)
    c.set_source(g); c.paint(); c.restore()


def flowers(c, pts, r=9):
    for fx, fy in pts:
        oval(c, fx, fy, r, r, "fffdf2"); oval(c, fx, fy, r * .38, r * .38, "e9d27a")


def person(c, p, x, y, s, mood, t, look=0.0, phone=False, talk=0.0, speaking=False):
    """(x, y) is the point between the feet; height is about 900*s."""
    s = s * p["size"]
    bob = math.sin(t * 2.2 + p["ph"]) * 5
    blink = ((t + p["ph"] * .7) % 3.4) < .13
    out, st, hair = p["outfit"], p["style"], p["hair"]
    c.save(); c.translate(x, y); c.scale(s, s)
    sh = cairo.RadialGradient(0, 0, 10, 0, 0, 230)
    sh.add_color_stop_rgba(0, .15, .07, .02, .42); sh.add_color_stop_rgba(1, .15, .07, .02, 0)
    c.save(); c.scale(1, .17); c.set_source(sh); c.arc(0, 0, 230, 0, 2 * math.pi); c.fill(); c.restore()
    long_cloth = out in ("saree", "pavada", "mundu")
    if long_cloth:
        flare = 60 if out == "pavada" else 0
        c.new_path(); c.move_to(-140, -225); c.curve_to(-150 - flare, -120, -165 - flare, -60, -170 - flare, -38)
        c.curve_to(-60, -22, 60, -22, 170 + flare, -38); c.curve_to(165 + flare, -60, 150 + flare, -120, 140, -225); c.close_path()
        fill(c, p["bottom"])
        side_shade(c, lambda: (c.new_path(), c.move_to(-170 - flare, -225), c.line_to(170 + flare, -225), c.line_to(175 + flare, -20), c.line_to(-175 - flare, -20), c.close_path()),
                   -170, 170, .32, .1)
        for fx in (-70, 10, 85):
            line(c, [(fx, -215), (fx + 8, -120), (fx - 6, -42)], 7, "000000", .08)
        line(c, [(-168 - flare, -48), (0, -30), (168 + flare, -48)], 17, p["trim2"])
        for d in (-1, 1):
            oval(c, d * 70, -14, 62, 28, "3b241a")
    else:
        for d in (-1, 1):
            box(c, d * 62 - 34, -230, 68, 215, 30, p["bottom"])
            box(c, d * 62 - 34 + (30 if d < 0 else 0), -230, 38, 215, 20, "000000", .10)
            oval(c, d * 70, -14, 62, 30, "3b241a")
    c.translate(0, bob)
    breath = math.sin(t * 2.2) * .007
    c.translate(0, -200); c.scale(1 - breath, 1 + breath); c.translate(0, 200)
    g = min(1.0, max(0.0, t * 2 - .4)) * (.5 + .5 * math.sin(t * 2.6)) if speaking else 0.0  # hand gesture while talking
    hand_r = (128, -360) if not phone else (58, -340)
    sleeve = p["top"] if out != "saree" else p["top"]
    for d in (-1, 1):
        hx, hy = (-150 - 75 * g, -250 - 170 * g) if d < 0 else (hand_r if phone else (150, -250))
        line(c, [(d * 105, -440), (d * (185 + (30 * g if d < 0 else 0)), -340), (hx, hy)], 62, sleeve)
        line(c, [(d * 105, -440), (d * (185 + (30 * g if d < 0 else 0)), -340), (hx, hy)], 62, "000000", .06 if d < 0 else .16)
        oval(c, hx, hy, 34, 34, p["skin"]); oval(c, hx + 7, hy + 9, 24, 22, p["shade"], .35)
        if out in ("saree", "pavada") and p["kind"] != "boy":  # bangles
            line(c, [(hx - 22, hy + 38), (hx + 22, hy + 38)], 9, "e0b030")

    def torso():
        c.new_path(); c.move_to(-95, -480); c.curve_to(-150, -440, -150, -260, -140, -200)
        c.curve_to(-60, -170, 60, -170, 140, -200); c.curve_to(150, -260, 150, -440, 95, -480); c.close_path()
    torso(); fill(c, p["top"])
    if p["pattern"]:
        c.save(); torso(); c.clip()
        if p["pattern"] == "stripes":
            for yy in range(-470, -170, 46):
                box(c, -160, yy, 320, 16, 0, p["trim"], .5)
        else:
            for yy in range(-440, -190, 60):
                for xx in range(-120, 130, 60):
                    oval(c, xx + (30 if (yy // 60) % 2 else 0), yy, 9, 9, p["trim"], .7)
        c.restore()
    if out == "saree":  # pleated drape over the shoulder and across the chest
        c.new_path(); c.move_to(-100, -478); c.line_to(-40, -482); c.curve_to(40, -400, 125, -300, 152, -208)
        c.line_to(78, -190); c.curve_to(40, -300, -40, -380, -100, -478); c.close_path(); fill(c, p["bottom"])
        for k in range(5):
            line(c, [(-62 + k * 18, -470 + k * 8), (10 + k * 20, -360 + k * 6), (60 + k * 16, -250)], 5, "000000", .1)
        line(c, [(-100, -478), (-40, -482), (40, -400), (125, -300), (152, -208)], 14, p["trim2"])
    elif out == "pavada" or out == "mundu":
        line(c, [(-134, -212), (0, -188), (134, -212)], 14, p["trim"])
    else:
        line(c, [(-55, -470), (0, -415), (55, -470)], 16, p["trim"])
        line(c, [(-134, -212), (0, -188), (134, -212)], 14, p["trim"])
        if p["detail"] == "zip":
            line(c, [(0, -415), (0, -195)], 7, p["trim"], .9)
        elif p["detail"] == "pocket":
            box(c, 40, -340, 70, 62, 10, p["trim"], .55)
    side_shade(c, torso, -150, 150, .30, .10)
    line(c, [(-48, -400), (-30, -300), (-52, -214)], 7, "000000", .10); line(c, [(52, -392), (40, -300), (60, -214)], 7, "000000", .10)
    if phone:
        line(c, [(-105, -440), (-150, -330), (0, -328)], 62, p["top"])
        box(c, -38, -420, 112, 176, 18, "20242f"); box(c, -28, -408, 92, 150, 10, "9fe3d0")
        oval(c, -12, -320, 34, 30, p["skin"]); oval(c, 66, -322, 30, 28, p["skin"])
    box(c, -36, -520, 72, 70, 20, p["shade"])
    hx, hy = look * 14, -665
    c.translate(hx, hy + talk * 6)
    c.translate(0, 150); c.rotate(.045 * math.sin(t * 1.3 + p["ph"]) + look * .02); c.translate(0, -150)
    c.scale(p["hs"], p["hs"])
    oval(c, 0, 186, 96, 28, "000000", .20)  # shadow of the chin on the neck
    # hair behind the head
    if st == "pony":
        oval(c, 0, 18, 212, 214, hair); oval(c, 168, -120, 74, 74, hair); oval(c, 122, -150, 20, 20, p["trim"])
        if p["flowers"]:
            flowers(c, [(150 + 10 * k, -170 + 18 * k) for k in range(6)], 9)
    elif st == "bun":
        oval(c, 0, 14, 200, 204, hair); oval(c, 0, -205, 72, 72, hair); oval(c, 0, -160, 40, 16, p["trim"])
        if p["flowers"]:
            flowers(c, [(78 * math.cos(a), -205 + 78 * math.sin(a)) for a in [k * .85 for k in range(8)]], 9)
    elif st == "long":
        oval(c, 0, 18, 208, 210, hair)
        for d in (-1, 1):
            box(c, d * 160 - 52, -10, 104, 400, 52, hair)
    elif st == "bob":
        oval(c, 0, 18, 208, 210, hair)
        for d in (-1, 1):
            box(c, d * 160 - 52, -10, 104, 250, 52, hair)
    elif st == "curly":
        oval(c, 0, 10, 196, 198, hair)
        for k in range(11):
            a = k * 2 * math.pi / 11
            if math.sin(a) < .4:
                oval(c, 205 * math.cos(a), 10 + 195 * math.sin(a), 56, 56, hair)
    for d in (-1, 1):
        oval(c, d * 170, 25, 34, 44, p["skin"])
        if p["ear"]:
            oval(c, d * 178, 72, 13, 13, "f2c14e")
    oval(c, 0, 10, 172, 180, p["skin"])
    c.save(); ell(c, 0, 10, 172, 180); c.clip()
    fg = cairo.RadialGradient(-55, -40, 10, 0, 10, 235)
    fg.add_color_stop_rgba(0, 1, 1, 1, .15); fg.add_color_stop_rgba(.55, 0, 0, 0, 0); fg.add_color_stop_rgba(1, *rgb(p["shade"], .6))
    c.set_source(fg); c.paint(); c.restore()
    # hair front
    c.new_path(); c.arc(0, 0, 184, math.pi * 1.02, math.pi * 1.98)
    if st in ("pony", "bun", "long", "bob", "curly"):
        c.curve_to(140, -40, 40, -55, -30, -115); c.curve_to(-60, -50, -130, -20, -183, -12)
        c.close_path(); fill(c, hair)
        if st == "curly":
            for k in range(8):
                a = math.pi * (1.06 + k * .122)
                oval(c, 178 * math.cos(a), 178 * math.sin(a), 44, 44, hair)
    elif st == "cap":
        c.line_to(150, -55); c.line_to(-150, -55); c.line_to(-183, -12); c.close_path(); fill(c, p["top"])
        oval(c, 0, -182, 14, 10, p["trim"]); oval(c, look * 20, -50, 190, 24, darken(p["top"], .72))
    else:
        for px, py in ((140, -95), (95, -62), (55, -115), (5, -70), (-45, -118), (-95, -66), (-140, -100)):
            c.line_to(px, py)
        c.line_to(-183, -12); c.close_path(); fill(c, hair)
        oval(c, -20, -175, 70, 40, hair); oval(c, 55, -170, 55, 34, hair)
    if st != "cap":  # a soft sheen on the hair
        c.new_path(); c.arc(0, 0, 168, math.pi * 1.14, math.pi * 1.42); c.set_line_width(15); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_source_rgba(1, 1, 1, .16); c.stroke()
    if p["flowers"] and st in ("long", "bob", "curly"):
        flowers(c, [(-150 + 3 * k, -60 + 24 * k) for k in range(7)], 9)
    if p["pottu"]:
        oval(c, 0, -40, 9, 11, "b3202a")
    ex = look * 12 + (0, 0, 5, 0, -5, 0)[int(t / .9 + p["ph"]) % 6]  # small glances
    brow = {"worried": (-18, 8), "surprised": (-24, -20), "happy": (-4, -2), "calm": (0, 0)}[mood]
    girlish = p["kind"] in ("girl", "woman", "grandma")
    for d in (-1, 1):
        cx = d * 66 + ex
        oval(c, d * 112, 78, 30, 17, "d9604f", .38)
        line(c, [(cx - d * 36, -34 + brow[0]), (cx, -48 + (brow[0] + brow[1]) / 2), (cx + d * 34, -34 + brow[1])], 13, hair if hair != "bdb8ae" else "8d8a84")
        if blink:
            line(c, [(cx - 30, 24), (cx, 42), (cx + 30, 24)], 11, hair)
        else:
            oval(c, cx, 24, 34, 41 if mood == "surprised" else 37, "fdf6ec")
            oval(c, cx + ex * .5, 28, 23, 28, "2a160c"); oval(c, cx + ex * .5, 32, 16, 19, "6b3f20")
            oval(c, cx + ex * .5, 28, 11, 13, "100803")
            oval(c, cx + ex * .5 + 9, 16, 9, 10, "ffffff"); oval(c, cx + ex * .5 - 8, 40, 5, 5, "ffffff", .6)
            line(c, [(cx - 36, 16), (cx, -6), (cx + 36, 16)], 7, hair)  # upper lid
            if girlish:
                line(c, [(cx + d * 30, 8), (cx + d * 46, -2)], 6, hair)
        if p["glasses"]:
            c.new_path(); c.arc(cx, 25, 52, 0, 2 * math.pi); c.set_line_width(9); c.set_source_rgba(*rgb("33241c")); c.stroke()
            c.new_path(); c.arc(cx, 25, 48, math.pi * 1.1, math.pi * 1.5); c.set_line_width(6); c.set_source_rgba(1, 1, 1, .4); c.stroke()
    if p["glasses"]:
        line(c, [(ex - 14, 20), (ex + 14, 20)], 9, "33241c")
    if p["stache"]:
        oval(c, ex, 96, 54, 13, hair if hair != "bdb8ae" else "d8d4ca")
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


def prop_phone(c, t, title, mood, skin="c68660"):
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
        oval(c, 540 + d * 292, y + 800, 58, 110, skin); oval(c, 540 + d * 262, y + 735, 40, 62, skin)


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


def mascot(c, x, y, s, mood, t, talk=0.0, look=0.0, hat=False):
    """The channel host: an original red-panda character. (x, y) is the point between the feet; height is about 800*s."""
    bob = math.sin(t * 2.4) * 5
    blink = (t % 3.6) < .13
    sway = math.sin(t * 1.7) * 10
    c.save(); c.translate(x, y); c.scale(s, s)
    sh = cairo.RadialGradient(0, 0, 10, 0, 0, 200)
    sh.add_color_stop_rgba(0, .15, .07, .02, .42); sh.add_color_stop_rgba(1, .15, .07, .02, 0)
    c.save(); c.scale(1, .17); c.set_source(sh); c.arc(0, 0, 200, 0, 2 * math.pi); c.fill(); c.restore()
    # striped tail behind the body
    c.new_path(); c.move_to(70, -140); c.curve_to(250 + sway, -150, 310 + sway, -330, 215 + sway, -430)
    c.curve_to(190 + sway, -300, 150, -250, 60, -250); c.close_path(); fill(c, "e8782f")
    for ty, tx in ((-190, 232), (-260, 262), (-340, 262)):
        oval(c, tx + sway * .8, ty, 30, 11, "a94f1c", .75)
    # legs and boots
    for dx in (-62, 62):
        box(c, dx - 42, -110, 84, 80, 30, "2a58d4")
        box(c, dx - 54, -52, 108, 54, 26, "e9ecf8"); box(c, dx - 54, -62, 108, 20, 8, "7d96e8")
    # jacket
    box(c, -135, -370 + bob, 270, 280, 74, "2f66e8")
    oval(c, 100, -230 + bob, 38, 110, "1d3fa8", .35); oval(c, -86, -300 + bob, 28, 70, "7aa4ff", .35)
    box(c, -72, -378 + bob, 144, 52, 24, "1d3fa8")
    line(c, [(0, -330 + bob), (0, -100)], 6, "1a2f80", .8)
    box(c, -135, -196, 270, 40, 14, "c9d6ff"); box(c, -54, -204, 108, 56, 16, "6b7790")
    for dx, col in ((-26, "3ddc84"), (0, "ff5a5a"), (26, "4aa3ff")):
        oval(c, dx, -176, 8, 8, col)
    # arms: left hand on the hip, right arm lifts while the host talks
    line(c, [(-128, -335 + bob), (-188, -250), (-122, -176)], 58, "2f66e8")
    oval(c, -118, -172, 30, 27, "f08a3c")
    lift = talk * 70 + 18 * math.sin(t * 3.0) * (1 if talk else 0)
    line(c, [(128, -335 + bob), (196, -255 - lift * .6), (150 + lift * .3, -180 - lift)], 58, "2f66e8")
    oval(c, 150 + lift * .3, -176 - lift, 30, 27, "f08a3c")
    # head
    c.save(); c.translate(0, bob)
    for ex in (-108, 108):
        oval(c, ex, -592, 54, 58, "e8782f"); oval(c, ex * .98, -588, 32, 36, "3b66d9")
    oval(c, 0, -470, 152, 128, "f08a3c")
    for sx, ln in ((-34, 34), (0, 46), (34, 34)):
        line(c, [(sx, -592), (sx * .8, -592 + ln)], 9, "a94f1c", .85)
    oval(c, -100, -438, 60, 52, "fff4e6"); oval(c, 100, -438, 60, 52, "fff4e6"); oval(c, 0, -416, 84, 62, "fff4e6")
    for ex in (-54, 54):
        oval(c, ex, -508, 36, 26, "fff4e6")
        ey = -478
        if blink or mood == "happy":
            c.new_path(); c.arc(ex + look * 5, ey + 8, 16, math.pi * 1.1, math.pi * 1.9)
            c.set_line_width(7); c.set_source_rgba(*rgb("2a1a14")); c.stroke()
        else:
            ry = 24 if mood == "surprised" else 19
            oval(c, ex + look * 6, ey, 15, ry, "2a1a14"); oval(c, ex + look * 6 + 5, ey - 7, 5, 5, "ffffff")
    if mood == "worried":
        line(c, [(-78, -532), (-34, -520)], 7, "a94f1c"); line(c, [(78, -532), (34, -520)], 7, "a94f1c")
    oval(c, 0, -446, 16, 11, "2a1a14")
    if talk > .08:
        oval(c, 0, -414, 24, 8 + talk * 24, "5a1a20"); oval(c, 0, -404 + talk * 8, 13, 5 + talk * 4, "e8667a")
    else:
        c.new_path(); c.move_to(-30, -428); c.curve_to(-15, -405, 15, -405, 30, -428)
        c.set_line_width(6); c.set_source_rgba(*rgb("2a1a14")); c.stroke()
    if hat:  # a Santa hat for the winter holidays
        c.new_path(); c.move_to(-142, -562); c.curve_to(-130, -700, 20, -775, 112, -735)
        c.curve_to(165, -712, 192 + sway, -650, 190 + sway, -606); c.curve_to(172, -590, 152, -574, 142, -562); c.close_path()
        fill(c, "d63a35"); oval(c, -50, -650, 40, 70, "f06a60", .4)
        box(c, -154, -592, 308, 56, 28, "fff8f0")
        oval(c, 190 + sway, -604, 30, 30, "fff8f0")
    c.restore()
    c.restore()


def bubble(c, x, y, text, tx, ty, t):
    """A speech bubble centred on (x, y) with its tail pointing at (tx, ty)."""
    k = min(1.0, t / .35); k = 1 - (1 - k) ** 3
    w, h = 600, 150
    c.save(); c.translate(x, y); c.scale(.7 + .3 * k, .7 + .3 * k)
    px, py = (tx - x) * .6, ty - y
    box(c, -w / 2 + 6, -h / 2 + 10, w, h, 52, "1a1208", .22)
    c.new_path(); c.move_to(px - 34, h / 2 - 6); c.line_to(px, py * .5 + h / 2 - 10); c.line_to(px + 34, h / 2 - 6); c.close_path(); fill(c, "fffdf6", .97)
    box(c, -w / 2, -h / 2, w, h, 52, "fffdf6", .97)
    fit_text(c, text, 0, 20, 56, w - 80, "24324a")
    c.restore()


CARDS = {"paper": dict(bg="f7ecd2", ink="4a2a14", ac="3f5f8a", lf="5f8a48", frame=None, tilt=0),
         "chalk": dict(bg="2f4a3e", ink="f2f0e4", ac="9fd0e8", lf="9fcf7a", frame="7a4a28", tilt=0),
         "note": dict(bg="f6e07a", ink="4a3414", ac="3f5f8a", lf="4f7a3a", frame=None, tilt=-.045)}


def prop_card(c, t, title, category, style="paper"):
    cs = CARDS[style]
    y = 420 + 60 * max(0, 1 - t * 2.5) ** 2 + math.sin(t * 1.6) * 8
    c.save()
    if cs["tilt"]:
        c.translate(530, y + 430); c.rotate(cs["tilt"]); c.translate(-530, -(y + 430))
    box(c, 196, y + 16, 700, 860, 60, "2b1608", .3)
    if cs["frame"]:
        box(c, 160, y - 20, 740, 900, 64, cs["frame"])
    box(c, 180, y, 700, 860, 60, cs["bg"])
    if style == "note":
        box(c, 430, y - 34, 200, 58, 8, "e9d9a0", .85)
    words, rows = title.split(), [""]
    for w in words:
        if rows[-1] and len(rows[-1]) + len(w) > 13:
            rows.append(w)
        else:
            rows[-1] = (rows[-1] + " " + w).strip()
    for i, row in enumerate(rows[:3]):
        fit_text(c, row, 530, y + 130 + i * 88, 78, 620, cs["ink"])
    cy, pulse = y + 580, 1 + .03 * math.sin(t * 5)
    c.save(); c.translate(530, cy); c.scale(pulse, pulse)
    if category == "food":
        for dx in (-70, 0, 70):
            line(c, [(dx, -110), (dx + 30, -150), (dx, -200)], 14, "c9b89a")
        c.new_path(); c.arc(0, -40, 200, 0, math.pi); c.close_path(); fill(c, "c96d3c")
        oval(c, 0, -40, 200, 46, "f0bd5c")
        for dx, col in ((-90, cs["lf"]), (0, "b9483a"), (90, cs["lf"])):
            oval(c, dx, -55, 36, 24, col)
    elif category == "nature":
        c.move_to(-150, 130); c.curve_to(-210, -90, -20, -220, 180, -180); c.curve_to(190, 30, 40, 180, -150, 130); fill(c, cs["lf"])
        line(c, [(-200, 185), (-20, 20), (130, -130)], 18, cs["bg"])
    elif category == "science":
        for ang in (0, 60, 120):
            c.save(); c.rotate(math.radians(ang)); c.scale(230, 80); c.new_path(); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
            c.set_line_width(14); c.set_source_rgba(*rgb(cs["ac"])); c.stroke()
        oval(c, 0, 0, 52, 52, "d9993a")
        oval(c, 230 * math.cos(t * 3), 80 * math.sin(t * 3), 24, 24, "b9483a")
    elif category == "space":
        oval(c, 0, 0, 150, 150, "d9824f"); oval(c, -50, -40, 60, 40, "e9a070", .6)
        c.save(); c.rotate(-.35); c.scale(270, 62); c.new_path(); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
        c.set_line_width(16); c.set_source_rgba(*rgb("f2c98a")); c.stroke()
    elif category == "geography":
        oval(c, 0, 0, 190, 190, "3f7ab0")
        oval(c, -60, -40, 70, 52, "6fa84a"); oval(c, 70, 50, 56, 80, "6fa84a")
        for rx in (190, 100):
            c.save(); c.scale(rx, 190); c.new_path(); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
            c.set_line_width(5); c.set_source_rgba(1, 1, 1, .55); c.stroke()
        line(c, [(-190, 0), (190, 0)], 5, "ffffff", .55)
        c.new_path(); c.arc(0, 0, 190, 0, 2 * math.pi); c.set_line_width(12); c.set_source_rgba(*rgb(cs["ink"])); c.stroke()
    elif category == "language":
        box(c, -200, -150, 400, 240, 60, "3f8a78")
        c.move_to(-80, 88); c.line_to(-130, 170); c.line_to(-10, 88); c.close_path(); fill(c, "3f8a78")
        fit_text(c, "Aa", 0, -10, 130, 300, "fff6e2")
    elif category == "life":
        c.move_to(0, 170); c.curve_to(-260, -20, -120, -200, 0, -80); c.curve_to(120, -200, 260, -20, 0, 170); fill(c, "c9462e")
        oval(c, -80, -60, 40, 26, "ff9a8a", .6)
    elif category == "safety":  # a shield with a tick
        c.new_path(); c.move_to(0, -200); c.line_to(150, -150); c.curve_to(150, 40, 90, 140, 0, 200)
        c.curve_to(-90, 140, -150, 40, -150, -150); c.close_path(); fill(c, "3b66d9")
        c.new_path(); c.move_to(0, -160); c.line_to(110, -122); c.curve_to(110, 20, 66, 108, 0, 150)
        c.curve_to(-66, 108, -110, 20, -110, -122); c.close_path(); fill(c, "6f98f0")
        line(c, [(-58, 0), (-14, 52), (66, -50)], 28, "ffffff")
    elif category == "society":  # two talking bubbles
        box(c, -210, -160, 270, 170, 54, "e8782f")
        c.new_path(); c.move_to(-150, 6); c.line_to(-190, 84); c.line_to(-90, 6); c.close_path(); fill(c, "e8782f")
        box(c, -60, -50, 270, 170, 54, "3b66d9")
        c.new_path(); c.move_to(120, 112); c.line_to(170, 186); c.line_to(60, 112); c.close_path(); fill(c, "3b66d9")
        for dx in (-30, 25, 80):
            oval(c, dx + 40, 35, 13, 13, "ffffff")
    elif category == "history":
        box(c, -190, -170, 380, 50, 10, "d9c9a0")
        for dx in (-130, -45, 45, 130):
            box(c, dx - 26, -120, 52, 230, 8, "e9dcc0"); box(c, dx - 26, -120, 20, 230, 8, "ffffff", .25)
        box(c, -200, 110, 400, 50, 10, "d9c9a0")
    else:
        for k in range(10):
            a, r = -math.pi / 2 + k * math.pi / 5, 210 if k % 2 == 0 else 95
            (c.line_to if k else c.move_to)(r * math.cos(a), r * math.sin(a))
        c.close_path(); fill(c, "f0b84a")
    c.restore()
    c.restore()


# ---------------------------------------------------------------- a new world for every video
GRADES = [("golden", (1.0, .96, .86)), ("golden", (1.0, .96, .86)), ("fresh", (.93, 1.0, .92)), ("cool", (.92, .97, 1.0)),
          ("soft", (1, 1, 1)), ("soft", (1, 1, 1)), ("sunset", (1.0, .88, .80)), ("dusk", (.86, .88, 1.0)), ("rose", (1.0, .91, .93))]
PATTERNS = [("single", "card", "duo", "wide", "card", "duo"), ("wide", "single", "card", "duo", "close", "card"),
            ("card", "duo", "single", "wide", "duo", "close"), ("single", "wide", "card", "close", "duo", "card")]
TECH_PATTERNS = [("phone", "duo", "phone", "single"), ("phone", "wide", "duo", "phone", "close", "single"),
                 ("duo", "phone", "single", "phone", "wide", "close")]
CAMS = ["alt", "push", "pull", "pan", "hand"]
CAPS = [dict(size=76, prim="&H00F4FBFF", out="&H00101C30", back="&H78000000", bs=1, ow=5, sh=3, mv=1400, cols=["&H4FD2FF&", "&HA98CFF&", "&H8CE6A6&", "&HF2C58F&"]),
        dict(size=82, prim="&H00FFFFFF", out="&H00241A10", back="&H00000000", bs=1, ow=7, sh=0, mv=1340, cols=["&H3CC8FF&", "&H8AA0FF&", "&H7CE08C&", "&HFFC070&"]),
        dict(size=70, prim="&H00FFFFFF", out="&H50201810", back="&H50201810", bs=3, ow=16, sh=0, mv=1410, cols=["&H50D8FF&", "&H9AB0FF&", "&H90F0A0&", "&HFFD08A&"]),
        dict(size=78, prim="&H0000E5FF", out="&H00102030", back="&H78000000", bs=1, ow=6, sh=2, mv=1380, cols=["&HFFFFFF&", "&HFFF080&", "&H90FFB0&", "&HC0B0FF&"])]


def make_world(topic, category, rnd, lang="en"):
    region = lang if lang in ("ml", "ta") else "world"
    pool = SET_POOL.get(category) or SET_POOL["history" if category == "heritage" else "life"]
    if region != "world":  # Kerala / Tamil Nadu: mostly local places, one that suits the topic
        ok = [x for x in pool if x in REGION_SETS[region]]
        sets = rnd.sample(REGION_HOME[region], 2) + [rnd.choice(ok or REGION_SETS[region])]
        sets = list(dict.fromkeys(sets)) + [x for x in REGION_HOME[region] if x not in sets]
        sets = sets[:3]
        rnd.shuffle(sets)
    else:
        sets = rnd.sample(pool, 3)
    kinds = rnd.choice(KID_PAIRS if category == "kids" else ADULTS if category in ("safety", "society") else PAIRS)
    taken, cast = [], []
    for kd in kinds:
        cast.append(make_person(rnd, kd, taken, region)); taken.append(cast[-1]["top"])
    return {"region": region, "sets": sets, "cast": cast, "grade": rnd.choice(GRADES), "pat": rnd.choice(PATTERNS),
            "tpat": rnd.choice(TECH_PATTERNS), "first": rnd.choice(["single", "single", "wide"]), "trans": rnd.choice(["fade", "push", "zoom", "fade"]),
            "cam": rnd.choice(CAMS), "card": rnd.choice(list(CARDS)), "cap": rnd.randrange(len(CAPS)), "flip": rnd.random() < .5,
            "seed": rnd.randrange(1000), "host": category in ("safety", "society") or rnd.random() < .3,
            "hat": {"1": True, "0": False}.get(os.environ.get("RARK_HAT", ""), __import__("datetime").date.today().month in (12, 1))}


# ---------------------------------------------------------------- directing
def direct(beat, i, n, world, category="tech"):
    say = str(beat.get("say_en") or beat.get("say", "")).lower()
    has = lambda pat: re.search(r"\b(" + pat + r")", say)  # noqa: E731
    sets = world["sets"]
    mood = "calm"
    if has("scam|warn|fake|steal|stolen|risk|danger|attack|breach|leak|hack|catch|careful|suspicious|never|don't|lost|problem|flaw|bug"):
        mood = "worried"
    elif i == 0 or has("surpris|imagine|did you|what if"):
        mood = "surprised"
    if i == n - 1 or has("today|safe|protect|fix|easy|enjoy"):
        mood = "happy"
    if category == "tech":
        if i == 0:
            shot = world["first"]
        elif i == n - 1:
            shot = "duo"
        elif has("password|passkey|lock|encrypt|private|secur|protect|code|sign in|log in"):
            shot = "lock"
        else:
            tp = world["tpat"]; shot = tp[(i - 1) % len(tp)]
        st = {"set": "night" if mood == "worried" and i % 2 else sets[i % len(sets)], "shot": shot, "mood": mood}
    else:  # everyday topics: no phone screens, and warning words don't turn the scene dark
        pat = world["pat"]; shot = pat[i % len(pat)]
        if i == n - 1 and shot not in ("duo", "wide"):
            shot = "duo"
        st = {"set": "night" if category == "safety" and mood == "worried" and i % 2 else sets[i % len(sets)], "shot": shot,
              "mood": mood if category == "safety" else "surprised" if i == 0 else "happy" if i >= n - 2 else "calm"}
    if world.get("host") and i == 0:
        st["shot"] = "host"
    st.update({k: v for k, v in (beat.get("story") or {}).items() if v})
    return st


def sky_life(c, now, name):
    if name in ("beach", "farm", "mountain", "backwater", "village", "tea_hills"):  # birds
        for j in range(3):
            x = (now * (60 + j * 14) + j * 400) % (W + 300) - 150
            y = 240 + j * 95 + 25 * math.sin(now * 1.5 + j)
            wing = math.sin(now * 9 + j) * 15
            line(c, [(x - 28, y - wing), (x, y), (x + 28, y - wing)], 6, "4a3a30", .8)
    if name == "mountain":
        for j in range(26):
            oval(c, (j * 83 + 30 * math.sin(now + j)) % W, (now * 80 + j * 150) % H, 5, 5, "ffffff", .75)
    if name in ("night", "city"):  # fireflies
        for j in range(10):
            x, y = (j * 131 + 80 * math.sin(now * .7 + j)) % W, 900 + (j * 97) % 500 + 40 * math.sin(now * 1.1 + j * 2)
            a = .45 + .4 * math.sin(now * 3 + j)
            oval(c, x, y, 16, 16, "ffe27a", a * .25); oval(c, x, y, 6, 6, "fff2a0", a)


class Scene:
    def __init__(self, st, beat, i, start, end, category="tech", words=(), world=None):
        self.st, self.i, self.start, self.end, self.category, self.words, self.world = st, i, start, end, category, words, world
        self.title = str(beat.get("headline") or (beat.get("visual") or {}).get("title") or "RARK").upper()
        if self.title.isascii():
            self.title = self.title[:22]
        random.seed(i * 97 + 5 + world["seed"])
        self.bg = np.zeros((H, W, 4), np.uint8)
        surf = cairo.ImageSurface.create_for_data(memoryview(self.bg).cast('B'), cairo.FORMAT_ARGB32, W, H)
        SETS.get(st["set"], set_home)(cairo.Context(surf))
        surf.flush()
        blur = 9 if st["shot"] in ("phone", "lock", "card") else 6 if st["shot"] == "close" else 3
        self.bg = cv2.GaussianBlur(self.bg, (0, 0), blur)
        self.buf = self.bg.copy()
        self.surf = cairo.ImageSurface.create_for_data(memoryview(self.buf).cast('B'), cairo.FORMAT_ARGB32, W, H)
        self.dust = [(random.uniform(0, W), random.uniform(0, H), random.uniform(2, 7), random.uniform(.2, 6.3)) for _ in range(46)]
        self.bokeh = [(random.uniform(0, W), random.uniform(200, 1300), random.uniform(50, 110), random.uniform(.2, 6.3)) for _ in range(6)]
        self.shafts = random.sample([60, 260, 470, 700], 2)

    def mouth(self, now):
        for w in self.words:
            if w["s"] <= now < w["e"]:
                d = max(.05, w["e"] - w["s"])
                beats = max(1, round(d / .17))  # roughly one opening per syllable
                return (.35 + .65 * abs(math.sin(math.pi * beats * (now - w["s"]) / d)))
        return 0.0

    def frame(self, now):
        t = now - self.start
        wd = self.world
        drift = 22 * math.sin(now * .35 + self.i)  # the background moves apart from the people, for depth
        cv2.warpAffine(self.bg, np.float32([[1.05, 0, -27 + drift], [0, 1.05, -48]]), (W, H), dst=self.buf,
                       flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        self.surf.mark_dirty()
        c = cairo.Context(self.surf)
        if self.st["set"] not in ("space", "night", "city"):  # soft light shafts from a high window
            for x0 in self.shafts:
                sx = x0 + 40 * math.sin(now * .3 + x0)
                g = cairo.LinearGradient(sx, 0, sx + 260, 1100)
                g.add_color_stop_rgba(0, 1, .95, .75, .20); g.add_color_stop_rgba(1, 1, .95, .75, 0)
                c.move_to(sx, 0); c.line_to(sx + 130, 0); c.line_to(sx + 520, 1100); c.line_to(sx + 190, 1100); c.close_path()
                c.set_source(g); c.fill()
        shot, mood = self.st["shot"], self.st["mood"]
        cast = wd["cast"]
        lead, friend = (cast[0], cast[1]) if (self.i // 2) % 2 == 0 else (cast[1], cast[0])
        fl = -1 if wd["flip"] else 1
        talk = self.mouth(now)
        enter = (1 - min(1.0, t / .6)) ** 3  # ease in at the start of each scene
        tech = self.category == "tech"
        host, serious = wd.get("host"), self.category in ("safety", "society")
        if shot == "phone":
            prop_phone(c, t, self.title, mood, lead["skin"])
        elif shot == "card":
            prop_card(c, t, self.title, self.category, wd["card"])
        elif shot == "lock":
            prop_lock(c, t, mood)
        elif shot == "host":
            mascot(c, 540, 1660 + 90 * enter, 1.32, mood, t, talk=talk, hat=wd["hat"])
            if serious:
                bubble(c, 540, 400, self.title, 540, 600, t)
        elif shot == "duo":
            host_talks = host and self.i % 2 == 1
            person(c, lead, 540 - 220 * fl, 1540, .96, mood, t, look=fl, phone=tech, talk=0 if host_talks else talk, speaking=not host_talks)
            fx2, fm = 540 + 250 * fl + 260 * fl * enter, "happy" if mood == "happy" else "surprised"
            if host:
                mascot(c, fx2, 1540, 1.02, fm, t, talk=talk if host_talks else 0, look=-fl, hat=wd["hat"])
            else:
                person(c, friend, fx2, 1540, .9, fm, t, look=-fl)
            if serious:
                bx = fx2 if host_talks else 540 - 220 * fl
                bubble(c, min(max(bx, 360), 720), 470, self.title, bx, 690, t)
        elif shot == "wide":
            host_talks = host and self.i % 2 == 1
            person(c, lead, 540 - 215 * fl - 330 * fl * enter, 1400, .74, mood, t, look=fl, talk=0 if host_talks else talk, speaking=not host_talks)
            fx2, fm = 540 + 215 * fl + 330 * fl * enter, "happy" if mood == "happy" else "calm"
            if host:
                mascot(c, fx2, 1400, .8, fm, t, talk=talk if host_talks else 0, look=-fl, hat=wd["hat"])
            else:
                person(c, friend, fx2, 1400, .7, fm, t, look=-fl)
            if serious:
                bx = fx2 if host_talks else 540 - 215 * fl
                bubble(c, min(max(bx, 360), 720), 560, self.title, bx, 760, t)
        elif shot == "close":
            person(c, lead, 540, 2080 + 60 * enter, 1.9, mood, t, talk=talk, speaking=True)
        else:
            person(c, lead, 540, 1680 + 90 * enter, 1.34, mood, t, phone=tech and mood != "happy", talk=talk, speaking=True)
        for x, y, r, ph in self.bokeh:
            a = .05 + .05 * (0.5 + 0.5 * math.sin(now * .8 + ph))
            bx, by = (x + 40 * math.sin(now * .25 + ph)) % W, y + 30 * math.sin(now * .3 + ph)
            gl = cairo.RadialGradient(bx, by, 1, bx, by, r)
            gl.add_color_stop_rgba(0, 1, .95, .8, a * 1.6); gl.add_color_stop_rgba(1, 1, .95, .8, 0)
            c.set_source(gl); c.arc(bx, by, r, 0, 2 * math.pi); c.fill()
        for x, y, r, ph in self.dust:
            a = .18 + .22 * (0.5 + 0.5 * math.sin(now * 1.3 + ph))
            oval(c, (x + 26 * math.sin(now * .4 + ph)) % W, (y - now * 14 * (r / 5)) % H, r, r, "fff0c4", a)
        sky_life(c, now, self.st["set"])
        if self.st["set"] in ("forest", "courtyard", "farm", "village"):  # falling leaves
            for j in range(7):
                ly = (now * (70 + j * 9) + j * 330) % 1500
                lx = (j * 167 + 60 * math.sin(now * 1.4 + j)) % W
                c.save(); c.translate(lx, ly); c.rotate(math.sin(now * 2 + j)); c.scale(1, .45)
                c.new_path(); c.arc(0, 0, 17, 0, 2 * math.pi); c.restore(); fill(c, "8e9a3c", .85)
        self.surf.flush()
        k = min(1.0, max(0.0, t / max(.1, self.end - self.start)))
        k = k * k * (3 - 2 * k)
        cam, i = wd["cam"], self.i
        pan, fx, fy = 30 if i % 3 == 0 else -30, W / 2, H * .46
        if cam == "push":
            zoom = 1.02 + .10 * k
        elif cam == "pull":
            zoom = 1.12 - .10 * k
        elif cam == "pan":
            zoom, pan = 1.10, (70 if i % 2 else -70)
        elif cam == "hand":
            zoom = 1.04 + .05 * k
            fx += 7 * math.sin(now * 3.1) + 4 * math.sin(now * 5.3); fy += 6 * math.sin(now * 2.3 + 1)
        else:
            zoom = 1.02 + .09 * (k if i % 2 == 0 else 1 - k)
        fx += pan * (k - .5)
        m = np.float32([[zoom, 0, W / 2 - zoom * fx], [0, zoom, H * .46 - zoom * fy]])
        return cv2.warpAffine(self.buf, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[:, :, :3]


def make_vignette(grade=(1, 1, 1)):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1 - .42 * np.clip((((x - W / 2) / (W * .72)) ** 2 + ((y - H * .44) / (H * .6)) ** 2) - .25, 0, 1)
    v *= 1 - .55 * np.clip((y - H * .62) / (H * .26), 0, 1)  # darker floor so captions read
    r, g, b = grade
    return cv2.merge([(v * 255 * f).astype(np.uint8) for f in (b, g, r)])


# ---------------------------------------------------------------- captions
def ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def esc(s):
    return str(s).replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ").strip()


COLOURS = ["&H4FD2FF&", "&HA98CFF&", "&H8CE6A6&", "&HF2C58F&"]  # yellow, pink, green, blue (ASS is BGR)


FONTS = {"ta": "Noto Sans Tamil", "ml": "Noto Sans Malayalam", "hi": "Noto Sans Devanagari"}


def build_ass(topic, timing, cap=None):
    cap = cap or CAPS[0]
    D = timing["duration"]
    FONT_ = FONTS.get(topic.get("language"), FONT)
    head = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "ScaledBorderAndShadow: yes", "",
            "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
            f"Style: Cap,{FONT_},{cap['size']},{cap['prim']},{cap['prim']},{cap['out']},{cap['back']},-1,0,0,0,100,100,0,0,{cap['bs']},{cap['ow']},{cap['sh']},8,110,110,{cap['mv']},1",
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
                col = "{\\c" + cap["cols"][n % 4] + "}" if k == key else ""
                if k > j:  # not spoken yet: keep its place, invisible
                    parts.append("{\\alpha&HFF&}" + esc(x["w"]) + "{\\r}")
                else:
                    parts.append(col + esc(x["w"]) + "{\\r}")
            ev.append(f"Dialogue: 3,{ts(s)},{ts(e)},Cap,,0,0,0,,{' '.join(parts)}")
    src = esc(topic.get("source", ""))
    if src:
        ev.append(f"Dialogue: 1,{ts(max(0, D - 3.6))},{ts(D)},Src,,0,0,0,,Source: {src}")
    return "\n".join(head + ev) + "\n"


def transition(kind, img, prev, a):
    e = a * a * (3 - 2 * a)
    if kind == "push":  # the new picture slides in from the right
        sh = int(W * e)
        out = np.empty_like(img)
        out[:, :W - sh] = prev[:, sh:]; out[:, W - sh:] = img[:, :sh]
        return out
    if kind == "zoom":  # the new picture settles in from slightly closer
        z = 1.22 - .22 * e
        big = cv2.warpAffine(img, np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
        return cv2.addWeighted(big, e, prev, 1 - e, 0)
    return cv2.addWeighted(img, a, prev, 1 - a, 0)


def main(topic_path, project):
    topic = json.load(open(topic_path, encoding="utf-8"))
    timing = json.load(open(os.path.join(project, "timing.json"), encoding="utf-8"))
    D, tb = timing["duration"], timing["beats"]
    rnd = random.Random(str(topic.get("id", "")) + os.environ.get("RARK_WORLD_SEED", ""))
    category = topic.get("category", "tech")
    world = make_world(topic, category, rnd, topic.get("language") or "en")
    scenes = []
    for i, b in enumerate(tb):
        start = 0.0 if i == 0 else b["start"]
        end = tb[i + 1]["start"] if i + 1 < len(tb) else D
        beat = topic["beats"][i]
        scenes.append(Scene(direct(beat, i, len(tb), world, category), beat, i, start, end, category, b.get("words", []), world))
    open(os.path.join(project, "sub.ass"), "w", encoding="utf-8").write(build_ass(topic, timing, CAPS[world["cap"]]))
    vig = make_vignette(world["grade"][1])
    rng = np.random.RandomState(world["seed"])
    grain = [rng.randint(0, 7, (H, W, 1), dtype=np.uint8).repeat(3, axis=2) for _ in range(3)]  # fine film grain
    fade = {"push": .45, "zoom": .45}.get(world["trans"], FADE)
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
        if cur and since < fade:
            img = transition(world["trans"], img, scenes[cur - 1].frame(now), since / fade)
        img = cv2.multiply(img, vig, scale=1 / 255)
        img = cv2.subtract(cv2.add(img, grain[f % 3]), 3)
        enc.stdin.write(img.tobytes())
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError("ffmpeg failed")
    print(f"story: video.mp4 written, {D:.1f}s, region={world['region']} cast={'+'.join(p['kind'] for p in world['cast'])} grade={world['grade'][0]} "
          f"trans={world['trans']} cam={world['cam']} card={world['card']} cap={world['cap']}; " + ", ".join(f"{s.st['set']}/{s.st['shot']}" for s in scenes))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
