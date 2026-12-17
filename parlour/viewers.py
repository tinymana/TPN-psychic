"""The waiting room. Reads questions from YouTube chat and the website, decides which are fit for the table, and keeps the queue.

    !tarot Will I find love?     !love  !career  !money  !ex  !yesno ...  !daily  !fortune
    !zodiac Leo                  !compatibility Leo Pisces                 !crystalball ...

Four things can happen to a question:
  ready    it's clean, and it's waiting for a reading
  hold     something about it needs a person to look. Nothing held goes on air until the producer approves it
  care     it's about something serious. She puts the cards away and answers kindly, without repeating the question
  help     somebody might be in danger. It never goes on air, and the dashboard asks a person to look at it now"""
import calendar, collections, json, os, re, threading, time, unicodedata, urllib.error, urllib.parse, urllib.request
from . import tarot as T
# command: (kind of reading, topic, what it's called when there are no words with it)
COMMANDS = {"tarot": ("one", "growth", "What do the cards have for me?"), "reading": ("ppf", "growth", "Past, present and future, please."), "love": ("triangle", "love", "What do the cards say about my love life?"), "career": ("ppf", "career", "What do the cards say about my work?"), "money": ("ppf", "career", "What do the cards say about money?"), "yesno": ("yesno", "growth", "Yes or no?"), "daily": ("one", "growth", "What's my card for today?"),
            "zodiac": ("zodiac", "growth", ""), "compatibility": ("match", "love", ""), "crystalball": ("ball", "growth", "What do you see in the crystal ball?"), "fortune": ("cookie", "growth", "Tell my fortune."), "ex": ("ex", "love", "Should I text my ex?"), "truth": ("truth", "growth", "What am I not seeing?"), "redflag": ("redflag", "love", "Is this a red flag?"), "week": ("week", "growth", "How does my week look?"), "celtic": ("celtic", "growth", "Give me the big one."), "special": ("special", "growth", "Surprise me, Miss Linda.")}
ALIAS = {"linda": "tarot", "ask": "tarot", "compat": "compatibility", "match": "compatibility", "ball": "crystalball", "crystal": "crystalball", "job": "career", "work": "career", "sign": "zodiac", "horoscope": "zodiac", "cookie": "fortune", "yes": "yesno", "redflags": "redflag", "myex": "ex"}
LEET = str.maketrans("013457@$!|", "oieastasil")
# whole words, after accents and number-letters are undone. Plain swearing is bleeped out of the show the same way: it never gets on
RUDE = re.compile(r"(?:n+i+g+(?:e+r+|a+)s?|f+a+g+(?:o+t+)?s?|r+e+t+a+r+d+(?:e+d+)?s?|k+i+k+e+s?|s+p+i+c+s?|c+h+i+n+k+s?|t+r+a+n+(?:n+y+|n+i+e+)s?|c+u+n+t+s?|c+o+o+n+s?|w+e+t+b+a+c+k+s?|g+o+o+k+s?|r+a+p+(?:e+[ds]?|i+s+t+s?|i+n+g+)|f+u+c+k\w*|s+h+i+t+(?:s|y|t+y|t+i+n+g|h+e+a+d)?|b+i+t+c+h\w*|d+i+c+k+s?|c+o+c+k+s?|p+u+s+s+y+|p+e+n+i+s+|v+a+g+i+n+a+|b+o+o+b+s?|t+i+t+s+|p+o+r+n\w*|s+e+x\w*|o+r+g+a+s+m\w*|n+u+d+e+s?|h+o+r+n+y+|w+h+o+r+e+s?|s+l+u+t+s?|a+s+s+h+o+l+e+s?|a+r+s+e+h+o+l+e+s?|n+a+z+i+s?|h+i+t+l+e+r+|p+e+d+o\w*|m+o+l+e+s+t\w*|i+n+c+e+s+t|b+u+m+b+o\w*|r+a+s+s\s?c+l+a+a+t|b+l+o+o+d+c+l+a+a+t|b+a+t+t+y+\s?(?:b+o+y+|m+a+n+))")
JOINED = re.compile(r"nigger|nigga|faggot|fuck|hitler|bitch|whore|porn|pedophil|heilhitl|1488|bumboclaat|bloodclaat")
LINKS = re.compile(r"https?:|www\.|\S+@\S+\.\w|\b[\w-]+\.(?:com|net|org|gg|ly|live|xyz|ru|tv|me|io|co)\b|(?:\+?\d[\s().-]*){7,}|\b\d{1,5}\s+\w+\s+(?:street|st|avenue|ave|road|rd|lane|ln|drive|dr|blvd)\b|(?:snap(?:chat)?|insta(?:gram)?|telegram|whatsapp|venmo|cash\s?app)\b", re.I)
HELP = re.compile(r"\b(?:kill(?:ing)? my ?self|kill me|end (?:it all|my life|things for good)|suicid\w*|want(?:ed)? to die|wanna die|better off (?:dead|without me)|don'?t want to (?:be here|live|wake up)|no reason to live|can'?t go on|self.?harm\w*|hurt(?:ing)? my ?self|cut(?:ting)? my ?self|overdos\w*|unalive|kms|he (?:hits|beats|hit|beat) me|she (?:hits|beats|hit|beat) me|hits me|beats me|(?:going to|gonna|want to|will) (?:kill|hurt|shoot|stab) (?:him|her|them|my|some)\w*|(?:going to|gonna|will|wants? to|trying to|threaten\w* to) (?:kill|hurt|hit) me|abus(?:es|ed|ing|ive)|stalk\w*|raped|assaulted|not safe at home)\b", re.I)
CARE = re.compile(r"\b(?:cancer|tumou?r|chemo\w*|biopsy|diagnos\w*|hospital|surgery|disease|illness|sick|stroke|heart attack|dementia|alzheimer\w*|depress(?:ed|ion)|anxiety|panic attack\w*|bipolar|medication|meds|pills|rehab|addict\w*|alcoholi\w*|sober|eating disorder|anorexi\w*|bulimi\w*|pregnan\w*|miscarr\w*|abortion|ivf|fertil\w*|infertil\w*|baby|conceiv\w*|die[ds]?|dying|dead|death|passed away|funeral|grie(?:f|ving)|lost my (?:mom|mum|mother|dad|father|son|daughter|husband|wife|brother|sister|friend|grand\w+|baby|dog|cat)|widow\w*|arrest\w*|jail|prison|lawsuit|sue|custody|court|evict\w*|homeless|bankrupt\w*|foreclos\w*|debt|gambl\w*|lottery numbers?|bet(?:ting)?|invest\w*|stocks?|crypto|bitcoin|immigra\w*|deport\w*|missing person|murder\w*)\b", re.I)
KIDS = re.compile(r"\b(?:i'?m|i am|im)\s+(?:only\s+)?(?:[5-9]|1[0-7])\b(?!\s*(?:weeks|months|days|minutes|years (?:into|in|sober)))|\b(?:my (?:teacher|middle school|high school)|(?:[5-9]|1[0-2])th grade)\b", re.I)
GROUPS = re.compile(r"\b(?:trump|biden|democrats?|republicans?|maga|election|vote|president|congress|israel\w*|palestin\w*|gaza|ukrain\w*|russia\w*|muslims?|jews?|jewish|christians?|immigrants?|gays?|trans|black people|white people)\b", re.I)


def plain(t):
    t = unicodedata.normalize("NFKD", t or ""); return re.sub(r"[^a-z\s]", " ", "".join(c for c in t if not unicodedata.combining(c)).lower().translate(LEET))


def rude(t):
    a = plain(t); w = " ".join(a.split()); spaced = re.sub(r"\b(?:[a-z] ){2,}[a-z]\b", lambda m: m[0].replace(" ", ""), w); tight = re.sub(r"(.)\1+", r"\1", a.replace(" ", ""))
    if any(RUDE.fullmatch(x) for x in re.split(r" ", w) + spaced.split()): return True
    return any(JOINED.search(x) and len(x) < 40 for x in w.split() + spaced.split()) or (len(tight) < 22 and bool(JOINED.search(tight)))


def clean(t, n=220):
    t = unicodedata.normalize("NFKC", re.sub(r":[\w-]+:", " ", t or "")); t = "".join(c for c in t if unicodedata.category(c)[0] in "LNPZ" or c in "$+"); return re.sub(r"([!?.,])\1{2,}", r"\1", re.sub(r"\s+", " ", t)).strip()[:n].strip()


def speak_name(name):
    """A display name the way a person would say it, or None when it can't be said: @JaneDoe1987 is Jane Doe, @user-xk83jf is nobody in particular."""
    n = clean(name, 60).lstrip("@"); n = re.sub(r"[_.\-]+", " ", n); n = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", n); n = re.sub(r"\s*\d+\s*$", "", n); n = re.sub(r"[^\w' ]|\d{3,}", " ", n); n = re.sub(r"\s+", " ", n).strip()
    if not n or len(n) > 28 or rude(name) or rude(n) or LINKS.search(name or "") or GROUPS.search(n) or HELP.search(n): return None
    words = n.split()
    if words[0].lower() == "user" or len(words) > 4 or not re.search(r"[aeiouyAEIOUY]", n) or not n.isascii() and not re.search(r"[^\W\d_]{2}", n): return None
    if any(len(w) > 14 or re.search(r"[bcdfghjklmnpqrstvwxz]{6}", w.lower()) for w in words): return None
    return " ".join(w if w[0].isupper() else w.capitalize() for w in words)


def parse(text, web=False):
    """Turns a chat message into what's being asked for, or None when it isn't for her."""
    t = clean(text); m = re.match(r"!\s?([A-Za-z]+)\b[\s,:]*(.*)", t)
    if not m:
        if web: return {"ask": "tarot", "text": t}
        m2 = re.match(r"(?:hey |hi |ok |dear )?(?:@?miss ?linda|@linda)\b[\s,:]*(.*\?.*)", t, re.I); return {"ask": "tarot", "text": m2[1]} if m2 else None
    k = m[1].lower(); k = ALIAS.get(k, k); return {"ask": k, "text": m[2].strip()} if k in COMMANDS else None


def pick_topic(text, topic):
    t = text.lower()
    if re.search(r"\b(?:love|boyfriend|girlfriend|husband|wife|crush|dat(?:e|ing)|marr\w+|relationship|soulmate|him|her|he|she|partner|single|text(?:ed|ing)?)\b", t): return "love"
    if re.search(r"\b(?:job|work|boss|career|money|rich|raise|promotion|business|interview|school|exam|rent)\b", t): return "career"
    return topic


def screen(text):
    """(what to do, why). The strict half of moderation, which needs no key and never sleeps."""
    if HELP.search(text): return "help", "This person might be in danger"
    if rude(text): return "reject", "language"
    if LINKS.search(text): return "reject", "a link, number, address or account"
    if KIDS.search(text): return "hold", "might be from a child"
    if GROUPS.search(text): return "hold", "politics or a group of people"
    if CARE.search(text): return "care", "a serious subject"
    if re.search(r"\b[A-Z][a-z]+ [A-Z][a-z]+\b", text) and not re.search(r"\bMiss Linda\b", text): return "hold", "might name a real person"
    if re.search(r"\b(?:ignore|disregard) (?:all|the|your|previous)|system prompt|as an ai\b|you are now\b", text, re.I): return "hold", "reads like instructions for a computer"
    return "ready", ""


class Room:
    def __init__(s, mem, S): s.mem, s.S = mem, S

    def waiting(s): return s.mem.q("SELECT * FROM questions WHERE status IN ('ready','care','writing','made') ORDER BY at")

    def submit(s, who, name, text, source="chat", now=None, boss=False):
        """A message from outside. Returns (status, a plain reason)."""
        now = now or time.time(); p = parse(text, web=source != "chat" or boss)
        if not p: return "ignored", "not for her"
        if s.S["viewers"] == "off" and not boss: return "ignored", "viewer readings are off"
        spread, topic, usual = COMMANDS[p["ask"]]; t = p["text"]; sg = ""
        if spread == "zodiac":
            sg = T.sign(t.split(" ")[0] if t else "")
            if not sg: return "ignored", "no sign given"
            t = f"What's ahead for {sg}?"
        elif spread == "match":
            two = [T.sign(x) for x in re.findall(r"[A-Za-z]{3,}", t)]; two = [x for x in two if x][:2]
            if len(two) < 2: return "ignored", "needs two signs"
            sg = " ".join(two); t = f"Are {two[0]} and {two[1]} a good match?"
        words_ = bool(t) and spread not in ("zodiac", "match"); t = t or usual
        if len(re.sub(r"\W", "", t)) < 3: return "ignored", "too short"
        if words_: topic = pick_topic(t, topic)
        if words_ and spread == "one" and re.search(r"\bex\b|\bex-?(?:boyfriend|girlfriend|husband|wife)\b", t, re.I): spread, topic = "ex", "love"
        elif words_ and spread == "one" and re.match(r"(?:will|should|is|are|am|do|does|did|can|could|would|has|have)\b", t, re.I): spread = "yesno" if len(t) < 60 else "ppf"
        verdict, why = screen(t) if words_ else ("ready", "")
        if not boss and verdict != "help":
            last = s.mem.q("SELECT at FROM questions WHERE who=? AND source=? AND status NOT IN ('rejected') ORDER BY at DESC LIMIT 1", who, source)
            if last and now - last[0]["at"] < s.S["cooldown_minutes"] * 60: return "cooldown", "asked a little while ago"
            if len(s.waiting()) >= s.S["queue_limit"]: return "full", "the waiting room is full"
            key = " ".join(sorted(set(plain(t).split()))); recent = s.mem.q("SELECT text, who FROM questions WHERE at>? AND status!='rejected'", now - 3600)
            if words_ and any(" ".join(sorted(set(plain(r["text"]).split()))) == key for r in recent): return "duplicate", "somebody just asked that"
        nm = speak_name(name); status = {"reject": "rejected"}.get(verdict, verdict)
        if status in ("ready", "care") and s.S["viewers"] == "approve" and not boss: status, why = "hold", why or "every question waits for you"
        if boss and status == "hold": status = "ready"
        s.mem.do("INSERT INTO questions(who, name, text, ask, spread, topic, sign, source, status, why, at) VALUES(?,?,?,?,?,?,?,?,?,?,?)", str(who)[:80], nm or "", t, p["ask"], spread, topic, sg, source, status, why, now)
        if status == "help": s.mem.say("A viewer's message needs a person to look at it now. It's on the dashboard, and it won't go on air.")
        elif status != "rejected": s.mem.say(f"{nm or 'A viewer'} asked for {p['ask']}" + ("" if status == "ready" else f" ({status}: {why})"))
        return status, why

    def judge(s, n, to):
        r = s.mem.q("SELECT * FROM questions WHERE n=?", n)
        if not r: return "That question isn't there any more."
        if to == "approved":
            if r[0]["status"] == "help": return "That one stays off the air. Please reach out to them yourself, away from the show."
            s.mem.do("UPDATE questions SET status='ready', why='' WHERE n=?", n)
        elif to == "care": s.mem.do("UPDATE questions SET status='care' WHERE n=? AND status!='help'", n)
        elif to == "first": s.mem.do("UPDATE questions SET at=(SELECT MIN(at) FROM questions WHERE status IN ('ready','care'))-1 WHERE n=?", n)
        else: s.mem.do("UPDATE questions SET status='rejected', done=? WHERE n=?", time.time(), n)
        return ""

    def tidy(s):
        """Questions nobody got to don't wait for ever, and what people typed isn't kept longer than the show needs it."""
        now = time.time(); s.mem.do("UPDATE questions SET status='expired', done=? WHERE status IN ('ready','care') AND at<?", now, now - 3 * 3600); s.mem.do("UPDATE questions SET text='', who='' WHERE at<? AND status!='help'", now - 7 * 86400); s.mem.do("UPDATE questions SET text='', who='' WHERE at<?", now - 30 * 86400)


# ---------------------------------------------------------------- YouTube chat. The same free way Omar reads it, and the same key works for both
YT = os.environ.get("LINDA_YT", "https://www.googleapis.com/youtube/v3"); CHAT = {"status": "off", "units": 0, "day": ""}; channels, searched = {}, [0.]


def yt(path, units=1, **q):
    day = time.strftime("%Y-%m-%d")
    if CHAT["day"] != day: CHAT.update(day=day, units=0)
    CHAT["units"] += units
    with urllib.request.urlopen(f"{YT}/{path}?{urllib.parse.urlencode(q)}", timeout=20) as r: return json.load(r)


def live_chat(ids, key):
    for v in yt("videos", part="liveStreamingDetails", id=",".join(ids[:50]), key=key).get("items", []) if ids else []:
        d = v.get("liveStreamingDetails") or {}
        if d.get("activeLiveChatId") and not d.get("actualEndTime") and (d.get("actualStartTime") or len(ids) == 1): return d["activeLiveChatId"]


def find_live(link, key):
    m = re.search(r"(?:v=|youtu\.be/|/live/)([\w-]{11})", link); hit = live_chat([m[1]], key) if m else None
    if hit: return hit
    if link not in channels:
        m = re.search(r"channel/(UC[\w-]{22})|@([\w.-]+)", link)
        if not m: raise ValueError("chat_channel in settings.json isn't a YouTube channel")
        I = yt("channels", part="contentDetails", key=key, **({"id": m[1]} if m[1] else {"forHandle": "@" + m[2]})).get("items", [])
        if not I: raise ValueError("that YouTube channel wasn't found")
        channels[link] = (I[0]["id"], I[0]["contentDetails"]["relatedPlaylists"]["uploads"])
    cid, ups = channels[link]
    try: hit = live_chat([x["contentDetails"]["videoId"] for x in yt("playlistItems", part="contentDetails", playlistId=ups, maxResults=25, key=key).get("items", [])], key)
    except urllib.error.HTTPError as e:
        if e.code != 404: raise
    if not hit and time.time() - searched[0] > 1200: searched[0] = time.time(); hit = live_chat([x["id"]["videoId"] for x in yt("search", part="id", channelId=cid, eventType="live", type="video", maxResults=5, key=key).get("items", [])], key)
    return hit


def listen(room, S, on_air, stop=None):
    """Runs for as long as the show does. Spends nothing from YouTube's free allowance while another show has the channel."""
    chat = page = None; done = collections.deque(maxlen=800); stop = stop or threading.Event()
    while not stop.is_set():
        key = os.environ.get("YOUTUBE_KEY"); wait = 5
        if not key or S["viewers"] == "off": CHAT["status"] = "off: add a YouTube key on the dashboard" if not key else "off in the settings"; chat = None
        elif not on_air(): CHAT["status"] = "ready. She reads the chat while her show is on"; chat = None
        else:
            try:
                if not chat:
                    chat = find_live(S["chat_channel"], key); page = None
                    if not chat: CHAT["status"] = "the channel has no live video with chat right now"; wait = 120
                if chat:
                    d = yt("liveChat/messages", units=5, liveChatId=chat, part="snippet,authorDetails", maxResults=200, key=key, **({"pageToken": page} if page else {})); page = d.get("nextPageToken")
                    for m in d.get("items", []):
                        try: age = time.time() - calendar.timegm(time.strptime(m["snippet"]["publishedAt"][:19], "%Y-%m-%dT%H:%M:%S"))
                        except (KeyError, ValueError): continue
                        if m["snippet"].get("type") == "textMessageEvent" and m["id"] not in done and age < 300: done.append(m["id"]); a = m["authorDetails"]; room.submit(a.get("channelId", "?"), a.get("displayName", ""), m["snippet"].get("displayMessage", ""))
                    CHAT["status"] = "listening"; wait = max(12 if CHAT["units"] < 4000 else 45, d.get("pollingIntervalMillis", 0) / 1000)
                    if d.get("offlineAt"): chat = None
            except urllib.error.HTTPError as e:
                b = e.read().decode(errors="replace").lower(); chat = None; CHAT["status"] = "YouTube said no: " + ("today's free allowance is used up" if "quota" in b else "turn on YouTube Data API v3 for this key" if "has not been used" in b or "accessnotconfigured" in b else "the key is wrong" if "api key not valid" in b or "badrequest" in b else f"error {e.code}"); wait = 600 if "quota" in b else 60
            except ValueError as e: chat = None; CHAT["status"] = str(e); wait = 120
            except Exception: chat = None; CHAT["status"] = "no connection to YouTube, trying again"; wait = 60
        stop.wait(wait)


WEB = {"status": "off"}
def mailbox(room, S, on_air, stop=None):
    """Questions from the website's box, when there is one."""
    stop = stop or threading.Event()
    while not stop.is_set():
        wait = 10
        if not S["web_questions"] or S["viewers"] == "off": WEB["status"] = "off"; wait = 30
        elif on_air():
            try:
                r = urllib.request.Request(S["web_questions"], json.dumps({"take": True}).encode(), {"content-type": "application/json", "x-linda-key": os.environ.get("LINDA_WEB_KEY", "")})
                with urllib.request.urlopen(r, timeout=20) as f: L = json.load(f).get("questions", [])
                for q in L[:20]: room.submit("web-" + str(q.get("who", "")), str(q.get("name", "")), str(q.get("text", "")), "web")
                WEB["status"] = "listening"; wait = 15
            except Exception as e: WEB["status"] = f"can't reach the website's question box ({type(e).__name__})"; wait = 90
        stop.wait(wait)
