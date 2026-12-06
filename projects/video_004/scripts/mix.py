# Audio mix for video_004: VO untouched + music bed (crossfaded on story beats) + SFX on visible actions.
# LICENCE RULE: only public-domain / CC0 music (FreePD dedications, see data/audio_licences.json), CC0 SFX packs and
# self-synthesised sounds (scripts/synthfx.py). Nothing that requires a credit.
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
PIPE = _os.environ.get("PIPELINE", _os.path.join(ROOT, "..", "..", "pipeline"))
_sys.path.insert(0, PIPE); _sys.path.insert(0, _os.path.join(ROOT, "scripts"))
import numpy as np, subprocess, scipy.io.wavfile as W, os, json, glob
SR = 44100
A = ROOT + "/audio"
S = A + "/sfx"

def load(path, sr=SR):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)

def db(v): return 10 ** (v / 20)

def load_vo(path):
    """The VO exactly as delivered: same samples in both channels (ffmpeg's -ac 2 upmix would lower it by 3 dB)."""
    import scipy.io.wavfile as _W
    sr_, v = _W.read(path); assert sr_ == SR, sr_
    v = v.astype(np.float32) / (32768.0 if v.dtype == np.int16 else 1.0)
    return np.stack([v, v], 1) if v.ndim == 1 else v[:, :2].copy()
vo = load_vo(A + "/vo.wav"); N = len(vo); T = N / SR
bed = np.zeros_like(vo); fx = np.zeros_like(vo)

def place(buf, clip, t, gain_db, fade_in=0.0, fade_out=0.05, dur=None):
    i0 = int(t * SR)
    if i0 >= len(buf): return
    c = clip.copy()
    if dur: c = c[:int(dur * SR)]
    n = min(len(c), len(buf) - i0)
    c = c[:n] * db(gain_db)
    if fade_in > 0:
        k = min(n, int(fade_in * SR)); c[:k] *= np.linspace(0, 1, k)[:, None]
    if fade_out > 0:
        k = min(n, int(fade_out * SR)); c[n - k:] *= np.linspace(1, 0, k)[:, None]
    buf[i0:i0 + n] += c

def norm(clip, target_db):
    """scale clip so its active RMS = target_db (dBFS)"""
    a = np.abs(clip).mean(1); act = clip[a > a.max() * 0.05] if a.max() > 0 else clip
    return clip * db(target_db - rms_db(act))

# ---------------------------------------------------------------- music
VO_DB = -15.9                         # VO speech median RMS (measured on the exact dual-mono VO)
MUS_DB = VO_DB - 18.5                 # bed 18-19 dB under the voice (references: 17-22 dB)
cues = [  # (file, src_offset_s, start_s, end_s, gain_offset_db)   all public domain (FreePD)
    ("Dragon Dance", 10.0, 0.0, 24.3, 0.0),             # epic Asian build: the army arrives
    ("Chill China Glitter", 5.0, 23.3, 40.4, -1.0),     # calm plucked strings: the gamble, the zither
    ("Beginning of Conflict", 15.0, 39.4, 59.6, 1.0),   # steady war drums: Sima's doubt, imagined ambush
    ("Chill China Love", 5.0, 58.6, T, -0.5),           # resolution
]
XF = 1.0
for k, (name, off, a, b, gd) in enumerate(cues):
    m = load(f"{A}/music_cc0/{name}.mp3")
    seg = m[int(off * SR): int((off + (b - a)) * SR)]
    seg = norm(seg, MUS_DB + gd)
    fi = XF if k > 0 else 0.3; fo = XF if k < len(cues) - 1 else 0.25
    place(bed, seg, a, 0.0, fade_in=fi, fade_out=fo)
import synthfx as SF
place(bed, norm(SF.sting(3.2), MUS_DB + 4), 52.95 - 0.9, 0.0, fade_in=0.02, fade_out=1.0)

# gentle ducking of the bed while the voice speaks (bed rises ~3 dB in gaps, like the references)
h = int(0.05 * SR)
env = np.sqrt(np.convolve(vo.mean(1) ** 2, np.ones(h) / h, 'same'))
speak = (20 * np.log10(env + 1e-9) > -38).astype(np.float32)
sm = np.convolve(speak, np.ones(int(0.25 * SR)) / int(0.25 * SR), 'same')
duck = db(-2.5) * sm + db(0.5) * (1 - sm)
bed *= duck[:, None]

# ---------------------------------------------------------------- sfx library
def f(p): return load(p)
CC0_PACKS = ("100-CC0-SFX_0", "100-CC0-wood-metal-SFX", "52_cc0_drums_and_synths_")
def g(pat):
    fs = sorted(p for pk in CC0_PACKS for p in glob.glob(f"{S}/{pk}/**/{pat}", recursive=True))
    if not fs: raise SystemExit("missing CC0 sfx " + pat)
    return f(fs[0])
g0 = g
L = {   # self-synthesised (no licence) or from the CC0 packs only
    'rumble': SF.rumble(3.6), 'wardrum': SF.war_drums(3.8, 104, 1), 'wind': SF.wind(2.4), 'creak': g0("door_open_01.ogg"),
    'trot': SF.hooves(2.8), 'crowd': SF.crowd(2.2), 'whoosh': SF.whoosh(1.2, 200, 2600), 'shake': SF.rattle(2.0),
    'horn': SF.horn(1.8, 98),
}
L['gong'] = g("gong_01.ogg"); L['gong2'] = g("gong_02.ogg"); L['slam'] = g("wood_slam_02.ogg"); L['slam2'] = g("wood_slam_04.ogg")
L['woodhit'] = g("wood_hit_03.ogg"); L['woodhit2'] = g("wood_hit_06.ogg"); L['fall'] = g("wood_falling_02.ogg"); L['fall2'] = g("wood_falling_05.ogg")
L['squeak'] = g("wood_squeak_01.ogg"); L['squeak2'] = g("wood_squeak_02.ogg"); L['metal'] = g("metal_06.ogg"); L['metal2'] = g("metal_09.ogg")
L['tools'] = g("tools_03.ogg"); L['paper'] = g("paper_02.ogg")
L['swish'] = [SF.whoosh(d, f0, f1) for d, f0, f1 in ((0.45, 400, 3500), (0.55, 300, 2800), (0.4, 500, 4200), (0.6, 250, 2400))]

rng = np.random.default_rng(7)
def synth_brush(dur):
    n = int(dur * SR); x = rng.standard_normal(n).astype(np.float32)
    # band-limited hiss with a sweep envelope
    k = 64; x = np.convolve(x, np.ones(k) / k, 'same') * 2.0 + x * 0.15
    e = np.sin(np.linspace(0, np.pi, n)) ** 1.5
    return np.stack([x * e, x * e * 0.9], 1)
def synth_crackle(dur):
    n = int(dur * SR); x = np.zeros(n, np.float32)
    for i in rng.integers(0, n - 200, int(dur * 40)): x[i:i + 60] += rng.standard_normal(60) * np.exp(-np.arange(60) / 10) * rng.uniform(0.2, 1)
    return np.stack([x, x], 1)
def synth_heart(n_beats=3, bpm=72):
    per = 60 / bpm; out = np.zeros(int((n_beats * per + 0.5) * SR), np.float32); t = np.arange(int(0.18 * SR)) / SR
    th = np.sin(2 * np.pi * 52 * t) * np.exp(-t * 22)
    for b in range(n_beats):
        for o, a in ((0, 1.0), (0.22, 0.6)):
            i = int((b * per + o) * SR); out[i:i + len(th)] += th * a
    return np.stack([out, out], 1)

# ---------------------------------------------------------------- sfx cue sheet (time s, key, level dBFS RMS target, opts)
FX = VO_DB - 9    # typical hit level (SFX stay under the voice)
cues = [
    (0.00, 'rumble', FX - 2, dict(dur=3.6, fi=0.2, fo=0.8)), (0.00, 'wardrum', FX - 3, dict(dur=3.7, fi=0.05, fo=0.6)),
    (3.30, 'swish', FX - 5, {}), (3.50, 'wind', FX - 10, dict(dur=1.6, fi=0.2, fo=0.4)),
    (5.05, 'creak', FX - 1, dict(dur=0.75, fo=0.1)), (5.72, 'slam', FX + 1, {}), (5.74, 'slam2', FX - 2, {}),
    (6.40, 'gong2', FX - 6, dict(fo=1.0, dur=1.8)),
    (8.05, 'swish', FX - 6, {}), (8.2, 'wind', FX - 9, dict(dur=2.2, fi=0.3, fo=0.5)),
    (10.30, 'shake', FX - 4, dict(dur=2.0, fi=0.3, fo=0.6)), (10.4, 'rumble', FX - 3, dict(dur=2.0, fi=0.4, fo=0.4)),
    (12.25, 'trot', FX - 3, dict(dur=2.6, fi=0.05, fo=0.3)), (12.25, 'wardrum', FX - 8, dict(dur=2.6, fi=0.3, fo=0.4)),
    (14.75, 'whoosh', FX + 1, dict(dur=1.4, fo=0.3)),
    (16.25, 'swish', FX - 7, {}), (19.5, 'swish', FX - 7, {}),
    (20.15, 'woodhit2', FX - 6, {}), (20.55, 'woodhit2', FX - 8, {}),
    (21.55, 'crowd', FX - 7, dict(dur=2.2, fi=0.1, fo=0.5)),
    (23.85, 'swish', FX - 6, {}), (24.35, 'swish', FX - 7, {}),
    (25.75, 'fall', FX - 3, {}), (26.0, 'fall2', FX - 4, {}), (26.35, 'fall', FX - 5, {}), (27.15, 'fall2', FX - 8, {}),
    (27.35, 'woodhit', FX, {}), (27.55, 'woodhit', FX - 1, {}), (27.95, 'swish', FX - 3, {}), (28.12, 'paper', FX - 4, {}),
    (29.05, 'swish', FX - 6, {}), (29.25, 'creak', FX - 1, dict(dur=0.85, fo=0.15)), (30.02, 'slam', FX + 1, {}), (30.04, 'slam2', FX - 2, {}),
    (31.55, 'swish', FX - 7, {}),
    (35.0, 'swish', FX - 7, {}),
    (36.70, 'tools', FX - 9, {}),
    (37.65, 'swish', FX - 8, {}),
    (39.75, 'trot', FX - 3, dict(dur=2.6, fi=0.2, fo=0.6)), (42.35, 'metal', FX - 6, {}),
    (42.95, 'whoosh', FX - 4, dict(dur=1.2, fo=0.3)),
    (46.25, 'metal2', FX - 8, {}),
    (48.25, 'swish', FX - 5, {}),
    (54.90, 'whoosh', FX - 2, dict(dur=1.3, fo=0.3)), (55.3, 'squeak', FX - 4, {}), (55.7, 'squeak2', FX - 4, {}), (56.1, 'squeak', FX - 5, {}),
    (57.40, 'swish', FX - 4, {}), (58.45, 'gong', FX - 1, dict(fo=1.5, dur=2.5)), (58.5, 'horn', FX - 3, dict(fo=0.6)), (58.8, 'crowd', FX - 7, dict(dur=1.4, fi=0.1, fo=0.6)),
    (59.15, 'metal', FX - 5, {}), (59.5, 'metal2', FX - 6, {}), (59.3, 'rumble', FX - 4, dict(dur=3.0, fi=0.4, fo=0.8)), (59.3, 'wardrum', FX - 10, dict(dur=2.8, fi=0.5, fo=0.8)),
    (62.10, 'swish', FX - 7, {}), (62.1, 'wind', FX - 10, dict(dur=1.6, fi=0.2, fo=0.5)),
    (63.65, 'swish', FX - 7, {}), (64.45, 'gong2', FX - 7, dict(fo=0.8)),
]
si = 0
for t, key, lvl, o in cues:
    clip = L[key]
    if isinstance(clip, list): clip = clip[si % len(clip)]; si += 1
    if o.get('dur'): clip = clip[:int(o['dur'] * SR)]
    place(fx, norm(clip, lvl), t, 0.0, fade_in=o.get('fi', 0.005), fade_out=o.get('fo', 0.08))
# synthesised: broom sweeps (31.6-35.0), incense crackle (36.75-37.7), heartbeat (53.0-54.9)
for k in range(9):
    place(fx, norm(synth_brush(0.45), FX - 9 - (k % 3)), 31.6 + k * 0.37, 0.0, 0.02, 0.05)
place(fx, norm(synth_crackle(1.0), FX - 12), 36.75, 0.0, 0.05, 0.2)
place(fx, norm(synth_heart(3, 66), FX - 2), 53.0, 0.0, 0.01, 0.2)
# footsteps up the stairs
for k in range(1, 5): place(fx, norm(L['woodhit2'], FX - 12), 35.0 - 4 / 30 + k / 2.4, 0.0)

mix = vo + bed + fx
pk = np.abs(mix).max()
print("bed rms", round(rms_db(bed), 1), "fx rms", round(rms_db(fx), 1), "mix peak", round(20 * np.log10(pk), 2))
# no limiter, no processing of the VO: where VO + bed would exceed full scale, only the bed/SFX is turned down there
from scipy.ndimage import minimum_filter1d, uniform_filter1d
bf = bed + fx
tot = vo + bf
need = np.ones(N, np.float32)
over = np.abs(tot).max(1) > 0.995
if over.any():
    with np.errstate(divide='ignore', invalid='ignore'):
        g = np.where(np.abs(bf) > 1e-6, (np.sign(tot) * 0.995 - vo) / bf, 1.0)
    g = np.clip(np.nan_to_num(g, nan=1.0), 0, 1).min(1)
    need = np.where(over, g, 1.0).astype(np.float32)
    need = minimum_filter1d(need, 441); need = np.minimum(need, uniform_filter1d(need, 441))
    print("bed dipped at", int(over.sum()), "samples")
bf = bf * need[:, None]
mix = vo + bf
bf = np.clip(mix, -32768 / 32768.0, 32767 / 32768.0) - vo    # hard guarantee: any remaining over is taken from the bed
mix = vo + bf
def i16(x): return np.clip(np.round(x * 32768.0), -32768, 32767).astype(np.int16)
W.write(A + "/mix.wav", SR, i16(mix))
W.write(A + "/bed_fx.wav", SR, i16(bf))    # exactly what was added to the untouched VO
print("written", round(T, 3), "s")
