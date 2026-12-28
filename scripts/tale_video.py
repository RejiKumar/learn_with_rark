#!/usr/bin/env python3
"""tale_video.py <topic.json> <project>  ->  <project>/video.mp4

"Little story" picture for a Short: simple cartoon characters (a new cast for every video) acting out a tiny story in
flat, colourful scenes, with props that pop in (a bus, a thermometer, a calendar, a tick, a heart ...) and word-by-word captions.

Each beat may carry "scene": one scene or a list of up to 3 scenes shown one after another during that beat:
  {"set": "street|bus_in|home|office|shop|market|class|park|road|night", "time": "day|noon|evening|night",
   "chars": [{"who": 0, "mood": "happy|laugh|sad|shock|worry|angry|calm|sleep", "pose": "stand|walk|wave|sleep|scared", "at": -1..1}],
   "props": [{"t": "bus|car|auto|thermometer|sun|cloud|rain|moon|calendar|clock|tick|cross|heart|alert|question|zzz|bag|cup|board|sign|phone|money|lock|key|bell|gift|fire|house|bulb", "x": -1..1, "y": px, "s": scale, "text": "..."}],
   "badge": "tick|cross|heart|alert|question|bulb|none"}
and the topic may carry "cast": [{"name": "...", "kind": "man|woman|boy|girl|elder|granny"}] (index = "who").
Reads the voice timing from <project>/timing.json. Needs no API key: pip install cairocffi numpy opencv-python-headless pillow.
"""
import json, math, os, random, subprocess, sys

import cairocffi as cairo
import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from story_video import W, H, FPS, rgb, fill, oval, box, line, build_ass, CAPS  # noqa: E402
from screen_video import draw_line, text_w, wrap, ease, clamp01  # noqa: E402

HZ, FEET = 1040, 1330  # horizon and the line the characters stand on
TALE_CAPS = [dict(CAPS[i], mv=1425) for i in (0, 1, 3)]  # not the boxed style: its box shows behind unspoken words


def log(*a):
    print("tale:", *a, flush=True)


# ---------------------------------------------------------------- scenes
SKY = {"day": ("5fb6f2", "e4f4fc"), "noon": ("f6b45f", "fff0cc"), "evening": ("6a58a8", "f7ad7e"), "night": ("0a1030", "2b3b80")}


def sky(c, tod, hz=HZ):
    top, bot = SKY.get(tod, SKY["day"])
    g = cairo.LinearGradient(0, 0, 0, hz)
    g.add_color_stop_rgba(0, *rgb(top)); g.add_color_stop_rgba(1, *rgb(bot))
    c.set_source(g); c.rectangle(0, 0, W, hz + 4); c.fill()
    if tod == "night":
        r = random.Random(4)
        for _ in range(60):
            oval(c, r.uniform(0, W), r.uniform(0, hz - 200), 3, 3, "ffffff", r.uniform(.4, .95))
        oval(c, 850, 330, 70, 70, "f6f0c8"); oval(c, 880, 310, 62, 62, "0f1840", .9)
    else:
        sx, sy = (860, 330) if tod != "evening" else (200, 700)
        oval(c, sx, sy, 150, 150, "fff4b0", .35); oval(c, sx, sy, 92, 92, "ffd84a" if tod != "noon" else "ffc233")
        for cx, cy, k in ((220, 300, 1), (700, 470, .8), (520, 230, .6)):
            for dx, dy, rr in ((0, 0, 60), (60, 14, 48), (-58, 18, 44), (28, -26, 44)):
                oval(c, cx + dx * k, cy + dy * k, rr * k, rr * k * .8, "ffffff", .9)


def floor(c, a, b, hz=HZ):
    c.rectangle(0, hz, W, H - hz); fill(c, b)
    vx, vy, ncol, nrow = W / 2, hz - 520, 12, 9
    ys = [hz + (H - hz) * (j / nrow) ** 1.7 for j in range(nrow + 1)]

    def xat(i, y):
        xb = (i - ncol / 2) * (W * 2.2 / ncol) + W / 2
        return vx + (xb - vx) * (y - vy) / (H - vy)
    for j in range(nrow):
        for i in range(ncol):
            if (i + j) % 2 == 0:
                c.move_to(xat(i, ys[j]), ys[j]); c.line_to(xat(i + 1, ys[j]), ys[j]); c.line_to(xat(i + 1, ys[j + 1]), ys[j + 1]); c.line_to(xat(i, ys[j + 1]), ys[j + 1]); c.close_path()
    fill(c, a)


def palm(c, x, y, s, trunk="7a4a2a"):
    line(c, [(x, y), (x + 14 * s, y - 120 * s), (x + 6 * s, y - 250 * s)], 16 * s, trunk)
    for ang in (-2.7, -2.1, -1.5, -.9, -.3):
        ex, ey = x + 6 * s + math.cos(ang) * 130 * s, y - 250 * s + math.sin(ang) * 80 * s + 40 * s
        line(c, [(x + 6 * s, y - 250 * s), (x + 6 * s + math.cos(ang) * 70 * s, y - 250 * s + math.sin(ang) * 90 * s - 20 * s), (ex, ey)], 15 * s, "3f9a4a")


def building(c, x, y, w, h, wall="f7f2e6", band="d9423a", win="7fc4f0"):
    box(c, x, y - h, w, h, 6, wall)
    c.rectangle(x, y - h * .55, w, h * .1); fill(c, band)
    n = max(3, int(w // 110))
    for k in range(n):
        wx = x + 30 + k * (w - 60) / n
        box(c, wx, y - h * .38, (w - 60) / n - 24, h * .24, 6, win); box(c, wx, y - h * .38, (w - 60) / n - 24, 10, 4, "ffffff", .5)
        box(c, wx, y - h * .9, (w - 60) / n - 24, h * .22, 6, win)


def s_street(c, tod):
    sky(c, tod)
    building(c, -40, HZ + 10, W + 80, 330)
    palm(c, 70, HZ + 40, 1.0); palm(c, W - 80, HZ + 40, 1.1)
    floor(c, "f4f4f6", "dedfe6")


def s_road(c, tod):
    sky(c, tod)
    c.rectangle(0, HZ - 120, W, 130); fill(c, "4fa05a")
    for x in (120, 520, 940):
        oval(c, x, HZ - 140, 90, 110, "2f7d3e"); line(c, [(x, HZ - 40), (x, HZ - 130)], 18, "6b4a2a")
    c.rectangle(0, HZ + 10, W, H - HZ); fill(c, "50545e")
    c.rectangle(0, HZ + 10, W, 18); fill(c, "d8d8d8")
    for k in range(6):
        y = HZ + 140 + k * k * 22 + k * 60
        box(c, W / 2 - 14 - k * 5, y, 28 + k * 10, 40 + k * 14, 6, "f5d142")


def s_park(c, tod):
    sky(c, tod)
    oval(c, 250, HZ + 60, 520, 190, "5cb55f"); oval(c, 850, HZ + 70, 560, 210, "49a553")
    for x, s in ((150, 1.1), (930, 1.0)):
        line(c, [(x, HZ + 40), (x, HZ - 150 * s)], 26 * s, "6b4a2a"); oval(c, x, HZ - 230 * s, 130 * s, 120 * s, "2f9150")
    c.rectangle(0, HZ + 20, W, H - HZ); fill(c, "6cc070")
    for k in range(50):
        r = random.Random(k)
        oval(c, r.uniform(0, W), r.uniform(HZ + 60, H), 6, 4, r.choice(["f7e36a", "ffffff", "f08ab0"]), .9)


def s_night(c, tod):
    sky(c, "night")
    r = random.Random(9)
    x = -20
    while x < W:
        w, h = r.randint(130, 220), r.randint(240, 420)
        box(c, x, HZ - h, w, h + 20, 4, "1a2250")
        for wy in range(int(HZ - h + 40), HZ - 30, 70):
            for wx in range(int(x + 24), int(x + w - 40), 56):
                if r.random() < .55:
                    box(c, wx, wy, 28, 36, 4, "ffd979")
        x += w + 18
    c.rectangle(0, HZ + 10, W, H - HZ); fill(c, "232b57")
    floor(c, "2a3363", "232b57")


def room(c, wall, trim, floorc, floorc2, window=True, tod="day"):
    c.rectangle(0, 0, W, HZ); fill(c, wall)
    c.rectangle(0, HZ - 30, W, 30); fill(c, trim)
    if window:
        box(c, 700, 330, 290, 360, 14, "7a5130")
        g = cairo.LinearGradient(0, 350, 0, 670)
        top, bot = SKY.get(tod, SKY["day"]); g.add_color_stop_rgba(0, *rgb(top)); g.add_color_stop_rgba(1, *rgb(bot))
        c.set_source(g); c.rectangle(716, 346, 258, 328); c.fill()
        c.rectangle(842, 346, 10, 328); fill(c, "7a5130"); c.rectangle(716, 500, 258, 10); fill(c, "7a5130")
    c.rectangle(0, HZ, W, H - HZ); fill(c, floorc)
    for k in range(-4, 14):
        line(c, [(W / 2 + (k - 5) * 40, HZ), (W / 2 + (k - 5) * 190, H)], 5, floorc2, .5)
    for k in range(5):
        y = HZ + 40 + k * k * 24
        line(c, [(0, y), (W, y)], 4, floorc2, .5)


def s_home(c, tod):
    room(c, "f9e3c8", "e7c9a2", "d9a96b", "b98748", tod=tod)
    box(c, 70, 740, 430, 190, 40, "c75b52"); box(c, 70, 640, 430, 150, 40, "d9695f"); box(c, 90, 900, 40, 70, 6, "8a4038"); box(c, 440, 900, 40, 70, 6, "8a4038")
    oval(c, 880, 880, 70, 28, "000000", .15); box(c, 840, 760, 80, 110, 14, "b96f45"); oval(c, 880, 750, 62, 48, "4fb064"); oval(c, 850, 735, 40, 36, "6bc77a")


def s_office(c, tod):
    room(c, "e6edf5", "c5d0de", "9aa8bd", "7f8ea6", tod=tod)
    box(c, 70, 820, 520, 40, 8, "8a5a34"); box(c, 90, 860, 40, 170, 6, "6e4627"); box(c, 530, 860, 40, 170, 6, "6e4627")
    box(c, 220, 640, 200, 130, 10, "2a3040"); box(c, 232, 652, 176, 100, 6, "6cc0f0"); box(c, 300, 770, 40, 50, 4, "2a3040")


def s_class(c, tod):
    room(c, "fbf1d4", "e9d8a6", "d8b48a", "b89268", window=True, tod=tod)
    for x in (80, 420):
        box(c, x, 840, 280, 36, 8, "b77a3c"); box(c, x + 20, 876, 24, 130, 4, "7a4f26"); box(c, x + 236, 876, 24, 130, 4, "7a4f26")
    c.rectangle(0, 300, 640, 4); fill(c, "d9c488")


def s_shop(c, tod):
    room(c, "fde8c9", "e0b97a", "c9a77c", "a98456", window=False)
    for k in range(9):
        c.rectangle(k * 130 - 20, 150, 65, 130); fill(c, "d9423a" if k % 2 == 0 else "fffaf0")
    for y in (420, 580, 740):
        box(c, 40, y, 1000, 18, 4, "9a6a3a")
        for k in range(10):
            r = random.Random(y + k)
            box(c, 60 + k * 98, y - 70, 76, 70, 8, r.choice(["e65a4f", "4fb0e6", "f2c14e", "6cc070", "b07ae0"]))
    box(c, 0, 900, W, 110, 10, "8a5a34")


def s_market(c, tod):
    sky(c, tod)
    for k in range(7):
        c.move_to(k * 160 - 40, 250); c.line_to(k * 160 + 120, 250); c.line_to(k * 160 + 150, 380); c.line_to(k * 160 - 10, 380); c.close_path()
        fill(c, "e8553d" if k % 2 == 0 else "ffe9c2")
    c.rectangle(0, 380, W, HZ - 380); fill(c, "f5deb3")
    box(c, 0, 760, W, 260, 10, "a87444")
    for k in range(8):
        r = random.Random(k)
        for j in range(4):
            oval(c, 70 + k * 135 + j * 26, 760 - j % 2 * 24, 26, 26, r.choice(["e65a4f", "f2a03a", "6cc070", "f2d34a"]))
    floor(c, "efe3cf", "d8c7a8")


def s_bus_in(c, tod):
    c.rectangle(0, 0, W, H); fill(c, "fbf6e8")
    for sx in (-1, 1):  # the two side walls
        x0 = 0 if sx < 0 else W
        c.move_to(x0, 0); c.line_to(W / 2 + sx * 240, 330); c.line_to(W / 2 + sx * 240, 1100); c.line_to(x0, H); c.close_path(); fill(c, "f2c617")
    c.rectangle(W / 2 - 240, 330, 480, 770); fill(c, "f9d94a")
    box(c, W / 2 - 110, 470, 220, 330, 8, "e8edf3"); c.rectangle(W / 2 - 240, 330, 480, 18); fill(c, "d9ad10")
    for sx in (-1, 1):  # windows follow the wall
        def edge(x):  # x measured from the outer edge towards the centre, 0..300
            k = x / 300.0
            return 330 * k, H - (H - 1100) * k
        for x1, x2 in ((25, 95), (115, 185), (205, 275)):
            t1, b1 = edge(x1); t2, b2 = edge(x2)
            xs1, xs2 = (x1 * 1.8, x2 * 1.8) if sx < 0 else (W - x1 * 1.8, W - x2 * 1.8)
            h1, h2 = b1 - t1, b2 - t2
            c.move_to(xs1, t1 + h1 * .24); c.line_to(xs2, t2 + h2 * .24); c.line_to(xs2, t2 + h2 * .5); c.line_to(xs1, t1 + h1 * .5); c.close_path(); fill(c, "dff0fb", .85)
    c.move_to(0, H); c.line_to(W / 2 - 240, 1100); c.line_to(W / 2 + 240, 1100); c.line_to(W, H); c.close_path()
    g = cairo.LinearGradient(0, 1100, 0, H); g.add_color_stop_rgba(0, *rgb("b9bdca")); g.add_color_stop_rgba(1, *rgb("e8eaf0")); c.set_source(g); c.fill()
    for sc, yb in reversed(list(zip((1.0, .8, .64, .52, .42, .34), (1560, 1330, 1190, 1100, 1045, 1008)))):
        for sx in (-1, 1):
            a = 150 * sc
            x = W / 2 + sx * a if sx > 0 else W / 2 - a - 230 * sc
            box(c, x, yb - 330 * sc, 230 * sc, 300 * sc, 26 * sc, "2f6fd6")
            box(c, x, yb - 330 * sc, 70 * sc, 300 * sc, 26 * sc, "ffffff", .12)
            box(c, x - 6 * sc, yb - 50 * sc, 242 * sc, 56 * sc, 14 * sc, "1f4fa8")
            line(c, [(x + 115 * sc, yb + 4 * sc), (x + 115 * sc, yb + 70 * sc)], 12 * sc, "2a2a30")


SETS = {"street": s_street, "road": s_road, "park": s_park, "night": s_night, "home": s_home, "office": s_office,
        "class": s_class, "shop": s_shop, "market": s_market, "bus_in": s_bus_in}
_BG = {}


def background(name, tod):
    key = (name, tod)
    if key not in _BG:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        SETS.get(name, s_street)(cairo.Context(surf), tod)
        surf.flush()
        _BG[key] = np.ndarray((H, W, 4), np.uint8, surf.get_data()).copy()
    return _BG[key]


# ---------------------------------------------------------------- characters: a new look for every video
SKIN = ["f1c9a5", "e0a97c", "c68660", "a9693f", "8d5a3b"]
HAIR = ["1c100b", "24140f", "3a2416", "1b1b1f"]
BODY = ["2f6fe0", "e8873a", "2fb58f", "d9486a", "8a5ad6", "f2b632", "3aa1d9", "6cbf45"]
DEFAULT_CAST = [("Ravi", "man"), ("Asha", "woman"), ("Kiran", "boy"), ("Meera", "girl")]


def make_cast(topic, rnd):
    spec = topic.get("cast") or [{"name": n, "kind": k} for n, k in DEFAULT_CAST[:3]]
    cols = rnd.sample(BODY, min(len(BODY), len(spec)))
    out = []
    for k, m in enumerate(spec[:5]):
        kind = str(m.get("kind", "man")).lower()
        kind = {"grandfather": "elder", "grandmother": "granny", "child": "boy", "kid": "boy"}.get(kind, kind)
        if kind not in ("man", "woman", "boy", "girl", "elder", "granny"):
            kind = "man"
        child, old = kind in ("boy", "girl"), kind in ("elder", "granny")
        female = kind in ("woman", "girl", "granny")
        hair = {"man": rnd.choice(["short", "cap", "spiky"]), "boy": rnd.choice(["spiky", "short"]), "woman": rnd.choice(["bun", "long"]),
                "girl": rnd.choice(["pony", "long"]), "elder": "bald", "granny": "bun"}[kind]
        out.append(dict(name=str(m.get("name", "")), kind=kind, scale=.64 if child else .96 if old else 1.0, skin=rnd.choice(SKIN), hair_col="c9c9c9" if old else rnd.choice(HAIR),
                        hair=hair, body=cols[k % len(cols)], trim=rnd.choice(["ffffff", "f7e08a", "1b2333"]), glasses=old and rnd.random() < .6 or rnd.random() < .15,
                        stache=(kind == "man" and rnd.random() < .5) or kind == "elder", bindi=female and not child, cap_col=rnd.choice(["1f3a6e", "2a2a30", "7a2a2a"]),
                        ph=rnd.random() * 6))
    return out


def draw_char(c, p, x, y, s, mood, pose, now, talk, flip=1):
    s *= p["scale"]
    if pose != "sleep":
        oval(c, x, y + 6 * s, 80 * s, 16 * s, "000000", .16)
    c.save()
    if pose == "sleep":
        c.translate(x, y - 70 * s); c.rotate(-math.pi / 2); x, y = 0, 70 * s
        c.translate(0, 0)
    elif flip < 0:
        c.translate(x, 0); c.scale(-1, 1); x = 0
    else:
        pass
    bob = 0 if pose == "sleep" else (6 * math.sin(now * 3 + p["ph"]) + (10 * abs(math.sin(now * 8)) if pose == "walk" else 0)) * s
    y -= bob
    swing = 30 * s * math.sin(now * 8) if pose == "walk" else 0
    scared = pose == "scared"
    # legs
    for sx, sw in ((-24, swing), (24, -swing)):
        line(c, [(x + sx * s, y - 118 * s), (x + sx * s + sw, y + bob)], 13 * s, "1c1c24")
        oval(c, x + sx * s + sw + 8 * s, y + bob, 24 * s, 11 * s, "1c1c24")
    # arms
    wave = pose == "wave"
    for side in (-1, 1):
        sh = (x + side * 44 * s, y - 275 * s)
        if wave and side == 1:
            hand = (x + 100 * s + 10 * s * math.sin(now * 9), y - 430 * s + 25 * s * math.sin(now * 9))
        elif scared:
            hand = (x + side * (88 + 10 * math.sin(now * 14)) * s, y - 420 * s)
        else:
            hand = (x + side * (96 + (10 * math.sin(now * 8 + side) if pose == "walk" else 0)) * s, y - 190 * s)
        line(c, [sh, (hand[0] * .5 + sh[0] * .5 + side * 14 * s, (hand[1] + sh[1]) / 2), hand], 11 * s, "1c1c24")
        oval(c, hand[0], hand[1], 17 * s, 17 * s, "ffffff"); oval(c, hand[0], hand[1], 17 * s, 17 * s, "1c1c24", 0.0)
    # body
    box(c, x - 50 * s, y - 322 * s, 100 * s, 214 * s, 50 * s, p["body"])
    box(c, x - 50 * s, y - 322 * s, 34 * s, 214 * s, 50 * s, "ffffff", .13)
    c.rectangle(x - 50 * s, y - 236 * s, 100 * s, 20 * s); fill(c, p["trim"], .55)
    if p["kind"] in ("woman", "girl", "granny"):
        c.move_to(x - 50 * s, y - 175 * s); c.line_to(x + 50 * s, y - 175 * s); c.line_to(x + 66 * s, y - 116 * s); c.line_to(x - 66 * s, y - 116 * s); c.close_path(); fill(c, p["body"]);
        c.move_to(x - 50 * s, y - 175 * s); c.line_to(x + 50 * s, y - 175 * s); c.line_to(x + 66 * s, y - 116 * s); c.line_to(x - 66 * s, y - 116 * s); c.close_path(); fill(c, "000000", .08)
    hy = y - 400 * s
    hs = p["hair"]
    if hs in ("long", "pony"):
        box(c, x - 80 * s, hy - 40 * s, 160 * s, 190 * s, 60 * s, p["hair_col"])
    # head
    oval(c, x - 70 * s, hy + 6 * s, 12 * s, 17 * s, p["skin"]); oval(c, x + 70 * s, hy + 6 * s, 12 * s, 17 * s, p["skin"])
    oval(c, x, hy, 72 * s, 70 * s, p["skin"])
    c.save(); c.new_path(); c.arc(x, hy, 70 * s, 0, 2 * math.pi); c.clip()
    g = cairo.LinearGradient(x - 70 * s, 0, x + 70 * s, 0); g.add_color_stop_rgba(0, 1, 1, 1, .16); g.add_color_stop_rgba(.5, 0, 0, 0, 0); g.add_color_stop_rgba(1, .2, .05, 0, .16)
    c.set_source(g); c.paint(); c.restore()
    # hair on top
    if hs == "short":
        c.new_path(); c.arc(x, hy - 6 * s, 74 * s, math.pi * 1.02, math.pi * 1.98); c.close_path(); fill(c, p["hair_col"])
    elif hs == "spiky":
        c.move_to(x - 70 * s, hy - 18 * s)
        for k in range(6):
            c.line_to(x - 70 * s + k * 28 * s, hy - 100 * s - (22 * s if k % 2 == 0 else 0)); c.line_to(x - 56 * s + k * 28 * s, hy - 52 * s)
        c.line_to(x + 70 * s, hy - 18 * s); c.close_path(); fill(c, p["hair_col"])
    elif hs in ("long", "pony", "bun"):
        c.new_path(); c.arc(x, hy - 4 * s, 76 * s, math.pi * 1.0, math.pi * 2.0); c.close_path(); fill(c, p["hair_col"])
        if hs == "bun":
            oval(c, x, hy - 92 * s, 30 * s, 28 * s, p["hair_col"])
        if hs == "pony":
            oval(c, x + 82 * s, hy - 20 * s, 22 * s, 46 * s, p["hair_col"])
    elif hs == "bald":
        c.new_path(); c.arc(x - 66 * s, hy, 18 * s, 0, 2 * math.pi); fill(c, p["hair_col"]); c.new_path(); c.arc(x + 66 * s, hy, 18 * s, 0, 2 * math.pi); fill(c, p["hair_col"])
    if hs == "cap":
        c.new_path(); c.arc(x, hy - 8 * s, 76 * s, math.pi * 1.0, math.pi * 2.0); c.close_path(); fill(c, p["cap_col"])
        box(c, x - 18 * s, hy - 16 * s, 110 * s, 22 * s, 11 * s, p["cap_col"])
    # eyes and brows
    blink = (now + p["ph"]) % 3.4 < .12
    sleeping = mood == "sleep" or pose == "sleep"
    for sx in (-1, 1):
        ex, ey = x + sx * 27 * s, hy - 2 * s
        if sleeping or blink:
            line(c, [(ex - 12 * s, ey), (ex, ey + 7 * s), (ex + 12 * s, ey)], 5 * s, "1c1c24")
        elif mood == "shock":
            oval(c, ex, ey, 16 * s, 19 * s, "ffffff"); oval(c, ex, ey, 6 * s, 7 * s, "1c1c24")
        else:
            oval(c, ex, ey, 8.5 * s, 11 * s, "1c1c24"); oval(c, ex + 2.5 * s, ey - 3 * s, 2.6 * s, 2.6 * s, "ffffff")
        tilt = {"sad": -1, "worry": -1, "angry": 1, "shock": -.4}.get(mood, 0)
        if not sleeping and mood in ("sad", "worry", "angry", "shock"):
            line(c, [(ex - 14 * s, ey - 26 * s + sx * tilt * -8 * s), (ex + 14 * s, ey - 26 * s + sx * tilt * 8 * s)], 5 * s, "2a2018")
        if mood in ("happy", "laugh", "calm") or sleeping:
            oval(c, ex + sx * 12 * s, ey + 26 * s, 13 * s, 8 * s, "f08a8a", .45)
    if p["glasses"]:
        for sx in (-1, 1):
            c.new_path(); c.arc(x + sx * 27 * s, hy - 2 * s, 21 * s, 0, 2 * math.pi); c.set_line_width(4 * s); c.set_source_rgba(*rgb("2a2a30")); c.stroke()
        line(c, [(x - 6 * s, hy - 2 * s), (x + 6 * s, hy - 2 * s)], 4 * s, "2a2a30")
    if p["bindi"]:
        oval(c, x, hy - 30 * s, 5 * s, 5 * s, "d11a2a")
    if p["stache"]:
        oval(c, x - 15 * s, hy + 25 * s, 20 * s, 9 * s, "2a1c14"); oval(c, x + 15 * s, hy + 25 * s, 20 * s, 9 * s, "2a1c14")
    # mouth
    my = hy + 38 * s
    op = max(talk, .0)
    if mood == "laugh" or (mood == "happy" and op > .3):
        oval(c, x, my, 22 * s, (10 + 16 * max(op, .5)) * s, "5a1c20"); oval(c, x, my + 8 * s, 14 * s, 8 * s, "e8606a")
    elif mood == "shock":
        oval(c, x, my + 4 * s, 12 * s, (14 + 6 * op) * s, "5a1c20")
    elif sleeping:
        oval(c, x, my, 7 * s, (4 + 3 * math.sin(now * 2)) * s, "5a1c20")
    elif op > .12:
        oval(c, x, my, (12 + 4 * op) * s, (4 + 12 * op) * s, "5a1c20")
    elif mood in ("sad", "angry"):
        line(c, [(x - 16 * s, my + 8 * s), (x, my - 4 * s), (x + 16 * s, my + 8 * s)], 5 * s, "5a1c20")
    elif mood == "worry":
        line(c, [(x - 16 * s, my + 2 * s), (x - 5 * s, my - 3 * s), (x + 5 * s, my + 5 * s), (x + 16 * s, my)], 5 * s, "5a1c20")
    else:
        line(c, [(x - 16 * s, my - 2 * s), (x, my + 8 * s), (x + 16 * s, my - 2 * s)], 5 * s, "5a1c20")
    c.restore()


# ---------------------------------------------------------------- props: each is drawn around (0, 0) at scale 1
def ptext(c, text, x, y, size, col, maxw=900):
    t = str(text)
    if not t:
        return
    size = int(size)
    while text_w(t, size, True) > maxw and size > 20:
        size -= 4
    draw_line(c, t, x, y - size * .62, size, col, True, center=True)


def p_bus(c, text):
    box(c, -300, -210, 600, 230, 30, "f6c21c"); box(c, 120, -150, 180, 170, 22, "f6c21c")
    box(c, -300, -90, 600, 26, 0, "1f1f24", .85); box(c, -300, -90, 600, 10, 0, "ffffff", .25)
    for k in range(4):
        box(c, -270 + k * 92, -180, 78, 70, 10, "bfe6fb"); box(c, -270 + k * 92, -180, 78, 14, 6, "ffffff", .5)
    box(c, 140, -170, 86, 70, 10, "bfe6fb"); box(c, 250, -60, 50, 40, 8, "fff0a8")
    for wx in (-190, 160):
        oval(c, wx, 20, 52, 52, "1c1c24"); oval(c, wx, 20, 26, 26, "c9ccd6"); oval(c, wx, 20, 8, 8, "1c1c24")
    ptext(c, text, -30, -40, 40, "1f1f24", 360)


def p_car(c, text):
    box(c, -230, -110, 460, 100, 40, "d9423a"); box(c, -130, -200, 260, 100, 44, "d9423a")
    box(c, -110, -188, 100, 76, 16, "bfe6fb"); box(c, 10, -188, 100, 76, 16, "bfe6fb")
    for wx in (-130, 130):
        oval(c, wx, -6, 44, 44, "1c1c24"); oval(c, wx, -6, 20, 20, "c9ccd6")


def p_auto(c, text):
    box(c, -170, -190, 340, 170, 40, "f6c21c"); box(c, -170, -190, 340, 90, 40, "1f1f24"); box(c, -150, -170, 150, 70, 12, "bfe6fb")
    for wx in (-100, 110):
        oval(c, wx, 0, 40, 40, "1c1c24"); oval(c, wx, 0, 18, 18, "c9ccd6")


def p_thermo(c, text):
    box(c, -26, -230, 52, 380, 26, "ffffff"); box(c, -26, -230, 52, 380, 26, "000000", .08)
    box(c, -12, -60, 24, 190, 12, "e8353a"); oval(c, 0, 150, 44, 44, "e8353a"); oval(c, 0, 150, 44, 44, "ffffff", .0)
    for k in range(5):
        c.rectangle(30, -190 + k * 50, 22, 5); fill(c, "6a6a72")


def p_sun(c, text):
    oval(c, 0, 0, 110, 110, "ffd84a", .35); oval(c, 0, 0, 74, 74, "ffc233")
    for k in range(12):
        a = k * math.pi / 6
        line(c, [(math.cos(a) * 100, math.sin(a) * 100), (math.cos(a) * 140, math.sin(a) * 140)], 10, "ffc233")


def p_cloud(c, text):
    for dx, dy, r in ((0, 0, 70), (80, 14, 56), (-80, 18, 52), (36, -34, 52)):
        oval(c, dx, dy, r, r * .8, "f4f7fb")


def p_rain(c, text):
    p_cloud(c, text)
    for k in range(7):
        line(c, [(-100 + k * 34, 90), (-110 + k * 34, 130)], 7, "5aa8e8")


def p_moon(c, text):
    oval(c, 0, 0, 80, 80, "f6f0c8"); oval(c, 30, -18, 70, 70, "0f1840", .95)


def p_calendar(c, text):
    box(c, -110, -120, 220, 240, 18, "ffffff"); box(c, -110, -120, 220, 70, 18, "d9423a"); c.rectangle(-110, -80, 220, 30); fill(c, "d9423a")
    ptext(c, text or "", 0, 20, 110, "1f1f24", 190)


def p_clock(c, text):
    oval(c, 0, 0, 100, 100, "ffffff"); c.new_path(); c.arc(0, 0, 100, 0, 2 * math.pi); c.set_line_width(12); c.set_source_rgba(*rgb("1f1f24")); c.stroke()
    line(c, [(0, 0), (0, -58)], 10, "1f1f24"); line(c, [(0, 0), (44, 14)], 10, "d9423a")


def p_tick(c, text):
    oval(c, 0, 0, 90, 90, "ffffff"); c.new_path(); c.arc(0, 0, 90, 0, 2 * math.pi); c.set_line_width(10); c.set_source_rgba(*rgb("1f1f24")); c.stroke()
    line(c, [(-42, 2), (-12, 34), (46, -34)], 20, "2fb55a")


def p_cross(c, text):
    oval(c, 0, 0, 90, 90, "ffffff"); c.new_path(); c.arc(0, 0, 90, 0, 2 * math.pi); c.set_line_width(10); c.set_source_rgba(*rgb("1f1f24")); c.stroke()
    line(c, [(-40, -40), (40, 40)], 20, "e8353a"); line(c, [(40, -40), (-40, 40)], 20, "e8353a")


def p_heart(c, text):
    c.move_to(0, 70); c.curve_to(-130, -20, -60, -110, 0, -42); c.curve_to(60, -110, 130, -20, 0, 70); c.close_path(); fill(c, "e8353a")
    oval(c, -40, -40, 16, 10, "ffffff", .5)


def p_alert(c, text):
    box(c, -16, -100, 32, 120, 14, "e8353a"); oval(c, 0, 58, 20, 20, "e8353a")


def p_question(c, text):
    ptext(c, "?", 0, 20, 220, "2f6fe0", 200)


def p_zzz(c, text):
    ptext(c, "Z", -30, 40, 90, "2f6fe0", 100); ptext(c, "Z", 20, -20, 70, "2f6fe0", 100); ptext(c, "z", 56, -70, 50, "2f6fe0", 100)


def p_bag(c, text):
    box(c, -85, -80, 170, 160, 40, "e8553d"); box(c, -85, -10, 170, 20, 0, "000000", .12); box(c, -50, -40, 100, 60, 14, "d0402a")
    line(c, [(-45, -80), (0, -130), (45, -80)], 12, "b0321f")


def p_cup(c, text):
    box(c, -50, -40, 100, 90, 18, "ffffff"); c.new_path(); c.arc(60, 5, 28, -1.4, 1.4); c.set_line_width(12); c.set_source_rgba(*rgb("ffffff")); c.stroke()
    box(c, -50, -40, 100, 22, 10, "b9733a")
    for k in (-18, 18):
        line(c, [(k, -60), (k + 12, -90), (k - 6, -120)], 7, "d9d9e0", .8)


def p_board(c, text):
    box(c, -300, -170, 600, 340, 16, "7a4a2a"); box(c, -280, -150, 560, 300, 8, "1f6b45")
    parts = [t for t in str(text or "").split("|") if t]
    for k, t in enumerate(parts[:3]):
        ptext(c, t, 0, -80 + k * 110, 70 if len(parts) < 3 else 56, "f4f7e8", 500)


def p_sign(c, text):
    box(c, -10, -20, 20, 230, 6, "6a6a72"); box(c, -230, -150, 460, 170, 22, "ffffff"); c.new_path(); box(c, -216, -136, 432, 142, 16, "2f6fe0")
    ptext(c, text, 0, -64, 76, "ffffff", 380)


def p_phone(c, text):
    box(c, -90, -170, 180, 340, 30, "1f1f24"); box(c, -76, -150, 152, 300, 18, "e8f1fb")
    ptext(c, text, 0, -10, 40, "1f1f24", 140)
    box(c, -60, -130, 120, 34, 10, "2f6fe0", .9)


def p_money(c, text):
    for k, col in enumerate(("6cbf45", "86d65a", "6cbf45")):
        c.save(); c.translate(k * 14 - 14, k * -16); c.rotate((k - 1) * .12); box(c, -110, -52, 220, 104, 10, col); oval(c, 0, 0, 34, 34, "e8f7c8"); c.restore()
    oval(c, 100, 60, 34, 34, "f6c21c"); oval(c, 100, 60, 22, 22, "e6a800")


def p_lock(c, text):
    c.new_path(); c.arc(0, -40, 60, math.pi, 2 * math.pi); c.set_line_width(20); c.set_source_rgba(*rgb("6a6a72")); c.stroke()
    box(c, -90, -40, 180, 150, 22, "f2b632"); oval(c, 0, 30, 16, 16, "1f1f24"); box(c, -6, 30, 12, 44, 4, "1f1f24")


def p_key(c, text):
    c.new_path(); c.arc(-40, 0, 44, 0, 2 * math.pi); c.set_line_width(22); c.set_source_rgba(*rgb("f2b632")); c.stroke()
    line(c, [(4, 0), (150, 0)], 20, "f2b632"); line(c, [(110, 0), (110, 36)], 18, "f2b632"); line(c, [(146, 0), (146, 30)], 18, "f2b632")


def p_bell(c, text):
    c.move_to(-80, 60); c.curve_to(-70, -120, 70, -120, 80, 60); c.close_path(); fill(c, "f2b632"); oval(c, 0, 66, 22, 18, "c98a10")
    for k in (-1, 1):
        line(c, [(k * 110, -40), (k * 140, -70)], 9, "f2b632"); line(c, [(k * 120, -4), (k * 160, -14)], 9, "f2b632")


def p_gift(c, text):
    box(c, -90, -40, 180, 130, 10, "d9486a"); box(c, -100, -80, 200, 52, 10, "e8627f"); box(c, -14, -80, 28, 170, 0, "f6e08a")
    c.new_path(); c.arc(-26, -100, 26, 0, 2 * math.pi); c.set_line_width(12); c.set_source_rgba(*rgb("f6e08a")); c.stroke()
    c.new_path(); c.arc(26, -100, 26, 0, 2 * math.pi); c.stroke()


def p_fire(c, text):
    c.move_to(0, -150); c.curve_to(90, -60, 110, 40, 0, 90); c.curve_to(-110, 40, -90, -60, 0, -150); c.close_path(); fill(c, "f2692a")
    c.move_to(0, -70); c.curve_to(46, -20, 50, 40, 0, 74); c.curve_to(-50, 40, -46, -20, 0, -70); c.close_path(); fill(c, "ffd34a")


def p_house(c, text):
    box(c, -130, -70, 260, 190, 10, "f7ecd2"); c.move_to(-160, -60); c.line_to(0, -190); c.line_to(160, -60); c.close_path(); fill(c, "c75b52")
    box(c, -30, 20, 60, 100, 8, "8a5a34"); box(c, -100, -30, 50, 50, 6, "bfe6fb"); box(c, 50, -30, 50, 50, 6, "bfe6fb")


def p_bulb(c, text):
    oval(c, 0, -20, 70, 74, "ffe066"); oval(c, 0, -20, 100, 104, "fff1a0", .25); box(c, -30, 40, 60, 46, 10, "9aa0ad")
    for k in range(8):
        a = -math.pi + k * math.pi / 7
        line(c, [(math.cos(a) * 110, -20 + math.sin(a) * 110), (math.cos(a) * 140, -20 + math.sin(a) * 140)], 8, "ffd84a")


PROPS = {"bus": (p_bus, FEET - 40, .95), "car": (p_car, FEET - 40, 1.0), "auto": (p_auto, FEET - 30, 1.0), "thermometer": (p_thermo, 450, 1.0),
         "sun": (p_sun, 470, 1.0), "cloud": (p_cloud, 460, 1.2), "rain": (p_rain, 460, 1.2), "moon": (p_moon, 470, 1.0),
         "calendar": (p_calendar, 400, 1.0), "clock": (p_clock, 400, 1.0), "tick": (p_tick, 400, 1.0), "cross": (p_cross, 400, 1.0),
         "heart": (p_heart, 400, 1.0), "alert": (p_alert, 400, 1.0), "question": (p_question, 400, 1.0), "zzz": (p_zzz, 760, 1.0),
         "bag": (p_bag, FEET - 90, 1.0), "cup": (p_cup, FEET - 100, 1.0), "board": (p_board, 400, .85), "sign": (p_sign, 470, .9),
         "phone": (p_phone, 470, .9), "money": (p_money, FEET - 100, 1.0), "lock": (p_lock, 400, 1.0), "key": (p_key, 400, 1.0),
         "bell": (p_bell, 400, 1.0), "gift": (p_gift, FEET - 100, 1.0), "fire": (p_fire, FEET - 120, 1.0), "house": (p_house, FEET - 120, 1.2),
         "bulb": (p_bulb, 400, 1.0)}
FRONT = {"thermometer", "calendar", "clock", "tick", "cross", "heart", "alert", "question", "zzz", "bag", "cup", "board", "sign", "phone", "money", "lock", "key", "bell", "gift", "bulb", "sun", "cloud", "rain", "moon"}
BADGES = {"tick": "tick", "cross": "cross", "heart": "heart", "alert": "alert", "question": "question", "bulb": "bulb"}


def draw_prop(c, spec, now, t0):
    fn, dy, ds = PROPS.get(str(spec.get("t")), (None, 0, 1))
    if fn is None:
        return
    age = now - t0 - float(spec.get("at", 0.0))
    if age < 0:
        return
    k = ease(age / .32)
    pop = 1 + .22 * math.sin(clamp01(age / .32) * math.pi)
    x = W / 2 + float(spec.get("x", 0)) * 380
    y = float(spec.get("y", dy)) + 7 * math.sin(now * 2.2 + x)
    s = float(spec.get("s", 1)) * ds * (.5 + .5 * k) * pop
    c.save(); c.translate(x, y); c.scale(s, s)
    c.push_group()
    fn(c, spec.get("text", ""))
    c.pop_group_to_source(); c.paint_with_alpha(k)
    c.restore()


# ---------------------------------------------------------------- the plan
def plan(topic, tb, D):
    beats = topic["beats"]
    n = len(beats)
    subs = []
    for i, b in enumerate(beats):
        start = 0.0 if i == 0 else tb[i]["start"]
        end = tb[i + 1]["start"] if i + 1 < n else D
        sc = b.get("scene")
        sc = [sc] if isinstance(sc, dict) else [x for x in (sc or []) if isinstance(x, dict)][:3]
        if not sc:
            sc = [{"set": ["street", "park", "home"][i % 3], "chars": [{"who": 0, "mood": "calm"}]}]
        for k, s in enumerate(sc):
            subs.append(dict(spec=s, s=start + (end - start) * k / len(sc), e=start + (end - start) * (k + 1) / len(sc), beat=i, last=(i == n - 1 and k == len(sc) - 1)))
    return subs


HABIT = {"text": "", "t0": 1e9}  # the one habit of the story, shown as a card in the last seconds


def draw_habit(c, text, age):
    """A card with the habit in a few big words, so it lands even for someone who only sees the end."""
    k = ease(age / .35)
    size = 116
    lines = wrap(text, size, 860)
    while (len(lines) > 2 or max(text_w(x, size, True) for x in lines) > 860) and size > 56:
        size -= 6
        lines = wrap(text, size, 860)
    lines = lines[:2]
    w = min(980, max(text_w(x, size, True) for x in lines) + 120)
    h = len(lines) * size * 1.22 + 70
    cy = 410
    c.save()
    c.translate(W / 2, cy)
    c.scale(.85 + .15 * k, .85 + .15 * k)
    c.translate(-W / 2, -cy)
    x, y = W / 2 - w / 2, cy - h / 2
    box(c, x + 6, y + 12, w, h, 44, "000000", .22 * k)
    box(c, x - 8, y - 8, w + 16, h + 16, 52, "f08a2c", k)
    box(c, x, y, w, h, 44, "fffaf0", k)
    ty = y + 35
    for ln in lines:
        draw_line(c, ln, W / 2, ty, size, "2a2a38", True, alpha=k, center=True)
        ty += size * 1.22
    c.restore()


def default_x(n):
    return {1: [0], 2: [-.5, .5], 3: [-.78, 0, .78]}.get(n, [-.9, -.45, 0, .45, .9][:n])


def render_sub(c, sub, cast, now, words, buf_bg, tod_default):
    spec = sub["spec"]
    chars = [ch for ch in (spec.get("chars") or []) if isinstance(ch, dict)][:4]
    n = len(chars)
    xs = default_x(n)
    sc_def = {1: 1.55, 2: 1.35, 3: 1.15, 4: 1.0}.get(n, 1.2)
    talking = 0.0
    for pr in (spec.get("props") or []):  # big things on the ground stand behind the people
        if isinstance(pr, dict) and str(pr.get("t")) not in FRONT:
            draw_prop(c, pr, now, sub["s"])
    for w in words:
        if w["s"] <= now < w["e"]:
            d = max(.05, w["e"] - w["s"]); talking = .35 + .65 * abs(math.sin(math.pi * max(1, round(d / .17)) * (now - w["s"]) / d)); break
    age = now - sub["s"]
    enter = (1 - clamp01(age / .35)) ** 3
    for k, ch in enumerate(chars):
        who = int(ch.get("who", k)) % len(cast)
        at = float(ch.get("at", xs[k] if k < len(xs) else 0))
        pose = str(ch.get("pose", "stand"))
        mood = str(ch.get("mood", "calm"))
        if pose == "sleep":
            mood = "sleep"
        x = W / 2 + at * 360 + enter * (-160 if at < 0 else 160) + (210 if pose == "sleep" else 0)
        flip = -1 if (n >= 2 and at > 0.05) or ch.get("flip") else 1
        draw_char(c, cast[who], x, FEET if pose != "sleep" else FEET + 20, float(ch.get("s", sc_def)), mood, pose, now, talking if (ch.get("talk", k == 0)) else 0.0, flip)
    for pr in (spec.get("props") or []):
        if isinstance(pr, dict) and str(pr.get("t")) in FRONT:
            draw_prop(c, pr, now, sub["s"])
    if sub.get("last") and HABIT["text"] and now >= HABIT["t0"]:
        draw_habit(c, HABIT["text"], now - HABIT["t0"])
        return
    b = str(spec.get("badge") or "none")
    if b in BADGES:
        draw_prop(c, {"t": b, "x": 0.0, "y": 300, "s": 1.1, "at": .15}, now, sub["s"])


def main(topic_path, project):
    topic = json.load(open(topic_path, encoding="utf-8"))
    timing = json.load(open(os.path.join(project, "timing.json"), encoding="utf-8"))
    D, tb = timing["duration"], timing["beats"]
    rnd = random.Random(str(topic.get("id", "")) + os.environ.get("RARK_WORLD_SEED", ""))
    cast = make_cast(topic, rnd)
    cap = rnd.randrange(len(TALE_CAPS))
    subs = plan(topic, tb, D)
    hb = str((topic["beats"][-1].get("headline") or "")).strip()
    if hb and len(hb) <= 40:
        HABIT["text"] = hb.upper()
        HABIT["t0"] = max(D - 2.6, tb[-1]["start"] + .5)
    allwords = [w for b in tb for w in b.get("words", [])]
    open(os.path.join(project, "sub.ass"), "w", encoding="utf-8").write(build_ass(topic, timing, TALE_CAPS[cap]))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    enc = subprocess.Popen(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-vf", "ass=sub.ass:shaping=complex,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                            "-movflags", "+faststart", "video.mp4"], stdin=subprocess.PIPE, cwd=project)
    cur = 0
    for f in range(math.ceil(D * FPS)):
        now = f / FPS
        while cur + 1 < len(subs) and now >= subs[cur]["e"] - 1e-6:
            cur += 1
        sub = subs[cur]
        spec = sub["spec"]
        tod = str(spec.get("time", "day"))
        buf[:] = background(str(spec.get("set", "street")), tod)
        surf.mark_dirty()
        c = cairo.Context(surf)
        render_sub(c, sub, cast, now, allwords, None, tod)
        surf.flush()
        img = np.ndarray((H, W, 4), np.uint8, surf.get_data())
        age = now - sub["s"]
        z = 1.0 + .05 * (age / max(.5, sub["e"] - sub["s"]))
        frame = cv2.warpAffine(img, np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H * .55 * (1 - z)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if cur and age < .22:  # quick cross-fade from the previous scene
            ps = subs[cur - 1]
            surf2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            np.ndarray((H, W, 4), np.uint8, surf2.get_data())[:] = background(str(ps["spec"].get("set", "street")), str(ps["spec"].get("time", "day")))
            c2 = cairo.Context(surf2); render_sub(c2, ps, cast, now, allwords, None, "day"); surf2.flush()
            prev = np.ndarray((H, W, 4), np.uint8, surf2.get_data())
            frame = cv2.addWeighted(frame, age / .22, prev, 1 - age / .22, 0)
        enc.stdin.write(np.ascontiguousarray(frame).tobytes())
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError("ffmpeg failed")
    log(f"video.mp4 written, {D:.1f}s, cast={'+'.join(p['kind'] for p in cast)} scenes={len(subs)} cap={cap}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    try:
        sys.exit(main(sys.argv[1], sys.argv[2]))
    except Exception as e:
        log("failed:", type(e).__name__, str(e)[:500])
        sys.exit(3)
