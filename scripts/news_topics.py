#!/usr/bin/env python3
"""news_topics.py  ->  topics/0-news-<date>-<slug>.json

Reads fresh tech-news headlines from public RSS feeds, asks Claude to turn the single most useful item for everyday phone
and computer users into a 6-beat Short, and saves it as a topic that pick_topic.py serves first. Needs ANTHROPIC_API_KEY.
Exits 0 without doing anything when there is no key, nothing new, or a news topic is already waiting, so the daily run is
never blocked by this step.
"""
import datetime, email.utils, glob, json, os, re, sys, urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.environ.get("RARK_NEWS_MODEL", "claude-sonnet-5-5")
FEEDS = [
    ("The Verge", "https://www.theverge.com/rss/index.xml"),
    ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/technology-lab"),
    ("TechCrunch", "https://techcrunch.com/feed/"),
    ("Wired", "https://www.wired.com/feed/rss"),
    ("BleepingComputer", "https://www.bleepingcomputer.com/feed/"),
    ("The Hacker News", "https://feeds.feedburner.com/TheHackersNews"),
    ("9to5Google", "https://9to5google.com/feed/"),
    ("9to5Mac", "https://9to5mac.com/feed/"),
]
USED = os.path.join(ROOT, "state", "news_used.json")
SYSTEM = """You write scripts for RARK, a YouTube Shorts channel of useful, current tech news for everyday people worldwide, in plain simple English.
You are given recent news items. Prefer an item about artificial intelligence that ordinary people can use or must watch out for (a new AI feature,
an AI scam, a safe-use warning, a free tool). Only if there is none, pick the ONE item that matters most to ordinary phone and computer users (security warnings,
new features people can use, important changes, scams). Avoid gossip, funding rounds, deals, stock news and anything political.
Return ONLY one JSON object, no prose and no code fences:
{
"id": "kebab-case-slug",
"title": "2-4 word working name",
"label": "on-screen hook, max 6 words, ALL CAPS",
"item": <the number of the news item you used>,
"beats": [ {"say": "...", "headline": "2-4 words, ALL CAPS, or empty", "footage": "2-4 word search for stock video of a real scene, no text, no logos, no brand names"} ],
"youtube": {"title": "under 60 characters, one emoji at the end", "description": "1-2 plain sentences", "tags": ["3 to 5 tags"]}
}
Rules:
- Exactly 6 beats; the six "say" lines total 80 to 95 words. Beat 1 is the hook: 14 words or fewer, a claim or question a stranger understands.
- Use ONLY facts stated in the chosen item. Never invent numbers, dates, versions or names. If something is unconfirmed, say reports say. When unsure, speak generally.
- Tell people what it means for them and the one simple thing to do. The last beat tells them to do that thing today and send the video to someone.
- Calm tone, never frightening, suitable for all ages. No medical, legal, financial or political advice.
- The "footage" of each beat should show a different, realistic scene (hands using a phone, a laptop on a desk, a city street at night, a padlock, a router, a smart home device). Never ask for a recognisable person or celebrity.
"""


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (rark-shorts news reader)"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read()


def strip(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()


def parse_date(s):
    try:
        d = email.utils.parsedate_to_datetime(s)
    except Exception:
        try:
            d = datetime.datetime.fromisoformat((s or "").replace("Z", "+00:00"))
        except Exception:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=datetime.timezone.utc)
    return d


def items_from(name, xml):
    root = ET.fromstring(xml)
    out = []
    for it in list(root.iter("item")) + [e for e in root.iter() if e.tag.endswith("}entry")]:
        def f(*tags):
            for t in tags:
                for ch in it:
                    if ch.tag == t or ch.tag.endswith("}" + t):
                        return ch
            return None
        title = f("title")
        link = f("link")
        href = (link.get("href") if link is not None and link.get("href") else (link.text if link is not None else "")) or ""
        desc = f("description", "summary", "content")
        date = f("pubDate", "published", "updated")
        out.append({"source": name, "title": strip(title.text if title is not None else ""), "link": href.strip(),
                    "text": strip(desc.text if desc is not None else "")[:420], "date": parse_date(date.text if date is not None else "")})
    return out


def collect():
    now = datetime.datetime.now(datetime.timezone.utc)
    allitems = []
    for name, url in FEEDS:
        try:
            for x in items_from(name, get(url))[:12]:
                if x["title"] and x["link"] and (x["date"] is None or (now - x["date"]).days <= 3):
                    allitems.append(x)
        except Exception as e:
            print("feed skipped:", name, type(e).__name__)
    return allitems


def validate(t, existing):
    errs = []
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(t.get("id", ""))):
        errs.append("bad id")
    beats = t.get("beats", [])
    if len(beats) != 6:
        errs.append("need exactly 6 beats")
        return errs
    words = sum(len(str(b.get("say", "")).split()) for b in beats)
    if not 78 <= words <= 98:
        errs.append(f"{words} words")
    if len(str(beats[0].get("say", "")).split()) > 15:
        errs.append("hook too long")
    for b in beats:
        if not b.get("footage") or len(str(b.get("headline", "")).split()) > 5:
            errs.append("bad beat")
            break
    yt = t.get("youtube", {})
    if not yt.get("title") or len(yt["title"]) > 70 or not yt.get("description"):
        errs.append("bad youtube fields")
    if not t.get("label") or len(t["label"].split()) > 7:
        errs.append("bad label")
    return errs


def main():
    if glob.glob(os.path.join(ROOT, "topics", "0-news-*.json")) and not set(
            os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "topics", "0-news-*.json"))) <= set(
            json.load(open(os.path.join(ROOT, "state", "published.json")))):
        print("a news topic is already waiting; nothing to do."); return
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY is not set; skipping fresh news topics."); return
    used = set(json.load(open(USED))) if os.path.exists(USED) else set()
    items = [x for x in collect() if x["link"] not in used]
    items.sort(key=lambda x: x["date"] or datetime.datetime.min.replace(tzinfo=datetime.timezone.utc), reverse=True)
    items = items[:40]
    if len(items) < 3:
        print("not enough fresh news items; skipping."); return
    listing = "\n".join(f"[{i}] ({x['source']}) {x['title']} - {x['text']}" for i, x in enumerate(items))
    import anthropic
    msg = anthropic.Anthropic().messages.create(model=MODEL, max_tokens=4000, system=SYSTEM,
                                                messages=[{"role": "user", "content": "News items:\n" + listing}])
    text = "".join(b.text for b in msg.content if b.type == "text").strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    try:
        t = json.loads(text)
        item = items[int(t["item"])]
    except Exception as e:
        print("could not use the model answer:", type(e).__name__); return
    errs = validate(t, set())
    if errs:
        print("rejected:", errs); return
    today = datetime.date.today().strftime("%Y%m%d")
    tid = f"0-news-{today}-" + re.sub(r"^0-news-\d+-", "", t["id"])[:40].strip("-")
    for b in t["beats"]:
        b["headline"] = str(b.get("headline", "")).strip()
        b["visual"] = {"type": "phone", "title": b["headline"] or t["title"]}
    t["id"] = tid
    t["category"] = "ai"
    t["source"] = item["source"]
    t["youtube"]["description"] = (t["youtube"]["description"].strip() + f"\n\nSource: {item['source']} - {item['link']}"
                                   "\nMade with AI tools. Illustrated by RARK.\n#Shorts #TechNews #RARK")
    json.dump(t, open(os.path.join(ROOT, "topics", tid + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.makedirs(os.path.dirname(USED), exist_ok=True)
    json.dump(sorted(used | {item["link"]}), open(USED, "w"), indent=1)
    print("wrote", tid, "from", item["source"], "-", item["title"])


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # never block the daily run
        print("news step failed:", type(e).__name__, str(e)[:300])
