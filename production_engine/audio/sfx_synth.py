#!/usr/bin/env python3
"""Synthesised sound-effect library + timeline mixer (original, royalty-free). Used by assemble.py.

  python3 production_engine/audio/sfx_synth.py --list
  python3 production_engine/audio/sfx_synth.py --demo OUT.wav        # every effect once, 1 s apart (for a listen/spectrogram check)

Timeline entries (storyboard/shots.json): in a shot  "sfx": [ {"f": 12, "kind": "click", "gain_db": -6, "pan": 0.0, "pitch": 1.0}, ... ]
(f = frame inside the shot) or master-level  "sfx": [ {"t": 12.4, "kind": ...} ] (seconds). Put each effect on the visible action frame.
Kinds: click relay tick button thock whoosh thud impact door_slide ding beep alarm paper tape shutter footstep scratch knock pop buzz chime
       clack drawer typing
Ambience beds (scene-long, params {"d": seconds}, gain -18..-26 dB): amb_room amb_rain amb_wind amb_city amb_crowd amb_fire amb_birds amb_war
       amb_heartbeat amb_drone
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


# ---------------------------------------------------------------- ambience beds (long, looped texture under a whole scene; give params={"d": seconds})
def _bed_env(n, fade=0.8):
    t = np.arange(n) / SR; d = n / SR
    return np.minimum(t / fade, 1) * np.clip((d - t) / fade, 0, 1)


def amb_room(p=1.0, d=10.0):
    n = int(d * SR); x = _lp(_noise(n), 220) * 0.6 + 0.08 * np.sin(2 * np.pi * 50 * p * np.arange(n) / SR)
    return x * _bed_env(n)


def amb_rain(p=1.0, d=10.0):
    n = int(d * SR); x = _bp(_noise(n), 900, 9000) * 0.7 + _lp(_noise(n), 500) * 0.4
    drops = np.zeros(n); idx = _rng.integers(0, n, int(d * 60)); drops[idx] = _rng.random(len(idx)) * 3
    drops = signal.lfilter([1], [1, -0.97], drops); drops = _hp(drops, 2000)
    return (x + drops * 0.5) * _bed_env(n)


def amb_wind(p=1.0, d=10.0):
    n = int(d * SR); t = np.arange(n) / SR; x = _noise(n); out = np.zeros(n); blk = 2048
    gust = 0.5 + 0.5 * np.sin(2 * np.pi * 0.13 * t) * np.sin(2 * np.pi * 0.05 * t + 1)
    for i in range(0, n, blk):
        c = 300 + 900 * gust[i] * p
        out[i:i + blk] = signal.sosfilt(signal.butter(2, [c * 0.6, c * 1.6], 'bp', fs=SR, output='sos'), x[i:i + blk])
    return out * (0.4 + 0.6 * gust) * _bed_env(n)


def amb_city(p=1.0, d=10.0):
    n = int(d * SR); t = np.arange(n) / SR
    x = _lp(_noise(n), 400) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * t)) + _bp(_noise(n), 600, 2500) * 0.15
    for k in range(int(d / 6)):
        x += _shift(whoosh(0.5, 2.5) * 0.4, _rng.random() * max(d - 2.5, 0.1), n)
    return x * _bed_env(n)


def amb_crowd(p=1.0, d=10.0):
    n = int(d * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for k in range(10):                                       # babble: band-passed noise with syllable-rate amplitude modulation
        f = 300 + 900 * _rng.random(); am = np.clip(np.sin(2 * np.pi * (3 + 3 * _rng.random()) * t + _rng.random() * 6), 0, 1) ** 2
        out += _bp(_noise(n), f, f * 2.2) * am * (0.5 + 0.5 * np.sin(2 * np.pi * 0.2 * _rng.random() * t))
    return out * _bed_env(n)


def amb_fire(p=1.0, d=10.0):
    n = int(d * SR); x = _lp(_noise(n), 700) * 0.6
    cr = np.zeros(n); idx = _rng.integers(0, n, int(d * 25)); cr[idx] = _rng.random(len(idx)) ** 3 * 6
    return (x + _hp(signal.lfilter([1], [1, -0.9], cr), 1500)) * _bed_env(n)


def amb_birds(p=1.0, d=10.0):
    n = int(d * SR); out = _lp(_noise(n), 300) * 0.1
    for k in range(int(d * 1.5)):
        dd = 0.08 + 0.15 * _rng.random(); tt = np.arange(int(dd * SR)) / SR; f0 = 2500 + 2500 * _rng.random()
        ch = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 0.4 * np.sin(2 * np.pi * 14 * tt))) / SR) * np.sin(np.pi * tt / dd)
        out += _shift(ch * 0.4, _rng.random() * (d - dd), n)
    return out * _bed_env(n)


def amb_war(p=1.0, d=10.0):
    n = int(d * SR); out = _lp(_noise(n), 120) * 0.5
    for k in range(int(d / 2.5)):
        out += _shift(impact(0.6 + 0.4 * _rng.random()) * (0.3 + 0.5 * _rng.random()), _rng.random() * max(d - 1, 0.1), n)
    return out * _bed_env(n)


def amb_heartbeat(p=1.0, d=10.0, bpm=70):
    n = int(d * SR); out = np.zeros(n)
    for k in range(int(d * bpm / 60)):
        out += _shift(thud(0.8, 0.3) + _shift(thud(0.7, 0.3) * 0.6, 0.2, int(0.6 * SR))[:int(0.3 * SR)], k * 60 / bpm, n)
    return out * _bed_env(n)


def amb_drone(p=1.0, d=10.0):
    n = int(d * SR); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * p * t + k) for k, f in enumerate((55, 58.3, 82.4))) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.09 * t))
    return (x + _lp(_noise(n), 200) * 0.3) * _bed_env(n, 1.5)


# ---------------------------------------------------------------- period / outdoor action effects (added 2026-11-29, Musashi video)
def sword_draw(p=1.0, d=0.7):
    """Steel leaving a scabbard: rising scrape + bright metallic ring."""
    t = _t(d); u = t / d; out = np.zeros(len(t))
    scr = _bp(_noise(len(t)), 3000 * p, 9000) * np.sin(np.pi * np.clip(u / 0.45, 0, 1)) * (u < 0.45)
    ring = sum(np.sin(2 * np.pi * f * p * t) * np.exp(-np.clip(t - 0.3 * d, 0, None) / dec) * (t > 0.3 * d) * a
               for f, a, dec in ((2350, 0.5, 0.5), (3980, 0.35, 0.35), (5610, 0.25, 0.25), (7300, 0.15, 0.15)))
    return scr * 0.8 + ring


def sword_ring(p=1.0, d=1.2):
    t = _t(d); return sum(np.sin(2 * np.pi * f * p * t) * np.exp(-t / dec) * a for f, a, dec in ((1870, .6, .7), (3120, .4, .45), (4930, .25, .3), (6640, .12, .2)))


def splash(p=1.0, d=0.9):
    t = _t(d); x = _lp(_noise(len(t)), 5000 * p) * np.exp(-t / 0.18) + _bp(_noise(len(t)), 300, 1500) * np.exp(-t / 0.08)
    drops = np.zeros(len(t)); idx = _rng.integers(int(0.05 * SR), len(t), 30); drops[idx] = _rng.random(len(idx))
    return x + _hp(signal.lfilter([1], [1, -0.95], drops), 1500) * 0.6


def water_step(p=1.0):
    t = _t(0.5); return (_lp(_noise(len(t)), 2500 * p) * np.exp(-t / 0.09) + np.sin(2 * np.pi * 120 * t) * np.exp(-t / 0.05) * 0.4) * np.minimum(t / 0.01, 1)


def wood_whittle(p=1.0, d=0.35):
    t = _t(d); u = t / d; return _bp(_noise(len(t)), 1800 * p, 6000) * np.sin(np.pi * u) ** 0.7 * (0.7 + 0.3 * np.sign(np.sin(2 * np.pi * 70 * t)))


def boat_scrape(p=1.0, d=1.6):
    t = _t(d); u = t / d; env = np.minimum(u / 0.08, 1) * np.clip((1 - u) / 0.4, 0, 1)
    grit = _bp(_noise(len(t)), 400 * p, 3500) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 23 * t)))
    return (grit + _lp(_noise(len(t)), 180) * 1.2) * env


def oar_row(p=1.0, d=1.0):
    t = _t(d); u = t / d
    stroke = _lp(_noise(len(t)), 1200 * p) * np.sin(np.pi * np.clip(u / 0.6, 0, 1)) * (u < 0.6)
    creak = np.sin(2 * np.pi * np.cumsum(180 * p + 40 * np.sin(2 * np.pi * 3 * t)) / SR) * np.exp(-t / 0.12) * 0.25
    return stroke + creak + _shift(splash(1.3, 0.3) * 0.3, 0.55 * d, len(t))


def cloth_rip(p=1.0, d=0.35):
    t = _t(d); u = t / d; return _bp(_noise(len(t)), 1500 * p, 8000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 140 * t))) * np.sin(np.pi * u) ** 0.5


def wood_crack(p=1.0):
    t = _t(0.7); x = (np.sin(2 * np.pi * 210 * p * t) + 0.6 * np.sin(2 * np.pi * 530 * p * t)) * np.exp(-t / 0.06)
    return x + _hp(_noise(len(t)), 1500) * np.exp(-t / 0.015) * 1.2 + thud(0.7, 0.7) * 0.8


def body_fall(p=1.0):
    n = int(1.0 * SR); return (_shift(thud(0.6 * p, 0.6), 0, n) + _shift(_lp(_noise(int(0.5 * SR)), 1800) * np.exp(-_t(0.5) / 0.12) * 0.6, 0.02, n) + _shift(splash(0.8, 0.5) * 0.35, 0.05, n))


def sand_step(p=1.0):
    t = _t(0.18); return _bp(_noise(len(t)), 600 * p, 4000) * np.exp(-t / 0.035) + np.sin(2 * np.pi * 80 * t) * np.exp(-t / 0.03) * 0.5


def amb_sea(p=1.0, d=10.0):
    n = int(d * SR); t = np.arange(n) / SR; swell = 0.55 + 0.45 * np.sin(2 * np.pi * t / (6.5 / p)) ** 2
    x = _lp(_noise(n), 1800) * swell + _bp(_noise(n), 2500, 8000) * swell ** 3 * 0.5
    return x * _bed_env(n)


def amb_gulls(p=1.0, d=10.0):
    n = int(d * SR); out = np.zeros(n)
    for k in range(max(1, int(d / 3))):
        dd = 0.5; tt = np.arange(int(dd * SR)) / SR; f = (1500 + 400 * _rng.random()) * (1 + 0.35 * np.exp(-tt / 0.08)) * (1 - 0.15 * tt)
        call = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.sin(np.pi * tt / dd) ** 0.6
        out += _shift(call * 0.5, _rng.random() * (d - dd), n)
    return out * _bed_env(n)


KINDS = dict(click=click, relay=relay, tick=tick, button=button, thock=thock, whoosh=whoosh, thud=thud, impact=impact, door_slide=door_slide, ding=ding,
             beep=beep, alarm=alarm, paper=paper, tape=tape, shutter=shutter, footstep=footstep, scratch=scratch, knock=knock, pop=pop, buzz=buzz,
             chime=chime, clack=clack, drawer=drawer, typing=typing,
             amb_room=amb_room, amb_rain=amb_rain, amb_wind=amb_wind, amb_city=amb_city, amb_crowd=amb_crowd, amb_fire=amb_fire,
             amb_birds=amb_birds, amb_war=amb_war, amb_heartbeat=amb_heartbeat, amb_drone=amb_drone,
             sword_draw=sword_draw, sword_ring=sword_ring, splash=splash, water_step=water_step, wood_whittle=wood_whittle, boat_scrape=boat_scrape,
             oar_row=oar_row, cloth_rip=cloth_rip, wood_crack=wood_crack, body_fall=body_fall, sand_step=sand_step, amb_sea=amb_sea, amb_gulls=amb_gulls)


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
