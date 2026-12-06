# Synthesised sound effects (self-made, no licence / no credit needed). All return float32 stereo (n, 2) at SR.
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.getcwd())          # project folder
PIPE = _os.path.dirname(_os.path.abspath(__file__))
_sys.path.insert(0, PIPE)
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
rng = np.random.default_rng(11)


def _st(x, w=0.15):
    d = int(0.0007 * SR)            # tiny inter-channel delay for width
    r = np.concatenate([np.zeros(d, np.float32), x[:-d]]) if d else x
    return np.stack([x * (1 - w * 0.5), r * (1 - w * 0.5) + x * w * 0.5], 1).astype(np.float32)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'), x).astype(np.float32)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, 'lowpass', fs=SR, output='sos'), x).astype(np.float32)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, 'highpass', fs=SR, output='sos'), x).astype(np.float32)


def env_ar(n, a, r):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / max(r, 1e-4))


def reverb(x, tail=1.2, mix=0.25):
    n = int(tail * SR)
    if x.ndim == 1: x = _st(x)
    out = np.zeros((len(x) + n - 1, 2), np.float32)
    for c in range(2):
        ir = rng.standard_normal(n).astype(np.float32) * np.exp(-np.arange(n) / SR * 5.5 / tail)
        ir = lp(ir, 5000); ir /= np.sqrt((ir ** 2).sum())
        out[:, c] = np.convolve(x[:, c], ir) * mix
    out[:len(x)] += x * (1 - mix * 0.5)
    return out


def whoosh(dur=0.6, f0=300, f1=3000, pan=True):
    n = int(dur * SR); x = rng.standard_normal(n).astype(np.float32)
    out = np.zeros(n, np.float32); k = 1024
    for i in range(0, n, k // 2):            # time-varying band via overlapping filtered blocks
        u = i / n; fc = f0 * (f1 / f0) ** (np.sin(u * np.pi) ** 0.8)
        blk = bp(x[max(0, i - k):i + k], fc * 0.6, min(fc * 1.6, SR / 2 - 100))
        seg = blk[-(min(k, n - i)):] if i >= k else blk[i:i + k]
        w = np.hanning(len(seg)).astype(np.float32); out[i:i + len(seg)] += seg * w
    e = np.sin(np.linspace(0, np.pi, n)) ** 2
    s = out * e
    if pan:
        p = np.linspace(-0.6, 0.6, n)
        return np.stack([s * (1 - p) * 0.7, s * (1 + p) * 0.7], 1).astype(np.float32)
    return _st(s)


def rumble(dur=3.0):
    n = int(dur * SR); x = np.cumsum(rng.standard_normal(n)).astype(np.float32); x = hp(x, 18); x = lp(x, 90, 4)
    m = 1 + 0.35 * np.sin(2 * np.pi * 0.7 * np.arange(n) / SR)
    x = x * m / (np.abs(x).max() + 1e-9)
    return _st(x * env_ar(n, 0.4, dur))


def wind(dur=3.0):
    n = int(dur * SR); x = rng.standard_normal(n).astype(np.float32)
    t = np.arange(n) / SR
    a = bp(x, 250, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.31 * t + 1)) + bp(x, 900, 2400) * 0.35 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.53 * t))
    return _st(a * np.minimum(1, t / 0.5) * np.minimum(1, (dur - t) / 0.6), 0.6)


def taiko(f=62, decay=0.55, vel=1.0):
    n = int((decay * 2.2) * SR); t = np.arange(n) / SR
    fr = f * (1 + 0.9 * np.exp(-t * 30))
    body = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / decay * 2.2)
    skin = bp(rng.standard_normal(n).astype(np.float32), 180, 1400) * np.exp(-t * 45) * 0.5
    return ((body + skin) * vel).astype(np.float32)


def war_drums(dur=3.6, bpm=104, seed=0):
    r = np.random.default_rng(seed); n = int(dur * SR); out = np.zeros(n + SR * 2, np.float32)
    beat = 60 / bpm; pat = [1, 0, 0.6, 1, 0, 0.7, 0.5, 0]
    for i in range(int(dur / (beat / 2))):
        v = pat[i % len(pat)]
        if v == 0: continue
        h = taiko(r.uniform(52, 70), r.uniform(0.4, 0.6), v * r.uniform(0.8, 1.0))
        p = int(i * beat / 2 * SR + r.integers(0, 300)); out[p:p + len(h)] += h
    return reverb(out[:n], 1.4, 0.3)[:n]


def hooves(dur=2.6, stride=0.42, gallop=True):
    n = int(dur * SR); out = np.zeros(n + SR, np.float32)
    offs = (0.0, 0.09, 0.19) if gallop else (0.0, 0.21)
    k = 0; t = 0.0
    while t < dur:
        for o in offs:
            m = int(0.05 * SR); click = bp(rng.standard_normal(m).astype(np.float32), 700, 2600) * np.exp(-np.arange(m) / SR * 90)
            th = np.sin(2 * np.pi * 95 * np.arange(m) / SR) * np.exp(-np.arange(m) / SR * 60) * 0.8
            p = max(0, int((t + o + rng.uniform(-0.008, 0.008)) * SR))
            if p + m < len(out): out[p:p + m] += (click + th) * rng.uniform(0.7, 1.0)
        t += stride; k += 1
    return reverb(out[:n], 0.6, 0.15)[:n]


def crowd(dur=2.0, voices=28, excited=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; out = np.zeros(n, np.float32)
    for v in range(voices):
        f0 = rng.uniform(95, 210)
        ph = np.cumsum(f0 * (1 + 0.04 * np.sin(2 * np.pi * rng.uniform(3, 6) * t + rng.uniform(0, 6)))) / SR
        src = (2 * ((ph % 1.0)) - 1).astype(np.float32)          # saw = glottal buzz
        f1 = rng.uniform(450, 800); f2 = rng.uniform(1100, 2000)
        vo = bp(src, f1 * 0.8, f1 * 1.25) + 0.6 * bp(src, f2 * 0.85, f2 * 1.15)
        syl = np.clip(np.sin(2 * np.pi * rng.uniform(3.5, 6.0) * t + rng.uniform(0, 6)), 0, 1) ** 0.6
        out += vo * syl * rng.uniform(0.4, 1.0) * excited
    out = lp(out, 3500)
    return reverb(out * np.minimum(1, t / 0.15) * np.minimum(1, (dur - t) / 0.4), 1.0, 0.35)[:n]


def horn(dur=1.8, f=110):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * h * t * (1 + 0.003 * np.sin(2 * np.pi * 5 * t))) / h ** 1.2 for h in range(1, 9))
    s = lp(s.astype(np.float32), 1800) * np.minimum(1, t / 0.25) * np.minimum(1, (dur - t) / 0.5)
    return reverb(s, 1.8, 0.35)[:n]


def sting(dur=3.2):
    """Ambush sting: reverse noise swell into a huge taiko + low drone."""
    n = int(dur * SR); out = np.zeros(n, np.float32); sw = int(0.9 * SR)
    swell = hp(rng.standard_normal(sw).astype(np.float32), 900) * np.linspace(0, 1, sw) ** 3
    out[:sw] += swell * 0.5
    b = taiko(48, 1.0, 1.6); out[sw:sw + len(b)] += b[:n - sw]
    t = np.arange(n - sw) / SR
    dr = (np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 82.5 * t)) * np.exp(-t / 1.6) * 0.35
    out[sw:] += dr.astype(np.float32)
    return reverb(out, 2.2, 0.35)[:n]


def rattle(dur=1.8):
    n = int(dur * SR); out = np.zeros(n, np.float32)
    for i in rng.integers(0, n - 800, int(dur * 70)):
        m = 600; out[i:i + m] += hp(rng.standard_normal(m).astype(np.float32), 2500) * np.exp(-np.arange(m) / 90) * rng.uniform(0.2, 1)
    return _st(out * np.sin(np.linspace(0, np.pi, n)))
