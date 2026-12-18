"""Deh Card Don't Lie on the streaming PC. Start it with START_LINDA, then point OBS at http://127.0.0.1:8012/studio/?obs
The producer's dashboard is at http://127.0.0.1:8012/ . It answers only to this PC."""
import collections, http.server, json, mimetypes, os, random, re, sys, threading, time, traceback, urllib.parse
from . import compose, memory as M, schedule, script, settings, tarot as T, viewers as V, voice, writer
S = settings.load(); PORT = int(os.environ.get("LINDA_PORT", "8012")); ROOT = settings.ROOT; SILENT = os.environ.get("LINDA_SILENT") == "1" or "--silent" in sys.argv
mem = booth = room = None; LOCK = threading.RLock(); QUEUE, DONE = [], collections.deque(maxlen=40); NOW = {"air": None, "at": 0, "seg": None, "block": 0}; PULSE = {"at": 0}; DESK = {"cam": None, "captions": bool(S["captions"]), "volume": 1.0, "cmd": 1, "act": "", "writing": True, "mode": S["mode"]}
public_keys = ("id", "kind", "title", "spread", "cards", "viewer", "asker", "tag", "next", "topic")


def spoken(l): return l["who"] != "do" and l.get("say") and not l.get("silent")
def dur(l): return None if SILENT or not spoken(l) else voice.length(voice.name(l))
def ready(seg): return SILENT or all(voice.length(voice.name(l)) or (booth and booth.gave_up(l)) for l in seg["lines"] if spoken(l))
def stand_by(): return [r for r in mem.segments() if ready(r["body"])]


def show_files():
    """Reads the episodes folder. A script with a mistake in it is reported and skipped; the rest carry on."""
    n = 0
    for origin in ("pilot", "shelf", "mine"):
        d = os.path.join(ROOT, "episodes", origin)
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if not f.endswith(".txt"): continue
            try: mem.add(script.load(os.path.join(d, f)), origin); n += 1
            except (script.Bad, OSError, UnicodeDecodeError) as e: mem.say(f"Skipped a script. {e}")
    return n


def lent(l): return voice.length(voice.name(l)) if spoken(l) else None
def deal():
    """Adds the next half hour to the queue."""
    with LOCK:
        segs = mem.segments(); P = schedule.pilot(segs); seen = {r["segment"] for r in mem.q("SELECT DISTINCT segment FROM airings")}; first = NOW["block"] == 0 and P and P[-1]["id"] not in seen; NOW["block"] += 1; k = f"{int(time.time())}-{NOW['block']}"
        if first: B = [s for s in P if s["id"] not in seen]
        else:
            B = schedule.block([r for r in segs if r["origin"] != "guest" and (SILENT or ready(r["body"]) or not r["aired"])], S["block_minutes"], dur, S, mem)
            for s in B:
                if not any(r["id"] == s["id"] for r in segs): mem.add(s, "bank")
        if not B: return False
        names = [schedule_label(s) for s in B if s["kind"] in ("collective", "zodiac", "ball", "exfiles", "cheating", "midnight", "cookie", "lust", "dream", "redflags")]; B = B + [schedule.bumper(list(dict.fromkeys(names))[:5], random.Random())]
        QUEUE.extend({"air": f"{k}-{i}", "seg": s} for i, s in enumerate(B)); mem.say(f"Dealt {'the pilot' if first else 'a new half hour'}: {len(B)} parts, about {sum(schedule.length(s, dur) for s in B) / 60:.0f} minutes"); want(); return True


def schedule_label(s): return script.KINDS[s["kind"]]


def want():
    """What to record, in the order it's needed."""
    if SILENT: return
    segs = [q["seg"] for q in sorted(QUEUE, key=lambda q: not q["seg"].get("asker"))] + [r["body"] for r in sorted(mem.segments(), key=lambda r: (r["aired"], r["made"])) if r["origin"] != "bank"]; seen, L = set(), []
    for s in segs:
        for l in s["lines"]:
            if spoken(l) and (n := voice.name(l)) not in seen: seen.add(n); L.append(l)
    kept = {r["id"] for r in mem.segments()}; booth.want(L, {voice.name(l) for q in QUEUE if q["seg"].get("id") not in kept for l in q["seg"]["lines"] if spoken(l)})


def give(item):
    s = item["seg"]; out = {k: s[k] for k in public_keys if k in s} | {"air": item["air"], "lines": [], "spreadName": T.SPREADS.get(s.get("spread") or "", ("",))[0]}
    if out.get("asker"): out["asker"] = "live"                                                # the page only needs to know that somebody's really there
    out["cards"] = [{**c, "mean": T.meaning(c)} for c in s.get("cards", [])]
    if s["kind"] == "zodiac" or any(l.get("do") == "zodiac" for l in s["lines"]): out["dates"] = T.SIGN
    for l in s["lines"]:
        x = dict(l)
        if spoken(l) and not SILENT and voice.length(voice.name(l)): x["voice"], x["dur"] = voice.name(l), voice.length(voice.name(l))
        out["lines"].append(x)
    return out


def after(air):
    """The next thing to play. Never waits: if the next part isn't recorded yet, something that is goes out instead."""
    with LOCK:
        if air and (k := next((i for i, q in enumerate(QUEUE) if q["air"] == air), None)) is not None: QUEUE[:k + 1] = [q for q in QUEUE[:k] if q["air"].startswith(("cue-", "guest-"))]          # something you asked for is never lost to a skip
        if not air and NOW["air"]:                                                          # the page was just opened again
            if PULSE["at"] and time.time() - PULSE["at"] > 600 and NOW["block"] > 1: QUEUE[:] = [q for q in QUEUE if q["seg"].get("asker")]      # back on the air after another show: start at the top
            elif QUEUE and QUEUE[0]["air"] == NOW["air"] and time.time() - NOW["at"] > 20: del QUEUE[0]
        if DESK["mode"] == "manual": return next((q for q in QUEUE if q["air"].startswith("cue-") and ready(q["seg"])), None) or standing_by()
        if len(QUEUE) < 5: deal()
        if not QUEUE: return None
        if ready(QUEUE[0]["seg"]): return QUEUE[0]
        live = {q["seg"]["id"] for q in QUEUE[:4]} | {DONE[-1]["id"] if DONE else ""}; spare = [r for r in stand_by() if r["kind"] not in ("opening", "welcome", "spirits") and not r["body"].get("asker") and r["id"] not in live]
        if spare:
            r = min(spare, key=lambda r: r["last"]); item = {"air": f"sub-{int(time.time() * 10)}", "seg": r["body"]}; QUEUE.insert(0, item); mem.say(f"'{QUEUE[1]['seg']['title']}' isn't recorded yet, so '{r['title']}' goes out first"); return item
        j = next((i for i, q in enumerate(QUEUE) if ready(q["seg"])), None)
        if DONE and j is not None and j < 6: QUEUE.insert(0, QUEUE.pop(j)); return QUEUE[0]
        # Everything recorded has been on lately. Go round again, longest ago first, rather than sit on a title card. A new part goes in as soon as it's recorded
        again = [r for r in stand_by() if r["kind"] not in ("opening", "welcome", "spirits") and not r["body"].get("asker")]
        if DONE and again: r = min(again, key=lambda r: r["last"]); QUEUE.insert(0, {"air": f"again-{int(time.time() * 10)}", "seg": r["body"]}); return QUEUE[0]
        return None


def standing_by():
    """Between parts in manual mode: the name of the show, and never an empty table."""
    return {"air": f"wait-{int(time.time() * 10)}", "seg": schedule.bumper([], random.Random())}


def aired(air):
    with LOCK:
        q = next((q for q in QUEUE if q["air"] == air), None)
        if not q or NOW["air"] == air: return
        NOW.update(air=air, at=time.time(), seg=q["seg"]); DONE.append({"live": bool(q["seg"].get("asker")), "id": q["seg"]["id"], "title": q["seg"]["title"], "kind": q["seg"]["kind"], "at": time.time()})
        if q["seg"]["kind"] != "bumper": mem.aired(q["seg"])
        if q.get("ask"): mem.do("UPDATE questions SET status='aired', done=? WHERE n=?", time.time(), q["ask"])


def insert(seg):
    """Puts a segment right after the one that's on."""
    with LOCK:
        k = next((i + 1 for i, q in enumerate(QUEUE) if q["air"] == NOW["air"]), 0); QUEUE.insert(k, {"air": f"cue-{int(time.time() * 10)}", "seg": seg}); want(); command("replan")


def command(a): DESK["cmd"] += 1; DESK["act"] = a


def unseen(): return sum(schedule.length(r["body"], dur) for r in mem.segments() if not r["aired"] and r["origin"] in ("claude", "pilot", "shelf", "mine") and ready(r["body"])) / 60


def seat(seg, n):
    """Finds a chair for a viewer's reading: straight after what's on, unless there have been several in a row. An invented letter gives up its place."""
    with LOCK:
        k = next((i + 1 for i, q in enumerate(QUEUE) if q["air"] == NOW["air"]), 0); row = 0
        for d in reversed(DONE):
            if not d.get("live"): break
            row += 1
        while k < len(QUEUE):
            q = QUEUE[k]["seg"]
            if q.get("asker"): row += 1
            elif row >= S["readings_in_a_row"]: row = 0
            elif q["kind"] == "welcome" or (k and QUEUE[k - 1]["seg"]["kind"] == "opening"): row = 0
            else: break
            k += 1
        QUEUE.insert(k, {"air": f"guest-{n}-{int(time.time() * 100)}", "seg": seg, "ask": n}); j = next((i for i in range(k + 1, len(QUEUE)) if QUEUE[i]["seg"]["kind"] in ("letters", "reading") and not QUEUE[i]["seg"].get("asker") and QUEUE[i]["air"] != NOW["air"]), None)
        if j is not None and len(QUEUE) > 6: del QUEUE[j]
        want(); command("replan")


def guests_loop():
    """Takes the next person from the waiting room, has their reading written, and seats them."""
    while True:
        time.sleep(1.5)
        try:
            coming = [q for q in QUEUE if q["seg"].get("asker") and q["air"] != NOW["air"]]
            if len(coming) >= 2 or not (on_air() or SILENT): continue
            r = mem.q("SELECT * FROM questions WHERE status IN ('ready','care') ORDER BY at LIMIT 1")
            if not r: room.tidy(); time.sleep(2); continue
            q = dict(r[0]); mem.do("UPDATE questions SET status='writing' WHERE n=?", q["n"]); was = q["status"]
            if writer.have_key() and S["writer"] != "off" and q["source"] != "producer":
                try:
                    v = writer.judge(S, mem, q["name"], q["text"])
                    if not v["name_ok"]: q["name"] = ""
                    if v["verdict"] == "danger": mem.do("UPDATE questions SET status='help', why=? WHERE n=?", v["reason"][:160], q["n"]); mem.say("A viewer's message needs a person to look at it now. It's on the dashboard, and it won't go on air."); continue
                    if v["verdict"] == "no": mem.do("UPDATE questions SET status='hold', why=? WHERE n=?", v["reason"][:160], q["n"]); continue
                    if v["verdict"] == "care": q["status"] = "care"
                except Exception as e: mem.say(f"The second look at a question didn't work, so it waits for you. {str(e)[:120]}"); mem.do("UPDATE questions SET status='hold', why='the second check was down' WHERE n=?", q["n"]); continue
            writer.STATE["doing"] = f"Writing {q['name'] or 'a viewer'}'s reading"; seg = writer.reading(S, mem, q); seg["asker"] = seg.get("asker") or q["who"] or "guest"; mem.add(seg, "guest"); mem.do("UPDATE questions SET status='made', name=?, segment=? WHERE n=?", q["name"], seg["id"], q["n"]); seat(seg, q["n"])
        except Exception as e: mem.say(f"A reading didn't work out: {str(e)[:160]}"); traceback.print_exc(); mem.do("UPDATE questions SET status='hold', why='something went wrong while writing it' WHERE status='writing'"); time.sleep(5)
        finally: writer.STATE["doing"] = ""


def on_air(): return time.time() - PULSE["at"] < 25


def write_one(kind="", topic=""):
    kind = kind or writer.choose(mem, random.Random()); writer.STATE["doing"] = f"Writing {script.KINDS[kind]}"
    for n in range(2):
        try: seg = writer.new(S, mem, kind, topic=topic); break
        except (script.Bad, ValueError, KeyError, StopIteration) as e: mem.say(f"Threw out a script for {script.KINDS[kind]}. {e}"); seg = None
    if seg: mem.add(seg, "claude"); mem.spent(0, 1); mem.say(f"New segment: {script.KINDS[kind]}, {seg['title']}"); want()
    return seg


def writing_loop():
    wait = 5
    while True:
        time.sleep(wait); wait = 20
        try:
            on = S["writer"] != "off" and writer.have_key() and DESK["writing"]; writer.STATE.update(on=on, doing="")
            if not on: continue
            req = mem.q("SELECT * FROM requests WHERE status='waiting' ORDER BY at LIMIT 1")
            if req:
                r = dict(req[0]); seg = write_one(r["kind"], r["topic"]); mem.do("UPDATE requests SET status=? WHERE n=?", "made" if seg else "failed", r["n"])
                if seg: insert(seg)
            elif mem.spent()[1] < S["new_segments_per_day"] and (SILENT or len(booth.q) < 60) and unseen() + (0 if SILENT or not booth.q else 10) < S["buffer_minutes"]: write_one()
            writer.STATE["note"] = ""
        except writer.Broke as e: writer.STATE["note"] = str(e); wait = 600
        except Exception as e: writer.STATE["note"] = str(e)[:200]; mem.say(f"The writers' room stopped for a minute. {str(e)[:160]}"); wait = 120
        finally: writer.STATE["doing"] = ""


def health():
    age = time.time() - PULSE["at"]; on = age < 8; p = PULSE if on else {}; warn = []
    if not on: warn.append("The studio page isn't open. Open it in OBS or a browser.")
    else:
        if p.get("fps", 30) < 20: warn.append(f"The picture is running at {p['fps']:.0f} frames a second. It should be near 30.")
        if p.get("audio") != "running": warn.append("The page has no sound yet. In OBS, turn on Control audio via OBS. In a browser, press Turn sound on.")
        elif time.time() - PULSE.get("heard", time.time()) > 25: warn.append("No sound for 25 seconds.")
        if p.get("err"): warn.append("The studio page reported a problem: " + p["err"][:160])
    if booth and "stopped" in booth.state: warn.append(booth.state)
    if mem.q("SELECT 1 FROM questions WHERE status='help' AND done=0 LIMIT 1"): warn.insert(0, "Somebody in the chat may be in danger. Their message is at the top of the waiting room. Please look at it now.")
    if writer.STATE["note"]: warn.append(writer.STATE["note"])
    return on, warn


def state():
    on, warn = health(); segs = mem.segments()
    return {"live": on, "warn": warn, "pulse": PULSE if on else None, "now": {"title": NOW["seg"]["title"], "kind": script.KINDS[NOW["seg"]["kind"]], "at": NOW["at"]} if NOW["seg"] else None, "desk": DESK, "silent": SILENT,
            "queue": [{"air": q["air"], "kind": script.KINDS[q["seg"]["kind"]], "title": q["seg"]["title"], "len": round(schedule.length(q["seg"], dur)), "ready": ready(q["seg"])} for q in QUEUE if q["air"] != NOW["air"]][:24],
            "shelf": sorted(({"id": r["id"], "kind": script.KINDS[r["kind"]], "title": r["title"], "origin": r["origin"], "aired": r["aired"], "last": r["last"], "ready": ready(r["body"]), "len": round(schedule.length(r["body"], dur))} for r in segs), key=lambda r: (r["kind"], r["title"])),
            "voice": "no voices in this mode" if SILENT else booth.state, "waiting": len(booth.q) if booth else 0, "unseen": round(unseen(), 1), "buffer": S["buffer_minutes"], "writer": {**writer.STATE, "key": writer.have_key(), "spent": round(mem.spent()[0], 3), "made": mem.spent()[1], "daily_usd": S["daily_usd"], "max": S["new_segments_per_day"]},
            "kinds": {k: v for k, v in script.KINDS.items() if k in writer.SIZE}, "requests": [dict(r) for r in mem.q("SELECT * FROM requests ORDER BY at DESC LIMIT 6")],
            "room": [dict(r) for r in mem.q("SELECT n, name, text, ask, source, status, why, at FROM questions WHERE (status IN ('help','hold','ready','care','writing','made') AND done=0) ORDER BY status='help' DESC, status='hold' DESC, at LIMIT 60")], "chat": V.CHAT["status"], "web": V.WEB["status"], "youtube": bool(os.environ.get("YOUTUBE_KEY")), "viewers": S["viewers"], "spreads": {k: v[0] for k, v in T.SPREADS.items()}, "deck": [{"id": c["id"], "name": c["name"]} for c in T.CARDS],
            "readings": [dict(r) | {"cards": [T.name(c) + (" (the running gag)" if c.get("gag") else "") for c in json.loads(r["cards"])], "spread": T.SPREADS.get(r["spread"], (r["spread"] or "Zodiac",))[0]} for r in mem.q("SELECT n, at, name, text, spread, cards FROM readings ORDER BY at DESC LIMIT 40")],
            "memory": [{"n": r["n"], "text": r["text"]} for r in mem.q("SELECT n, text FROM facts ORDER BY at DESC LIMIT 40")], "gags": [dict(r) | {"text": M.GAGS.get(r["name"], "")} for r in mem.q("SELECT * FROM gags ORDER BY uses DESC")], "log": [dict(r) for r in mem.q("SELECT at, text FROM log ORDER BY n DESC LIMIT 25")]}


def do(d):
    """The dashboard's buttons. Returns a message when something can't be done."""
    w = d.get("what")
    if w == "cam": DESK["cam"] = d.get("cam") if d.get("cam") in range(1, 8) else None
    elif w == "captions": DESK["captions"] = bool(d.get("on"))
    elif w == "volume": DESK["volume"] = min(1.5, max(0., float(d.get("to", 1))))
    elif w == "skip": command("skip")
    elif w == "reload": command("reload")
    elif w == "writing": DESK["writing"] = bool(d.get("on"))
    elif w == "play":
        r = next((r for r in mem.segments() if r["id"] == d.get("id")), None)
        if not r: return "That segment isn't there any more."
        if not ready(r["body"]): return "That one isn't recorded yet. It plays as soon as it is."
        insert(r["body"])
    elif w == "drop":
        with LOCK: QUEUE[:] = [q for q in QUEUE if q["air"] != d.get("air") or q["air"] == NOW["air"]]
        command("replan")
    elif w == "retire": mem.do("UPDATE segments SET off=1 WHERE id=?", d.get("id")); QUEUE[:] = [q for q in QUEUE if q["seg"]["id"] != d.get("id") or q["air"] == NOW["air"]]
    elif w == "topic":
        t = re.sub(r"\s+", " ", str(d.get("topic", ""))).strip()[:120]
        if d.get("kind") not in writer.SIZE: return "Pick a segment."
        if not writer.have_key():
            if d["kind"] not in compose.MAKE: return "Writing that one needs a Claude key in the .env file."
            seg = compose.make(d["kind"], mem, S); mem.add(seg, "bank"); insert(seg); return ""
        mem.do("INSERT INTO requests(what, kind, topic, status, at) VALUES('new',?,?,'waiting',?)", d["kind"], t, time.time())
    elif w == "mode": DESK["mode"] = "manual" if d.get("to") == "manual" else "auto"; command("replan")
    elif w == "viewers":
        if d.get("to") in ("auto", "approve", "off"): S["viewers"] = d["to"]
    elif w == "judge": return room.judge(int(d.get("n", 0)), str(d.get("to", "")))
    elif w == "seen": mem.do("UPDATE questions SET done=? WHERE n=? AND status='help'", time.time(), int(d.get("n", 0)))
    elif w == "ask":
        st, why = room.submit("producer", str(d.get("name", "")), str(d.get("text", "")), "producer", boss=True); return "" if st in ("ready", "care") else f"That can't go on: {why}."
    elif w == "draw":                                                                       # the producer deals. Pick the cards, or leave it to the deck
        sp = d.get("spread"); ids = [x for x in d.get("cards", []) if x.get("id") in T.CARD]
        if sp not in T.SPREADS: return "Pick a spread."
        C = T.deal(sp, None, S["reversed_chance"])
        for c, x in zip(C, ids): c["id"], c["rev"] = x["id"], bool(x.get("rev"))
        if len({c["id"] for c in C}) != len(C):
            if len({x["id"] for x in ids}) != len(ids): return "Each card can only be dealt once."
            left = [c["id"] for c in T.CARDS if c["id"] not in {x["id"] for x in ids}]; random.SystemRandom().shuffle(left)
            for c in C[len(ids):]: c["id"] = left.pop()
        nm = V.clean(str(d.get("name", "")), 30) or "A friend of the show"; t = V.clean(str(d.get("text", "")), 200) or "What do the cards have for me?"
        seg = compose.reading(mem, {"name": nm, "text": t, "spread": sp, "topic": V.pick_topic(t, "growth"), "source": "producer", "status": "ready", "who": ""}, S, cards=C); seg["asker"] = "producer"; mem.add(seg, "guest"); insert(seg)
    elif w == "key":
        k = str(d.get("key", "")).strip()
        if not re.fullmatch(r"[\w-]{30,60}", k): return "That doesn't look like a YouTube key."
        settings.keep("YOUTUBE_KEY", k); V.CHAT["status"] = "checking"
    elif w == "forget": mem.do("DELETE FROM facts WHERE n=?", int(d.get("n", 0)))
    else: return "Unknown button."
    return ""


def pulse(d):
    keep = {k: d.get(k) for k in ("air", "id", "t", "dur", "fps", "level", "audio", "cam", "ready", "obs", "err")}; now = time.time()
    if (keep["level"] or 0) > .004 or "heard" not in PULSE: PULSE["heard"] = now
    PULSE.update(keep, at=now); return {"cam": DESK["cam"], "captions": DESK["captions"] or SILENT, "volume": DESK["volume"], "cmd": DESK["cmd"], "act": DESK["act"], "desk": {"waiting": [r["name"] for r in room.waiting()][:12], "open": S["viewers"] != "off" and V.CHAT["status"] == "listening"}}


TYPES = {".js": "text/javascript", ".glb": "model/gltf-binary", ".woff2": "font/woff2", ".webp": "image/webp", ".hdr": "application/octet-stream", ".mp3": "audio/mpeg"}
class Page(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(s, *a): pass

    def send(s, code, body, kind="application/json; charset=utf-8", keep=False):
        if isinstance(body, (dict, list)): body = json.dumps(body, ensure_ascii=False).encode()
        s.send_response(code); s.send_header("Content-Type", kind); s.send_header("Content-Length", str(len(body))); s.send_header("Cache-Control", "max-age=86400" if keep else "no-cache"); s.end_headers()
        try: s.wfile.write(body)
        except OSError: s.close_connection = True

    def ours(s): return (s.headers.get("Host") or "").rsplit(":", 1)[0] in ("127.0.0.1", "localhost")

    def do_GET(s):
        u = urllib.parse.urlsplit(s.path); p = urllib.parse.unquote(u.path)
        if not s.ours(): return s.send(403, {"error": "this page only answers on this computer"})
        try:
            if p == "/health": return s.send(200, {"ok": True, "show": "linda", "ready": len(stand_by()), "now": NOW["seg"]["title"] if NOW["seg"] else "", "voice": booth.state if booth else "", "waiting": len(booth.q) if booth else 0, "writer": writer.STATE["on"]})
            if p == "/api/state": return s.send(200, state())
            if p == "/api/next":
                q = after(urllib.parse.parse_qs(u.query).get("after", [""])[0]); left = len(booth.q) if booth else 0
                return s.send(200, {"segment": give(q)} if q else {"segment": None, "why": f"Recording the first lines ({left} to go)" if left else "Getting the show ready"})
        except Exception as e: traceback.print_exc(); return s.send(500, {"error": str(e)[:200]})
        if m := re.fullmatch(r"/voice/([0-9a-f]{20})\.wav", p):
            try:
                with open(voice.path(m[1]), "rb") as f: return s.send(200, f.read(), "audio/wav", True)
            except OSError: return s.send(404, {"error": "not recorded"})
        if p == "/": f = os.path.join(ROOT, "parlour", "dashboard.html")
        else:
            f = os.path.realpath(os.path.join(ROOT, p.lstrip("/") + ("index.html" if p.endswith("/") else "")))
            if not f.startswith(os.path.realpath(os.path.join(ROOT, "studio")) + os.sep) or not os.path.isfile(f): return s.send(404, {"error": "not found"})
        with open(f, "rb") as h: s.send(200, h.read(), TYPES.get(os.path.splitext(f)[1]) or mimetypes.guess_type(f)[0] or "application/octet-stream")

    def do_POST(s):
        o = s.headers.get("Origin"); n = int(s.headers.get("Content-Length") or 0)
        if not s.ours() or (o and urllib.parse.urlsplit(o).hostname not in ("127.0.0.1", "localhost")) or "json" not in (s.headers.get("Content-Type") or "") or n > 20000: s.close_connection = True; return s.send(403, {"error": "no"})
        try:
            d = json.loads(s.rfile.read(n) or b"{}")
            if s.path == "/api/pulse": return s.send(200, pulse(d))
            if s.path == "/api/aired": aired(str(d.get("air", ""))); return s.send(200, {"ok": True})
            if s.path == "/api/do": m = do(d); return s.send(200, {"ok": not m, "message": m})
            s.send(404, {"error": "not found"})
        except Exception as e: traceback.print_exc(); s.send(500, {"error": str(e)[:200]})


class Server(http.server.ThreadingHTTPServer): daemon_threads = True; allow_reuse_address = os.name != "nt"


def setup():
    """Everything but the web server. The tests use it too."""
    global mem, booth, room
    mem = M.Memory(); room = V.Room(mem, S); mem.do("UPDATE questions SET status='ready' WHERE status IN ('writing','made')"); booth = None if SILENT else voice.Booth(); n = show_files(); want(); return n


def main():
    try: srv = Server(("127.0.0.1", PORT), Page)
    except OSError: print(f"Deh Card Don't Lie is already running at http://127.0.0.1:{PORT}/"); return
    n = setup(); mem.say(f"Miss Linda's parlour is open with {n} scripts." + (" Silent demo: captions, no voices." if SILENT else "")); [threading.Thread(target=f, args=a, daemon=True).start() for f, a in ((writing_loop, ()), (guests_loop, ()), (V.listen, (room, S, on_air)), (V.mailbox, (room, S, on_air)))]
    def sweep():
        while True:
            time.sleep(6 * 3600); old = time.time() - 2 * 86400; mem.do("DELETE FROM segments WHERE (origin='guest' AND made<?) OR (origin='bank' AND made<?)", old, old); mem.do("UPDATE readings SET text='', who='' WHERE at<?", time.time() - 7 * 86400); room.tidy(); voice.tidy({voice.name(l) for r in mem.segments() for l in r["body"]["lines"] if spoken(l)})
    threading.Thread(target=sweep, daemon=True).start()
    print(f"Producer's dashboard: http://127.0.0.1:{PORT}/\nFor OBS, a Browser source, 1920 x 1080: http://127.0.0.1:{PORT}/studio/?obs", flush=True); srv.serve_forever()


if __name__ == "__main__": main()
