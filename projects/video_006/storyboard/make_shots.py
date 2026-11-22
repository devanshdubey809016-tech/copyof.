"""video_006 shot generator -> storyboard/shots.json (+ framing report). Timings from analysis/timing_sheet.md (word-level cuts).
Environments: deck (states storm/night/morning), hold (default), sea (storm/dawn). Ship-riding keys come from
production_engine/utilities/ocean.py (same Gerstner waves as the ocean effect)."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.dirname(HERE); REPO = os.path.abspath(os.path.join(PROJ, '../..'))
sys.path.insert(0, REPO + '/production_engine/utilities'); import ocean as O
FPS = 30

# ------------------------------------------------------------------ looks
STORM_SKY = dict(type='sky', zenith=[0.04, 0.045, 0.055], horizon=[0.22, 0.235, 0.25], cloud=[0.27, 0.28, 0.3], cloud_dark=[0.025, 0.03, 0.038], cover=0.85, speed=0.03)
SEA_HIDE = ['hill_*', 'quay', 'qc_*', 'shed_*', 'breakwater', 'bw_head', 'lh_*']
STORM_FOG = dict(color=[0.16, 0.175, 0.19], density=0.0028)
NIGHT_SKY = dict(type='sky', zenith=[0.004, 0.005, 0.008], horizon=[0.02, 0.024, 0.03], cloud=[0.03, 0.032, 0.04], cloud_dark=[0.003, 0.004, 0.006], cover=0.9, speed=0.04, below=[0.01, 0.012, 0.015])
MORNING_SKY = dict(type='sky', zenith=[0.16, 0.30, 0.55], horizon=[0.75, 0.70, 0.62], cloud=[0.95, 0.85, 0.75], cloud_dark=[0.45, 0.42, 0.45], cover=0.35, speed=0.01,
                   sun=dict(dir=-5, elev=12, color=[6.0, 4.2, 2.6], size=0.03))
DAWN_SKY = dict(type='sky', zenith=[0.10, 0.17, 0.34], horizon=[0.95, 0.62, 0.40], cloud=[1.0, 0.66, 0.46], cloud_dark=[0.22, 0.18, 0.26], cover=0.55, speed=0.01,
                sun=dict(dir=48, elev=6, color=[8.0, 4.6, 2.3], size=0.04))
OCEAN_STORM = dict(deep=[0.006, 0.013, 0.016], scatter=[0.010, 0.028, 0.026], foam=[0.62, 0.66, 0.68], foam_amount=0.95, env_intensity=0.55, rough=0.14)
OCEAN_DAWN = dict(deep=[0.012, 0.04, 0.07], scatter=[0.02, 0.06, 0.07], foam=[0.9, 0.85, 0.8], foam_amount=0.35, env_intensity=0.55, rough=0.1)


def cam(t, pos, target, fov=40, roll=0):
    return dict(t=t, pos=[round(v, 4) for v in pos], target=[round(v, 4) for v in target], fov=fov, roll=roll)


def rain(c, n=1400, wind=3.0, size=9):
    return dict(type='rain', box=[c[0] - size, c[0] + size, c[1] - size, c[1] + size, c[2] - 6, c[2] + 9], count=n, speed=11, wind=wind, opacity=0.28, length=0.35)


def flashes(times, k=2.6, dirs=None):
    return [[t, 0.22, k, (dirs or {}).get(t, 20), 18] for t in times]


# ------------------------------------------------------------------ framing check (Blender coords, 9:16)
def ndc(c, p):
    import numpy as np
    P = np.array(c['pos'], float); T = np.array(c['target'], float); f = T - P; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    d = np.array(p, float) - P; z = d @ f
    th = math.tan(math.radians(c.get('fov', 40)) / 2)
    return round(float((d @ r) / z / (th * 9 / 16)), 2), round(float((d @ u) / z / th), 2), round(float(z), 2)


# ------------------------------------------------------------------ deck helpers
CAPT = (-39.6, 0.6)
DECK_HIDE = ['port_*']


def deck_ocean(level, waves, motion, center, **kw):
    d = dict(type='ocean', level=level, center=list(center), waves=waves, fog=STORM_FOG, motion=motion, **OCEAN_STORM); d.update(kw); return d


def valve_turn(name_idx, y, t0, t1, step=0.62, grip=0.44, deg=70.0, who='sailor4', a0=0.0):
    """hand-over-hand turning of valve wheel `valve_<i>` (centre (-11.0, y, 1.5), rim r = 0.42) by a sailor standing at +X facing -X.
    Returns (object keys, reach actions). Wheel turns `deg` per grip phase, pauses while the hands re-grip."""
    keys = []; acts = []; A = a0; t = t0; k = 0; R = 0.40
    keys.append(dict(t=0.0, pos=[-11.0, y, 1.08], rot=[0, 0, A]))
    while t < t1 - 0.05:
        tg = min(t + grip, t1 + 1.0)
        keys.append(dict(t=round(t, 3), pos=[-11.0, y, 1.08], rot=[0, 0, round(A, 2)]))
        A2 = A + deg
        keys.append(dict(t=round(tg, 3), pos=[-11.0, y, 1.08], rot=[0, 0, round(A2, 2)], ease='inOut'))
        for hand, wa in (('R', 58.0), ('L', -58.0)):   # world angle of the grip at the phase start
            la = math.radians(wa - A)
            tgt = f'obj:valve_{name_idx}@{R * math.cos(la):.4f},{R * math.sin(la):.4f},0.03'
            acts.append(dict(type='reach', hand=hand, target=tgt, t0=round(t - 0.12, 3), t1=round(tg + 0.1, 3), ease_in=0.12, ease_out=0.12, pose='grip'))
        A = A2; t += step; k += 1
    keys.append(dict(t=round(t1 + 2, 3), pos=[-11.0, y, 1.08], rot=[0, 0, round(A, 2)]))
    return keys, acts


def capsize_keys(W, t0, t1, pos, heading, roll_fn, level=0.0, pivot_local=(0, 0, -5.5), base_z=7.5, response=1.0, step=1, damping=0.5, time_offset=0.0):
    """ride the waves + scripted roll about the ship's bow axis around `pivot_local` (kept at the waterline)."""
    base = O.ride_keys(W, t0, t1, FPS, pos=pos, heading=heading, length=120, beam=18, level=level, draft_z=base_z, response=response, damping=damping, step=step, time_offset=time_offset)
    out = []
    for k in base:
        t = k['t']; rl = k['rot'][0] + roll_fn(t); pt = k['rot'][1]; yw = k['rot'][2]
        # rotation matrix R = Rz(yaw) Ry(pitch) Rx(roll) (Blender ZYX); keep the pivot where it was without the scripted roll
        def R(roll, pitch, yaw):
            cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll)); cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch)); cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            Rx = [[1, 0, 0], [0, cr, -sr], [0, sr, cr]]; Ry = [[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]]; Rz = [[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]
            mm = lambda A, B: [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
            return mm(Rz, mm(Ry, Rx))
        p = pivot_local; R0 = R(k['rot'][0], pt, yw); R1 = R(rl, pt, yw)
        w0 = [k['pos'][i] + sum(R0[i][j] * p[j] for j in range(3)) for i in range(3)]
        # upside down the hull floats low, its (red) bottom ~2.5 m proud: sink the pivot as the roll passes 90 deg
        lift = -3.3 * max(0.0, -math.cos(math.radians(roll_fn(t))))
        pos2 = [w0[i] - sum(R1[i][j] * p[j] for j in range(3)) + (lift if i == 2 else 0) for i in range(3)]
        out.append(dict(t=t, pos=[round(v, 4) for v in pos2], rot=[round(rl, 3), round(pt, 3), round(yw, 3)]))
    return out


def smoothstep(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a))); return u * u * (3 - 2 * u)


SHOTS = []
def shot(id, start, end, narration, env, state, camera, **kw):
    s = dict(id=id, start=start, end=end, narration=narration, env=env, state=state, camera=camera, transition_in=kw.pop('transition_in', {'type': 'cut'}))
    s.update(kw); SHOTS.append(s); return s


W_STORM = O.preset('storm', scale=0.9, seed_dir=200)          # waves travel toward +X-ish... dir 200 deg = from the ENE
W_DECK_STORM = O.preset('storm', scale=0.85, seed_dir=160)
ROLL = dict(pivot=[-20, 0, -4], heading=0, roll=[5.5, 9.0, 0.4], pitch=[1.6, 7.0, 1.1], heave=[1.0, 8.0, 0.0])

# ================================================================== s01 deck: captain orders the valves opened
c0 = cam(0, (-36.6, -1.9, 1.05), (-39.6, 0.65, 1.95), 38); c1 = cam(2.04, (-36.8, -1.7, 1.08), (-39.6, 0.65, 1.95), 35)
shot('s01', 0.0, 2.04, 'He ordered his crew to open the bottom valves and flood their own ship', 'deck', 'storm',
     dict(keys=[c0, c1], shake=0.35, far=3000, near=0.05),
     characters=[
         dict(id='captain', path=[dict(t=0, pos=list(CAPT), yaw=-22)], actions=[dict(type='point', hand='R', target=[-36.8, -0.9, -1.2], t0=0.25, t1=9, ease_in=0.35),
              dict(type='gesture', kind='fist_pump', hand='L', t0=1.0, t1=9, ease_in=0.3), dict(type='look', target='char:sailor1:head', t0=0, t1=9)],
              expr=[dict(t=0, face='determined'), dict(t=0.9, face='angry')], talk=[[0.0, 2.04]]),
         dict(id='sailor1', path=[dict(t=0, pos=[-38.34, -0.86], yaw=125)], actions=[dict(type='look', target='char:captain:head', t0=0, t1=9)], expr=[dict(t=0, face='worried')]),
         dict(id='sailor3', path=[dict(t=0, pos=[-38.3, 0.11], yaw=165)], actions=[dict(type='look', target='char:captain:head', t0=0, t1=9)], expr=[dict(t=0, face='surprised')])],
     effects=[STORM_SKY | dict(flash=flashes([0.55])), deck_ocean(-7.5, W_DECK_STORM, ROLL, (-36, -2)), rain((-37, 0, 2)),
              dict(type='splash', line=[[-30, -9.2, 1.2], [-24, -9.2, 1.2]], t0=0.6, spread=0.5, count=220, dir=95, elev=65, cone=40, speed=7, life=1.6, size=0.8, color=[0.62, 0.66, 0.68], opacity=0.55)],
     grade=dict(exposure=1.25, vignette=0.32, flash=[[0.55, 0.22, 0.6]]), hide=DECK_HIDE, caption=dict(y=0.16))

# ================================================================== s02 hold: sailors spin the sea valves, water bursts in
kv1, av1 = valve_turn(1, 0.0, 0.1, 1.88, a0=0)
kv2, av2 = valve_turn(2, 3.0, 0.22, 1.88, a0=20)
shot('s02', 2.04, 3.92, 'and flood their own ship with ocean water', 'hold', 'default',
     dict(keys=[cam(0, (-8.55, -4.9, 1.45), (-10.6, 2.6, 0.75), 46), cam(1.88, (-8.65, -4.6, 1.42), (-10.6, 2.6, 0.75), 43)], shake=0.25, near=0.05, far=200, impulses=[dict(t=0.95, amp=0.6, decay=0.35)]),
     characters=[
         dict(id='sailor4', path=[dict(t=0, pos=[-10.3, 0.0], yaw=180)], actions=av1 + [dict(type='bend', angle=12, t0=0, t1=9), dict(type='look', target=[-11.0, 0, 1.0], t0=0, t1=0.95), dict(type='look', target=[-9.9, -1.0, 0.1], t0=0.95, t1=9)],
              expr=[dict(t=0, face='determined'), dict(t=1.0, face='surprised')]),
         dict(id='sailor2', path=[dict(t=0, pos=[-10.3, 3.0], yaw=180)], actions=av2 + [dict(type='bend', angle=14, t0=0, t1=9), dict(type='look', target=[-11.0, 3.0, 1.0], t0=0, t1=9)],
              expr=[dict(t=0, face='focused')])],
     objects=[dict(name='valve_1', keys=kv1), dict(name='valve_2', keys=kv2)],
     effects=[dict(type='ocean', level=-0.3, level_keys=[[0.85, -0.3], [1.0, -0.04], [1.88, 0.06]], bounds=[-11.9, 11.9, -8.4, 8.4], waves=O.preset('chop', scale=0.6), env=True, deep=[0.02, 0.035, 0.03], scatter=[0.0, 0.0, 0.0], foam=[0.7, 0.72, 0.7], foam_amount=0.9, foam_bias=0.15, rough=0.1, env_intensity=1.0),
              dict(type='splash', line=[[-10.2, -3.2, 0.05], [-10.2, 3.2, 0.05]], t0=0.92, spread=0.96, count=1400, dir=0, elev=82, cone=26, speed=6.5, life=0.75, size=0.05, color=[0.9, 0.92, 0.9], opacity=0.85, drag=0.3),
              dict(type='splash', line=[[-10.2, -3.2, 0.05], [-10.2, 3.2, 0.05]], t0=0.95, spread=0.93, count=160, dir=0, elev=80, cone=30, speed=4.0, life=1.0, size=0.5, color=[0.85, 0.88, 0.84], opacity=0.22),
              dict(type='splash', at=[-10.1, -4.6, 0.95], t0=1.0, spread=0.88, count=400, dir=0, elev=-5, cone=12, speed=5.5, life=0.6, size=0.05, color=[0.9, 0.92, 0.9], opacity=0.85, drag=0.2)],
     grade=dict(exposure=0.98, vignette=0.34), caption=dict(y=0.82))

# ================================================================== s03 sea: the hurricane rolls in
HX, HY = -3000.0, 0.0
hero_s03 = O.ride_keys(W_STORM, 0, 2.30, FPS, pos=(HX, HY), heading=25, length=120, beam=18, draft_z=7.5, response=1.3, damping=0.6, step=2, time_offset=30)
shot('s03', 3.92, 6.22, 'right as a category five hurricane rolled in', 'sea', 'storm',
     dict(keys=[cam(0, (HX - 290, HY - 115, 7.0), (HX + 60, HY + 40, 34), 48), cam(2.3, (HX - 275, HY - 108, 7.6), (HX + 60, HY + 40, 38), 45)], shake=0.4, far=6000, near=0.3),
     objects=[dict(name='hero', keys=hero_s03)],
     effects=[STORM_SKY | dict(horizon=[0.32, 0.33, 0.35], cloud=[0.36, 0.37, 0.39], cloud_dark=[0.012, 0.014, 0.018], wall=dict(dir=23, width=55, height=0.32), cover=0.55, flash=flashes([1.05, 1.32], 3.2, {1.05: 30, 1.32: 10})),
              dict(type='ocean', level=0, center=[HX - 290, HY - 115], waves=W_STORM, fog=STORM_FOG | dict(density=0.0012), time_offset=30, **OCEAN_STORM),
              rain((HX - 290, HY - 115, 7), n=1500, wind=4)],
     grade=dict(exposure=1.2, vignette=0.35, flash=[[1.05, 0.25, 0.9], [1.32, 0.2, 0.6]]), hide=SEA_HIDE, caption=dict(y=0.8))

# ================================================================== s04 deck: the first mate grabs his arm
MATE_END = (-39.1, 0.1)
shot('s04', 6.22, 8.46, 'His first mate grabbed his arm, screaming that the pumps were', 'deck', 'storm',
     dict(keys=[cam(0, (-36.4, 4.6, 1.8), (-39.2, 0.15, 1.5), 36), cam(2.24, (-36.6, 4.3, 1.75), (-39.2, 0.15, 1.5), 33)], shake=0.35, far=3000, near=0.05),
     characters=[
         dict(id='captain', path=[dict(t=0, pos=list(CAPT), yaw=-10)], actions=[dict(type='look', target=[-30, -2, 1.5], t0=0, t1=0.6, ease_out=0.2), dict(type='look', target='char:mate:head', t0=0.55, t1=9, ease_in=0.25),
              dict(type='gesture', kind='hips', hand='L', t0=0, t1=9)], expr=[dict(t=0, face='determined'), dict(t=0.8, face='focused')]),
         dict(id='mate', preroll=True, path=[dict(t=-0.6, pos=[-36.3, -2.6]), dict(t=0.7, pos=list(MATE_END), yaw=138, turn_in=0.3)],
              actions=[dict(type='reach', hand='R', target='char:captain:elbowR', t0=0.5, t1=9, ease_in=0.25, pose='grip'), dict(type='look', target='char:captain:head', t0=0, t1=9),
                       dict(type='gesture', kind='explain', hand='L', t0=1.0, t1=9, ease_in=0.3)],
              expr=[dict(t=0, face='afraid'), dict(t=1.1, face='angry')], talk=[[0.95, 2.24]])],
     effects=[STORM_SKY | dict(flash=flashes([1.6], 2.0)), deck_ocean(-7.5, W_DECK_STORM, ROLL, (-38, 1), time_offset=8), rain((-38, 0, 2)),
              dict(type='splash', line=[[-33, 9.3, 1.2], [-28, 9.3, 1.2]], t0=1.2, spread=0.5, count=200, dir=-95, elev=65, cone=40, speed=7, life=1.6, size=0.8, color=[0.62, 0.66, 0.68], opacity=0.5)],
     grade=dict(exposure=1.25, vignette=0.32, flash=[[1.6, 0.2, 0.45]]), hide=DECK_HIDE, caption=dict(y=0.17))

# ================================================================== s05 deck: OTS close on the mate screaming; captain calm
shot('s05', 8.46, 10.80, "broken and they'd sink before the storm even hit.", 'deck', 'storm',
     dict(keys=[cam(0, (-40.15, 3.1, 1.9), (-39.1, 0.1, 1.55), 28), cam(2.34, (-40.1, 2.9, 1.88), (-39.1, 0.1, 1.55), 25)], shake=0.3, far=3000, near=0.05),
     characters=[
         dict(id='captain', path=[dict(t=0, pos=list(CAPT), yaw=-45)], actions=[dict(type='look', target='char:mate:head', t0=0, t1=9)], expr=[dict(t=0, face='determined')]),
         dict(id='mate', path=[dict(t=0, pos=list(MATE_END), yaw=135)], actions=[dict(type='look', target='char:captain:head', t0=0, t1=9),
              dict(type='gesture', kind='arms_out', hand='both', t0=0.65, t1=1.55, ease_in=0.25, ease_out=0.3), dict(type='gesture', kind='explain', hand='both', t0=1.5, t1=9, ease_in=0.3),
              dict(type='shake', t0=1.6, t1=2.2)],
              expr=[dict(t=0, face='angry'), dict(t=0.7, face='afraid'), dict(t=1.7, face='angry')], talk=[[0.0, 2.1]])],
     effects=[STORM_SKY, deck_ocean(-7.5, W_DECK_STORM, ROLL, (-38, 0), time_offset=10.3), rain((-39, 0.5, 2), n=1200)],
     grade=dict(exposure=1.25, vignette=0.34), hide=DECK_HIDE, caption=dict(y=0.16))

# ================================================================== s06 deck: every sailor stares at him
crew = [('sailor1', (-38.08, -0.2), 'surprised', 0.0), ('sailor2', (-36.67, 0.03), 'worried', 0.4), ('sailor3', (-37.48, 0.47), 'afraid', 0.8), ('sailor4', (-36.45, 0.62), 'surprised', 1.2),
        ('mate', (-38.6, 0.31), 'angry', 0.2)]   # all clear of hatch 1 (x > -36 is inside its coaming)
chars = [dict(id='captain', path=[dict(t=0, pos=list(CAPT), yaw=-12)], actions=[dict(type='gesture', kind='hips', hand='both', t0=0, t1=9)], expr=[dict(t=0, face='determined')])]
for cid, p, face, tf in crew:
    yaw = math.degrees(math.atan2(CAPT[1] - p[1], CAPT[0] - p[0]))
    a = [dict(type='look', target='char:captain:head', t0=0, t1=9)]
    if cid == 'sailor3': a = [dict(type='look', target='char:captain:head', t0=0, t1=1.4), dict(type='look', target='char:sailor1:head', t0=1.35, t1=2.0), dict(type='look', target='char:captain:head', t0=1.95, t1=9)]
    if cid == 'sailor2': a.append(dict(type='gesture', kind='chin', hand='R', t0=1.1, t1=9, ease_in=0.4))
    if cid == 'sailor4': a.append(dict(type='tilt', angle=-10, t0=0.8, t1=9))
    chars.append(dict(id=cid, path=[dict(t=0, pos=list(p), yaw=round(yaw, 1))], actions=a, expr=[dict(t=0, face='neutral'), dict(t=tf, face=face)]))
shot('s06', 10.80, 13.64, "Every sailor on deck stared at him like he'd lost his mind.", 'deck', 'storm',
     dict(keys=[cam(0, (-41.2, -1.0, 1.75), (-37.0, 0.6, 1.45), 44), cam(2.84, (-41.0, -0.9, 1.72), (-37.0, 0.6, 1.45), 41)], shake=0.3, far=3000, near=0.05),
     characters=chars,
     effects=[STORM_SKY | dict(flash=flashes([2.2], 1.8)), deck_ocean(-7.5, W_DECK_STORM, ROLL, (-35, -1), time_offset=12.6), rain((-36, 0, 2))],
     grade=dict(exposure=1.25, vignette=0.32, flash=[[2.2, 0.2, 0.4]]), hide=DECK_HIDE, caption=dict(y=0.13))

# ================================================================== s07 hold: completely empty
shot('s07', 13.64, 16.32, 'You see, their cargo hold was completely empty.', 'hold', 'default',
     dict(keys=[cam(0, (10.6, -7.3, 10.6), (-4.0, 2.0, 1.0), 62), cam(2.68, (9.6, -6.9, 8.4), (-4.5, 2.2, 1.6), 60)], shake=0.12, near=0.05, far=200),
     characters=[dict(id='sailor1', preroll=True, path=[dict(t=-0.5, pos=[-1.6, 0.2]), dict(t=1.7, pos=[-4.4, 1.6], yaw=160, turn_in=0.4), dict(t=2.68, pos=[-4.4, 1.6], yaw=120)],
                      actions=[dict(type='look', target=[-8, 6, 8], t0=1.6, t1=2.3), dict(type='look', target=[4, -6, 9], t0=2.2, t1=9)], expr=[dict(t=0, face='neutral')])],
     effects=[dict(type='dust', box=[-11, 11, -8, 8, 0.5, 11], count=500, color=[1, 0.9, 0.7], strength=0.35, size=0.006)],
     grade=dict(exposure=1.0, vignette=0.38), caption=dict(y=0.8))

# ================================================================== s08 sea: the empty ship rides high, red bottom showing
hero_s08 = O.ride_keys(W_STORM, 0, 2.12, FPS, pos=(HX, HY), heading=0, length=120, beam=18, draft_z=7.5, response=1.7, damping=0.45, step=2, time_offset=60)
shot('s08', 16.32, 18.44, 'And an empty cargo ship sits high out of the water', 'sea', 'storm',
     dict(keys=[cam(0, (HX - 25, HY - 235, 15), (HX + 2, HY, -1.5), 33), cam(2.12, (HX - 14, HY - 232, 15.5), (HX + 6, HY, -1.5), 32)], shake=0.35, far=6000, near=0.3),
     objects=[dict(name='hero', keys=hero_s08)],
     effects=[STORM_SKY | dict(cover=0.9), dict(type='ocean', level=0, center=[HX - 30, HY - 175], waves=W_STORM, fog=STORM_FOG | dict(density=0.0016), time_offset=60, **OCEAN_STORM),
              rain((HX - 30, HY - 175, 4), n=1200)],
     grade=dict(exposure=1.25, vignette=0.32), hide=SEA_HIDE, caption=dict(y=0.82))

# ================================================================== s09 sea macro: an empty plastic bottle bobbing high
BX, BY = -3200.0, -400.0
W_MACRO = O.preset('macro', scale=0.7, seed_dir=170)
bottle = O.ride_keys(W_MACRO, 0, 2.54, FPS, pos=(BX, BY), heading=35, length=0.22, beam=0.07, draft_z=0.022, response=1.0, damping=0.08, step=1, time_offset=5)
shot('s09', 18.44, 20.98, 'like an empty plastic bottle bobbing on the surface.', 'sea', 'storm',
     dict(keys=[cam(0, (BX + 0.75, BY - 0.6, 0.36), (BX, BY, 0.02), 40), cam(2.54, (BX + 0.7, BY - 0.56, 0.35), (BX, BY, 0.02), 38)], shake=0.15, far=3000, near=0.01),
     objects=[dict(name='bottle', keys=bottle)],
     effects=[STORM_SKY | dict(cover=0.8), dict(type='ocean', level=0, center=[BX, BY], waves=W_MACRO, radius=900, r0=0.02, rings=220, fog=STORM_FOG, time_offset=5, detail=0.5, detail_scale=7, **(OCEAN_STORM | dict(foam_amount=0.45, env_intensity=1.1, rough=0.06))),
              rain((BX, BY, 0.5), n=500, size=2)],
     grade=dict(exposure=1.25, vignette=0.3), hide=SEA_HIDE, caption=dict(y=0.2))

# ================================================================== s10 sea: a forty-foot wave slams a hollow hull, it rolls over
CX, CY = -2600.0, 500.0
W_BIG = O.preset('storm', scale=1.15, seed_dir=95)       # main swell from the port beam of shipC (heading 0 -> waves toward -Y side)
def roll_c(t):
    a = 26 * smoothstep(1.0, 1.6, t) - 14 * smoothstep(1.6, 2.2, t) * (1 - smoothstep(2.2, 2.4, t))
    return -(a + 168 * smoothstep(2.25, 3.95, t) * (1 if t > 2.2 else 0))
shipc = capsize_keys(W_BIG, 0, 4.32, (CX, CY), 0, roll_c, response=1.3, damping=0.5, time_offset=40)
shot('s10', 20.98, 25.30, 'When forty-foot waves slam into a hollow hull, it flips upside down in seconds.', 'sea', 'storm',
     dict(keys=[cam(0, (CX + 285, CY - 95, 14), (CX, CY + 5, 3.0), 36), cam(4.32, (CX + 275, CY - 92, 12.5), (CX, CY + 5, 1.0), 35)], shake=0.45, far=6000, near=0.3,
          impulses=[dict(t=1.05, amp=1.4, decay=0.4)]),
     objects=[dict(name='shipC', keys=shipc)],
     effects=[STORM_SKY | dict(flash=flashes([3.0], 2.4)), dict(type='ocean', level=0, center=[CX + 50, CY - 265], waves=W_BIG, fog=STORM_FOG | dict(density=0.0015), time_offset=40, **OCEAN_STORM),
              dict(type='splash', line=[[CX - 40, CY - 9.5, 2], [CX + 40, CY - 9.5, 2]], t0=1.0, spread=0.35, count=500, dir=90, elev=72, cone=30, speed=17, life=2.4, size=5.0, color=[0.66, 0.7, 0.72], opacity=0.6, drag=0.4),
              dict(type='splash', line=[[CX - 50, CY - 5, 0], [CX + 50, CY - 5, 0]], t0=3.0, spread=0.6, count=300, dir=90, elev=50, cone=50, speed=8, life=2.0, size=4.0, color=[0.66, 0.7, 0.72], opacity=0.5),
              rain((CX + 50, CY - 265, 12), n=1200)],
     grade=dict(exposure=1.2, vignette=0.32, flash=[[3.0, 0.22, 0.5]]), hide=SEA_HIDE, caption=dict(y=0.82))

# ================================================================== s11 sea: other captains pump water out
BXs, BYs = -2150.0, 180.0
W_S11 = O.preset('storm', scale=0.9, seed_dir=210)
shipb = O.ride_keys(W_S11, 0, 2.84, FPS, pos=(BXs, BYs), heading=12, length=120, beam=18, draft_z=7.5, response=1.6, damping=0.5, step=2, time_offset=80)
shipd = O.ride_keys(W_S11, 0, 2.84, FPS, pos=(-2397.0, 360.0), heading=25, length=120, beam=18, draft_z=7.5, response=1.6, damping=0.5, step=2, time_offset=80)
jets = []
for (sx, sy, hd) in ((BXs, BYs, 12), (-2397.0, 360.0, 25)):
    for xo in (-25, -5, 15):
        h = math.radians(hd); x = sx + xo * math.cos(h) + 9.4 * math.sin(h); y = sy + xo * math.sin(h) - 9.4 * math.cos(h)
        jets.append(dict(type='splash', at=[round(x, 2), round(y, 2), 6.0], t0=0, spread=2.84, repeat=0.0, count=420, dir=hd - 90, elev=14, cone=10, speed=12, life=1.4, size=1.5 if sx == BXs else 2.4,
                         color=[0.7, 0.74, 0.76], opacity=0.65, gravity=9.8, drag=0.2))
shot('s11', 25.30, 28.14, 'So while every other captain around them frantically pumped water out,', 'sea', 'storm',
     dict(keys=[cam(0, (-1969, 96, 11), (BXs - 20, BYs + 8, 3.0), 40), cam(2.84, (-1972, 92, 11.5), (BXs - 25, BYs + 10, 3.0), 39)], shake=0.4, far=6000, near=0.3),
     objects=[dict(name='shipB', keys=shipb), dict(name='shipD', keys=shipd)],
     effects=[STORM_SKY, dict(type='ocean', level=0, center=[BXs - 95, BYs - 150], waves=W_S11, fog=STORM_FOG | dict(density=0.0018), time_offset=80, **OCEAN_STORM)] + jets + [rain((BXs - 95, BYs - 150, 9), n=1200)],
     grade=dict(exposure=1.2, vignette=0.32), hide=SEA_HIDE, caption=dict(y=0.82))

# ================================================================== s12 hold: he lets ten thousand tons pour in
shot('s12', 28.14, 31.02, 'he intentionally let ten thousand tons of seawater pour in.', 'hold', 'default',
     dict(keys=[cam(0, (2.6, -4.6, 7.4), (-9.6, 2.6, 3.0), 52), cam(2.88, (1.6, -4.0, 7.0), (-9.8, 2.8, 3.4), 48)], shake=0.15, near=0.05, far=200),
     characters=[dict(id='captain', path=[dict(t=0, pos=[-10.72, 6.5], yaw=-20)], actions=[dict(type='look', target=[-6, 2, 1.0], t0=0, t1=9), dict(type='reach', hand='L', target=[-10.22, 6.0, 7.05], t0=0, t1=9, ease_in=0.01)],
                      expr=[dict(t=0, face='determined')])],
     effects=[dict(type='ocean', level=0.6, level_keys=[[0, 0.6], [2.88, 2.9]], bounds=[-11.9, 11.9, -8.4, 8.4], waves=O.preset('chop', scale=1.3, seed_dir=10), deep=[0.02, 0.035, 0.03],
                   scatter=[0.0, 0.0, 0.0], foam=[0.7, 0.72, 0.7], foam_amount=0.75, foam_bias=-0.18, detail=0.6, rough=0.1, env_intensity=1.0, time_offset=3),
              dict(type='splash', line=[[-10.0, -3.4, 0.6], [-10.0, 3.4, 0.6]], t0=0, spread=2.88, count=2200, dir=0, elev=84, cone=24, speed=8, life=0.85, size=0.07, color=[0.9, 0.92, 0.9], opacity=0.85, drag=0.3),
              dict(type='splash', line=[[-10.0, -3.4, 0.6], [-10.0, 3.4, 0.6]], t0=0, spread=2.88, count=420, dir=0, elev=80, cone=30, speed=6, life=1.3, size=0.9, color=[0.88, 0.9, 0.87], opacity=0.42),
              dict(type='splash', at=[-10.1, -4.6, 0.95], t0=0, spread=2.88, count=700, dir=10, elev=0, cone=10, speed=6.5, life=0.75, size=0.06, color=[0.9, 0.92, 0.9], opacity=0.85, drag=0.2),
              dict(type='splash', at=[-10.1, 4.6, 0.95], t0=0, spread=2.88, count=700, dir=-10, elev=0, cone=10, speed=6.5, life=0.75, size=0.06, color=[0.9, 0.92, 0.9], opacity=0.85, drag=0.2),
dict(type='dust', box=[-11, 11, -8, 8, 3, 11], count=250, color=[1, 0.9, 0.7], strength=0.3, size=0.006)],
     grade=dict(exposure=1.0, vignette=0.36), ground_height=6.0, caption=dict(y=0.85))

# ================================================================== s13 sea: the ship sinks 20 ft lower (draft marks at the bow)
def sink(t): return 7.5 - 6.1 * smoothstep(0.1, 1.95, t)
hero_s13 = O.ride_keys(W_STORM, 0, 2.10, FPS, pos=(HX, HY), heading=0, length=120, beam=18, draft_z=0.0, response=0.7, damping=0.7, step=1, time_offset=120)
for k in hero_s13: k['pos'][2] = round(k['pos'][2] + sink(k['t']), 4)
shot('s13', 31.02, 33.12, 'The ship sank twenty feet lower into the waves,', 'sea', 'storm',
     dict(keys=[cam(0, (HX + 74, HY - 34, 2.6), (HX + 52, HY - 8.5, -1.5), 34), cam(2.1, (HX + 73, HY - 33, 2.4), (HX + 52, HY - 8.5, -2.5), 34)], shake=0.3, far=6000, near=0.2),
     objects=[dict(name='hero', keys=hero_s13)],
     effects=[STORM_SKY, dict(type='ocean', level=0, center=[HX + 74, HY - 34], waves=O.preset('storm', scale=0.45, seed_dir=200), fog=STORM_FOG, time_offset=120, **OCEAN_STORM),
              rain((HX + 74, HY - 34, 3), n=1000)],
     grade=dict(exposure=1.25, vignette=0.32), hide=SEA_HIDE, caption=dict(y=0.85))

# ================================================================== s14 sea macro: a heavy dart instead of a cork
KX, KY = -3200.0, -420.0
CKX, CKY = KX + 0.32, KY - 0.47; DX_, DY_ = KX + 0.88, KY - 0.09
W_M2 = O.preset('macro', scale=1.0, seed_dir=150, length_scale=1.3)
cork = O.ride_keys(W_M2, 0, 2.32, FPS, pos=(CKX, CKY), heading=20, length=0.5, beam=0.5, draft_z=0.1, response=2.0, damping=0.05, step=1, time_offset=9,
                   extra_roll=lambda t: 35 * math.sin(t * 4.1) + 25 * math.sin(t * 7.3))
for k in cork: k['rot'][1] = round(k['rot'][1] + 30 * math.sin(k['t'] * 3.3 + 1), 2)
dart = O.ride_keys(W_M2, 0, 2.32, FPS, pos=(DX_, DY_), heading=0, length=0.3, beam=0.3, draft_z=0.0, response=0.05, damping=1.2, step=1, time_offset=9)
for k in dart: k['pos'][2] = round(k['pos'][2] * 0.25 + 0.62, 4)   # barrel top shows above the water
shot('s14', 33.12, 35.44, 'turning the hull into a heavy dart instead of a cork.', 'sea', 'storm',
     dict(keys=[cam(0, (KX + 1.45, KY - 5.6, 1.5), (KX + 0.6, KY - 0.3, 0.35), 40), cam(2.32, (KX + 1.4, KY - 5.3, 1.45), (KX + 0.6, KY - 0.3, 0.35), 38)], shake=0.2, far=3000, near=0.02),
     objects=[dict(name='cork', keys=cork), dict(name='dart', keys=dart)],
     effects=[STORM_SKY, dict(type='ocean', level=0, center=[KX + 0.6, KY - 1.0], waves=W_M2, radius=1200, r0=0.03, rings=230, fog=STORM_FOG, time_offset=9, detail=0.45, detail_scale=4, **(OCEAN_STORM | dict(foam_amount=0.7, env_intensity=0.9))),
              rain((KX, KY, 1), n=600, size=3)],
     grade=dict(exposure=1.25, vignette=0.3), hide=SEA_HIDE, caption=dict(y=0.17))

# ================================================================== s15 deck night: swells over the deck, the ship doesn't budge
W_NIGHT = O.preset('storm', scale=0.62, seed_dir=175)
shot('s15', 35.44, 39.12, "All night, giant swells crashed right over the deck, and the ship didn't budge.", 'deck', 'night',
     dict(keys=[cam(0, (-37.9, -7.3, 1.75), (-20, -2.5, 1.5), 46), cam(3.68, (-37.8, -7.25, 1.72), (-20, -2.7, 1.5), 44)], shake=0.08, far=3000, near=0.05),
     characters=[dict(id='captain', path=[dict(t=0, pos=[-35.1, -6.2], yaw=12)], actions=[dict(type='gesture', kind='hips', hand='both', t0=0, t1=9),
                      dict(type='look', target=[-20, -2, 1.5], t0=0, t1=9)], expr=[dict(t=0, face='determined')], blinks=[1.2, 3.0])],
     effects=[NIGHT_SKY | dict(flash=flashes([0.8, 2.95], 3.0, {0.8: 30, 2.95: -10})),
              deck_ocean(-1.55, W_NIGHT, dict(pivot=[-20, 0, -2], heading=0, roll=[0.6, 10, 0], pitch=[0.3, 8, 0], heave=[0.15, 9, 0]), (-30, -3), time_offset=20,
                         deep=[0.004, 0.008, 0.01], scatter=[0.004, 0.012, 0.012], foam=[0.55, 0.58, 0.6], fog=dict(color=[0.015, 0.018, 0.024], density=0.006)),
              dict(type='splash', line=[[-34, -9.6, 1.0], [-10, -9.6, 1.0]], t0=0.4, spread=0.6, count=420, dir=80, elev=62, cone=40, speed=10, life=2.0, size=2.2, color=[0.75, 0.75, 0.72], opacity=0.55),
              dict(type='splash', line=[[-30, 9.6, 1.0], [-6, 9.6, 1.0]], t0=2.1, spread=0.6, count=420, dir=-80, elev=62, cone=40, speed=10, life=2.0, size=2.2, color=[0.75, 0.75, 0.72], opacity=0.55),
              rain((-40, -6, 9), n=1500, wind=4.5)],
     grade=dict(exposure=1.35, vignette=0.38, flash=[[0.8, 0.2, 0.7], [2.95, 0.2, 0.6]]), hide=DECK_HIDE, caption=dict(y=0.12))

# ================================================================== s16 sea dawn: three lighter ships rolled over
W_DAWN = O.preset('swell', scale=0.8, seed_dir=190)
def upside(t): return 180.0
hulls = []
for nm, (x, y, hd) in (('shipB', (-2752.0, -14.0, 35)), ('shipC', (-2687.0, 71.0, -25)), ('shipD', (-2714.0, 177.0, 70))):
    hulls.append(dict(name=nm, keys=capsize_keys(W_DAWN, 0, 3.32, (x, y), hd, upside, response=0.8, damping=0.8, step=2, time_offset=200)))
hero_s16 = O.ride_keys(W_DAWN, 0, 3.32, FPS, pos=(-2618.0, 436.0), heading=185, length=120, beam=18, draft_z=1.4, response=0.4, damping=0.8, step=2, time_offset=200, drift=(-6.0, -0.5))
shot('s16', 39.12, 42.44, 'By morning, three lighter ships in the same storm had rolled completely over,', 'sea', 'dawn',
     dict(keys=[cam(0, (-2760, -170, 75), (-2700, 170, 0), 50), cam(3.32, (-2758, -176, 72), (-2700, 172, 0), 49)], shake=0.05, far=6000, near=0.3),
     objects=hulls + [dict(name='hero', keys=hero_s16)],
     effects=[DAWN_SKY, dict(type='ocean', level=0, center=[-2740, -60], waves=W_DAWN, fog=dict(color=[0.7, 0.55, 0.45], density=0.0006), time_offset=200, **OCEAN_DAWN)],
     grade=dict(exposure=1.3, vignette=0.3), caption=dict(y=0.82), transition_in=dict(type='fade_black', frames=10))

# ================================================================== s17 sea: into port past the lighthouse
hero_s17 = O.ride_keys(O.preset('calm', seed_dir=180), 0, 1.86, FPS, pos=(-88.0, -11.5), heading=8, length=120, beam=18, draft_z=1.4 + 2.5, response=0.5, damping=0.8, step=2, drift=(6.5, 0.9))
shot('s17', 42.44, 44.30, 'while his crew sailed into port', 'sea', 'dawn',
     dict(keys=[cam(0, (70, 170, 9), (-52.3, 11.8, 10), 40), cam(1.86, (69, 168, 9.2), (-50.0, 10.0, 10), 39)], far=6000, near=0.3),
     objects=[dict(name='hero', keys=hero_s17)],
     effects=[DAWN_SKY | dict(sun=dict(dir=-160, elev=9, color=[7.0, 4.2, 2.2], size=0.035)), dict(type='ocean', level=0, center=[26, 98], waves=O.preset('calm', seed_dir=180), fog=dict(color=[0.7, 0.58, 0.5], density=0.0005), **OCEAN_DAWN)],
     grade=dict(exposure=1.25, vignette=0.3), caption=dict(y=0.85))

# ================================================================== s18 deck morning: dry, safe, still floating
cheer = [('captain', (-39.48, -0.92), -60, [dict(type='gesture', kind='hips', hand='L', t0=0, t1=9), dict(type='gesture', kind='wave', hand='R', t0=0.4, t1=9, ease_in=0.3)], 'smile'),
         ('mate', (-39.48, -2.25), -55, [dict(type='gesture', kind='fist_pump', hand='R', t0=0.1, t1=9)], 'laugh'),
         ('sailor1', (-38.59, -1.16), -70, [dict(type='gesture', kind='wave_big', hand='R', t0=0.0, t1=9)], 'happy'),
         ('sailor3', (-39.6, 0.36), -50, [dict(type='gesture', kind='clap', hand='both', t0=0.2, t1=9)], 'laugh'),
         ('sailor2', (-38.09, -2.25), -75, [dict(type='gesture', kind='fist_pump', hand='R', t0=0.3, t1=9)], 'happy'),
         ('sailor4', (-40.68, -0.38), -45, [dict(type='gesture', kind='wave_big', hand='R', t0=0.5, t1=9)], 'relieved')]
shot('s18', 44.30, 46.30, 'dry, safe, and still floating.', 'deck', 'morning',
     dict(keys=[cam(0, (-36.3, -7.6, 2.0), (-40.2, 0.6, 1.55), 40), cam(2.0, (-36.25, -7.9, 2.05), (-40.2, 0.6, 1.6), 42)], far=3000, near=0.05),
     characters=[dict(id=c, path=[dict(t=0, pos=list(p), yaw=yw)], actions=a + [dict(type='look', target=[-33, -9, 2.2], t0=0, t1=9)], expr=[dict(t=0, face=f)], talk=[[0.2, 1.4]] if c == 'mate' else [])
                 for c, p, yw, a, f in cheer],
     effects=[MORNING_SKY, deck_ocean(-1.4, O.preset('calm', seed_dir=160), dict(pivot=[-20, 0, -2], heading=0, roll=[0.8, 9, 0], pitch=[0.3, 7, 0], heave=[0.2, 8, 0]), (-35, -4),
                                      deep=[0.01, 0.03, 0.045], scatter=[0.02, 0.045, 0.05], foam=[0.9, 0.88, 0.85], foam_amount=0.3, env_intensity=1.0, rough=0.08,
                                      fog=dict(color=[0.75, 0.7, 0.62], density=0.0007))],
     grade=dict(exposure=0.88, vignette=0.28), caption=dict(y=0.14))

# ------------------------------------------------------------------ sound effects (f = frame inside the shot)
def L(kind, d, g, f=0, pan=0.0): return dict(f=f, kind=kind, gain_db=g, pan=pan, params=dict(d=d))
def E(kind, f, g, pan=0.0, pitch=1.0): return dict(f=f, kind=kind, gain_db=g, pan=pan, pitch=pitch)
SFX = {
 's01': [L('wind', 2.2, -10), L('rain', 2.2, -15), E('thunder', 16, -11), E('wave', 18, -13, 0.5)],
 's02': [E('squeak', 3, -13), E('squeak', 22, -13, 0.3), E('squeak', 41, -13), L('gush', 1.1, -9, 27), E('splash', 28, -10)],
 's03': [L('wind', 2.3, -9), E('thunder', 31, -10), E('wave', 8, -12), L('rain', 2.3, -15)],
 's04': [E('footstep', 2, -13, 0.4), E('footstep', 9, -13, 0.3), E('footstep', 16, -13, 0.2), L('wind', 2.2, -12), L('rain', 2.2, -16), E('thunder', 48, -12)],
 's05': [L('wind', 2.3, -13), L('rain', 2.3, -17), E('wave', 28, -15, -0.4)],
 's06': [L('wind', 2.8, -12), E('creak', 18, -12), E('thunder', 66, -12)],
 's07': [E('creak', 6, -10), E('footstep', 4, -18), E('footstep', 19, -18), E('footstep', 34, -18), E('footstep', 49, -18)],
 's08': [L('wind', 2.1, -12), E('wave', 18, -10), E('creak', 34, -12)],
 's09': [L('wind', 2.5, -17), E('splash', 14, -14), E('splash', 46, -15)],
 's10': [L('wind', 4.3, -11), E('wave', 28, -9), E('impact', 31, -11), E('creak', 64, -8), E('splash', 92, -9), E('thunder', 90, -10)],
 's11': [L('gush', 2.8, -10, 0, 0.3), L('wind', 2.8, -12)],
 's12': [L('gush', 2.9, -9), E('splash', 40, -14)],
 's13': [E('creak', 6, -8), E('wave', 40, -12), L('wind', 2.1, -14)],
 's14': [E('splash', 8, -14, -0.3), E('splash', 34, -14, -0.3), E('splash', 58, -15, -0.3), L('wind', 2.3, -17)],
 's15': [L('wind', 3.7, -10), L('rain', 3.7, -14), E('wave', 10, -10, -0.3), E('thunder', 24, -11), E('wave', 61, -10, 0.3), E('thunder', 88, -12)],
 's16': [E('whoosh', 0, -20), E('splash', 50, -22)],
 's17': [E('horn', 8, -9)],
 's18': [L('cheer', 1.9, -9, 4)],
}
for s_ in SHOTS: s_['sfx'] = SFX.get(s_['id'], [])
# rain boxes follow the whole camera move (a box around the first key only left late frames dry); sea shots hide every parked prop
DYN = ('hero', 'shipB', 'shipC', 'shipD', 'bottle', 'cork', 'dart')
for s_ in SHOTS:
    ks = s_['camera']['keys']; mx = sum(k['pos'][0] for k in ks) / len(ks); my = sum(k['pos'][1] for k in ks) / len(ks); mz = sum(k['pos'][2] for k in ks) / len(ks)
    span = max(abs(ks[-1]['pos'][0] - ks[0]['pos'][0]), abs(ks[-1]['pos'][1] - ks[0]['pos'][1]))
    for e in s_.get('effects', []):
        if e['type'] == 'rain':
            h = max(9.0, span / 2 + 8.0) if s_['env'] != 'sea' or span > 2 else (e['box'][1] - e['box'][0]) / 2
            e['box'] = [round(mx - h, 2), round(mx + h, 2), round(my - h, 2), round(my + h, 2), round(mz - 6, 2), round(mz + 9, 2)]
            e['count'] = int(e['count'] * (h / 9.0) ** 2) if h > 9 else e['count']
    if s_['env'] == 'sea':
        used = {o['name'] for o in s_.get('objects', [])}
        s_['hide'] = (SEA_HIDE if s_['id'] != 's17' else []) + [n for n in DYN if n not in used]


plan = dict(fps=FPS, width=720, height=1280, output=[1080, 1920], fade_in=6, fade_out=14,
            music=dict(file='audio/music.mp3', gain_db=0), shots=SHOTS)
json.dump(plan, open(os.path.join(HERE, 'shots.json'), 'w'), indent=1)

# framing report
for s in SHOTS:
    c = s['camera']['keys'][0]; out = []
    for ch in s.get('characters', []):
        gh = s.get('ground_height', 0); p = ch['path'][0]['pos']; q = ch['path'][-1]['pos']; c2 = s['camera']['keys'][-1]
        out.append(f"{ch['id']}:{ndc(c, [p[0], p[1], gh + 1.55])}" + (f"->{ndc(c2, [q[0], q[1], gh + 1.55])}" if q != p else ''))
    for o in s.get('objects', []):
        if 'keys' in o and o['keys'] and 'pos' in o['keys'][0]: out.append(f"{o['name']}:{ndc(c, o['keys'][0]['pos'])}")
    print(s['id'], f"{s['start']:.2f}-{s['end']:.2f}", ' '.join(out))
print('shots', len(SHOTS), 'end', SHOTS[-1]['end'])
