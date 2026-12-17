"""Everything you might want to change is in settings.json. This file only reads it. Keys live in .env, never here."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = {
    "block_minutes": 30,            # how long one programming block runs
    "buffer_minutes": 30,           # how much unseen, fully recorded show to keep ready
    "writer": "auto",               # auto: Claude writes when there's a key. off: the scripts and the line banks in this folder
    "writer_model": "claude-sonnet-5-5",
    "checker_model": "claude-haiku-5-5",
    "daily_usd": 2,                 # the most Claude can spend in a day, viewer readings included
    "readings_usd": 1,              # how much of that is kept back for viewer readings
    "new_segments_per_day": 20,
    "rerun_rest_hours": 10,         # how long before the same segment can air again, when there's a choice
    "captions": False,
    "mode": "auto",                 # auto: the show runs itself. manual: it waits for the producer to play each part
    "viewers": "auto",              # auto: clean questions go to the table by themselves. approve: every one waits for the producer. off: no viewer readings
    "chat_channel": "https://www.youtube.com/@watchtpn",
    "cooldown_minutes": 20,         # how long before the same viewer can ask again
    "queue_limit": 12,              # how many questions can wait at once
    "readings_in_a_row": 3,         # viewer readings before the show goes back to its program
    "reversed_chance": 0.3,         # how often a card comes up upside down
    "tower_for_exes": 0.4,          # the running gag: how often the Tower turns up when somebody mentions their ex
    "web_questions": "",            # address of the website's question box, when it's switched on
}


def load():
    s = dict(DEFAULT)
    try:
        with open(os.path.join(ROOT, "settings.json"), encoding="utf-8") as f: s.update({k: v for k, v in json.load(f).items() if k in DEFAULT})
    except (OSError, ValueError) as e: print("settings.json could not be read, using the usual settings:", e, flush=True)
    for p in (os.path.join(ROOT, ".env"),):
        try:
            with open(p, encoding="utf-8-sig") as f:
                for line in f:
                    k, _, v = line.strip().partition("=")
                    if k and not k.startswith("#") and v.strip(): os.environ.setdefault(k.strip(), v.strip().strip('"'))
        except OSError: pass
    return s


def keep(name, value):
    """Puts a key in .env, beside the show, and nowhere else."""
    p = os.path.join(ROOT, ".env"); L = []
    try:
        with open(p, encoding="utf-8-sig") as f: L = [x for x in f.read().splitlines() if not x.startswith(name + "=")]
    except OSError: pass
    with open(p + ".tmp", "w", encoding="utf-8") as f: f.write("\n".join(L + [f"{name}={value}"]) + "\n")
    os.replace(p + ".tmp", p); os.environ[name] = value


HOME = os.environ.get("LINDA_HOME") or os.path.join(ROOT, "showdata")
