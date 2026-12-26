#!/usr/bin/env python3
"""make_video.py <topic.json> <outdir>   -> <outdir>/final.mp4 and <outdir>/upload.json

Builds one 30-40 s, 1080x1920 tech Short from a topic file, using the free local pipeline
(Three.js scenes in headless Chrome, edge-tts voice, ffmpeg). No LLM is needed at run time.
"""
import json, os, re, subprocess, sys

import lead_magnet, localize

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SK = os.path.join(ROOT, "skills")
ENV = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
VOICE = os.environ.get("RARK_VOICE", "en-US-GuyNeural")
ELEVEN_VOICE = os.environ.get("ELEVENLABS_VOICE_ID", "").strip()
USE_GOOGLE = bool(os.environ.get("GOOGLE_TTS_API_KEY", "").strip())
GOOGLE_VOICE = os.environ.get("GOOGLE_TTS_VOICE", "").strip() or "en-US-Neural2-D"
USE_ELEVEN = bool(ELEVEN_VOICE and os.environ.get("ELEVENLABS_API_KEY")) and not USE_GOOGLE
ELEVEN_MODEL = os.environ.get("RARK_ELEVEN_MODEL", "eleven_multilingual_v2")

def voice_args(lang="en"):
    if lang != "en":
        if USE_GOOGLE:
            return ["--engine", "google", "--voice", localize.GOOGLE[lang]]
        return ["--voice", localize.EDGE[lang]]
    if USE_GOOGLE:
        return ["--engine", "google", "--voice", GOOGLE_VOICE]
    if USE_ELEVEN:
        return ["--engine", "elevenlabs", "--voice", ELEVEN_VOICE, "--model", ELEVEN_MODEL]
    return ["--voice", VOICE]


def run(args, **kw):
    print("+", " ".join(str(a) for a in args), flush=True)
    r = subprocess.run([str(a) for a in args], env=ENV, **kw)
    if r.returncode:
        sys.exit(f"command failed ({r.returncode}): {args[:3]}")
    return r


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def main(topic_path, out):
    t = json.load(open(topic_path, encoding="utf-8"))
    os.makedirs(out, exist_ok=True)
    t, lang = localize.localize(t, localize.choose_language())
    cta = lead_magnet.plan(t, lang)  # now and then the video ends with "comment KEYWORD for the free guide"
    if cta:
        t["beats"].append(cta["beat"])
        print("call to action:", cta["keyword"], flush=True)
    if lang != "en" or cta:
        topic_path = os.path.join(out, "topic.json")
        json.dump(t, open(topic_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("language:", lang, flush=True)
    beats = [{"id": f"b{i+1}", "say": b["say"], "scene": b["visual"].get("type", "phone")} for i, b in enumerate(t["beats"])]
    script = {"title": t["title"], "language": lang, "label": t["label"], "lead": "template", "style": {"accent": "#7CF2C8"},
              "beats": beats, "sfx": t.get("sfx", []), "sources": t.get("sources", [])}
    json.dump(script, open(os.path.join(out, "script.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    specs = [b["visual"] for b in t["beats"]]
    tpl = open(os.path.join(ROOT, "scripts", "scenes_template.js"), encoding="utf-8").read()
    open(os.path.join(out, "scenes.js"), "w", encoding="utf-8").write("const SPECS = " + json.dumps(specs, ensure_ascii=False) + ";\n" + tpl)

    run([sys.executable, os.path.join(SK, "viral-animate", "timing.py"), out])
    rate, gap, n = (0 if (USE_ELEVEN or USE_GOOGLE or lang != "en") else -12), 0.12, len(beats)
    print("voice engine:", "google" if USE_GOOGLE else ("elevenlabs" if USE_ELEVEN else "edge"), flush=True)
    for attempt in range(8):
        run([sys.executable, os.path.join(SK, "viral-voice", "voice.py"), out, *voice_args(lang), f"--rate={rate:+d}%", f"--gap={gap:.2f}"],
            stdin=subprocess.DEVNULL)
        d = duration(os.path.join(out, "voice.wav"))
        print(f"voice length {d:.1f}s at rate {rate:+d}%, gap {gap:.2f}s", flush=True)
        if 31 <= d <= 39:
            break
        if d > 39:   # too long: speak faster
            rate = min(25, rate + max(3, round((d - 35) / 35 * 100)))
        else:        # too short: add pauses between beats (speaking slower sounds unnatural)
            gap = min(2.6, gap + (34 - d) / max(1, n - 1))
            rate = max(-20, rate - 6)
    else:
        sys.exit(f"could not fit the voice into 31-39 s (last {d:.1f}s). Edit the script.")

    # The picture: illustrated story scenes by default. RARK_STYLE=footage brings back the stock-footage look.
    style = os.environ.get("RARK_STYLE") or t.get("style") or {"ai": "screen", "aiinfo": "screen", "story": "tale"}.get(t.get("category"), "story")
    script_name = {"footage": "footage_video.py", "presenter": "presenter_video.py", "screen": "screen_video.py", "tale": "tale_video.py"}.get(style, "story_video.py")
    if script_name in ("screen_video.py", "tale_video.py"):  # AI tips look like a screen recording, stories like cartoons; fall back to the storybook picture if it fails
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", script_name), os.path.abspath(topic_path), out], env=ENV, stdin=subprocess.DEVNULL)
        if r.returncode:
            print(script_name, "failed, using the storybook picture", flush=True)
            script_name = "story_video.py"
    if script_name not in ("screen_video.py", "tale_video.py"):
        run([sys.executable, os.path.join(ROOT, "scripts", script_name), os.path.abspath(topic_path), out], stdin=subprocess.DEVNULL)
    run([sys.executable, os.path.join(SK, "viral-voice", "finish.py"), out, "--no-render"], stdin=subprocess.DEVNULL)
    final = os.path.join(out, "final.mp4")
    d = duration(final)
    if not 30 <= d <= 40:
        sys.exit(f"final video is {d:.1f}s, outside 30-40 s")
    chk = subprocess.run([sys.executable, os.path.join(SK, "viral-check", "check.py"), final], env=ENV, capture_output=True, text=True)
    print(chk.stdout[-1800:])
    if re.search(r"^FAIL", chk.stdout, re.M):
        sys.exit("viral-check reported a FAIL")
    thumb = os.path.join(out, "thumbnail.jpg")
    run(["ffmpeg", "-y", "-v", "error", "-ss", "1.3", "-i", final, "-frames:v", "1", "-filter_complex",
         "split[a][b];[a]scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,boxblur=25:5[bg];"
         "[b]scale=-2:720[fg];[bg][fg]overlay=(W-w)/2:0", "-q:v", "2", thumb])
    yt = t["youtube"]
    json.dump({"title": yt["title"], "description": yt["description"] + (cta["note"] if cta else ""), "tags": yt.get("tags", []), "categoryId": {"food": "26", "nature": "27", "kids": "27", "history": "27", "geography": "27", "language": "27", "life": "26", "safety": "27", "society": "27", "story": "27", "heritage": "27"}.get(t.get("category"), "28"), "video": final, "thumbnail": thumb, "seconds": round(d, 1)},
              open(os.path.join(out, "upload.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("done", final, f"{d:.1f}s")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
