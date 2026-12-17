"""What the show remembers, in one small database: every segment, every airing, every card drawn, every question, running jokes, and which lines it has used lately."""
import json, os, re, sqlite3, threading, time
from . import settings
LOCK = threading.RLock()
SCHEMA = """
CREATE TABLE IF NOT EXISTS segments(id TEXT PRIMARY KEY, kind TEXT, title TEXT, topic TEXT, origin TEXT, body TEXT, made REAL, aired INTEGER DEFAULT 0, last REAL DEFAULT 0, off INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS airings(n INTEGER PRIMARY KEY, segment TEXT, at REAL);
CREATE TABLE IF NOT EXISTS facts(n INTEGER PRIMARY KEY, kind TEXT, text TEXT, segment TEXT, at REAL, UNIQUE(kind, text));
CREATE TABLE IF NOT EXISTS gags(name TEXT PRIMARY KEY, uses INTEGER DEFAULT 0, last REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS topics(name TEXT PRIMARY KEY, uses INTEGER DEFAULT 0, last REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS questions(n INTEGER PRIMARY KEY, who TEXT, name TEXT, text TEXT, ask TEXT, spread TEXT, topic TEXT, sign TEXT, source TEXT, status TEXT, why TEXT, at REAL, segment TEXT, done REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS readings(n INTEGER PRIMARY KEY, at REAL, who TEXT, name TEXT, text TEXT, spread TEXT, cards TEXT, segment TEXT);
CREATE TABLE IF NOT EXISTS used(bank TEXT, item TEXT, last REAL, uses INTEGER DEFAULT 1, PRIMARY KEY(bank, item));
CREATE TABLE IF NOT EXISTS requests(n INTEGER PRIMARY KEY, what TEXT, kind TEXT, topic TEXT, status TEXT, at REAL);
CREATE TABLE IF NOT EXISTS log(n INTEGER PRIMARY KEY, at REAL, text TEXT);
CREATE TABLE IF NOT EXISTS spend(day TEXT PRIMARY KEY, usd REAL DEFAULT 0, segments INTEGER DEFAULT 0);
"""
GAGS = {"winston": "Miss Linda has a mysterious former husband named Winston. He owes her $43. The spirits refuse to discuss him.", "ball": "The crystal ball loses reception, and she argues with it.", "interrupt": "The spirits keep interrupting her.", "tower": "The Tower turns up whenever somebody mentions their ex.", "refuse": "She refuses to finish a reading.", "grandmother": "She threatens to call somebody's grandmother.",
        "fees": "She charges imaginary consulting fees to ghosts.", "technical": "She insists she predicted the technical difficulties.", "timeout": "She puts the cards in time-out.", "candle": "One candle goes out whenever somebody lies.", "already": "She predicts things that have already happened.", "coworkers": "She treats the cards like coworkers, and some of them are late.", "clyde": "Reverend Clyde Clawford is deeply suspicious of her. They wave at each other very politely.",
        "omar": "She won't read for Omar, because he already knows everything.", "hank": "She says Hank from FOILED! has an unusually strong connection to the Himalayas.", "lenny": "Lenny thinks she's receiving government signals through the crystal ball.", "dash": "She predicts traffic just before Dash does.", "weather": "She says Gus and Sunny are interfering with her spiritual weather."}


class Memory:
    def __init__(s, path=None):
        path = path or os.path.join(settings.HOME, "memory.db"); os.makedirs(os.path.dirname(path), exist_ok=True) if path != ":memory:" else None
        s.db = sqlite3.connect(path, check_same_thread=False, timeout=20); s.db.row_factory = sqlite3.Row
        with LOCK, s.db:
            s.db.executescript(SCHEMA)
            for g in GAGS: s.db.execute("INSERT OR IGNORE INTO gags(name) VALUES(?)", (g,))

    def q(s, sql, *a):
        with LOCK: return s.db.execute(sql, a).fetchall()

    def do(s, sql, *a):
        with LOCK, s.db: return s.db.execute(sql, a)

    def say(s, text): print(time.strftime("%H:%M:%S"), text, flush=True); s.do("INSERT INTO log(at, text) VALUES(?,?)", time.time(), str(text)[:500]); s.do("DELETE FROM log WHERE n < (SELECT MAX(n) FROM log) - 500")

    # ---- segments
    def add(s, seg, origin):
        s.do("INSERT INTO segments(id, kind, title, topic, origin, body, made) VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET body=excluded.body, title=excluded.title, topic=excluded.topic, origin=excluded.origin", seg["id"], seg["kind"], seg["title"], seg.get("topic", ""), origin, json.dumps(seg, ensure_ascii=False), time.time())

    def segments(s): return [dict(r) | {"body": json.loads(r["body"])} for r in s.q("SELECT * FROM segments WHERE off=0")]

    def aired(s, seg):
        """Called when a segment starts on screen: from now on the hosts remember it."""
        now = time.time(); first = not s.q("SELECT 1 FROM airings WHERE segment=?", seg["id"])
        with LOCK, s.db:
            s.db.execute("INSERT INTO airings(segment, at) VALUES(?,?)", (seg["id"], now)); s.db.execute("UPDATE segments SET aired=aired+1, last=? WHERE id=?", (now, seg["id"]))
            if not first: return
            for k in ("memory",):
                for t in seg.get(k, []): s.db.execute("INSERT OR IGNORE INTO facts(kind, text, segment, at) VALUES(?,?,?,?)", (k, t, seg["id"], now))
            for g in seg.get("gag", []): s.db.execute("INSERT INTO gags(name, uses, last) VALUES(?,1,?) ON CONFLICT(name) DO UPDATE SET uses=uses+1, last=excluded.last", (g, now))
            if seg.get("topic"): s.db.execute("INSERT INTO topics(name, uses, last) VALUES(?,1,?) ON CONFLICT(name) DO UPDATE SET uses=uses+1, last=excluded.last", (seg["topic"], now))
            if seg.get("cards") and seg["kind"] != "bumper": s.db.execute("INSERT INTO readings(at, who, name, text, spread, cards, segment) VALUES(?,?,?,?,?,?,?)", (now, seg.get("asker", ""), (seg.get("viewer") or {}).get("name", ""), (seg.get("viewer") or {}).get("text", ""), seg.get("spread", ""), json.dumps([{k: c.get(k) for k in ("id", "rev", "pos", "gag")} for c in seg["cards"]]), seg["id"]))

    def recall(s, n=14):
        """The part of the past a writer needs: recent conclusions, open questions, arguments, jokes that have rested."""
        pick = lambda k, m: [r["text"] for r in s.q("SELECT text FROM facts WHERE kind=? ORDER BY at DESC LIMIT ?", k, m)]
        rested = [r["name"] for r in s.q("SELECT name FROM gags ORDER BY last ASC, uses ASC LIMIT 5")]
        cards = [x["id"] for r in s.q("SELECT cards FROM readings ORDER BY at DESC LIMIT 12") for x in json.loads(r["cards"])]
        return {"happened": pick("memory", n), "gags": {g: GAGS.get(g, "") for g in rested}, "cards": cards, "recent": [f"{r['kind']}: {r['title']}" for r in s.q("SELECT kind, title FROM segments ORDER BY made DESC LIMIT 25")]}

    def pick(s, bank, items, rng, n=1, key=lambda x: x if isinstance(x, str) else x[0]):
        """Something from a list that hasn't been used lately. This is what keeps her from telling you the same joke twice in a night."""
        last = {r["item"]: r["last"] for r in s.q("SELECT item, last FROM used WHERE bank=?", bank)}; L = sorted(items, key=lambda x: (last.get(key(x), 0), rng.random())); fresh = [x for x in L if key(x) not in last]
        pool = fresh if len(fresh) >= n else L[:max(n, len(L) // 3)]; out = rng.sample(pool, min(n, len(pool)))
        for i, x in enumerate(out): s.do("INSERT INTO used(bank, item, last) VALUES(?,?,?) ON CONFLICT(bank, item) DO UPDATE SET last=excluded.last, uses=uses+1", bank, key(x), time.time() + i * .001)
        return out if n > 1 else out[0]

    # ---- money
    def spent(s, add=0., segments=0):
        day = time.strftime("%Y-%m-%d")
        if add or segments: s.do("INSERT INTO spend(day, usd, segments) VALUES(?,?,?) ON CONFLICT(day) DO UPDATE SET usd=usd+excluded.usd, segments=segments+excluded.segments", day, add, segments)
        r = s.q("SELECT usd, segments FROM spend WHERE day=?", day); return (r[0]["usd"], r[0]["segments"]) if r else (0., 0)


def words(t): return re.findall(r"[a-z']+", t.lower())


def shingles(t, n=4): w = words(t); return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def repeats(seg, old):
    """Lines that are too close to something already said on the show. Short everyday lines don't count."""
    seen = {}
    for o in old:
        for l in o["lines"]:
            for x in shingles(l.get("text", "")): seen.setdefault(x, o["id"])
    out = []
    for l in seg["lines"]:
        s = shingles(l.get("text", ""))
        if len(s) >= 4 and sum(x in seen for x in s) / len(s) > .6: out.append(l["text"])
    return out
