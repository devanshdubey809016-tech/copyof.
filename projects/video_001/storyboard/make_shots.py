"""Generates storyboard/shots.json and storyboard/shot_breakdown.md for video_001 (shot timings from analysis/timing_sheet.md).
Run: python3 make_shots.py   (needs each environment's bake/scene_meta.json for DYNAMIC rest transforms)."""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(HERE)
META = {e: json.load(open(os.path.join(P, 'environments', e, 'bake', 'scene_meta.json'))) for e in ('tower', 'panel', 'lobby1990')}
REST = lambda env, n: META[env]['dynamic_rest_blender'][n]

# ------------------------------------------------------------------ rotation helpers (Blender XYZ euler, degrees)
def Rx(a): a = math.radians(a); return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
def Ry(a): a = math.radians(a); return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
def Rz(a): a = math.radians(a); return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
def eul(R):
    ry = math.asin(max(-1, min(1, -R[2, 0]))); rx = math.atan2(R[2, 1], R[2, 2]); rz = math.atan2(R[1, 0], R[0, 0]); return [math.degrees(rx), math.degrees(ry), math.degrees(rz)]
def Rof(e): return Rz(e[2]) @ Ry(e[1]) @ Rx(e[0])
def axis_angle(ax, a):
    ax = np.array(ax, float) / np.linalg.norm(ax); a = math.radians(a); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
def key(t, pos, rot, scale=1.0): return dict(t=round(t, 4), pos=[round(float(v), 5) for v in pos], rot=[round(float(v), 4) for v in rot], scale=scale)
def rest_key(env, n, t, scale=None, dpos=(0, 0, 0), R=None):
    r = REST(env, n); rot = eul(R @ Rof(r['rot_deg'])) if R is not None else r['rot_deg']
    return key(t, np.array(r['loc']) + np.array(dpos), rot, r['scale'][0] if scale is None else scale)

def press_keys(env, btn, glow, times, normal, depth=0.004, hold=0.07):
    """button cap moves `depth` along -normal at each press; the ring flash shows while pressed (dummy switch still lights)."""
    kb, kg = [rest_key(env, btn, 0)], [rest_key(env, glow, 0, scale=0.001)]
    for tp in times:
        kb += [rest_key(env, btn, tp - 0.05), rest_key(env, btn, tp, dpos=-depth * np.array(normal)), rest_key(env, btn, tp + hold), rest_key(env, btn, tp + hold + 0.05)]
        kg += [rest_key(env, glow, tp - 0.01, scale=0.001), rest_key(env, glow, tp, scale=1.0), rest_key(env, glow, tp + hold + 0.2, scale=1.0), rest_key(env, glow, tp + hold + 0.22, scale=0.001)]
    return [dict(name=btn, keys=sorted(kb, key=lambda k: k['t'])), dict(name=glow, keys=sorted(kg, key=lambda k: k['t']))]

def doors(env, L, R, closed_dx, t_close=None, t_open=None, dur=0.5, start_closed=False, end=10):
    """centre-opening doors; rest = open. closed_dx = how far each leaf travels to close (L +x, R -x)."""
    out = []
    for n, sg in ((L, 1), (R, -1)):
        po = -sg * 0.03 if env == 'tower' else 0     # open position 3 cm deeper in the pocket
        ks = [rest_key(env, n, 0, dpos=(sg * closed_dx if start_closed else po, 0, 0))]
        if t_close is not None:
            ks += [dict(rest_key(env, n, t_close, dpos=(po, 0, 0)), ease='in'), rest_key(env, n, t_close + dur, dpos=(sg * closed_dx, 0, 0))]
        if t_open is not None:
            ks += [rest_key(env, n, t_open, dpos=(sg * closed_dx, 0, 0)), rest_key(env, n, t_open + dur)]
        out.append(dict(name=n, keys=ks))
    return out

def digits(env, pre, schedule):   # schedule: [(t, floor)]: floor display shows `floor` from t (others scaled to ~0)
    out = []
    for n in range(1, 13):
        st = lambda i: 1.0 if schedule[i][1] == n else 0.001
        ks = [rest_key(env, f'{pre}_digit_{n}', 0, scale=st(0))]
        for i in range(1, len(schedule)):
            t = schedule[i][0]; ks += [rest_key(env, f'{pre}_digit_{n}', t - 0.001, scale=st(i - 1)), rest_key(env, f'{pre}_digit_{n}', t, scale=st(i))]
        out.append(dict(name=f'{pre}_digit_{n}', keys=ks))
    return out

WC_REST = lambda env: Rof(REST(env, 'wheelchair')['rot_deg'])
def wc_pt(x, y, z, env='lobby1990'):   # point in the chair's design frame (+X forward, Z up) -> obj:wheelchair@ in its mesh-local frame
    v = WC_REST(env).T @ np.array([x, y, z]); return 'obj:wheelchair@' + ','.join(f'{c:.4f}' for c in v)

def wheelchair_keys(env, path):   # path: [(t, x, y, yaw_deg)] -> chair + spinning wheels, chair origin = seat centre at floor
    chair, wl, wr = [], [], []; dist = 0.0; prev = None
    ts = np.arange(path[0][0], path[-1][0] + 1e-6, 1 / 30)
    xs = np.interp(ts, [p[0] for p in path], [p[1] for p in path]); ys = np.interp(ts, [p[0] for p in path], [p[2] for p in path]); yaws = np.interp(ts, [p[0] for p in path], [p[3] for p in path])
    for t, x, y, yw in zip(ts, xs, ys, yaws):
        if prev is not None: dist += math.hypot(x - prev[0], y - prev[1])
        prev = (x, y); Rc = Rz(yw); chair.append(key(t, (x, y, 0), eul(Rc @ WC_REST(env))))   # keyed rotation = yaw x rest rotation
        for n, sy, lst in (('wc_wheel_L', 0.28, wl), ('wc_wheel_R', -0.28, wr)):
            off = Rc @ np.array([-0.1, sy, 0.3]); spin = math.degrees(dist / 0.3)
            lst.append(key(t, (x + off[0], y + off[1], 0.3), eul(Rc @ Ry(spin) @ Rx(90))))
    return [dict(name='wheelchair', keys=chair), dict(name='wc_wheel_L', keys=wl), dict(name='wc_wheel_R', keys=wr)]

yaw_to = lambda a, b: math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
cam = lambda *ks, **kw: dict(keys=[dict(t=k[0], pos=list(k[1]), target=list(k[2]), fov=k[3]) for k in ks], **kw)
dust_tower = dict(type='dust', box=[-2.0, 0.2, -6.0, 1.8, 0.2, 2.6], count=240, strength=0.9)
dust_90 = dict(type='dust', box=[-2.5, 2.5, -4.4, 1.7, 0.2, 2.7], count=320, strength=1.1, ambient=0.12)

# wild wall for cameras placed inside the cab's front wall
FRONT = ['cab_front', 'elev_wall', 'elev_cladding', 'doorA_*', 'jamb_-0.9*', 'head_-0.9', 'sill_-0.9', 'display_-0.9', 'lobby_digit_A', 'lobby_arrow_A',
         'cab_faceplate', 'cab_screw*', 'cab_ring*', 'cab_bezel*', 'cab_btn*', 'cab_glow*', 'cab_fire*', 'cab_key*', 'cab_display', 'cab_digit*', 'cab_arrow']
# ------------------------------------------------------------------ positions (Blender coordinates)
T_CLOSE = (-0.168, 0.205, 1.12)          # tower cab DOOR CLOSE cap face
T_KEY = (-0.12, 0.21, 0.97)              # tower fire key switch
COMM = (-0.06, 0.55); COMM_YAW = yaw_to(COMM, T_CLOSE)
M_CLOSE = (0.048, -0.025, 1.12)          # panel macro: DOOR CLOSE cap face
P90_CLOSE = (0.702, 0.205, 1.05)         # 1990 cab DOOR CLOSE
TOWER_N = (0, 1, 0); MACRO_N = (0, -1, 0); N90 = (0, 1, 0)
SH = []

def shot(id, start, end, env, words, camera, chars=(), objects=(), effects=(), grade=None, transition=None, note='', hide=None, lights_off=None):
    for ch in chars:     # actions that last to the cut must not ease out before it
        for a in ch.get('actions', []):
            if abs(a.get('t1', 0) - (end - start)) < 1e-6:
                a['t1'] = 99
    g = grade or dict(exposure={'tower': 0.62, 'panel': 0.9, 'lobby1990': 0.8}[env], vignette=0.3)
    s = dict(id=id, start=start, end=end, env=env, state='default', narration=words, camera=camera, characters=list(chars), objects=list(objects), effects=list(effects),
             grade=g); s['note'] = note
    if transition: s['transition_in'] = transition
    if hide: s['hide'] = hide
    if lights_off: s['lights_off'] = lights_off
    if env == 'tower' and not any(o['name'] == 'doorA_L' for o in s['objects']):   # open doors sit 3 cm deeper in the pocket (no edge z-fighting)
        s['objects'] += [dict(name=n, keys=[rest_key('tower', n, 0, dpos=(sg * 0.03, 0, 0))]) for n, sg in (('doorA_L', -1), ('doorA_R', 1))]
    SH.append(s)

# S01 0.00-2.36  smash the button (OTS in the cab)
pr = [0.62, 0.92, 1.2, 1.46, 1.72, 2.0, 2.22]
shot('s01', 0.0, 2.36, 'tower', 'Every time you smash that elevator "Door Close" button,',
     cam((0, (-1.82, 1.78, 1.72), (-0.45, 0.1, 1.2), 52), (2.36, (-1.6, 1.6, 1.66), (-0.38, 0.12, 1.18), 46)),
     [dict(id='commuter', path=[dict(t=0, pos=list(COMM), yaw=COMM_YAW)], actions=[dict(type='press', hand='R', target=list(T_CLOSE), t0=0.35, t1=2.36, times=pr, ease_in=0.25)],
           expr=[dict(t=0, face='impatient')])],
     press_keys('tower', 'cab_btn_close', 'cab_glow_close', pr, TOWER_N), [dust_tower], note='OTS from cab back-left: commuter jabbing the panel, open doors and lobby beyond')
# S02a 2.36-3.66 macro press
pr2 = [2.62 - 2.36, 3.20 - 2.36]
shot('s02a', 2.36, 3.66, 'panel', "you're pressing a", cam((0, (-0.12, -0.36, 1.21), (0.03, 0.0, 1.13), 34), (1.3, (-0.1, -0.32, 1.19), (0.035, 0.0, 1.125), 30)),
     [dict(id='commuter', path=[dict(t=0, pos=[0.32, -0.35], yaw=129)], actions=[dict(type='press', hand='R', target=list(M_CLOSE), t0=0.0, t1=1.3, times=pr2, ease_in=0.05)], expr=[dict(t=-1, face='impatient')])],
     press_keys('panel', 'mp_btn_close', 'mp_glow_close', pr2, MACRO_N) + [dict(name='dc_connector', keys=[rest_key('panel', 'dc_connector', 0, R=axis_angle((1, 0, 0), -118) @ axis_angle((0, 0, 1), 18))])],
     note='extreme close-up of DOOR CLOSE; fingertip presses twice')
# S02b 3.66-4.64 cutaway: the switch is not wired
dangle = lambda t, a=0: rest_key('panel', 'dc_connector', t, R=axis_angle((1, 0, 0), -118 + a) @ axis_angle((0, 0, 1), 18 + a * 0.6))
shot('s02b', 3.66, 4.64, 'panel', 'dummy switch—', cam((0, (0.26, 0.36, 1.26), (0.04, 0.03, 1.1), 40), (0.98, (0.22, 0.30, 1.22), (0.04, 0.03, 1.1), 36)),
     objects=[dict(name='dc_connector', keys=[dangle(0, 4), dangle(0.3, -3), dangle(0.6, 2), dangle(0.98, -1)])], effects=[dict(type='dust', box=[-0.3, 0.6, 0.05, 0.7, 0.8, 1.8], count=90, strength=0.8)],
     note='behind the faceplate: every switch wired except DOOR CLOSE, whose plug dangles with an N/C tag')
# S03 4.64-7.48 engineers designed it to lie (lobby)
pr3 = [0.3, 0.62, 0.95, 1.3, 1.62, 2.0, 2.35]
shot('s03', 4.64, 7.48, 'tower', "and the building's engineers designed it to lie to you on purpose.",
     cam((0, (-2.35, -3.0, 1.55), (-0.72, 0.65, 1.2), 46), (2.84, (-2.25, -2.85, 1.55), (-0.7, 0.6, 1.22), 43)),
     [dict(id='commuter', path=[dict(t=0, pos=list(COMM), yaw=COMM_YAW)], actions=[dict(type='press', hand='R', target=list(T_CLOSE), t0=0, t1=2.84, times=pr3)], expr=[dict(t=0, face='impatient')]),
      dict(id='engineer', path=[dict(t=0, pos=[-1.88, -1.26], yaw=52), dict(t=1.1, pos=[-1.88, -1.26], yaw=52), dict(t=1.7, pos=[-1.88, -1.26], yaw=-105)],
           actions=[dict(type='look', target=[-0.3, 0.5, 1.5], t0=0, t1=1.4), dict(type='look', target='camera', t0=1.35, t1=2.84), dict(type='gesture', kind='shush', hand='R', t0=1.55, t1=2.84),
                    dict(type='gesture', kind='hips', hand='L', t0=0.0, t1=2.84)],
           expr=[dict(t=0, face='smile'), dict(t=1.6, face='thinking')])],
     press_keys('tower', 'cab_btn_close', 'cab_glow_close', pr3, TOWER_N), [dust_tower], note='building engineer watches the jabbing commuter, turns to camera, shush')
# S04 7.48-11.08 1990 establishing
shot('s04', 7.48, 11.08, 'lobby1990', 'Back in 1990, federal accessibility laws forced elevators',
     cam((0, (-1.05, -0.85, 1.62), (-1.45, 0.0, 1.58), 32), (1.4, (-0.9, -1.0, 1.6), (-1.35, 0.0, 1.55), 34), (3.6, (0.75, -3.35, 1.55), (0.15, 0.0, 1.25), 46)),
     effects=[dust_90], transition=dict(type='fade_black', frames=10), grade=dict(exposure=0.8, vignette=0.4), note='calendar July 1990 → accessible elevator, doors open')
# S05 11.08-15.28 wheelchair + crutches roll / walk in
wc_path = [(0, 0.55, -2.65, 105), (1.7, 0.12, -1.15, 95), (3.3, 0.0, 0.22, 90), (3.8, 0.0, 0.32, 90), (4.2, 0.0, 0.32, 90)]
wc_char = lambda path, extra=(): dict(id='wheelchair_user', path=[dict(t=p[0], pos=[p[1], p[2]], yaw=p[3]) for p in path],
                                      actions=[dict(type='sit', seat=wc_pt(0, 0, 0.53), feet=wc_pt(0.4, 0, 0.11), t0=-1, t1=99, ease=0.01),
                                               dict(type='reach2', L=wc_pt(-0.06, 0.31, 0.61), R=wc_pt(-0.06, -0.31, 0.61), t0=-1, t1=99, ease=0.01, pose='grip')] + list(extra),
                                      expr=[dict(t=-1, face='smile')])
shot('s05', 11.08, 15.28, 'lobby1990', 'to stay open long enough for someone using a wheelchair or crutches to roll inside safely.',
     cam((0, (0.6, 1.62, 1.55), (0.0, -1.4, 0.95), 52), (4.2, (0.62, 1.62, 1.5), (-0.05, -0.6, 0.75), 56)),
     [wc_char(wc_path), dict(id='crutches_user', path=[dict(t=0, pos=[-1.35, -3.6]), dict(t=4.2, pos=[-0.55, -1.75])],
                             actions=[dict(type='hold', hand='L', at=[-0.2, -0.52, 0.22], t0=-1, t1=99), dict(type='hold', hand='R', at=[0.2, -0.52, 0.22], t0=-1, t1=99)],
                             props=[dict(type='crutch', hand='L'), dict(type='crutch', hand='R')], expr=[dict(t=-1, face='smile')])],
     wheelchair_keys('lobby1990', wc_path), [dust_90], grade=dict(exposure=0.8, vignette=0.4), note='from inside the cab: wheelchair rolls in, crutches user follows; doors stay open')
# S06 15.28-17.86 impatient 1990 commuter
pr6 = [0.5, 0.82, 1.12, 1.4, 1.7, 1.95, 2.25]
C90 = (0.74, 0.5)   # clear of the side handrail (QA: torso 2.5 cm into rail_side_1 at x 0.82)
shot('s06', 15.28, 17.86, 'lobby1990', 'If an impatient commuter could override that countdown,',
     cam((0, (-0.78, 1.6, 0.85), (0.55, 0.3, 1.35), 48), (2.58, (-0.7, 1.5, 0.9), (0.55, 0.3, 1.38), 44)),
     [dict(id='commuter_1990', path=[dict(t=0, pos=list(C90), yaw=yaw_to(C90, P90_CLOSE))], actions=[dict(type='press', hand='R', target=list(P90_CLOSE), t0=0.25, t1=2.58, times=pr6)],
           expr=[dict(t=0, face='impatient'), dict(t=1.6, face='angry')]),
      wc_char([(0, -0.55, 0.8, 60)])],
     press_keys('lobby1990', 'p90_btn_close', 'p90_glow_close', pr6, N90) + wheelchair_keys('lobby1990', [(0, -0.55, 0.8, 60), (2.58, -0.55, 0.8, 60)]), [dust_90],
     grade=dict(exposure=0.8, vignette=0.4), note='low angle in the brass cab: the 1990 commuter mashes DOOR CLOSE')
# S07 17.86-21.54 doors slam on the crutches user
shot('s07', 17.86, 21.54, 'lobby1990', 'those heavy steel doors would slam shut on people who couldn\'t move fast.',
     cam((0, (1.7, -2.0, 1.38), (-0.25, -0.1, 1.12), 50), (3.68, (1.6, -1.9, 1.36), (-0.25, -0.15, 1.1), 46), impulses=[dict(t=1.62, amp=1.4, decay=0.22)]),
     [dict(id='crutches_user', path=[dict(t=0, pos=[-0.75, -1.85]), dict(t=1.5, pos=[-0.2, -0.62], stop=True), dict(t=1.62, pos=[-0.2, -0.62], face=80), dict(t=2.1, pos=[-0.28, -0.85], face=80), dict(t=3.68, pos=[-0.28, -0.85], yaw=80)],
           actions=[dict(type='hold', hand='L', at=[-0.2, -0.52, 0.22], t0=-1, t1=99), dict(type='hold', hand='R', at=[0.2, -0.52, 0.22], t0=-1, t1=99), dict(type='look', target=[0, 0.1, 1.5], t0=0, t1=3.68)],
           props=[dict(type='crutch', hand='L'), dict(type='crutch', hand='R')], expr=[dict(t=0, face='smile'), dict(t=1.62, face='afraid'), dict(t=2.4, face='sad')]),
      dict(id='commuter_1990', path=[dict(t=0, pos=list(C90), yaw=yaw_to(C90, P90_CLOSE))], actions=[dict(type='press', hand='R', target=list(P90_CLOSE), t0=0, t1=1.4, times=[0.3, 0.7, 1.1])], expr=[dict(t=-1, face='angry')])],
     doors('lobby1990', 'door90_L', 'door90_R', 0.505, t_close=1.3, dur=0.3) + press_keys('lobby1990', 'p90_btn_close', 'p90_glow_close', [0.3, 0.7, 1.1], N90), [dust_90],
     grade=dict(exposure=0.8, vignette=0.4), note='lobby side: brass doors slam in front of the crutches user')
# S08 21.54-24.06 the panel (no redesign)
shot('s08', 21.54, 24.06, 'panel', 'Instead of redesigning the entire control panel,', cam((0, (0.3, -0.58, 0.95), (0.0, 0.0, 1.0), 33), (2.52, (0.22, -0.55, 1.6), (0.0, 0.0, 1.45), 35)),
     objects=[dict(name='dc_connector', keys=[rest_key('panel', 'dc_connector', 0)]), dict(name='mp_glow_close', keys=[rest_key('panel', 'mp_glow_close', 0, scale=0.001)])], transition=dict(type='fade_black', frames=8), note='slow crane up the faceplate')
# S09 24.06-26.62 unplugging the wiring
tech = (0.3, 0.38)
plug_local = '-0.025,-0.026,0.09'
sw = [rest_key('panel', 'dc_connector', 0), rest_key('panel', 'dc_connector', 0.78), rest_key('panel', 'dc_connector', 0.92, dpos=(0, 0.018, 0)),
      rest_key('panel', 'dc_connector', 1.35, R=axis_angle((1, 0, 0), -100) @ axis_angle((0, 0, 1), 14)), rest_key('panel', 'dc_connector', 1.7, R=axis_angle((1, 0, 0), -126) @ axis_angle((0, 0, 1), 20)),
      rest_key('panel', 'dc_connector', 2.1, R=axis_angle((1, 0, 0), -114) @ axis_angle((0, 0, 1), 16)), rest_key('panel', 'dc_connector', 2.56, R=axis_angle((1, 0, 0), -119) @ axis_angle((0, 0, 1), 18))]
shot('s09', 24.06, 26.62, 'panel', "manufacturers simply unplugged the button's standard wiring.", cam((0, (-0.16, 0.56, 1.36), (0.06, 0.05, 1.1), 44), (2.56, (-0.12, 0.5, 1.32), (0.06, 0.05, 1.1), 40)),
     [dict(id='engineer', path=[dict(t=0, pos=list(tech), yaw=-112)], actions=[dict(type='reach', hand='R', target=f'obj:dc_connector@{plug_local}', t0=0.15, t1=1.45, ease_in=0.45, ease_out=0.3, pose='grip'),
                                                                               dict(type='look', target=[0.05, 0.05, 1.12], t0=0, t1=2.56)], expr=[dict(t=-1, face='focused'), dict(t=1.5, face='smile')])],
     [dict(name='dc_connector', keys=sw)], [dict(type='sparks', at=[0.048, 0.052, 1.12], t0=0.9, count=16, speed=0.7, life=0.3, color=[1.0, 0.75, 0.4], strength=8), dict(type='dust', box=[-0.3, 0.6, 0.05, 0.7, 0.8, 1.8], count=90, strength=0.8)],
     note='in the cavity: a gloved hand pulls the DOOR CLOSE plug free; small spark')
# S10 26.62-28.46 today: pressing does nothing
pr10 = [0.35, 0.8, 1.3]
shot('s10', 26.62, 28.46, 'tower', 'Today, that switch only works when', cam((0, (-0.62, 0.8, 1.38), (-0.12, 0.2, 1.12), 34), (1.84, (-0.58, 0.74, 1.36), (-0.12, 0.2, 1.12), 31)),
     [dict(id='commuter', path=[dict(t=0, pos=list(COMM), yaw=COMM_YAW)], actions=[dict(type='press', hand='R', target=list(T_CLOSE), t0=0.1, t1=1.84, times=pr10)], expr=[dict(t=0, face='worried')])],
     press_keys('tower', 'cab_btn_close', 'cab_glow_close', pr10, TOWER_N), transition=dict(type='fade_black', frames=8), note='3/4 close on panel: presses, doors do not move')
# S11 28.46-31.64 firefighter override key
ff_end = (-0.47, 0.60)   # 0.48 m from the key switch: reaches it with a held half-crouch, head clear of the panel
shot('s11', 28.46, 31.64, 'tower', 'a firefighter jams an emergency override key into the panel.', cam((0, (0.06, 1.78, 1.7), (-0.32, 0.3, 1.1), 62), (3.18, (0.04, 1.72, 1.66), (-0.28, 0.3, 1.06), 58)),
     [dict(id='firefighter', preroll=True, path=[dict(t=-1.0, pos=[-1.181, -2.046]), dict(t=0, pos=[-0.890, -0.964]), dict(t=1.45, pos=list(ff_end), yaw=yaw_to(ff_end, T_KEY), turn_in=0.6), dict(t=3.18, pos=list(ff_end), yaw=yaw_to(ff_end, T_KEY))],   # turn spread over 0.5 s (was a 126° snap)
           actions=[dict(type='reach', hand='L', target=[T_KEY[0], T_KEY[1] + 0.045, T_KEY[2]], t0=1.05, t1=2.4, ease_in=0.35, ease_out=0.3, pose='grip'),
                    dict(type='crouch', amount=0.10, t0=0.95, t1=99, ease=0.45), dict(type='bend', angle=6, t0=0.95, t1=99, ease=0.45),   # held to the cut: no stand-up pop
                    dict(type='press', hand='L', target=list(T_CLOSE), t0=2.15, t1=99, ease=0.3, times=[2.55]),
                    dict(type='look', target=[T_KEY[0], T_KEY[1], 1.3], t0=0.9, t1=99, ease=0.4)],   # eyes on the panel without pitching the helmet brim at the camera
           props=[dict(type='key', hand='L', t0=0, t1=1.6)], expr=[dict(t=0, face='determined')])],
     [dict(name='cab_fire_key', keys=[rest_key('tower', 'cab_fire_key', 0, scale=0.001), rest_key('tower', 'cab_fire_key', 1.59, scale=0.001), rest_key('tower', 'cab_fire_key', 1.6, scale=1.0),
                                      rest_key('tower', 'cab_fire_key', 1.85, scale=1.0), rest_key('tower', 'cab_fire_key', 2.1, scale=1.0, R=axis_angle((0, 1, 0), 90))])]
     + press_keys('tower', 'cab_btn_close', 'cab_glow_close', [2.55], TOWER_N) + doors('tower', 'doorA_L', 'doorA_R', 0.555, t_close=2.62, dur=0.45), [dust_tower],
     note='firefighter enters, inserts and turns the key, presses DOOR CLOSE: doors close at once')
# S12 31.64-34.24 behavioral studies (researcher)
riders = lambda extra_a=(), ex=None, cpos=(-0.95, 1.22): [dict(id='rider_a', path=[dict(t=0, pos=[-0.35, 0.62], yaw=-92)], actions=list(extra_a), expr=ex['a'] if ex else [dict(t=-1, face='worried')]),
                                     dict(id='rider_b', path=[dict(t=0, pos=[-1.65, 1.2], yaw=-60)], expr=ex['b'] if ex else [dict(t=-1, face='afraid')]),
                                     dict(id='commuter', path=[dict(t=0, pos=list(cpos), yaw=-80)], expr=ex['c'] if ex else [dict(t=-1, face='worried')])]
shut = doors('tower', 'doorA_L', 'doorA_R', 0.555, start_closed=True)
shot('s12', 31.64, 34.24, 'tower', 'They kept the button right there on the wall because behavioral studies proved',
     cam((0, (0.03, 1.74, 1.66), (-1.3, 0.55, 1.25), 56), (2.6, (0.0, 1.68, 1.62), (-1.2, 0.6, 1.28), 52)),
     [dict(id='researcher', path=[dict(t=0, pos=[-1.65, 0.5], yaw=30)], actions=[dict(type='gesture', kind='write', hand='both', t0=-1, t1=99), dict(type='look', target=list(T_CLOSE), t0=0, t1=1.4),
                                                                            dict(type='look', target='char:rider_a:head', t0=1.4, t1=2.6), dict(type='nod', t0=2.0, t1=2.5)],
           props=[dict(type='paper', hand='L')], expr=[dict(t=-1, face='focused')])] + riders()[:2],
     shut + digits('tower', 'cab', [(0, 5)]), lights_off=['sun', 'lobby_key'], note='doors shut; researcher with clipboard observes the riders and the panel')
# S13 34.24-38.34 anxious riders calmed by the fake button
shot('s13', 34.24, 38.34, 'tower', 'that giving trapped, anxious riders a fake control calms them down.',
     cam((0, (-0.2, -0.35, 1.76), (-1.15, 1.4, 1.3), 54), (4.1, (-0.22, -0.3, 1.74), (-1.15, 1.38, 1.32), 50), near=0.55),
     riders([dict(type='press', hand='L', target=list(T_CLOSE), t0=1.9, t1=3.1, times=[2.35], ease_in=0.4), dict(type='look', target=list(T_CLOSE), t0=1.7, t1=3.0)],
            ex=dict(a=[dict(t=-1, face='worried'), dict(t=2.8, face='relieved'), dict(t=3.5, face='smile')], b=[dict(t=-1, face='afraid'), dict(t=3.0, face='smile')],
                    c=[dict(t=-1, face='worried'), dict(t=3.1, face='relieved')])),
     shut + press_keys('tower', 'cab_btn_close', 'cab_glow_close', [2.35], TOWER_N) + digits('tower', 'cab', [(0, 5)]), hide=FRONT, lights_off=['sun', 'lobby_key'], note='trapped riders, worried; one presses the fake button; everyone relaxes')
# S14a 38.34-40.56 relief close-up
shot('s14a', 38.34, 40.56, 'tower', 'Your brain gets a tiny hit of relief', cam((0, (-0.42, -0.32, 1.32), (-0.08, 0.56, 1.5), 46), (2.22, (-0.38, -0.25, 1.33), (-0.08, 0.56, 1.52), 40), near=0.5),
     [dict(id='commuter', path=[dict(t=0, pos=list(COMM), yaw=COMM_YAW)], actions=[dict(type='press', hand='R', target=list(T_CLOSE), t0=0.1, t1=1.2, times=[0.45], ease_in=0.2, ease_out=0.5), dict(type='look', target=[-0.5, 0.3, 2.3], t0=0.7, t1=2.22, ease=0.6, look=True)], blink=False,
           expr=[dict(t=0, face='impatient'), dict(t=0.55, face='relieved')])],
     press_keys('tower', 'cab_btn_close', 'cab_glow_close', [0.45], TOWER_N, hold=1.6), hide=FRONT, lights_off=['sun', 'lobby_key'], note='face close-up: one press, eyes close in relief')
# S14b 40.56-42.06 the click
shot('s14b', 40.56, 42.06, 'panel', 'just from feeling the click under your thumb.', cam((0, (-0.06, -0.27, 1.17), (0.04, 0.0, 1.12), 30), (1.5, (-0.05, -0.24, 1.16), (0.042, 0.0, 1.12), 27)),
     [dict(id='commuter', path=[dict(t=0, pos=[0.32, -0.35], yaw=129)], actions=[dict(type='press', hand='R', target=list(M_CLOSE), t0=0.0, t1=1.5, times=[0.24], width=0.35, ease_in=0.05)], expr=[dict(t=-1, face='relieved')])],
     press_keys('panel', 'mp_btn_close', 'mp_glow_close', [0.24], MACRO_N, hold=0.6) + [dict(name='dc_connector', keys=[rest_key('panel', 'dc_connector', 0)])], note='macro: the click, ring glows')
# S15 42.06-45.10 chatty coworker sprinting down the hall
run = [dict(t=0, pos=[-0.9, -13.4], yaw=90), dict(t=0.55, pos=[-0.9, -13.4], yaw=90), dict(t=1.05, pos=[-0.9, -12.5]), dict(t=3.04, pos=[-0.9, -5.4]), dict(t=3.8, pos=[-0.9, -2.7])]
shot('s15', 42.06, 45.10, 'tower', 'So the next time you see your chatty coworker sprinting down the hall,',
     cam((0, (-0.62, 1.5, 1.52), (-0.95, -8.0, 1.15), 38), (3.04, (-0.62, 1.42, 1.5), (-0.92, -7.0, 1.2), 34)),
     [dict(id='coworker', path=run, actions=[dict(type='gesture', kind='wave_big', hand='R', t0=0.3, t1=3.04)], talk=[[0.6, 3.04]], expr=[dict(t=-1, face='happy')]),
      dict(id='commuter', path=[dict(t=0, pos=list(COMM), yaw=-112)], actions=[dict(type='look', target='char:coworker:head', t0=0.4, t1=3.04)], expr=[dict(t=0, face='neutral'), dict(t=1.4, face='afraid')])],
     effects=[dust_tower], note='from inside the cab: coworker appears at the far window end and sprints toward us, waving and talking')
# S16 45.10-47.24 mash as hard as you want
pr16 = [round(0.12 + 0.17 * i, 3) for i in range(11)]
shot('s16', 45.10, 47.24, 'tower', "mash that button as hard as you want—you're still going to get stuck",
     cam((0, (-0.55, 1.15, 1.6), (-0.1, 0.3, 1.2), 52), (0.5, (-0.55, 1.15, 1.6), (-0.1, 0.3, 1.2), 52), (0.95, (-0.55, 1.15, 1.6), (-0.9, -0.6, 1.25), 54), (1.5, (-0.55, 1.15, 1.6), (-1.1, -0.1, 1.3), 56), (2.14, (-0.55, 1.15, 1.6), (-1.25, 0.2, 1.3), 56), ease='linear'),
     [dict(id='commuter', path=[dict(t=0, pos=list(COMM), yaw=COMM_YAW)], actions=[dict(type='press', hand='R', target=list(T_CLOSE), t0=0.0, t1=2.14, times=pr16, width=0.05, retract=0.09)], expr=[dict(t=-1, face='afraid'), dict(t=1.5, face='sad')]),
      dict(id='coworker', path=[dict(t=-1.2, pos=[-0.9, -8.5]), dict(t=0, pos=[-0.9, -4.2]), dict(t=0.9, pos=[-0.9, -1.0]), dict(t=1.55, pos=[-1.25, 0.5], stop=True), dict(t=2.14, pos=[-1.25, 0.5], yaw=-10)],
           actions=[dict(type='gesture', kind='wave_big', hand='R', t0=0, t1=1.2)], talk=[[0, 2.14]], expr=[dict(t=-1, face='laugh')])],
     press_keys('tower', 'cab_btn_close', 'cab_glow_close', pr16, TOWER_N) + doors('tower', 'doorA_L', 'doorA_R', 0.555, t_close=1.75, dur=0.6), [dust_tower],
     note='frantic mashing; the doors wait for the coworker, then close')
# S17a 47.24-48.48 small talk (faces)
pairA = lambda extraC=(), extraW=(): [dict(id='coworker', path=[dict(t=0, pos=[-1.5, 1.45], yaw=-35)], actions=[dict(type='gesture', kind='explain', hand='both', t0=-1, t1=99), dict(type='look', target='char:commuter:head', t0=-1, t1=99)] + list(extraW),
                                           talk=[[0, 1.3], [1.45, 3.3]], expr=[dict(t=-1, face='happy')]),
                                      dict(id='commuter', path=[dict(t=0, pos=[-0.6, 1.05], yaw=-110)], actions=[dict(type='look', target='char:coworker:head', t0=0.3, t1=1.0), dict(type='look', target=[-0.14, 0.18, 1.66], t0=1.0, t1=99)] + list(extraC),
                                           expr=[dict(t=-1, face='awkward')])]
flr = [(0, 1)] + [(0.25 + 0.27 * i, i + 2) for i in range(11)]
shot('s17a', 47.24, 48.48, 'tower', 'making small talk', cam((0, (-0.25, -0.4, 1.62), (-0.98, 1.3, 1.38), 46), (1.24, (-0.25, -0.36, 1.62), (-0.98, 1.3, 1.4), 43), near=0.62),
     pairA(), shut + digits('tower', 'cab', flr), hide=FRONT, lights_off=['sun', 'lobby_key'], note='doors closed; coworker chatters, commuter forces a smile')
flr_b = [(0, 5)] + [(0.05 + 0.13 * i, i + 6) for i in range(7)]   # reaches 12 on "anyway"
shot('s17b', 48.48, 50.5, 'tower', 'for twelve floors anyway.', cam((0, (-0.42, 0.78, 1.62), (-0.14, 0.19, 1.64), 34), (2.02, (-0.38, 0.7, 1.64), (-0.14, 0.19, 1.65), 26)),
     pairA(), shut + digits('tower', 'cab', flr_b), lights_off=['sun', 'lobby_key'], note='the floor display climbs to 12 while the chatter continues off-screen')

plan = dict(fps=30, width=720, height=1280, output=[1080, 1920], fade_in=0, fade_out=12, title='The Door Close Button Lies', shots=SH)
json.dump(plan, open(os.path.join(HERE, 'shots.json'), 'w'), indent=1)
L = ['# video_001 shot breakdown', '', 'Generated by make_shots.py from the VO timing sheet. Coordinates are Blender metres of each environment.', '',
     '| shot | start–end (s) | env | narration | framing / action | camera | characters | transition |', '|---|---|---|---|---|---|---|---|']
for s in SH:
    c = s['camera']['keys']; mv = 'static' if len(c) == 1 else ('push-in' if c[-1]['fov'] < c[0]['fov'] else 'move')
    L.append(f"| {s['id']} | {s['start']:.2f}–{s['end']:.2f} | {s['env']} | {s['narration']} | {s['note']} | fov {c[0]['fov']}→{c[-1]['fov']}, {mv} | {', '.join(ch['id'] for ch in s['characters']) or '—'} | {s.get('transition_in', {}).get('type', 'cut')} |")
open(os.path.join(HERE, 'shot_breakdown.md'), 'w').write('\n'.join(L) + '\n')
print(len(SH), 'shots', sum(round((s['end'] - s['start']) * 30) for s in SH), 'frames')
