#!/usr/bin/env python3
"""generate_topics.py [--min 6] [--count 6]

Keeps the topic bank stocked so the bot never runs dry. If fewer than --min unpublished topics are
left, asks Claude for --count new tech tips and writes them to topics/<id>.json after validating them.
Needs ANTHROPIC_API_KEY (a GitHub Actions secret). Exits 0 without doing anything when the bank is full
or no key is set, so the daily run is never blocked by this step.
"""
import argparse, glob, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.environ.get("RARK_TOPIC_MODEL", "claude-opus-5-5")
VISUALS = {"door", "padlock", "bulb", "sign", "phone"}

SYSTEM = """You write scripts for the YouTube Shorts channel RARK: short, useful tech tips for curious people worldwide, in plain simple English.
Return ONLY a JSON array of topic objects, no prose and no code fences. Each object:
{
 "id": "kebab-case-slug",
 "title": "2-4 word working name",
 "label": "on-screen hook, max 6 words, ALL CAPS",
 "beats": [ {"say": "...", "visual": {...}} ],   // exactly 6 beats
 "youtube": {"title": "under 60 characters, one emoji at the end", "description": "1-2 plain sentences", "tags": ["3 to 5 tags"]}
}
Rules for the script:
- The 6 "say" lines total 80 to 95 words. Beat 1 is the hook: 14 words or fewer, a claim or question a stranger understands.
- Practical advice only: security habits, phone settings, safe AI use, how common tech works. No hype words, no 'hack', no 'secret'.
- NO numbers, statistics, prices or named studies, and no claims about a specific company's product features that could be wrong or change. Say what is generally true.
- No medical, legal, financial or political claims. Nothing frightening. Suitable for all ages.
- The last beat tells the viewer to do one small thing today and to send the video to someone.
- Each "visual" is an object drawn in 3D, never a person or animal. Allowed forms:
  {"type":"door"}  {"type":"padlock"}  {"type":"bulb"}
  {"type":"sign","text":"2-4 words","color":"#7CF2C8"}
  {"type":"phone","title":"short title","lines":["short text"],"badge":"WORD","badgeAt":2.4}   (lines and badge are optional)
  {"type":"phone","title":"Security","mode":"toggle","subtitle":"short setting name","at":3.4}   (toggle slides to ON at 'at' seconds)
  {"type":"phone","title":"Your code","mode":"code"}
- Vary the visuals across the 6 beats; open beat 1 with a door, bulb, sign or phone.
"""

def load_ids():
    ids, titles = [], []
    for p in glob.glob(os.path.join(ROOT, "topics", "*.json")):
        ids.append(os.path.basename(p)[:-5])
        try: titles.append(json.load(open(p, encoding="utf-8")).get("title", ""))
        except Exception: pass
    return ids, titles

def unpublished():
    st = os.path.join(ROOT, "state", "published.json")
    done = set(json.load(open(st))) if os.path.exists(st) else set()
    return [i for i in load_ids()[0] if i not in done]

def validate(t, existing):
    errs = []
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(t.get("id", ""))): errs.append("bad id")
    if t.get("id") in existing: errs.append("duplicate id")
    beats = t.get("beats", [])
    if len(beats) != 6: errs.append("need exactly 6 beats")
    words = sum(len(str(b.get("say", "")).split()) for b in beats)
    if not 76 <= words <= 98: errs.append(f"{words} words")
    if beats and len(str(beats[0].get("say", "")).split()) > 15: errs.append("hook too long")
    for b in beats:
        v = b.get("visual", {})
        if v.get("type") not in VISUALS: errs.append(f"bad visual {v.get('type')}")
        if v.get("type") == "sign" and not v.get("text"): errs.append("sign without text")
    if re.search(r"\d", " ".join(str(b.get("say", "")) for b in beats)): errs.append("digits in script")
    yt = t.get("youtube", {})
    if not yt.get("title") or len(yt["title"]) > 70 or not yt.get("description"): errs.append("bad youtube fields")
    if not t.get("label") or len(t["label"].split()) > 7: errs.append("bad label")
    if t.get("category") == "story" and (len(t.get("cast") or []) < 2 or not all(b.get("scene") for b in beats)): errs.append("story needs a cast and scenes")
    return errs

EVERYDAY = {"aiinfo": "how to use AI tools on a phone: assistants, AI inside everyday apps, tools that edit or create photos, videos, songs and voices, and the simple skills that give good results",
            "heritage": "famous heritage places of India and the world (temples, churches, mosques, shrines, forts, palaces): little-known documented facts about their building, setting, craft and history, told respectfully",
            "story": "tiny cartoon stories with one clear lesson, one story for each of these four themes: (1) safety and awareness, a daily habit that protects people; (2) money and scam awareness, an everyday trap and the simple habit that avoids it; (3) life lessons and values, such as honesty, kindness, patience or keeping a promise; (4) technology and AI in daily life, where one smart habit solves a problem",
            "ai": "practical, useful artificial intelligence for ordinary people: one real problem solved with one short instruction typed into an AI chatbot or AI photo tool",
            "food": "food and cooking: kitchen habits, storing ingredients, simple cooking ideas. No health or diet claims",
            "nature": "nature: how plants, animals, weather and the seasons work",
            "science": "everyday science: why ordinary things happen",
            "kids": "ideas for parents and families: learning games, curiosity, good habits. Speak to the adult, not the child",
            "space": "space and astronomy: planets, the moon, stars and the sky",
            "history": "history of everyday things and inventions. Settled facts only, no wars, politics or religion",
            "geography": "geography: rivers, mountains, oceans, maps and climates. No disputed borders",
            "language": "English words and everyday expressions: meanings, common mistakes, where words come from",
            "life": "life skills: organising, learning, communication and good manners",
            "safety": "staying safe in the real world: common scams and how to spot them, phone and account safety, privacy, spotting fake news, safe habits for families. Describe the trick and the simple protective step, calmly",
            "society": "balanced explainers of widely debated everyday social questions, such as phones in schools, remote work, artificial intelligence and jobs, social media and teenagers, online privacy. Present each side fairly in plain words and never pick a side. Beat 2 gives one side, beat 3 gives the other, beat 4 says what both care about, beat 5 gives a practical middle path. No political parties, politicians, elections, religion, wars or any hot-button identity issue"}
EVERYDAY_SYSTEM = """You write scripts for the YouTube Shorts channel RARK: short, useful, friendly videos for adults and families, in plain simple English.
Return ONLY a JSON array of topic objects, no prose and no code fences. Each object:
{"id": "kebab-case-slug", "title": "2-4 word working name", "label": "on-screen hook, max 6 words, ALL CAPS",
 "beats": [ {"say": "...", "headline": "2-4 words, ALL CAPS"} ],
 "youtube": {"title": "under 60 characters, one emoji at the end", "description": "1-2 plain sentences", "tags": ["3 to 5 tags"]}}
Rules: exactly 6 beats; the six "say" lines total 80 to 95 words; beat 1 is a hook of 14 words or fewer; the last beat asks the viewer
to try one small thing and to share the video. Only well-established facts. No numbers, statistics or brand names. No medical,
legal, financial or political claims. Nothing frightening or risky to copy at home."""

AI_SYSTEM = """You write scripts for the YouTube Shorts channel RARK: short, genuinely useful AI tips for everyday people, in plain simple English.
Return ONLY a JSON array of topic objects, no prose and no code fences. Each object:
{"id": "kebab-case-slug", "title": "2-4 word working name", "label": "on-screen hook, max 6 words, ALL CAPS",
 "beats": [ {"say": "...", "headline": "2-4 words, ALL CAPS"} ],
 "prompt": "the exact line to type into the AI tool, one or two short sentences, plain words",
 "reply": ["two short lines showing what a good answer looks like"],
 "youtube": {"title": "under 60 characters, one emoji at the end", "description": "1-2 plain sentences", "tags": ["3 to 5 tags"]}}
Each topic solves ONE real everyday problem with ONE short line the viewer can type into any AI chatbot or AI photo tool, for example
keeping a face unchanged when editing a photo, turning a long message into three lines, writing a polite complaint, learning a new
word every day, planning a week of meals, checking whether a picture is AI-made, or keeping private details out of a chat.
Rules: exactly 6 beats; the six "say" lines total 80 to 95 words; beat 1 is a hook of 14 words or fewer that names the problem;
beat 2 or 3 says the line to type, and the same line goes into "prompt"; the last beat asks the viewer to try it today and to share the video.
Never name a company or product, say "an AI chatbot" or "an AI photo tool". No numbers or statistics. Only claims that are
generally true; say that AI can make mistakes and the answer should be checked. Never tell people to share passwords, bank
details or private photos with an AI. No medical, legal, financial or political advice. Nothing frightening. Suitable for all ages."""

SETS_OK = ["street", "bus_in", "home", "office", "shop", "market", "class", "park", "road", "night"]
PROPS_OK = ["bus", "car", "auto", "thermometer", "sun", "cloud", "rain", "moon", "calendar", "clock", "tick", "cross", "heart", "alert", "question", "zzz",
            "bag", "cup", "board", "sign", "phone", "money", "lock", "key", "bell", "gift", "fire", "house", "bulb"]
MOODS_OK = ["happy", "laugh", "sad", "shock", "worry", "angry", "calm", "sleep"]
POSES_OK = ["stand", "walk", "wave", "sleep", "scared"]
KINDS_OK = ["man", "woman", "boy", "girl", "elder", "granny"]


def _num(v, lo, hi, default):
    try:
        return max(lo, min(hi, float(v)))
    except (TypeError, ValueError):
        return default


def clean_story(t):
    """Keeps only what the picture script understands, so one odd word from the model never breaks a video."""
    cast = [m for m in (t.get("cast") or []) if isinstance(m, dict)][:4]
    for m in cast:
        m["name"] = str(m.get("name", ""))[:20]
        m["kind"] = m.get("kind") if m.get("kind") in KINDS_OK else "man"
    t["cast"] = cast
    for b in t.get("beats", []):
        sc = b.get("scene")
        sc = [sc] if isinstance(sc, dict) else [x for x in (sc or []) if isinstance(x, dict)]
        out = []
        for s in sc[:2]:
            o = {"set": s.get("set") if s.get("set") in SETS_OK else "street", "time": s.get("time") if s.get("time") in ("day", "noon", "evening", "night") else "day"}
            o["chars"] = [{"who": int(_num(ch.get("who"), 0, max(0, len(cast) - 1), 0)), "mood": ch.get("mood") if ch.get("mood") in MOODS_OK else "calm",
                           "pose": ch.get("pose") if ch.get("pose") in POSES_OK else "stand", "at": _num(ch.get("at"), -1, 1, 0)}
                          for ch in (s.get("chars") or [])[:3] if isinstance(ch, dict)]
            for k, ch in enumerate(o["chars"]):
                if "at" not in (s.get("chars") or [])[k]:
                    del ch["at"]
            o["props"] = [{"t": p["t"], "x": _num(p.get("x"), -1, 1, 0), "text": str(p.get("text", ""))[:28]} for p in (s.get("props") or [])[:3]
                          if isinstance(p, dict) and p.get("t") in PROPS_OK]
            o["badge"] = s.get("badge") if s.get("badge") in ("tick", "cross", "heart", "alert", "question", "bulb") else "none"
            out.append(o)
        b["scene"] = out
    return t


STORY_SYSTEM = """You write scripts for the YouTube Shorts channel RARK: tiny cartoon stories with one clear lesson, for ordinary families, in plain simple English.
Return ONLY a JSON array of topic objects, no prose and no code fences. Each object:
{"id": "kebab-case-slug", "title": "2-4 word working name", "label": "on-screen hook, max 6 words, ALL CAPS",
 "cast": [ {"name": "first name", "kind": "man|woman|boy|girl|elder|granny"} ],
 "beats": [ {"say": "...", "headline": "1-3 words, ALL CAPS", "scene": [ {"set": "...", "time": "day|noon|evening|night", "chars": [ {"who": 0, "mood": "...", "pose": "..."} ], "props": [ {"t": "...", "x": 0, "text": "..."} ], "badge": "none"} ]} ],
 "youtube": {"title": "under 60 characters, one emoji at the end", "description": "1-2 plain sentences", "tags": ["3 to 5 tags"]}}
Each topic is a little story about ordinary made-up people (2 to 4 characters in "cast", "who" is the index into it): one person, one situation, one turn, one lesson.
Rules: exactly 6 beats; the six "say" lines total 80 to 95 words; beat 1 is a hook of 14 words or fewer that puts a person in a situation; beats 2 to 4 are the
problem and the turning point; beat 5 is how it ends; beat 6 gives the lesson in one plain sentence and asks the viewer to share the video.
The "headline" of beat 6 is the habit itself, shown big on screen at the end: a short command of 2 to 5 words that makes sense on its own, in ALL CAPS (for example TURN POT HANDLES IN, NEVER SHARE YOUR BANK CODE). Other beats keep 1 to 3 words.
Write spoken, warm, simple sentences. Spell out numbers in words in "say" (no digits). No brand names, no real people, no statistics, nothing graphic or frightening,
no one is badly hurt, suitable for all ages. Never blame or mock a group of people. The lesson must be good advice that is true.
Pictures: every beat has 1 or 2 scenes shown one after the other, so the story is told with pictures too. Use only these words.
 set: street, bus_in, home, office, shop, market, class, park, road, night
 mood: happy, laugh, sad, shock, worry, angry, calm, sleep      pose: stand, walk, wave, sleep, scared
 props "t": bus, car, auto, thermometer, sun, cloud, rain, moon, calendar, clock, tick, cross, heart, alert, question, zzz, bag, cup, board, sign, phone, money, lock, key, bell, gift, fire, house, bulb
 prop "text": calendar and phone show a very short word or number; board shows up to three short lines separated by |; sign shows 2-3 words. "x" is -1 (left) to 1 (right).
 badge: none, tick, cross, heart, alert, question, bulb (an icon popping above the characters).
Use a prop only where it helps the story (a phone for a call, a thermometer for heat, a lock, a calendar with a number of years, money, a heart at the happy end).
Vary the sets and show 1 to 3 characters per scene. Do not copy the plot of any existing film, book, advert or video; invent your own."""


AIINFO_SYSTEM = """You write scripts for the YouTube Shorts channel RARK: short, practical explainers about using AI tools on a phone, for ordinary people, in plain simple English.
Return ONLY a JSON array of topic objects, no prose and no code fences. Each object:
{"id": "kebab-case-slug", "title": "2-4 word working name", "label": "on-screen hook, max 6 words, ALL CAPS",
 "beats": [ {"say": "...", "headline": "2-4 words, ALL CAPS, naming the step or the tool"} ],
 "youtube": {"title": "under 60 characters, one emoji at the end", "description": "1-2 plain sentences", "tags": ["3 to 5 tags"]}}
Each topic answers ONE practical question, for example: how to use an AI assistant on your phone, how AI helps inside the apps you already use, which kinds of AI tools edit
or create photos and videos and the simple skills that give good results, which kinds of AI tools make songs or voices and how to use only your own voice or one you have permission for.
Rules: exactly 6 beats; the six "say" lines total 80 to 95 words; beat 1 is a hook of 14 words or fewer that names the question; beats 2 to 5 give the answer as clear simple steps or
the main kinds of tools; the last beat asks the viewer to try one thing today, says that apps change so they should check the app, and asks them to share the video.
You may name well-known tools (for example Claude, ChatGPT, Gemini, Suno, Kling, CapCut, Canva) when it helps, but only say what each is for. Never state prices, limits, version names, release
dates or that anything is free. No numbers or statistics in the spoken lines. Say that AI can make mistakes. Never tell people to share passwords, bank details or private photos with an AI, and
never to copy a real singer or someone else's voice without permission. No medical, legal, financial or political advice. Nothing frightening. Suitable for all ages."""

HERITAGE_SYSTEM = """You write scripts for the YouTube Shorts channel RARK: short, respectful, factual videos about famous heritage places and the history, craft and architecture behind them, for curious families, in plain simple English.
Return ONLY a JSON array of topic objects, no prose and no code fences. Each object:
{"id": "kebab-case-slug", "title": "2-4 word working name", "label": "on-screen hook, max 6 words, ALL CAPS",
 "beats": [ {"say": "...", "headline": "2-4 words, ALL CAPS"} ],
 "youtube": {"title": "under 60 characters, one emoji at the end", "description": "1-2 plain sentences", "tags": ["3 to 5 tags"]}}
Each topic is about ONE famous place, such as a temple, church, mosque, shrine, fort, palace or monument in India or elsewhere, and shares little-known but well documented facts about its
building, setting, craft, history or the way visitors travel there. Rules: exactly 6 beats; the six "say" lines total 80 to 95 words; beat 1 is a hook of 14 words or fewer that makes people curious;
the last beat asks the viewer to share the video with someone who would like to visit or learn more.
Strict rules: state only facts that the site itself or standard encyclopedias document. Never claim miracles, curses, conspiracies, hidden treasure or "secrets"; say "little-known facts" instead.
Describe beliefs as what devotees or pilgrims believe, never as proven fact. Never compare or rank faiths, never take sides in any dispute, controversy or court case, no politics. Show no deity, prophet or holy
figure: the pictures show only ordinary visitors. Speak with respect to people of every faith. No numbers, dates or statistics in the spoken lines (say "centuries ago", "many").
Do not choose the Kaaba or any place where picturing visitors would be disrespectful. Nothing frightening. Suitable for all ages."""


def stock_everyday(client, per=3, low=2):
    """Keeps at least `low` unpublished topics in every everyday category."""
    for cat, brief in EVERYDAY.items():
        try:
            ready = 0
            for i in unpublished():
                with open(os.path.join(ROOT, "topics", i + ".json"), encoding="utf-8") as f:
                    ready += json.load(f).get("category") == cat
            lo, n = (8, 6) if cat == "ai" else (8, 4) if cat == "story" else (6, 3) if cat in ("aiinfo", "heritage") else (low, per)
            if ready >= lo:
                continue
            ids, titles = load_ids()
            msg = client.messages.create(model=MODEL, max_tokens=16000, system={"ai": AI_SYSTEM, "story": STORY_SYSTEM, "aiinfo": AIINFO_SYSTEM, "heritage": HERITAGE_SYSTEM}.get(cat, EVERYDAY_SYSTEM), messages=[{"role": "user", "content":
                f"Write {n} NEW topics about {brief}. Do not repeat or closely overlap these: " + "; ".join(titles) + "."}])
            text = "".join(b.text for b in msg.content if b.type == "text").strip()
            for t in json.loads(re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()):
                t["category"] = cat
                if cat == "story":
                    t = clean_story(t)
                for b in t.get("beats", []):
                    b["visual"] = {"type": "bulb"}
                errs = validate(t, set(ids))
                if errs:
                    print("rejected", t.get("id"), errs); continue
                with open(os.path.join(ROOT, "topics", t["id"] + ".json"), "w", encoding="utf-8") as f:
                    json.dump(t, f, ensure_ascii=False, indent=1)
                ids.append(t["id"]); print("wrote", cat, t["id"])
        except Exception as e:  # never block the daily run
            print("could not stock", cat, type(e).__name__, str(e)[:200])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--min", type=int, default=6); ap.add_argument("--count", type=int, default=6)
    a = ap.parse_args()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from seed_topics import ensure
    ensure()  # the starter safety and society topics
    from seed_stories import ensure as ensure_stories
    ensure_stories()  # a few hand-written stories so there is always one ready
    if os.environ.get("ANTHROPIC_API_KEY"):
        import anthropic
        stock_everyday(anthropic.Anthropic())
    left = len(unpublished())
    if left >= a.min:
        print(f"{left} unpublished topics left; nothing to generate."); return
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(f"{left} topics left and ANTHROPIC_API_KEY is not set; adding topics from the bank instead.")
        from bank_topics import fill_from_bank
        fill_from_bank(a.count); return
    import anthropic
    ids, titles = load_ids()
    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=MODEL, max_tokens=16000, system=SYSTEM,
        messages=[{"role": "user", "content": f"Write {a.count} NEW topics. Do not repeat or closely overlap any of these existing ones: " + "; ".join(titles) + "."}])
    if msg.stop_reason == "refusal":
        sys.exit("The model declined this request; no topics were written.")
    text = "".join(b.text for b in msg.content if b.type == "text").strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    try:
        items = json.loads(text)
    except json.JSONDecodeError as e:
        sys.exit(f"Could not parse the topics: {e}")
    written, existing = 0, set(ids)
    for t in items:
        errs = validate(t, existing)
        if errs:
            print("rejected", t.get("id"), errs); continue
        json.dump(t, open(os.path.join(ROOT, "topics", t["id"] + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        existing.add(t["id"]); written += 1; print("wrote", t["id"])
    print(f"{written} new topics written, {len(unpublished())} unpublished in total.")
    if left + written == 0:
        sys.exit("No valid topics were produced.")

if __name__ == "__main__":
    main()
