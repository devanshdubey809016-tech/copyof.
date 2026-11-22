#!/usr/bin/env python3
"""Synthesised sound-effect library + timeline mixer (original, royalty-free). Used by assemble.py.

  python3 production_engine/audio/sfx_synth.py --list
  python3 production_engine/audio/sfx_synth.py --demo OUT.wav        # every effect once, 1 s apart (for a listen/spectrogram check)

Timeline entries (storyboard/shots.json): in a shot  "sfx": [ {"f": 12, "kind": "click", "gain_db": -6, "pan": 0.0, "pitch": 1.0}, ... ]
(f = frame inside the shot) or master-level  "sfx": [ {"t": 12.4, "kind": ...} ] (seconds). Put each effect on the visible action frame.
Kinds: click relay tick button thock whoosh thud impact door_slide ding beep alarm paper tape shutter footstep scratch knock pop buzz chime
       clack drawer typing brush rustle moo growl clank zap hoof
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


def brush(p=1.0, d=0.32):
    """Paint-brush stroke: soft wet bristle swish (band-passed noise, slow attack, tiny squelch)."""
    t = _t(d); u = t / d; env = np.sin(np.pi * u) ** 1.5
    x = _bp(_noise(len(t)), 900 * p, 4200 * p) * env + _bp(_noise(len(t)), 250, 600) * env * 0.35
    return x


def rustle(p=1.0, d=0.7):
    """Dry grass rustle: crackly low-passed noise bursts."""
    t = _t(d); env = np.sin(np.pi * t / d) ** 2; g = (_rng.random(len(t)) < 0.02).astype(float) * _rng.random(len(t))
    crk = _bp(np.convolve(g, np.exp(-np.arange(200) / 30.0), 'same'), 1500 * p, 7000)
    return (_bp(_noise(len(t)), 600 * p, 3500 * p) * 0.5 + crk * 3.0) * env


def moo(p=1.0, d=1.1):
    """Cow moo: buzzy glottal tone sliding 120->95 Hz through an 'm-oo' formant (closed then open)."""
    t = _t(d); f = (118 - 26 * t / d) * p; ph = 2 * np.pi * np.cumsum(f) / SR
    src = signal.sawtooth(ph) + 0.4 * np.sin(ph * 2); u = t / d
    open_ = np.clip((u - 0.12) / 0.25, 0, 1)
    v = _lp(src, 380) * (1 - open_) + (_bp(src, 220, 520) * 1.2 + _bp(src, 600, 900) * 0.5) * open_
    env = np.minimum(t / 0.08, 1) * np.clip((d - t) / 0.3, 0, 1) * (0.85 + 0.15 * np.sin(2 * np.pi * 5.5 * t))
    return v * env


def growl(p=1.0, d=0.9):
    """Low big-cat growl: rumbling low-passed noise + 55 Hz body, amplitude-modulated (~22 Hz flutter)."""
    t = _t(d); env = np.minimum(t / 0.12, 1) * np.clip((d - t) / 0.25, 0, 1)
    body = _lp(_noise(len(t)), 260 * p) * 3 + np.sin(2 * np.pi * 55 * p * t + 2 * np.sin(2 * np.pi * 3 * t)) * 0.5
    return body * (0.6 + 0.4 * np.sin(2 * np.pi * 22 * t)) * env


def clank(p=1.0):
    """Metal pail / wire handle clank: short inharmonic ring."""
    t = _t(0.5); o = sum(a * np.sin(2 * np.pi * f * p * t) * np.exp(-t / dd) for f, a, dd in ((520, 1, 0.12), (1340, 0.6, 0.08), (2470, 0.4, 0.05), (3810, 0.2, 0.03)))
    return o * np.minimum(t / 0.001, 1) + _shift(_click(p, 2400, 0.03) * 0.5, 0, len(t))


def zap(p=1.0, d=0.25):
    """Electric-fence pulse: sharp crackle + 50 Hz buzz tail."""
    t = _t(d); crack = _hp(_noise(len(t)), 2500) * np.exp(-t / 0.012) * 1.2
    hum = signal.sawtooth(2 * np.pi * 100 * p * t) * np.exp(-t / 0.08) * 0.5
    return crack + _lp(hum, 3000)


def hoof(p=1.0):
    """Soft hoof/paw fall on dry earth."""
    t = _t(0.12); return _lp(_noise(len(t)), 900 * p) * np.exp(-t / 0.02) + np.sin(2 * np.pi * 90 * p * t) * np.exp(-t / 0.03) * 0.6


KINDS = dict(click=click, relay=relay, tick=tick, button=button, thock=thock, whoosh=whoosh, thud=thud, impact=impact, door_slide=door_slide, ding=ding,
             beep=beep, alarm=alarm, paper=paper, tape=tape, shutter=shutter, footstep=footstep, scratch=scratch, knock=knock, pop=pop, buzz=buzz,
             chime=chime, clack=clack, drawer=drawer, typing=typing, brush=brush, rustle=rustle, moo=moo, growl=growl, clank=clank, zap=zap, hoof=hoof)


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
