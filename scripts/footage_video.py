#!/usr/bin/env python3
"""footage_video.py <topic.json> <project>  ->  <project>/video.mp4

Builds the picture of a Short from real free stock video (Pexels): one clip per beat, cut to the voice timing in
<project>/timing.json, with a headline card, big word-by-word captions that always wrap inside the frame, a RARK tag and a
progress bar. Needs PEXELS_API_KEY. Exits with status 3 and writes nothing when footage can't be fetched, so make_video.py
can fall back to the 3D scenes.
"""
import json, os, subprocess, sys, urllib.parse, urllib.request

ACCENT = "&H00C8F27C&"  # #7CF2C8 as ASS colour (BGR)
FONT = os.environ.get("RARK_FONT", "Noto Sans")
FALLBACK = {"door": "front door of a house", "padlock": "padlock lock security", "bulb": "glowing light bulb",
            "sign": "neon sign at night", "phone": "person using smartphone"}
GENERIC = "abstract technology dark background"


def log(*a):
    print("footage:", *a, flush=True)


def ff(args, cwd=None):
    r = subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", *args], capture_output=True, text=True, cwd=cwd)
    if r.returncode:
        raise RuntimeError(r.stderr[-600:])


def beat_query(b):
    f = b.get("footage")
    if isinstance(f, dict):
        f = f.get("query")
    if f:
        return str(f)
    return FALLBACK.get((b.get("visual") or {}).get("type"), "person using smartphone")


def search(query, key, used):
    url = "https://api.pexels.com/videos/search?" + urllib.parse.urlencode(
        {"query": query, "orientation": "portrait", "size": "medium", "per_page": 15})
    req = urllib.request.Request(url, headers={"Authorization": key, "User-Agent": "rark-shorts/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    for v in data.get("videos", []):
        if v["id"] in used or v.get("duration", 0) < 4:
            continue
        files = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4"
                 and (f.get("height") or 0) >= 1280 and (f.get("height") or 0) > (f.get("width") or 0)]
        if not files:
            continue
        files.sort(key=lambda f: abs(f["height"] - 1920))
        return v["id"], files[0]["link"]
    return None


def download(link, path):
    req = urllib.request.Request(link, headers={"User-Agent": "rark-shorts/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(path, "wb") as o:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            o.write(chunk)


def fetch_clip(beat, key, used, path):
    q = beat_query(beat)
    for query in (q, FALLBACK.get((beat.get("visual") or {}).get("type"), GENERIC), GENERIC):
        try:
            hit = search(query, key, used)
        except Exception as e:  # network or API problem for this query
            log("search failed for", repr(query), type(e).__name__)
            continue
        if hit:
            try:
                download(hit[1], path)
            except Exception as e:
                log("download failed", type(e).__name__)
                continue
            used.add(hit[0])
            log("beat clip:", query, "->", hit[0])
            return True
    return False


def segment(src, dur, out):
    if src:
        vf = ("scale=1166:2074:force_original_aspect_ratio=increase,"
              "crop=1080:1920:x='(iw-ow)/2+(iw-ow)/2*sin(t*0.5)':y='(ih-oh)/2',fps=30,"
              "eq=contrast=1.06:saturation=1.1:brightness=-0.03,format=yuv420p")
        args = ["-stream_loop", "-1", "-i", src, "-t", f"{dur:.3f}", "-an", "-vf", vf]
    else:
        args = ["-f", "lavfi", "-i", f"color=c=0x0b1220:s=1080x1920:r=30:d={dur:.3f}", "-an", "-pix_fmt", "yuv420p"]
    ff([*args, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", out])


def ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def esc(s):
    return str(s).replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ").strip()


def chunk_text(words, cur):
    parts = []
    for j, w in enumerate(words):
        t = esc(w["w"])
        if j == cur:
            parts.append("{\\c" + ACCENT + "\\fscx110\\fscy110}" + t + "{\\r}")
        elif w.get("hot"):
            parts.append("{\\c" + ACCENT + "}" + t + "{\\r}")
        else:
            parts.append(t)
    return " ".join(parts)


def build_ass(topic, timing):
    D = timing["duration"]
    head = [
        "[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 0", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Cap,{FONT},68,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,7,3,2,90,90,560,1",
        f"Style: Head,{FONT},96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,10,4,8,80,80,360,1",
        f"Style: Top,{FONT},50,&H00201A12,&H00201A12,&H00C8F27C,&H00C8F27C,-1,0,0,0,100,100,2,0,3,18,0,8,80,80,150,1",
        f"Style: Tag,{FONT},38,&H00C8F27C,&H00C8F27C,&H00000000,&H00000000,-1,0,0,0,100,100,3,0,1,4,0,7,60,60,60,1",
        f"Style: Src,{FONT},36,&H00E0E0E0,&H00E0E0E0,&H00000000,&H96000000,0,0,0,0,100,100,0,0,1,4,0,2,90,90,420,1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    ev = []
    label = esc(topic.get("label", "")).upper()
    if label:
        ev.append(f"Dialogue: 1,{ts(0)},{ts(D)},Top,,0,0,0,,{label}")
    ev.append(f"Dialogue: 1,{ts(0)},{ts(D)},Tag,,0,0,0,,RARK  |  TECH TIPS")
    beats = topic.get("beats", [])
    for i, b in enumerate(timing.get("beats", [])):
        h = esc((beats[i].get("headline") if i < len(beats) else "") or "").upper()
        if h:
            s = b["start"] + 0.12
            e = min(b["end"], s + 3.4)
            ev.append(f"Dialogue: 2,{ts(s)},{ts(e)},Head,,0,0,0,,{{\\fad(140,120)\\fscx82\\fscy82\\t(0,220,\\fscx100\\fscy100)}}{h}")
    for c in timing.get("chunks", []):
        ws = c["words"]
        for j, w in enumerate(ws):
            s = c["s"] if j == 0 else w["s"]
            e = ws[j + 1]["s"] if j + 1 < len(ws) else c["e"]
            if e - s < 0.05:
                continue
            ev.append(f"Dialogue: 3,{ts(s)},{ts(e)},Cap,,0,0,0,,{chunk_text(ws, j)}")
    src = esc(topic.get("source", ""))
    if src:
        ev.append(f"Dialogue: 1,{ts(max(0, D - 3.6))},{ts(D)},Src,,0,0,0,,Source: {src}")
    return "\n".join(head + ev) + "\n"


def main(topic_path, project):
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not key:
        log("PEXELS_API_KEY not set")
        return 3
    topic = json.load(open(topic_path, encoding="utf-8"))
    timing = json.load(open(os.path.join(project, "timing.json"), encoding="utf-8"))
    D = timing["duration"]
    tb = timing["beats"]
    segdir = os.path.join(project, "seg")
    os.makedirs(segdir, exist_ok=True)
    used, got = set(), 0
    lines = []
    for i, b in enumerate(tb):
        start = 0.0 if i == 0 else b["start"]
        end = tb[i + 1]["start"] if i + 1 < len(tb) else D
        dur = max(0.6, end - start)
        clip = os.path.join(segdir, f"clip_{i}.mp4")
        src = clip if fetch_clip(topic["beats"][i], key, used, clip) else None
        got += bool(src)
        out = os.path.join(segdir, f"seg_{i}.mp4")
        segment(src, dur, out)
        lines.append(f"file 'seg/seg_{i}.mp4'")
    if got < max(2, len(tb) // 2):
        log("too few clips found:", got)
        return 3
    open(os.path.join(project, "concat.txt"), "w").write("\n".join(lines) + "\n")
    open(os.path.join(project, "sub.ass"), "w", encoding="utf-8").write(build_ass(topic, timing))
    ff(["-f", "concat", "-safe", "0", "-i", "concat.txt", "-f", "lavfi", "-i", f"color=c=0x7CF2C8:s=1080x12:r=30:d={D:.3f}",
        "-filter_complex",
        "[0:v]drawbox=x=0:y=ih*0.5:w=iw:h=ih*0.5:color=black@0.30:t=fill,drawbox=x=0:y=0:w=iw:h=ih*0.2:color=black@0.30:t=fill,"
        "vignette=angle=PI/5,subtitles=sub.ass[a];"
        f"[a][1:v]overlay=x='-w+w*t/{D:.3f}':y=H-12:shortest=1,format=yuv420p[v]",
        "-map", "[v]", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-movflags", "+faststart", "video.mp4"], cwd=project)
    log("video.mp4 written", f"{D:.1f}s", f"{got} clips")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    try:
        sys.exit(main(sys.argv[1], sys.argv[2]))
    except Exception as e:
        log("failed:", type(e).__name__, str(e)[:500])
        sys.exit(3)
