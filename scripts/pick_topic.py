#!/usr/bin/env python3
"""Print the path of the next unpublished topic, taking the categories in turn. Exits non-zero when the bank is empty."""
import glob, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORDER = ["tech", "food", "nature", "science", "kids", "space", "history", "geography", "language", "life", "safety", "society"]


def category(topic_id):
    try:
        with open(os.path.join(ROOT, "topics", topic_id + ".json"), encoding="utf-8") as f:
            return json.load(f).get("category", "tech")
    except (OSError, ValueError):
        return "tech"


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seed_topics import ensure
ensure()  # the starter safety and society topics
from seed_stories import ensure as ensure_stories
ensure_stories()  # a few hand-written stories
state = os.path.join(ROOT, "state", "published.json")
done = json.load(open(state)) if os.path.exists(state) else []
done += [x for x in os.environ.get("RARK_SKIP", "").split(",") if x]  # e.g. the video just made for YouTube
ids = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "topics", "*.json")))
todo = [i for i in ids if i not in done]
if len(done) % 3 != 2:  # two videos in three are little stories
    for i in todo:
        if category(i) == "story":
            print(os.path.join(ROOT, "topics", i + ".json")); sys.exit(0)
PREFER = ["aiinfo", "heritage", "ai"]  # the third video: informative explainers first, then the usual rotation
k = (len(done) // 3) % 3
for want in PREFER[k:] + PREFER[:k]:
    for i in todo:
        if category(i) == want:
            print(os.path.join(ROOT, "topics", i + ".json")); sys.exit(0)
start = (ORDER.index(category(done[-1])) + 1) if done and category(done[-1]) in ORDER else 0
for k in range(len(ORDER)):
    want = ORDER[(start + k) % len(ORDER)]
    for i in todo:
        if category(i) == want:
            print(os.path.join(ROOT, "topics", i + ".json")); sys.exit(0)
if todo:
    print(os.path.join(ROOT, "topics", todo[0] + ".json")); sys.exit(0)
sys.exit("No unpublished topics left. Add more files to topics/.")
