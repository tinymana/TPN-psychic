"""Makes the parlour's own sounds and the two beds of music under the show, from nothing but arithmetic. The opening theme is the one thing that isn't made here.
   python tools/sound.py            needs numpy, scipy and ffmpeg"""
import os, subprocess, sys, tempfile, wave
import numpy as np
from scipy.signal import butter, lfilter, fftconvolve
SR = 44100; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'studio', 'assets', 'sfx'); R = np.random.default_rng(1997); T = lambda d: np.arange(int(d * SR)) / SR; N = lambda d: R.standard_normal(int(d * SR))
def flt(x, f, k='low', o=2): b, a = butter(o, np.array(f) / (SR / 2), k); return lfilter(b, a, x)
def add(b, at, s, g=1.):
    i = int(at * SR); n = min(len(s), len(b) - i)
    if n > 0: b[i:i + n] += s[:n] * g
def fade(x, a=.004, r=.03): n, m = int(a * SR), int(r * SR); x = x.copy(); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); return x
IR = [flt(R.standard_normal(int(2.4 * SR)) * np.exp(-T(2.4) * 2.6), [180, 5200], 'band') for _ in 'LR']; IR = [i / np.sqrt(np.sum(i ** 2)) for i in IR]
def room(x, wet=.35): return np.stack([x * (1 - wet * .5) + wet * fftconvolve(x, i)[:len(x)] for i in IR], 1)
def save(n, x, peak=.8, q='112k'):
    x = x if x.ndim == 2 else np.stack([x, x], 1); x = x / np.abs(x).max() * peak
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as t: p = t.name
    with wave.open(p, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', p, '-b:a', q, os.path.join(OUT, n + '.mp3')], check=True); os.remove(p)
def bellish(f, d, parts, dec): t = T(d); return sum(a * np.sin(2 * np.pi * f * r * t + p) * np.exp(-t * dec * k) for r, a, k, p in parts)
BELL = [(.5, .5, .5, 0), (1, 1, 1, .3), (1.19, .6, 1.2, 1), (1.5, .45, 1.6, 2), (2, .6, 1.7, .5), (2.74, .35, 2.4, 1.5), (3.76, .22, 3.4, .2), (5.4, .12, 5, .9)]; TUBE = [(1, 1, 1, 0), (2.76, .5, 2.1, .4), (5.4, .25, 4, 1), (8.93, .1, 7, 2)]
def chimes(n, lo, hi, d, up=None):
    b = np.zeros(int((d + 2.2) * SR)); S = [0, 2, 4, 7, 9]; L = [lo * 2 ** ((S[i % 5] + 12 * (i // 5)) / 12) for i in range(24)]; L = [f for f in L if f < hi]
    for i in range(n): k = i / max(1, n - 1); f = L[int(k * (len(L) - 1))] if up == 1 else L[int((1 - k) * (len(L) - 1))] if up == -1 else L[R.integers(len(L))]; add(b, k * d + (0 if up else R.random() * .05), bellish(f * (1 + R.normal() * .002), 1.8, TUBE, 3.2), .4 + .6 * R.random())
    return b
def main():
    os.makedirs(OUT, exist_ok=True)
    save('bell', room(np.concatenate([bellish(196, 5, BELL, .62) + .25 * flt(N(5), [300, 2400], 'band') * np.exp(-T(5) * 40)]), .4))
    save('chime', room(chimes(14, 1046, 5200, .7, -1), .4), .6); save('shimmer', room(chimes(20, 1568, 7800, .9, 1), .45), .5)
    h = np.zeros(int(3.4 * SR))
    for i in range(26): f = 130.8 * 2 ** ([0, 2, 4, 6, 7, 9, 11][i % 7] / 12 + i // 7); add(h, i * .038, sum(np.sin(2 * np.pi * f * k * T(2)) / k ** 1.5 * np.exp(-T(2) * (1.6 + k * 1.1)) for k in range(1, 7)), .5 + i * .02)
    save('harp', room(h, .35), .6)
    t = T(2.6); s = sum(np.sin(2 * np.pi * f * t + 3 * np.sin(2 * np.pi * 5.3 * t) * .12) for f in (73.4, 110, 146.8, 174.6, 207.6, 293.7)) ; s = flt(np.tanh(s * .7), 2600) * (np.exp(-t * 1.5) * .8 + .5 * np.exp(-t * 14)); add(s, 0, flt(N(.5), 120) * np.exp(-T(.5) * 9), 8); save('sting', room(fade(s, .003, .3), .4), .75)
    t = T(5.5); e = np.exp(-t * .9) * (.6 + .4 * np.abs(flt(N(5.5), 5)) / .02).clip(0, 1.6); th = flt(N(5.5), 130, 'low', 3) * 5 * e + flt(N(5.5), [130, 700], 'band') * np.exp(-t * 3) * 1.1; add(th, .02, flt(N(.4), [400, 6000], 'band') * np.exp(-T(.4) * 18), .6); save('thunder', room(fade(th, .01, .8), .3), .85)
    t = T(2.4); save('static', fade((flt(N(2.4), [900, 9000], 'band') * (.5 + .5 * (R.random(len(t)) > .3)) * (.65 + .35 * np.sign(np.sin(2 * np.pi * 7.3 * t))) + .25 * np.sin(2 * np.pi * (1500 + 700 * np.sin(2 * np.pi * .9 * t)) * t) * (np.sin(2 * np.pi * 1.3 * t) > .4)), .01, .2), .5)
    d = np.zeros(int(2.2 * SR))
    for i in range(22): k = i / 21; f = 92 + 30 * k; tt = T(.4); add(d, 1.45 * (1 - (1 - k) ** 1.0), np.sin(2 * np.pi * f * tt * (1 + .5 * np.exp(-tt * 40))) * np.exp(-tt * 16) + flt(N(.4), [600, 3000], 'band') * np.exp(-tt * 70) * .3, .25 + .75 * k)
    save('drum', room(d, .25), .8)
    t = T(1.9); f = 210 + 110 * np.sin(2 * np.pi * .55 * t) + 40 * np.abs(flt(N(1.9), 14)) / .03; ph = np.cumsum(f) / SR; save('creak', room(fade(flt(np.sign(np.sin(2 * np.pi * ph * .35)) * (np.sin(2 * np.pi * ph * .35) > .72) + .2 * np.sin(2 * np.pi * ph * 2), [350, 3400], 'band') * np.sin(np.pi * t / 1.9) ** .7, .02, .2), .4), .5)
    t = T(.95); w = np.zeros(len(t)); n = N(.95)
    for a in range(0, len(t), 1024): k = a / len(t); seg = flt(n[max(0, a - 2048):a + 1024], [200 + 2400 * np.sin(np.pi * k), 900 + 5200 * np.sin(np.pi * k)], 'band')[-min(1024, len(t) - a):]; w[a:a + len(seg)] = seg
    save('whoosh', room(w * np.sin(np.pi * t / .95) ** 2, .3), .6)
    c = np.zeros(int(.5 * SR))
    for _ in range(26): add(c, abs(R.normal(0, .045)), flt(N(.03), [1500, 9000], 'band') * np.exp(-T(.03) * 190), .3 + R.random())
    save('crack', room(c, .12), .8)
    flick = lambda g=1.: flt(N(.035), [1800, 11000], 'band') * np.exp(-T(.035) * 130) * g
    s = np.zeros(int(1.15 * SR)); add(s, .02, fade(flt(N(.2), [500, 3800], 'band'), .04, .12), .35)
    for i in range(34): add(s, .28 + .40 * (i / 33) ** 1.1 + R.normal() * .003, flick(), .35 + .4 * R.random())
    add(s, .80, fade(flt(N(.22), [300, 2600], 'band'), .05, .12), .6); add(s, .98, flt(N(.06), [200, 2000], 'band') * np.exp(-T(.06) * 70), 2.); save('shuffle', room(s, .12), .7)
    s = np.zeros(int(.4 * SR)); add(s, 0, fade(flt(N(.16), [1200, 7000], 'band'), .05, .07), .35); add(s, .15, flt(N(.09), [180, 2600], 'band') * np.exp(-T(.09) * 60), 1.6); save('deal', room(s, .12), .7)
    s = np.zeros(int(.6 * SR)); add(s, 0, fade(flt(N(.26), [900, 6000], 'band'), .1, .12), .3); add(s, .24, flick(1.4)); add(s, .30, flt(N(.1), [160, 2200], 'band') * np.exp(-T(.1) * 50), 1.8); save('flip', room(s, .15), .75)
    t = T(3.6); hum = sum(np.sin(2 * np.pi * f * t + np.sin(2 * np.pi * r * t) * 2) * a for f, r, a in ((110, .7, .6), (164.8, .9, .5), (220.6, 1.3, .5), (329.6, 1.7, .3), (659, 2.2, .12), (1318, 3.1, .06))) * np.sin(np.pi * t / 3.6) ** 1.2; save('hum', room(fade(hum, .2, .6), .5), .55)
    t = T(.9); save('snuff', room(fade(flt(N(.9), [700, 5000], 'band') * (np.exp(-t * 9) + .12 * np.exp(-t * 2)), .02, .3), .25), .5)
    # the parlour at night: a clock somewhere, a fire somewhere else
    d = 24; b = np.stack([flt(N(d), 160) * .5 + flt(N(d), [200, 900], 'band') * .05 for _ in 'LR'], 1)
    for i in range(int(d)): k = flt(N(.05), [1400, 4200], 'band') * np.exp(-T(.05) * 120); p = int(i * SR); b[p:p + len(k)] += (k * (.22 if i % 2 else .15))[:, None] * [.4, .8]
    for _ in range(60): k = flt(N(.02), [900, 6000], 'band') * np.exp(-T(.02) * 260) * R.random(); p = R.integers(0, len(b) - len(k)); b[p:p + len(k)] += k[:, None] * .22
    x = int(1.5 * SR); r = np.linspace(0, 1, x)[:, None]; b[:x] = b[:x] * r + b[-x:] * (1 - r); save('room', b[:-x], .5, '96k')
    # the bed: slow lovers-rock lounge. Electric piano, round bass, rim click
    bpm = 72; q = 60 / bpm; bars = 8; L = bars * 4 * q; ch = [(45, [57, 60, 64, 67]), (50, [57, 60, 65, 69]), (43, [55, 59, 62, 65]), (48, [55, 59, 64, 67]), (53, [57, 60, 64, 69]), (47, [57, 59, 62, 65]), (52, [56, 59, 62, 68]), (45, [57, 60, 64, 71])]; hz = lambda m: 440 * 2 ** ((m - 69) / 12); tail = 3; M = np.zeros((int((L + tail) * SR), 2))
    def ep(f, d, v): t = T(d); return (np.sin(2 * np.pi * f * t + 1.2 * v * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 5)) + .12 * np.sin(2 * np.pi * f * 7 * t) * np.exp(-t * 22)) * np.exp(-t * 1.7) * v
    def lay(at, s, g, pan=0): i = int(at * SR); n = min(len(s), len(M) - i); M[i:i + n, 0] += s[:n] * g * (1 - pan) / 1.4; M[i:i + n, 1] += s[:n] * g * (1 + pan) / 1.4
    for b_, (root, notes) in enumerate(ch):
        o = b_ * 4 * q
        for beat in (1, 3):
            for j, m in enumerate(notes): lay(o + beat * q + j * .008, fade(ep(hz(m), .55, .8), .004, .15), .11, (j - 1.5) * .2)
            lay(o + beat * q, flt(N(.05), [1500, 5000], 'band') * np.exp(-T(.05) * 90), .10, .3)
        for at, m, d in ((0, root, 1.4), (1.5, root, .4), (2, root + 7, .9), (3.5, root + 5, .4)): t = T(d * q); lay(o + at * q, fade(np.sin(2 * np.pi * hz(m - 12) * t) + .3 * np.sin(2 * np.pi * hz(m) * t), .012, .08) * np.exp(-t * .9), .30)
        for j, m in enumerate((notes[-1] + 12, notes[1] + 12, notes[2] + 12)):
            if (b_ + j) % 2 == 0: f = hz(m); t = T(2.4); lay(o + (.5 + j * 1.25) * q, np.sin(2 * np.pi * f * t) * np.exp(-t * 2) * (1 + .3 * np.sin(2 * np.pi * 5 * t)) + .2 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 9), .06, -.4 + j * .4)
        for e in range(8): lay(o + e * q / 2, flt(N(.04), 6500, 'high') * np.exp(-T(.04) * (90 if e % 2 else 140)), .03, -.2)
    wet = np.stack([fftconvolve(M.mean(1), i)[:len(M)] for i in IR], 1); M = M + wet * .28; n = int(L * SR); M[:len(M) - n] += M[n:]; save('bed', M[:n], .62, '128k')
    d = 32; t = T(d); P = np.zeros((len(t), 2))
    for f, r in ((55, 1 / 16), (82.4, 1 / 8), (110, 3 / 32), (130.8, 1 / 32), (164.8, 5 / 32), (220, 1 / 8), (246.9, 3 / 32)):
        for c_ in (0, 1): fr = round((f + c_ * .12) * d) / d; P[:, c_] += np.sin(2 * np.pi * fr * t + c_) * (.55 + .45 * np.sin(2 * np.pi * r * t + f + c_)) * (70 / f) ** .5
    for i in range(9): f = hz([69, 72, 76, 71, 64, 69, 79, 76, 72][i]); s = bellish(f, 3.2, TUBE, 1.4) * .16; p = int((i * 3.45 + .8) * SR); s = s[:max(0, len(P) - p)]; P[p:p + len(s), i % 2] += s; P[p:p + len(s), 1 - i % 2] += s * .4
    save('night', P, .55, '112k'); print(sorted(os.listdir(OUT)))
if __name__ == '__main__': main()
