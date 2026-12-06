#!/usr/bin/env python3
"""Motion-compensated temporal stabiliser for rendered shots (removes texture shimmer / denoiser crawl).
  python3 scripts/deflicker.py SRC_DIR DST_DIR [--sigma 9] [--radius 2]
For each frame t, frames t-R..t+R are warped onto t with dense optical flow (DIS, computed at half res).
Each warped neighbour is blended in with weight exp(-(d/sigma)^2), d = local colour difference (blurred) after
warping, so anything that really changes (animated characters, occlusions, flashes) keeps its own pixels while
static surfaces are averaged over 2R+1 frames.  Shot edges are clamped (no cross-cut blending)."""
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.getcwd())          # project folder
PIPE = _os.path.dirname(_os.path.abspath(__file__))
_sys.path.insert(0, PIPE)
import sys, os, glob
import numpy as np, cv2

a = sys.argv[1:]
src, dst = a[0], a[1]
sigma = float(a[a.index('--sigma') + 1]) if '--sigma' in a else 9.0
R = int(a[a.index('--radius') + 1]) if '--radius' in a else 2
os.makedirs(dst, exist_ok=True)
files = sorted(glob.glob(os.path.join(src, '*.png')))
imgs = {}


def load(i):
    if i not in imgs:
        imgs[i] = cv2.imread(files[i], cv2.IMREAD_UNCHANGED).astype(np.float32)
    return imgs[i]


H, W = load(0).shape[:2]
h2, w2 = H // 2, W // 2
GX, GY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
DIS = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
grays = {}


def gray(i):
    if i not in grays:
        g = cv2.cvtColor(load(i)[..., :3].astype(np.uint8), cv2.COLOR_BGR2GRAY)
        grays[i] = cv2.resize(g, (w2, h2), interpolation=cv2.INTER_AREA)
    return grays[i]


for t in range(len(files)):
    I = load(t); acc = I.copy(); wsum = np.ones((H, W, 1), np.float32)
    for k in range(max(0, t - R), min(len(files), t + R + 1)):
        if k == t: continue
        fl = DIS.calc(gray(t), gray(k), None)
        fl = cv2.resize(fl, (W, H), interpolation=cv2.INTER_LINEAR) * 2.0
        Wk = cv2.remap(load(k), GX + fl[..., 0], GY + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        d = np.abs(Wk[..., :3] - I[..., :3]).mean(axis=2)
        d = cv2.GaussianBlur(d, (0, 0), 1.5)
        w = np.exp(-(d / sigma) ** 2) * (0.85 ** (abs(k - t) - 1))
        acc += Wk * w[..., None]; wsum += w[..., None]
    out = acc / wsum
    cv2.imwrite(os.path.join(dst, os.path.basename(files[t])), np.clip(out + 0.5, 0, 255).astype(np.uint8))
    for k in list(imgs):
        if k < t - R: del imgs[k]; grays.pop(k, None)
print('deflicker', src, len(files))
