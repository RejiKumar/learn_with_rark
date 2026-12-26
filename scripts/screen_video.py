#!/usr/bin/env python3
"""screen_video.py <topic.json> <project>  ->  <project>/video.mp4

"Screen recording" picture for a Short: a phone, tablet or laptop showing an AI chat. The prompt types itself into the
box, is sent, the assistant "thinks" and then writes its answer word by word, while a big headline, a coloured theme and
word-by-word captions follow the voice. Every video draws its own mix of colour theme, device, chat-app style and caption style.

Topic fields used (all optional except beats):
  "prompt": the exact line the viewer should type into an AI tool
  "reply":  ["short line", ...]  what a good answer looks like (2-3 short lines)
Without "prompt" the beats' headlines appear as chat bubbles instead.
Reads the voice timing from <project>/timing.json. Needs no API key: pip install cairocffi numpy opencv-python-headless pillow.
"""
import json, math, os, random, subprocess, sys
from functools import lru_cache

import cairocffi as cairo
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from story_video import W, H, FPS, rgb, box, build_ass, CAPS  # noqa: E402

NOTO = "/usr/share/fonts/truetype/noto/"

THEMES = [
    dict(name="mint", bg=("08111d", "0f3a45"), accent="7CF2C8", glow="1fbf9a"),
    dict(name="violet", bg=("120a24", "35206b"), accent="B79CFF", glow="7a4dff"),
    dict(name="sunset", bg=("1d0c14", "5a2036"), accent="FFB36B", glow="ff6b4a"),
    dict(name="ocean", bg=("06142a", "0e4a7a"), accent="6BD3FF", glow="1a8fe0"),
    dict(name="lime", bg=("0c1608", "2c4a14"), accent="C8F26B", glow="7bc22a"),
]
CHATS = {
    "light": dict(win="f6f7fb", head="ffffff", headfg="1b2333", user="1b2333", userfg="ffffff", ai="ffffff", aifg="1b2333",
                  input="ffffff", inputfg="1b2333", hint="8a93a6", line="e3e6ee"),
    "dark": dict(win="14171f", head="1b1f29", headfg="f2f5fb", user="2e3544", userfg="f2f5fb", ai="1b1f29", aifg="e7ebf5",
                 input="1f2430", inputfg="f2f5fb", hint="7c869c", line="2a3040"),
    "messenger": dict(win="eef1f7", head="ffffff", headfg="1b2333", user="3b7bff", userfg="ffffff", ai="ffffff", aifg="1b2333",
                      input="ffffff", inputfg="1b2333", hint="8a93a6", line="dde2ec"),
}
DEVICES = {  # screen size, body padding, corner radius, text size
    "phone": dict(sw=600, sh=900, pad=22, r=64, text=42),
    "tablet": dict(sw=860, sh=900, pad=26, r=40, text=46),
    "laptop": dict(sw=960, sh=620, pad=20, r=22, text=44),
}
DEVICE_CENTER_Y = 940


def log(*a):
    print("screen:", *a, flush=True)


# ---------------------------------------------------------------- text (real shaping for Tamil / Malayalam)
def font_for(text, size, bold=True):
    if any("\u0b80" <= ch <= "\u0bff" for ch in text):
        name = "NotoSansTamil"
    elif any("\u0d00" <= ch <= "\u0d7f" for ch in text):
        name = "NotoSansMalayalam"
    else:
        name = "NotoSans"
    suffix = "Bold" if bold else "Regular"
    return _font(NOTO + f"{name}-{suffix}.ttf", int(size))


@lru_cache(maxsize=256)
def _font(path, size):
    return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)


def text_w(text, size, bold=True):
    return font_for(text, size, bold).getlength(text)


def wrap(text, size, maxw, bold=True):
    lines, cur = [], ""
    for word in str(text).split():
        trial = (cur + " " + word).strip()
        if cur and text_w(trial, size, bold) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines or [""]


@lru_cache(maxsize=1500)
def _line_surface(text, size, col, bold):
    font = font_for(text, size, bold)
    l, t, r, b = font.getbbox(text)
    img = Image.new("RGBA", (r - l + 10, int(size * 1.6)), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((5 - l, int(size * 0.2)), text, font=font, fill=tuple(int(col[i:i + 2], 16) for i in (0, 2, 4)) + (255,))
    a = np.array(img, np.float32)
    bgra = np.ascontiguousarray(np.dstack([a[:, :, 2::-1] * a[:, :, 3:] / 255, a[:, :, 3]]).astype(np.uint8))
    h, w = bgra.shape[:2]
    return bgra, cairo.ImageSurface.create_for_data(memoryview(bgra).cast("B"), cairo.FORMAT_ARGB32, w, h), w, h


def draw_line(c, text, x, y, size, col, bold=True, alpha=1.0, center=False, scale=1.0):
    """y is the top of the text line box. Returns nothing."""
    if not text:
        return
    _, surf, w, h = _line_surface(text, int(size), col, bold)
    c.save()
    px = x - (w * scale / 2 if center else 5)
    c.translate(px, y - size * 0.2 * scale)
    c.scale(scale, scale)
    c.set_source_surface(surf, 0, 0)
    c.paint_with_alpha(alpha)
    c.restore()


def clamp01(v):
    return max(0.0, min(1.0, v))


def ease(v):
    v = clamp01(v)
    return v * v * (3 - 2 * v)


def reveal(text, t0, t1, now):
    """The first part of text that is visible at time now (typing / streaming by character)."""
    if now <= t0:
        return ""
    k = clamp01((now - t0) / max(0.05, t1 - t0))
    return text[: int(round(len(text) * k))]


# ---------------------------------------------------------------- the plan: what happens in the chat and when
def plan(topic, tb, D):
    beats = topic["beats"]
    n = len(beats)
    starts = [0.0 if i == 0 else tb[i]["start"] for i in range(n)]
    ends = [tb[i + 1]["start"] if i + 1 < n else D for i in range(n)]
    prompt = str(topic.get("prompt") or "").strip()
    if prompt:
        pb = 2 if n > 2 else min(1, n - 1)
        t0 = starts[pb] + 0.25
        t1 = max(t0 + 1.0, min(ends[pb] - 0.35, t0 + 0.055 * len(prompt)))
        send = t1 + 0.35
        reply = [str(x).strip() for x in (topic.get("reply") or []) if str(x).strip()]
        if not reply:
            reply = [str(beats[min(3, n - 1)]["say"])]
        r0 = send + 1.0
        r1 = max(r0 + 1.5, ends[min(n - 2, 4)] - 0.2)
        return dict(kind="prompt", prompt=prompt, type=(t0, t1), send=send, think=(send, r0), reply=reply, stream=(r0, r1),
                    starts=starts, ends=ends)
    msgs = []
    for i, b in enumerate(beats):
        text = str(b.get("headline") or b.get("say") or "").strip().capitalize() if b.get("headline") else " ".join(str(b["say"]).split()[:9])
        msgs.append(dict(who="ai" if i % 2 else "user", text=text, t0=starts[i] + 0.1, t1=min(ends[i] - 0.1, starts[i] + 1.0)))
    return dict(kind="beats", msgs=msgs, starts=starts, ends=ends)


# ---------------------------------------------------------------- drawing
class Look:
    def __init__(self, topic, rnd):
        self.theme = rnd.choice(THEMES)
        self.device = rnd.choice(list(DEVICES))
        self.chat = CHATS[rnd.choice(list(CHATS))]
        self.chat_name = [k for k, v in CHATS.items() if v is self.chat][0]
        self.cap_i = rnd.randrange(len(CHAT_CAPS))
        self.seed = rnd.randrange(1 << 30)


CHAT_CAPS = [dict(CAPS[i], mv=1450) for i in (0, 1, 3)]  # not the boxed style: its box shows behind unspoken words


def background(theme):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgba(0, *rgb(theme["bg"][0])); g.add_color_stop_rgba(1, *rgb(theme["bg"][1]))
    c.set_source(g); c.paint()
    # faint dotted grid so the picture has a "screen" feel
    c.set_source_rgba(1, 1, 1, 0.05)
    for gx in range(40, W, 60):
        for gy in range(40, H, 60):
            c.arc(gx, gy, 2.2, 0, 2 * math.pi); c.fill()
    return np.ndarray((H, W, 4), np.uint8, surf.get_data()).copy()


def glows(c, theme, now, seed):
    r = random.Random(seed)
    for k in range(3):
        bx, by = r.uniform(150, 930), r.uniform(300, 1500)
        x = bx + 90 * math.sin(now * 0.35 + k * 2.1)
        y = by + 70 * math.cos(now * 0.28 + k * 1.3)
        rad = r.uniform(380, 560)
        g = cairo.RadialGradient(x, y, 10, x, y, rad)
        g.add_color_stop_rgba(0, *rgb(theme["glow"], 0.30)); g.add_color_stop_rgba(1, *rgb(theme["glow"], 0.0))
        c.set_source(g); c.paint()


def draw_device(c, look, now, pulse):
    d = DEVICES[look.device]
    sw, sh, pad = d["sw"], d["sh"], d["pad"]
    cx = W / 2
    cy = DEVICE_CENTER_Y + 10 * math.sin(now * 0.9) - (28 if look.device == "laptop" else 0)
    sc = 1.0 + 0.025 * pulse
    c.save(); c.translate(cx, cy); c.scale(sc, sc); c.translate(-cx, -cy)
    x, y = cx - sw / 2, cy - sh / 2
    # shadow
    g = cairo.RadialGradient(cx, cy + sh * 0.55, 20, cx, cy + sh * 0.55, sw * 0.8)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.45); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.save(); c.translate(0, 0); c.set_source(g); c.rectangle(0, cy + sh * 0.2, W, sh); c.fill(); c.restore()
    box(c, x - pad, y - pad, sw + 2 * pad, sh + 2 * pad, d["r"] + pad * 0.6, "0b0d12")
    c.set_source_rgba(*rgb("2b3040")); c.set_line_width(3)
    box_outline(c, x - pad, y - pad, sw + 2 * pad, sh + 2 * pad, d["r"] + pad * 0.6)
    if look.device == "laptop":
        bx, by, bw = x - pad - 70, y + sh + pad - 4, sw + 2 * pad + 140
        c.new_path(); c.move_to(bx + 30, by); c.line_to(bx + bw - 30, by); c.line_to(bx + bw + 6, by + 34)
        c.line_to(bx - 6, by + 34); c.close_path(); c.set_source_rgba(*rgb("aeb4c4")); c.fill()
        box(c, cx - 90, by, 180, 12, 6, "8c93a6")
    return x, y, sw, sh, d, sc, cx, cy


def box_outline(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path(); c.stroke()


def sparkle(c, x, y, r, col, a=1.0):
    c.save(); c.translate(x, y)
    c.new_path(); c.move_to(0, -r)
    for ang in range(4):
        pass
    pts = [(0, -r), (r * 0.22, -r * 0.22), (r, 0), (r * 0.22, r * 0.22), (0, r), (-r * 0.22, r * 0.22), (-r, 0), (-r * 0.22, -r * 0.22)]
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path(); c.set_source_rgba(*rgb(col, a)); c.fill(); c.restore()


def avatar(c, x, y, r, theme):
    g = cairo.LinearGradient(x - r, y - r, x + r, y + r)
    g.add_color_stop_rgba(0, *rgb(theme["accent"])); g.add_color_stop_rgba(1, *rgb(theme["glow"]))
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source(g); c.fill()
    sparkle(c, x, y, r * 0.55, "0b0d12")


def draw_chat(c, look, geo, pl, now):
    x, y, sw, sh, d, sc, cx, cy = geo
    ch, theme, tsz = look.chat, look.theme, d["text"]
    c.save()
    box_path(c, x, y, sw, sh, d["r"] * 0.7)
    c.clip()
    c.set_source_rgba(*rgb(ch["win"])); c.paint()
    # header
    hh = int(tsz * 2.1)
    c.set_source_rgba(*rgb(ch["head"])); c.rectangle(x, y, sw, hh); c.fill()
    c.set_source_rgba(*rgb(ch["line"])); c.rectangle(x, y + hh - 2, sw, 2); c.fill()
    if look.device == "phone":
        box(c, cx - 60, y + 12, 120, 26, 13, "0b0d12")  # camera pill
    avatar(c, x + 52, y + hh / 2 + 8, 26, theme)
    draw_line(c, "AI Assistant", x + 96, y + hh / 2 - tsz * 0.35, tsz * 0.62, ch["headfg"], True)
    c.set_source_rgba(*rgb("34d399")); c.arc(x + sw - 46, y + hh / 2 + 8, 7, 0, 2 * math.pi); c.fill()
    # input bar
    ih = int(tsz * 2.0)
    iy = y + sh - ih
    c.set_source_rgba(*rgb(ch["input"])); c.rectangle(x, iy, sw, ih); c.fill()
    c.set_source_rgba(*rgb(ch["line"])); c.rectangle(x, iy, sw, 2); c.fill()
    field = (x + 22, iy + ih * 0.16, sw - 44 - 70, ih * 0.68)
    box(c, field[0], field[1], field[2], field[3], field[3] / 2, ch["win"])
    sbx, sby = x + sw - 22 - 31, iy + ih / 2
    inner = sw - 2 * 30
    msgs = []  # (who, lines, shown_chars_total, alpha)
    typing_text = ""
    thinking = None
    if pl["kind"] == "prompt":
        t0, t1 = pl["type"]
        if now < pl["send"]:
            typing_text = reveal(pl["prompt"], t0, t1, now)
        else:
            msgs.append(("user", pl["prompt"], pl["prompt"], clamp01((now - pl["send"]) / 0.25)))
            if now < pl["think"][1]:
                thinking = clamp01((now - pl["think"][0]) / 0.2)
            else:
                full = "\n".join(pl["reply"])
                shown = reveal(full, pl["stream"][0], pl["stream"][1], now)
                msgs.append(("ai", full, shown, 1.0))
    else:
        for m in pl["msgs"]:
            if now >= m["t0"]:
                msgs.append((m["who"], m["text"], reveal(m["text"], m["t0"], m["t1"], now), clamp01((now - m["t0"]) / 0.2)))
    # input text / placeholder
    fs = tsz * 0.8
    if typing_text:
        shown = typing_text
        while text_w(shown, fs, False) > field[2] - 40 and len(shown) > 3:
            shown = shown[1:]
        draw_line(c, shown, field[0] + 22, field[1] + field[3] / 2 - fs * 0.5, fs, ch["inputfg"], False)
        if int(now * 2.5) % 2 == 0:
            tw = text_w(shown, fs, False)
            c.set_source_rgba(*rgb(theme["glow"])); c.rectangle(field[0] + 24 + tw, field[1] + field[3] * 0.2, 3, field[3] * 0.6); c.fill()
    else:
        for k in range(3):
            c.set_source_rgba(*rgb(ch["hint"], 0.55)); c.arc(field[0] + 34 + k * 20, field[1] + field[3] / 2, 4.5, 0, 2 * math.pi); c.fill()
    live = bool(typing_text)
    c.arc(sbx, sby, 31, 0, 2 * math.pi)
    c.set_source_rgba(*rgb(theme["glow"] if live else ch["line"])); c.fill()
    c.set_source_rgba(*rgb("ffffff" if live else ch["hint"])); c.set_line_width(5); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(sbx, sby + 11); c.line_to(sbx, sby - 11); c.move_to(sbx - 11, sby - 1); c.line_to(sbx, sby - 12); c.line_to(sbx + 11, sby - 1); c.stroke()
    # messages area
    top, bottom = y + hh + 20, iy - 14
    area = bottom - top
    if not msgs and thinking is None:
        pulse = 0.5 + 0.5 * math.sin(now * 2.2)
        sparkle(c, cx, top + area * 0.42, 56 + 6 * pulse, theme["glow"], 0.9)
        sparkle(c, cx + 64, top + area * 0.42 - 54, 20, theme["accent"], 0.8)
        for k, wd in enumerate((0.42, 0.3)):
            box(c, cx - sw * wd / 2, top + area * 0.42 + 92 + k * 30, sw * wd, 14, 7, ch["line"])
    else:
        blocks = []
        for who, full, shown, al in msgs:
            maxw = inner * (0.86 if who == "ai" else 0.82)
            lines = []
            for para in full.split("\n"):
                lines += wrap(para, tsz * 0.82, maxw - 44, who == "user")
            line_h = tsz * 1.2
            bh = len(lines) * line_h + 36
            bw = min(maxw, max(text_w(l, tsz * 0.82, who == "user") for l in lines) + 44)
            blocks.append((who, lines, shown, al, bw, bh, line_h))
        if thinking is not None:
            blocks.append(("ai", None, "", thinking, 150, 70, 0))
        total = sum(b[5] + 22 for b in blocks)
        off = max(0, total - area)
        cy_ = top - off
        for who, lines, shown, al, bw, bh, line_h in blocks:
            bx = x + 30 if who == "ai" else x + sw - 30 - bw
            by = cy_
            if by + bh > top - 40 and by < bottom:
                c.push_group()
                col = ch["ai"] if who == "ai" else ch["user"]
                if look.chat_name == "messenger" and who == "user":
                    g = cairo.LinearGradient(bx, by, bx + bw, by + bh)
                    g.add_color_stop_rgba(0, *rgb("3b7bff")); g.add_color_stop_rgba(1, *rgb(theme["glow"]))
                    box_path(c, bx, by, bw, bh, 30); c.set_source(g); c.fill()
                else:
                    box(c, bx, by, bw, bh, 30, col)
                    if who == "ai" and look.chat_name != "dark":
                        c.set_source_rgba(*rgb(ch["line"])); c.set_line_width(2); box_outline(c, bx, by, bw, bh, 30)
                if lines is None:
                    for k in range(3):
                        dy = 7 * math.sin(now * 7 + k * 0.9)
                        c.set_source_rgba(*rgb(ch["hint"])); c.arc(bx + 44 + k * 32, by + bh / 2 + dy, 8, 0, 2 * math.pi); c.fill()
                else:
                    left = len(shown)
                    fg = ch["aifg"] if who == "ai" else ch["userfg"]
                    flat = "\n".join(lines)
                    for li, line in enumerate(lines):
                        if left <= 0:
                            break
                        part = line if left >= len(line) else line[:left]
                        left -= len(line) + 1
                        draw_line(c, part, bx + 22, by + 18 + li * line_h, tsz * 0.82, fg, who == "user")
                c.pop_group_to_source(); c.paint_with_alpha(al)
            cy_ += bh + 22
        # copy / thumbs row once the answer is complete
        if pl["kind"] == "prompt" and msgs and msgs[-1][0] == "ai" and len(msgs[-1][2]) >= len(msgs[-1][1]):
            ry = min(cy_ - 4, bottom - 40)
            for k in range(3):
                box(c, x + 30 + k * 62, ry, 50, 34, 12, ch["line"])
    c.restore()
    # sheen on the glass
    c.save(); box_path(c, x, y, sw, sh, d["r"] * 0.7); c.clip()
    g = cairo.LinearGradient(x, y, x + sw, y + sh)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.10); g.add_color_stop_rgba(0.35, 1, 1, 1, 0.0)
    c.set_source(g); c.paint(); c.restore()


def box_path(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def draw_top(c, look, topic, pl, now):
    theme = look.theme
    label = str(topic.get("label", "")).upper()
    if label:
        size = 40
        lines = wrap(label, size, 880, True)[:1]
        tw = text_w(lines[0], size, True)
        box(c, W / 2 - tw / 2 - 34, 188, tw + 68, 74, 37, theme["accent"], 0.95)
        draw_line(c, lines[0], W / 2, 202, size, "0b0d12", True, center=True)
    beats = topic["beats"]
    starts = pl["starts"]
    i = max(k for k in range(len(starts)) if now >= starts[k] - 1e-6)
    head = str(beats[i].get("headline") or "").strip()
    if head:
        age = now - starts[i]
        sc = 0.86 + 0.14 * ease(age / 0.25)
        al = ease(age / 0.18)
        size = 88
        lines = wrap(head, size, 960, True)
        while len(lines) > 2 and size > 56:
            size -= 6
            lines = wrap(head, size, 960, True)
        for k, line in enumerate(lines[:2]):
            draw_line(c, line, W / 2, 290 + k * size * 1.15, size, "ffffff", True, alpha=al, center=True, scale=sc)
        w = text_w(lines[0], size, True) * 0.5 * ease(age / 0.4)
        c.set_source_rgba(*rgb(theme["accent"])); c.rectangle(W / 2 - w / 2, 290 + len(lines[:2]) * size * 1.15 + 14, w, 8); c.fill()


def draw_badge(c, look, now, start):
    """A check mark pops onto the device in the closing beat."""
    age = now - start
    if age < 0:
        return
    k = ease(age / 0.35)
    over = 1 + 0.25 * math.sin(clamp01(age / 0.35) * math.pi)
    x, y, r = W / 2 + DEVICES[look.device]["sw"] / 2 - 30, DEVICE_CENTER_Y - DEVICES[look.device]["sh"] / 2 - 10, 62 * k * over
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(*rgb(look.theme["accent"])); c.fill()
    c.set_source_rgba(*rgb("0b0d12")); c.set_line_width(12 * k); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(x - r * 0.36, y + r * 0.02); c.line_to(x - r * 0.08, y + r * 0.32); c.line_to(x + r * 0.4, y - r * 0.28); c.stroke()


def main(topic_path, project):
    topic = json.load(open(topic_path, encoding="utf-8"))
    timing = json.load(open(os.path.join(project, "timing.json"), encoding="utf-8"))
    D, tb = timing["duration"], timing["beats"]
    rnd = random.Random(str(topic.get("id", "")) + os.environ.get("RARK_WORLD_SEED", ""))
    look = Look(topic, rnd)
    pl = plan(topic, tb, D)
    open(os.path.join(project, "sub.ass"), "w", encoding="utf-8").write(build_ass(topic, timing, CHAT_CAPS[look.cap_i]))
    bg = background(look.theme)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    last_start = pl["starts"][-1]
    enc = subprocess.Popen(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-vf", "ass=sub.ass:shaping=complex,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                            "-movflags", "+faststart", "video.mp4"], stdin=subprocess.PIPE, cwd=project)
    for f in range(math.ceil(D * FPS)):
        now = f / FPS
        buf[:] = bg
        surf.mark_dirty()
        c = cairo.Context(surf)
        glows(c, look.theme, now, look.seed)
        pulse = 0.0
        if now >= last_start:
            pulse = math.sin(clamp01((now - last_start) / 0.6) * math.pi)
        geo = draw_device(c, look, now, pulse)
        draw_chat(c, look, geo, pl, now)
        c.restore()
        draw_top(c, look, topic, pl, now)
        if now >= last_start:
            draw_badge(c, look, now, last_start + 0.2)
        # progress line
        c.set_source_rgba(*rgb(look.theme["accent"], 0.9)); c.rectangle(0, H - 14, W * now / D, 14); c.fill()
        surf.flush()
        enc.stdin.write(buf.tobytes())
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError("ffmpeg failed")
    log(f"video.mp4 written, {D:.1f}s, theme={look.theme['name']} device={look.device} chat={look.chat_name} cap={look.cap_i} mode={pl['kind']}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    try:
        sys.exit(main(sys.argv[1], sys.argv[2]))
    except Exception as e:
        log("failed:", type(e).__name__, str(e)[:500])
        sys.exit(3)
