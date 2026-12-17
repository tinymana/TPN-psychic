"""Reads the show's script files, checks them, and turns them into what the studio plays.

A script is a plain text file, so anybody can write one:

    kind: reading
    title: Denise and the ex
    viewer: Denise from Tampa | Will my ex come back? | letter
    spread: ex
    topic: love
    cards: tower, cups-4 r, sun
    memory: Denise from Tampa was told not to text him

    LINDA (warm; look=cam; act=lean): Darling, let me ask you something.
    * beat 1.5
    * shuffle 3.5
    * deal
    * reveal 1
    LINDA (shocked; look=cards; card=1): Oh.

r after a card means it's upside down. Every reading by the show itself is drawn by the engine first and written second."""
import hashlib, os, re
from . import tarot as T
KINDS = {"opening": "Deh Card Don't Lie", "welcome": "Good Evening", "collective": "The Collective Reading", "reading": "Deh Card Don't Lie", "cheating": "Is He Cheating?", "ball": "The Crystal Ball", "exfiles": "The Ex Files", "redflags": "Spiritual Red Flags", "zodiac": "The Zodiac Report", "thinking": "Who Is Thinking About You?",
         "letters": "Dear Miss Linda", "lust": "Love or Lust?", "vibes": "Bad Vibes", "midnight": "The Midnight Reading", "dream": "What Does Your Dream Mean?", "cookie": "Fortune Cookie Friday", "retrograde": "Mercury in Retrograde", "spirits": "The Spirits Have Spoken", "care": "A Word from Miss Linda", "bumper": "Bumper"}
WHO = ("linda", "announcer")
MOODS = ("plain", "warm", "grand", "suspicious", "stern", "offended", "whisper", "laugh", "shocked", "gossip", "dry", "tender")
LOOKS = ("cam", "cards", "ball", "phone", "candle", "up", "left", "right", "deck")
ACTS = ("lean", "camlean", "glance", "gasp", "laugh", "judge", "point", "gesture", "shrug", "tap", "clutch", "fan", "summon", "wave", "facepalm", "shake", "nod", "cross")
SFX = ("bell", "chime", "sting", "thunder", "harp", "static", "drum", "creak", "whoosh", "crack")
CUES = {"beat": 1., "shuffle": 3.6, "deal": 0., "reveal": 1.9, "clear": .9, "ball": .5, "candle": .2, "phone": .6, "lights": .2, "sfx": 0., "zodiac": .5, "cookie": 1.5, "question": 0.}
SIZES = ("", "full")


class Bad(ValueError): pass


SAY = [(r"\bTPN\b", "T P N"), (r"\b[Dd]eh card\b", lambda m: m[0][0] + "eh card"), (r"\$(\d[\d,]*)", lambda m: m[1] + (" dollar" if m[1] == "1" else " dollars")), (r"\bTV\b", "T V"), (r"(\d)\s?%", r"\1 percent"), (r"\bA\.M\.", "A M"), (r"\bP\.M\.", "P M"), (r"\bHmm+\b", "Hmm"), (r"\bK\b(?=[.,?!])", "kay"), (r"\s*\.\.\.\s*", "... "), (r"[“”\"*_]", ""), (r"\s+", " ")]


def say(t):
    for a, b in SAY: t = re.sub(a, b, t)
    return t.strip()


def cue_len(l, seg):
    """How long a cue holds the show up. studio/src/main.js uses the same numbers."""
    k, a = l["do"], str(l.get("arg") or "")
    if k == "beat": return float(a or 1)
    if k == "shuffle": return float(a or 3.6)
    if k == "deal": return .7 + .42 * len(seg.get("cards") or [])
    if k == "phone": return {"ring": 2.4, "pickup": .9, "hangup": .7}.get(a.split(" ")[0], .3)
    return CUES[k]


def finish(seg, where="script"):
    """Checks a segment and fills in what the studio needs. Raises Bad with a plain reason."""
    def no(m): raise Bad(f"{where}: {m}")
    if seg.get("kind") not in KINDS: no(f"unknown kind '{seg.get('kind')}'")
    seg["title"] = (seg.get("title") or KINDS[seg["kind"]]).strip(); C = seg.setdefault("cards", []); seg.setdefault("spread", ""); seg.setdefault("topic", "")
    for c in C:
        if c["id"] not in T.CARD: no(f"there is no card called '{c['id']}'")
        c["name"] = T.CARD[c["id"]]["name"]; c["rev"] = bool(c.get("rev"))
    if len({c["id"] for c in C}) != len(C): no("the same card was dealt twice")
    if seg["spread"]:
        if seg["spread"] not in T.SPREADS: no(f"unknown spread '{seg['spread']}'")
        P = T.SPREADS[seg["spread"]][1]
        if P and len(P) != len(C): no(f"{T.SPREADS[seg['spread']][0]} takes {len(P)} cards, and this has {len(C)}")
        for c, p in zip(C, P or [c.get("pos", "") for c in C]): c.setdefault("pos", p)
    n, up = 0, set()
    for l in seg["lines"]:
        w = l["who"]
        if w == "do":
            if l["do"] not in CUES: no(f"unknown cue '{l['do']}'")
            if l["do"] == "reveal":
                if not str(l["arg"]).isdigit() or not 1 <= int(l["arg"]) <= len(C): no(f"there is no card number {l['arg']} to turn over")
                up.add(int(l["arg"]))
            if l["do"] == "clear": up = set()
            if l["do"] == "sfx" and l["arg"] not in SFX: no(f"unknown sound '{l['arg']}'")
            if l["do"] == "zodiac" and l["arg"].split(" ")[0] not in T.SIGN: no(f"unknown sign '{l['arg']}'")
            continue
        n += 1
        if w not in WHO: no(f"unknown speaker '{w}'")
        if l.get("mood", "plain") not in MOODS: no(f"unknown mood '{l.get('mood')}' at '{l['text'][:40]}'")
        l.setdefault("mood", "plain"); l.setdefault("look", "cam")
        if l["look"] not in LOOKS: no(f"unknown look '{l['look']}' at '{l['text'][:40]}'")
        if l.get("act") and l["act"] not in ACTS: no(f"unknown act '{l['act']}' at '{l['text'][:40]}'")
        if l.get("card"):
            l["card"] = int(l["card"])
            if l["card"] not in up: no(f"card {l['card']} is talked about before it's turned over, at '{l['text'][:40]}'")
        if not l["text"].strip(): no("an empty line")
        if l["text"].strip() == "...": l["dur"] = 2.2; l["silent"] = True
        else: l["say"] = say(l["text"])
    if not n: no("nobody says anything")
    for k in ("memory", "gag"): seg.setdefault(k, [])
    if not seg.get("id"): seg["id"] = seg["kind"] + "-" + hashlib.sha1("|".join(l.get("text", l.get("arg", "")) for l in seg["lines"]).encode()).hexdigest()[:10]
    return seg


def cards(t): return [{"id": p.split()[0], "rev": p.split()[1:] == ["r"]} for p in (x.strip() for x in t.split(",")) if p]


def parse(text, where="script"):
    seg = {"lines": []}
    for no, raw in enumerate(text.splitlines(), 1):
        s = raw.strip(); at = f"{where}, line {no}"
        if not s or s.startswith("#"): continue
        if m := re.match(r"\* (\w+)\s*(.*)", s): seg["lines"].append({"who": "do", "do": m[1], "arg": m[2]})
        elif m := re.match(r"([A-Z]+) \(([^)]*)\): (.*)", s):
            l = {"who": m[1].lower(), "text": m[3]}
            for i, p in enumerate(x.strip() for x in m[2].split(";")):
                if i == 0: l["mood"] = p
                elif "=" in p: k, _, v = p.partition("="); l[k] = v
                else: raise Bad(f"{at}: can't read '{p}'")
            seg["lines"].append(l)
        elif not seg["lines"] and (m := re.match(r"(\w+):\s*(.*)", s)):
            k, v = m[1], m[2]
            if k == "memory": seg.setdefault(k, []).append(v)
            elif k == "gag": seg[k] = [x.strip() for x in v.split(",")]
            elif k == "cards": seg[k] = cards(v)
            elif k == "viewer": n, q, src = ([x.strip() for x in v.split("|")] + ["", ""])[:3]; seg[k] = {"name": n, "text": q, "from": src or "letter"}
            else: seg[k] = v
        else: raise Bad(f"{at}: can't read '{s[:50]}'")
    return finish(seg, where)


def load(path):
    with open(path, encoding="utf-8") as f: seg = parse(f.read(), os.path.basename(path))
    seg["file"] = os.path.basename(path); return seg


def folder(d): return [load(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith(".txt")] if os.path.isdir(d) else []
