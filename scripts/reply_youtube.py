#!/usr/bin/env python3
"""reply_youtube.py  -  answer "comment KEYWORD" on the channel's YouTube videos with the free guide link.

YouTube has no private messages, so the answer is a public reply under the viewer's comment.
Reads topics/guides/index.json (keyword -> guide link), looks at the newest comments on the channel (one API call),
and replies ONCE to each top-level comment that is just a keyword (at most 4 words, keyword as a whole word).
Done comment ids are kept in state/youtube_replies.json. Set DRY_RUN=1 to only print what would be sent.
Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_COMMENT_REFRESH_TOKEN (made with scripts/auth_youtube_comments.py).
"""
import json, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "topics", "guides", "index.json")
STATE = os.path.join(ROOT, "state", "youtube_replies.json")
DRY = os.environ.get("DRY_RUN", "") == "1"
DAYS = 14
MAX_REPLIES = 15  # per pass, keeps the daily quota safe
TEXT = "Here is your free guide: {url}  Thanks for watching!"
PAGES = "https://rejikumar.github.io/learn_with_rark/"
BLOB = "https://github.com/RejiKumar/learn_with_rark/blob/main/"


def load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def keywords():
    out = {}
    for g in (load(INDEX, {}) or {}).values():
        kw, url = str(g.get("keyword", "")).strip(), g.get("url")
        if kw and url:
            out[kw.lower()] = (kw, url.replace(BLOB, PAGES))
    return out


def match(text, kws):
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    if not words or len(words) > 4:
        return None
    for w in words:
        if w in kws:
            return kws[w]
    return None


def main():
    need = ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_COMMENT_REFRESH_TOKEN")
    if not all(os.environ.get(k) for k in need):
        print("YouTube comment secrets are not set yet, nothing to do")
        return 0
    kws = keywords()
    if not kws:
        print("no guides yet")
        return 0
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    creds = Credentials(None, refresh_token=os.environ["YT_COMMENT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token",
                        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                        scopes=["https://www.googleapis.com/auth/youtube.force-ssl"])
    creds.refresh(Request())
    yt = build("youtube", "v3", credentials=creds)
    me = yt.channels().list(part="id", mine=True).execute()["items"][0]["id"]
    state = load(STATE, {"done": {}})
    done = state.setdefault("done", {})
    res = yt.commentThreads().list(part="snippet", allThreadsRelatedToChannelId=me, order="time", maxResults=100, textFormat="plainText").execute()
    cutoff = time.time() - DAYS * 86400
    sent = seen = 0
    for th in res.get("items", []):
        top = th["snippet"]["topLevelComment"]
        sn = top["snippet"]
        seen += 1
        cid = top["id"]
        if cid in done or (sn.get("authorChannelId") or {}).get("value") == me:
            continue
        try:
            ts = time.mktime(time.strptime(sn["publishedAt"][:19], "%Y-%m-%dT%H:%M:%S"))
        except (KeyError, ValueError):
            ts = time.time()
        if ts < cutoff:
            continue
        hit = match(sn.get("textDisplay") or sn.get("textOriginal"), kws)
        if not hit:
            continue
        kw, url = hit
        who = sn.get("authorDisplayName")
        if DRY:
            print(f"DRY RUN: would reply to {who} for {kw}")
            continue
        if sent >= MAX_REPLIES:
            break
        try:
            yt.comments().insert(part="snippet", body={"snippet": {"parentId": cid, "textOriginal": TEXT.format(url=url)}}).execute()
            done[cid] = {"kw": kw, "user": who, "at": int(time.time())}
            sent += 1
            print(f"sent the {kw} guide to {who}")
        except Exception as e:
            print("could not reply:", type(e).__name__, str(e)[:200])
            done[cid] = {"kw": kw, "user": who, "at": int(time.time()), "failed": 1}
        time.sleep(2)
    for k in [k for k, v in done.items() if v.get("at", 0) < time.time() - 30 * 86400]:
        done.pop(k)
    if not DRY:
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        json.dump(state, open(STATE, "w", encoding="utf-8"), indent=1)
    print(f"checked {seen} comments, sent {sent}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
