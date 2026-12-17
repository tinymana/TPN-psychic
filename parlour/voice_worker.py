"""Records lines with Chatterbox Turbo, the same free voice maker Your Weather Live uses. Runs on its own so the graphics card is handed back when it's done.
   Reads one job per line: {"who", "text", "mood", "out"}. Answers one line per job."""
import json, os, sys, wave
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
import numpy as np, torch, perth
if getattr(perth, "PerthImplicitWatermarker", None) is None: perth.PerthImplicitWatermarker = perth.DummyWatermarker
from chatterbox.tts_turbo import ChatterboxTurboTTS
HERE = os.path.dirname(os.path.abspath(__file__)); say = lambda d: print("TPN:" + json.dumps(d), flush=True)
model = ChatterboxTurboTTS.from_pretrained(device=os.environ.get("YW_DEVICE") or ("cuda" if torch.cuda.is_available() else "cpu")); plain = model.conds; conds = {}
for who in ("linda", "announcer"):
    p = os.path.join(HERE, "voices", who + "_ref.wav")
    if os.path.exists(p): model.prepare_conditionals(p); conds[who] = model.conds
say({"ready": True, "voices": list(conds)})
LOUD = {"whisper": .080, "tender": .105, "dry": .112, "shocked": .14, "laugh": .14, "grand": .135}; HOT = {"laugh": .95, "shocked": .92, "grand": .88, "gossip": .88, "offended": .9, "dry": .7, "tender": .7}
for raw in sys.stdin:
    try:
        j = json.loads(raw); model.conds = conds.get(j["who"], plain); mood = j.get("mood", "plain"); kw = {"temperature": HOT[mood]} if mood in HOT else {}
        try: a = model.generate(j["text"], **kw)
        except TypeError: a = model.generate(j["text"])
        a = a.squeeze(0).cpu().numpy().astype(np.float64); sr = model.sr
        loud = np.where(np.abs(a) > .01)[0]
        if not len(loud) or len(a) / sr > 8 + len(j["text"]) * .17: raise ValueError("that take came out wrong")
        a = a[max(0, loud[0] - int(.03 * sr)):loud[-1] + int(.12 * sr)]; rms = np.sqrt(np.mean(a[np.abs(a) > .02] ** 2)) if (np.abs(a) > .02).any() else .1
        a = np.tanh(a * LOUD.get(mood, .125) / rms * 1.1) / 1.1; n = int(.005 * sr); a[:n] *= np.linspace(0, 1, n); a[-n:] *= np.linspace(1, 0, n)
        with wave.open(j["out"] + ".tmp", "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())
        os.replace(j["out"] + ".tmp", j["out"]); say({"out": j["out"], "ok": True})
    except Exception as e: say({"out": j.get("out") if isinstance(j, dict) else "", "ok": False, "why": str(e)[:200]})
