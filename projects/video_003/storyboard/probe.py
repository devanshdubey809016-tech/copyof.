"""Probe frames for video_003: renders chosen frames of chosen shots into /tmp/probes/<shot>/ (not the real render folders) in
two parallel chains, then writes a labelled contact sheet. Usage: python3 probe.py s01:20,90 s02:45 ...  [--sheet out.jpg] [--scale 0.5]"""
import sys, os, subprocess, json, shutil
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); REPO = os.path.abspath(os.path.join(P, '..', '..'))
args = [a for a in sys.argv[1:] if not a.startswith('--')]; opts = dict(a[2:].split('=') for a in sys.argv[1:] if a.startswith('--'))
jobs = [(a.split(':')[0], a.split(':')[1]) for a in args]
def run(j):
    sid, fr = j; out = f'/tmp/probes/{sid}'; shutil.rmtree(out, ignore_errors=True)
    r = subprocess.run([sys.executable, os.path.join(REPO, 'production_engine/rendering/render_shot.py'), P, sid, '--frames', fr, '--out', out], capture_output=True, text=True)
    if r.returncode: print(sid, r.stdout[-800:], r.stderr[-800:])
    return sid, fr
with ThreadPoolExecutor(int(opts.get('par', 2))) as ex: done = list(ex.map(run, jobs))
sc = float(opts.get('scale', 0.4)); tiles = []
for sid, fr in done:
    for f in fr.split(','):
        p = f'/tmp/probes/{sid}/{int(f):05d}.png'
        if os.path.exists(p): tiles.append((f'{sid} f{f}', Image.open(p).convert('RGB').resize((int(720 * sc), int(1280 * sc)))))
n = int(opts.get('cols', 6)); w, h = int(720 * sc), int(1280 * sc) + 18; rows = (len(tiles) + n - 1) // n
S = Image.new('RGB', (w * min(n, len(tiles)), h * rows), (20, 20, 20)); d = ImageDraw.Draw(S)
for i, (lab, im) in enumerate(tiles): S.paste(im, ((i % n) * w, (i // n) * h + 18)); d.text(((i % n) * w + 4, (i // n) * h + 3), lab, fill=(240, 240, 240))
S.save(opts.get('sheet', '/tmp/probe_sheet.jpg'), quality=85); print('sheet', opts.get('sheet', '/tmp/probe_sheet.jpg'), len(tiles), 'tiles')
