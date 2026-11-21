"""video_003 cast line-up board (complements tools/style_board.py): every design of the video side by side in the neutral studio,
front / 3/4 back / profile run, so proportions, costumes and period details are checked against each other in one image.
Output: reports/style_board_lineup.jpg"""
import os, sys, json, shutil, subprocess
from PIL import Image, ImageDraw
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); REPO = os.path.abspath(os.path.join(P, '..', '..'))
ST = os.path.join(REPO, 'production_engine', 'studio')
for d in ('characters', 'storyboard', 'renders'): os.makedirs(os.path.join(ST, d), exist_ok=True)
groups = [['lorz', 'hicks', 'tau', 'runner_a'], ['runner_b', 'runner_c', 'carvajal', 'driver'], ['trainer', 'official', 'official2', 'farmer'], ['lady', 'lady2', 'man', 'man2', 'photographer']]
for g in groups:
    for c in g: shutil.copy(os.path.join(P, 'characters', f'{c}.json'), os.path.join(ST, 'characters', f'{c}.json'))
cam = dict(keys=[dict(t=0, pos=[0, -10.5, 1.0], target=[0, 0, 0.92], fov=30)])
shots = []
for gi, g in enumerate(groups):
    xs = [(i - (len(g) - 1) / 2) * 0.78 for i in range(len(g))]
    for view, yaw in (('front', -90), ('back34', 50)):
        shots.append(dict(id=f'g{gi}_{view}', camera=cam, characters=[dict(id=c, design=c, path=[dict(t=0, pos=[x, 0], yaw=yaw)], expr=[dict(t=-1, face='smile')]) for c, x in zip(g, xs)], frame=0, end=1.0))
    shots.append(dict(id=f'g{gi}_run', camera=dict(keys=[dict(t=0, pos=[0, -12.5, 1.0], target=[0, 0, 0.9], fov=30)]), frame=40, end=2.4,
                      characters=[dict(id=c, design=c, preroll=True, path=[dict(t=-1, pos=[x - 3.4 - 3.5, -1.2 + i * 0.6]), dict(t=2.4, pos=[x - 3.4 + 7.5, -1.2 + i * 0.6])], expr=[dict(t=-1, face='determined')]) for i, (c, x) in enumerate(zip(g, xs))]))
for s in shots:
    s.update(start=0, env='studio', state='default', grade=dict(exposure=1.0, vignette=0.12))
json.dump(dict(fps=30, width=720, height=1280, shots=shots), open(os.path.join(ST, 'storyboard', 'shots.json'), 'w'), indent=1)
rows = []
for gi, g in enumerate(groups):
    ims = []
    for view in ('front', 'back34', 'run'):
        sid = f'g{gi}_{view}'; f = 40 if view == 'run' else 0; out = os.path.join(ST, 'renders', sid); shutil.rmtree(out, ignore_errors=True)
        r = subprocess.run([sys.executable, os.path.join(REPO, 'production_engine', 'rendering', 'render_shot.py'), ST, sid, '--frames', str(f)], capture_output=True, text=True)
        p = os.path.join(out, f'{f:05d}.png')
        if not os.path.exists(p): print(r.stdout[-1500:], r.stderr[-1500:]); sys.exit(1)
        ims.append(Image.open(p).convert('RGB').crop((0, 380, 720, 1000)))
    row = Image.new('RGB', (720 * 3, 620 + 26), (28, 28, 30)); d = ImageDraw.Draw(row)
    for i, im in enumerate(ims): row.paste(im, (i * 720, 26))
    d.text((8, 6), ' / '.join(g) + '   (front | 3/4 back | run)', fill=(235, 235, 235)); rows.append(row)
B = Image.new('RGB', (2160, sum(r.height for r in rows)), (28, 28, 30)); y = 0
for r in rows: B.paste(r, (0, y)); y += r.height
dst = os.path.join(P, 'reports', 'style_board_lineup.jpg'); os.makedirs(os.path.dirname(dst), exist_ok=True); B.save(dst, quality=88); print(dst)
