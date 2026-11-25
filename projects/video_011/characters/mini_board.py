"""Compact multi-character check: front, back, 3/4 and a face close-up per character in one contact sheet (a full style_board per character
costs ~2 min each on 1 core). Run with the 3.13 venv python: python3 mini_board.py ID1 ID2 ... -> reports/mini_board.jpg"""
import os, sys, json, shutil, subprocess
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(HERE); REPO = os.path.abspath(os.path.join(P, '../..'))
ST = os.path.join(REPO, 'production_engine', 'studio')
for d in ('characters', 'storyboard', 'renders'): os.makedirs(os.path.join(ST, d), exist_ok=True)
ids = sys.argv[1:]; shots = []; tiles = []
for cid in ids:
    shutil.copy(os.path.join(HERE, f'{cid}.json'), os.path.join(ST, 'characters', f'{cid}.json'))
    H = json.load(open(os.path.join(HERE, f'{cid}.json')))['height']
    full = dict(keys=[dict(t=0, pos=[0, -4.6, 1.0 * H / 1.72], target=[0, 0, 0.92 * H / 1.72], fov=30)])
    face = dict(keys=[dict(t=0, pos=[0, -1.5, 1.52 * H / 1.72], target=[0, 0, 1.5 * H / 1.72], fov=26)])
    for tag, yaw, cam, ex in (('front', -90, full, 'neutral'), ('34', -45, full, 'neutral'), ('back', 90, full, 'neutral'), ('face', -80, face, 'smile')):
        shots.append(dict(id=f'{cid}_{tag}', cid=cid, tag=tag, start=0, end=1.0, env='studio', state='default', camera=cam, grade=dict(exposure=1.0, vignette=0.15),
                          characters=[dict(id=cid, design=cid, path=[dict(t=0, pos=[0, 0], yaw=yaw)], expr=[dict(t=-1, face=ex)], blink=False)]))
json.dump(dict(fps=30, width=720, height=1280, shots=shots), open(os.path.join(ST, 'storyboard', 'shots.json'), 'w'), indent=1)
rows = []
for cid in ids:
    row = []
    for s in [x for x in shots if x['cid'] == cid]:
        out = os.path.join(ST, 'renders', s['id']); shutil.rmtree(out, ignore_errors=True)
        subprocess.run([sys.executable, os.path.join(REPO, 'production_engine/rendering/render_shot.py'), ST, s['id'], '--frames', '0'], capture_output=True, text=True)
        im = Image.open(os.path.join(out, '00000.png')).convert('RGB')
        im = im.crop((60, 140, 660, 1040)) if s['tag'] == 'face' else im.crop((0, 60, 720, 1220))
        row.append(im.resize((200, int(im.height * 200 / im.width))))
    rows.append((cid, row))
h = max(i.height for _, r in rows for i in r) + 18; sheet = Image.new('RGB', (800, h * len(rows)), (28, 28, 30)); d = ImageDraw.Draw(sheet)
for k, (cid, r) in enumerate(rows):
    d.text((4, k * h + 3), cid, fill=(235, 235, 235))
    for j, im in enumerate(r): sheet.paste(im, (j * 200, k * h + 18))
os.makedirs(os.path.join(P, 'reports'), exist_ok=True); sheet.save(os.path.join(P, 'reports', 'mini_board.jpg'), quality=88)
