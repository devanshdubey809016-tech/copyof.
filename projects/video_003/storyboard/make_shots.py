"""Generates storyboard/shots.json and shot_breakdown.md for video_003 "The 1904 Olympic Marathon" (timings from the VO analysis).
Run: python3 make_shots.py   (reads each environment's bake/scene_meta.json for DYNAMIC rest transforms)."""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(HERE)
ENVS = ('road', 'farm', 'stadium')
META = {e: json.load(open(os.path.join(P, 'environments', e, 'bake', 'scene_meta.json'))) for e in ENVS if os.path.exists(os.path.join(P, 'environments', e, 'bake', 'scene_meta.json'))}
REST = lambda env, n: META[env]['dynamic_rest_blender'][n]
VO = json.load(open(os.path.join(P, 'analysis', 'vo_analysis.json')))
def word_t(w, after=0.0):
    for x in VO['words']:
        if x['start'] >= after - 1e-6 and x['w'].strip('".,—!?').lower() == w.lower(): return x['start']
    raise KeyError(w)

def Rx(a): a = math.radians(a); return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
def Ry(a): a = math.radians(a); return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
def Rz(a): a = math.radians(a); return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
def eul(R):
    ry = math.asin(max(-1, min(1, -R[2, 0]))); rx = math.atan2(R[2, 1], R[2, 2]); rz = math.atan2(R[1, 0], R[0, 0]); return [math.degrees(rx), math.degrees(ry), math.degrees(rz)]
def key(t, pos, rot, scale=1.0, **kw): return dict(t=round(t, 4), pos=[round(float(v), 5) for v in pos], rot=[round(float(v), 4) for v in rot], scale=scale, **kw)
def hidden(env, n, t=0): r = REST(env, n); return key(t, [r['loc'][0], r['loc'][1], -20], r['rot_deg'], 0.001)
cam = lambda *ks, **kw: dict(keys=[dict(t=k[0], pos=list(k[1]), target=list(k[2]), fov=k[3]) for k in ks], **kw)
def sun_dir(rx, rz):   # direction toward the sun for a Blender SUN with rotation (rx, 0, rz)
    d = Rz(rz) @ Rx(rx) @ np.array([0, 0, -1.0]); return [round(float(-v), 4) for v in d]
SKY = {'road': dict(zenith=[0.40, 0.58, 0.84], horizon=[0.88, 0.87, 0.80], ground=[0.62, 0.56, 0.42], sun_dir=sun_dir(33, 22), glow=0.7, clouds=0.3, haze=1.1),
       'farm': dict(zenith=[0.42, 0.6, 0.85], horizon=[0.88, 0.86, 0.78], ground=[0.6, 0.55, 0.42], sun_dir=sun_dir(38, -28), glow=0.7, clouds=0.35, haze=1.1),
       'stadium': dict(zenith=[0.40, 0.57, 0.83], horizon=[0.90, 0.86, 0.76], ground=[0.5, 0.52, 0.38], sun_dir=sun_dir(55, -25), glow=0.8, clouds=0.45, haze=1.0)}
EXPO = {'road': 1.0, 'farm': 1.0, 'stadium': 1.0}
DUST = [0.66, 0.54, 0.40]

SH = []
def shot(id, start, end, env, words, camera, chars=(), objects=(), effects=(), grade=None, transition=None, note='', creatures=(), sun=None, caption=None):
    for ch in chars:
        for a in ch.get('actions', []):
            if abs(a.get('t1', 0) - (end - start)) < 1e-6: a['t1'] = 99
    g = dict(exposure=EXPO[env], vignette=0.28); g.update(grade or {})
    s = dict(id=id, start=round(start, 3), end=round(end, 3), env=env, state='default', narration=words, camera=dict(camera, far=400), characters=list(chars),
             objects=list(objects), effects=list(effects), grade=g, note=note, sky=SKY[env])
    if creatures: s['creatures'] = list(creatures)
    if sun: s['sun_shadow'] = dict(center=list(sun[0]), radius=sun[1])
    if transition: s['transition_in'] = transition
    s['caption'] = caption or dict(y=0.76)
    SH.append(s)

# ------------------------------------------------------------------ the car (road env): track -> body + wheel keys, rider paths
WR, AX, TY = 0.43, (1.08, -1.08), 0.66
SEAT = {'driver': (0.02, -0.31, 0.93), 'passenger': (0.02, 0.31, 0.93)}
FEET = {'driver': (0.48, -0.30, 0.67), 'passenger': (0.48, 0.30, 0.67)}
def car_track(ks):
    """ks: [(t, x, y, yaw, ease)] ease of the segment starting at that key: lin | in | out | io. Returns sampler t -> (x, y, yaw)."""
    E = {'lin': lambda u: u, 'in': lambda u: u * u, 'out': lambda u: 1 - (1 - u) ** 2, 'io': lambda u: u * u * (3 - 2 * u)}
    def at(t):
        if t <= ks[0][0]: return ks[0][1:4]
        if t >= ks[-1][0]: return ks[-1][1:4]
        for a, b in zip(ks, ks[1:]):
            if t <= b[0]:
                u = E[a[4] if len(a) > 4 else 'lin']((t - a[0]) / (b[0] - a[0])); return tuple(a[i] + (b[i] - a[i]) * u for i in (1, 2, 3))
    return at
def car_objects(at, t0, t1, idle=True, jolts=(), dt=1 / 15):
    ts = list(np.arange(t0 - 0.5, t1 + 0.5 + 1e-6, dt)); body, wheels = [], {n: [] for n in ('fl', 'fr', 'rl', 'rr')}; dist = 0.0; prev = None
    for t in ts:
        x, y, yaw = at(t)
        if prev is not None: dist += math.hypot(x - prev[0], y - prev[1]) * (1 if math.cos(math.radians(yaw)) * (x - prev[0]) + math.sin(math.radians(yaw)) * (y - prev[1]) >= 0 else -1)
        prev = (x, y)
        z = (0.006 * math.sin(t * 2 * math.pi * 9) if idle else 0.0) + sum(j[1] * math.exp(-(t - j[0]) / 0.18) * math.sin((t - j[0]) * 30) for j in jolts if t >= j[0])
        pitch = sum(j[1] * 25 * math.exp(-(t - j[0]) / 0.25) * math.sin((t - j[0]) * 18) for j in jolts if t >= j[0])
        body.append(key(t, [x, y, z], eul(Rz(yaw) @ Ry(pitch))))
        for n, ax, sy in (('fl', AX[0], -1), ('fr', AX[0], 1), ('rl', AX[1], -1), ('rr', AX[1], 1)):
            c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            wheels[n].append(key(t, [x + ax * c - sy * TY * s_, y + ax * s_ + sy * TY * c, WR], eul(Rz(yaw) @ Ry(math.degrees(dist / WR)))))
    return [dict(name='car_body', keys=body)] + [dict(name=f'car_wheel_{n}', keys=k) for n, k in wheels.items()]
def car_away(): return [dict(name=n, keys=[hidden('road', n)]) for n in ('car_body', 'car_wheel_fl', 'car_wheel_fr', 'car_wheel_rl', 'car_wheel_rr')]
def seat_world(at, t, who, dx=0.0):
    x, y, yaw = at(t); lx, ly, _ = SEAT[who]; lx += dx; c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); return [x + lx * c - ly * s_, y + lx * s_ + ly * c], yaw
def rider_path(at, t0, t1, who, dt=0.25):
    out = []
    for t in np.arange(t0, t1 + 1e-6, dt):
        p, yaw = seat_world(at, t, who); out.append(dict(t=round(float(t), 3), pos=[round(p[0], 4), round(p[1], 4)], yaw=round(yaw, 2)))
    return out
def ride(who):   # seated in the car (sit on the moving seat, feet on the floor)
    acts = [dict(type='sit', seat='obj:car_body@%g,%g,%g' % SEAT[who], feet='obj:car_body@%g,%g,%g' % FEET[who], t0=-1, t1=99, ease=0.01)]
    if who == 'driver': acts.append(dict(type='reach2', L='obj:car_body@0.33,-0.14,1.22', R='obj:car_body@0.33,-0.48,1.22', t0=-1, t1=99, ease=0.01, pose='grip'))
    return acts
road_props_away = [dict(name='vial', keys=[hidden('road', 'vial')]), dict(name='brandy', keys=[hidden('road', 'brandy')])] if 'road' in META else []
def run_path(p0, p1, t0, t1, n=2):
    return [dict(t=round(t0 + (t1 - t0) * i / (n - 1), 3), pos=[round(p0[0] + (p1[0] - p0[0]) * i / (n - 1), 3), round(p0[1] + (p1[1] - p0[1]) * i / (n - 1), 3)]) for i in range(n)]
def knees(p, yaw, h=0.56):   # hands-on-knees targets for a character standing at p facing yaw
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return [round(p[0] + 0.26 * c - 0.12 * s_, 3), round(p[1] + 0.26 * s_ + 0.12 * c, 3), h], [round(p[0] + 0.26 * c + 0.12 * s_, 3), round(p[1] + 0.26 * s_ - 0.12 * c, 3), h]

# ================================================================== S01 0.00-4.20 hook: a car overtakes an exhausted runner, Lorz waves
T0, T1 = 0.0, 4.20
at1 = car_track([(0.0, 21.6, 0.45, 180, 'lin'), (4.2, -12.0, 0.45, 180)])
RA = lambda t: [6.2 - 2.8 * t, -1.45]
shot('s01', T0, T1, 'road', 'Imagine running an Olympic marathon and watching someone win after getting a ride in a car.',
     cam((0, (RA(0)[0] - 3.7, -2.55, 0.95), (RA(0)[0], -0.9, 1.15), 40), (4.2, (RA(4.2)[0] - 3.3, -2.5, 0.95), (RA(4.2)[0] + 0.4, -0.7, 1.2), 44)),
     [dict(id='runner_a', preroll=True, path=[dict(t=-1, pos=RA(-1)), dict(t=4.2, pos=RA(4.2))], actions=[dict(type='look', target='char:lorz:head', t0=2.3, t1=3.9, ease=0.3)],
           expr=[dict(t=-1, face='determined'), dict(t=2.4, face='surprised'), dict(t=3.3, face='angry')], talk=[]),
      dict(id='lorz', path=rider_path(at1, -1, 4.4, 'passenger'), actions=ride('passenger') + [dict(type='gesture', kind='wave_big', hand='R', t0=2.0, t1=3.8, ease=0.25), dict(type='look', target='char:runner_a:head', t0=1.9, t1=3.9, ease=0.3)],
           expr=[dict(t=-1, face='happy'), dict(t=2.2, face='laugh')]),
      dict(id='driver', path=rider_path(at1, -1, 4.4, 'driver'), actions=ride('driver'), expr=[dict(t=-1, face='focused')])],
     car_objects(at1, 0, 4.2) + road_props_away,
     [dict(type='smoke', count=46, life=2.4, size=0.9, opacity=0.32, rise=0.5, wind=0.0, spreadXY=2.0, color=DUST, path=[dict(t=k, pos=list(at1(k)[:2]) + [0.25]) for k in np.arange(0, 4.3, 0.3).tolist()]),
      dict(type='dust', box=[-12, 8, -4, 2, 0.1, 2.4], count=180, strength=0.9, ambient=0.1)],
     sun=((RA(2.0)[0] - 1, -0.6, 0), 9), caption=dict(y=0.80), note='low tracking shot ahead of an exhausted runner; a 1904 touring car roars past, Lorz waves from the passenger seat')

# ================================================================== S02 4.20-7.20 stadium banner "1904"
STAND = lambda k: (6.9 + k, 0.5 + 0.5 * k + 0.445)
def seated(id, design, x, k, face='smile', acts=()):
    y, z = STAND(k)
    return dict(id=id, design=design, path=[dict(t=-1, pos=[x, y], yaw=-90)], actions=[dict(type='sit', seat=[x, y, z], feet=[x, y - 0.4, z - 0.445], t0=-1, t1=99, ease=0.01)] + list(acts), expr=[dict(t=-1, face=face)])
crowd_s02 = [seated('sp1', 'lady', -2.7, 1, acts=[dict(type='gesture', kind='wave', hand='R', t0=0.4, t1=3.0)]), seated('sp2', 'man', -3.6, 2, acts=[dict(type='gesture', kind='wave_big', hand='R', t0=0.2, t1=3.0)]),
             seated('sp3', 'lady2', 2.6, 1, acts=[dict(type='gesture', kind='clap', hand='both', t0=0.6, t1=3.0)]), seated('sp4', 'man2', 3.5, 2, acts=[dict(type='gesture', kind='wave', hand='R', t0=0.9, t1=3.0)]),
             seated('sp5', 'photographer', -0.9, 0, face='happy'), seated('sp6', 'official2', 0.8, 0, face='happy', acts=[dict(type='gesture', kind='clap', hand='both', t0=0.3, t1=3.0)])]
shot('s02', 4.20, 7.20, 'stadium', "That's exactly what happened in 1904.",
     cam((0, (-1.4, -1.4, 1.2), (-0.4, 8.0, 1.75), 46), (3.0, (-3.0, -11.5, 2.8), (0.0, 5.9, 3.7), 34)),
     crowd_s02, [dict(name='tape_l', keys=[key(0, REST('stadium', 'tape_l')['loc'], [0, 0, 0])])] if 'stadium' in META else [], [],
     sun=((0, 8.5, 1.5), 9), caption=dict(y=0.82), note='pull back and up from the cheering grandstand to the hanging banner OLYMPIC GAMES · ST. LOUIS · 1904')

# ================================================================== S03 7.20-10.45 the start: pistol, runners away, starter's face on "disaster"
T0, T1 = 7.20, 10.45; tg = word_t('Olympic', 7.0) - T0 + 0.02; td = word_t('disaster', 9) - T0
LANES = [('lorz', -1.95), ('hicks', -1.15), ('tau', -0.35), ('runner_a', 0.45), ('runner_b', 1.25), ('runner_c', 2.05)]
starters = []
for i, (cid, y) in enumerate(LANES):
    go = tg + 0.12 + 0.05 * (i % 3); v = 3.0 + 0.15 * ((i * 7) % 4)
    starters.append(dict(id=cid, path=[dict(t=-1, pos=[-14.45, y], yaw=0), dict(t=go, pos=[-14.45, y]), dict(t=go + 0.7, pos=[-14.45 + 0.9, y]), dict(t=T1 - T0, pos=[-14.45 + 0.9 + v * (T1 - T0 - go - 0.7), y])],
                         actions=[dict(type='bend', angle=22, t0=-1, t1=go + 0.25, ease=0.2)], expr=[dict(t=-1, face='determined')]))
shot('s03', T0, T1, 'stadium', 'The Olympic marathon in St. Louis was an absolute disaster.',
     cam((0, (-9.4, -4.9, 1.3), (-14.2, 0.9, 1.35), 46), (td - 0.35, (-9.6, -4.8, 1.32), (-14.1, 1.6, 1.45), 44), (T1 - T0, (-11.4, -1.6, 1.55), (-14.2, 3.9, 1.6), 30)),
     starters + [dict(id='official', path=[dict(t=-1, pos=[-14.2, 3.9], yaw=-115), dict(t=td - 0.1, pos=[-14.2, 3.9], yaw=-115), dict(t=td + 0.4, pos=[-14.2, 3.9], yaw=-145)],
                      actions=[dict(type='reach', hand='R', target=[-14.05, 3.55, 2.55], t0=-1, t1=tg + 0.9, ease=0.25, pose='grip'), dict(type='look', target=[-12.5, 0, 1.2], t0=-1, t1=td, ease=0.3),
                               dict(type='look', target='camera', t0=td, t1=99, ease=0.3), dict(type='gesture', kind='shrug', hand='both', t0=td + 0.2, t1=99, ease=0.35)],
                      props=[dict(type='rod', hand='R', length=0.2, radius=0.016, angle=70, color=[0.08, 0.08, 0.09], t0=-1, t1=tg + 1.0)],
                      expr=[dict(t=-1, face='focused'), dict(t=tg, face='surprised'), dict(t=td, face='awkward')])],
     [], [dict(type='smoke', at=[-14.05, 3.5, 2.75], burst=True, t0=tg, spread=0.15, count=16, life=1.6, size=0.35, opacity=0.5, rise=0.5, color=[0.9, 0.9, 0.88])],
     grade=dict(flash=[[tg, 0.08, 0.6]]), sun=((-12, 0.5, 0), 9), caption=dict(y=0.80), note='behind the start line: the starter fires, six runners set off; on "disaster" he turns to us with an awkward shrug')

# ================================================================== S04 10.45-13.95 extreme heat, dusty roads: high wide, a car's dust engulfs the runners
T0, T1 = 10.45, 13.95
at4 = car_track([(0.0, -26.0, -0.25, 0, 'lin'), (3.5, 2.0, -0.25, 0)])
pack = [('runner_b', (-9.0, 1.3), 2.3), ('runner_c', (-10.6, 0.7), 2.1), ('tau', (-7.2, 1.7), 2.4)]
tdust = word_t('dusty', 12) - T0
chars4 = [dict(id=c, preroll=True, path=[dict(t=-1, pos=[p[0] - v, p[1]]), dict(t=T1 - T0, pos=[p[0] + v * (T1 - T0), p[1]])], actions=[dict(type='look', target='char:driver:head', t0=tdust - 0.2, t1=99, ease=0.3)],
              expr=[dict(t=-1, face='worried'), dict(t=tdust + 0.2, face='afraid')]) for c, p, v in pack]
chars4 += [dict(id='driver', path=rider_path(at4, -1, T1 - T0 + 0.2, 'driver'), actions=ride('driver'), expr=[dict(t=-1, face='focused')])]
shot('s04', T0, T1, 'road', 'The race took place in extreme heat, on dusty roads,',
     cam((0, (-21.0, -6.2, 5.6), (-4.0, 0.9, 0.5), 44), (T1 - T0, (-17.5, -4.6, 3.0), (-2.5, 0.9, 0.9), 42)),
     chars4, car_objects(at4, 0, T1 - T0) + road_props_away,
     [dict(type='smoke', count=70, life=3.0, size=1.6, opacity=0.4, rise=0.7, spreadXY=2.5, color=DUST, path=[dict(t=k, pos=list(at4(k)[:2]) + [0.3]) for k in np.arange(0, 3.6, 0.25).tolist()]),
      dict(type='dust', box=[-16, 0, -4, 4, 0.1, 3.0], count=260, strength=1.0, ambient=0.12), dict(type='shaft', **{'from': [-2, -18, 30], 'to': [-6, 1, 0], 'r0': 2.0, 'r1': 7.0})],
     grade=dict(exposure=1.08, vignette=0.36), sun=((-7, 0.5, 0), 10), caption=dict(y=0.84), note='high wide crane down: blazing sun, three runners trudge; an official car blasts past and buries them in dust')

# ================================================================== S05 13.95-17.00 the only water station (farm)
T0, T1 = 13.95, 17.00; t_one = word_t('one', 14.5) - T0; t_wat = word_t('water', 14.8) - T0
CUP = REST('farm', 'cup_drink')['loc'] if 'farm' in META else [2.17, 3.3, 0.893]
RAa = [1.72, 2.68]
shot('s05', T0, T1, 'farm', 'and there was only one water station along the entire course.',
     cam((0, (6.2, -1.8, 1.6), (1.4, 3.3, 1.45), 50), (T1 - T0, (4.9, -1.2, 1.5), (1.9, 3.4, 1.4), 44)),
     [dict(id='runner_a', preroll=True, path=[dict(t=-1, pos=[-3.2, 1.3]), dict(t=0.55, pos=[0.7, 1.7]), dict(t=1.05, pos=RAa, stop=True), dict(t=1.25, pos=RAa, yaw=62), dict(t=1.75, pos=RAa, yaw=62), dict(t=2.2, pos=RAa, yaw=-12)],
           actions=[dict(type='reach', hand='R', target=f'obj:cup_drink:grip:runner_a', t0=1.15, t1=1.6, ease=0.2, pose='grip'),
                    dict(type='hold', hand='R', at=[0.05, 0.19, 0.2], t0=1.6, t1=99, ease=0.3), dict(type='tilt', angle=-12, t0=1.9, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='worried'), dict(t=1.0, face='relieved')]),
      dict(id='farmer', path=[dict(t=-1, pos=[2.7, 4.12], yaw=-122)], actions=[dict(type='point', hand='R', target=[2.85, 3.8, 3.2], t0=t_one - 0.35, t1=t_one + 1.3, ease=0.25),
           dict(type='look', target='camera', t0=-1, t1=t_one + 1.3, ease=0.3), dict(type='look', target='char:runner_a:head', t0=t_one + 1.3, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='smile'), dict(t=t_one, face='awkward')], talk=[[t_one - 0.2, t_one + 0.7]])],
     [dict(name='cup_drink', attach=[dict(t0=1.6, t1=99, char='runner_a', hand='R', snap=True, offset=[0, -0.03, 0.02], rot=[0, 0, 0])])],
     [dict(type='dust', box=[-3, 5, 0, 5, 0.1, 2.5], count=140, strength=0.8, ambient=0.08)],
     sun=((2.0, 2.8, 0), 6), caption=dict(y=0.20), note='push-in on the roadside WATER table; the farmer holds up ONE finger, a parched runner gulps from a tin cup')

# ================================================================== S06 17.00-20.00 collapsed / dropped out / struggling (road, the shade oak)
T0, T1 = 17.00, 20.00; t_drop = word_t('dropped', 17.5) - T0; t_str = word_t('struggled', 18.5) - T0
BPOS, BYAW = (3.35, -2.05), 115
kl, kr = knees(BPOS, BYAW)
shot('s06', T0, T1, 'road', 'Runners collapsed, dropped out, and struggled to keep going.',
     cam((0, (2.9, 3.4, 1.4), (4.1, -2.9, 0.75), 48), (T1 - T0, (2.5, 3.1, 1.4), (3.9, -2.8, 0.8), 48)),
     [dict(id='carvajal', path=[dict(t=-1, pos=[5.2, -3.7], yaw=95)], actions=[dict(type='sit', seat=[5.2, -3.98, 0.47], feet=[5.25, -3.4, 0.0], t0=-1, t1=99, ease=0.01),
           dict(type='tilt', angle=14, t0=-1, t1=99, ease=0.01), dict(type='bend', angle=18, t0=-1, t1=99, ease=0.01), dict(type='gesture', kind='chin', hand='R', t0=0.6, t1=2.2, ease=0.5)],
           expr=[dict(t=-1, face='sad')], blinks=[0.8, 2.1]),
      dict(id='runner_b', path=[dict(t=-1, pos=list(BPOS), yaw=BYAW), dict(t=t_drop + 0.5, pos=list(BPOS), yaw=BYAW), dict(t=t_drop + 0.9, pos=list(BPOS), yaw=-120), dict(t=T1 - T0, pos=[2.5, -3.7])],
           actions=[dict(type='reach2', L=kl, R=kr, t0=-1, t1=t_drop + 0.1, ease=0.3, pose='open'), dict(type='bend', angle=40, t0=-1, t1=t_drop + 0.15, ease=0.3), dict(type='crouch', amount=0.07, t0=-1, t1=t_drop + 0.15, ease=0.3), dict(type='gesture', kind='shrug', hand='both', t0=t_drop + 0.15, t1=t_drop + 0.9, ease=0.25),
                    dict(type='shake', t0=t_drop + 0.1, t1=t_drop + 0.8)],
           expr=[dict(t=-1, face='worried'), dict(t=t_drop, face='sad')]),
      dict(id='runner_c', path=[dict(t=-1, pos=[-0.6, -1.2]), dict(t=T1 - T0, pos=[3.6, -1.0])], actions=[dict(type='bend', angle=20, t0=-1, t1=99, ease=0.01), dict(type='tilt', angle=-8, t0=-1, t1=99)],
           expr=[dict(t=-1, face='worried'), dict(t=t_str, face='determined')])],
     car_away() + road_props_away, [dict(type='dust', box=[0, 9, -6, 2, 0.1, 2.5], count=160, strength=0.9, ambient=0.1)],
     sun=((4, -2.3, 0), 6), caption=dict(y=0.20), note='under the shade oak: Carvajal slumped on a boulder, a runner on his knees gives up and walks off, another staggers on')

# ================================================================== S07 20.00-23.50 a runner chased off course by dogs (farm)
T0, T1 = 20.00, 23.50; t_ch = word_t('chased', 20.5) - T0
tau_p = [dict(t=-1, pos=[-7.4, 0.55]), dict(t=1.5, pos=[1.1, 0.5]), dict(t=2.05, pos=[2.9, 0.1]), dict(t=2.55, pos=[4.3, -1.9]), dict(t=T1 - T0, pos=[5.25, -6.6])]
dogs = [dict(id='dog1', type='dog', height=0.6, coat=[0.45, 0.3, 0.17], path=[dict(t=0, pos=[0.2, 6.0], yaw=-90), dict(t=1.00, pos=[0.2, 6.0]), dict(t=1.55, pos=[0.15, 2.9]), dict(t=2.00, pos=[0.6, 0.8]), dict(t=2.55, pos=[2.4, -0.4]), dict(t=3.10, pos=[3.9, -2.4]), dict(t=T1 - T0, pos=[4.8, -5.6])], bark=[1.0, 1.7, 2.4, 3.0]),
        dict(id='dog2', type='dog', height=0.55, coat=[0.16, 0.15, 0.14], muzzle=[0.85, 0.82, 0.76], ears='flop', path=[dict(t=0, pos=[-0.6, 6.6], yaw=-80), dict(t=1.10, pos=[-0.6, 6.6]), dict(t=1.70, pos=[-0.5, 3.0]), dict(t=2.20, pos=[0.1, 1.1]), dict(t=2.75, pos=[1.7, -0.2]), dict(t=3.30, pos=[3.2, -2.3]), dict(t=T1 - T0, pos=[3.9, -4.2])], bark=[1.3, 2.1, 2.8], phase=0.3),
        dict(id='dog3', type='dog', height=0.5, coat=[0.72, 0.57, 0.34], ears='flop', path=[dict(t=0, pos=[7.6, 4.6], yaw=180), dict(t=0.85, pos=[7.6, 4.6]), dict(t=1.50, pos=[3.6, 2.6]), dict(t=1.95, pos=[1.6, 2.0]), dict(t=2.30, pos=[1.1, 0.2]), dict(t=2.85, pos=[2.6, -1.4]), dict(t=T1 - T0, pos=[3.8, -3.9])], bark=[0.9, 1.6, 2.3, 3.1], phase=0.6)]
shot('s07', T0, T1, 'farm', 'One runner was even chased off course by a pack of wild dogs.',
     cam((0, (9.2, -1.9, 1.45), (0.0, 1.2, 1.0), 46), (1.8, (8.9, -1.9, 1.5), (1.8, 0.4, 0.9), 44), (T1 - T0, (8.5, -1.6, 1.65), (4.8, -4.4, 0.9), 42)),
     [dict(id='tau', preroll=True, path=tau_p, actions=[dict(type='look', target='char:tau:pelvis', t0=-1, t1=0.01), dict(type='look', target=[0.3, 3.5, 0.5], t0=1.25, t1=2.0, ease=0.2)],
           expr=[dict(t=-1, face='determined'), dict(t=1.3, face='afraid')])],
     [], [dict(type='smoke', count=40, life=1.4, size=0.5, opacity=0.28, rise=0.3, spreadXY=1.5, color=DUST, t0=0.9, path=[dict(t=k, pos=[p[0], p[1], 0.1]) for k, p in ((0.9, (0.2, 4)), (1.5, (0.4, 1.5)), (2.1, (1.8, 0.0)), (2.7, (3.3, -2.0)), (3.5, (4.4, -4.8)))]),
          dict(type='dust', box=[-4, 9, -6, 6, 0.1, 2.5], count=160, strength=0.8, ambient=0.08)],
     creatures=dogs, sun=((2.5, 0, 0), 8), caption=dict(y=0.80), note='front view down the road: three farm dogs burst through the gate after the runner, who swerves off the course into the corn')

# ================================================================== S08 23.50-26.62 enter Fred Lorz (road, mile post)
T0, T1 = 23.50, 26.62; t_name = word_t('Fred', 25.5) - T0
LZ = lambda t: [-21.0 + 3.0 * t, -0.95]
shot('s08', T0, T1, 'road', 'But the biggest surprise came from an American runner named Fred Lorz.',
     cam((0, (LZ(0)[0] + 3.6, -3.4, 1.25), (LZ(0)[0], -0.9, 1.35), 40), (t_name - 0.2, (LZ(t_name)[0] + 2.4, -2.5, 1.45), (LZ(t_name)[0], -0.95, 1.5), 34), (T1 - T0, (LZ(T1 - T0)[0] + 1.6, -2.0, 1.55), (LZ(T1 - T0)[0] - 0.1, -0.95, 1.6), 30)),
     [dict(id='lorz', preroll=True, path=[dict(t=-1, pos=LZ(-1)), dict(t=T1 - T0, pos=LZ(T1 - T0))], actions=[dict(type='look', target='camera', t0=t_name - 0.1, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='determined'), dict(t=t_name, face='smile')])],
     car_away() + road_props_away, [dict(type='dust', box=[-24, -8, -4, 2, 0.1, 2.5], count=160, strength=0.9, ambient=0.1)],
     sun=((LZ(1.5)[0], -1, 0), 7), caption=dict(y=0.82), note='tracking alongside Lorz past the ST. LOUIS 9 MI. post; on his name he glances at us with a cheeky grin')

# ================================================================== S09 26.62-29.50 exhausted, the car pulls up, he climbs in
T0, T1 = 26.62, 29.50; t_ex = word_t('exhausted', 27) - T0; t_cl = word_t('climbed', 28) - T0
CX = -2.0; CY = 0.3
at9 = car_track([(0.0, -15.0, CY, 0, 'out'), (1.75, CX, CY, 0, 'lin'), (2.55, CX, CY, 0, 'in'), (T1 - T0 + 0.4, CX + 1.2, CY, 0)])
LP = [CX + 0.02, 1.62]
seat9, _ = seat_world(at9, t_cl + 0.75, 'passenger')
lorz9 = [dict(t=-1, pos=[CX - 6.8, 1.62]), dict(t=0.15, pos=[CX - 3.6, 1.62]), dict(t=0.75, pos=[CX - 0.9, 1.62]), dict(t=1.15, pos=LP, stop=True), dict(t=t_cl - 0.05, pos=LP, yaw=-80),
         dict(t=t_cl + 0.7, pos=seat9, yaw=0)] + [p for p in rider_path(at9, t_cl + 0.95, T1 - T0 + 0.3, 'passenger', dt=0.2)]
kl, kr = knees(LP, 0)
shot('s09', T0, T1, 'road', 'He got exhausted, climbed into a car,',
     cam((0, (CX + 3.6, 4.6, 1.55), (CX - 1.0, 1.2, 1.05), 42), (T1 - T0, (CX + 3.0, 4.2, 1.6), (CX, 0.8, 1.15), 38)),
     [dict(id='lorz', preroll=True, path=lorz9, actions=[dict(type='reach2', L=kl, R=kr, t0=t_ex - 0.05, t1=t_cl - 0.1, ease=0.3, pose='open'), dict(type='bend', angle=38, t0=t_ex - 0.05, t1=t_cl - 0.1, ease=0.3), dict(type='crouch', amount=0.07, t0=t_ex - 0.05, t1=t_cl - 0.1, ease=0.3),
           dict(type='look', target='char:driver:head', t0=t_cl - 0.5, t1=t_cl + 0.4, ease=0.25),
           dict(type='sit', seat='obj:car_body@%g,%g,%g' % SEAT['passenger'], feet='obj:car_body@%g,%g,%g' % FEET['passenger'], t0=t_cl + 0.05, t1=99, ease=0.6)],
           expr=[dict(t=-1, face='worried'), dict(t=t_ex, face='sad'), dict(t=t_cl - 0.4, face='smile'), dict(t=t_cl + 0.6, face='happy')], talk=[]),
      dict(id='driver', path=rider_path(at9, -1, T1 - T0 + 0.3, 'driver'), actions=ride('driver') + [dict(type='gesture', kind='wave', hand='L', t0=1.6, t1=t_cl + 0.3, ease=0.25), dict(type='look', target='char:lorz:head', t0=1.3, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='smile')], talk=[[1.7, 2.3]])],
     car_objects(at9, 0, T1 - T0) + road_props_away, [dict(type='smoke', count=36, life=2.0, size=0.9, opacity=0.3, rise=0.4, spreadXY=2.0, color=DUST, t1=1.8, path=[dict(t=k, pos=list(at9(k)[:2]) + [0.2]) for k in np.arange(0, 2.0, 0.25).tolist()]),
                                                     dict(type='dust', box=[-8, 4, -3, 5, 0.1, 2.5], count=150, strength=0.9, ambient=0.1)],
     sun=((CX, 1.0, 0), 6), caption=dict(y=0.82), note='Lorz slows to a stop, hands on knees; the car rolls up, the driver waves him in and he climbs aboard')

# ================================================================== S10 29.50-31.25 riding past another runner
T0, T1 = 29.50, 31.25
at10 = car_track([(0.0, 4.0, 0.25, 0, 'lin'), (T1 - T0 + 0.5, 4.0 + 7.4 * (T1 - T0 + 0.5), 0.25, 0)])
RC = lambda t: [9.0 + 2.0 * t, 1.75]
shot('s10', T0, T1, 'road', 'and rode most of the way back.',
     cam((0, (17.2, 4.0, 2.5), (7.0, 0.5, 1.0), 40), (T1 - T0, (17.0, 4.0, 2.45), (14.5, 0.4, 1.0), 46)),
     [dict(id='lorz', path=rider_path(at10, -1, T1 - T0 + 0.3, 'passenger', dt=0.15), actions=ride('passenger') + [dict(type='gesture', kind='wave', hand='L', t0=0.5, t1=1.6, ease=0.2), dict(type='look', target='char:runner_c:head', t0=0.4, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='laugh')]),
      dict(id='driver', path=rider_path(at10, -1, T1 - T0 + 0.3, 'driver', dt=0.15), actions=ride('driver'), expr=[dict(t=-1, face='happy')]),
      dict(id='runner_c', preroll=True, path=[dict(t=-1, pos=RC(-1)), dict(t=T1 - T0, pos=RC(T1 - T0))], actions=[dict(type='look', target='char:lorz:head', t0=0.4, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='worried'), dict(t=0.7, face='surprised')])],
     car_objects(at10, 0, T1 - T0) + road_props_away,
     [dict(type='smoke', count=46, life=2.2, size=1.0, opacity=0.33, rise=0.5, spreadXY=2.0, color=DUST, path=[dict(t=k, pos=list(at10(k)[:2]) + [0.25]) for k in np.arange(-0.6, 2.4, 0.2).tolist()]),
      dict(type='dust', box=[4, 20, -3, 4, 0.1, 2.5], count=150, strength=0.9, ambient=0.1)],
     sun=((12, 0.5, 0), 7), caption=dict(y=0.82), note='from the fence: the car speeds past a plodding runner; Lorz leans back laughing and gives him a little wave')

# ================================================================== S11 31.25-33.10 the car breaks down
T0, T1 = 31.25, 33.10; t_br = word_t('broke', 31.5) - T0
CX2 = 24.0
at11 = car_track([(0.0, CX2 - 6.0, 0.25, 0, 'lin'), (t_br - 0.1, CX2 - 2.2, 0.25, 0, 'out'), (t_br + 0.45, CX2, 0.25, 0, 'lin'), (T1 - T0 + 1, CX2, 0.25, 0)])
rad = [CX2 + 1.45, 0.25, 1.15]
shot('s11', T0, T1, 'road', 'When the car broke down,',
     cam((0, (CX2 + 4.6, -3.0, 1.0), (CX2 - 1.0, 0.4, 1.05), 40), (T1 - T0, (CX2 + 4.0, -2.6, 1.05), (CX2, 0.4, 1.1), 36), impulses=[dict(t=t_br + 0.42, amp=0.8, decay=0.2, freq=26)]),
     [dict(id='lorz', path=rider_path(at11, -1, T1 - T0 + 0.3, 'passenger', dt=0.15), actions=ride('passenger') + [dict(type='look', target=rad, t0=t_br + 0.2, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='happy'), dict(t=t_br + 0.25, face='surprised')]),
      dict(id='driver', path=rider_path(at11, -1, T1 - T0 + 0.3, 'driver', dt=0.15), actions=[ride('driver')[0], dict(type='reach2', L='obj:car_body@0.33,-0.14,1.22', R='obj:car_body@0.33,-0.48,1.22', t0=-1, t1=t_br + 0.6, ease=0.2, pose='grip'),
           dict(type='gesture', kind='arms_out', hand='both', t0=t_br + 0.65, t1=99, ease=0.3), dict(type='look', target=rad, t0=t_br + 0.1, t1=99, ease=0.25)],
           expr=[dict(t=-1, face='focused'), dict(t=t_br + 0.15, face='surprised'), dict(t=t_br + 0.8, face='angry')], talk=[[t_br + 0.8, t_br + 1.3]])],
     car_objects(at11, 0, T1 - T0, jolts=[(t_br + 0.42, 0.03)]) + road_props_away,
     [dict(type='smoke', at=rad, t0=t_br - 0.05, count=50, life=1.6, size=0.7, opacity=0.75, rise=1.6, wind=-0.3, color=[0.85, 0.86, 0.88], fadeIn=0.5),
      dict(type='smoke', at=[CX2 - 1.6, 0.25, 0.35], burst=True, t0=t_br - 0.15, spread=0.5, count=18, life=1.4, size=0.6, opacity=0.8, rise=0.5, color=[0.1, 0.1, 0.11]),
      dict(type='smoke', count=36, life=2.0, size=1.0, opacity=0.3, rise=0.4, spreadXY=2.0, color=DUST, t1=t_br + 0.4, path=[dict(t=k, pos=list(at11(k)[:2]) + [0.2]) for k in np.arange(-0.6, 1.4, 0.2).tolist()]),
      dict(type='dust', box=[CX2 - 8, CX2 + 6, -3, 3, 0.1, 2.5], count=140, strength=0.9, ambient=0.1)],
     sun=((CX2, 0.3, 0), 6), caption=dict(y=0.20), note='low front three-quarter: the engine coughs black smoke, steam bursts from the radiator, the car jolts to a stop; the driver throws up his arms')

# ================================================================== S12 33.10-34.70 he simply gets out and runs on
T0, T1 = 33.10, 34.70
at12 = car_track([(0, CX2, 0.25, 0), (5, CX2, 0.25, 0)])
seat12, _ = seat_world(at12, 0, 'passenger'); OUT = [CX2 + 0.02, 1.65]
shot('s12', T0, T1, 'road', 'he simply got out and ran',
     cam((0, (CX2 + 6.2, 4.1, 1.3), (CX2 + 0.8, 1.0, 1.1), 40), (T1 - T0, (CX2 + 6.4, 3.9, 1.3), (CX2 + 3.0, 1.4, 1.2), 42)),
     [dict(id='lorz', path=[dict(t=-1, pos=seat12, yaw=0), dict(t=0.05, pos=seat12, yaw=0), dict(t=0.6, pos=OUT, yaw=20), dict(t=0.75, pos=[OUT[0] + 0.3, OUT[1]]), dict(t=T1 - T0 + 0.3, pos=[OUT[0] + 0.3 + 3.2 * (T1 - T0 - 0.45), OUT[1] + 0.2])],
           actions=[dict(type='sit', seat='obj:car_body@%g,%g,%g' % SEAT['passenger'], feet='obj:car_body@%g,%g,%g' % FEET['passenger'], t0=-1, t1=0.45, ease=0.4),
                    dict(type='gesture', kind='wave', hand='R', t0=0.75, t1=1.35, ease=0.2), dict(type='look', target='char:driver:head', t0=0.6, t1=1.3, ease=0.25)],
           expr=[dict(t=-1, face='determined'), dict(t=0.6, face='smile')]),
      dict(id='driver', path=rider_path(at12, -1, 3, 'driver'), actions=[ride('driver')[0], dict(type='gesture', kind='cross', hand='both', t0=0.2, t1=99, ease=0.4), dict(type='look', target='char:lorz:head', t0=0.1, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='angry')])],
     car_objects(at12, 0, T1 - T0, idle=False) + road_props_away,
     [dict(type='smoke', at=rad, count=40, life=1.8, size=0.7, opacity=0.6, rise=1.6, wind=-0.3, color=[0.85, 0.86, 0.88]), dict(type='dust', box=[CX2 - 4, CX2 + 10, -3, 4, 0.1, 2.5], count=140, strength=0.9, ambient=0.1)],
     sun=((CX2 + 2, 1, 0), 6), caption=dict(y=0.82), note='Lorz hops down from the steaming car, waves a cheery goodbye to the fuming driver and jogs off')

# ================================================================== S13 34.70-36.05 into the stadium, toward the finish
T0, T1 = 34.70, 36.05
LS = lambda t: [-9.4 + 3.5 * t, 0.25]
def stands_crowd():   # seated spectators cheering in the lower tiers (finish-line shots)
    cs = [('st1', 'lady', -3.4, 0, 'wave_big', 'R'), ('st2', 'man', -2.1, 1, 'clap', 'both'), ('st3', 'man2', -0.7, 0, 'fist_pump', 'R'), ('st4', 'lady2', 0.9, 1, 'wave', 'R'), ('st5', 'photographer', 2.6, 0, 'clap', 'both'), ('st6', 'official2', 3.9, 1, 'wave_big', 'R'),
          ('st7', 'man', -4.6, 2, 'hand_up', 'R'), ('st8', 'lady2', -2.8, 3, 'clap', 'both'), ('st9', 'man2', -1.3, 2, 'wave_big', 'R'), ('st10', 'lady', 0.2, 3, 'wave', 'R'), ('st11', 'trainer', 1.8, 2, 'fist_pump', 'R'), ('st12', 'farmer', 3.2, 3, 'clap', 'both')]
    return [seated(i, d, x, k, face='laugh', acts=[dict(type='gesture', kind=g, hand=h, t0=0.07 * n, t1=99)]) for n, (i, d, x, k, g, h) in enumerate(cs)]
rail_crowd = [dict(id=f'rc{i}', design=d, path=[dict(t=-1, pos=[x, 5.75], yaw=-95 + (x - 2) * 2)], actions=[dict(type='gesture', kind=g, hand=h, t0=0.1 * i, t1=99)], expr=[dict(t=-1, face='happy')])
              for i, (d, x, g, h) in enumerate((('man', -2.6, 'wave_big', 'R'), ('lady', -1.6, 'clap', 'both'), ('man2', -0.6, 'fist_pump', 'R'), ('lady2', 0.4, 'clap', 'both'), ('official2', 1.5, 'wave', 'R')))]
shot('s13', T0, T1, 'stadium', 'the remaining distance to the finish line.',
     cam((0, (9.0, -1.9, 1.3), (-4.6, 0.9, 1.4), 26), (T1 - T0, (8.8, -1.8, 1.3), (-3.2, 0.9, 1.45), 24)),
     [dict(id='lorz', preroll=True, path=[dict(t=-1, pos=LS(-1)), dict(t=T1 - T0, pos=LS(T1 - T0))], expr=[dict(t=-1, face='happy')])] + rail_crowd + stands_crowd(),
     [dict(name='tape_l', keys=[key(0, REST('stadium', 'tape_l')['loc'], [0, 0, 0])]), dict(name='tape_r', keys=[key(0, REST('stadium', 'tape_r')['loc'], [0, 0, 0])])] if 'stadium' in META else [],
     [dict(type='dust', box=[-10, 8, -3, 5, 0.1, 2.5], count=120, strength=0.8, ambient=0.08)],
     sun=((-2, 1.5, 0), 9), caption=dict(y=0.82), note='long lens from beyond the finish posts: Lorz strides down the cinder straight as the crowd at the rail erupts')

# ================================================================== S14 36.05-38.15 he breaks the tape: everyone thinks he has won
T0, T1 = 36.05, 38.15; tb = 0.45; t_fl = word_t('thought', 36.5) - T0
def tape_keys(nm, sgn):
    r = REST('stadium', nm); ks = [key(0, r['loc'], [0, 0, 0]), key(tb, r['loc'], [0, 0, 0])]
    for k in range(1, 9):
        u = k / 8; t = tb + 0.9 * u; sw = (1 - (1 - u) ** 2) * 62 * (-sgn); dr = (u ** 1.5) * 72 * sgn
        ks.append(key(t, r['loc'], eul(Rz(sw) @ Rx(dr))))
    return ks
LF = lambda t: [-1.6 + 3.2 * t, 0.2] if t < 0.9 else None
crowd14 = [dict(id=f'rc{i}', design=d, path=[dict(t=-1, pos=[x, 5.75], yaw=-100 + (x - 2) * 3)], actions=[dict(type='gesture', kind=g, hand=h, t0=0.08 * i, t1=99)], expr=[dict(t=-1, face='laugh' if i % 2 else 'happy')])
           for i, (d, x, g, h) in enumerate((('man', -1.0, 'wave_big', 'R'), ('lady', 0.0, 'clap', 'both'), ('man2', 1.1, 'fist_pump', 'R'), ('lady2', 2.2, 'clap', 'both')))]
shot('s14', T0, T1, 'stadium', 'For a moment, everyone thought he had won.',
     cam((0, (4.8, -3.9, 0.85), (-0.4, 0.9, 1.6), 50), (T1 - T0, (4.4, -3.5, 0.85), (1.1, 1.0, 1.75), 46)),
     [dict(id='lorz', preroll=True, path=[dict(t=-1, pos=[-4.8, 0.2]), dict(t=0.55, pos=[0.15, 0.2]), dict(t=1.2, pos=[1.75, 0.15]), dict(t=1.55, pos=[2.1, 0.1], yaw=-25)],
           actions=[dict(type='hold', hand='L', at=[-0.22, 0.48, 0.1], t0=0.35, t1=99, ease=0.25), dict(type='hold', hand='R', at=[0.22, 0.48, 0.1], t0=0.35, t1=99, ease=0.25), dict(type='look', target='camera', t0=1.0, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='determined'), dict(t=0.45, face='laugh')]),
      dict(id='official', path=[dict(t=-1, pos=[2.55, 3.95], yaw=-115)], actions=[dict(type='gesture', kind='clap', hand='both', t0=0.6, t1=99, ease=0.2), dict(type='look', target='char:lorz:head', t0=-1, t1=99, ease=0.3)], expr=[dict(t=-1, face='happy')]),
      dict(id='photographer', path=[dict(t=-1, pos=[3.4, -3.9], yaw=150)], actions=[dict(type='hold', hand='L', at=[-0.04, 0.12, 0.2], t0=-1, t1=99), dict(type='hold', hand='R', at=[0.07, 0.1, 0.2], t0=-1, t1=99)],
           props=[dict(type='box', hand='L', color=[0.12, 0.1, 0.09])], expr=[dict(t=-1, face='focused')])] + crowd14 + stands_crowd(),
     [dict(name='tape_l', keys=tape_keys('tape_l', 1)), dict(name='tape_r', keys=tape_keys('tape_r', -1))] if 'stadium' in META else [],
     [dict(type='smoke', at=[3.25, -3.7, 1.55], burst=True, t0=t_fl + 0.04, spread=0.2, count=12, life=1.5, size=0.3, opacity=0.4, rise=0.6, color=[0.95, 0.95, 0.95]),
      dict(type='dust', box=[-5, 6, -4, 6, 0.1, 2.5], count=120, strength=0.8, ambient=0.08)],
     grade=dict(flash=[[t_fl, 0.14, 1.6]]), sun=((1.5, 0.5, 0), 7), caption=dict(y=0.17), note='low angle at the finish: Lorz bursts through the tape, arms up, the crowd and an official applaud; a press flash fires')

# ================================================================== S15 38.15-41.50 the truth comes out: disqualified
T0, T1 = 38.15, 41.50; t_dis = word_t('disqualified', 39.5) - T0; t_tru = word_t('truth', 39) - T0
LZ15 = [2.55, 0.2]
shot('s15', T0, T1, 'stadium', 'But the organisers discovered the truth and disqualified him.',
     cam((0, (2.4, -7.0, 1.6), (2.4, 1.4, 1.45), 42), (T1 - T0, (2.4, -6.0, 1.6), (2.45, 1.3, 1.5), 38)),
     [dict(id='lorz', path=[dict(t=-1, pos=LZ15, yaw=-85)], actions=[dict(type='hold', hand='L', at=[-0.22, 0.46, 0.1], t0=-1, t1=0.5, ease=0.3), dict(type='hold', hand='R', at=[0.22, 0.46, 0.1], t0=-1, t1=0.5, ease=0.3),
           dict(type='look', target='camera', t0=-1, t1=0.7, ease=0.3), dict(type='look', target='char:official2:head', t0=0.75, t1=t_dis + 0.2, ease=0.3), dict(type='look', target='camera', t0=t_dis + 0.3, t1=99, ease=0.3),
           dict(type='gesture', kind='shrug', hand='both', t0=t_dis + 0.45, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='laugh'), dict(t=0.8, face='surprised'), dict(t=t_tru, face='awkward'), dict(t=t_dis + 0.35, face='awkward')], talk=[[t_dis + 0.55, t_dis + 1.1]]),
      dict(id='official2', path=[dict(t=-1, pos=[1.65, 2.0], yaw=-50)], actions=[dict(type='point', hand='R', target='char:lorz:head', t0=0.4, t1=t_dis - 0.1, ease=0.25), dict(type='look', target='char:lorz:head', t0=-1, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='angry')], talk=[[0.5, 1.4]]),
      dict(id='driver', path=[dict(t=-1, pos=[0.95, 2.65], yaw=-40)], actions=[dict(type='gesture', kind='cross', hand='both', t0=-1, t1=99), dict(type='nod', t0=0.9, t1=1.7), dict(type='look', target='char:lorz:head', t0=-1, t1=99)],
           expr=[dict(t=-1, face='angry')]),
      dict(id='official', path=[dict(t=-1, pos=[3.55, 2.15], yaw=-120)], actions=[dict(type='look', target='char:official2:head', t0=-1, t1=t_tru, ease=0.3), dict(type='look', target='char:lorz:head', t0=t_tru, t1=99, ease=0.3),
           dict(type='point', hand='R', target=[9.0, -4.0, 1.4], t0=t_dis - 0.05, t1=99, ease=0.25), dict(type='shake', t0=t_dis + 0.1, t1=t_dis + 0.9)],
           expr=[dict(t=-1, face='thinking'), dict(t=t_tru, face='angry')], talk=[[t_dis - 0.1, t_dis + 0.6]])],
     [dict(name='tape_l', keys=[key(0, REST('stadium', 'tape_l')['loc'], eul(Rz(-62) @ Rx(72)))]), dict(name='tape_r', keys=[key(0, REST('stadium', 'tape_r')['loc'], eul(Rz(62) @ Rx(-72)))])] if 'stadium' in META else [],
     [dict(type='dust', box=[-2, 7, -3, 6, 0.1, 2.5], count=110, strength=0.8, ambient=0.08)],
     sun=((2.4, 1.2, 0), 5), caption=dict(y=0.84), note='Lorz still posing for the press; behind him an official jabs a finger, the car driver nods, the chief official points him off the field; Lorz turns back to us and shrugs')

# ================================================================== S16 41.50-42.70 "And the actual winner?" Hicks out of the dust
T0, T1 = 41.50, 42.70
HX = lambda t: [36.3 - 1.05 * t, 0.45]
shot('s16', T0, T1, 'road', 'And the actual winner?',
     cam((0, (31.4, -0.55, 0.85), (35.8, 0.45, 1.25), 34), (T1 - T0, (31.6, -0.5, 0.88), (35.0, 0.45, 1.3), 31)),
     [dict(id='hicks', preroll=True, path=[dict(t=-1, pos=HX(-1)), dict(t=T1 - T0, pos=HX(T1 - T0))], actions=[dict(type='bend', angle=14, t0=-1, t1=99), dict(type='tilt', angle=10, t0=-1, t1=99)],
           expr=[dict(t=-1, face='worried')])],
     car_away() + road_props_away,
     [dict(type='smoke', count=80, life=3.0, size=2.0, opacity=0.6, rise=0.6, spreadXY=3.5, color=DUST, at=[38.0, 0.4, 0.2]), dict(type='dust', box=[30, 40, -3, 3, 0.1, 2.5], count=220, strength=1.1, ambient=0.14)],
     transition=dict(type='fade_black', frames=6), grade=dict(exposure=1.05, vignette=0.38), sun=((35, 0.4, 0), 5), caption=dict(y=0.82), note='a lone, grey figure staggers toward us out of a wall of dust: Thomas Hicks')

# ================================================================== S17 42.70-47.55 strychnine and brandy to keep him moving
T0, T1 = 42.70, 47.55; t_st = word_t('strychnine', 43) - T0; t_br2 = word_t('brandy', 44) - T0; t_kp = word_t('keep', 45.5) - T0
HK = lambda t: [34.9 - 0.95 * t, 0.45]; TR = lambda t: [35.7 - 0.95 * t, -0.25]
th = t_br2 + 0.35
MID = [round((HK(th)[0] + TR(th)[0]) / 2, 3), round((HK(th)[1] + TR(th)[1]) / 2, 3), 1.22]
shot('s17', T0, T1, 'road', 'He had been given strychnine and brandy during the race just to keep him moving.',
     cam((0, (30.6, -3.3, 1.45), (34.3, 0.1, 1.4), 42), (t_st + 0.05, (TR(t_st + 0.05)[0] - 1.75, -1.4, 1.36), (TR(t_st + 0.05)[0] - 0.42, -0.4, 1.24), 22), (t_st + 0.5, (TR(t_st + 0.5)[0] - 1.75, -1.4, 1.36), (TR(t_st + 0.5)[0] - 0.42, -0.4, 1.24), 22), (t_br2 + 0.7, (29.8, -3.6, 1.45), (32.8, 0.15, 1.35), 44), (T1 - T0, (27.4, -3.6, 1.4), (30.5, 0.15, 1.3), 44)),
     [dict(id='hicks', preroll=True, path=[dict(t=-1, pos=HK(-1)), dict(t=T1 - T0, pos=HK(T1 - T0))],
           actions=[dict(type='bend', angle=12, t0=-1, t1=99), dict(type='look', target='obj:vial', t0=t_st - 0.3, t1=t_br2, ease=0.3), dict(type='reach', hand='L', target=MID, t0=th - 0.45, t1=th + 0.05, ease=0.25, pose='grip'),
                    dict(type='hold', hand='L', at=[-0.04, 0.3, 0.16], t0=th + 0.05, t1=th + 1.1, ease=0.3), dict(type='hold', hand='L', at=[-0.15, -0.2, 0.25], t0=th + 1.1, t1=99, ease=0.3),
                    dict(type='tilt', angle=-16, t0=th + 0.35, t1=th + 1.05, ease=0.25), dict(type='tilt', angle=14, t0=t_kp, t1=99, ease=0.4)],
           expr=[dict(t=-1, face='worried'), dict(t=th + 0.4, face='surprised'), dict(t=t_kp, face='awkward')]),
      dict(id='trainer', preroll=True, path=[dict(t=-1, pos=TR(-1)), dict(t=T1 - T0, pos=TR(T1 - T0))],
           actions=[dict(type='hold', hand='R', at=[0.14, -0.18, 0.3], t0=-1, t1=t_br2 - 0.2, ease=0.3), dict(type='hold', hand='L', at=[-0.12, 0.05, 0.42], t0=t_st - 0.45, t1=t_br2 - 0.05, ease=0.3), dict(type='hold', hand='L', at=[-0.1, -0.2, 0.22], t0=t_br2 - 0.05, t1=99, ease=0.3),
                    dict(type='reach', hand='R', target=MID, t0=t_br2 - 0.25, t1=th + 0.1, ease=0.25, pose='grip'), dict(type='look', target='obj:vial', t0=t_st - 0.4, t1=t_br2 - 0.2, ease=0.25),
                    dict(type='look', target='char:hicks:head', t0=t_br2 - 0.2, t1=99, ease=0.3), dict(type='gesture', kind='explain', hand='R', t0=t_kp - 0.1, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='focused'), dict(t=t_st - 0.4, face='smile'), dict(t=t_kp, face='determined')], talk=[[t_st - 0.3, t_st + 0.5], [t_kp, t_kp + 0.8]])],
     car_away() + [dict(name='vial', attach=[dict(t0=-1, t1=99, char='trainer', hand='L', snap=True, offset=[0, 0.035, 0.01], rot=[0, -50, 0])]),
                   dict(name='brandy', attach=[dict(t0=-1, t1=th, char='trainer', hand='R', snap=True, offset=[0, -0.06, 0.02], rot=[0, 0, 0]), dict(t0=th, t1=99, char='hicks', hand='L', snap=True, offset=[0, -0.06, 0.02], rot=[0, 0, 0])])],
     [dict(type='smoke', count=40, life=3.0, size=1.4, opacity=0.3, rise=0.4, spreadXY=3.0, color=DUST, at=[37.0, 0.3, 0.2]), dict(type='dust', box=[26, 38, -3, 3, 0.1, 2.5], count=200, strength=1.0, ambient=0.12)],
     transition=dict(type='cut'), grade=dict(exposure=1.02, vignette=0.34), sun=((32.5, 0.1, 0), 5), caption=dict(y=0.82),
     note='his trainer walks alongside: holds up a vial of STRYCHNINE to us, then hands over the BRANDY; Hicks drinks, dazed, and staggers on')

plan = dict(fps=30, width=720, height=1280, output=[1080, 1920], fade_in=0, fade_out=14, title='The 1904 Olympic Marathon', shots=SH)
json.dump(plan, open(os.path.join(HERE, 'shots.json'), 'w'), indent=1)
L = ['# video_003 shot breakdown', '', 'Generated by make_shots.py from the VO timing (analysis/vo_analysis.json). Coordinates are Blender metres of each environment.', '',
     '| shot | start–end (s) | env | narration | framing / action | camera | characters | caption y |', '|---|---|---|---|---|---|---|---|']
for s in SH:
    c = s['camera']['keys']; mv = 'static' if len(c) == 1 else ('push-in' if c[-1]['fov'] < c[0]['fov'] else 'move')
    L.append(f"| {s['id']} | {s['start']:.2f}–{s['end']:.2f} | {s['env']} | {s['narration']} | {s['note']} | fov {c[0]['fov']}→{c[-1]['fov']}, {mv} | {', '.join(ch['id'] for ch in s['characters']) + (' + ' + ', '.join(c['id'] for c in s.get('creatures', [])) if s.get('creatures') else '') or '—'} | {s['caption']['y']} |")
open(os.path.join(HERE, 'shot_breakdown.md'), 'w').write('\n'.join(L) + '\n')
gaps = [(a['id'], b['id']) for a, b in zip(SH, SH[1:]) if abs(a['end'] - b['start']) > 1e-6]
print(len(SH), 'shots', sum(round((s['end'] - s['start']) * 30) for s in SH), 'frames', 'gaps:', gaps)
