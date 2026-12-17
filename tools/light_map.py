"""Packs the baked light into small web images.   python tools/light_map.py work_dir/set"""
import sys, os, shutil, numpy as np, cv2
w = sys.argv[1]; A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'studio', 'assets'); MAX = {'main': 4., 'fire': 4., 'ball': 1.}
for name in ('set', 'room'):
    for p, mx in MAX.items():
        v = np.clip(np.load(f'{w}/{name}_{p}.npy').astype(np.float32) / mx, 0, 1) ** (1 / 2.4) * 255; v = cv2.bilateralFilter(v, 7, 11, 2.6)
        if p != 'main': v = cv2.GaussianBlur(v, (0, 0), .8)
        v = np.clip(v + np.random.default_rng(1).uniform(-.5, .5, v.shape[:2])[..., None], 0, 255).round().astype(np.uint8)[..., ::-1]; f = f'{A}/{name}_{p}.webp'
        cv2.imwrite(f, v, [cv2.IMWRITE_WEBP_QUALITY, 88 if p == 'main' else 80]); print(name, p, len(v), os.path.getsize(f) // 1000, 'KB')
shutil.copy(w + '/env.hdr', f'{A}/env.hdr')
