#!/usr/bin/env python3
"""presenter_video.py <topic.json> <project>  ->  <project>/video.mp4

"Creator" look for a Short: a neon studio background, the red-panda host big in the frame and talking, glass step cards
that pop in beside the host (phone, toggle, download, bell, search, checklist), confetti, big outlined captions with one
coloured word, and a closing "COMMENT <KEYWORD>" card. Same contract as story_video.py: reads <project>/timing.json.
Pick it with  "style": "presenter"  in a topic, or RARK_STYLE=presenter.
"""
import json, math, os, random, subprocess, sys
import cairocffi as cairo
import cv2
import numpy as np
import story_video as sv
from story_video import W, H, FPS, box, oval, line, fill, rgb, fit_text

CAP = dict(size=92, prim="&H00FFFFFF", out="&H00A02878", back="&H00000000", bs=1, ow=9, sh=0, mv=1330,
           cols=["&H3CE0FF&", "&H8CFF9A&", "&HFFB0FF&", "&HFFD070&"])
CARDS = ["phone", "toggle", "download", "bell", "search", "checklist"]
CONF = ["ffd23c", "ff5fa2", "3ddcff", "7cf28c", "ffffff", "b48cff"]


def background(seed):
    rnd = random.Random(seed)
    buf = np.zeros((H, W, 4), np.uint8)
    s = cairo.ImageSurface.create_for_data(memoryview(buf).cast("B"), cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *rgb("5b3fb0")[:3]); g.add_color_stop_rgb(.55, *rgb("3a2a7a")[:3]); g.add_color_stop_rgb(1, *rgb("1b1440")[:3])
    c.set_source(g); c.paint()
    box(c, 640, 230, 520, 700, 20, "2a1f66", .55)          # shelf / wall panel
    for k in range(5):
        box(c, 700, 330 + k * 130, 400, 12, 4, "8e7cff", .35)
    for col, x, y, r in (("ff4fa8", 90, 560, 150), ("35e0ff", 980, 900, 170), ("ff4fa8", 900, 420, 120), ("35e0ff", 140, 1000, 120)):
        rg = cairo.RadialGradient(x, y, 4, x, y, r)  # neon glows
        rg.add_color_stop_rgba(0, *rgb(col)[:3], .75); rg.add_color_stop_rgba(1, *rgb(col)[:3], 0)
        c.set_source(rg); c.arc(x, y, r, 0, 6.2832); c.fill()
    for _ in range(26):
        oval(c, rnd.uniform(0, W), rnd.uniform(80, 1100), rnd.uniform(14, 40), rnd.uniform(14, 40), rnd.choice(["ffffff", "ffb4e6", "9be8ff"]), .10)
    surf = cv2.GaussianBlur(buf, (0, 0), 5)
    return surf


def glass(c, x, y, w, h, k):
    """A frosted glass card popping in with a little overshoot."""
    k = min(1.0, k); e = 1 - (1 - k) ** 3
    sc = (.55 + .45 * e) * (1 + .06 * math.sin(k * math.pi))
    c.save(); c.translate(x + w / 2, y + h / 2); c.scale(sc, sc); c.translate(-w / 2, -h / 2)
    box(c, 8, 14, w, h, 40, "0a0630", .30)
    box(c, 0, 0, w, h, 40, "ffffff", .55)
    box(c, 4, 4, w - 8, h - 8, 36, "8a7ae0", .62)
    box(c, 4, 4, w - 8, 120, 36, "ffffff", .10)
    return e


def icon(c, kind, cx, cy, t):
    if kind == "phone":
        box(c, cx - 62, cy - 110, 124, 220, 24, "15122e"); box(c, cx - 54, cy - 100, 108, 200, 18, "ff7ab8")
        g = cairo.LinearGradient(cx - 54, cy - 100, cx + 54, cy + 100); g.add_color_stop_rgb(0, *rgb("ffd23c")[:3]); g.add_color_stop_rgb(.5, *rgb("ff5fa2")[:3]); g.add_color_stop_rgb(1, *rgb("5b7cff")[:3])
        c.set_source(g); c.new_path(); c.rectangle(cx - 54, cy - 70, 108, 150); c.fill()
        d = 10 * math.sin(t * 5)
        oval(c, cx + 42 + d, cy + 62 + d, 26, 22, "ffd3a8"); line(c, [(cx + 60 + d, cy + 82 + d), (cx + 92 + d, cy + 110 + d)], 24, "5aa0ff")
    elif kind == "toggle":
        on = (t % 2.4) > .8
        box(c, cx - 96, cy - 40, 192, 80, 40, "3ddc84" if on else "8a8aa0")
        oval(c, cx + (54 if on else -54), cy, 31, 31, "ffffff")
        if on:
            for a in range(8):
                ang = a * .785 + t
                line(c, [(cx + 54 + 44 * math.cos(ang), cy + 44 * math.sin(ang)), (cx + 54 + 66 * math.cos(ang), cy + 66 * math.sin(ang))], 5, "fff3a0", .9)
    elif kind == "download":
        box(c, cx - 66, cy - 108, 132, 216, 24, "15122e"); box(c, cx - 58, cy - 98, 116, 196, 18, "2f8cff")
        dy = 14 * math.sin(t * 4)
        c.new_path(); c.move_to(cx - 14, cy - 50 + dy); c.line_to(cx + 14, cy - 50 + dy); c.line_to(cx + 14, cy + 4 + dy); c.line_to(cx + 36, cy + 4 + dy)
        c.line_to(cx, cx * 0 + cy + 50 + dy); c.line_to(cx - 36, cy + 4 + dy); c.line_to(cx - 14, cy + 4 + dy); c.close_path(); fill(c, "ffffff")
        box(c, cx - 36, cy + 64, 72, 10, 5, "ffffff", .9)
    elif kind == "bell":
        c.save(); c.translate(cx, cy - 90); c.rotate(.28 * math.sin(t * 7)); c.translate(-cx, -(cy - 90))
        c.new_path(); c.move_to(cx - 70, cy + 60); c.curve_to(cx - 70, cy - 20, cx - 56, cy - 100, cx, cy - 100)
        c.curve_to(cx + 56, cy - 100, cx + 70, cy - 20, cx + 70, cy + 60); c.close_path(); fill(c, "ffd23c")
        box(c, cx - 86, cy + 52, 172, 26, 13, "ffb81c"); oval(c, cx, cy + 96, 18, 16, "ffb81c")
        c.restore()
    elif kind == "search":
        box(c, cx - 140, cy - 34, 280, 68, 34, "ffffff"); box(c, cx + 80, cy - 26, 52, 52, 26, "3ddc84")
        n = int((t * 7) % 12)
        box(c, cx - 118, cy - 6, 14 * n + 6, 12, 6, "7a6ad0", .8)
    elif kind == "checklist":
        for r in range(3):
            y = cy - 90 + r * 84
            on = t * 1.4 > r * .7
            box(c, cx - 140, y - 30, 280, 60, 18, "ffffff", .9)
            oval(c, cx - 106, y, 22, 22, "3ddc84" if on else "c8c4e8")
            if on:
                line(c, [(cx - 116, y), (cx - 108, y + 9), (cx - 94, y - 9)], 5, "ffffff")
            box(c, cx - 66, y - 8, 150 - r * 22, 16, 8, "7a6ad0", .7)


def cta_card(c, kw, t):
    k = min(1.0, t / .35); e = 1 - (1 - k) ** 3
    pul = 1 + .04 * math.sin(t * 6)
    c.save(); c.translate(W / 2, 560); c.scale((.6 + .4 * e) * pul, (.6 + .4 * e) * pul)
    c.set_font_size(130); c.select_font_face(sv.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    w = min(940, c.text_extents(kw)[2] + 120)
    box(c, -w / 2 + 8, -100 + 14, w, 200, 60, "0a0630", .35)
    box(c, -w / 2, -100, w, 200, 60, "ffffff", .9); box(c, -w / 2 + 8, -92, w - 16, 184, 54, "7a2dd0")
    fit_text(c, kw, 0, 46, 130, w - 70, "ffffff")
    for a in range(10):  # sparkle burst
        ang = a * .628 + t * 1.5; r0 = w / 2 + 14 + 10 * math.sin(t * 8 + a)
        line(c, [(r0 * .9 * math.cos(ang) * .8, 100 * math.sin(ang) * 1.1), (r0 * math.cos(ang) * .86, 118 * math.sin(ang) * 1.3)], 6, "fff3a0", .85)
    c.restore()
    px, py = W / 2 + 120 + 8 * math.sin(t * 5), 650 + 8 * math.sin(t * 5)   # mouse pointer
    c.new_path(); c.move_to(px, py); c.line_to(px, py + 90); c.line_to(px + 25, py + 68); c.line_to(px + 52, py + 118); c.line_to(px + 72, py + 108)
    c.line_to(px + 46, py + 60); c.line_to(px + 82, py + 56); c.close_path(); fill(c, "ffffff"); c.set_source_rgba(*rgb("2a1a66")); c.set_line_width(5); c.stroke()


class Pres:
    def __init__(self, topic, timing, world_seed, hat):
        self.tb, self.D, self.hat = timing["beats"], timing["duration"], hat
        self.beats = topic["beats"]; self.n = len(self.beats)
        self.bg = background(world_seed)
        r = random.Random(world_seed)
        self.conf = [(r.uniform(0, W), r.uniform(0, H), r.uniform(120, 340), r.uniform(0, 6.3), r.choice(CONF), r.uniform(10, 20)) for _ in range(70)]
        self.human = None
        if os.environ.get("RARK_PRESENTER", "human") != "panda":   # a person-like presenter, in the look of the topic's language
            kind = os.environ.get("RARK_PRESENTER_KIND") or ("woman" if world_seed % 2 else "man")
            self.human = sv.make_person(random.Random(world_seed), kind, [], topic.get("language") or "en")
        self.buf = self.bg.copy()
        self.surf = cairo.ImageSurface.create_for_data(memoryview(self.buf).cast("B"), cairo.FORMAT_ARGB32, W, H)

    def index(self, now):
        i = 0
        for k, b in enumerate(self.tb):
            if now >= (0 if k == 0 else b["start"]):
                i = k
        return i

    def mouth(self, i, now):
        for w in self.tb[i].get("words", []):
            if w["s"] <= now < w["e"]:
                d = max(.05, w["e"] - w["s"]); n = max(1, round(d / .17))
                return .35 + .65 * abs(math.sin(math.pi * n * (now - w["s"]) / d))
        return 0.0

    def frame(self, now):
        i = self.index(now)
        start = 0.0 if i == 0 else self.tb[i]["start"]
        t = now - start
        beat = self.beats[i]
        head = str(beat.get("headline") or "").upper()
        last = i == self.n - 1
        cta = last and head.startswith("COMMENT")
        np.copyto(self.buf, self.bg)
        c = cairo.Context(self.surf)
        pop = max(0.0, 1 - t / .35)
        mood = "surprised" if i == 0 else "happy"
        sc = 1.5 * (1 + .045 * pop * pop)
        if self.human:
            sv.person(c, self.human, W / 2 - 40 + 10 * math.sin(now * .9), 2180, 1.75 * (1 + .03 * pop * pop), mood, now, look=.25 * math.sin(now * .8),
                      talk=self.mouth(i, now), speaking=True)
        else:
            sv.mascot(c, W / 2 - 40 + 14 * math.sin(now * .9), 1800, sc, mood, now, talk=self.mouth(i, now), look=.3 * math.sin(now * .8), hat=self.hat)
        if i == 0:   # the hook: the topic title pops up above the host
            k = 1 - (1 - min(1, t / .4)) ** 3
            c.save(); c.translate(W / 2, 330); c.scale(.7 + .3 * k, .7 + .3 * k)
            box(c, -450 + 8, -120 + 12, 900, 240, 56, "0a0630", .35); box(c, -450, -120, 900, 240, 56, "ffd23c")
            fit_text(c, str(self.beats[0].get("headline") or "").upper() or "WATCH THIS", 0, 36, 96, 820, "2a1a66")
            c.restore()
        elif cta:
            cta_card(c, head.split()[-1], t)
        else:
            kind = CARDS[(i - 1) % len(CARDS)]
            for words, k in ((("SKILL", "UPLOAD", "ADD", "DOWNLOAD", "SAVE"), "download"), (("FREE", "ON", "SETTINGS", "SWITCH", "TOGGLE"), "toggle"),
                             (("ASK", "PROMPT", "SEARCH", "TYPE", "WRITE"), "search"), (("TRY", "TODAY", "CHECK", "STEP", "LIST"), "checklist"),
                             (("CHAT", "TASK", "REEL", "PHONE", "VIDEO"), "phone"), (("SOUND", "MUSIC", "VOICE", "ALERT"), "bell")):
                if any(w in head.split() for w in words):
                    kind = k; break
            x, y, w, h = 650, 240, 380, 470
            e = glass(c, x, y, w, h, t / .4)
            box(c, 20, 20, 62, 62, 31, "2f8cff"); fit_text(c, str(i), 51, 64, 40, 50, "ffffff")
            icon(c, kind, w / 2, 215, now)
            fit_text(c, head[:22] if head.isascii() else head, w / 2, 400, 40, w - 50, "ffffff")
            c.restore()
        if i == 0 or last:   # confetti
            for (x0, y0, vy, ph, col, sz) in self.conf:
                tt = now if i == 0 else t
                y = (y0 + vy * tt) % (H + 60) - 30
                if i == 0 and tt > 1.8:
                    break
                oval(c, x0 + 30 * math.sin(ph + tt * 2), y, sz * .6, sz * (.35 + .3 * abs(math.sin(ph + tt * 6))), col, .95)
        self.surf.flush()
        img = np.ascontiguousarray(self.buf[:, :, :3])
        z = 1 + .03 * pop
        if z > 1.001:
            img = cv2.warpAffine(img, np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H * .55 * (1 - z)]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
        return img


def main(topic_path, project):
    topic = json.load(open(topic_path, encoding="utf-8"))
    timing = json.load(open(os.path.join(project, "timing.json"), encoding="utf-8"))
    D = timing["duration"]
    hat = {"1": True, "0": False}.get(os.environ.get("RARK_HAT", ""), __import__("datetime").date.today().month in (12, 1))
    seed = sum(map(ord, str(topic.get("id", "x"))))
    p = Pres(topic, timing, seed, hat)
    open(os.path.join(project, "sub.ass"), "w", encoding="utf-8").write(sv.build_ass(topic, timing, CAP))
    vig = sv.make_vignette((1, 1, 1))
    vig = np.clip(vig.astype(np.float32) * .35 + 255 * .65, 0, 255).astype(np.uint8)  # lighter than the storybook look
    enc = subprocess.Popen(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-vf", "ass=sub.ass:shaping=complex,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                            "-movflags", "+faststart", "video.mp4"], stdin=subprocess.PIPE, cwd=project)
    for f in range(math.ceil(D * FPS)):
        img = cv2.multiply(p.frame(f / FPS), vig, scale=1 / 255)
        enc.stdin.write(img.tobytes())
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError("ffmpeg failed")
    print(f"presenter: video.mp4 written, {D:.1f}s, {p.n} beats")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
