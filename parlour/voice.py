"""Keeps every line of the show recorded. Lines are named by their words, so nothing is ever recorded twice."""
import collections, hashlib, json, os, subprocess, sys, threading, time, wave
from . import settings
DIR = os.path.join(settings.HOME, "voice"); HERE = os.path.dirname(os.path.abspath(__file__)); IDLE = 60; QUIET = {"creationflags": 0x08000000} if os.name == "nt" else {}


def version(who):
    p = os.path.join(HERE, "voices", who + "_ref.wav")
    try: return f"{os.path.getsize(p)}"
    except OSError: return "stand-in"


def name(l): return hashlib.sha1(f"{version(l['who'])}|{l['who']}|{l['mood']}|{l['say']}".encode()).hexdigest()[:20]
def path(n): p = os.path.join(HERE, "voices", "lines", n + ".wav"); return p if os.path.exists(p) else os.path.join(DIR, n + ".wav")


_len = {}
def length(n):
    """Seconds, or None when it isn't recorded."""
    if n not in _len:
        try:
            with wave.open(path(n), "rb") as w: _len[n] = round(w.getnframes() / w.getframerate(), 3)
        except (OSError, EOFError, wave.Error): return None
    return _len[n]


class Booth:
    """One worker at a time. It starts when there is something to record and leaves when there isn't."""
    def __init__(s): s.q, s.bad, s.state, s.proc, s.lock = collections.OrderedDict(), collections.Counter(), "idle", None, threading.Lock(); threading.Thread(target=s.run, daemon=True).start()

    def want(s, lines):
        with s.lock:
            s.q = collections.OrderedDict((name(l), l) for l in lines if length(name(l)) is None and s.bad[name(l)] < 3)

    def gave_up(s, l): return s.bad[name(l)] >= 3

    def run(s):
        while True:
            try:
                if s.q: s.work()
            except Exception as e: s.state = f"The voices stopped: {e}"; print("voice:", e, flush=True); time.sleep(60)
            time.sleep(1)

    def work(s):
        os.makedirs(DIR, exist_ok=True); s.state = "loading the voices"; log = open(os.path.join(settings.HOME, "voice.txt"), "ab")
        p = s.proc = subprocess.Popen([sys.executable, "-u", os.path.join(HERE, "voice_worker.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, text=True, encoding="utf-8", **QUIET)
        def hear():
            for x in p.stdout:
                if x.startswith("TPN:"): return json.loads(x[4:])
            raise RuntimeError("the voice maker closed. See voice.txt in showdata")
        try:
            hear(); idle = time.time()
            while time.time() - idle < IDLE:
                with s.lock: n, l = next(iter(s.q.items()), (None, None))
                if not n: s.state = "all recorded"; time.sleep(1); continue
                s.state = f"recording, {len(s.q)} lines to go"; p.stdin.write(json.dumps({"who": l["who"], "text": l["say"], "mood": l["mood"], "out": path(n)}) + "\n"); p.stdin.flush(); r = hear()
                with s.lock:
                    if not r["ok"]: s.bad[n] += 1; print("voice: took another run at", l["say"][:60], r.get("why"), flush=True)
                    if r["ok"] or s.bad[n] >= 3: s.q.pop(n, None)
                idle = time.time()
            s.state = "resting"
        finally: p.kill(); p.wait(); log.close(); s.proc = None


def tidy(keep, days=14):
    """Old recordings clear themselves out."""
    try:
        for f in os.listdir(DIR):
            p = os.path.join(DIR, f)
            if f[:-4] not in keep and time.time() - os.path.getmtime(p) > days * 86400: os.remove(p); _len.pop(f[:-4], None)
    except OSError: pass
