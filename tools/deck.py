"""Turns the drawings from tools/deck.mjs into the pictures the show uses.   node tools/deck.mjs work/deck && python3 tools/deck.py work/deck [only,these,cards]"""
import os, sys, numpy as np, cv2
from playwright.sync_api import sync_playwright
W = sys.argv[1]; A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'studio', 'assets', 'deck'); os.makedirs(A, exist_ok=True); only = sys.argv[2].split(',') if len(sys.argv) > 2 else None
with sync_playwright() as p:
    b = p.chromium.launch(); g = b.new_page(viewport={'width': 600, 'height': 980})
    for f in sorted(os.listdir(W)):
        if not f.endswith('.svg') or (only and f[:-4] not in only): continue
        g.set_content('<style>body{margin:0;background:transparent}svg{display:block}</style>' + open(os.path.join(W, f), encoding='utf-8').read()); g.evaluate('document.fonts.ready'); im = cv2.imdecode(np.frombuffer(g.screenshot(omit_background=True), np.uint8), cv2.IMREAD_UNCHANGED)
        cv2.imwrite(os.path.join(A, f[:-4] + '.webp'), im, [cv2.IMWRITE_WEBP_QUALITY, 72])
    b.close()
