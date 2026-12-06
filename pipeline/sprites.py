
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.getcwd())          # project folder
PIPE = _os.path.dirname(_os.path.abspath(__file__))
_sys.path.insert(0, PIPE)
import sys, os, json, math; import skia
from chars import *
SPR = ROOT + "/chars"

import chars as _chars

def make_seq(name, nframes, drawfn, box=(-450, -1000, 450, 80), ppu=1.0, force=False, blinks=None):
    """drawfn(canvas, frame_index) draws at origin = feet. box in units (x0,y0,x1,y1). Returns meta."""
    d = f"{SPR}/{name}"; os.makedirs(d, exist_ok=True)
    x0, y0, x1, y1 = box
    W = int((x1 - x0) * ppu); H = int((y1 - y0) * ppu)
    meta = dict(w=W, h=H, ox=-x0 * ppu, oy=-y0 * ppu, ppu=ppu, n=nframes)
    # oy measured from top in px; card() expects oy in px from the top of the image to the feet
    mfile = f"{d}/meta.json"
    if not force and os.path.exists(mfile) and len([f for f in os.listdir(d) if f.endswith('.png')]) == nframes:
        return json.load(open(mfile))
    for f in os.listdir(d):
        if f.endswith('.png'): os.remove(f"{d}/{f}")
    if blinks is None: blinks = nframes > 24          # loops (walk cycles, strips) have no blink
    _chars.SEQ_SEED = sum(map(ord, name)) * 7
    eyes = []; poses = []
    for i in range(nframes):
        surf = skia.Surface(W, H); c = surf.getCanvas(); c.clear(skia.ColorTRANSPARENT)
        c.translate(-x0 * ppu, -y0 * ppu); c.scale(ppu, ppu)
        _chars.FRAME = i if blinks else None; _chars.EYE_LOG.clear(); _chars.POSE_LOG.clear()
        drawfn(c, i)
        eyes.append(list(_chars.EYE_LOG)); poses.append(list(_chars.POSE_LOG))
        surf.makeImageSnapshot().save(f"{d}/{i+1:04d}.png", skia.kPNG)
    _chars.FRAME = None
    meta['eyes'] = eyes; meta['poses'] = poses
    json.dump(meta, open(mfile, "w"))
    return meta

def ease(t):  # smoothstep
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def kf(t, keys):
    """keys: [(t, value), ...] value scalar or tuple; eased interpolation."""
    if t <= keys[0][0]: return keys[0][1]
    for (ta, va), (tb, vb) in zip(keys, keys[1:]):
        if t <= tb:
            u = ease((t - ta) / (tb - ta))
            if isinstance(va, tuple): return tuple(a + (b - a) * u for a, b in zip(va, vb))
            return va + (vb - va) * u
    return keys[-1][1]

def step(t, keys):
    """discrete value switch: keys [(t, value)]"""
    v = keys[0][1]
    for tk, vk in keys:
        if t >= tk: v = vk
    return v

def walk_toward(t, speed=1.0, lift=34, sway=4):
    """Walk cycle for a character moving TOWARD or AWAY from camera: knees lift alternately, small sway."""
    ph = t * speed * 2 * math.pi; s_ = math.sin(ph)
    return dict(ll=90 + sway * s_, rl=90 + sway * s_, llift=max(0.0, s_) * lift, rlift=max(0.0, -s_) * lift, y=-abs(s_) * 8,
                la=(100 + 10 * s_, 92), ra=(80 + 10 * s_, 88))

def walk(t, speed=1.0, amp=18):
    ph = t * speed * 2 * math.pi
    return dict(ll=90 + amp * math.sin(ph), rl=90 - amp * math.sin(ph), y=-abs(math.sin(ph)) * 10,
                la=(100 - amp * 0.8 * math.sin(ph), 95), ra=(80 + amp * 0.8 * math.sin(ph), 85))
