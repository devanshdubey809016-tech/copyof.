"""Billowing dust-puff sprites (RGBA, premultiplied-free) for dust clouds: soft cauliflower billows, wispy fBm edges,
self-shaded (lit top, darker underside), alpha fades to 0 well inside the image border."""
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.getcwd())          # project folder
PIPE = _os.path.dirname(_os.path.abspath(__file__))
_sys.path.insert(0, PIPE)
import numpy as np, cv2, os
OUT = ROOT + "/chars/puffs"

def fbm(h, w, rnd, oct=5):
    acc = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(oct):
        s = 2 ** (o + 2)
        n = rnd.random((s + 1, s + 1)).astype(np.float32)
        acc += amp * cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC); tot += amp; amp *= 0.55
    return acc / tot

def puff(seed, S=512):
    rnd = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    D = np.zeros((S, S), np.float32)
    nb = rnd.integers(16, 24)
    for k in range(nb):
        cx = 0.5 + rnd.normal(0, 0.16); cy = 0.58 + rnd.normal(0, 0.10) - 0.10 * abs(cx - 0.5)
        r = rnd.uniform(0.06, 0.12) * (1.2 - abs(cx - 0.5))
        D += np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)) ** 1.15)
    D /= D.max()
    n = fbm(S, S, rnd); n2 = fbm(S, S, rnd, 6)
    Dn = D * (0.55 + 0.75 * n) + 0.18 * (n2 - 0.5) * D
    win = np.clip(1.0 - (np.hypot(xx - 0.5, (yy - 0.52) * 1.05) / 0.48), 0, 1) ** 0.5
    t = np.clip((Dn * win - 0.06) / 0.70, 0, 1); a = (t * t * (3 - 2 * t)) * 0.92
    # shading: height-field of the billows lit from above-left (normalised gradient), tops brighter
    Hh = cv2.GaussianBlur(Dn, (0, 0), S * 0.018)
    gy, gx = np.gradient(Hh); gy *= S; gx *= S
    nz = 1.0 / np.sqrt(1 + gx * gx + gy * gy)
    lam = np.clip((-gx * -0.45 + -gy * -0.75 + 0.5) * nz, 0, 1)    # light dir (screen): from upper-left
    sh = 0.70 + 0.38 * lam
    sh *= 0.92 + 0.14 * (1 - yy)
    sh *= 0.94 + 0.12 * n2
    rgb = np.stack([sh] * 3, -1)
    img = np.dstack([np.clip(rgb * 255, 0, 255), a * 255]).astype(np.uint8)
    return img[..., [2, 1, 0, 3]]

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    import json; meta = {}
    for i in range(6):
        im = puff(100 + i); a = im[..., 3]
        ys, xs = np.where(a > 3); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        m = 6; y0 = max(0, y0 - m); x0 = max(0, x0 - m); y1 = min(im.shape[0] - 1, y1 + m); x1 = min(im.shape[1] - 1, x1 + m)
        cr = im[y0:y1 + 1, x0:x1 + 1]
        h, w = cr.shape[:2]; sc = 384 / max(h, w)
        cr = cv2.resize(cr, (int(w * sc), int(h * sc)), interpolation=cv2.INTER_AREA)
        cv2.imwrite(f"{OUT}/puff{i}.png", cr); meta[i] = w / h
    json.dump(meta, open(f"{OUT}/meta.json", "w"))
    print("puffs ok")
