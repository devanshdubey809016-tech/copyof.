#!/usr/bin/env python3
"""Mood-based score: the music CHANGES with the story (user rule 2026-11-28) — calm, cheerful, serious, tension, intense, fight, sad,
mystery, epic, horror, wonder — each with its own tempo, key/mode, harmony, instruments, drums and loudness, joined by transitions
(crossfade, riser into a build, impact hit into action, swell into calm). Original, synthesised, royalty-free.

  python3 tools/make_score.py score.json OUT.mp3

score.json:
{ "duration": 52.4, "seed": 3, "key": "D",                 # key is optional (per-segment "key" overrides)
  "segments": [ {"t0": 0.0,  "t1": 6.2,  "mood": "mystery"},
                {"t0": 6.2,  "t1": 14.0, "mood": "tension", "intensity": 0.7},
                {"t0": 14.0, "t1": 22.5, "mood": "fight",   "in": "impact"},     # in: crossfade | cut | impact | riser | swell
                {"t0": 22.5, "t1": 30.0, "mood": "sad",     "in": "swell"},
                {"t0": 30.0, "t1": 52.4, "mood": "epic", "intensity": 0.9} ] }
Segments come from the timing sheet: one per story beat, boundaries on sentence starts (the voiceover is the timing authority).
Loudness: each mood has its own level under the voice (calm ~ -31 LUFS ... fight ~ -24 LUFS); the file is NOT re-normalised as a whole,
so quiet scenes stay quiet and action scenes hit harder."""
import json, math, os, sys
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music_synth as M

SR = M.SR
NOTE = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
MODES = dict(major=[0, 2, 4, 5, 7, 9, 11], minor=[0, 2, 3, 5, 7, 8, 10], dorian=[0, 2, 3, 5, 7, 9, 10], phrygian=[0, 1, 3, 5, 7, 8, 10],
             lydian=[0, 2, 4, 6, 7, 9, 11], mixolydian=[0, 2, 4, 5, 7, 9, 10], harmonic=[0, 2, 3, 5, 7, 8, 11])

# degree progressions (0-based scale degrees); 'lufs' = level under the narration; layers 0..1
MOODS = {
    'calm':     dict(bpm=72,  mode='major',  key='F', prog=[0, 5, 3, 4], lufs=-31, layers=dict(pad=.7, epiano=.6, bass=.35, lead=.35), lead='flute', rhythm='slow', reverb=1.3),
    'cheerful': dict(bpm=112, mode='major',  key='C', prog=[0, 4, 5, 3], lufs=-28, layers=dict(pad=.3, arp=.6, bass=.6, shaker=.5, hats=.35, clap=.4, lead=.7), lead='glock', arp='marimba', rhythm='bouncy', reverb=.8),
    'serious':  dict(bpm=78,  mode='minor',  key='D', prog=[0, 5, 2, 6], lufs=-29, layers=dict(drone=.55, brass=.5, bass=.5, lead=.45, toms=.35), lead='epiano_low', rhythm='sparse', reverb=1.1),
    'tension':  dict(bpm=96,  mode='phrygian', key='D', prog=[0, 1, 0, 4], lufs=-28, layers=dict(ostinato=.6, drone=.6, heartbeat=.55, high=.3, ticks=.35), rhythm='none', reverb=1.0, riser_end=True),
    'intense':  dict(bpm=132, mode='minor',  key='E', prog=[0, 5, 6, 0], lufs=-25, layers=dict(ostinato=.8, drums=.8, brass=.55, bass8=.8, drone=.35), rhythm='none', drums='drive', reverb=.7),
    'fight':    dict(bpm=150, mode='phrygian', key='E', prog=[0, 1, 0, 6], lufs=-25, layers=dict(ostinato=.85, drums=.95, taiko=.8, brass=.7, bass8=.9, hits=.4), rhythm='none', drums='fight', reverb=.6),
    'sad':      dict(bpm=66,  mode='minor',  key='A', prog=[0, 5, 2, 6], lufs=-31, layers=dict(epiano=.65, pad=.5, lead=.5), lead='cello', rhythm='slow', reverb=1.4),
    'mystery':  dict(bpm=84,  mode='dorian', key='D', prog=[0, 3, 0, 5], lufs=-29, layers=dict(arp=.5, drone=.5, lead=.45, shaker=.2), arp='pizz', lead='vibe', rhythm='sparse', reverb=1.2),
    'epic':     dict(bpm=100, mode='mixolydian', key='D', prog=[0, 6, 3, 0], lufs=-25, layers=dict(brass=.75, ostinato=.5, pad=.5, taiko=.6, drums=.45, bass=.6, lead=.6), lead='brass_lead', drums='march', rhythm='heroic', reverb=1.1),
    'horror':   dict(bpm=60,  mode='phrygian', key='C#', prog=[0, 1, 0, 1], lufs=-28, layers=dict(drone=.75, heartbeat=.45, scrape=.35, hits=.35, high=.35), rhythm='none', reverb=1.6),
    'wonder':   dict(bpm=90,  mode='lydian', key='G', prog=[0, 1, 0, 1], lufs=-29, layers=dict(arp=.6, pad=.6, lead=.5), arp='vibe', lead='glock', rhythm='sparse', reverb=1.4),
}
ALIASES = dict(happy='cheerful', joy='cheerful', peaceful='calm', relaxed='calm', suspense='tension', tense='tension', action='intense',
               battle='fight', war='fight', chase='intense', danger='tension', grief='sad', melancholy='sad', dark='horror', dread='horror',
               triumph='epic', heroic='epic', awe='wonder', curious='mystery', investigation='mystery', neutral='calm')


def _t(n):
    return np.arange(int(n)) / SR


# ---------------------------------------------------------------- extra instruments
def kick(v):
    t = _t(0.35 * SR); f = 45 + 80 * np.exp(-t / 0.03); ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * np.exp(-t / 0.16) + 0.3 * np.exp(-t / 0.004) * np.random.default_rng(1).standard_normal(len(t))) * v


def snare(v):
    t = _t(0.22 * SR); n = np.random.default_rng(2).standard_normal(len(t))
    nz = signal.sosfilt(signal.butter(2, [1500, 7000], 'bp', fs=SR, output='sos'), n) * np.exp(-t / 0.09)
    return (nz * 1.4 + 0.6 * np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05)) * v


def hat(v, open_=False):
    t = _t((0.25 if open_ else 0.06) * SR); n = np.random.default_rng(3).standard_normal(len(t))
    return signal.sosfilt(signal.butter(2, 7500, 'hp', fs=SR, output='sos'), n) * np.exp(-t / (0.09 if open_ else 0.018)) * v * 0.6


def clap(v):
    t = _t(0.2 * SR); n = np.random.default_rng(4).standard_normal(len(t))
    env = sum(np.exp(-np.clip(t - d, 0, None) / 0.008) * (t >= d) for d in (0, 0.011, 0.022)) + 0.6 * np.exp(-t / 0.06)
    return signal.sosfilt(signal.butter(2, [900, 4000], 'bp', fs=SR, output='sos'), n) * env * v * 0.7


def tom(v, f=110):
    t = _t(0.45 * SR); ph = 2 * np.pi * np.cumsum(f * (1 + 0.4 * np.exp(-t / 0.04))) / SR
    return np.sin(ph) * np.exp(-t / 0.22) * v


def taiko(v):
    t = _t(0.9 * SR); ph = 2 * np.pi * np.cumsum(62 * (1 + 0.5 * np.exp(-t / 0.05))) / SR
    slap = signal.sosfilt(signal.butter(2, [300, 2000], 'bp', fs=SR, output='sos'), np.random.default_rng(5).standard_normal(len(t))) * np.exp(-t / 0.02)
    return (np.sin(ph) * np.exp(-t / 0.35) + 0.5 * slap) * v


def heartbeat(v):
    t = _t(0.6 * SR); out = np.zeros(len(t))
    for d, a in ((0, 1.0), (0.22, 0.7)):
        tt = np.clip(t - d, 0, None); out += np.sin(2 * np.pi * 52 * tt) * np.exp(-tt / 0.07) * (t >= d) * a
    return out * v


def impact(v):
    t = _t(2.2 * SR); boom = np.sin(2 * np.pi * np.cumsum(38 + 60 * np.exp(-t / 0.08)) / SR) * np.exp(-t / 0.7)
    nz = signal.sosfilt(signal.butter(2, 2500, 'lp', fs=SR, output='sos'), np.random.default_rng(6).standard_normal(len(t))) * np.exp(-t / 0.25)
    return (boom + 0.5 * nz) * v


def saw(f, t, voices=3, det=7):
    out = np.zeros(len(t))
    for k in range(voices):
        ff = f * 2 ** ((k - (voices - 1) / 2) * det / 1200)
        out += signal.sawtooth(2 * np.pi * ff * t + k)
    return out / voices


def _lp(x, fc):
    return signal.sosfilt(signal.butter(2, min(fc, SR * 0.45), 'lp', fs=SR, output='sos'), x)


def string_stac(m, dur, v):
    """Staccato low strings (ostinato)."""
    f = M.hz(m); d = max(dur, 0.08); t = _t((d + 0.08) * SR)
    env = np.minimum(t / 0.006, 1) * np.exp(-t / (d * 0.55))
    return _lp(saw(f, t), 2200 + 1500 * v) * env * v


def drone(tones, dur, v):
    t = _t(dur * SR); out = np.zeros(len(t))
    for m in tones:
        out += saw(M.hz(m), t, 3, 9)
    lfo = 500 + 350 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t))
    y = np.zeros(len(t)); blk = 2048
    for i in range(0, len(t), blk):                          # slowly moving filter
        y[i:i + blk] = _lp(out[i:i + blk + 64], lfo[i])[:len(out[i:i + blk])]
    env = np.minimum(t / 1.2, 1) * np.minimum((dur - t) / 0.8, 1).clip(0, 1)
    return y * env * v / max(1, len(tones))


def brass(tones, dur, v, stab=False):
    d = 0.22 if stab else dur; t = _t((d + 0.15) * SR); out = np.zeros(len(t))
    for m in tones:
        out += saw(M.hz(m), t, 2, 5)
    att = 0.02 if stab else 0.18
    env = np.minimum(t / att, 1) * (np.exp(-t / 0.18) if stab else np.minimum((d + 0.15 - t) / 0.15, 1).clip(0, 1))
    cut = 700 + 2600 * np.minimum(t / (att * 3), 1) * (0.5 + v)
    y = np.zeros(len(t)); blk = 1024
    for i in range(0, len(t), blk):
        y[i:i + blk] = _lp(out[i:i + blk + 64], cut[i])[:len(out[i:i + blk])]
    return y * env * v / max(1, len(tones))


def epiano(m, dur, v):
    f = M.hz(m); t = _t((dur + 1.4) * SR)
    y = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.4) + 0.1 * np.sin(2 * np.pi * 7 * f * t) * np.exp(-t / 0.05))
    return y * np.exp(-t / 1.6) * np.minimum(t / 0.004, 1) * (1 + 0.12 * np.sin(2 * np.pi * 4.5 * t)) * v


def flute(m, dur, v):
    f = M.hz(m); t = _t((dur + 0.2) * SR); vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(t / 0.4, 1)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    breath = _lp(np.random.default_rng(7).standard_normal(len(t)), 3000) * 0.05
    env = np.minimum(t / 0.08, 1) * np.minimum((dur + 0.2 - t) / 0.2, 1).clip(0, 1)
    return (np.sin(ph) + 0.15 * np.sin(2 * ph) + breath) * env * v


def cello(m, dur, v):
    f = M.hz(m); t = _t((dur + 0.3) * SR); vib = 1 + 0.005 * np.sin(2 * np.pi * 5 * t) * np.minimum(t / 0.5, 1)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    y = _lp(signal.sawtooth(ph), 1400)
    env = np.minimum(t / 0.25, 1) * np.minimum((dur + 0.3 - t) / 0.3, 1).clip(0, 1)
    return y * env * v


def high_note(m, dur, v):
    t = _t(dur * SR); f = M.hz(m)
    y = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 1.06 * t)          # beating, uneasy
    return y * np.minimum(t / 1.0, 1) * np.minimum((dur - t) / 0.6, 1).clip(0, 1) * v


def scrape(dur, v):
    t = _t(dur * SR); n = np.random.default_rng(8).standard_normal(len(t))
    y = signal.sosfilt(signal.butter(2, [2500, 6000], 'bp', fs=SR, output='sos'), n) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.7 * t)) ** 3
    return y * np.minimum(t / 0.8, 1) * np.minimum((dur - t) / 0.8, 1).clip(0, 1) * v


LEADS = dict(flute=flute, cello=cello, glock=M.vibe, vibe=M.vibe, epiano_low=epiano, brass_lead=lambda m, d, v: brass([m], d, v))


# ---------------------------------------------------------------- harmony + melody
def scale_notes(key, mode):
    root = NOTE[key]; return root, MODES[mode]


def chord_of(root, sc, deg, octave=4, seventh=False):
    idx = [deg, deg + 2, deg + 4] + ([deg + 6] if seventh else [])
    out = []
    for i in idx:
        o, k = divmod(i, 7)
        out.append(12 * (octave + 1) + root + sc[k] + 12 * o)
    return out


def melody(rng, root, sc, prog, bars, beat, rhythm, lo=67, hi=84):
    """Seeded motif-based melody: a 2-bar motif repeated with variation, strong beats on chord tones."""
    pats = dict(slow=[[(0, 2), (2, 1.5)], [(0, 3)], [(0, 1), (1, 1), (2, 2)]],
                bouncy=[[(0, .5), (.5, .5), (1, 1), (2.5, .5), (3, 1)], [(0, .75), (.75, .25), (1, .5), (1.5, .5), (2, 1), (3, .5), (3.5, .5)]],
                sparse=[[(0, 2)], [(1, 1), (2, 2)], [(0, 1.5), (2.5, 1.5)]],
                heroic=[[(0, 1.5), (1.5, .5), (2, 2)], [(0, .5), (.5, .5), (1, 1), (2, 2)]])
    if rhythm not in pats:
        return []
    allowed = sorted({12 * o + root + d for o in range(3, 8) for d in sc if lo <= 12 * o + root + d <= hi})
    motif = [pats[rhythm][rng.integers(len(pats[rhythm]))] for _ in range(2)]
    notes = []; cur = allowed[len(allowed) // 2]
    for b in range(bars):
        deg = prog[b % len(prog)]; ct = chord_of(root, sc, deg, 5)
        pat = motif[b % 2] if (b // 2) % 2 == 0 or rng.random() < 0.5 else pats[rhythm][rng.integers(len(pats[rhythm]))]
        for k, (bt, d) in enumerate(pat):
            if k == 0 or bt % 1 == 0:
                cands = [n for n in allowed if (n - root) % 12 in [(c - root) % 12 for c in ct]]
            else:
                cands = allowed
            cands = sorted(cands, key=lambda n: abs(n - cur) + rng.random() * 3)
            cur = cands[0] if rng.random() < 0.7 else cands[min(1, len(cands) - 1)]
            notes.append((b * 4 * beat + bt * beat, cur, d * beat, 0.75 + 0.25 * rng.random()))
    return notes


# ---------------------------------------------------------------- one mood segment
def render_segment(mood, dur, seed, intensity=None, key=None, tail=2.5):
    P = MOODS[ALIASES.get(mood, mood)]
    rng = np.random.default_rng(seed)
    I = 0.8 if intensity is None else float(intensity)
    bpm = P['bpm'] * (0.92 + 0.16 * I) if mood in ('intense', 'fight', 'cheerful') else P['bpm']
    beat = 60 / bpm; bar = 4 * beat
    root, sc = scale_notes(key or P['key'], P['mode'])
    N = int((dur + tail) * SR); out = np.zeros((2, N)); wet_send = np.zeros((2, N))
    L = P['layers']; lv = lambda k: L.get(k, 0) * (0.6 + 0.5 * I)
    nbars = int(math.ceil(dur / bar))
    def add(x, t0, pan=0.0, send=0.3):
        if t0 >= dur:
            return
        M._add(out, x, t0, pan)
        M._add(wet_send, x * send, t0, pan)
    for b in range(nbars):
        tb = b * bar; deg = P['prog'][b % len(P['prog'])]
        ct = chord_of(root, sc, deg, 3, seventh=P['mode'] in ('major', 'lydian', 'dorian'))
        bassn = 12 * 3 + root + sc[deg % 7]
        hold = min(bar, dur - tb) + 0.3
        if lv('pad'):
            add(M.pad_note(ct, hold) * 0.16 * lv('pad'), tb, 0, 0.5)
        if lv('drone'):
            cl = [bassn - 12, bassn - 5] + ([bassn - 11] if mood in ('horror', 'tension') else [])
            add(drone(cl, hold, lv('drone') * 0.35), tb, 0, 0.4)
        if lv('brass'):
            if mood in ('fight', 'intense'):
                for bt in (0, 1.5, 3):
                    add(brass([n + 12 for n in ct], 0.25, lv('brass') * 0.35, stab=True), tb + bt * beat, 0.1, 0.3)
            else:
                add(brass([n + 12 for n in ct], hold - 0.2, lv('brass') * 0.3), tb, 0, 0.45)
        if lv('bass'):
            for bt, d in ((0, 1.8), (2, 1.8)):
                add(M.bass_note(bassn, d * beat, 0.45 * lv('bass'), 'root'), tb + bt * beat)
        if lv('bass8'):
            for k in range(8):
                add(M.bass_note(bassn + (12 if k % 4 == 3 else 0), 0.45 * beat, 0.42 * lv('bass8'), 'groove'), tb + k * beat / 2)
        if lv('ostinato'):
            step = 0.25 if mood in ('fight', 'tension') else 0.5
            pat = [0, 0, 7, 0, 3, 0, 7, 12] if mood != 'tension' else [0, 0, 1, 0]
            for k in range(int(4 / step)):
                add(string_stac(bassn + 12 + pat[k % len(pat)], step * beat * 0.8, 0.28 * lv('ostinato') * (1.15 if k % 4 == 0 else 0.85)), tb + k * step * beat, 0.25 * (-1) ** k, 0.2)
        if lv('arp'):
            inst = M.INST.get(P.get('arp', 'marimba'), M.marimba)
            seq = ct + [ct[1] + 12, ct[2] + 12]
            step = 0.5 if mood != 'wonder' else 0.25
            for k in range(int(4 / step)):
                add(inst(seq[k % len(seq)] + 12, 0.25, 0.2 * lv('arp')), tb + k * step * beat, 0.3 * (-1) ** k, 0.35)
        if lv('epiano'):
            for k, bt in enumerate((0, 1, 2, 3) if mood == 'calm' else (0, 1.5, 3)):
                add(epiano(ct[k % len(ct)] + 12, beat, 0.22 * lv('epiano')), tb + bt * beat, 0.2 * (-1) ** k, 0.5)
        if lv('shaker'):
            for k in range(8):
                add(M.shaker(0.35 * lv('shaker') * (1 if k % 2 else 0.5)), tb + k * beat / 2, 0.3, 0.1)
        if lv('hats'):
            for k in range(8):
                add(hat(0.3 * lv('hats') * (1 if k % 2 else 0.6)), tb + k * beat / 2, -0.25, 0.05)
        if lv('clap'):
            for bt in (1, 3):
                add(clap(0.5 * lv('clap')), tb + bt * beat, 0.05, 0.2)
        if lv('toms') and b % 2 == 0:
            add(tom(0.5 * lv('toms'), 90), tb, 0, 0.4)
        if lv('heartbeat'):
            for bt in (0, 2) if mood == 'tension' else (0,):
                add(heartbeat(0.7 * lv('heartbeat')), tb + bt * beat, 0, 0.05)
        if lv('ticks'):
            for k in range(8):
                add(hat(0.25 * lv('ticks')), tb + k * beat / 2, 0.4, 0.05)
        if lv('taiko'):
            for bt in ((0, 1.5, 2.5) if mood == 'fight' else (0, 2)):
                add(taiko(0.6 * lv('taiko')), tb + bt * beat, -0.1, 0.35)
        if lv('drums'):
            style = P.get('drums', 'drive')
            if style == 'fight':
                kicks, snares = (0, 0.75, 1.5, 2, 2.75, 3.5), (1, 3)
            elif style == 'march':
                kicks, snares = (0, 2), (1, 3, 3.5)
            else:
                kicks, snares = (0, 1, 2, 3), (1, 3)
            for bt in kicks:
                add(kick(0.9 * lv('drums')), tb + bt * beat, 0, 0.0)
            for bt in snares:
                add(snare(0.55 * lv('drums')), tb + bt * beat, 0.05, 0.25)
            for k in range(16 if style != 'march' else 8):
                st = 0.25 if style != 'march' else 0.5
                add(hat(0.22 * lv('drums') * (1 if k % 2 else 0.6), open_=(style == 'drive' and k % 8 == 6)), tb + k * st * beat, -0.3, 0.05)
        if lv('hits') and b % 2 == 0:
            add(impact(0.45 * lv('hits')), tb, 0, 0.3)
        if lv('high') and b % 2 == 0:
            add(high_note(12 * 6 + root + sc[1], min(2 * bar, dur - tb) + 0.5, 0.06 * lv('high')), tb, 0.4, 0.6)
        if lv('scrape') and b % 2 == 1:
            add(scrape(min(bar, dur - tb) + 0.3, 0.12 * lv('scrape')), tb, -0.4, 0.5)
    if lv('lead'):
        fn = LEADS.get(P.get('lead', 'vibe'), M.vibe)
        lo, hi = (55, 72) if P.get('lead') in ('cello', 'epiano_low') else (67, 86)
        for t0, m, d, v in melody(rng, root, sc, P['prog'], nbars, beat, P.get('rhythm', 'sparse'), lo, hi):
            add(fn(m, d, 0.3 * lv('lead') * v), t0, 0.12, 0.45)
    if P.get('riser_end') and dur > 3:
        add(_riser(2.2, 0.3), dur - 2.2, 0, 0.3)
    # reverb (per segment, so each mood has its own space)
    rt = 1.2 + P.get('reverb', 1.0); n = int(min(rt + 0.6, 3.5) * SR); t = _t(n)
    irs = [signal.sosfilt(signal.butter(2, 6000, 'lp', fs=SR, output='sos'), rng.standard_normal(n)) * np.exp(-t * 6.9 / rt) for _ in range(2)]
    irs = [x / np.sqrt((x ** 2).sum()) for x in irs]
    wet = np.stack([signal.fftconvolve(wet_send[c], irs[c])[:N] for c in (0, 1)]) * 1.6 * P.get('reverb', 1.0)
    y = out + wet
    y = signal.sosfilt(signal.butter(2, 35, 'hp', fs=SR, output='sos'), y, axis=1)
    y = M._peak_eq(y, 2200, -3.5, 0.9)                         # leave room for the voice
    # per-mood level (RMS-based; ~LUFS for these spectra)
    body = y[:, :int(dur * SR)]
    rms = np.sqrt(np.mean(body ** 2) + 1e-12)
    target = 10 ** ((P['lufs'] + 0.7) / 20)
    y *= target / rms
    return y


def _riser(d, v):
    t = _t(d * SR); u = t / d; f = 180 * (1500 / 180) ** u; ph = 2 * np.pi * np.cumsum(f) / SR
    nz = signal.sosfilt(signal.butter(2, [1500, 7000], 'bp', fs=SR, output='sos'), np.random.default_rng(9).standard_normal(len(t))) * 0.4
    return (0.5 * np.sin(ph) + 0.25 * np.sin(1.5 * ph) + nz) * u ** 2.2 * v


def compose_score(score):
    dur = score['duration']; segs = sorted(score['segments'], key=lambda s: s['t0'])
    N = int(round(dur * SR)); mix = np.zeros((2, N + int(3 * SR)))
    for i, s in enumerate(segs):
        t0, t1 = s['t0'], min(s['t1'], dur)
        mood = ALIASES.get(s['mood'], s['mood'])
        if mood not in MOODS:
            raise ValueError(f"unknown mood {s['mood']} (known: {', '.join(list(MOODS) + list(ALIASES))})")
        trans = s.get('in', 'crossfade' if i else 'fade')
        xf = {'cut': 0.06, 'impact': 0.05, 'crossfade': 0.9, 'swell': 1.8, 'riser': 0.4, 'fade': 0.6}.get(trans, 0.9)
        nxt = segs[i + 1] if i + 1 < len(segs) else None
        out_xf = {'cut': 0.06, 'impact': 0.05, 'crossfade': 0.9, 'swell': 1.8, 'riser': 0.4}.get(nxt.get('in', 'crossfade'), 0.9) if nxt else 1.5
        start = max(0.0, t0 - xf / 2)
        seg_len = (t1 + out_xf / 2) - start
        y = render_segment(mood, seg_len, score.get('seed', 1) * 100 + i, s.get('intensity'), s.get('key', score.get('key')), tail=0.0)
        n = y.shape[1]; tt = np.arange(n) / SR
        fin = np.clip(tt / max(xf, 1e-3), 0, 1); fout = np.clip((seg_len - tt) / max(out_xf, 1e-3), 0, 1)
        if nxt is None:
            fout = np.clip((seg_len - tt) / score.get('fade_out', 1.8), 0, 1)
        env = np.sin(fin * np.pi / 2) * np.sin(fout * np.pi / 2)        # equal-power crossfade
        i0 = int(start * SR); mix[:, i0:i0 + n] += y * env
        lv = 10 ** (MOODS[mood]['lufs'] / 20) * 6
        if trans == 'impact':
            M._add(mix, impact(lv * 0.7), t0, 0)
        if trans == 'riser' and t0 > 2.5:
            M._add(mix, _riser(2.4, lv * 0.8), t0 - 2.4, 0)
        if trans == 'swell' and t0 > 1.5:
            M._add(mix, M.pad_note([60, 64, 67, 71], 2.5) * lv * 0.3 * np.linspace(0, 1, int(3.5 * SR))[None, :], t0 - 1.5, 0)
    mix = mix[:, :N]
    pk = np.abs(mix).max()
    if pk > 0.84:
        mix = np.tanh(mix / 0.84) * 0.84
    return mix


def write(score, out):
    import subprocess, tempfile
    from scipy.io import wavfile
    y = compose_score(score)
    w = tempfile.mktemp(suffix='.wav'); wavfile.write(w, SR, y.T.astype(np.float32))
    if out.lower().endswith('.mp3'):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', w, '-c:a', 'libmp3lame', '-b:a', '256k', out], check=True)
    else:
        subprocess.run(['cp', w, out], check=True)
    I, P = M.measure(out)
    segs = []
    for s in score['segments']:
        a, b = int(s['t0'] * SR), int(min(s['t1'], score['duration']) * SR)
        r = np.sqrt(np.mean(y[:, a:b] ** 2) + 1e-12); segs.append(f"{s['mood']}:{20 * math.log10(r):.1f}dB")
    return dict(file=out, seconds=round(y.shape[1] / SR, 3), lufs=I, true_peak_dbfs=P, segment_rms=segs)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('score'); ap.add_argument('out'); ap.add_argument('--list', action='store_true')
    a = ap.parse_args()
    print(json.dumps(write(json.load(open(a.score)), a.out)))
