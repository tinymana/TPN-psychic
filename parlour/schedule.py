"""Builds each half hour. The first ever is the pilot, as written. After that every block follows the shape of the show, filled with whatever is newest or has rested longest.

    00:00 opening   00:30 welcome   02:00 collective reading   05:00 readings   11:00 story   14:00 zodiac   18:00 readings   23:00 crystal ball   26:00 red flags and friends   28:00 a last reading   29:30 good night and bumper

Real viewers push in anywhere after the welcome, and the invented letters make room for them."""
import random, time
from . import compose, script
STORY = ("exfiles", "cheating", "dream", "thinking"); SMALL = ("redflags", "vibes", "retrograde"); TAGS = ("Deh card don’t lie, darling. People do.", "Seventy-eight cards. One opinion.", "The spirits would like a word.", "She knew you’d still be here.", "Somewhere, Winston owes forty-three dollars.", "Put the phone down.")


def length(seg, dur):
    """Seconds on screen. dur gives each line's recorded length, or None."""
    k = seg["kind"]; t = {"opening": 10, "bumper": 12, "welcome": 1.2}.get(k, 4.6)
    if k == "bumper": return t
    for l in seg["lines"]: t += script.cue_len(l, seg) if l["who"] == "do" else .36 + (dur(l) or l.get("dur") or len(l.get("say", "")) / 14.2)
    return t


def bumper(nxt, rng): return {"id": "bumper", "kind": "bumper", "title": "Bumper", "lines": [], "cards": [], "spread": "", "tag": rng.choice(TAGS), "next": nxt}
def pilot(segs): return [r["body"] for r in sorted((r for r in segs if r["origin"] == "pilot"), key=lambda r: r["body"]["file"])]


def shape(now, rng):
    """The kinds for one block, in order, for this time of day."""
    lt = time.localtime(now); late = lt.tm_hour >= 22 or lt.tm_hour < 4; friday = lt.tm_wday == 4; st = list(rng.sample(STORY, 2)); sm = list(rng.sample(SMALL, 2))
    if friday: sm[0] = "cookie"
    L = ["opening", "welcome", "collective", "reading", "letters", st[0], "zodiac", "letters", "lust" if rng.random() < .5 else "reading", "ball", sm[0], st[1], sm[1], "midnight" if late else "reading", "spirits"]; return L


def block(segs, minutes, dur, S, mem, rng=None, now=None, make=None):
    """segs: rows from memory. Returns the block as a list of segments. Anything the shelf can't cover is dealt fresh from the deck and the line banks."""
    rng, now = rng or random.Random(), now or time.time(); used, out, total, target = set(), [], 12., minutes * 60.; make = make or (lambda k: compose.make(k, mem, S, rng)); rest = S["rerun_rest_hours"] * 3600
    def shelf(k):
        c = [r for r in segs if r["kind"] == k and r["id"] not in used and r["body"]["id"] not in used and (not r["aired"] or now - r["last"] > rest)]
        new = [r for r in c if not r["aired"]]
        if new: return min(new, key=lambda r: (r["origin"] != "claude", r["made"]))["body"]
        return min(c, key=lambda r: r["last"])["body"] if c and (k in ("opening", "welcome") or k not in compose.MAKE or rng.random() < .4) else None
    L = shape(now, rng); must = {"opening", "welcome", "collective", "zodiac", "ball", "spirits"}; plan = []
    for k in L:
        s = shelf(k) or (make(k) if k in compose.MAKE else None)
        if s is None and k in ("opening", "welcome"): c = [r for r in segs if r["kind"] == k]; s = min(c, key=lambda r: r["last"])["body"] if c else None
        if s: used.add(s["id"]); plan.append((k, s, length(s, dur)))
    total += sum(x[2] for x in plan)
    while total > target + 45:                                                              # too long: the least needed goes first
        i = next((i for i in range(len(plan) - 1, -1, -1) if plan[i][0] not in must), None)
        if i is None: break
        total -= plan.pop(i)[2]
    extra = 0
    while total < target - 60 and extra < 40:                                               # too short: more letters, spread out
        k = rng.choice(("letters", "reading", "letters", "thinking", "retrograde", "vibes", "dream", "redflags", "cheating") if extra < 14 else ("letters", "reading")); extra += 1
        if k not in ("letters", "reading") and any(p[0] == k for p in plan): continue
        s = shelf(k) or make(k); n = length(s, dur)
        if s["id"] in used or total + n > target + 45: continue
        used.add(s["id"]); i = rng.randrange(3, len(plan)); plan.insert(i, (k, s, n)); total += n
    for i in range(3, len(plan) - 1):                                                       # no two of a kind together
        if plan[i][1]["kind"] == plan[i - 1][1]["kind"]:
            j = next((j for j in range(i + 1, len(plan) - 1) if plan[j][1]["kind"] != plan[i][1]["kind"]), None)
            if j: plan[i], plan[j] = plan[j], plan[i]
    return [p[1] for p in plan]
