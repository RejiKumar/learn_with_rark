"""Shuffles Shorts across English, Tamil, and Malayalam, and translates a topic with Claude."""
import json, os, random, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = {"ta": "Tamil", "ml": "Malayalam"}
EDGE = {"ta": "ta-IN-ValluvarNeural", "ml": "ml-IN-MidhunNeural"}
GOOGLE = {"ta": "ta-IN-Wavenet-B", "ml": "ml-IN-Wavenet-B"}


def choose_language():
    """Every block of three videos covers all three languages, in a shuffled order. RARK_LANG forces one."""
    if os.environ.get("RARK_LANG"):
        return os.environ["RARK_LANG"]
    path = os.path.join(ROOT, "state", "published.json")
    n = (len(json.load(open(path))) if os.path.exists(path) else 0) + int(os.environ.get("RARK_LANG_OFFSET", "0") or 0)
    order = ["en", "ta", "ml"]
    random.Random(n // 3).shuffle(order)
    return order[n % 3]


def _texts(topic):
    """The props of a story that show a word (not just a number) on the screen."""
    out = []
    for b in topic.get("beats", []):
        for sc in (b.get("scene") or []):
            for p in (sc.get("props") or []) if isinstance(sc, dict) else []:
                if isinstance(p, dict) and str(p.get("text", "")).strip() and not str(p["text"]).strip().isdigit():
                    out.append(p)
    return out


def localize(topic, lang):
    """Returns (topic, language). Stays English if there is no key or the translation can't be used."""
    if lang not in NAMES or not os.environ.get("ANTHROPIC_API_KEY"):
        return topic, "en"
    try:
        import anthropic
        src = {"beats": [{"say": b["say"], "headline": b.get("headline") or (b.get("visual") or {}).get("title", "")} for b in topic["beats"]],
               "youtube": {"title": topic["youtube"]["title"], "description": topic["youtube"]["description"].split("\n")[0]}}
        refs = _texts(topic)
        if refs:  # words shown on signs, boards and phones in a story
            src["texts"] = [p["text"] for p in refs]
        if topic.get("prompt"):  # the line typed into the AI chat, and the answer shown on screen
            src["prompt"], src["reply"] = topic["prompt"], topic.get("reply") or []
        system = (f"Translate this YouTube Short into natural, everyday spoken {NAMES[lang]}, in {NAMES[lang]} script. "
                  "Keep it short: the six spoken lines must be readable aloud in about 32 seconds, so use 55 to 70 words in total, "
                  "shortening where needed without adding facts. Headlines are 1 to 3 words. Keep product names in English. "
                  "Keep the YouTube title under 70 characters. If there is a \"texts\" list, translate each item into a very short on-screen word or phrase (boards may use | between lines). Return ONLY JSON with the same structure.")
        msg = anthropic.Anthropic().messages.create(model=os.environ.get("RARK_TRANSLATE_MODEL", "claude-sonnet-5-5"), max_tokens=4000,
                                                    system=system, messages=[{"role": "user", "content": json.dumps(src, ensure_ascii=False)}])
        text = "".join(b.text for b in msg.content if b.type == "text").strip()
        new = json.loads(re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip())
        assert len(new["beats"]) == len(topic["beats"])
        out = json.loads(json.dumps(topic))
        out["language"] = lang
        for b, n in zip(out["beats"], new["beats"]):
            b["say_en"], b["say"], b["headline"] = b["say"], str(n["say"]), str(n["headline"])
        new_refs = _texts(out)
        if new_refs and isinstance(new.get("texts"), list) and len(new["texts"]) == len(new_refs):
            for p, tx in zip(new_refs, new["texts"]):
                p["text"] = str(tx)[:40]
        if topic.get("prompt") and new.get("prompt"):
            out["prompt"], out["reply"] = str(new["prompt"]), [str(x) for x in (new.get("reply") or topic.get("reply") or [])]
        out["youtube"]["title"] = str(new["youtube"]["title"])[:90]
        out["youtube"]["description"] = str(new["youtube"]["description"]) + "\n\n" + topic["youtube"]["description"]
        return out, lang
    except Exception as e:  # never block the daily run
        print("translation failed, staying in English:", type(e).__name__, str(e)[:200])
        return topic, "en"
