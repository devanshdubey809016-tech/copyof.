# Assemble rendered shots -> graded, dissolved 720x1280 frames -> 1080x1920 MP4 (clean + captioned)
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
PIPE = _os.environ.get("PIPELINE", _os.path.join(ROOT, "..", "..", "pipeline"))
_sys.path.insert(0, PIPE); _sys.path.insert(0, _os.path.join(ROOT, "scripts"))
import sys, os, json, subprocess, numpy as np, cv2
FPS = 30
SH = json.load(open(f"{ROOT}/data/shots_time.json"))
TYPES = {'S01': 'cut', 'S02': 'dis', 'S03': 'cut', 'S04': 'dis', 'S05': 'dis', 'S06': 'dis', 'S07': 'dis', 'S08': 'dis', 'S09': 'dis', 'S10': 'cut',
         'S11': 'dis', 'S12': 'dis', 'S13': 'cut', 'S14': 'dis', 'S15': 'dis', 'S16': 'dis', 'S17': 'cut', 'S18': 'dis', 'S19': 'dis', 'S20': 'cut',
         'S21': 'dis', 'S22': 'cut', 'S23': 'dis', 'S24': 'dis', 'S25': 'dis', 'S26': 'cut', 'S27': 'dis', 'S28': 'dis', 'S29': 'cut'}
def F(t): return int(round(t * FPS)) + 1
TOTAL = F(65.267) - 1
order = sorted(SH, key=lambda k: SH[k][0])
starts = {k: F(SH[k][0]) for k in order}

# per-shot grade: (saturation, rgb gain, contrast, lift)
GRADE = {
    'S23': (0.45, (1.08, 0.98, 0.82), 1.02, 0.02),     # memory: warm sepia
    'S24': (0.80, (0.88, 0.97, 1.12), 1.05, 0.0),      # blood goes cold
    'S25': (1.05, (1.10, 0.92, 0.90), 1.08, 0.0),      # imagined ambush
}
H, W = 1280, 720
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.46) / (H * 0.62)) ** 2)
VIG = np.clip(1 - 0.42 * np.clip(r - 0.35, 0, None) ** 1.6 * 1.9, 0.55, 1)[..., None]

def frame(sid, f):
    p = f"{ROOT}/{os.environ.get('RENDERS', 'renders_df')}/{sid}/{f:04d}.png"
    im = cv2.imread(p, cv2.IMREAD_COLOR)
    if im is None: return None
    return im[..., ::-1].astype(np.float32) / 255.0

def grade(img, sid):
    x = img
    # bloom from highlights
    lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    hi = np.clip((lum - 0.72) / 0.28, 0, 1)[..., None] * x
    small = cv2.resize(hi, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    bl = cv2.GaussianBlur(small, (0, 0), 6) * 0.6 + cv2.GaussianBlur(small, (0, 0), 16) * 0.4
    x = x + cv2.resize(bl, (W, H), interpolation=cv2.INTER_LINEAR) * 0.22
    sat, gain, con, lift = GRADE.get(sid, (1.08, (1.0, 1.0, 1.0), 1.03, 0.0))
    lum = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    x = lum + (x - lum) * sat
    x = x * np.array(gain, np.float32)
    x = (x - 0.5) * con + 0.5 + lift
    if sid == 'S25':  # night sky top band -> fade to black
        r = np.clip(np.arange(H, dtype=np.float32) / (0.17 * H), 0, 1)
        x = x * (0.12 + 0.88 * r * r * (3 - 2 * r))[:, None, None]
    # global finish matched to the reference set (brighter mids, more pop, richer colour)
    x = np.clip(x, 0, None) * 1.10
    x = x / (1 + 0.18 * x)  * 1.18          # soft shoulder keeps highlights from clipping flat
    lum = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    x = lum + (x - lum) * 1.16
    x = (x - 0.45) * 1.08 + 0.45
    x = x * VIG
    return np.clip(x, 0, 1)

def owner(f):
    cur = order[0]
    for k in order:
        if f >= starts[k]: cur = k
    return cur

def get(f):
    sid = owner(f); i = order.index(sid)
    # dissolve into the next shot?
    if i + 1 < len(order):
        nxt = order[i + 1]; fb = starts[nxt]
        if TYPES[nxt] == 'dis' and fb - 4 <= f < fb:
            a = frame(sid, f); b = frame(nxt, f); t = (f - (fb - 4) + 0.5) / 8.0
            if a is not None and b is not None:
                t = t * t * (3 - 2 * t)
                return grade(a, sid) * (1 - t) + grade(b, nxt) * t, sid
    if i > 0 and TYPES[sid] == 'dis' and f < starts[sid] + 4:
        prv = order[i - 1]; fb = starts[sid]
        a = frame(prv, f); b = frame(sid, f); t = (f - (fb - 4) + 0.5) / 8.0
        if a is not None and b is not None:
            t = t * t * (3 - 2 * t)
            return grade(a, prv) * (1 - t) + grade(b, sid) * t, sid
    im = frame(sid, f)
    return (grade(im, sid) if im is not None else None), sid

def assemble(out, f0=1, f1=TOTAL, captions=True, audio=True):
    vf = "scale=1080:1920:flags=lanczos"
    if captions: vf += f",subtitles={ROOT}/data/captions.ass:fontsdir={ROOT}/fonts"
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if audio:
        cmd += ["-ss", f"{(f0 - 1) / FPS:.4f}", "-t", f"{(f1 - f0 + 1) / FPS:.4f}", "-i", f"{ROOT}/audio/mix.wav"]
    cmd += ["-vf", vf, "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart"]
    if audio: cmd += ["-c:a", "aac", "-b:a", "320k", "-ar", "44100", "-shortest"]
    cmd += [out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    missing = []
    last = None
    for f in range(f0, f1 + 1):
        img, sid = get(f)
        if img is None:
            missing.append(f); img = last if last is not None else np.zeros((H, W, 3), np.float32)
        last = img
        p.stdin.write((img * 255 + 0.5).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
    print("assembled", out, f1 - f0 + 1, "frames; missing", len(missing), missing[:10])

if __name__ == "__main__":
    a = sys.argv[1:]
    assemble(a[0], int(a[1]) if len(a) > 1 else 1, int(a[2]) if len(a) > 2 else TOTAL, captions=('nocap' not in a), audio=('noaudio' not in a))
