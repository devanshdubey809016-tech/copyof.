#!/usr/bin/env python3
"""Synthesised sound-effect library + timeline mixer (original, royalty-free). Used by assemble.py.

  python3 production_engine/audio/sfx_synth.py --list
  python3 production_engine/audio/sfx_synth.py --demo OUT.wav        # every effect once, 1 s apart (for a listen/spectrogram check)

Timeline entries (storyboard/shots.json): in a shot  "sfx": [ {"f": 12, "kind": "click", "gain_db": -6, "pan": 0.0, "pitch": 1.0}, ... ]
(f = frame inside the shot) or master-level  "sfx": [ {"t": 12.4, "kind": ...} ] (seconds). Put each effect on the visible action frame.
Kinds: click relay tick button thock whoosh thud impact door_slide ding beep alarm paper tape shutter footstep scratch knock pop buzz chime
       clack drawer typing wind rain wave thunder gush creak squeak cheer splash horn drone flak boom weld chalk laugh (long ones take params: {"d": seconds})
Gain: effects are generated at about -14 dBFS peak; gain_db is relative to that. Narration stays dominant: use -6..-14 in the plan."""
import numpy as np
from scipy import signal

SR = 44100
_rng = np.random.default_rng(5)


def _t(d):
    return np.arange(int(d * SR)) / SR


def _bp(x, lo, hi):
    return signal.sosfilt(signal.butter(2, [lo, hi], 'bp', fs=SR, output='sos'), x)


def _hp(x, f):
    return signal.sosfilt(signal.butter(2, f, 'hp', fs=SR, output='sos'), x)


def _lp(x, f):
    return signal.sosfilt(signal.butter(2, f, 'lp', fs=SR, output='sos'), x)


def _noise(n):
    return _rng.standard_normal(n)


def _click(p=1.0, tone=1800, d=0.03):
    t = _t(d); return (_hp(_noise(len(t)), 1200 * p) * np.exp(-t / 0.004) * 0.6 + np.sin(2 * np.pi * tone * p * t) * np.exp(-t / 0.008))


def _shift(x, t0, n):
    o = np.zeros(n); i = int(t0 * SR); o[i:i + len(x)] += x[:max(0, n - i)][:len(x)]; return o


def click(p=1.0): return _click(p)
def tick(p=1.0): return _click(p * 1.8, 3200, 0.02) * 0.6


def relay(p=1.0):
    n = int(0.25 * SR); return _shift(_click(p * 0.5, 900, 0.05), 0, n) + _shift(_click(p * 0.7, 1300, 0.04), 0.028, n) * 0.8


def button(p=1.0):
    n = int(0.12 * SR); t = _t(0.12)
    return np.sin(2 * np.pi * 200 * p * t) * np.exp(-t / 0.03) * 0.9 + _shift(_click(p * 0.8, 1500, 0.03), 0, n) * 0.5

def thock(p=1.0):
    t = _t(0.15); return np.sin(2 * np.pi * 150 * p * t * (1 + 0.5 * np.exp(-t / 0.02))) * np.exp(-t / 0.04)


def whoosh(p=1.0, d=0.55):
    t = _t(d); u = t / d; env = np.sin(np.pi * u) ** 2
    x = _noise(len(t)); lo = 300 * p * (1 + 4 * u); out = np.zeros(len(t)); k = 24
    for i in range(k):
        a, b = int(i * len(t) / k), int((i + 1) * len(t) / k); c = lo[a]
        out[a:b] = signal.sosfilt(signal.butter(2, [c, c * 2.2], 'bp', fs=SR, output='sos'), x[a:b])
    return out * env * 1.6


def thud(p=1.0, d=0.4):
    t = _t(d); ph = 2 * np.pi * (60 * p * t + 40 * 0.05 * (1 - np.exp(-t / 0.05))); return np.sin(ph) * np.exp(-t / 0.12) + _lp(_noise(len(t)), 400) * np.exp(-t / 0.05) * 0.6


def impact(p=1.0): return thud(p * 0.8, 0.9) * 1.1 + _shift(_lp(_noise(int(0.6 * SR)), 1500) * np.exp(-_t(0.6) / 0.15) * 0.5, 0, int(0.9 * SR))


def footstep(p=1.0):
    t = _t(0.14); return _lp(_noise(len(t)), 700 * p) * np.exp(-t / 0.03) + np.sin(2 * np.pi * 90 * p * t) * np.exp(-t / 0.04) * 0.7


def door_slide(p=1.0, d=1.3):
    t = _t(d); u = t / d; env = np.minimum(u / 0.1, 1) * np.clip((1 - u) / 0.12, 0, 1)
    rum = (_lp(_noise(len(t)), 300) * 0.8 + _bp(_noise(len(t)), 600 * p, 1600 * p) * 0.25 * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t))) * env
    n = len(t) + int(0.3 * SR)
    return _shift(rum, 0, n) + _shift(thud(1.3, 0.25) * 0.7, d - 0.02, n)

def ding(p=1.0, d=1.6):
    t = _t(d); return (np.sin(2 * np.pi * 1318.5 * p * t) * np.exp(-t / 0.55) + 0.3 * np.sin(2 * np.pi * 2637 * p * t) * np.exp(-t / 0.25) + 0.08 * np.sin(2 * np.pi * 3950 * p * t) * np.exp(-t / 0.1)) * np.minimum(t / 0.003, 1)


def chime(p=1.0):
    n = int(1.6 * SR); o = np.zeros(n)
    for k, f in enumerate((880, 1109, 1319)):
        o += _shift(ding(f / 1318.5 * p, 1.2) * 0.8, k * 0.09, n)
    return o


def beep(p=1.0, count=1):
    t = _t(0.11); b = np.sin(2 * np.pi * 1000 * p * t) * np.minimum(t / 0.004, 1) * np.clip((0.11 - t) / 0.01, 0, 1)
    n = int((0.16 * count) * SR); return sum(_shift(b, i * 0.16, n) for i in range(int(count)))


def alarm(p=1.0, d=1.0):
    t = _t(d); f = np.where((t * 4).astype(int) % 2 == 0, 880, 660) * p; ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + 0.3 * np.sin(2 * ph)) * 0.6 * np.minimum(t / 0.01, 1) * np.clip((d - t) / 0.03, 0, 1)


def paper(p=1.0, d=0.5):
    t = _t(d); x = _hp(_noise(len(t)), 1500 * p); am = np.abs(_lp(_noise(len(t)), 40)); am = am / am.max()
    return x * am ** 1.5 * np.minimum(t / 0.01, 1) * np.clip((d - t) / 0.08, 0, 1)


def tape(p=1.0, d=0.38):
    t = _t(d); x = _bp(_noise(len(t)), 1800 * p, 6500 * p) * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 95 * t))); return x * np.minimum(t / 0.01, 1) * np.clip((d - t) / 0.05, 0, 1)


def shutter(p=1.0):
    n = int(0.6 * SR); zap = np.sin(2 * np.pi * np.cumsum(4000 * np.exp(-_t(0.3) / 0.07) + 200) / SR) * np.exp(-_t(0.3) / 0.09) * 0.4
    return _shift(_click(p * 0.9, 1500, 0.04), 0, n) + _shift(_click(p * 0.6, 1100, 0.04), 0.045, n) * 0.8 + _shift(zap, 0.02, n)


def scratch(p=1.0, d=0.8):
    t = _t(d); x = _bp(_noise(len(t)), 2500 * p, 6500 * p); am = (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t)) * np.abs(np.sin(np.pi * t / d)); return x * am


def knock(p=1.0):
    t = _t(0.2); return (np.sin(2 * np.pi * 190 * p * t) + 0.5 * np.sin(2 * np.pi * 410 * p * t)) * np.exp(-t / 0.035) + _hp(_noise(len(t)), 1500) * np.exp(-t / 0.004) * 0.4


def pop(p=1.0):
    t = _t(0.09); return np.sin(2 * np.pi * np.cumsum(700 * p * np.exp(-t / 0.03) + 200) / SR) * np.exp(-t / 0.03)


def buzz(p=1.0, d=0.5):
    t = _t(d); s = signal.sawtooth(2 * np.pi * 120 * p * t); return _lp(s, 2200) * (0.7 + 0.3 * np.sin(2 * np.pi * 30 * t)) * np.minimum(t / 0.01, 1) * np.clip((d - t) / 0.05, 0, 1) * 0.6


def clack(p=1.0):
    return _click(p * 0.7, 700, 0.06)

def drawer(p=1.0): return whoosh(p * 0.5, 0.35) * 0.7


def typing(p=1.0, count=8):
    n = int((0.12 * count + 0.1) * SR); return sum(_shift(_click(p * (0.8 + 0.4 * _rng.random()), 1100, 0.025), i * 0.12 + 0.02 * _rng.random(), n) for i in range(int(count)))


# ---- weather / water / ship (video_006)
def _env(n, a=0.05, r=0.3):
    t = np.arange(n) / SR; d = n / SR
    return np.clip(t / max(a, 1e-3), 0, 1) * np.clip((d - t) / max(r, 1e-3), 0, 1)


def wind(p=1.0, d=3.0):
    """storm wind: band-limited noise with slow gusts and a moaning resonance"""
    n = int(d * SR); t = np.arange(n) / SR; x = _noise(n)
    g = 0.55 + 0.45 * np.sin(2 * np.pi * 0.31 * t * p + 1.3) * np.sin(2 * np.pi * 0.17 * t + 0.4)
    y = _bp(x, 180 * p, 900 * p) * g + 0.5 * _bp(x, 300 * p * (1 + 0.2 * np.sin(2 * np.pi * 0.2 * t))[0], 420 * p) * g ** 2
    return y * _env(n, 0.4, 0.6)


def rain(p=1.0, d=3.0):
    n = int(d * SR); x = _hp(_noise(n), 2500 * p) * 0.6 + _bp(_noise(n), 600, 2000) * 0.25
    drops = (_rng.random(n) > 0.9993) * _rng.random(n); x += _hp(np.convolve(drops, np.exp(-np.arange(200) / 30.0))[:n], 1500) * 3
    return x * _env(n, 0.3, 0.5)


def wave(p=1.0, d=2.2):
    """a breaking wave / green water over a deck: rising roar, crash, hiss tail"""
    n = int(d * SR); t = np.arange(n) / SR; x = _noise(n)
    env = np.clip(t / 0.25, 0, 1) ** 2 * np.exp(-np.maximum(t - 0.3, 0) / (0.55 * d / 2.2))
    y = _lp(x, 900 * p) * env * 1.2 + _hp(x, 2500) * env * 0.35 + _lp(x, 160) * np.exp(-t / 0.35) * 1.5
    return y


def thunder(p=1.0, d=3.5):
    n = int(d * SR); t = np.arange(n) / SR; x = _noise(n)
    crack = _hp(x, 1200) * np.exp(-t / 0.06) * 0.7
    rumble = _lp(x, 140 * p) * (np.exp(-t / 1.1) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 1.7 * t)))) * 4
    return crack + rumble


def gush(p=1.0, d=2.0):
    """water forced in through valves / pipes: pressured roar with bubbling"""
    n = int(d * SR); t = np.arange(n) / SR; x = _noise(n)
    bub = np.sin(2 * np.pi * (180 + 120 * _lp(_noise(n), 8) * 40) * t) * 0.15
    return (_bp(x, 250 * p, 2200 * p) + 0.4 * _lp(x, 200) + bub) * _env(n, 0.08, 0.4)


def creak(p=1.0, d=1.2):
    """steel hull groan (low, slow pitch bend)"""
    n = int(d * SR); t = np.arange(n) / SR; f = 70 * p * (1 + 0.25 * np.sin(2 * np.pi * 0.6 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR; y = np.sign(np.sin(ph)) * 0.3 + np.sin(ph * 2.01) * 0.4
    return _bp(y + 0.2 * _noise(n), 60, 900) * _env(n, 0.2, 0.4)


def squeak(p=1.0, d=0.5):
    """valve wheel / stiff metal turning"""
    n = int(d * SR); t = np.arange(n) / SR; f = 900 * p * (1 + 0.3 * t / d)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t)) * _env(n, 0.03, 0.1) + 0.3 * _bp(_noise(n), 2000, 5000) * _env(n, 0.02, 0.1)


def cheer(p=1.0, d=1.8):
    """small crew cheering: several formant-shaped voices (no words)"""
    n = int(d * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for k in range(6):
        f0 = (130 + 35 * k) * p * (1 + 0.08 * np.sin(2 * np.pi * (0.7 + 0.3 * k) * t)); ph = 2 * np.pi * np.cumsum(f0) / SR
        src = sum(np.sin(ph * h) / h for h in range(1, 12)); v = _bp(src, 500 + 60 * k, 1400 + 120 * k) + 0.6 * _bp(src, 220, 700)
        y += v * _env(n, 0.05 + 0.04 * k, 0.4) * (0.7 + 0.3 * np.sin(2 * np.pi * 2.1 * t + k))
    return y + 0.15 * _bp(_noise(n), 800, 3000) * _env(n, 0.1, 0.4)


def splash(p=1.0, d=0.8):
    n = int(d * SR); t = np.arange(n) / SR; x = _noise(n)
    return _bp(x, 400 * p, 4000 * p) * np.exp(-t / 0.18) + 0.5 * _lp(x, 300) * np.exp(-t / 0.08)


def horn(p=1.0, d=1.6):
    """ship's whistle / horn: low brassy chord"""
    n = int(d * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for f in (110 * p, 138.6 * p, 165 * p):
        ph = 2 * np.pi * np.cumsum(f * (1 + 0.004 * np.sin(2 * np.pi * 5 * t))) / SR; y += sum(np.sin(ph * h) / h ** 1.2 for h in range(1, 14))
    return _lp(y, 1800) * _env(n, 0.12, 0.35)


def drone(p=1.0, d=3.5):
    """four radial engines in flight (video_009): low fundamental ~ firing frequency with slow beating between engines, prop buzz"""
    n = int(d * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for k, f in enumerate((62.0, 63.1, 61.4, 64.0)):
        ph = 2 * np.pi * np.cumsum(f * p * (1 + 0.004 * np.sin(2 * np.pi * (0.3 + 0.1 * k) * t))) / SR
        y += sum(np.sin(ph * h + k) / h ** 1.1 for h in range(1, 9))
    y = _lp(y, 900) + 0.25 * _bp(_noise(n), 120, 600) * (0.8 + 0.2 * np.sin(2 * np.pi * 9 * t))
    return y * _env(n, 0.3, 0.5)


def flak(p=1.0):
    """anti-aircraft shell burst at a distance: sharp crack, short boom, rattle"""
    n = int(1.6 * SR); t = np.arange(n) / SR; x = _noise(n)
    return _hp(x, 1500) * np.exp(-t / 0.03) * 0.8 + _lp(x, 220 * p) * np.exp(-t / 0.28) * 2.2 + _bp(x, 300, 1200) * np.exp(-t / 0.5) * 0.25


def boom(p=1.0, d=3.0):
    """explosion: initial crack, deep thump, rolling rumble with crackle (fire)"""
    n = int(d * SR); t = np.arange(n) / SR; x = _noise(n)
    thump = np.sin(2 * np.pi * 42 * p * t * (1 - 0.3 * t)) * np.exp(-t / 0.35) * 1.4
    rumble = _lp(x, 180 * p) * np.exp(-t / 1.0) * 3.0
    crackle = _hp((_rng.random(n) > 0.995) * _rng.standard_normal(n), 1800) * np.exp(-t / 1.2) * 2.5
    return _hp(x, 900) * np.exp(-t / 0.05) * 0.9 + thump + rumble + crackle


def weld(p=1.0, d=2.6):
    """gas / arc welding: steady hiss, irregular crackle and spits, faint mains buzz"""
    n = int(d * SR); t = np.arange(n) / SR; x = _noise(n)
    crack = _hp((_rng.random(n) > 0.985) * _rng.standard_normal(n), 2500) * 1.8
    spit = _bp((_rng.random(n) > 0.9992) * 1.0, 800, 3000) * 40
    hiss = _bp(x, 1500 * p, 7000 * p) * (0.5 + 0.2 * np.sin(2 * np.pi * 3.1 * t))
    hum = 0.08 * np.sign(np.sin(2 * np.pi * 100 * t))
    return (hiss + crack + spit + _lp(hum, 600)) * _env(n, 0.05, 0.2)


def chalk(p=1.0, d=1.0):
    """chalk on a slate board: scratchy strokes"""
    n = int(d * SR); t = np.arange(n) / SR; x = _noise(n)
    strokes = (np.sin(2 * np.pi * 2.6 * t) > -0.2) * (0.7 + 0.3 * np.sin(2 * np.pi * 37 * t))
    return (_bp(x, 2000 * p, 6000 * p) * 0.6 + _bp(x, 700, 1500) * 0.4) * strokes * _env(n, 0.03, 0.12)


def laugh(p=1.0, d=1.6):
    """a few men laughing: rhythmic 'ha' bursts on low voices (no words)"""
    n = int(d * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for k, (f0, rate, ph0) in enumerate(((105, 5.2, 0.0), (125, 4.6, 1.1), (95, 5.8, 2.0))):
        f = f0 * p * (1 + 0.1 * np.exp(-t) * np.sin(2 * np.pi * rate * t)); ph = 2 * np.pi * np.cumsum(f) / SR
        src = sum(np.sin(ph * h) / h for h in range(1, 14)) + 0.3 * _noise(n)
        gate = np.clip(np.sin(2 * np.pi * rate * t + ph0), 0, 1) ** 1.5 * np.exp(-t / (0.9 + 0.3 * k))
        y += (_bp(src, 600, 1300) + 0.7 * _bp(src, 250, 650) + 0.3 * _bp(src, 2200, 2900)) * gate
    return y * _env(n, 0.02, 0.3)


KINDS = dict(click=click, relay=relay, tick=tick, button=button, thock=thock, whoosh=whoosh, thud=thud, impact=impact, door_slide=door_slide, ding=ding,
             beep=beep, alarm=alarm, paper=paper, tape=tape, shutter=shutter, footstep=footstep, scratch=scratch, knock=knock, pop=pop, buzz=buzz,
             chime=chime, clack=clack, drawer=drawer, typing=typing,
             wind=wind, rain=rain, wave=wave, thunder=thunder, gush=gush, creak=creak, squeak=squeak, cheer=cheer, splash=splash, horn=horn,
             drone=drone, flak=flak, boom=boom, weld=weld, chalk=chalk, laugh=laugh)


def render(kind, pitch=1.0, **kw):
    x = np.asarray(KINDS[kind](pitch, **kw), float)
    return x / (np.abs(x).max() + 1e-9) * 10 ** (-14 / 20)


def mix(entries, duration, fps=30, shot_starts=None):
    """entries: list of dict(t | (shot,f), kind, gain_db, pan, pitch, params) -> stereo float array (2, N)."""
    N = int(round(duration * SR)); out = np.zeros((2, N))
    for e in entries:
        t = e['t'] if 't' in e else shot_starts[e['shot']] + e['f'] / fps
        x = render(e['kind'], e.get('pitch', 1.0), **e.get('params', {})) * 10 ** (e.get('gain_db', -8) / 20)
        a = (e.get('pan', 0.0) + 1) * np.pi / 4; i = int(round(t * SR))
        if i >= N:
            continue
        j = min(N, i + len(x)); out[0, i:j] += x[:j - i] * np.cos(a); out[1, i:j] += x[:j - i] * np.sin(a)
    return out


if __name__ == '__main__':
    import argparse
    from scipy.io import wavfile
    ap = argparse.ArgumentParser(); ap.add_argument('--list', action='store_true'); ap.add_argument('--demo')
    a = ap.parse_args()
    if a.list:
        print(' '.join(KINDS))
    if a.demo:
        ent = [dict(t=1.0 + 1.5 * i, kind=k, gain_db=0) for i, k in enumerate(KINDS)]
        y = mix(ent, 1.0 + 1.5 * len(KINDS) + 1); wavfile.write(a.demo, SR, y.T.astype(np.float32)); print('demo', a.demo, y.shape[1] / SR, 's')
