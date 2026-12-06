
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.getcwd())          # project folder
PIPE = _os.path.dirname(_os.path.abspath(__file__))
_sys.path.insert(0, PIPE)
import sys, glob, os, numpy as np
from PIL import Image, ImageDraw
sid = sys.argv[1]; fs = sorted(glob.glob(f"{ROOT}/renders/{sid}/*.png"))
ims = []; stats = []
prev = None
for i, f in enumerate(fs):
    a = np.asarray(Image.open(f).convert('L').resize((90, 160)), np.float32)
    stats.append((os.path.basename(f), a.mean(), 0 if prev is None else np.abs(a - prev).mean())); prev = a
bad = [s for s in stats if s[1] < 8]
frozen = sum(1 for s in stats[1:] if s[2] < 0.05)
jumps = [s for s in stats[1:] if s[2] > 18]
print(sid, "frames", len(fs), "dark", len(bad), "frozen-pairs", frozen, "big-jumps", [(s[0], round(s[2], 1)) for s in jumps][:6])
pick = fs[::max(1, len(fs) // 8)][:8]
sheet = Image.new('RGB', (180 * len(pick), 320))
for k, f in enumerate(pick):
    im = Image.open(f).convert('RGB').resize((180, 320)); ImageDraw.Draw(im).text((3, 3), os.path.basename(f)[:4], fill=(255, 255, 0)); sheet.paste(im, (k * 180, 0))
sheet.save(f"{ROOT}/qa/sheet_{sid}.jpg", quality=85)
