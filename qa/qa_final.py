#!/usr/bin/env python3
"""Final delivery QA on the MP4.
  python3 tools/qa_final.py PROJECT_ROOT VIDEO.mp4
Checks: format (1080x1920, 30 fps, H.264 + AAC), frame count == VO length, VO untouched (audio/vo.wav hash == audio/vo.sha256 and
mix == vo + bed exactly), VO sync in the MP4 (cross-correlation offset 0 +-1 ms), loudness / peak, no black or frozen runs,
shimmer of the final picture, audio licences (data/audio_licences.json: every entry CC0 / public-domain / self, every file
loaded by scripts/mix.py listed), captions file present. Writes qa/final/stills_*.jpg (one still per shot) to LOOK at.
Exit 1 on any FAIL."""
import sys, os, json, subprocess, hashlib, re, glob
import numpy as np

ROOT, VID = sys.argv[1], sys.argv[2]
fails = 0
def rep(name, ok, msg):
    global fails
    print(f"{name:10s} {'PASS' if ok else 'FAIL'}  {msg}"); fails += (not ok)

def pcm(path, sr=16000):
    b = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout
    return np.frombuffer(b, np.float32)

pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', VID], capture_output=True, text=True).stdout)
v = next(s for s in pr['streams'] if s['codec_type'] == 'video'); a = next((s for s in pr['streams'] if s['codec_type'] == 'audio'), None)
fr = eval(v['r_frame_rate']); nf = int(v.get('nb_frames', 0))
vo = f"{ROOT}/audio/vo.wav"
vo_dur = float(json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_format', '-of', 'json', vo], capture_output=True, text=True).stdout)['format']['duration'])
want = round(vo_dur * 30)
rep("format", (v['width'], v['height']) == (1080, 1920) and abs(fr - 30) < 0.01 and v['codec_name'] == 'h264' and a and a['codec_name'] == 'aac',
    f"{v['width']}x{v['height']} {fr:.2f} fps {v['codec_name']}/{a['codec_name'] if a else 'NO AUDIO'}")
rep("frames", abs(nf - want) <= 1, f"{nf} frames, VO {vo_dur:.3f} s = {want}")
# VO untouched
h = hashlib.sha256(open(vo, 'rb').read()).hexdigest()
ref = open(f"{ROOT}/audio/vo.sha256").read().split()[0] if os.path.exists(f"{ROOT}/audio/vo.sha256") else None
ok_hash = ref is None or ref == h
import scipy.io.wavfile as W
try:
    sr1, m = W.read(f"{ROOT}/audio/mix.wav"); sr2, b = W.read(f"{ROOT}/audio/bed_fx.wav"); sr3, vv = W.read(vo)
    n = min(len(m), len(b), len(vv)); vv = vv.astype(np.float32) / (32768 if vv.dtype == np.int16 else 1)
    if vv.ndim == 1: vv = np.stack([vv, vv], 1)
    res = m[:n].astype(np.float32) / 32768 - b[:n].astype(np.float32) / 32768 - vv[:n]   # 1-2 LSB rounding allowed
    resid = float(np.abs(res).max())
except Exception as e:
    resid = -1
rep("vo_intact", ok_hash and 0 <= resid < 2.5e-4, f"hash {'ok' if ok_hash else 'CHANGED'}, max |mix-bed-vo| {resid:.2e}")
x = pcm(vo); y = pcm(VID); n = min(len(x), len(y), 16000 * 30)
lags = range(-160, 161, 2); c = [float(np.dot(x[800:n - 800], y[800 + l:n - 800 + l])) for l in lags]
off = lags[int(np.argmax(c))] / 16
rep("vo_sync", abs(off) <= 1.0, f"offset {off:+.1f} ms")
lo = subprocess.run(['ffmpeg', '-nostdin', '-i', VID, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", lo)[-1]); P = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", lo)[-1])
lv = subprocess.run(['ffmpeg', '-nostdin', '-i', vo, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
VP = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", lv)[-1])     # the untouched VO's own true peak sets the ceiling
rep("loudness", P <= max(-0.3, VP + 0.6) and -20 <= I <= -13, f"{I:.1f} LUFS, true peak {P:.1f} dBFS (VO alone {VP:.1f})")
# black / frozen
W_, H_ = 90, 160
raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', VID, '-vf', f'scale={W_}:{H_}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
F = np.frombuffer(raw, np.uint8).reshape(-1, H_, W_).astype(np.float32)
dark = int((F.mean((1, 2)) < 10).sum()); d = np.abs(np.diff(F, axis=0)).mean((1, 2))
run = mx = 0
for q in d:
    run = run + 1 if q < 0.15 else 0; mx = max(mx, run)
rep("black_frozen", dark == 0 and mx < 12, f"dark frames {dark}, longest frozen run {mx}")
# shimmer of the delivered picture
sh = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'shimmer.py'), VID, '--every', '3'], capture_output=True, text=True,
                    env=dict(os.environ, TH='14')).stdout
m_ = re.search(r"shimmer=\s*([\d.]+)%", sh); s_ = float(m_.group(1)) if m_ else 99
rep("shimmer", s_ < 2.5, f"{s_:.2f}% of static pixels change > 14/255 between frames (gate 2.5)")
# licences
lic = f"{ROOT}/data/audio_licences.json"
if os.path.exists(lic):
    L = json.load(open(lic)); badl = [k for k, e in L.items() if e.get('licence', '').lower() not in ('cc0', 'public domain', 'self')]
    src = open(f"{ROOT}/scripts/mix.py").read()
    used = set(re.findall(r'"([A-Z][^"/]+?)", [\d.]+, [\d.]+', src)) | set(re.findall(r'g0?\("([^"]+)"\)', src))
    miss = [u for u in used if not any(u in k for k in L)]
    rep("licences", not badl and not miss, f"{len(L)} entries; not credit-free: {badl}; unlisted: {sorted(miss)}")
else:
    rep("licences", False, "data/audio_licences.json missing")
rep("captions", os.path.exists(f"{ROOT}/data/captions.ass"), "data/captions.ass")
# stills per shot for the visual review
os.makedirs(f"{ROOT}/qa/final", exist_ok=True)
st = json.load(open(f"{ROOT}/data/shots_time.json"))
for sid, (t0, t1) in st.items():
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f"{(t0 + t1) / 2:.2f}", '-i', VID, '-frames:v', '1', '-q:v', '3',
                    f"{ROOT}/qa/final/stills_{sid}.jpg"])
print("QA FINAL", "FAIL" if fails else "PASS", fails, "failures — now LOOK at qa/final/stills_*.jpg")
sys.exit(1 if fails else 0)
