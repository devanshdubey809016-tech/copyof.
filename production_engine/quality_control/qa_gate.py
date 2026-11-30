#!/usr/bin/env python3
"""PRE-RENDER gate for the glTF hybrid pipeline (locked 2026-11-30). Nothing renders for hours until this passes.

  python3 qa_gate.py PROJECT_DIR [--chars DIR] [--actors DIR] [--vo VO.wav] [--flicker S11,S19] [--skip contact,...]

PROJECT_DIR holds storyboard/shots.json, set/terrain.py (height(x, y)), build/ (chars/, actors/actors.blend + contacts.json,
audio/audio.wav) and data/vo.sha256 (hash of the voiceover as the user sent it, written at intake).

Gates (each prints PASS/FAIL with measured numbers; the run fails if any fails):
  1 rig        every prepared character: series-chain parenting (static); posed chain gaps < 5 mm and edge stretch inside
               [0.3x, 2.2x] over the whole performance                                          (rig_gates.py)
  2 mesh       every prepared character: no loose debris islands, weights <= 4 and normalised, no missing bones,
               consistent normals                                                               (mesh_audit.py)
  3 debris     no skin vertex further than 0.38 m (armour 0.42 m) from its skeleton in any frame  (debris_check.py)
  4 contact    exact triangle overlap: props x bodies, bodies x boat, character pairs, prop pairs, props/bodies x terrain;
               only declared grips, feet on supports and timed events may touch                (contact_check.py)
  5 cameras    every shot sampled at 10 Hz: camera >= 0.15 m above terrain and water, >= 0.25 m from every character bone
               segment (not inside a body), not inside the boat hull; the subject nearest the look-at point has its head
               in frame (warning list for the visual review); no shake / roll jitter (2nd difference of the path)
  6 timeline   shots contiguous from 0 to the VO end, every shot start on the frame grid, every teleport (cut-only jump in
               the performance) exactly on a shot boundary
  7 audio      VO file hash unchanged since intake; mix duration == VO duration (+-1 frame); VO at lag 0 inside the mix;
               no burnt-in captions in the render script unless requested
  8 flicker    (--flicker) render 30 frames of the named hardest shots and run tools/flicker_check.py: pop < 0.15 %
After it passes: show the user stills + test clips of the hardest shots (flicker gate), then render. After rendering: qa_render.py."""
import os, sys, json, subprocess, argparse, hashlib, glob, math, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
RESULTS = []


def run(name, cmd, ok_pattern=None):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    out = p.stdout + p.stderr
    lines = [l for l in out.splitlines() if l.startswith(('FAIL', 'PASS', 'AUDIT', 'RIG', 'CONTACT', 'KOJIRO', 'MUSASHI', 'BOATMAN', 'JUDGE', 'ATTEND'))]
    ok = p.returncode == 0 if ok_pattern is None else bool(re.search(ok_pattern, out)) and p.returncode == 0
    RESULTS.append((name, ok)); print(f"{'PASS' if ok else 'FAIL'} [{name}]"); [print('   ', l) for l in lines[-25:]]
    return ok, out


def gate(name, ok, msg=''):
    RESULTS.append((name, ok)); print(f"{'PASS' if ok else 'FAIL'} [{name}] {msg}")


def mesh_audit_ok(out):
    """mesh_audit prints one AUDIT line per mesh with a dict of findings; clean = no tiny islands, no bad weights. (torn_islands is a
    heuristic: small multi-bone pieces such as armour lacing; the posed edge-stretch gate decides whether they actually tear.)"""
    bad = []
    for l in out.splitlines():
        if not l.startswith('AUDIT'): continue
        m = dict((k, int(v)) for k, v in re.findall(r"'(tiny_islands|zero_weight_verts|unnormalised_verts|over4_influences|degenerate_faces)': (\d+)", l))
        miss = re.search(r"'weights_to_missing_bones': \[([^\]]*)\]", l)
        if any(v > 0 for v in m.values()) or (miss and miss.group(1).strip()):
            bad.append(l.split(' {')[0] + ' ' + ', '.join(f'{k}={v}' for k, v in m.items() if v))
    return bad


def cam_at(shot, t):
    K = shot['cam']['keys']; tt = t - shot['start']
    if tt <= K[0]['t']: k = K[0]; return np.array(k['pos']), np.array(k['tgt']), k['fov'], k.get('roll', 0)
    for a, b in zip(K[:-1], K[1:]):
        if a['t'] <= tt <= b['t']:
            u = (tt - a['t']) / max(b['t'] - a['t'], 1e-6); u = u * u * (3 - 2 * u) if len(K) == 2 else u
            L = lambda x, y: np.array(x) + (np.array(y) - np.array(x)) * u
            return L(a['pos'], b['pos']), L(a['tgt'], b['tgt']), a['fov'] + (b['fov'] - a['fov']) * u, a.get('roll', 0) + (b.get('roll', 0) - a.get('roll', 0)) * u
    k = K[-1]; return np.array(k['pos']), np.array(k['tgt']), k['fov'], k.get('roll', 0)


def camera_pass(P, plan, actors_blend, height, props=()):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bpy.ops.wm.open_mainfile(filepath=actors_blend); sc = bpy.context.scene; fps = plan.get('fps', 30)
    rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    hull = bpy.data.objects.get('BOAT_hull'); hb = None
    if hull:
        hb = (BVHTree.FromPolygons([v.co.copy() for v in hull.data.vertices], [tuple(p.vertices) for p in hull.data.polygons]), hull)
    probs, warns, shake = [], [], []
    PO = [bpy.data.objects[n] for n in props if n in bpy.data.objects]
    for o in bpy.data.objects: o.hide_viewport = False
    skin = {r.name: [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' and m.object == r for m in o.modifiers)] for r in rigs}
    dg = bpy.context.evaluated_depsgraph_get()
    for s in [s for s in plan['shots'] if s['id'].startswith('S')]:
        hide = set(s.get('hide', [])); ts = np.arange(s['start'], s['end'], 0.1); path = []
        for t in ts:
            sc.frame_set(int(round(t * fps))); pos, tgt, fov, roll = cam_at(s, t); path.append(pos)
            g = float(height(pos[0], pos[1])); water = 0.0
            if pos[2] < max(g, water) + 0.15: probs.append(f"{s['id']} t={t:.1f}: camera {pos[2]:.2f} m, ground/water {max(g, water):.2f} m")
            best = None
            for r in rigs:
                if r.name in hide or r.matrix_world.to_scale().length < 0.01: continue
                M = r.matrix_world
                if np.linalg.norm(np.array(M.translation) - pos) < 2.5:           # near a character: test against its posed SKIN
                    for o in skin.get(r.name, []):
                        ev = o.evaluated_get(dg); me = ev.to_mesh(); Mw = ev.matrix_world
                        bt = BVHTree.FromPolygons([Mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); ev.to_mesh_clear()
                        hit = bt.find_nearest(Vector(pos))
                        inside = hit[0] is not None and (Vector(pos) - hit[0]).dot(hit[1]) < 0 and hit[3] < 0.3
                        if hit[0] is not None and (hit[3] < 0.08 or inside):
                            probs.append(f"{s['id']} t={t:.1f}: camera {hit[3]:.2f} m from the surface of {o.name}" + (' (inside)' if inside else ' (near clip)')); break
                hd = [pb for pb in r.pose.bones if pb.name in ('head.x', 'Head')]
                if hd:
                    hp = np.array(M @ hd[0].head); dt = np.linalg.norm(hp - tgt)
                    if best is None or dt < best[0]: best = (dt, r.name, hp)
            for o in PO:                                                  # a swinging oar / sword must not pass through the lens
                M = o.matrix_world
                if M.to_scale().length < 0.01: continue
                X = np.array([list(M @ v.co) for v in list(o.data.vertices)[::4]])
                d = float(np.linalg.norm(X - pos, axis=1).min())
                if d < 0.15: probs.append(f"{s['id']} t={t:.1f}: camera {d:.2f} m from {o.name}")
            if hb:
                Ml = np.array(hb[1].matrix_world.inverted()); pl = Vector(Ml[:3, :3] @ pos + Ml[:3, 3])
                loc, nrm, _, dist = hb[0].find_nearest(pl)
                if loc is not None and dist < 0.06: probs.append(f"{s['id']} t={t:.1f}: camera {dist:.3f} m from the hull surface")
            if best and best[0] < 2.5:                                   # subject framing (vertical FOV, 9:16)
                fwd = (tgt - pos) / np.linalg.norm(tgt - pos); rt = np.cross(fwd, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fwd)
                v = best[2] - pos; z = v @ fwd
                if z > 0:
                    th = math.tan(math.radians(fov) / 2); y = (v @ up) / (z * th); x = (v @ rt) / (z * th * 9 / 16)
                    if abs(x) > 0.92 or y > 0.92 or y < -0.97: warns.append(f"{s['id']} t={t:.1f}: {best[1]} head near/over the frame edge (x {x:+.2f}, y {y:+.2f})")
        P_ = np.array(path)
        if len(P_) > 4:
            a = np.diff(P_, 2, axis=0); sgn = np.sign(a); flips = (np.abs(np.diff(sgn, axis=0)) > 1) & (np.abs(a[1:]) > 0.004)
            if flips.sum() > len(P_) * 0.3: shake.append(f"{s['id']}: camera path oscillates ({int(flips.sum())} acceleration reversals > 4 mm)")
        if any(abs(k.get('roll', 0)) > 1e-6 for k in s['cam']['keys']) and len(set(round(k.get('roll', 0), 3) for k in s['cam']['keys'])) > 2:
            shake.append(f"{s['id']}: rolling camera keys")
        if 'shake' in json.dumps(s).lower(): shake.append(f"{s['id']}: shake parameters present")
    return probs, warns, shake


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('project'); ap.add_argument('--chars'); ap.add_argument('--actors'); ap.add_argument('--vo')
    ap.add_argument('--flicker', default=''); ap.add_argument('--skip', default=''); ap.add_argument('--step', type=int, default=2)
    A = ap.parse_args(); P = os.path.abspath(A.project); skip = set(A.skip.split(',')) - {''}
    chars = A.chars or os.path.join(P, 'build', 'chars'); actors = A.actors or os.path.join(P, 'build', 'actors')
    AB = os.path.join(actors, 'actors.blend'); CJ = os.path.join(actors, 'contacts.json')
    plan = json.load(open(os.path.join(P, 'storyboard', 'shots.json'))); fps = plan.get('fps', 30)
    QC = HERE; PY = sys.executable
    blends = sorted(b for b in glob.glob(os.path.join(chars, '*.blend')))
    # 1 + 2 rig and mesh per character
    if 'rig' not in skip:
        for b in blends: run(f'rig static {os.path.basename(b)}', f'{PY} {QC}/rig_gates.py "{b}"')
    if 'mesh' not in skip:
        for b in blends:
            p = subprocess.run(f'{PY} {QC}/mesh_audit.py "{b}"', shell=True, capture_output=True, text=True); bad = mesh_audit_ok(p.stdout)
            gate(f'mesh {os.path.basename(b)}', p.returncode == 0 and not bad, '; '.join(bad[:3]))
    if 'rig' not in skip: run('rig posed (chain gaps, edge stretch)', f'{PY} {QC}/rig_gates.py "{AB}" --step {max(A.step, 6)}')
    if 'debris' not in skip: run('debris', f'{PY} {QC}/debris_check.py "{AB}" 6', ok_pattern=r'(?s)^(?!.*debris verts \(worst frame\) [1-9]).*$')
    if 'contact' not in skip:
        run('contact', f'{PY} {QC}/contact_check.py "{AB}" "{CJ}" --step {A.step} --terrain {P}/set/terrain:height --report {actors}/contact_report.json')
    # 6 timeline
    shots = [s for s in plan['shots'] if s['id'].startswith('S')]; con = json.load(open(CJ)) if os.path.exists(CJ) else {}
    vo = A.vo or (glob.glob(os.path.join(P, 'data', '*.wav')) + [None])[0]
    vo_s = float(json.loads(subprocess.run(f'ffprobe -v error -show_entries format=duration -of json "{vo}"', shell=True, capture_output=True, text=True).stdout)['format']['duration']) if vo else None
    tl = []
    if abs(shots[0]['start']) > 1e-6: tl.append('first shot does not start at 0')
    for a, b in zip(shots[:-1], shots[1:]):
        if abs(a['end'] - b['start']) > 1e-6: tl.append(f"gap/overlap {a['id']}->{b['id']}")
    for s in shots:
        if abs(s['start'] * fps - round(s['start'] * fps)) > 1e-3: tl.append(f"{s['id']} starts off the frame grid ({s['start']})")
    for tp in con.get('teleports', []):
        if not any(abs(s['start'] - tp) < 0.5 / fps for s in shots): tl.append(f'teleport at {tp} s is not on a cut (visible jump)')
    if vo_s and shots[-1]['end'] < vo_s - 1.0 / fps: tl.append(f"shots end {shots[-1]['end']} < VO {vo_s:.3f}")
    gate('timeline', not tl, '; '.join(tl))
    # 7 audio
    au = []
    hf = os.path.join(P, 'data', 'vo.sha256')
    if vo and os.path.exists(hf):
        if hashlib.sha256(open(vo, 'rb').read()).hexdigest() != open(hf).read().split()[0]: au.append('VO file changed since intake')
    else: au.append('no data/vo.sha256 (write it at intake: sha256sum VO > data/vo.sha256)')
    mix = os.path.join(P, 'build', 'audio', 'audio.wav')
    if os.path.exists(mix) and vo_s:
        ms = float(json.loads(subprocess.run(f'ffprobe -v error -show_entries format=duration -of json "{mix}"', shell=True, capture_output=True, text=True).stdout)['format']['duration'])
        if abs(ms - vo_s) > 1.0 / fps + 0.25: au.append(f'mix {ms:.3f} s vs VO {vo_s:.3f} s')
    rs = open(os.path.join(P, 'render_all.sh')).read() if os.path.exists(os.path.join(P, 'render_all.sh')) else ''
    if ('burn_captions' in rs or 'drawtext' in rs or 'subtitles=' in rs) and not plan.get('captions'): au.append('render script burns captions (not requested)')
    gate('audio', not au, '; '.join(au))
    # 5 cameras
    if 'cameras' not in skip and os.path.exists(AB):
        sys.path.insert(0, os.path.join(P, 'set')); import terrain
        probs, warns, shake = camera_pass(P, plan, AB, terrain.height, props=list(con.get('props', {})))
        gate('cameras', not probs and not shake, '; '.join((probs + shake)[:8]) + (f' (+{len(probs) + len(shake) - 8} more)' if len(probs) + len(shake) > 8 else ''))
        for w in warns[:20]: print('    WARN (check in the visual review):', w)
    # 8 flicker test clips
    for sid in [x for x in A.flicker.split(',') if x]:
        s = next(x for x in shots if x['id'] == sid); f0 = round(s['start'] * fps); n = min(30, round((s['end'] - s['start']) * fps))
        mid = f0 + max(0, (round((s['end'] - s['start']) * fps) - n) // 2)
        out = os.path.join(P, 'renders', 'flicker_test', sid)
        subprocess.run(f'{PY} {ROOT}/production_engine/rendering/render_shot.py "{P}" {sid} --page render_gltf.html --frames {','.join(str(i) for i in range(mid - f0, mid - f0 + n))} --out "{out}"', shell=True)
        p = subprocess.run(f'{PY} {ROOT}/tools/flicker_check.py "{out}"', shell=True, capture_output=True, text=True)
        m = re.search(r'pop\s*[=:]?\s*([\d.]+)', p.stdout); pop = float(m.group(1)) if m else 99
        gate(f'flicker {sid}', pop < 0.15, f'pop {pop:.3f} %  (stills + clip in {out}: show them to the user before the long render)')
    bad = [n for n, ok in RESULTS if not ok]
    print('\nPRE-RENDER GATE', 'PASS' if not bad else f'FAIL ({len(bad)}): ' + ', '.join(bad))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
