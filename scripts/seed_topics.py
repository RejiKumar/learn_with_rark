#!/usr/bin/env python3
"""Starter topics for the "safety" (scams, privacy, fake news) and "society" (balanced two-sides explainers) categories.
ensure() writes any that are missing into topics/, so the picker can use them. Safe to call many times."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

T = []
def add(cat, id, title, label, beats, yt_title, yt_desc, tags, **extra):
    T.append({"id": id, "title": title, "label": label, "category": cat,
              "beats": [{"say": s, "headline": h, "visual": {"type": "bulb"}} for s, h in beats],
              "youtube": {"title": yt_title, "description": yt_desc, "tags": tags}, **extra})

add("safety", "never-share-your-otp", "One Time Codes", "NEVER SHARE THAT CODE", [
 ("Someone asks for the code that just reached your phone. Stop right there.", "STOP RIGHT THERE"),
 ("That one time code is the key to your bank, your chats and your accounts.", "IT IS A KEY"),
 ("Scammers call, pretend to be a bank, a courier or an office, and sound very urgent.", "FAKE URGENCY"),
 ("A real company never needs you to read that code out loud to them.", "NEVER NEEDED"),
 ("If you are unsure, hang up and call the number printed on your card or official website.", "CALL BACK YOURSELF"),
 ("Tell your family this rule tonight, and share this video with someone who trusts every caller.", "TELL YOUR FAMILY")],
 "Never share this code with anyone 🔐", "A one time code is a key to your account. No real bank or company needs you to read it out. Hang up and call the official number instead.", ["scam safety", "otp", "phone safety", "online safety"])

add("safety", "arrest-over-video-call", "Video Call Arrest Scam", "NO ONE ARRESTS BY VIDEO CALL", [
 ("A stranger on a video call says you are under arrest. Do not panic.", "DO NOT PANIC"),
 ("They wear uniforms, show official looking papers and warn you not to tell anyone.", "LOOKS OFFICIAL"),
 ("That secrecy is the trick. Scammers want you scared, alone and acting fast.", "SCARED AND ALONE"),
 ("Real officers do not arrest people over a call, and they never ask you to pay to clear a case.", "NO ARREST BY CALL"),
 ("End the call, speak to a family member, and contact your local police station directly.", "END THE CALL"),
 ("Warn your parents about this today, and share this video with anyone who gets scary calls.", "WARN YOUR PARENTS")],
 "No one can arrest you on a video call 🚨", "Scammers pose as officers on video calls to frighten people into paying. Real authorities do not arrest people by call. End the call and talk to someone you trust.", ["scam alert", "online safety", "fraud awareness", "digital safety"])

add("safety", "fake-voice-family-call", "Cloned Voice Calls", "THAT VOICE MAY BE FAKE", [
 ("A call comes in. It sounds exactly like your child, crying and asking for money.", "IT SOUNDS REAL"),
 ("Today a few seconds of someone's voice can be copied by software.", "VOICES CAN BE COPIED"),
 ("Scammers use that voice, then push you to send money before you can think.", "RUSHED TO PAY"),
 ("Pause, hang up, and call the person back on the number you already have.", "CALL BACK"),
 ("Agree on a family code word that only your close people know, and ask for it.", "A FAMILY CODE WORD"),
 ("Pick that word with your family tonight, and share this with someone who has grandparents at home.", "PICK A WORD TODAY")],
 "A cloned voice can fool you 📞", "Software can copy a voice from a short clip. If a worried call asks for money, hang up and call back on a number you know, and agree on a family code word.", ["voice scam", "ai safety", "family safety", "scam awareness"])

add("safety", "stop-before-you-share", "Check Before Sharing", "PAUSE BEFORE YOU FORWARD", [
 ("That shocking message in your family group might not be true.", "MAYBE NOT TRUE"),
 ("False stories spread fast because they make us angry, scared or amazed.", "STRONG FEELINGS"),
 ("Before forwarding, ask who wrote it, where it first appeared, and whether others report it.", "ASK THREE THINGS"),
 ("Photos and videos can be edited or old, so look for the original source.", "CHECK THE SOURCE"),
 ("If you cannot confirm it, do not forward it. Silence is a perfectly good answer.", "NO PROOF, NO SHARE"),
 ("Next time you feel the urge to forward something, wait one minute, and share this with your group.", "WAIT ONE MINUTE")],
 "Pause before you forward 🛑", "Shocking forwards spread because they stir strong feelings. Check who wrote it, find the original source, and wait a minute before sharing.", ["fake news", "media literacy", "online safety", "fact check"])

add("safety", "public-wifi-care", "Public Wifi Care", "FREE WIFI HAS A CATCH", [
 ("Free wifi at a cafe or station feels like a gift. Is it?", "FREE WIFI?"),
 ("Anyone can set up a network with a friendly name and watch what passes through.", "FRIENDLY FAKES"),
 ("So keep banking, shopping and password changes for your own mobile data.", "USE YOUR OWN DATA"),
 ("Ask the staff for the exact network name, so you do not join a lookalike.", "ASK FOR THE NAME"),
 ("Turn off automatic joining, so your phone does not connect to networks on its own.", "SWITCH OFF AUTO JOIN"),
 ("Check that setting on your phone today, and send this to a friend who travels a lot.", "CHECK TODAY")],
 "Free wifi has a catch 📶", "Public wifi can be copied by lookalike networks. Keep banking for your own data, confirm the network name, and turn off auto join.", ["public wifi", "online safety", "cyber security", "travel tips"])

add("safety", "fake-delivery-link", "Fake Delivery Messages", "THAT PARCEL MESSAGE IS A TRAP", [
 ("A message says your parcel is stuck and asks you to pay a small fee.", "PARCEL STUCK"),
 ("It looks small and harmless, and that is exactly why people tap it.", "SMALL FEE TRAP"),
 ("The link leads to a copy of a real site that collects your card details.", "A COPY SITE"),
 ("Real couriers do not need your card details through a random message link.", "NO CARD VIA LINKS"),
 ("Open the shopping app you used, or the courier's own app, and check the order there.", "CHECK IN THE APP"),
 ("Delete the message, then warn someone at home who waits for deliveries.", "DELETE AND WARN")],
 "That parcel message is a trap 📦", "Fake delivery texts lead to copy sites that collect card details. Check your order in the official shopping or courier app instead of tapping the link.", ["scam alert", "phishing", "online shopping", "online safety"])

add("society", "phones-in-schools", "Phones In Schools", "SHOULD SCHOOLS BAN PHONES", [
 ("Should children carry phones into the classroom? People really disagree.", "PHONES IN CLASS?"),
 ("Supporters of a ban say phones distract, tempt students to scroll, and hurt face to face talk.", "THE BAN SIDE"),
 ("Others say phones help families reach children, and can be useful learning tools.", "THE KEEP SIDE"),
 ("Both sides care about children. They weigh safety, focus and fairness differently.", "SAME GOAL"),
 ("Many schools try a middle path, such as phones away in class and allowed at breaks.", "A MIDDLE PATH"),
 ("Ask your school how it decides, and share this with a parent or teacher.", "ASK YOUR SCHOOL")],
 "Phones in school: two sides 📱", "A fair look at the phone ban debate: why some want phones out of class, why others want them kept, and the middle paths schools try.", ["school phones", "parenting", "education", "debate explained"])

add("society", "remote-or-office", "Remote Or Office", "OFFICE OR HOME WORK", [
 ("Is it better to work from home or from the office? Smart people disagree.", "HOME OR OFFICE?"),
 ("Fans of remote work like the saved travel time, quiet focus and flexible days.", "WHY HOME WORKS"),
 ("Fans of the office like quick chats, easier mentoring and a clear line between work and rest.", "WHY OFFICE WORKS"),
 ("The right answer often depends on the job, the team and the person.", "IT DEPENDS"),
 ("Many teams now mix the two, meeting in person for some days and working apart on others.", "A MIXED WEEK"),
 ("Think about when you do your best work, and share this with a colleague.", "KNOW YOUR BEST")],
 "Home or office? Both sides 💼", "Remote and office work each have real strengths. Here is a balanced look at both sides and the mixed approach many teams choose.", ["remote work", "work life", "career tips", "debate explained"])

add("society", "ai-and-jobs", "Artificial Intelligence And Jobs", "WILL AI TAKE MY JOB", [
 ("Will artificial intelligence take our jobs? Nobody knows for sure.", "WILL AI TAKE JOBS?"),
 ("Worried people point out that software can already do some tasks that people once did.", "THE WORRY"),
 ("Hopeful people point out that new tools have also created new kinds of work before.", "THE HOPE"),
 ("Experts agree on one thing. Some tasks will change faster than whole jobs.", "TASKS CHANGE FIRST"),
 ("Learning to use new tools well, and keeping human skills like care and judgment, helps in either case.", "KEEP LEARNING"),
 ("Try one new tool this week, and share this with someone who feels worried.", "TRY ONE THIS WEEK")],
 "Will AI take your job? 🤖", "A balanced look at the worry and the hope around artificial intelligence and work, and the simple habit that helps in either case.", ["artificial intelligence", "future of work", "career tips", "debate explained"])

add("society", "social-media-and-teens", "Social Media And Teens", "IS SOCIAL MEDIA BAD FOR TEENS", [
 ("Is social media bad for teenagers? Parents, teachers and researchers argue about it.", "GOOD OR BAD?"),
 ("Worried voices mention comparison, lost sleep, bullying and endless scrolling.", "THE CONCERNS"),
 ("Supportive voices mention friendship, creativity, learning and finding people who understand you.", "THE BENEFITS"),
 ("Studies point in different directions, and how it is used seems to matter a lot.", "HOW IT IS USED"),
 ("Talking openly at home, and agreeing on phone free times such as meals and bedtime, helps many families.", "TALK AND AGREE"),
 ("Start one phone free meal this week, and share this with another parent.", "ONE PHONE FREE MEAL")],
 "Social media and teens: both sides 👨‍👩‍👧", "A fair look at worries and benefits of social media for teenagers, and simple family habits that many find helpful.", ["social media", "parenting", "teen life", "debate explained"])

add("society", "sharing-kids-photos-online", "Posting Children Online", "SHOULD YOU POST KIDS PHOTOS", [
 ("Is it fine to post your child's photos online? Families feel differently.", "POST OR NOT?"),
 ("Many parents say sharing helps relatives far away feel close to the child.", "STAYING CLOSE"),
 ("Others worry that photos stay online for years, and the child never agreed.", "NO CONSENT YET"),
 ("Both are loving views. The question is who can see the pictures, and for how long.", "WHO CAN SEE"),
 ("Many families choose private groups, skip school names and places, and ask the child once they are older.", "PRIVATE AND CAREFUL"),
 ("Check who can see your last family post, and share this with a relative.", "CHECK YOUR LAST POST")],
 "Posting kids' photos: both sides 👶", "Parents disagree about posting children's photos online. Here are both views and careful habits many families adopt.", ["parenting", "privacy", "social media", "debate explained"])

add("society", "influencer-ads", "Influencers And Ads", "CAN YOU TRUST INFLUENCERS", [
 ("Do you trust the products your favourite creator recommends?", "TRUST THE PICK?"),
 ("Creators say recommendations are part of their work, and honest ones can really help viewers.", "THE CREATOR VIEW"),
 ("Critics say paid promotions blur into friendly advice, and viewers may not notice.", "THE CRITIC VIEW"),
 ("Many places now expect creators to say clearly when a post is paid.", "SAY IF PAID"),
 ("Look for that label, compare more than one opinion, and wait a day before buying.", "COMPARE AND WAIT"),
 ("Next time you want something you saw online, wait one day, and share this with a friend.", "WAIT ONE DAY")],
 "Can you trust influencers? Both sides 🎬", "A balanced look at creator recommendations and paid promotions, with simple ways to shop wisely.", ["influencers", "shopping tips", "online life", "debate explained"])


SRC = "\n\nSource: the HyperFrames project on GitHub.\nMade with AI tools.\n#Shorts #AI #RARK"

SRC2 = "\n\nMade with AI tools.\n#Shorts #CreatorTips #RARK"

add("tech", "reels-hook-first-three-seconds", "Reel Hooks", "WIN THE FIRST SECONDS", [
 ("People decide in a moment whether to keep watching your Reel.", "THE FIRST MOMENT"),
 ("So start with the result or the question, not with your name or a long hello.", "START WITH THE POINT"),
 ("Say something specific, like a problem your viewer really has.", "BE SPECIFIC"),
 ("Show movement or a bold line of text on screen straight away.", "SHOW SOMETHING NOW"),
 ("Then keep every sentence short, and cut any pause that adds nothing.", "CUT THE PAUSES"),
 ("Rewrite the first line of your next video five times, and save this for later.", "REWRITE THE HOOK")],
 "Fix the first seconds of your Reels \U0001f3ac", "Open with the result or a clear question, show something straight away, and cut pauses. A strong first line helps people keep watching." + SRC2,
 ["reels tips", "video hooks", "creator tips", "instagram growth"], style="presenter")

add("tech", "one-idea-per-video", "One Idea Per Video", "ONE VIDEO, ONE IDEA", [
 ("Your video explains five things, and viewers remember none of them.", "TOO MUCH"),
 ("A short video works best when it teaches exactly one idea.", "ONE IDEA"),
 ("Write that idea as a single sentence before you record anything.", "ONE SENTENCE"),
 ("Then keep only the lines that help that sentence, and delete the rest.", "DELETE THE REST"),
 ("Extra ideas are not wasted. Each one can become its own video.", "MORE VIDEOS"),
 ("Pick one idea you know well, and make a video about only that.", "PICK ONE TODAY")],
 "One idea per video works better \U0001f4a1", "Short videos stick when they teach one clear idea. Write it as one sentence, cut the rest, and turn extra ideas into new videos." + SRC2,
 ["creator tips", "short video tips", "content ideas", "reels tips"], style="presenter")

add("tech", "captions-for-sound-off", "Captions Help", "MANY WATCH WITHOUT SOUND", [
 ("Many people watch videos on silent, on a bus or in a quiet room.", "SOUND IS OFF"),
 ("Without captions, they scroll past, even if your video is great.", "THEY SCROLL AWAY"),
 ("Add large captions, a few words at a time, and highlight the key word.", "BIG SHORT CAPTIONS"),
 ("Keep them in the middle of the screen, away from the app buttons.", "STAY IN THE MIDDLE"),
 ("Captions also help people who find it hard to hear, so more people can enjoy your video.", "FOR EVERYONE"),
 ("Watch your last video on mute today, and see if it still makes sense.", "TRY IT ON MUTE")],
 "Add captions so more people can watch \U0001f4ac", "Many people watch on silent. Big, short captions in the middle of the screen keep them watching and make your video easier for everyone." + SRC2,
 ["captions", "reels tips", "accessibility", "creator tips"], style="presenter")

add("tech", "reply-to-your-comments", "Reply To Comments", "TALK TO YOUR VIEWERS", [
 ("Someone left a comment on your video. That person is paying attention.", "SOMEONE IS LISTENING"),
 ("A quick, friendly reply shows that a real person is behind the account.", "A REAL PERSON"),
 ("Answer questions in a short sentence, and thank people who say something kind.", "ANSWER AND THANK"),
 ("Good questions can become your next video idea.", "NEXT VIDEO IDEA"),
 ("Do not argue with rude comments. Hide or delete them and move on.", "STAY CALM"),
 ("Reply to five comments today, and share this with a creator friend.", "REPLY TO FIVE")],
 "Reply to your comments \U0001f4ac", "A friendly reply shows a real person is behind the account, and good questions can become new videos. Stay calm with rude comments." + SRC2,
 ["creator tips", "community", "instagram tips", "youtube tips"], style="presenter")

add("tech", "same-time-every-day", "Post On A Schedule", "BE EASY TO FOLLOW", [
 ("Posting once in a while makes it hard for people to remember you.", "HARD TO REMEMBER"),
 ("A simple routine, like the same few times each day, gives viewers something to expect.", "A SIMPLE ROUTINE"),
 ("Pick a number you can keep, even on a busy week.", "KEEP IT REALISTIC"),
 ("Prepare videos ahead, so one bad day does not break the habit.", "PREPARE AHEAD"),
 ("Watch which videos people like most, and make more of that kind.", "LEARN FROM VIEWS"),
 ("Choose your schedule today, and write it where you can see it.", "WRITE IT DOWN")],
 "A simple posting routine helps \U0001f4c5", "Choose a posting routine you can keep, prepare videos ahead, and make more of what your viewers like most." + SRC2,
 ["posting schedule", "creator tips", "consistency", "reels tips"], style="presenter")

add("tech", "clear-profile-bio", "Profile Bio", "FIX YOUR BIO TODAY", [
 ("A new viewer taps your profile. What do they learn in three seconds?", "THREE SECONDS"),
 ("Say clearly who you help and what they will get from you.", "WHO AND WHAT"),
 ("Use a clear photo of your face or your logo, and a name people can search.", "CLEAR PHOTO"),
 ("Add one link or one simple next step, not ten.", "ONE NEXT STEP"),
 ("Pin your best three videos, so new viewers start with your strongest work.", "PIN YOUR BEST"),
 ("Rewrite your bio in one line today, and save this video to check later.", "ONE LINE BIO")],
 "Fix your profile in a minute \U0001f464", "Tell new visitors who you help, use a clear photo, add one next step, and pin your best videos." + SRC2,
 ["instagram bio", "profile tips", "creator tips", "grow your account"], style="presenter")

add("tech", "hyperframes-html-to-video", "HTML To Video", "VIDEO FROM A WEB PAGE", [
 ("What if a web page could become a video file? That is the idea behind HyperFrames.", "PAGE TO VIDEO"),
 ("It is an open source tool. You write HTML, and it renders the frames into an MP4.", "WRITE HTML"),
 ("A headless browser captures each frame, then FFmpeg stitches them together.", "FRAME BY FRAME"),
 ("Because each frame is captured the same way, the same input gives the same video.", "SAME INPUT, SAME VIDEO"),
 ("AI helpers are good at writing HTML, which is why this suits them so well.", "AI KNOWS HTML"),
 ("If you can edit a web page, you can edit a video. Save this and try it.", "TRY IT")],
 "Turn HTML into a video 🎞️", "HyperFrames is an open source tool that renders HTML into video by capturing frames in a headless browser and encoding them with FFmpeg." + SRC,
 ["hyperframes", "html", "open source", "ai video", "coding"], style="presenter")

add("tech", "reels-safe-zone-and-sound", "Reels Text And Sound", "STOP LOSING YOUR TEXT", [
 ("Your captions look perfect, then Instagram covers them with buttons.", "TEXT HIDDEN"),
 ("The top and the bottom of a Reel are crowded by the app's own icons and captions.", "CROWDED EDGES"),
 ("Keep important words away from those edges, in the middle of the screen.", "STAY IN THE MIDDLE"),
 ("Next, music should sit quietly under your voice, so the speech is always clear.", "VOICE FIRST"),
 ("And make the voice first, then time your captions to it, never the other way round.", "VOICE THEN CAPTIONS"),
 ("Check one video on your phone today, and share this with a creator friend.", "CHECK ON YOUR PHONE")],
 "Why your Reel text gets hidden 📱", "Keep key text away from the top and bottom edges of a vertical video, keep music quiet under speech, and time captions to the voice." + SRC,
 ["reels tips", "instagram tips", "video editing", "creator tips"], style="presenter",
 cta={"keyword": "ReelsTips"},
 guide={"title": "Reels Text and Sound Checklist",
  "intro": "A short checklist so your text is never hidden and your voice is always clear.",
  "steps": [
   {"h": "Mind the edges", "t": "The top and bottom of a Reel are covered by the app's own icons and captions. Keep key words in the middle."},
   {"h": "Voice first", "t": "Record or generate the voice first, then time your captions and pictures to it."},
   {"h": "Quiet music", "t": "Keep music well below the voice so every word is easy to hear."},
   {"h": "Big, short captions", "t": "Use large text, a few words at a time, with one highlighted word."},
   {"h": "Check on a phone", "t": "Watch the video on a real phone before you post, with the sound on."}],
  "today": "Open your last Reel on your phone and check that no text is hidden."})


def ensure():
    os.makedirs(os.path.join(ROOT, "topics"), exist_ok=True)
    for t in T:
        p = os.path.join(ROOT, "topics", t["id"] + ".json")
        if not os.path.exists(p):
            with open(p, "w", encoding="utf-8") as f:
                json.dump(t, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    ensure()
