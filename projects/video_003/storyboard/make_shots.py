"""Write storyboard/shots.json for video_003 (Musashi vs Kojiro, Ganryujima 1612) from the VO word timings and the staging tracks
exported by characters/animate.py. Blender Z-up coordinates. Smooth cameras only (no shake, user rule 2026-11-29).
  python3 make_shots.py TRACKS.json"""
import json, math, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
trk = json.load(open(sys.argv[1])); FPS = trk['fps']


def at(name, t):
    a = trk[name]; i = min(len(a) - 1, max(0, int(round(t * FPS)))); return a[i]


def boat_rel(t, side, back, up, look_up=0.55, look_fwd=0.0):
    """Camera beside the moving boat: side (+ = starboard of travel), back (+ = behind), height up; looks at Musashi."""
    bx, by, bz, yaw = at('boat', t); mx, my, mz, mh = at('mus', t)
    hd = math.atan2(at('boat', t + 0.5)[0] - bx, -(at('boat', t + 0.5)[1] - by)) if t < 22.6 else mh   # boat travel frame (Musashi faces the stern)
    fwd = (math.sin(hd), -math.cos(hd)); rt = (math.cos(hd), math.sin(hd))
    pos = [mx + rt[0] * side - fwd[0] * back, my + rt[1] * side - fwd[1] * back, up]
    tgt = [mx + fwd[0] * look_fwd, my + fwd[1] * look_fwd, mz + look_up]
    return pos, tgt


def S(id, t0, t1, mood, keys, **kw):
    d = dict(id=id, start=round(t0, 3), end=round(t1, 3), mood=mood, cam=dict(keys=keys)); d.update(kw); return d


def K(t, pos, tgt, fov=40, roll=0):
    return dict(t=round(t, 3), pos=[round(v, 3) for v in pos], tgt=[round(v, 3) for v in tgt], fov=fov, roll=roll)


CHAR_FAR = ['JUDGE_A', 'JUDGE_B', 'ATTEND_A', 'ATTEND_B']
shots = []
# S01 opening: low wide on the beach, Kojiro pacing, judges' camp behind; slow push-in
shots.append(S('S01', 0.0, 2.93, 'mystery', [K(0, (3.4, -3.6, 0.85), (-0.2, 1.4, 1.35), 42), K(2.93, (2.9, -2.8, 0.9), (-0.1, 1.3, 1.35), 40)],
               dof=dict(fstop=4.0), fade_in=0.5))
# S02 Musashi in the rowboat far out at sea: tracking beside the boat
ks = []
for i in range(20):
    tt = 2.93 + i * (4.83 - 2.93) / 19; w = i / 19
    pp, gg = boat_rel(tt, 6.5 - 0.9 * w, 0.8 + 0.2 * w, 2.3 - 0.2 * w, 0.55, -0.5)        # stern quarter: Musashi faces the rower (stern)
    ks.append(K(tt - 2.93, pp, gg, 34 - 2 * w))
shots.append(S('S02', 2.93, 4.83, 'mystery', ks, hide=CHAR_FAR + ['KOJIRO'], dof=dict(fstop=2.8)))
# S03 aerial: the islet in the strait
shots.append(S('S03', 4.83, 8.17, 'serious', [K(0, (34, -78, 46), (0, 14, 0), 44), K(3.34, (24, -60, 36), (-2, 16, 0), 42)], dof=False, shadow=dict(c=(0, 0, 0), r=40)))
# S04 Kojiro waits in the blazing sun: low hero angle, slow push
shots.append(S('S04', 8.17, 10.5, 'serious', [K(0, (-0.35, -4.4, 0.62), (-1.2, 1.0, 1.55), 36), K(2.33, (-0.55, -3.5, 0.7), (-1.2, 1.0, 1.58), 34)],
               dof=dict(fstop=2.8), look=dict(tint=[1.07, 1.0, 0.9], exposure=1.06)))
# S05 the Drying Pole: slide along the sheathed sword at his hip
shots.append(S('S05', 10.5, 14.8, 'serious', [K(0, (-0.25, -0.35, 1.55), (-1.05, 0.85, 1.45), 32), K(4.3, (0.15, 0.35, 1.3), (-0.95, 1.25, 1.1), 32)],
               dof=dict(fstop=2.0), look=dict(tint=[1.05, 1.0, 0.92])))
# S06 'He has never lost.' low close-up
shots.append(S('S06', 14.8, 16.13, 'tension', [K(0, (-0.9, -0.55, 1.35), (-1.2, 1.0, 1.68), 30), K(1.33, (-0.95, -0.35, 1.38), (-1.2, 1.0, 1.68), 28)], dof=dict(fstop=2.0)))
# S07 over Kojiro's shoulder: the boat still far out across the water
bx, by = at('boat', 18.0)[:2]
shots.append(S('S07', 16.13, 19.7, 'calm', [K(0, (0.25, 2.5, 2.0), (bx, by, 0.8), 16), K(3.57, (0.1, 2.4, 1.95), (bx, by, 0.8), 14)],
               dof=dict(focus=(bx, by, 0.8), fstop=2.8)))
# S08 close on Musashi carving the spare oar on the bow thwart (he faces the rower), seen over the starboard oar
# dense keys: a 2-key eased camera lags the moving boat mid-shot and Musashi slid out of frame (seen in the first render)
ks = []
for i in range(30):
    tt = 19.7 + i * (22.55 - 19.7) / 29; w = i / 29
    pp, gg = boat_rel(tt, 2.6 - 0.3 * w, 0.6, 1.55 - 0.1 * w, 0.70, 0.0)              # high stern quarter, above the oar sweep
    ks.append(K(tt - 19.7, pp, gg, 34 - 2 * w))
shots.append(S('S08', 19.7, 22.63, 'calm', ks, hide=CHAR_FAR + ['KOJIRO'], dof=dict(fstop=2.0)))
# S09 the boat scrapes the shore: waterline-level from the beach
shots.append(S('S09', 22.63, 24.9, 'tension', [K(0, (5.2, -6.8, 0.32), (3.0, -14.0, 0.55), 36), K(2.27, (4.8, -7.3, 0.3), (2.7, -11.6, 0.5), 34)], dof=dict(fstop=2.8)))
# S10 Kojiro shaking with rage, striding to the water: backing camera
shots.append(S('S10', 24.9, 26.9, 'tension', [K(0, (0.2, -2.6, 1.55), (-1.1, 0.8, 1.6), 34), K(2.0, (1.05, -6.2, 1.5), (0.45, -3.6, 1.55), 32)], dof=dict(fstop=2.4)))
# S11 the draw
shots.append(S('S11', 26.9, 28.3, 'intense', [K(0, (2.1, -5.0, 1.35), (0.5, -3.7, 1.25), 34), K(1.4, (2.0, -5.25, 1.45), (0.5, -3.7, 1.35), 32)], dof=dict(fstop=2.4)))
# S12 he flings the scabbard into the surf
shots.append(S('S12', 28.3, 30.33, 'intense', [K(0, (4.8, -1.0, 1.9), (-0.6, -5.6, 0.9), 50), K(2.03, (4.6, -1.3, 1.85), (-1.2, -7.2, 0.5), 50)], dof=dict(fstop=4.0)))
# S13 Musashi steps into the knee-deep water (low, at the waterline)
shots.append(S('S13', 30.33, 32.37, 'serious', [K(0, (4.2, -5.4, 0.55), (1.9, -9.9, 0.7), 40), K(2.04, (3.9, -5.2, 0.6), (1.3, -8.2, 0.85), 40)], dof=dict(fstop=2.4)))
# S14 over Kojiro's shoulder: Musashi speaks, backlit by the sun
shots.append(S('S14', 32.37, 37.03, 'serious', [K(0, (-0.05, -2.55, 1.86), (1.15, -8.0, 1.72), 28), K(4.66, (0.12, -2.95, 1.84), (1.15, -8.0, 1.74), 26)],
               dof=dict(focus=(1.15, -8.0, 1.75), fstop=2.4)))
# S15 Kojiro charges, blinded by the sun at Musashi's back (low, looking into the sun)
shots.append(S('S15', 37.03, 40.37, 'fight', [K(0, (-0.25, -0.6, 0.75), (1.2, -8.6, 2.6), 52), K(3.34, (-0.05, -1.4, 0.7), (1.2, -8.8, 2.45), 50)],
               dof=dict(focus=(1.15, -8.0, 1.6), fstop=4.0), look=dict(bloom=0.5, exposure=1.05)))
# S16 the slash: side profile
shots.append(S('S16', 40.37, 42.2, 'fight', [K(0, (5.4, -6.4, 1.55), (1.0, -7.3, 1.4), 46), K(1.83, (5.2, -6.7, 1.5), (1.0, -7.35, 1.38), 44)], dof=dict(fstop=2.8)))
# S17 the headband halves fall into the shallows
shots.append(S('S17', 42.2, 44.5, 'tension', [K(0, (2.5, -8.0, 0.85), (1.15, -7.5, 0.05), 38), K(2.3, (2.4, -8.05, 0.75), (1.15, -7.5, 0.0), 36)], dof=dict(fstop=2.0)))
# S18 Musashi doesn't flinch: close-up
shots.append(S('S18', 44.5, 45.97, 'tension', [K(0, (0.25, -6.95, 1.42), (1.12, -7.98, 1.3), 30), K(1.47, (0.32, -7.05, 1.4), (1.12, -7.98, 1.3), 28)], dof=dict(fstop=2.0)))
# S19 the carved oar vs the blade: slow lateral move, both weapons in frame
shots.append(S('S19', 45.97, 49.47, 'tension', [K(0, (5.6, -6.2, 1.45), (0.95, -7.45, 1.45), 44), K(3.5, (5.3, -8.0, 1.4), (0.95, -7.5, 1.5), 44)], dof=dict(fstop=4.0)))
# S20 the strike: side-on to the line between them (computed from the staging at the blow) so the oar visibly lands on the helmet
_bt = json.load(open(os.path.join(os.path.dirname(sys.argv[1]), 'beats.json')))['T_HIT']
_m, _k = at('mus', _bt), at('koj', _bt)
_c = [(_m[0] + _k[0]) / 2, (_m[1] + _k[1]) / 2]; _d = [_k[0] - _m[0], _k[1] - _m[1]]; _L = math.hypot(*_d); _n = [-_d[1] / _L, _d[0] / _L]
if _n[1] < 0: _n = [-_n[0], -_n[1]]                                       # stand on the land side, the sea behind them
_p0 = [_c[0] + _n[0] * 5.4, _c[1] + _n[1] * 5.4, 1.25]; _p1 = [_c[0] + _n[0] * 4.7, _c[1] + _n[1] * 4.7, 1.3]   # both full figures in frame
shots.append(S('S20', 49.47, 51.73, 'intense', [K(0, _p0, (_c[0], _c[1], 1.25), 42), K(2.26, _p1, (_c[0], _c[1], 1.15), 42)], dof=dict(fstop=2.8)))
# S21 Kojiro drops in the wet sand
shots.append(S('S21', 51.73, 53.3, 'sad', [K(0, (-2.4, -5.3, 1.0), (0.9, -6.1, 0.5), 42), K(1.57, (-2.3, -5.1, 0.9), (0.9, -5.9, 0.3), 42)], dof=dict(fstop=4.0)))
# S22 Musashi bows to the judges (judges' camp in the background)
shots.append(S('S22', 53.3, 55.4, 'sad', [K(0, (3.7, -11.6, 1.5), (-2.84, -1.53, 1.3), 32), K(2.1, (3.55, -11.4, 1.5), (-3.0, -1.3, 1.3), 31)],
               dof=dict(focus=(1.15, -8.0, 1.5), fstop=4.0)))
# S23 he walks back to his boat
shots.append(S('S23', 55.4, 57.53, 'sad', [K(0, (0.0, -4.6, 1.55), (1.9, -10.0, 1.0), 36), K(2.13, (0.3, -5.2, 1.5), (2.3, -10.8, 0.9), 34)], dof=dict(fstop=2.8)))
# S24 he rows away; crane up over the beach (Kojiro on the sand, judges standing)
shots.append(S('S24', 57.53, 61.21, 'epic', [K(0, (-2.2, -1.2, 1.6), (4.0, -16.0, 0.6), 44), K(3.68, (-4.5, 1.5, 7.5), (6.0, -24.0, 0.0), 46)],
               dof=dict(fstop=5.6), fade_out=0.6, shadow=dict(c=(1.5, -9.0, 0), r=22)))

# cuts where positions teleport (boat jump 22.63, Musashi out of / back into the boat 30.33 / 57.53) must sit exactly on the
# frame grid: a start between two animation keys interpolates across the jump and ghosts the old position into frame 0
import math as _m
import numpy as _np


def _smooth_follow(shot, deg=2):
    """Boat-follow cameras inherit the boat's bob/roll from the tracked character: fit a low-order curve through the keys so the
    camera glides (no shake rule; pre-render gate 'cameras' caught S02 oscillating)."""
    K = shot['cam']['keys']
    if len(K) < 6: return
    t = _np.array([k['t'] for k in K])
    for f in ('pos', 'tgt'):
        A = _np.array([k[f] for k in K]); fit = [_np.polyval(_np.polyfit(t, A[:, i], deg), t) for i in range(3)]
        for j, k in enumerate(K): k[f] = [round(float(fit[i][j]), 3) for i in range(3)]


for _s in shots:
    if _s['id'] in ('S02', 'S08'): _smooth_follow(_s)
# every other cut is snapped to the frame grid too (pre-render gate: timeline)
for a, b in zip(shots[:-1], shots[1:]):
    g = (_m.ceil(b['start'] * FPS - 1e-6) if b['id'] in ('S09', 'S13', 'S24') else round(b['start'] * FPS)) / FPS
    a['end'] = b['start'] = round(g, 6)
# S22/S23: the default shadow frustum follows the look-at point (the judges far away): Musashi in the foreground got a coarse map
# and shadow acne on his bent haori (dark blotches, 2026-12-01 review) -> frustum centred on him, 4096 map
for _s in shots:
    if _s['id'] in ('S22', 'S23'):
        _mm = at('mus', (_s['start'] + _s['end']) / 2); _s['shadow'] = dict(c=[round(_mm[0], 2), round(_mm[1], 2), 0], r=7); _s['shadow_map'] = 4096
# render-time optimisation (2026-12-01): slow / static shots render 1 motion-blur sub-frame instead of 2 (~45 % faster there)
for _s in shots:
    if _s['id'] in ('S03', 'S04', 'S05', 'S06', 'S07', 'S14', 'S17', 'S18', 'S22'): _s['motion_blur'] = 1
plan_path = os.path.join(HERE, 'shots.json')
plan = json.load(open(plan_path))
plan['shots'] = shots
json.dump(plan, open(plan_path, 'w'), indent=1)
print('shots', len(shots), 'total', shots[-1]['end'])
