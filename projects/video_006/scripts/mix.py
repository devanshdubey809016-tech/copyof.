# Audio mix for video_006 (Grape Bricks): VO untouched + music bed (crossfaded on story beats) + SFX on visible actions.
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
VO_DB = rms_db(vo[np.abs(vo).mean(1) > np.abs(vo).mean(1).max() * 0.05])   # VO speech RMS (measured on the exact dual-mono VO)
MUS_DB = VO_DB - 18.5                 # bed 18-19 dB under the voice (references: 17-22 dB)
HEIST_OFF = 20.0
cues = [  # (file, src_offset_s, start_s, end_s, gain_offset_db)   all public domain (FreePD, see data/audio_licences.json)
    ("Patron Saint of Heists", HEIST_OFF, 0.0, 12.5, 0.5),   # hook: the brick wall in front of the agents, prohibition, prison
    ("Managing Mischief", 8.0, 12.2, 30.6, 0.0),             # farmers laugh, agents find nothing, lines, shelves empty
    ("Hidden Danger A", 4.0, 30.3, 41.2, -2.0),              # the secret on the back of the box, the cupboard
    # loop: the end runs the heist cue up to exactly where the start picks it up (S18 -> S01 is seamless)
    ("Patron Saint of Heists", HEIST_OFF - (T - 40.9), 40.9, T, 0.5),
]
XF = 0.6
for k, (name, off, a, b, gd) in enumerate(cues):
    m = load(f"{A}/music_cc0/{name}.mp3")
    seg = m[int(off * SR): int((off + (b - a)) * SR)]
    seg = norm(seg, MUS_DB + gd)
    fi = XF if k > 0 else 0.0; fo = XF if k < len(cues) - 1 else 0.0       # no fade at the loop point
    place(bed, seg, a, 0.0, fade_in=fi, fade_out=fo)
import synthfx as SF
place(bed, norm(SF.sting(2.2), MUS_DB + 4), 39.55, 0.0, fade_in=0.02, fade_out=0.8)   # the reveal: it turned into wine

# gentle ducking of the bed while the voice speaks (bed rises ~3 dB in gaps, like the references)
h = int(0.05 * SR)
env = np.sqrt(np.convolve(vo.mean(1) ** 2, np.ones(h) / h, 'same'))
speak = (20 * np.log10(env + 1e-9) > -38).astype(np.float32)
sm = np.convolve(speak, np.ones(int(0.25 * SR)) / int(0.25 * SR), 'same')
duck = db(-2.5) * sm + db(0.5) * (1 - sm)
bed *= duck[:, None]

# ---------------------------------------------------------------- sfx library (CC0 packs + self-synthesised)
def f(p): return load(p)
CC0_PACKS = ("100-CC0-SFX_0", "sfx_100_v2", "water")
def g(pat):
    fs = sorted(p for pk in CC0_PACKS for p in glob.glob(f"{S}/{pk}/**/{pat}", recursive=True))
    if not fs: raise SystemExit("missing CC0 sfx " + pat)
    return f(fs[0])
def buzzer(dur=0.38, fr=92):
    t = np.arange(int(dur * SR)) / SR; x = np.sign(np.sin(2 * np.pi * fr * t)) * 0.6 + np.sign(np.sin(2 * np.pi * fr * 1.5 * t)) * 0.3
    x = SF.lp(x.astype(np.float32), 2400) * SF.env_ar(len(t), 0.005, 0.06); return np.stack([x, x], 1)
def tick(n=20, dur=1.7):
    out = np.zeros((int((dur + 0.2) * SR), 2), np.float32); pg = [g("paper_0%d.ogg" % k) for k in (1, 2, 3, 4)]
    for i in range(n):
        c = pg[i % 4][:int(0.12 * SR)]; i0 = int(i * dur / n * SR); out[i0:i0 + len(c)] += c[:len(out) - i0]
    return out
L = {'crowd': SF.crowd(3.2, 40, 1.2), 'crowd_lo': SF.crowd(3.0, 20, 0.6), 'wind': SF.wind(2.0), 'rumble': SF.rumble(2.5), 'rattle': SF.rattle(1.2),
     'swish': [SF.whoosh(d, f0, f1) for d, f0, f1 in ((0.5, 250, 3200), (0.45, 300, 3800), (0.4, 400, 4200))], 'buzz': buzzer(), 'flip': tick()}
L['slam'] = g("slam_02.ogg"); L['slam2'] = g("slam_05.ogg"); L['spring'] = [g("spring_0%d.ogg" % k) for k in (1, 3, 5, 7)]
L['bubbles'] = g("loop_bubbles_1.ogg"); L['bubble'] = [g("bubble_0%d.ogg" % k) for k in (1, 2, 3)]
L['wood'] = [g("wooden_0%d.ogg" % k) for k in (1, 2, 3)]; L['hammer'] = g("sfx100v2_wood_hit_01.ogg"); L['paper'] = [g("paper_0%d.ogg" % k) for k in (1, 2, 3, 4)]
L['glass'] = [g("glass_0%d.ogg" % k) for k in (1, 2, 3)]; L['bell'] = g("bell_01.ogg"); L['ding'] = g("bell_03.ogg")
L['bars'] = g("sfx100v2_metal_hit_02.ogg"); L['gong'] = g("gong_01.ogg"); L['door_o'] = g("door_open.ogg"); L['door_c'] = g("door_close_02.ogg")
L['box'] = g("wooded_box_open.ogg"); L['plop'] = g("plop_02.ogg"); L['water'] = g("loop_water_01.ogg"); L['splash'] = g("splash_03.ogg")
L['step'] = [g("sfx100v2_footstep_wood_0%d.ogg" % k) for k in (1, 2, 3, 4)]; L['items'] = g("sfx100v2_items_01.ogg")

# ---------------------------------------------------------------- sfx cue sheet (time s, key, level dBFS RMS target, opts)
FX = VO_DB - 9
def G(start, t): return (t if start == 0 else start - 4 / 30 + t)   # local shot time (from the shot's first rendered frame) -> global seconds
cues = [
    # S01 hook: the brick flies past the lens and slams on the wall top, purple dust, hats pop off
    (0.00, 'swish', FX - 1, {}), (0.72, 'slam', FX + 1, {}), (0.74, 'rumble', FX - 5, dict(dur=1.4, fo=0.6)), (0.80, 'spring', FX - 4, {}), (0.86, 'spring', FX - 5, {}),
    (1.2, 'crowd_lo', FX - 9, dict(dur=1.2, fi=0.1, fo=0.4)),
    # S02 cauldron
    (2.40, 'bubbles', FX - 5, dict(dur=2.0, fi=0.05, fo=0.3)), (2.40, 'wind', FX - 13, dict(dur=2.0, fi=0.2, fo=0.4)),
    # S03 bricks pop in
    (4.55, 'wood', FX - 4, {}), (4.95, 'wood', FX - 5, {}), (5.35, 'wood', FX - 4, {}), (5.75, 'wood', FX - 5, {}), (6.15, 'wood', FX - 4, {}),
    # S04 the poster is nailed up
    (6.80, 'paper', FX - 7, {}), (7.05, 'hammer', FX - 3, {}), (7.40, 'hammer', FX - 3, {}), (7.75, 'hammer', FX - 3, {}),
    # S05 bottle -> farm X
    (8.75, 'glass', FX - 7, {}), (9.75, 'buzz', FX - 5, {}),
    # S06 prison bars slam down
    (G(10.8, 0.35), 'bars', FX + 0, {}), (G(10.8, 0.37), 'slam2', FX - 4, {}),
    # S07 farmers laugh
    (12.4, 'crowd_lo', FX - 6, dict(dur=3.2, fi=0.1, fo=0.5)), (12.6, 'box', FX - 8, {}), (13.4, 'spring', FX - 7, {}),
    # S08 shake a brick over a cup: nothing
    (15.8, 'rattle', FX - 6, dict(dur=1.1)), (17.0, 'buzz', FX - 6, {}),
    # S09 store bell, inspecting
    (18.62, 'bell', FX - 7, dict(fo=0.4)), (19.4, 'items', FX - 9, {}),
    # S10 shake, empty hands, walks out
    (21.4, 'rattle', FX - 7, dict(dur=1.0)), (22.2, 'buzz', FX - 7, {}),
    (G(21.3, 2.3), 'step', FX - 8, {}), (G(21.3, 2.65), 'step', FX - 8, {}), (G(21.3, 3.0), 'step', FX - 8, {}), (24.3, 'door_c', FX - 8, {}),
    # S11 lines round the block
    (24.7, 'crowd', FX - 3, dict(dur=3.2, fi=0.1, fo=0.4)),
    # S12 shelves emptied
    (27.95, 'crowd_lo', FX - 7, dict(dur=2.4, fi=0.1, fo=0.3)), (28.1, 'bell', FX - 7, dict(fo=0.3)), (29.0, 'ding', FX - 8, dict(fo=0.3)),
    # S13 the box spins round
    (G(30.4, 0.55), 'swish', FX - 3, {}), (G(30.4, 1.25), 'box', FX - 6, {}),
    # S14 brick drops into the water
    (34.4, 'water', FX - 13, dict(dur=1.8, fi=0.2, fo=0.3)), (G(34.4, 0.6), 'plop', FX - 3, {}), (G(34.4, 0.62), 'splash', FX - 8, {}), (G(34.4, 0.8), 'bubble', FX - 6, {}),
    # S15 the cupboard door shuts, the calendar races
    (G(36.2, 0.3), 'door_o', FX - 8, dict(dur=0.5)), (G(36.2, 0.74), 'door_c', FX - 2, {}), (G(36.2, 0.9), 'flip', FX - 6, {}),
    # S16 door bursts open
    (G(39.1, 0.18), 'door_o', FX - 4, dict(dur=0.5)), (G(39.1, 0.42), 'slam', FX - 4, {}), (G(39.1, 0.5), 'spring', FX - 6, {}),
    # S17 wag and wink
    (G(41.0, 1.85), 'ding', FX - 5, dict(fo=0.4)), (G(41.0, 2.45), 'ding', FX - 7, dict(fo=0.4)), (41.1, 'crowd_lo', FX - 10, dict(dur=3.0, fi=0.3, fo=0.6)),
    # S18 throw at the camera (-> S01 starts with the brick flying past the lens)
    (G(45.2, 0.80), 'swish', FX - 2, {}),
]
si = {}
for t, key, lvl, o in cues:
    clip = L[key]
    if isinstance(clip, list): k = si.get(key, 0); clip = clip[k % len(clip)]; si[key] = k + 1
    if o.get('dur'): clip = clip[:int(o['dur'] * SR)]
    place(fx, norm(clip, lvl), t, 0.0, fade_in=o.get('fi', 0.005), fade_out=o.get('fo', 0.08))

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
