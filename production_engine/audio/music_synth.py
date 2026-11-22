#!/usr/bin/env python3
"""Original, royalty-free music-bed synthesiser (numpy/scipy). Cue sheet (JSON) -> mastered WAV/MP3.

  python3 tools/make_music.py projects/video_NNN/audio/music_cue.json projects/video_NNN/audio/music.mp3 [--target-lufs -28]

Cue sheet (all times follow a bar grid so the music is musical; sections are placed on bars):
{ "title": "...", "duration": 43.0, "bpm": 96, "seed": 1, "fade_out": 1.6, "lowpass_hz": 9000, "reverb": 1.0,
  "sections": [ { "bar": 1, "name": "intro",                 # 1-based bar; start time = (bar-1)*4*60/bpm
       "chords": ["Cmaj7", "Am7"],                           # one chord per bar, cycled; names: C Am Fmaj7 G7 Dm7 Csus4 Bdim Bm7b5 Cadd9 Dm9 ...
       "layers": {"pad": .5, "bass": 0, "arp": 0, "mel": .6, "shaker": 0, "pulse": 0},   # 0..1 level per layer in this section
       "bass_style": "groove|sustain|root", "arp": "up8|pizz|sparkle", "arp_inst": "marimba|vibe|pluck|pizz", "arp_oct": 0,
       "mel_inst": "vibe|marimba|pluck|pizz", "mel": [[beat_from_section_start, "E5", dur_beats, velocity], ...] } ],
  "risers": [ {"t0": 10.6, "t1": 12.5, "level": .5, "f0": 200, "f1": 1400} ] }
Mastering: warm EQ with a speech-friendly dip (~2.2 kHz), loudness-normalised to --target-lufs (default -28 LUFS = about 12 dB
under a -16 LUFS voiceover, so the file can be dropped under narration at 100 % gain)."""
import json, os, re, subprocess, sys, tempfile
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 44100
_N = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
QUAL = {'': [0, 4, 7], 'm': [0, 3, 7], 'maj7': [0, 4, 7, 11], 'm7': [0, 3, 7, 10], '7': [0, 4, 7, 10], 'sus2': [0, 2, 7], 'sus4': [0, 5, 7],
        'dim': [0, 3, 6], 'm7b5': [0, 3, 6, 10], 'add9': [0, 4, 7, 14], 'm9': [0, 3, 7, 10, 14], '6': [0, 4, 7, 9], 'maj9': [0, 4, 7, 11, 14]}
AMP = dict(pad=0.16, bass=0.5, mel=0.33, arp=0.2, shaker=0.12, pulse=0.55, riser=0.25)


def midi(x):
    if isinstance(x, (int, float)):
        return int(x)
    m = re.fullmatch(r'([A-G])([#b]?)(-?\d)', x)
    return 12 * (int(m[3]) + 1) + _N[m[1]] + (1 if m[2] == '#' else -1 if m[2] == 'b' else 0)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def chord(name):
    m = re.fullmatch(r'([A-G][#b]?)(.*)', name)
    root = midi(m[1] + '0') % 12
    ivs = QUAL[m[2]]
    tones = [48 + root + i for i in ivs]
    if np.mean(tones) > 64:
        tones = [t - 12 for t in tones]
    bass = 36 + root
    if bass >= 47:
        bass -= 12
    return tones, bass, root


# ---------------------------------------------------------------- instruments (mono float arrays)
def _t(n):
    return np.arange(n) / SR


def vibe(m, dur, vel):
    f = hz(m); n = int((dur + 1.8) * SR); t = _t(n); k = (440 / f) ** 0.25
    y = np.sin(2 * np.pi * f * t) * np.exp(-t / (1.7 * k)) + 0.32 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / (0.5 * k)) + 0.08 * np.sin(2 * np.pi * 10.1 * f * t) * np.exp(-t / 0.12)
    y *= 1 + 0.22 * np.sin(2 * np.pi * 5.0 * t)
    y *= np.minimum(t / 0.004, 1)
    rel = np.clip((dur + 1.0 - t) / 1.0, 0, 1) if dur < 1.0 else 1
    return y * vel * rel


def marimba(m, dur, vel):
    f = hz(m); n = int(0.9 * SR); t = _t(n); k = (440 / f) ** 0.3
    y = np.sin(2 * np.pi * f * t) * np.exp(-t / (0.32 * k)) + 0.45 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / (0.09 * k)) + 0.12 * np.sin(2 * np.pi * 9.9 * f * t) * np.exp(-t / 0.03)
    return y * np.minimum(t / 0.002, 1) * vel


def pluck(m, dur, vel, decay=3.0):
    f = hz(m); n = int(1.0 * SR); t = _t(n); y = np.zeros(n)
    for h in range(1, 12):
        if f * h > 9000:
            break
        y += np.sin(2 * np.pi * f * h * t) * np.exp(-t * (decay + 5.5 * h)) / h ** 1.15
    return y * np.minimum(t / 0.002, 1) * vel


def pizz(m, dur, vel):
    return pluck(m, dur, vel, decay=7.0)


INST = dict(vibe=vibe, marimba=marimba, pluck=pluck, pizz=pizz)


def pad_note(tones, dur, att=0.7, rel=1.0):
    """Warm detuned pad; returns stereo (2,n)."""
    n = int((dur + rel) * SR); t = _t(n); out = np.zeros((2, n))
    env = np.clip(t / att, 0, 1) ** 1.5 * np.clip((dur + rel - t) / rel, 0, 1)
    for m in tones:
        f = hz(m)
        for c, cents in ((0, 6), (1, -6)):
            ff = f * 2 ** (cents / 1200)
            y = sum(np.sin(2 * np.pi * ff * h * t + 0.7 * h) / h for h in range(1, 7) if ff * h < 9000)
            out[c] += y
        out += 0.6 * np.sin(2 * np.pi * f * t)
    return out * env / len(tones)


def bass_note(m, dur, vel, style):
    f = hz(m); n = int((dur + 0.15) * SR); t = _t(n)
    tau = 0.55 if style != 'sustain' else 1.6
    y = (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)) * np.exp(-t / tau)
    return y * np.minimum(t / 0.01, 1) * np.clip((dur + 0.15 - t) / 0.15, 0, 1) * vel


_rng = np.random.default_rng(7)


def shaker(vel):
    n = int(0.14 * SR); t = _t(n)
    y = signal.sosfilt(signal.butter(2, 5000, 'hp', fs=SR, output='sos'), _rng.standard_normal(n)) * np.exp(-t / 0.032)
    return y * vel * 0.5


def thump(vel):
    n = int(0.5 * SR); t = _t(n)
    ph = 2 * np.pi * (48 * t + 38 * 0.05 * (1 - np.exp(-t / 0.05)))
    return np.sin(ph) * np.exp(-t / 0.17) * vel


def riser(t0, t1, level, f0, f1, n_total):
    n = int((t1 - t0) * SR); t = _t(n); u = t / (t1 - t0); env = u ** 2.2 * np.clip((t1 - t0 - t) / 0.12, 0, 1)
    f = f0 * (f1 / f0) ** u; ph = 2 * np.pi * np.cumsum(f) / SR
    tone = 0.5 * np.sin(ph) + 0.25 * np.sin(1.5 * ph)
    nz = signal.sosfilt(signal.butter(2, [1500, 7000], 'bp', fs=SR, output='sos'), _rng.standard_normal(n)) * 0.4
    return (tone + nz) * env * level


# ---------------------------------------------------------------- composition
def _pan(sig, p):
    a = (p + 1) * np.pi / 4
    return np.stack([sig * np.cos(a), sig * np.sin(a)])


def _add(bus, x, t0, pan=0.0):
    i = int(round(t0 * SR))
    if i < 0 or i >= bus.shape[1]:
        return
    x2 = _pan(x, pan) if x.ndim == 1 else x
    j = min(bus.shape[1], i + x2.shape[1]); bus[:, i:j] += x2[:, :j - i]


def _peak_eq(x, f0, gain_db, q):
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + al * A, -2 * c, 1 - al * A]); a = np.array([1 + al / A, -2 * c, 1 - al / A])
    return signal.lfilter(b / a[0], a / a[0], x, axis=1)


def measure(path):
    r = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True)
    s = r.stderr[r.stderr.rfind('Summary:'):]
    return float(re.search(r'I:\s+(-?[\d.]+) LUFS', s)[1]), float(re.search(r'Peak:\s+(-?[\d.]+) dBFS', s)[1])


def compose(cue):
    global _rng
    _rng = np.random.default_rng(cue.get('seed', 1)); rng = np.random.default_rng(cue.get('seed', 1) + 100)
    dur = cue['duration']; bpm = cue['bpm']; beat = 60 / bpm; bar = 4 * beat; N = int(round(dur * SR))
    buses = {k: np.zeros((2, N)) for k in ('pad', 'mel', 'arp', 'bass', 'perc', 'fx')}
    secs = sorted(cue['sections'], key=lambda s: s['bar'])
    for i, s in enumerate(secs):
        s['t0'] = (s['bar'] - 1) * bar; s['t1'] = (secs[i + 1]['bar'] - 1) * bar if i + 1 < len(secs) else dur
    for s in secs:
        L = s.get('layers', {}); nb = int(np.ceil((s['t1'] - s['t0']) / bar - 1e-6)); ch = s['chords']
        names = [ch[b % len(ch)] for b in range(nb)]
        # pad: merge identical consecutive chords
        if L.get('pad', 0) > 0:
            b = 0
            while b < nb:
                e = b
                while e + 1 < nb and names[e + 1] == names[b]:
                    e += 1
                tones, _, _ = chord(names[b]); t0 = s['t0'] + b * bar; hold = min((e - b + 1) * bar + 0.25, dur - t0 + 0.5)
                _add(buses['pad'], pad_note(tones, hold) * AMP['pad'] * L['pad'], t0); b = e + 1
        for b in range(nb):
            tb = s['t0'] + b * bar; tones, bass, root = chord(names[b])
            if tb >= s['t1'] - 1e-6:
                continue
            if L.get('bass', 0) > 0:
                st = s.get('bass_style', 'groove')
                pat = {'groove': [(0, 0, .9, .9), (1.5, 7, .55, .5), (2, 0, .8, .9), (3.25, 12, .5, .4)], 'sustain': [(0, 0, 3.8, .8)], 'root': [(0, 0, 1.6, .9), (2, 0, 1.6, .7)]}[st]
                for bt, off, d, v in pat:
                    if tb + bt * beat < s['t1']:
                        _add(buses['bass'], bass_note(bass + off, d * beat, v * AMP['bass'] * L['bass'], st), tb + bt * beat, -0.05)
            if L.get('arp', 0) > 0 and s.get('arp'):
                kind = s['arp']; inst = INST[s.get('arp_inst', 'marimba')]; oc = 12 * (1 + s.get('arp_oct', 0))
                beats = {'up8': [0, .5, 1, 1.5, 2, 2.5, 3, 3.5], 'pizz': [0, 1, 1.5, 2, 3, 3.5], 'sparkle': [i * .25 for i in range(16)]}[kind]
                nt = len(tones); seq = list(range(nt)) + list(range(nt - 2, 0, -1)) if nt > 1 else [0]
                for k, bt in enumerate(beats):
                    if tb + bt * beat >= s['t1']:
                        break
                    mm = tones[seq[k % len(seq)]] + oc + (12 if kind == 'sparkle' else 0)
                    v = AMP['arp'] * L['arp'] * (0.75 + 0.25 * ((k % 2) == 0)) * (1 + 0.1 * rng.standard_normal())
                    _add(buses['arp'], INST[s.get('arp_inst', 'marimba')](mm, 0.25, v), tb + bt * beat + 0.004 * rng.standard_normal(), 0.25 * (-1) ** k)
            if L.get('shaker', 0) > 0:
                for bt in (0, .5, 1, 1.5, 2, 2.5, 3, 3.5):
                    if tb + bt * beat < s['t1']:
                        _add(buses['perc'], shaker((0.9 if bt % 1 else 0.4) * L['shaker'] * AMP['shaker'] * 3), tb + bt * beat, 0.3 * (1 if bt % 1 else -1))
            if L.get('pulse', 0) > 0:
                for bt, v in ((0, 1.0), (0.75, 0.6)):
                    if tb + bt * beat < s['t1']:
                        _add(buses['perc'], thump(v * AMP['pulse'] * L['pulse']), tb + bt * beat)
        if L.get('mel', 0) > 0:
            inst = INST[s.get('mel_inst', 'vibe')]
            for bt, nm, d, v in s.get('mel', []):
                t0 = s['t0'] + bt * beat + 0.005 * rng.standard_normal()
                if t0 < s['t1'] + 0.01:
                    _add(buses['mel'], inst(midi(nm), d * beat, AMP['mel'] * L['mel'] * v), max(t0, 0), 0.15 * np.sign(midi(nm) - 72))
    for r in cue.get('risers', []):
        _add(buses['fx'], riser(r['t0'], r['t1'], r['level'] * AMP['riser'], r.get('f0', 200), r.get('f1', 1400), N), r['t0'])
    # reverb
    rt = 2.2; n = int(2.6 * SR); t = _t(n); wet_amt = cue.get('reverb', 1.0)
    send = dict(pad=.35, mel=.32, arp=.28, bass=0, perc=.08, fx=.3)
    irs = [signal.sosfilt(signal.butter(2, 5500, 'lp', fs=SR, output='sos'), rng.standard_normal(n)) * np.exp(-t * 6.9 / rt) for _ in range(2)]
    irs = [np.concatenate([np.zeros(int(.02 * SR)), x])[:n] for x in irs]; irs = [x / np.sqrt((x ** 2).sum()) for x in irs]
    drysum = sum(buses.values()); sendsum = sum(buses[k] * send[k] for k in buses)
    wet = np.stack([signal.fftconvolve(sendsum[c], irs[c])[:N] for c in (0, 1)]) * 2.2 * wet_amt
    y = drysum + wet
    # speech-friendly EQ + warmth
    y = signal.sosfilt(signal.butter(2, 40, 'hp', fs=SR, output='sos'), y, axis=1)
    y = signal.sosfilt(signal.butter(2, cue.get('lowpass_hz', 9000), 'lp', fs=SR, output='sos'), y, axis=1)
    y = _peak_eq(y, 2200, -3.0, 0.9)
    fo = int(cue.get('fade_out', 1.5) * SR)
    y[:, -fo:] *= (0.5 * (1 + np.cos(np.linspace(0, np.pi, fo))))[None]
    fi = int(cue.get('fade_in', 0.4) * SR); y[:, :fi] *= np.linspace(0, 1, fi)[None]
    return y


def master_and_write(y, out, target_lufs=-28.0, keep_wav=False):
    tmp = tempfile.mkdtemp(); w = os.path.join(tmp, 'm.wav')
    wavfile.write(w, SR, (y.T / (np.abs(y).max() + 1e-9) * 0.5).astype(np.float32))
    I, _ = measure(w); g = 10 ** ((target_lufs - I) / 20); y = (y.T / (np.abs(y).max() + 1e-9) * 0.5 * g).astype(np.float32)
    pk = np.abs(y).max()
    if pk > 0.84:
        y = np.tanh(y / 0.84) * 0.84
    wavfile.write(w, SR, y)
    base, ext = os.path.splitext(out)
    if ext.lower() == '.mp3':
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', w, '-c:a', 'libmp3lame', '-b:a', '256k', out], check=True)
    else:
        subprocess.run(['cp', w, out], check=True)
    if keep_wav and ext.lower() == '.mp3':
        subprocess.run(['cp', w, base + '.wav'], check=True)
    I2, P2 = measure(out)
    return dict(file=out, seconds=round(len(y) / SR, 3), lufs=I2, true_peak_dbfs=P2)


def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('cue'); ap.add_argument('out'); ap.add_argument('--target-lufs', type=float, default=-28.0)
    ap.add_argument('--keep-wav', action='store_true')
    a = ap.parse_args(); cue = json.load(open(a.cue))
    print(json.dumps(master_and_write(compose(cue), a.out, a.target_lufs, a.keep_wav)))


if __name__ == '__main__':
    main()
