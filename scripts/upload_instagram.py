#!/usr/bin/env python3
"""upload_instagram.py <upload.json>  -> publishes the video as an Instagram Reel.

Secrets (environment): IG_USER_ID (the Instagram professional account's id) and IG_ACCESS_TOKEN.
Optional: IG_GRAPH_VERSION (default v23.0), IG_HOST (default graph.facebook.com; use graph.instagram.com
for a token made with "Instagram API with Instagram Login").
Uses the resumable upload, so the video does not need a public URL.
If the secrets are missing it prints a note and exits 0, so it never blocks the YouTube upload.
"""
import json, os, shutil, subprocess, sys, tempfile, time
import requests

BRANCH = "ig-media"

def _git_auth():
    r = subprocess.run(["git", "config", "--get", "http.https://github.com/.extraheader"], capture_output=True, text=True)
    return r.stdout.strip()

def host_publicly(video, name):
    """Fallback: put the file on a throw-away branch of this (public) repo so Meta can fetch it by URL."""
    repo, hdr = os.environ.get("GITHUB_REPOSITORY"), _git_auth()
    if not repo or not hdr: return None
    d = tempfile.mkdtemp()
    try:
        shutil.copy(video, os.path.join(d, name + ".mp4"))
        g = lambda *a: subprocess.run(["git", "-C", d, "-c", f"http.https://github.com/.extraheader={hdr}", *a], capture_output=True, text=True)
        g("init", "-q"); g("add", "."); g("-c", "user.name=rark-bot", "-c", "user.email=bot@users.noreply.github.com", "commit", "-q", "-m", "tmp video")
        p = g("push", "-f", f"https://github.com/{repo}.git", f"HEAD:refs/heads/{BRANCH}")
        if p.returncode: print("instagram: could not host the video:", p.stderr[-300:], flush=True); return None
        return f"https://raw.githubusercontent.com/{repo}/{BRANCH}/{name}.mp4"
    finally:
        shutil.rmtree(d, ignore_errors=True)

def unhost():
    repo, hdr = os.environ.get("GITHUB_REPOSITORY"), _git_auth()
    if repo and hdr:
        subprocess.run(["git", "-c", f"http.https://github.com/.extraheader={hdr}", "push", f"https://github.com/{repo}.git", "--delete", BRANCH], capture_output=True)

def main(path):
    uid, token = os.environ.get("IG_USER_ID"), os.environ.get("IG_ACCESS_TOKEN")
    if not uid or not token:
        print("Instagram skipped: IG_USER_ID / IG_ACCESS_TOKEN are not set."); return
    meta = json.load(open(path, encoding="utf-8"))
    host = os.environ.get("IG_HOST", "graph.facebook.com")
    base = f"https://{host}/{os.environ.get('IG_GRAPH_VERSION', 'v23.0')}"
    caption = (meta["title"] + "\n\n" + meta["description"])[:2200]
    video = meta["video"]; size = os.path.getsize(video)

    cid = None
    up = None
    for attempt in range(1, 4):  # a failed upload is retried with a fresh container
        r = requests.post(f"{base}/{uid}/media", data={"media_type": "REELS", "upload_type": "resumable", "caption": caption,
                                                       "share_to_feed": "true", "access_token": token}, timeout=60)
        if r.status_code >= 400: sys.exit(f"Instagram: could not create the container: {r.text}")
        c = r.json(); cid, uri = c["id"], c["uri"]
        print(f"instagram: attempt {attempt}, container {cid}, {size} bytes -> {uri.split('?')[0]}", flush=True)
        with open(video, "rb") as f:
            up = requests.post(uri, headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)},
                               data=f, timeout=600)
        print("instagram: upload http", up.status_code, up.text[:300], flush=True)
        if up.status_code < 400: break
        if attempt == 2:
            up = None; break
        time.sleep(15)
    hosted = False
    if up is None:  # the resumable upload keeps failing: let Meta fetch the file from a public URL instead
        url = host_publicly(video, os.path.basename(os.path.dirname(video)) or "video")
        if not url: sys.exit("Instagram: upload failed and the video could not be hosted for the fallback")
        hosted = True
        print("instagram: falling back to video_url", url, flush=True)
        time.sleep(10)
        r = requests.post(f"{base}/{uid}/media", data={"media_type": "REELS", "video_url": url, "caption": caption,
                                                       "share_to_feed": "true", "access_token": token}, timeout=60)
        if r.status_code >= 400: unhost(); sys.exit(f"Instagram: could not create the container (video_url): {r.text}")
        cid = r.json()["id"]

    for _ in range(60):  # wait up to ~10 minutes for processing
        s = requests.get(f"{base}/{cid}", params={"fields": "status_code,status", "access_token": token}, timeout=60).json()
        code = s.get("status_code")
        print("instagram status:", code, flush=True)
        if code == "FINISHED": break
        if code in ("ERROR", "EXPIRED"):
            if hosted: unhost()
            sys.exit(f"Instagram processing failed: {s}")
        time.sleep(10)
    else:
        if hosted: unhost()
        sys.exit("Instagram: processing timed out")

    if hosted: print("instagram: processing finished", flush=True)
    for pt in range(1, 5):  # Meta sometimes answers the publish call with a generic internal error: try again
        pub = requests.post(f"{base}/{uid}/media_publish", data={"creation_id": cid, "access_token": token}, timeout=60)
        if pub.status_code < 400:
            break
        print(f"instagram: publish try {pt} failed: {pub.text[:300]}", flush=True)
        if pt < 4:
            time.sleep(30)
    if hosted: unhost()
    if pub.status_code >= 400: sys.exit(f"Instagram: publish failed: {pub.text}")
    print("INSTAGRAM_MEDIA_ID", pub.json().get("id"))

if __name__ == "__main__":
    main(sys.argv[1])
