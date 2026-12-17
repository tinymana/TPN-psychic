"""Builds a segment out of the deck and Miss Linda's stock of lines, with no AI and no cost. It's also what carries on when Claude is down, slow or over budget."""
import random, re, time
from . import lines as B, script, tarot as T, viewers as V


class Page:
    """A segment being written."""
    def __init__(s, mem, rng): s.mem, s.rng, s.L, s.gags = mem, rng, [], []
    def pick(s, bank, items, n=1): return s.mem.pick(bank, items, s.rng, n)
    def do(s, do, arg=""): s.L.append({"who": "do", "do": do, "arg": str(arg)}); return s
    def say(s, text, mood="plain", look="cam", act="", card=0):
        l = {"who": "linda", "text": text, "mood": mood, "look": look}
        if act: l["act"] = act
        if card: l["card"] = card
        s.L.append(l); return s
    def gag(s, *names):
        """Now and then, one of the running jokes. Each rests before it comes back."""
        if s.gags or s.rng.random() > .42: return s
        last = {r["name"]: r["last"] for r in s.mem.q("SELECT name, last FROM gags")}; ok = [g for g in (names or B.GAG) if g in B.GAG and time.time() - last.get(g, 0) > 5400]
        if not ok: return s
        g = min(ok, key=lambda g: (last.get(g, 0), s.rng.random())); t = s.pick("gag-" + g, B.GAG[g]); s.gags.append(g)
        if g == "candle": s.do("candle", "out").do("beat", 1.1).say(t, "suspicious").do("candle", "in")
        elif g == "winston": s.do("phone", "ring").say(t, "dry", "phone")
        else: s.say(t, {"interrupt": "offended", "timeout": "stern", "grandmother": "stern", "fees": "dry", "coworkers": "dry", "clyde": "gossip", "hank": "gossip", "lenny": "gossip"}.get(g, "gossip"), "up" if g == "interrupt" else "cam", {"interrupt": "shake", "clyde": "camlean", "timeout": "point"}.get(g, ""))
        return s
    def done(s, kind, **k): return script.finish({"kind": kind, "lines": s.L, "gag": s.gags, **k}, "the line banks")


def name_in(t, name): return t.replace("{name}", name) if name else t.replace(", {name}", "").replace("{name}, ", "").replace("{name}. ", "").replace("{name}", "darling")
def low(p): return p[0].lower() + p[1:] if not p.startswith(("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")) else p
def article(n): return n if n.startswith("The ") or " of " not in n or n == "Wheel of Fortune" else "the " + n
def put(t, n):
    n = article(n); n = "the " + n if n == "Wheel of Fortune" else n; return re.sub(r"(?<=[a-z] )\{card\}", n[0].lower() + n[1:] if n.startswith(("The ", "the ")) else n, t).replace("{card}", n[0].upper() + n[1:])
def tidy(t): t = t.strip(); return t if t[-1] in ".!?" else t + "."
def bad(c): return c["id"] in T.NO and not c.get("rev")


def turn(P, i, c, n, topic, ex=False):
    """Turns over card i and says what it is and what it means."""
    pos = c.get("pos") or ""; bank = ("first", B.FIRST) if i == 1 else ("last", B.LAST) if i == n else ("next", B.NEXT)
    if pos and n > 1: P.say(P.pick(*bank).replace("{pos}", pos).replace("{pos_l}", low(pos)), "plain", "cards")
    P.do("reveal", i); nm = T.CARD[c["id"]]["name"]
    if ex and c["id"] == "tower": P.do("beat", 1.2).say(P.pick("tower", B.TOWER), "dry", "cam", "judge", card=i)
    else:
        b = ("is-bad", B.IS_BAD) if bad(c) else ("is-rev", B.IS_REV) if c.get("rev") else ("is", B.IS)
        if bad(c): P.do("beat", .9)
        P.say(put(P.pick(*b), nm), "shocked" if bad(c) else "grand" if c["id"] in ("sun", "star", "world", "lovers", "cups-9", "cups-10") and not c.get("rev") else "plain", "cards", "gasp" if bad(c) else "", card=i)
    P.say(T.says(c, topic), "tender" if c["id"] == "swords-3" else P.rng.choice(("warm", "gossip", "dry", "plain", "stern", "suspicious")), "cam", P.rng.choice(("", "", "tap", "gesture", "lean")), card=i)


def reading(mem, q, S, rng=None, cards=None):
    """One viewer, one question, one spread. q is a row from the questions table, or the same shape."""
    rng = rng or random.Random(); P = Page(mem, rng); nm, topic, spread = q["name"], q["topic"] or "growth", q["spread"]; src = {"name": nm or "A mystery guest", "text": q["text"], "from": q["source"]}; meta = {"viewer": src, "asker": q.get("who") or src["name"], "topic": topic}
    again = nm and q.get("who") and mem.q("SELECT 1 FROM readings WHERE who=? AND at>? LIMIT 1", q["who"], time.time() - 30 * 86400); hello = P.pick("back", B.BACK) if again else P.pick("hello", B.HELLO) if nm else P.pick("hello-nobody", B.HELLO_NOBODY)
    if q["status"] == "care": return care(mem, nm, rng, q.get("who"))
    P.say(name_in(hello, nm), "warm", "cam", "wave" if rng.random() < .3 else "")
    if spread == "zodiac": return sign_for(P, q, meta, S)
    if spread == "match": return match(P, *q["sign"].split(" "), meta, S)
    P.do("question").say(name_in(P.pick("asked", B.ASKED), nm).replace("{q}", tidy(q["text"])), "plain", "cards")
    if spread == "ball": return ball(mem, rng, P, meta)
    if spread == "cookie": return cookie(mem, rng, P, meta)
    ex = spread == "ex"; P.do("beat", 2.2 if ex else 1.1).say(P.pick("react-" + (spread if spread in ("ex", "yesno") else topic), B.REACT[spread if spread in ("ex", "yesno") else topic]), "suspicious" if ex else "dry", "cam", "judge" if ex else "lean")
    D = cards or T.deal(spread, None, S["reversed_chance"], S["tower_for_exes"] if ex else 0.); P.say(P.pick("shuffle", B.SHUFFLE), "plain", "deck").do("shuffle", 4).do("deal"); n = len(D)
    show = range(1, n + 1) if n <= 7 else (1, 2, 5, 6, 10)
    for i in range(1, n + 1):
        if i in show: turn(P, i, D[i - 1], n, topic, ex)
        else: P.do("reveal", i)
        if i == 2 and n >= 3: P.gag()
    if spread == "yesno": P.say(P.pick("yn-" + T.answer(D[0]), B.YESNO[T.answer(D[0])]), "stern", "cam", "nod" if T.answer(D[0]) == "yes" else "shake", card=1)
    elif n > 1: P.say(T.together(D)[0], "warm", "cards", "point")
    P.say(name_in(P.pick("close", B.CLOSE), nm), "warm").do("clear"); return P.done("reading", title=f"A reading for {src['name']}", spread=spread, cards=D, memory=[f"{nm} came to the table and drew {', '.join(T.name(c) for c in D[:3])}."] if nm else [], **meta)


def care(mem, nm, rng, who=None):
    P = Page(mem, rng); k = P.pick("serious", [str(i) for i in range(len(B.SERIOUS))])
    for i, t in enumerate(B.SERIOUS[int(k)]): P.say(t.replace("{hi}", f"{nm}. " if nm else "Somebody asked me something tonight. ") if i == 0 else t, "tender", "cam")
    if P.L[0]["text"].startswith("Somebody"): P.L[0]["text"] = P.L[0]["text"].replace("I saw your question", "I saw the question")
    P.do("beat", 1.4); return P.done("care", title="A Word from Miss Linda", asker=who or "", viewer={"name": nm or "", "text": "", "from": "chat"})


def sign_for(P, q, meta, S):
    s = q["sign"]; D = T.deal("one", None, S["reversed_chance"]); D[0]["pos"] = s; P.say(P.pick("z-" + s, B.ZODIAC[s]), "gossip", "cam", "lean").do("shuffle", 3.2).do("deal").do("reveal", 1).do("zodiac", f"{s} {D[0]['id']}"); c = D[0]; P.say(put("{card}. ", T.name(c)) + T.says(c), "warm", "cam", "", 1).say(name_in(P.pick("close", B.CLOSE), q["name"]), "warm").do("clear")
    return P.done("reading", title=f"{s}, for {meta['viewer']['name']}", spread="one", cards=D, **{**meta, "viewer": {**meta["viewer"], "text": ""}})


def match(P, a, b, meta, S):
    P.do("question").say(P.pick("match-in", B.MATCH_IN).replace("{a}", a).replace("{b}", b), "suspicious").do("beat", 1.2).say(B.MATCH[tuple(sorted((T.ELEMENT[a], T.ELEMENT[b])))], "gossip", "cam", "gesture"); D = T.deal("triangle", None, S["reversed_chance"]); D[0]["pos"], D[1]["pos"], D[2]["pos"] = a, b, "The two of you"; P.do("shuffle", 3.6).do("deal")
    for i, c in enumerate(D, 1): turn(P, i, c, 3, "love")
    P.say(P.pick("lust", B.LUST), "grand", "cam", "fan").do("clear"); return P.done("lust", title=f"{a} and {b}", spread="triangle", cards=D, **{**meta, "topic": "love"})


# ---------------------------------------------------------------- the regular segments
def letter(mem, rng, S):
    P = Page(mem, rng); nm, q, spread, topic = P.pick("letters", B.LETTERS); seg = reading(mem, {"name": nm, "text": q, "spread": spread, "topic": topic, "source": "letter", "status": "ready", "who": ""}, S, rng); seg["kind"] = "letters" if rng.random() < .5 else "reading"; seg["asker"] = ""; seg["id"] = seg["id"].replace("reading", seg["kind"]); return seg


def collective(mem, rng, S):
    P = Page(mem, rng); D = T.deal("ppf", rng, S["reversed_chance"]); P.say(P.pick("coll-in", B.COLLECTIVE_IN), "warm", "cam", "gesture").say(P.pick("shuffle", B.SHUFFLE), "plain", "deck").do("shuffle", 4.5).do("deal")
    for i, c in enumerate(D, 1): turn(P, i, c, 3, ("growth", "love", "career")[i - 1])
    for t in T.together(D)[:2]: P.say(t, "warm", "cards", "point")
    P.gag(); P.say("That is for everybody. If it did not fit, it was for the person behind you.", "dry").do("clear"); return P.done("collective", title="Past, Present and Future", spread="ppf", cards=D, topic="growth", memory=[f"The collective reading was {', '.join(T.name(c) for c in D)}."])


def zodiac(mem, rng, S):
    """Twelve signs, twelve different cards from one shuffle."""
    P = Page(mem, rng); d = T.Deck(rng, S["reversed_chance"]); D = [{**c, "pos": s} for c, (s, _) in zip(d.draw(12), T.SIGNS)]; topics = [rng.choice(T.TOPICS) for _ in D]; P.say(P.pick("z-in", B.ZODIAC_IN), "grand", "cam", "gesture")
    for c, (s, _), t in zip(D, T.SIGNS, topics): P.do("zodiac", f"{s} {c['id']}").say(P.pick("z-" + s, B.ZODIAC[s]), rng.choice(("gossip", "dry", "stern", "warm")), "cam", rng.choice(("", "", "point", "shrug", "lean"))).say(T.says(c, t), "plain")
    P.say("That is your report. Same time tomorrow, same planets, different excuses.", "dry"); return P.done("zodiac", title="All twelve signs", cards=D, spread="", topic="growth")


def ball(mem, rng, P=None, meta=None, S=None):
    P = P or Page(mem, rng); n = 1 if meta else 2
    P.say(P.pick("ball-in", B.BALL_IN), "dry", "ball").do("ball", "on").do("beat", 1.2).say("Hmm.", "suspicious", "ball", "summon")
    for k, a, b in (P.pick("ball", B.BALL, n) if n > 1 else [P.pick("ball", B.BALL)]): P.do("ball", f"show {k}").say(a, "grand", "ball", "summon").do("beat", 1.6).say(b, "dry", "cam", "judge")
    if not meta and rng.random() < .6: P.do("ball", "static").say(P.pick("ball-off", B.BALL_OFF), "offended", "ball"); P.gags.append("ball")
    P.do("ball", "off"); 
    if meta: P.say(name_in(P.pick("close", B.CLOSE), meta["viewer"]["name"] if not meta["viewer"]["name"].startswith("A mystery") else ""), "warm")
    return P.done("ball", title=f"The ball, for {meta['viewer']['name']}" if meta else "The Crystal Ball", **(meta or {}))


def cookie(mem, rng, P=None, meta=None, S=None):
    P = P or Page(mem, rng); n = 1 if meta else 3
    if not meta: P.say("It is time for my cookies. I do not eat them. I grade them.", "dry", "cards")
    for a, b in (P.pick("cookies", B.COOKIES, n) if n > 1 else [P.pick("cookies", B.COOKIES)]): P.do("cookie", a).say(a, "grand", "cards").do("beat", 1.2).say(b, rng.choice(("dry", "offended", "stern")), "cam", rng.choice(("judge", "cross", "shrug")))
    P.say("And that is why you come to me, and not to a biscuit.", "stern"); return P.done("cookie", title=f"A cookie for {meta['viewer']['name']}" if meta else "Fortune Cookie Friday", **(meta or {}))


def listed(kind, bank, items, n, intro, outro, moods, acts=("", "point", "shrug", "lean", "gesture")):
    def make(mem, rng, S):
        P = Page(mem, rng); P.say(*rng.choice(intro))
        for i, t in enumerate(P.pick(bank, items, n)):
            P.say(t, rng.choice(moods), rng.choice(("cam", "cam", "right")), rng.choice(acts)); P.do("beat", .7)
            if i == 1: P.gag()
        P.say(*rng.choice(outro)); return P.done(kind, title=script.KINDS[kind])
    return make


redflags = listed("redflags", "flags", B.FLAGS, 5, [("Let us talk about red flags. You saw them. You said, oh look, bunting.", "stern"), ("Tonight's red flags. Get a pencil. Get two, and give one to your cousin.", "gossip")], [("If you laughed, he was in there somewhere.", "dry"), ("And if you are the flag, darling, it is not too late. Come down off the pole.", "warm")], ("gossip", "stern", "suspicious", "dry"))
vibes = listed("vibes", "vibes", B.VIBES, 5, [("Everyday things with bad vibes. I do not choose them. I only feel them.", "whisper"), ("I walked through your houses last night, in spirit, and I have notes.", "suspicious")], [("Open a window. Say good morning to the chair. That is usually enough.", "warm"), ("Sage will not help with the carpet.", "dry")], ("suspicious", "whisper", "dry", "gossip"))
retrograde = listed("retrograde", "retro", B.RETRO, 5, [("Did something small and stupid happen to you this week? Good. It was Mercury.", "gossip"), ("People say, Miss Linda, Mercury is not even in retrograde. And I say, that is what he wants you to think.", "suspicious", "cam", "camlean")], [("You are not clumsy, darling. You are being managed by a planet.", "warm")], ("gossip", "dry", "offended"))
thinking = listed("thinking", "thinking", B.THINKING, 4, [("Somebody is thinking about you right now. Let me see who. Hold still.", "grand", "up", "summon")], [("So call them. Or do not. But stand up straight, in case they are looking.", "warm")], ("gossip", "warm", "plain"), ("", "summon", "gesture", "lean"))


def dream(mem, rng, S):
    P = Page(mem, rng); P.say("Tell me your dreams. Not your goals. Your dreams. The stupid ones.", "warm")
    for who, (d, m) in zip(("A lady in Ohio writes:", "A gentleman who did not sign writes:", "And this one came on a napkin:"), P.pick("dreams", B.DREAMS, 3)): P.say(f"{who} I dreamed that {d}." if not d.startswith("My ") else f"{who} {d}.", "plain", "cards").do("beat", 1.3).say(m, rng.choice(("warm", "dry", "gossip")), "cam", rng.choice(("lean", "judge", "gesture")))
    P.say("Keep a notebook by the bed. And less cheese.", "stern"); return P.done("dream", title=script.KINDS["dream"])


def exfiles(mem, rng, S):
    P = Page(mem, rng); t, L = P.pick("exes", B.EXES); P.say("Open the Ex Files. Careful. That drawer sticks.", "gossip", "right")
    for i, x in enumerate(L): P.say(x, ("plain", "gossip", "dry", "warm", "tender")[min(i, 4)], "cam", ("", "lean", "judge", "gesture", "")[min(i, 4)]); P.do("beat", .8)
    return P.done("exfiles", title=t[0].upper() + t[1:], memory=[f"She told the story of {t}."], gag=["winston"] if "Winston" in t else []) if not P.gags else P.done("exfiles", title=t)


def midnight(mem, rng, S):
    P = Page(mem, rng); D = T.deal("truth", rng, .45); P.do("sfx", "thunder").say("Come closer. Turn down the lamp. This is the Midnight Reading.", "whisper", "cam", "camlean").do("beat", 1.4).say("What you know. What you suspect. And what you have been walking around, in the dark, with your arms out.", "whisper", "cards").do("shuffle", 5).do("deal")
    for i, c in enumerate(D, 1): P.say(c["pos"] + ".", "whisper", "cards").do("reveal", i).do("beat", 1).say(f"{T.name(c)}.", "whisper", "cards", "", i).say(T.says(c, "growth"), "tender" if i == 3 else "whisper", "cam", "", i)
    P.do("beat", 1.5).say(T.together(D)[0], "whisper", "cards").say("Leave the hall light on. Not for protection. For the bathroom.", "dry").do("clear"); return P.done("midnight", title="The Truth Spread", spread="truth", cards=D, topic="growth")


def cheating(mem, rng, S):
    CASES = [("Beverly in Dayton", "He says he is at the gym, but he comes home dry."), ("Corinne in Cleveland", "He has started folding his own laundry."), ("Patrice in Mobile", "He bought me flowers and it was not a holiday."), ("Somebody in Spokane", "He smiles at his phone and then he looks at the dog.")]
    P = Page(mem, rng); nm, q = P.pick("cheating", CASES); D = T.deal("redflag", rng, S["reversed_chance"]); P.say("Is he cheating? Before we begin. I do not know the man, the cards do not know the man, and nobody is guilty on this show.", "stern").do("question").say(f"{nm} says: {q}", "plain", "cards").do("beat", 1.8).say("Hm. That could be something. It could also be nothing in a nice shirt.", "suspicious", "cam", "judge").do("shuffle", 4).do("deal")
    for i, c in enumerate(D, 1): turn(P, i, c, 3, "love")
    P.say("The cards cannot tell you what he did. They can tell you that you are lying awake. So ask him. In the daytime. With the television off.", "tender").say("And if the answer comes back too fast, or too long, you will know more than I do.", "warm").do("clear"); return P.done("cheating", title=script.KINDS["cheating"], spread="redflag", cards=D, topic="love", viewer={"name": nm, "text": q, "from": "letter"})


def lust(mem, rng, S): a, b = rng.sample(list(T.SIGN), 2); P = Page(mem, rng); P.say("Love or lust? People ask me as if there is a wall between them. It is more of a curtain.", "gossip"); s = match(P, a, b, {}, S); return s


def spirits(mem, rng, S):
    P = Page(mem, rng); P.say(P.pick("sp-in", B.SPIRITS_IN), "grand", "up")
    for t in P.pick("spirits", B.SPIRITS, 4): P.say(t, rng.choice(("plain", "warm", "dry")), rng.choice(("cam", "cam", "up"))); P.do("beat", .6)
    P.gag(); P.say(P.pick("goodnight", B.GOODNIGHT), "warm", "cam", "wave"); return P.done("spirits", title=script.KINDS["spirits"])


MAKE = {"collective": collective, "reading": letter, "letters": letter, "cheating": cheating, "ball": lambda m, r, S: ball(m, r), "exfiles": exfiles, "redflags": redflags, "zodiac": zodiac, "thinking": thinking, "lust": lust, "vibes": vibes, "midnight": midnight, "dream": dream, "cookie": lambda m, r, S: cookie(m, r), "retrograde": retrograde, "spirits": spirits}
def make(kind, mem, S, rng=None): return MAKE[kind](mem, rng or random.Random(), S)
