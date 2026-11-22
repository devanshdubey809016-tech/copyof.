"""Character style board: turnaround, expressions and poses of a design, rendered by the production engine in a neutral studio.

  python3 tools/style_board.py projects/video_NNN CHARACTER_ID

Output: projects/video_NNN/reports/style_board_<id>.jpg (inspect it before using the character in shots)."""
import os, sys, json, shutil, subprocess, glob
from PIL import Image, ImageDraw
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
P, cid = os.path.abspath(sys.argv[1]), sys.argv[2]
ST = os.path.join(REPO, 'production_engine', 'studio')
for _d in ('characters', 'storyboard', 'renders'): os.makedirs(os.path.join(ST, _d), exist_ok=True)
shutil.copy(os.path.join(P, 'characters', f'{cid}.json'), os.path.join(ST, 'characters', f'{cid}.json'))
H = json.load(open(os.path.join(P, 'characters', f'{cid}.json'))).get('height', 1.72)
full = dict(keys=[dict(t=0, pos=[0, -4.6, 1.0 * H / 1.72], target=[0, 0, 0.92 * H / 1.72], fov=30)])
face = dict(keys=[dict(t=0, pos=[0, -1.5, 1.52 * H / 1.72], target=[0, 0, 1.5 * H / 1.72], fov=26)])
ch = lambda **k: dict(id=cid, design=cid, path=[dict(t=0, pos=[0, 0], yaw=k.pop('yaw', -90))], **k)
shots = []
DES = json.load(open(os.path.join(P, 'characters', f'{cid}.json')))
if DES.get('kind') == 'quadruped':   # animals: turnaround, faces, gait, stalk, look-back, graze, painted rump
    k = DES.get('scale', 1.0) * (1.0 if DES.get('species') == 'cow' else 0.78)
    full = dict(keys=[dict(t=0, pos=[0, -8.6 * k, 1.0 * k], target=[0, 0, 0.75 * k], fov=30)])
    import math; hx, hz = (0.98, 1.02) if DES.get('species') == 'cow' else (0.95, 0.98); a = math.radians(-60)
    hp = [math.cos(a) * hx * k, math.sin(a) * hx * k, hz * k]   # head centre for yaw -60
    face = dict(keys=[dict(t=0, pos=[hp[0] + 0.8 * k, hp[1] - 2.9 * k, hp[2] + 0.2 * k], target=hp, fov=22)])
    for y, n in ((-90, 'front'), (-45, '3/4'), (0, 'side'), (135, '3/4 back'), (90, 'back')):
        shots.append(dict(id=f'turn_{n.replace("/", "").replace(" ", "")}', label=n, camera=full, characters=[ch(yaw=y)]))
    for e in ('neutral', 'focused', 'surprised', 'annoyed', 'puzzled', 'content'):
        shots.append(dict(id=f'expr_{e}', label=e, camera=face, characters=[ch(yaw=-60, expr=[dict(t=-1, face=e)], blink=False)]))
    shots.append(dict(id='pose_walk', label='walk', camera=full, characters=[dict(id=cid, design=cid, path=[dict(t=0, pos=[-1.4 * k, 0]), dict(t=2.4, pos=[1.4 * k, 0])])], frame=36))
    shots.append(dict(id='pose_stalk', label='stalk', camera=full, characters=[dict(id=cid, design=cid, path=[dict(t=0, pos=[-0.8 * k, 0]), dict(t=2.4, pos=[0.4 * k, 0])], actions=[dict(type='crouch', amount=1, t0=-1, t1=9), dict(type='tail', mode='low', t0=-1, t1=9)], expr=[dict(t=-1, face='focused')])], frame=40))
    shots.append(dict(id='pose_trot', label='trot', camera=dict(keys=[dict(t=0, pos=[0, -7.5 * k, 1.0 * k], target=[0, 0, 0.8 * k], fov=34)]), characters=[dict(id=cid, design=cid, path=[dict(t=0, pos=[-4.0 * k, 0]), dict(t=0.8, pos=[-2.6 * k, 0]), dict(t=2.2, pos=[2.4 * k, 0]), dict(t=2.8, pos=[3.4 * k, 0])])], frame=44))
    shots.append(dict(id='pose_look', label='look back', camera=full, characters=[ch(yaw=0, actions=[dict(type='look', target=[-2.5, -3.0, 1.2], t0=-1, t1=9)], expr=[dict(t=-1, face='puzzled')])], frame=9))
    shots.append(dict(id='pose_graze', label='graze', camera=full, characters=[ch(yaw=-30, actions=[dict(type='graze', t0=-1, t1=9)], chew=[[0, 9]])], frame=9))
    shots.append(dict(id='pose_rump', label='rump', camera=dict(keys=[dict(t=0, pos=[-4.2 * k, -1.2 * k, 1.2 * k], target=[0, 0, 0.9 * k], fov=34)]), characters=[ch(yaw=0, paint=[dict(t=0, L=1, R=0.62)])], frame=0))
else:
 for y, n in ((-90, 'front'), (-45, '3/4'), (0, 'side'), (90, 'back')):
     shots.append(dict(id=f'turn_{n.replace("/", "")}', label=n, camera=full, characters=[ch(yaw=y)]))
 for e in ('smile', 'surprised', 'worried', 'angry', 'thinking', 'laugh'):
     shots.append(dict(id=f'expr_{e}', label=e, camera=face, characters=[ch(yaw=-80, expr=[dict(t=-1, face=e)], blink=False)]))
 shots.append(dict(id='pose_walk', label='walk', camera=full, characters=[dict(id=cid, design=cid, path=[dict(t=0, pos=[-1.2, 0]), dict(t=2.4, pos=[1.2, 0])])], frame=34))
 shots.append(dict(id='pose_run', label='run', camera=dict(keys=[dict(t=0, pos=[0, -6.5, 1.0], target=[0, 0, 0.9], fov=34)]), characters=[dict(id=cid, design=cid, path=[dict(t=0, pos=[-4.0, 0]), dict(t=0.8, pos=[-2.8, 0]), dict(t=2.2, pos=[2.4, 0]), dict(t=2.8, pos=[3.4, 0])])], frame=46))
 for g in ('explain', 'shrug', 'think', 'wave'):
     shots.append(dict(id=f'pose_{g}', label=g, camera=full, characters=[ch(yaw=-70, actions=[dict(type='gesture', kind=g, t0=-1, t1=5)], expr=[dict(t=-1, face='smile')])], frame=9))
 shots.append(dict(id='pose_point', label='point', camera=full, characters=[ch(yaw=-60, actions=[dict(type='point', hand='R', target=[1.5, -1.0, 1.6], t0=-1, t1=5)], expr=[dict(t=-1, face='determined')])], frame=9))
for s in shots:
    s.update(start=0, end={'pose_walk': 2.4, 'pose_run': 2.8, 'pose_stalk': 2.4, 'pose_trot': 2.8}.get(s['id'], 1.0), env='studio', state='default', grade=dict(exposure=1.0, vignette=0.15))
json.dump(dict(fps=30, width=720, height=1280, shots=shots), open(os.path.join(ST, 'storyboard', 'shots.json'), 'w'), indent=1)
tiles = []
for s in shots:
    out = os.path.join(ST, 'renders', s['id']); shutil.rmtree(out, ignore_errors=True)
    f = s.get('frame', 0)
    r = subprocess.run([sys.executable, os.path.join(REPO, 'production_engine', 'rendering', 'render_shot.py'), ST, s['id'], '--frames', str(f)], capture_output=True, text=True)
    p = os.path.join(out, f'{f:05d}.png')
    if not os.path.exists(p):
        print(r.stdout[-1500:], r.stderr[-1500:]); sys.exit(1)
    im = Image.open(p).convert('RGB')
    if s['id'].startswith('expr'):
        im = im.crop((60, 140, 660, 1040))
    else:
        im = im.crop((0, 60, 720, 1220))
    tiles.append((s['label'], im))
tw = 240; nt = 5 if DES.get('kind') == 'quadruped' else 4; rows = [tiles[:nt], tiles[nt:nt + 6], tiles[nt + 6:]]  # turnaround / expressions / poses (walk, run, gestures, point)
def row_img(row):
    ims = [t[1].resize((tw, int(t[1].height * tw / t[1].width))) for t in row]; h = max(i.height for i in ims) + 22
    R = Image.new('RGB', (tw * len(ims), h), (28, 28, 30)); d = ImageDraw.Draw(R)
    for i, (t, im) in enumerate(zip(row, ims)):
        R.paste(im, (i * tw, 22)); d.text((i * tw + 6, 5), t[0], fill=(235, 235, 235))
    return R
R = [row_img(r) for r in rows]; W = max(r.width for r in R); B = Image.new('RGB', (W, sum(r.height for r in R)), (28, 28, 30)); y = 0
for r in R:
    B.paste(r, (0, y)); y += r.height
os.makedirs(os.path.join(P, 'reports'), exist_ok=True); dst = os.path.join(P, 'reports', f'style_board_{cid}.jpg'); B.save(dst, quality=90); print(dst)
