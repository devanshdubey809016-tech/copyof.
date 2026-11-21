"""Character pop detector: loads a shot (no rendering), evaluates every character's rig each frame and flags frames where the body core
(pelvis/chest/neck/head/shoulders) changes speed by more than 4 cm/frame in one frame (a snap, not motion). usage:
  python3 pose_pops.py PROJECT SHOT [--dump joints.json]"""
import os, sys, json, argparse, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../rendering'))
import render_shot as R
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser(); ap.add_argument('project'); ap.add_argument('shot'); ap.add_argument('--dump', default='')
A = ap.parse_args()
proj = os.path.relpath(os.path.abspath(A.project), R.REPO); port = R.serve(R.REPO)
with sync_playwright() as p:
    exe = '/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
    b = p.chromium.launch(executable_path=exe, headless=True, args=R.chrome_args(False)); pg = b.new_page(viewport={'width': 360, 'height': 640})
    pg.goto(f'http://127.0.0.1:{port}/production_engine/threejs/render.html?project={proj}&shot={A.shot}')
    pg.wait_for_function('window.PROD && (window.PROD.ready || window.PROD.error)', timeout=420000)
    data = pg.evaluate('(() => { const out = {}; for (const id of Object.keys(PROD.audit)) { out[id] = []; for (let f = 0; f < PROD.frames; f++) out[id].push(PROD.pose(id, f)); } return out; })()')
    b.close()
if A.dump: json.dump(data, open(A.dump, 'w'))
bad = 0
CORE = ('pelvis', 'chest', 'neck', 'head', 'shoulderL', 'shoulderR')     # feet/hands accelerate legitimately; the body core must not
for cid, frames in data.items():
    keys = [k for k in CORE if all(k in fr for fr in frames)]
    X = np.array([[fr[k] for k in keys] for fr in frames])               # F x J x 3
    v = np.linalg.norm(np.diff(X, axis=0), axis=2)                         # speed, m/frame
    jerk = np.abs(np.diff(v, axis=0))                                      # speed change between frames
    ph = X[:, keys.index('pelvis'), 1] if 'pelvis' in keys else None
    worst = jerk.max(axis=1)
    for i in np.where(worst > 0.04)[0]:
        print(f'{cid:16s} frame {i + 1:4d}  body-core speed jumps {worst[i] * 100:.1f} cm/frame'); bad += 1
    if ph is not None:
        print(f'{cid:16s} pelvis height {ph.min():.2f}..{ph.max():.2f} m; max core speed change {worst.max() * 100:.1f} cm/frame at {int(worst.argmax()) + 1}')
print(f'{bad} pop frames (> 4 cm/frame change in body-core speed)')
sys.exit(1 if bad else 0)
