#!/usr/bin/env python3
"""reply_comments.py  -  send the free guide to people who comment a keyword on a recent Reel.

Reads topics/guides/index.json (keyword -> guide link), looks at the comments on the last Reels, and for each new comment that
contains a keyword as a whole word it sends ONE private reply (a DM) with the link. Done comment ids are kept in
state/comment_replies.json so nobody gets two. Needs the secrets IG_USER_ID and IG_ACCESS_TOKEN (and optionally IG_HOST, IG_GRAPH_VERSION).
Set DRY_RUN=1 to only print what would be sent.
"""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "topics", "guides", "index.json")
STATE = os.path.join(ROOT, "state", "comment_replies.json")
UID, TOKEN = os.environ.get("IG_USER_ID", ""), os.environ.get("IG_ACCESS_TOKEN", "")
HOST = os.environ.get("IG_HOST", "graph.facebook.com") or "graph.facebook.com"
BASE = f"https://{HOST}/{os.environ.get('IG_GRAPH_VERSION', 'v23.0') or 'v23.0'}"
DRY = os.environ.get("DRY_RUN", "") == "1"
DAYS = 6  # Meta only allows a private reply within 7 days of the comment
MAX_TRIES = 3
CACHE = os.environ.get("COUNT_CACHE", "")  # optional file that remembers comment counts between passes of a polling loop
TEXT = "{url}"  # the reply is just the direct PDF link


def call(method, path, params=None, body=None):
    url = f"{BASE}/{path}" + (("?" + urllib.parse.urlencode(params)) if params else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode()).get("error", {})
        except ValueError:
            err = {}
        raise RuntimeError(f"http {e.code}: code={err.get('code')} sub={err.get('error_subcode')} {str(err.get('message', ''))[:200]}")


def load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def keywords():
    idx = load(INDEX, {})
    out = {}
    for g in idx.values() if isinstance(idx, dict) else []:
        kw, url = str(g.get("keyword", "")).strip(), g.get("url")
        if kw and url:
            out[kw.lower()] = (kw, url)
    return out


def match(text, kws):
    words = set(re.findall(r"[a-z0-9]+", (text or "").lower()))
    for k, v in kws.items():
        if k in words:
            return v
    return None


def main():
    if not UID or not TOKEN:
        sys.exit("IG_USER_ID and IG_ACCESS_TOKEN are needed")
    kws = keywords()
    if not kws:
        print("no guides in topics/guides/index.json yet, nothing to send")
        return 0
    state = load(STATE, {"done": {}, "tries": {}})
    done, tries = state.setdefault("done", {}), state.setdefault("tries", {})
    cache = load(CACHE, {}) if CACHE else {}
    counts = cache.setdefault("counts", {})
    if not cache.get("me"):
        cache["me"] = call("GET", UID, {"fields": "username"}).get("username", "")
    me = cache["me"]
    media = call("GET", f"{UID}/media", {"fields": "id,timestamp,comments_count", "limit": 25}).get("data", [])
    cutoff = time.time() - DAYS * 86400
    sent = seen = 0
    for m in media:
        try:
            ts = time.mktime(time.strptime(m["timestamp"][:19], "%Y-%m-%dT%H:%M:%S"))
        except (KeyError, ValueError):
            ts = time.time()
        if ts < cutoff - 86400:
            continue
        if CACHE and m.get("comments_count") is not None and counts.get(m["id"]) == m["comments_count"]:
            continue  # nothing new on this post since the last pass
        failed = False
        try:
            comments = call("GET", f"{m['id']}/comments", {"fields": "id,text,username,timestamp", "limit": 50}).get("data", [])
        except RuntimeError as e:
            print("comments:", e)
            continue
        for c in comments:
            seen += 1
            cid = c["id"]
            hit = match(c.get("text"), kws)
            if not hit or cid in done or c.get("username") == me or tries.get(cid, 0) >= MAX_TRIES:
                continue
            kw, url = hit
            if DRY:
                print(f"DRY RUN: would reply to {c.get('username')} for {kw}")
                continue
            if any(x.get("user") == c.get("username") and x.get("kw") == kw for x in done.values()):
                done[cid] = {"kw": kw, "user": c.get("username"), "at": int(time.time()), "dup": 1}  # same person, same guide: one DM is enough
                continue
            try:
                call("POST", f"{UID}/messages", body={"recipient": {"comment_id": cid}, "message": {"text": TEXT.format(kw=kw, url=url.replace("https://github.com/RejiKumar/learn_with_rark/blob/main/", "https://rejikumar.github.io/learn_with_rark/"))}})
                done[cid] = {"kw": kw, "user": c.get("username"), "at": int(time.time())}
                sent += 1
                print(f"sent the {kw} guide to {c.get('username')}")
            except RuntimeError as e:
                tries[cid] = tries.get(cid, 0) + 1
                print(f"could not reply to {c.get('username')} ({tries[cid]}/{MAX_TRIES}): {e}")
                failed = True
            time.sleep(1.5)
        if CACHE and not failed and m.get("comments_count") is not None:
            counts[m["id"]] = m["comments_count"]
    # forget ids that are too old to matter, so the file stays small
    for k in [k for k, v in done.items() if v.get("at", 0) < time.time() - 30 * 86400]:
        done.pop(k)
    if not DRY:
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        json.dump(state, open(STATE, "w", encoding="utf-8"), indent=1)
    if CACHE:
        json.dump(cache, open(CACHE, "w", encoding="utf-8"))
    print(f"checked {seen} comments on {len(media)} posts, sent {sent}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
