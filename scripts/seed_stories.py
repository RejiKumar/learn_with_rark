#!/usr/bin/env python3
"""A few hand-written cartoon stories so the story category always has something ready. ensure() writes any that are missing
into topics/. Safe to call many times."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _b(say, head, *scenes):
    return {"say": say, "headline": head, "visual": {"type": "bulb"}, "scene": list(scenes)}


def _s(set_, chars, props=None, badge="none", time="day"):
    return {"set": set_, "time": time, "chars": chars, "props": props or [], "badge": badge}


def _c(who, mood="calm", pose="stand", at=None):
    d = {"who": who, "mood": mood, "pose": pose}
    if at is not None:
        d["at"] = at
    return d


STORIES = [
    {"id": "story-the-bank-call", "title": "The Bank Call", "label": "A CALL FROM THE BANK", "category": "story",
     "cast": [{"name": "Ravi", "kind": "man"}, {"name": "Meera", "kind": "girl"}],
     "beats": [
         _b("Ravi's phone rang. A voice said, your bank account will be closed today.", "THE CALL",
            _s("home", [_c(0, "worry", "stand")], [{"t": "phone", "x": 0.6, "text": "BANK"}], "alert")),
         _b("The caller sounded calm and sure. He needed only one small thing, the code that just arrived.", "ONE SMALL THING",
            _s("home", [_c(0, "worry", "stand", -0.4)], [{"t": "phone", "x": 0.6, "text": "CODE"}], "question"),
            _s("home", [_c(0, "shock", "scared")], [{"t": "clock", "x": 0.7}], "alert")),
         _b("Ravi's hands began to shake. He almost read the code out loud.", "ALMOST",
            _s("home", [_c(0, "shock", "scared")], [], "alert")),
         _b("Then he remembered his daughter Meera's rule: a real bank never asks for your code.", "MEERA'S RULE",
            _s("home", [_c(0, "calm", "stand", -0.5), _c(1, "happy", "wave", 0.5)], [{"t": "lock", "x": 0.0}], "bulb")),
         _b("He hung up, called the number on his bank card, and found his money was safe.", "HE HUNG UP",
            _s("home", [_c(0, "calm", "stand")], [{"t": "cross", "x": 0.7}], "none"),
            _s("shop", [_c(0, "happy", "stand")], [{"t": "money", "x": 0.6}], "tick")),
         _b("Never share your code with anyone. Hang up, call the bank yourself, and tell your family. Share this video.", "NEVER SHARE",
            _s("park", [_c(0, "happy", "wave", -0.5), _c(1, "happy", "stand", 0.5)], [{"t": "lock", "x": 0.0}], "heart")),
     ],
     "youtube": {"title": "He Almost Shared His Bank Code 📞", "description": "A tiny story about one phone call and one rule: never share your one time code, and always call the bank yourself.", "tags": ["scam awareness", "otp", "bank safety", "short story"]}},
    {"id": "story-the-lost-wallet", "title": "The Lost Wallet", "label": "THE WALLET ON THE ROAD", "category": "story",
     "cast": [{"name": "Arjun", "kind": "boy"}, {"name": "Mohan", "kind": "elder"}],
     "beats": [
         _b("Arjun was walking home when he saw a wallet lying on the road.", "A WALLET",
            _s("road", [_c(0, "calm", "walk")], [], "question")),
         _b("It was full of money. Nobody was watching, and he could have kept it.", "NOBODY WATCHING",
            _s("road", [_c(0, "shock", "stand")], [{"t": "money", "x": 0.6}], "none")),
         _b("But he thought of the owner, maybe someone who needed it for the whole month.", "THE OWNER",
            _s("road", [_c(0, "worry", "stand")], [{"t": "house", "x": 0.7, "s": 0.8}], "bulb")),
         _b("So he found a name inside and walked all the way to the shop.", "A LONG WALK",
            _s("road", [_c(0, "calm", "walk")], [{"t": "sun", "x": 0.7}], "none", "noon"),
            _s("shop", [_c(0, "calm", "stand", -0.4), _c(1, "worry", "stand", 0.5)], [], "none")),
         _b("The old shopkeeper cried with joy. Every note was still inside, and he hugged Arjun.", "TEARS OF JOY",
            _s("shop", [_c(0, "happy", "stand", -0.4), _c(1, "happy", "wave", 0.5)], [{"t": "money", "x": 0.0}], "heart")),
         _b("Doing the right thing costs nothing, and it can make someone's whole day. Share this with a kind friend.", "BE HONEST",
            _s("park", [_c(0, "happy", "wave"), _c(1, "happy", "stand", 0.5)], [], "heart")),
     ],
     "youtube": {"title": "He Found a Wallet Full of Money 💛", "description": "A short story about a boy, a lost wallet and a choice that cost nothing.", "tags": ["kindness", "honesty", "short story", "life lessons"]}},
]


def ensure():
    for t in STORIES:
        p = os.path.join(ROOT, "topics", t["id"] + ".json")
        if not os.path.exists(p):
            with open(p, "w", encoding="utf-8") as f:
                json.dump(t, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    ensure()
