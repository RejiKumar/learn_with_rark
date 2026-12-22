#!/usr/bin/env python3
"""Lead magnets: now and then a video ends with "Comment KEYWORD and I will send you the free guide".

plan(topic, lang) decides (about one video in four, RARK_CTA_RATE changes that, RARK_CTA=1/0 forces it),
writes the one-page PDF guide to topics/guides/<id>.pdf and returns the closing beat plus a note for the description.
A topic can choose its own keyword and a hand-written guide:
  "cta":   {"keyword": "MobileClaude"}
  "guide": {"title": "...", "intro": "...", "steps": [{"h": "heading", "t": "text"}], "today": "..."}
topics/guides/index.json lists every guide (keyword -> link), for the comment auto-reply tool.
"""
import datetime, json, os, random, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUIDES = os.path.join(ROOT, "topics", "guides")
REPO = os.environ.get("GITHUB_REPOSITORY", "RejiKumar/learn_with_rark")

# category -> (keyword, what the guide is called, colour)
KINDS = {"safety": ("SAFE", "scam safety checklist", "3b66d9"), "society": ("BALANCE", "two-sides summary", "e8782f"),
         "food": ("RECIPE", "recipe card", "e8782f"), "nature": ("NATURE", "nature fact sheet", "3f9b5b"),
         "science": ("SCIENCE", "science cheat sheet", "3b66d9"), "kids": ("KIDS", "kids activity sheet", "e8a02f"),
         "space": ("SPACE", "space fact sheet", "5b4bd6"), "history": ("HISTORY", "history timeline sheet", "a9743a"),
         "geography": ("MAP", "geography fact sheet", "2f9bb0"), "language": ("WORDS", "word list", "d6504b"),
         "life": ("LIFE", "habit checklist", "3f9b5b")}
DEFAULT = ("TECH", "quick guide", "3b66d9")

SAY = {  # the closing line, with {k} = keyword. Keywords stay in English letters in every language.
    "en": "Comment {k} below, and I will send you the free guide.",
    "ta": "கீழே {k} என்று கமெண்ட் செய்யுங்கள். இலவச வழிகாட்டியை உங்களுக்கு அனுப்புகிறேன்.",
    "ml": "താഴെ {k} എന്ന് കമന്റ് ചെയ്യൂ. സൗജന്യ ഗൈഡ് ഞാൻ അയച്ചുതരാം.",
}


def _id(topic):
    return re.sub(r"[^a-z0-9-]+", "-", str(topic.get("id") or topic.get("title", "guide")).lower()).strip("-")[:80]


def _wrap(c, text, width, size, bold=False):
    import cairocffi as cairo
    c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    lines, cur = [], ""
    for w in str(text).split():
        t = (cur + " " + w).strip()
        if c.text_extents(t)[4] <= width or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    return lines + ([cur] if cur else [])


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def build_pdf(topic, kw, kind, path):
    """One A4 page: title, key points, a 'do this today' box, and the host."""
    import cairocffi as cairo
    W, H = 595, 842
    beats = [b.get("say_en") or b.get("say", "") for b in topic.get("beats", [])]
    g = topic.get("guide") or {}
    title = g.get("title") or topic.get("title", "Free guide")
    intro = g.get("intro") or "A one-page summary of the video. Save it, and share it with someone who needs it."
    steps = g.get("steps") or [{"h": "", "t": s} for s in beats[1:-1]]
    today = g.get("today") or (beats[-1] if beats else "")
    col = _rgb(kind[2])
    s = cairo.PDFSurface(path, W, H)
    c = cairo.Context(s)
    c.set_source_rgb(1, .985, .95); c.paint()
    c.set_source_rgb(*col); c.rectangle(0, 0, W, 150); c.fill()
    try:  # the red panda host, in the corner
        import story_video as sv
        sv.mascot(c, 505, 196, .2, "happy", 1.0, hat=datetime.date.today().month in (12, 1))
    except Exception as e:
        print("guide: no mascot:", type(e).__name__, e)
    c.set_source_rgb(1, 1, 1)
    c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); c.set_font_size(11)
    c.move_to(40, 40); c.show_text(("FREE " + kind[1]).upper() + "  -  RARK SHORTS")
    y = 78
    for ln in _wrap(c, title, 400, 26, True)[:3]:
        c.set_source_rgb(1, 1, 1); c.move_to(40, y); c.show_text(ln); y += 32
    y = max(y, 150) + 30
    c.set_source_rgb(.2, .2, .25)
    if intro:
        for ln in _wrap(c, intro, 515, 14)[:3]:
            c.move_to(40, y); c.show_text(ln); y += 20
        y += 14
    for i, st in enumerate(steps[:6], 1):
        lines = ([("b", x) for x in _wrap(c, st["h"], 470, 16, True)] if st.get("h") else []) + [("n", x) for x in _wrap(c, st["t"], 470, 15)]
        if y + 22 * len(lines) > 640:
            break
        c.new_path(); c.set_source_rgb(*col); c.arc(54, y - 5, 14, 0, 6.2832); c.fill()
        c.set_source_rgb(1, 1, 1); c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(13)
        c.move_to(49 if i < 10 else 46, y); c.show_text(str(i))
        for kind_, ln in lines:
            c.set_source_rgb(.12, .12, .16)
            c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if kind_ == "b" else cairo.FONT_WEIGHT_NORMAL)
            c.set_font_size(16 if kind_ == "b" else 15)
            c.move_to(80, y); c.show_text(ln); y += 22
        y += 20
    if today:  # the do-this-today box
        lines = _wrap(c, today, 480, 14)[:4]
        h = 46 + 19 * len(lines)
        y += 6
        c.set_source_rgba(*col, .12); c.rectangle(40, y, 515, h); c.fill()
        c.set_source_rgb(*col); c.rectangle(40, y, 6, h); c.fill()
        c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(13)
        c.move_to(60, y + 24); c.show_text("DO THIS TODAY")
        c.set_source_rgb(.12, .12, .16); c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); c.set_font_size(14)
        for k, ln in enumerate(lines):
            c.move_to(60, y + 46 + 19 * k); c.show_text(ln)
    c.set_source_rgb(.45, .45, .5); c.set_font_size(10)
    c.move_to(40, 800); c.show_text(f"Free from RARK Shorts. Comment {kw} on a video to get more guides like this.")
    c.move_to(40, 814); c.show_text("Share it with someone who needs it.")
    s.finish()


def plan(topic, lang="en"):
    """Returns None, or {"keyword", "beat", "note", "pdf", "url"} and writes the guide PDF."""
    force = os.environ.get("RARK_CTA", "")
    if force == "0":
        return None
    tid = _id(topic)
    wanted = bool(topic.get("cta")) or force == "1" or random.Random(tid + "-cta").random() < float(os.environ.get("RARK_CTA_RATE", "0.25"))
    if not wanted:
        return None
    kind = KINDS.get(topic.get("category"), DEFAULT)
    kw = re.sub(r"[^A-Za-z0-9]", "", str((topic.get("cta") or {}).get("keyword") or kind[0])) or kind[0]
    try:
        os.makedirs(GUIDES, exist_ok=True)
        pdf = os.path.join(GUIDES, tid + ".pdf")
        build_pdf(topic, kw, kind, pdf)
        idx = os.path.join(GUIDES, "index.json")
        d = json.load(open(idx, encoding="utf-8")) if os.path.exists(idx) else {}
        url = f"https://github.com/{REPO}/blob/main/topics/guides/{tid}.pdf"
        d[tid] = {"keyword": kw, "title": topic.get("title", ""), "url": url}
        json.dump(d, open(idx, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as e:  # never block the daily run
        print("guide failed, no call to action this time:", type(e).__name__, str(e)[:200])
        return None
    say = SAY.get(lang, SAY["en"]).format(k=kw)
    return {"keyword": kw, "pdf": pdf, "url": url,
            "beat": {"say": say, "headline": "COMMENT " + kw.upper(), "visual": {"type": "bulb"},
                     "story": {"shot": "card", "mood": "happy"}},
            "note": f"\n\nFree guide: comment {kw} and I will send it to you. Or open it here: {url}"}


if __name__ == "__main__":  # python scripts/lead_magnet.py topics/<file>.json  -> forces a guide for a quick look
    import sys
    os.environ["RARK_CTA"] = "1"
    t = json.load(open(sys.argv[1], encoding="utf-8"))
    r = plan(t)
    print(json.dumps({k: v for k, v in (r or {}).items()}, ensure_ascii=False, indent=2))
