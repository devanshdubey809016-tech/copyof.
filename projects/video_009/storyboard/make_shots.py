"""video_009 shot generator -> storyboard/shots.json + shot_breakdown.md (timings: analysis/vo_analysis.json word starts).
Environments: hangar (default), airfield (overcast / sunset), sky (default). Aircraft keys: body matrix x hub offset x prop spin,
converted to Blender XYZ eulers (R = Rz Ry Rx, the engine's object-key convention). Run: python3 make_shots.py"""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(HERE); REPO = os.path.abspath(os.path.join(P, '../..'))
sys.path.insert(0, REPO + '/production_engine/utilities'); import ocean as O
FPS = 30
VO = json.load(open(os.path.join(P, 'analysis', 'vo_analysis.json')))
ENVJ = lambda e, f: json.load(open(os.path.join(P, 'environments', e, f)))
HM = ENVJ('hangar', 'bomber_meta.json'); AM = ENVJ('airfield', 'airfield_meta.json'); SM = ENVJ('sky', 'sky_meta.json')
_MC = {}
def REST(e):
    if e not in _MC: _MC[e] = json.load(open(os.path.join(P, 'environments', e, 'bake', 'scene_meta.json')))['dynamic_rest_blender']
    return _MC[e]


def W_(w, after=0.0):
    for x in VO['words']:
        if x['start'] >= after - 1e-6 and x['w'].strip('".,—!?:').lower().startswith(w.lower()): return x['start']
    raise KeyError(w)


# ------------------------------------------------------------------ math / keys
def Rx(a): a = math.radians(a); return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
def Ry(a): a = math.radians(a); return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
def Rz(a): a = math.radians(a); return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
def eul(R):
    b = -math.asin(max(-1, min(1, R[2, 0]))); a = math.atan2(R[2, 1], R[2, 2]); c = math.atan2(R[1, 0], R[0, 0])
    return [math.degrees(a), math.degrees(b), math.degrees(c)]
def key(t, pos, R, scale=1.0): return dict(t=round(t, 4), pos=[round(float(v), 4) for v in pos], rot=[round(v, 3) for v in eul(R)], scale=scale)
def att(heading, pitch=0.0, bank=0.0): return Rz(heading) @ Ry(-pitch) @ Rx(bank)      # nose +X; pitch nose-up +; bank right (starboard) wing down +
def R3(v): return [round(float(x), 3) for x in v]


def aircraft(name, hubs, fn, dur, spin=31.0):
    """fn(t) -> (pos, R). Keys every frame for body + 4 props (props spin `spin` deg/frame about their axis)."""
    ks, kp = [], [[] for _ in hubs]
    for f in range(int(round(dur * FPS)) + 1):
        t = f / FPS; p, R = fn(t); p = np.asarray(p, float)
        ks.append(key(t, p, R))
        for i, h in enumerate(hubs):
            kp[i].append(key(t, p + R @ np.asarray(h), R @ Rx(spin * f + 40 * i)))
    return [dict(name=name, keys=ks)] + [dict(name=f'{name}_prop{i}', keys=k) for i, k in enumerate(kp)]


def follow(fn, local, t0, t1, dt=1 / 30):
    """world path [[t, x, y, z]] of an aircraft-local point (for trails)."""
    out = []; t = t0
    while t <= t1 + 1e-6:
        p, R = fn(t); w = np.asarray(p) + R @ np.asarray(local); out.append([round(t, 3)] + R3(w)); t += dt
    return out


def hide_obj(name): return dict(name=name, keys=[dict(t=0, pos=[0, 0, -800], rot=[0, 0, 0], scale=0.001)])


def cam(*ks, ease='inOut', **kw):
    return dict(keys=[dict(t=round(k[0], 3), pos=R3(k[1]), target=R3(k[2]), fov=k[3]) for k in ks], ease=ease, **kw)


SH = []
EXPO = {'hangar': 0.85, 'airfield': 1.0, 'sky': 1.0}
def shot(id, start, end, env, words, camera, chars=(), objects=(), effects=(), grade=None, transition=None, state='default', hide=None, lights_off=None,
         caption=0.78, sfx=(), light_keys=None, ground_boxes=None, note=''):
    for c in chars:
        for a in c.get('actions', []):
            if abs(a.get('t1', 0) - (end - start)) < 1e-6: a['t1'] = 99
    g = dict(exposure=EXPO[env], vignette=0.28, characterAmbient3d=0.3); g.update(grade or {})
    if env == 'hangar': effects = [OVERCAST_SKY] + list(effects)
    s = dict(id=id, start=round(start, 3), end=round(end, 3), env=env, state=state, narration=words, camera=camera, characters=list(chars), objects=list(objects),
             effects=list(effects), grade=g, sfx=list(sfx), caption=dict(y=caption), note=note)
    if transition: s['transition_in'] = transition
    if hide: s['hide'] = hide
    if lights_off: s['lights_off'] = lights_off
    if light_keys: s['light_keys'] = light_keys
    if ground_boxes: s['ground_boxes'] = ground_boxes
    dur = end - start; LONG = ('weld', 'drone', 'wind', 'laugh', 'chalk', 'cheer')
    for e in s['sfx']:      # long effects end with their shot (no spill into the next one)
        if e['kind'] in LONG and 'params' not in e: e['params'] = dict(d=round(max(0.4, dur - e['f'] / FPS + (0.25 if e['kind'] == 'drone' else 0.05)), 2))
    SH.append(s); return s


def ch(id, path, design=None, **kw):
    d = dict(id=id, design=design or id, path=path, **kw); d.setdefault('blink', True); return d


# ------------------------------------------------------------------ looks
OVERCAST_SKY = dict(type='sky', zenith=[0.30, 0.34, 0.40], horizon=[0.68, 0.70, 0.72], cloud=[0.74, 0.75, 0.77], cloud_dark=[0.42, 0.44, 0.47], cover=0.8, speed=0.01)
SUNSET_SKY = dict(type='sky', zenith=[0.10, 0.16, 0.32], horizon=[0.98, 0.58, 0.32], cloud=[1.0, 0.62, 0.42], cloud_dark=[0.30, 0.20, 0.26], cover=0.45, speed=0.01,
                  sun=dict(dir=195, elev=10, color=[9.0, 4.8, 2.2], size=0.045))
DAY_SKY = dict(type='sky', zenith=[0.16, 0.30, 0.56], horizon=[0.72, 0.78, 0.84], cloud=[1.0, 0.98, 0.96], cloud_dark=[0.55, 0.58, 0.64], cover=0.45, speed=0.02,
               sun=dict(dir=60, elev=55, color=[7.0, 6.4, 5.6], size=0.03))
OCEAN = dict(deep=[0.010, 0.035, 0.055], scatter=[0.02, 0.07, 0.08], foam=[0.85, 0.88, 0.9], foam_amount=0.25, env_intensity=0.6, rough=0.12)
W_SWELL = O.preset('swell', scale=0.8, seed_dir=20)
SKY_FOG = dict(color=[0.66, 0.73, 0.80], density=0.00035)

# ------------------------------------------------------------------ hangar data
WELD_W = np.array(HM['weld_w']); WELD_WN = np.array(HM['weld_w_n']); STAND = HM['stand_w']; WELD_E = np.array(HM['weld_e'])
PLATES_W = [p['name'] for p in HM['plates_w']]; PLATES_E = HM['plates_e']
ENG_SI = np.array(HM['eng_front'][2])          # starboard inboard cowl front (world)
def hangar_objs(wing_plates=True, eng_plates=0, circles=None, plate_w0_from=None, plate_e0_from=None, prop_turn=None):
    """armour plates + board overlay: wing plates shown / hidden; eng_plates = how many engine plates; circles = time the chalk circles appear."""
    rest = REST('hangar'); out = []
    def k(n, t, s): r = rest[n]; return dict(t=t, pos=r['loc'], rot=r['rot_deg'], scale=s)
    for n in PLATES_W:
        if n == 'plate_w0' and plate_w0_from is not None: out.append(dict(name=n, keys=[k(n, 0, 0.001), k(n, plate_w0_from - 0.001, 0.001), k(n, plate_w0_from, 1.0)]))
        else: out.append(dict(name=n, keys=[k(n, 0, 1.0 if wing_plates else 0.001)]))
    for i, n in enumerate(PLATES_E):
        if i == 0 and plate_e0_from is not None: out.append(dict(name=n, keys=[k(n, 0, 0.001), k(n, plate_e0_from - 0.001, 0.001), k(n, plate_e0_from, 1.0)]))
        else: out.append(dict(name=n, keys=[k(n, 0, 1.0 if i < eng_plates else 0.001)]))
    if prop_turn:      # {prop index: extra degrees about its shaft} (keep a blade out of a face)
        for i, deg in prop_turn.items():
            r = rest[f'bomber_prop{i}']; e = r['rot_deg']; Rr = Rz(e[2]) @ Ry(e[1]) @ Rx(e[0]) @ Rx(deg)
            out.append(dict(name=f'bomber_prop{i}', keys=[dict(t=0, pos=r['loc'], rot=[round(v, 3) for v in eul(Rr)], scale=1.0)]))
    n = 'board_circles'
    out.append(dict(name=n, keys=[k(n, 0, 0.001)] + ([k(n, circles - 0.001, 0.001), k(n, circles, 1.0)] if circles is not None else [])))
    return out


def weld_fx(at, t0, t1, normal=(0, 0, -1), seed=3):
    """welding: spark bursts every 0.1 s + white-blue arc glow + smoke wisp rising."""
    fx = []; t = t0; k = 0
    while t < t1:
        fx.append(dict(type='sparks', at=R3(at), t0=round(t, 3), spread=0.1, count=22, speed=2.2, life=0.6, color=[1.0, 0.68, 0.3], strength=8, seed=seed + k))
        t += 0.1; k += 1
    fx.append(dict(type='trail', path=[[0] + R3(at)], t0=t0, t1=t1, rate=12, life=1.8, size=0.14, grow=3.0, jitter=0.03, vel=[0, 0, 0.3], spread=0.06,
                   color=[0.70, 0.70, 0.70], color_end=[0.55, 0.55, 0.58], opacity=0.2, seed=seed + 50))
    fx.append(dict(type='trail', path=[[0] + R3(np.asarray(at) - np.asarray(normal) * 0.02)], t0=t0, t1=t1, rate=60, life=0.07, size=0.09, grow=0.4, jitter=0.012, spread=0.0,
                   color=[1.0, 0.97, 0.9], color_end=[0.75, 0.88, 1.0], opacity=0.95, additive=True, strength=3.0, seed=seed + 60))
    return fx


def flicker(name, t0, t1, amp=0.6, freq=13, k=0.3): return dict(name=name, keys=[[0, 0], [t0 - 0.02, 0], [t0, k], [t1, k], [t1 + 0.02, 0]], flicker=dict(amp=amp, freq=freq))
HL = ['weld_arc_w', 'weld_arc_e']          # realtime lights: off unless a shot keys them
ARC_OFF = [dict(name=n, keys=[[0, 0]]) for n in HL]

# ------------------------------------------------------------------ s01 airfield (overcast): a shot-up survivor taxis in; engineers watch
A0 = W_('riddled') - 0.06
def taxi_fn(t):
    s = 5.2 * t; heading = -90 - 14 * min(1.0, max(0.0, (t - 1.0) / 3.0)) ** 2
    x = 7.0 - 1.6 * min(1.0, max(0.0, (t - 1.0) / 3.0)) ** 2; y = 66.0 - s
    pr = math.radians(9.0); zb = 0.55 * math.sin(pr) + (-2.05 - 0.62) * math.cos(pr)
    return np.array([x, y, -zb + 0.015 * math.sin(t * 7.0)]), att(heading, 9.0, 0.5 * math.sin(t * 2.3))
smoke_pt = (-1.2, 8.3 + 0.9, 0.3)        # torn port wing behind the outboard nacelle: thin smoke
shot('s01', 0.0, A0, 'airfield', 'During World War II, military engineers looked at bombers returning from combat',
     cam((0, (13.6, 5.0, 1.3), (5.0, 32.0, 3.0), 44), (A0, (13.4, 4.6, 1.35), (5.2, 30.0, 3.0), 42), shake=0.12),
     chars=[ch('chief', [dict(t=0, pos=[12.9, 10.0], yaw=112)], actions=[dict(type='look', target='obj:taxi', t0=0, t1=99)], props=[dict(type='paper', hand='L', t0=-1, t1=99)],
               expr=[dict(t=0, face='focused')]),
            ch('mechanic', [dict(t=0, pos=[11.0, 9.5], yaw=100)], actions=[dict(type='look', target='obj:taxi', t0=0, t1=99), dict(type='gesture', kind='hips', hand='both', t0=0.2, t1=99)],
               expr=[dict(t=0, face='worried')])],
     objects=aircraft('taxi', AM['extra']['taxi']['hubs'], taxi_fn, A0, spin=29) + [hide_obj(n) for n in ('air0', 'air1', 'air2')] + [hide_obj(f'{n}_prop{i}') for n in ('air0', 'air1', 'air2') for i in range(4)],
     effects=[OVERCAST_SKY, dict(type='trail', path=follow(taxi_fn, smoke_pt, 0, A0, 0.1), t0=0, t1=A0, rate=24, life=3.2, size=0.45, grow=4.5, jitter=0.12, vel=[0.6, 0.3, 0.55],
                                       spread=0.25, color=[0.16, 0.16, 0.16], color_end=[0.42, 0.42, 0.43], opacity=0.5)],
     state='overcast', caption=0.2, sfx=[dict(f=0, kind='wind', gain_db=-18), dict(f=2, kind='drone', gain_db=-12), dict(f=40, kind='squeak', gain_db=-24)],
     note='a shot-up bomber taxis in toward the camera; chief (clipboard) and mechanic watch from the hardstand')

# ------------------------------------------------------------------ s02 hangar: wing + tail riddled with holes (high dolly along the starboard wing)
B0 = A0; B1 = W_('ordered') - 0.08
shot('s02', B0, B1, 'hangar', 'riddled with bullet holes in the wings and tail',
     cam((0, (-20.0, -1.0, 6.2), (-9.0, 6.5, 2.7), 44), (B1 - B0, (-18.6, 0.6, 5.7), (-7.0, 8.0, 2.6), 42)),
     chars=[ch('chief', [dict(t=0, pos=[-17.6, 1.2], yaw=60)], actions=[dict(type='point', hand='R', target=R3(WELD_W + [0.4, -0.1, 0]), t0=0.2, t1=99), dict(type='look', target=R3(WELD_W), t0=0, t1=99)],
               props=[dict(type='paper', hand='L', t0=-1, t1=99)], expr=[dict(t=0, face='worried')])],
     objects=hangar_objs(wing_plates=False), light_keys=ARC_OFF, caption=0.8, sfx=[dict(f=0, kind='creak', gain_db=-22)],
     note='high dolly over the starboard wing: holes on the wing top, stabiliser and fin beyond; chief points up from the wing tip')

# ------------------------------------------------------------------ s03 hangar: chief orders armour; mechanic carries a steel plate in
C0 = B1; C1 = W_('welded') - 0.1
shot('s03', C0, C1, 'hangar', 'and ordered heavy steel armor',
     cam((0, (-15.6, -2.9, 1.5), (-12.75, 0.0, 2.0), 42), (C1 - C0, (-15.4, -2.6, 1.55), (-12.75, 0.1, 2.1), 40)),
     chars=[ch('chief', [dict(t=0, pos=[-12.9, -0.4], yaw=125)], actions=[dict(type='point', hand='R', target=R3(WELD_W), t0=0.15, t1=99), dict(type='look', target='camera', t0=0, t1=0.5), dict(type='look', target=R3(WELD_W), t0=0.5, t1=99)],
               props=[dict(type='paper', hand='L', t0=-1, t1=99)], expr=[dict(t=0, face='determined')], talk=[[0.1, 1.2]]),
            ch('mechanic', [dict(t=-0.6, pos=[-11.2, 2.6]), dict(t=1.4, pos=[-13.2, 2.4], yaw=160)], preroll=True, props=[dict(type='box', hand='R', t0=-1, t1=99, w=0.9, h=0.5, color=[0.25, 0.26, 0.27])],
               expr=[dict(t=0, face='focused')])],
     objects=hangar_objs(wing_plates=False), light_keys=ARC_OFF, caption=0.82, sfx=[dict(f=6, kind='footstep', gain_db=-18), dict(f=22, kind='footstep', gain_db=-18)],
     note='low medium: the engineering officer points up at the holes and orders the armour; a mechanic carries a steel plate past')

# ------------------------------------------------------------------ s04 hangar: welder welds the plate over the holes (low angle, sparks)
D0 = C1; D1 = W_('A', after=9.9) + 0.0
DECK = STAND['h'] + 0.025; SX, SY = STAND['xy']
TIP = WELD_W + np.array([-0.32, 0.0, -0.035])
shot('s04', D0, D1, 'hangar', 'welded straight over those exact spots.',
     cam((0, (-12.7, -0.9, 1.6), (-15.0, 2.3, 2.75), 42), (D1 - D0, (-12.95, -0.6, 1.75), (-15.0, 2.35, 2.8), 39)),
     chars=[ch('welder', [dict(t=0, pos=[SX - 0.05, SY - 0.1], yaw=8)], actions=[dict(type='reach', hand='R', target=R3(TIP + [-0.12, -0.05, -0.16]), t0=-1, t1=99, pose='grip'),
                                                                        dict(type='reach', hand='L', target=R3(WELD_W + [0.0, -0.34, -0.03]), t0=-1, t1=99, pose='open'),
                                                                        dict(type='look', target=R3(TIP), t0=-1, t1=99)],
               props=[dict(type='torch', hand='R', t0=-1, t1=99, arc=[0.12, 99])], expr=[dict(t=0, face='focused')], blink=False)],
     objects=hangar_objs(wing_plates=True), effects=weld_fx(TIP, 0.12, D1 - D0, WELD_WN, seed=5),
     light_keys=[flicker('weld_arc_w', 0.12, 99, k=0.08), dict(name='weld_arc_e', keys=[[0, 0]])], ground_boxes=[[SX - 0.72, SX + 0.72, SY - 0.52, SY + 0.52, DECK]],
     grade=dict(exposure=0.8), caption=0.18, sfx=[dict(f=3, kind='weld', gain_db=-9)],
     note='low angle under the starboard wing: the welder on a stand runs a bead along the new plate; sparks shower, arc light flickers')

# ------------------------------------------------------------------ s05 hangar: the mathematician walks in from the bright apron
E0 = D1; E1 = W_('and', after=13.1) - 0.04
shot('s05', E0, E1, 'hangar', 'A quiet mathematician walked into the hangar, looked at the planes,',
     cam((0, (1.6, -5.6, 1.25), (-0.6, -18.0, 4.6), 50), (E1 - E0, (1.4, -6.1, 1.3), (-0.8, -17.0, 4.3), 47)),
     chars=[ch('mathematician', [dict(t=-0.8, pos=[-0.2, -19.2]), dict(t=2.0, pos=[-1.5, -15.2], yaw=105, stop=True)], preroll=True,
               actions=[dict(type='look', target=[0.0, -9.5, 4.3], t0=1.6, t1=2.6, ease_in=0.4), dict(type='look', target=R3(ENG_SI), t0=2.5, t1=99, ease_in=0.4)],
               props=[dict(type='book', hand='L', t0=-1, t1=99, color=[0.12, 0.12, 0.14])], expr=[dict(t=0, face='neutral'), dict(t=1.9, face='thinking')])],
     objects=hangar_objs(wing_plates=True), light_keys=ARC_OFF, caption=0.36, sfx=[dict(f=4, kind='footstep', gain_db=-16), dict(f=22, kind='footstep', gain_db=-17), dict(f=40, kind='footstep', gain_db=-18), dict(f=57, kind='footstep', gain_db=-19)],
     note='from beside the nose gear: the quiet mathematician (suit, notebook) walks in through the open doors, stops, looks up at the bomber')

# ------------------------------------------------------------------ s06 hangar: "rip all the armour off the wings" (he points at the wing plates)
F0 = E1; F1 = W_('weld', after=15.0) - 0.06
MPOS = [-11.6, 1.2]
shot('s06', F0, F1, 'hangar', 'and told them to rip all the armor off the wings',
     cam((0, (-9.0, -3.0, 1.6), (-11.8, 1.4, 2.4), 42), (F1 - F0, (-9.2, -2.7, 1.65), (-11.9, 1.5, 2.5), 40)),
     chars=[ch('mathematician', [dict(t=0, pos=MPOS, yaw=-40)], actions=[dict(type='point', hand='L', target=REST('hangar')['plate_w3']['loc'], t0=0.2, t1=99),
                                                                        dict(type='look', target=REST('hangar')['plate_w3']['loc'], t0=0, t1=1.0), dict(type='look', target='char:chief:head', t0=1.0, t1=99)],
               expr=[dict(t=0, face='focused')], talk=[[0.15, 1.9]], props=[dict(type='book', hand='R', t0=-1, t1=99, color=[0.12, 0.12, 0.14])]),
            ch('chief', [dict(t=0, pos=[-9.6, 0.4], yaw=160)], actions=[dict(type='look', target='char:mathematician:head', t0=0, t1=99), dict(type='gesture', kind='cross', hand='both', t0=0.4, t1=99)],
               props=[dict(type='paper', hand='L', t0=-1, t1=0.3)], expr=[dict(t=0, face='neutral'), dict(t=0.9, face='surprised')]),
            ch('welder', [dict(t=0, pos=[-12.7, -1.5], yaw=45)], actions=[dict(type='look', target='char:mathematician:head', t0=0, t1=99)], expr=[dict(t=0, face='worried')])],
     objects=hangar_objs(wing_plates=True), light_keys=ARC_OFF, caption=0.84, sfx=[],
     note='medium under the starboard wing: he points at the freshly welded plates; the officer and the welder stare')

# ------------------------------------------------------------------ s07 hangar: "...weld it onto the engines instead" (turns, points at the engine; camera pans)
G0 = F1; G1 = W_('instead') + 0.62
shot('s07', G0, G1, 'hangar', 'and weld it onto the engines instead',
     cam((0, (-9.2, -2.7, 1.65), (-11.9, 1.5, 2.5), 40), (0.35, (-9.2, -2.7, 1.65), (-11.6, 1.3, 2.5), 40), (G1 - G0, (-9.6, -3.4, 1.9), (-4.8, -1.2, 2.9), 42)),
     chars=[ch('mathematician', [dict(t=0, pos=MPOS, yaw=-40), dict(t=0.25, pos=MPOS, yaw=-22)], actions=[dict(type='point', hand='R', target=R3(ENG_SI + [0.2, 0.4, 0.0]), t0=0.2, t1=99),
                                                                        dict(type='look', target=R3(ENG_SI), t0=0.1, t1=99)],
               expr=[dict(t=0, face='determined')], talk=[[0.0, 1.0]], props=[dict(type='book', hand='L', t0=-1, t1=99, color=[0.12, 0.12, 0.14])]),
            ch('chief', [dict(t=0, pos=[-9.6, 0.4], yaw=160)], actions=[dict(type='look', target=R3(ENG_SI), t0=0.4, t1=99)], expr=[dict(t=0, face='surprised')])],
     objects=hangar_objs(wing_plates=True), light_keys=ARC_OFF, caption=0.2, sfx=[dict(f=8, kind='whoosh', gain_db=-22)],
     note='he turns and points to the starboard inboard engine; the camera pans with his arm to the clean cowling')

# ------------------------------------------------------------------ s08 hangar: the clean engine - not a single hole (push in)
H0 = G1; H1 = W_('The', after=18.6) - 0.02
shot('s08', H0, H1, 'hangar', "where there wasn't a single bullet hole.",
     cam((0, (-8.0, -3.6, 2.9), (-4.1, -1.0, 2.95), 36), (H1 - H0, (-7.0, -2.9, 2.95), (-4.1, -0.9, 3.0), 32)),
     objects=hangar_objs(wing_plates=True), light_keys=ARC_OFF, caption=0.82, sfx=[dict(f=10, kind='tick', gain_db=-26)],
     note='slow push on the pristine starboard inboard cowling and prop: no holes anywhere')

# ------------------------------------------------------------------ s09 office: the generals laugh him out of the room (OTS of the mathematician)
I0 = H1; I1 = W_('Are') - 0.12
GA, GB, GC = [15.6, 11.7], [17.0, 12.1], [15.2, 13.0]
shot('s09', I0, I1, 'hangar', 'The generals laughed him out of the room.',
     cam((0, (12.45, 9.85, 1.75), (16.4, 12.5, 1.5), 42), (I1 - I0, (12.4, 9.8, 1.75), (16.2, 12.4, 1.45), 44)),
     chars=[ch('general_a', [dict(t=0, pos=GA, yaw=205)], actions=[dict(type='gesture', kind='hips', hand='both', t0=0, t1=99), dict(type='look', target='char:mathematician:head', t0=0, t1=99)],
               expr=[dict(t=0, face='laugh')], talk=[[0.1, 1.5]]),
            ch('general_b', [dict(t=0, pos=GB, yaw=210)], actions=[dict(type='gesture', kind='clap', hand='both', t0=0.1, t1=99), dict(type='look', target='char:mathematician:head', t0=0, t1=99)],
               expr=[dict(t=0, face='laugh')], talk=[[0.2, 1.4]]),
            ch('general_c', [dict(t=0, pos=GC, yaw=230)], actions=[dict(type='bend', angle=12, t0=0.2, t1=99), dict(type='look', target='char:mathematician:head', t0=0, t1=99)],
               expr=[dict(t=0, face='laugh')], talk=[[0.0, 1.5]]),
            ch('mathematician', [dict(t=0, pos=[13.9, 11.25], yaw=30), dict(t=0.55, pos=[13.9, 11.25], yaw=200), dict(t=1.6, pos=[12.3, 11.2])],
               actions=[dict(type='look', target=[11.0, 10.6, 1.6], t0=0.4, t1=99)], expr=[dict(t=0, face='awkward')], props=[dict(type='book', hand='L', t0=-1, t1=99, color=[0.12, 0.12, 0.14])])],
     objects=hangar_objs(wing_plates=True), light_keys=ARC_OFF, caption=0.18, sfx=[dict(f=2, kind='laugh', gain_db=-12), dict(f=30, kind='footstep', gain_db=-18)],
     note='office, over the mathematician''s shoulder: three generals roar with laughter; he turns and leaves')

# ------------------------------------------------------------------ s10 office: "Are you blind, son? The engines aren't getting hit!"
J0 = I1; J1 = W_('You', after=22.9) - 0.12
shot('s10', J0, J1, 'hangar', '"Are you blind, son? The engines aren\'t getting hit!"',
     cam((0, (14.2, 10.85, 1.62), (15.65, 11.75, 1.7), 34), (J1 - J0, (14.35, 10.95, 1.64), (15.65, 11.75, 1.72), 32)),
     chars=[ch('general_a', [dict(t=0, pos=GA, yaw=210)], actions=[dict(type='look', target='camera', t0=0, t1=99),
                                                         dict(type='point', hand='R', target=[11.0, 7.0, 2.4], t0=1.15, t1=99)],
               expr=[dict(t=0, face='laugh'), dict(t=1.1, face='angry')], talk=[[W_('Are') - J0, W_('son') - J0 + 0.32], [W_('The', after=21.4) - J0, W_('hit', after=22) - J0 + 0.3]]),
            ch('general_b', [dict(t=0, pos=GB, yaw=215)], actions=[dict(type='gesture', kind='cross', hand='both', t0=0, t1=99)], expr=[dict(t=0, face='smile')]),
            ch('general_c', [dict(t=0, pos=GC, yaw=225)], actions=[dict(type='look', target='camera', t0=0, t1=99)], expr=[dict(t=0, face='laugh')])],
     objects=hangar_objs(wing_plates=True), light_keys=ARC_OFF, caption=0.2, sfx=[dict(f=36, kind='knock', gain_db=-16)],
     note='close on the lead general mocking him, then jabbing a finger toward the hangar: the engines are fine')

# ------------------------------------------------------------------ s11 airfield (overcast): crane up over the survivors
K0 = J1; K1 = W_('Every') - 0.2
PK = AM['parked']
shot('s11', K0, K1, 'airfield', 'You see, the engineers were only looking at the planes that survived.',
     cam((0, (3.2, -6.4, 2.6), (-6.0, 2.0, 3.0), 40), (K1 - K0, (10.0, -30.0, 15.0), (-24.0, 4.0, 1.5), 46)),
     chars=[ch('mathematician', [dict(t=0, pos=[-3.2, -6.2], yaw=150)], actions=[dict(type='look', target=PK[2]['loc'], t0=0, t1=99)], props=[dict(type='book', hand='L', t0=-1, t1=99, color=[0.12, 0.12, 0.14])]),
            ch('chief', [dict(t=-0.5, pos=[-30.0, -8.0]), dict(t=3.2, pos=[-26.0, -9.5])], preroll=True, props=[dict(type='paper', hand='L', t0=-1, t1=99)]),
            ch('mechanic', [dict(t=0, pos=[-48.0, -6.5], yaw=90)], actions=[dict(type='look', target=PK[1]['loc'], t0=0, t1=99)])],
     objects=[hide_obj('taxi')] + [hide_obj(f'taxi_prop{i}') for i in range(4)] + [hide_obj(n) for n in ('air0', 'air1', 'air2')] + [hide_obj(f'{n}_prop{i}') for n in ('air0', 'air1', 'air2') for i in range(4)],
     effects=[OVERCAST_SKY], state='overcast', caption=0.8, sfx=[dict(f=0, kind='wind', gain_db=-16)],
     note='crane up and back from a riddled wing top over the row of survivors; the mathematician studies them')

# ------------------------------------------------------------------ sky: formation over the sea
V = 72.0; ALT = 150.0
def hero_fn(t0_abs, hits=()):
    def f(t):
        T = t0_abs + t; x = V * T; bank = 3.0 * math.sin(T * 0.9) + sum(a * math.exp(-max(0, t - th) / 0.35) * math.sin(max(0, t - th) * 9) for th, a in hits if t >= th)
        pitch = 1.2 * math.sin(T * 0.7 + 1)
        return np.array([x, 0.0, ALT + 1.2 * math.sin(T * 1.1)]), att(0.0, pitch, bank)
    return f
def wing_fn(off, t0_abs, ph):
    def f(t):
        T = t0_abs + t; return np.array([V * T + off[0], off[1] + 0.8 * math.sin(T * 0.8 + ph), ALT + off[2] + 1.5 * math.sin(T * 1.0 + ph)]), att(0.0, 1.0 * math.sin(T * 0.6 + ph), 2.5 * math.sin(T * 0.9 + ph))
    return f
def flak(at, t, big=1.0, seed=0):
    return [dict(type='trail', path=[[0] + R3(at)], t0=t, t1=t + 0.12, rate=260, life=7.0, size=3.2 * big, grow=1.6, jitter=1.8 * big, spread=3.5 * big, vel=[0, 0, 0.3],
                 color=[0.06, 0.06, 0.06], color_end=[0.22, 0.22, 0.23], color_rate=0.6, opacity=0.85, seed=seed),
            dict(type='trail', path=[[0] + R3(at)], t0=t, t1=t + 0.05, rate=400, life=0.16, size=1.8 * big, grow=1.0, jitter=0.8 * big, spread=6 * big,
                 color=[1.0, 0.55, 0.18], color_end=[0.8, 0.22, 0.05], opacity=0.9, additive=True, strength=2.2, seed=seed + 1)]
def hit(fn, local, t, seed=0):
    p, R = fn(t); w = np.asarray(p) + R @ np.asarray(local)
    return [dict(type='sparks', at=R3(w), t0=t, spread=0.06, count=70, speed=9, life=0.45, color=[1.0, 0.7, 0.3], strength=9, seed=seed),
            dict(type='trail', path=[[0] + R3(w)], t0=t, t1=t + 0.06, rate=300, life=0.12, size=0.9, grow=1.0, jitter=0.2, spread=2, color=[1.0, 0.9, 0.6], opacity=1, additive=True, strength=3, seed=seed + 2),
            dict(type='trail', path=follow(fn, local, t, t + 0.8, 0.05), t0=t, t1=t + 0.8, rate=40, life=1.4, size=0.5, grow=3, jitter=0.1, spread=0.6, color=[0.2, 0.2, 0.2], color_end=[0.5, 0.5, 0.5], opacity=0.5, seed=seed + 3)]
def ocean_at(cx, cy, **kw): d = dict(type='ocean', level=0.0, center=[cx, cy], waves=W_SWELL, fog=SKY_FOG, radius=4000, **OCEAN); d.update(kw); return d
SKY_ALL = ('hero', 'w1', 'w2', 'w3')
def sky_objs(dur, t0_abs, hits=(), w1=True, w1_fn=None):
    hf = hero_fn(t0_abs, hits)
    out = aircraft('hero', SM['hero']['hubs'], hf, dur)
    if w1: out += aircraft('w1', SM['w1']['hubs'], w1_fn or wing_fn((-30, -38, -6), t0_abs, 0.7), dur)
    else: out += [hide_obj('w1')] + [hide_obj(f'w1_prop{i}') for i in range(4)]
    out += aircraft('w2', SM['w2']['hubs'], wing_fn((-34, 36, -3), t0_abs, 1.9), dur) + aircraft('w3', SM['w3']['hubs'], wing_fn((-70, -6, -9), t0_abs, 3.1), dur)
    return out, hf

# s12 flak: hero hit in the wings + tail, flies on
L0 = K1; L1 = W_('which') - 0.06; TA = 10.0
HITS = [(0.55, 4.0), (1.25, -3.0), (1.9, 3.5), (2.45, -2.5)]
objs, hf = sky_objs(L1 - L0, TA, hits=HITS)
p0 = hf(0)[0]; p1 = hf(L1 - L0)[0]
fx = [DAY_SKY, ocean_at(p0[0] + 120, 0)]
import random as _r
_rg = _r.Random(4)
for k in range(16):
    t = -0.6 + k * 0.23; dy = _rg.uniform(25, 170); dx = _rg.uniform(45, 110) + dy * 0.25; dz = _rg.uniform(-22, 26)
    pk = hf(max(0.0, t))[0] + np.array([72.0 * min(0.0, t), 0, 0]); fx += flak([pk[0] + dx, pk[1] + dy, pk[2] + dz], t, 0.8 + dy / 110, seed=20 + 3 * k)
for k, (t, loc) in enumerate(zip([h[0] for h in HITS], [(-1.0, -12.0, 0.75), (-8.8, -3.4, 0.5), (-0.8, 10.5, 0.7), (-8.7, 0.0, 2.6)])):
    fx += hit(hf, loc, t, seed=100 + 7 * k)
shot('s12', L0, L1, 'sky', 'Every bomber shot in the wings or tail made it home safely,',
     cam((0, p0 + [-13.0, -30.0, 7.0], p0 + [2.0, 0.0, 0.0], 38), (L1 - L0, p1 + [-13.0, -30.0, 7.0], p1 + [2.0, 0.0, 0.0], 38), ease='linear',
         impulses=[dict(t=h[0], amp=0.6, decay=0.3, freq=14) for h in HITS], near=0.5, far=9000),
     objects=objs, effects=fx, grade=dict(exposure=1.0, vignette=0.3), caption=0.8,
     sfx=[dict(f=0, kind='drone', gain_db=-8)] + [dict(f=int(t * FPS), kind='flak', gain_db=-10) for t in (0.15, 0.9, 1.7, 2.6)] + [dict(f=int(h[0] * FPS), kind='impact', gain_db=-12) for h in HITS],
     note='chase view from above-right: flak bursts all around; rounds spark off the starboard wing, tailplane, port wing, fin; the bomber shrugs and flies on')

# s12b hero flies out of the flak, steady (front quarter)
M0 = L1; M1 = W_('The', after=30.9) - 0.12; TB = TA + (L1 - L0)
objs, hf = sky_objs(M1 - M0, TB)
p0 = hf(0)[0]; p1 = hf(M1 - M0)[0]
fx = [DAY_SKY, ocean_at(p0[0] + 60, 0)]
for k, (dx, dy, dz) in enumerate(((-40, 14, 10), (-90, -22, 4), (-140, 6, -12))):
    fx += flak([p0[0] + dx, dy, ALT + dz], -2.5 + 0.6 * k, 1.0, seed=60 + 3 * k)
shot('s12b', M0, M1, 'sky', 'which proved those areas could take a beating.',
     cam((0, p0 + [40.0, -38.0, 6.0], p0 + [-2.0, 1.0, 0.0], 40), (M1 - M0, p1 + [30.0, -36.0, 6.5], p1 + [-2.0, 1.0, 0.0], 40), ease='linear', near=0.5, far=9000),
     objects=objs, effects=fx, caption=0.82, sfx=[dict(f=0, kind='drone', gain_db=-7)],
     note='front three-quarter: the riddled bomber bursts out of the flak smoke, steady, wings full of holes')

# ------------------------------------------------------------------ s13 office: chalkboard - no holes on the engines (he circles them)
N0 = M1; N1 = W_('every', after=34.0) - 0.14
TC = W_('engines', after=33.0) - N0
BX0 = 17.4; BZ = 1.75; ENG_PX = (551, 680, 920, 1049)
bx = lambda px: BX0 + (px / 1600 - 0.5) * 3.1
shot('s13', N0, N1, 'hangar', 'The reason none of the returning planes had bullet holes in their engines was simple:',
     cam((0, (17.0, 13.4, 1.72), (16.6, 17.8, 1.6), 44), (N1 - N0, (17.0, 13.7, 1.72), (16.6, 17.8, 1.64), 42)),
     chars=[ch('mathematician', [dict(t=0, pos=[16.2, 16.95], yaw=60)],
               actions=[dict(type='point', hand='R', target=[bx(800), 17.86, 1.55], t0=0.2, t1=1.4), dict(type='look', target=[17.4, 17.85, 1.7], t0=0, t1=99),
                        dict(type='reach', hand='R', target=[bx(680), 17.8, 1.78], t0=TC - 0.5, t1=TC + 0.25, pose='grip'), dict(type='reach', hand='R', target=[bx(551), 17.8, 1.78], t0=TC + 0.25, t1=TC + 0.75, pose='grip'),
                        dict(type='look', target='camera', t0=TC + 0.8, t1=99)],
               props=[dict(type='pencil', hand='R', t0=-1, t1=99, color=[0.95, 0.95, 0.92])], expr=[dict(t=0, face='focused'), dict(t=TC + 0.8, face='smile')])],
     objects=hangar_objs(wing_plates=True, circles=TC + 0.15), light_keys=ARC_OFF, caption=0.16, sfx=[dict(f=int((TC - 0.3) * FPS), kind='chalk', gain_db=-10)],
     note='the chalkboard: hit dots everywhere except the engines; he circles the empty engines')

# ------------------------------------------------------------------ s14 sky: the plane hit in the engine explodes (close on w1)
Q0 = N1; Q1 = W_('and', after=36.2) + 0.08; TQ = 40.0
THIT = W_('hit', after=35.0) - Q0; TEXP = W_('exploded') - Q0
def w1_close(t):
    p, R = wing_fn((-30, -38, -6), TQ, 0.7)(t)
    if t > TEXP:
        u = t - TEXP; R = R @ Rx(25 * u * u) @ Ry(-4 * u)
        p = p + np.array([0, -2.0 * u * u, -3.5 * u * u])
    return p, R
objs, hf = sky_objs(Q1 - Q0, TQ, w1_fn=w1_close)
ENG_LOCAL = (2.0 - 0.4, -4.0, -0.3)           # starboard inboard engine (aircraft frame)
p0, R0 = w1_close(0); p1, _ = w1_close(Q1 - Q0)
fx = [DAY_SKY, ocean_at(p0[0] + 60, -40)] + flak((w1_close(THIT)[0] + R0 @ np.array([4.0, -7.0, 2.5])).tolist(), THIT - 0.2, 0.8, seed=200)
fx += hit(w1_close, ENG_LOCAL, THIT, seed=210)
VW = [V * 0.92, 0, 0]       # fire / smoke carried along with the aircraft at first (burning fuel streams back slowly in frame)
fx += [dict(type='trail', path=follow(w1_close, ENG_LOCAL, TEXP, Q1 - Q0 + 0.1, 0.02), t0=TEXP, t1=TEXP + 0.3, rate=420, life=0.7, size=2.8, grow=1.8, jitter=0.6, spread=4.5, vel=[V, -1.0, -1.5],
            color=[1.0, 0.5, 0.14], color_end=[0.6, 0.1, 0.01], opacity=0.8, additive=True, strength=1.7, seed=220),
       dict(type='trail', path=follow(w1_close, ENG_LOCAL, TEXP, Q1 - Q0 + 0.1, 0.02), t0=TEXP + 0.05, t1=Q1 - Q0, rate=260, life=0.5, size=1.6, grow=1.4, jitter=0.3, spread=1.0, vel=VW,
            color=[1.0, 0.6, 0.2], color_end=[0.75, 0.16, 0.02], opacity=0.85, additive=True, strength=2.2, seed=221),
       dict(type='trail', path=follow(w1_close, ENG_LOCAL, TEXP, Q1 - Q0 + 0.1, 0.02), t0=TEXP + 0.08, t1=Q1 - Q0, rate=110, life=2.5, size=2.2, grow=3.0, jitter=0.3, spread=0.9, vel=[V * 0.8, 0, 0],
            color=[0.06, 0.05, 0.05], color_end=[0.28, 0.27, 0.27], color_rate=0.8, opacity=0.85, seed=222),
       dict(type='sparks', at=R3(np.asarray(w1_close(TEXP)[0]) + R0 @ np.asarray(ENG_LOCAL)), t0=TEXP, spread=0.1, count=160, speed=16, life=0.9, color=[1.0, 0.6, 0.2], strength=9, seed=230)]
CO = np.array([-16.0, -16.0, 5.0])        # camera offset from w1 (behind-left-above its starboard wing)
shot('s14', Q0, Q1, 'sky', 'every plane hit in the engine exploded',
     cam((0, p0 + CO, p0 + [2.0, -4.0, -0.3], 34), (Q1 - Q0, p1 + CO + [0, 0, 0.5], p1 + [2.0, -4.0, -1.5], 36), ease='linear',
         impulses=[dict(t=THIT, amp=0.5, decay=0.25, freq=14), dict(t=TEXP, amp=1.6, decay=0.5, freq=11)], near=0.5, far=9000),
     objects=objs, effects=fx, grade=dict(flash=[[TEXP, 0.3, 0.6]]), caption=0.82,
     sfx=[dict(f=0, kind='drone', gain_db=-9), dict(f=int(THIT * FPS), kind='flak', gain_db=-8), dict(f=int(TEXP * FPS), kind='boom', gain_db=-3)],
     note='close on a wingman: flak bursts at the starboard inboard engine, then the engine explodes into a fireball and the wing drops')

# ------------------------------------------------------------------ s15 sky: it falls burning and crashes into the ocean
R0_ = Q1; R1_ = W_('Once') - 0.1; TR = 46.0
TIMP = W_('ocean') - R0_ + 0.22
IMP = np.array([V * TR + 120.0, -150.0, 0.0])
def w1_fall(t):
    # dive along a straight line to the impact point, rolling right, nose down 38 deg
    u = t - TIMP; dirv = np.array([0.72, -0.18, -0.67]); dirv /= np.linalg.norm(dirv); sp = 68.0
    p = IMP + dirv * sp * u
    if t > TIMP: p = IMP + np.array([12.0 * (1 - math.exp(-(t - TIMP) * 3)), 0, -6.0])
    return p, att(-14.0, -40.0, 70 + 60 * t)
objs, hf = sky_objs(R1_ - R0_, TR, w1_fn=w1_fall)
ENG2 = ENG_LOCAL
CP = np.array([V * TR - 80.0, -10.0, 60.0])
fx = [DAY_SKY, ocean_at(IMP[0], IMP[1], radius=3000)]
fx += [dict(type='trail', path=follow(w1_fall, ENG2, 0, TIMP, 0.02), t0=0, t1=TIMP, rate=120, life=0.5, size=1.3, grow=1.6, jitter=0.3, spread=1.0, color=[1.0, 0.72, 0.28], color_end=[0.85, 0.2, 0.03], opacity=0.95, additive=True, strength=4, seed=300),
       dict(type='trail', path=follow(w1_fall, ENG2, -1.5, TIMP, 0.02), t0=-1.5, t1=TIMP, rate=60, life=4.5, size=2.0, grow=3.5, jitter=0.4, spread=0.8, color=[0.06, 0.05, 0.05], color_end=[0.3, 0.3, 0.3], color_rate=0.7, opacity=0.8, seed=301),
       dict(type='splash', at=R3(IMP), t0=TIMP, spread=0.25, count=900, dir=10, elev=80, cone=40, speed=24, life=2.6, size=3.2, color=[0.9, 0.93, 0.95], opacity=0.85, drag=0.4, seed=302),
       dict(type='splash', at=R3(IMP), t0=TIMP + 0.05, spread=0.3, count=500, dir=0, elev=35, cone=150, speed=14, life=2.0, size=2.2, color=[0.85, 0.9, 0.92], opacity=0.7, drag=0.5, seed=303),
       dict(type='trail', path=[[0] + R3(IMP + [0, 0, 2])], t0=TIMP, t1=TIMP + 0.25, rate=800, life=0.6, size=8.0, grow=1.5, jitter=2.0, spread=12, color=[1.0, 0.75, 0.35], color_end=[0.9, 0.3, 0.05], opacity=1, additive=True, strength=4, seed=304),
       dict(type='trail', path=[[0] + R3(IMP + [0, 0, 2])], t0=TIMP + 0.1, t1=R1_ - R0_, rate=40, life=4.0, size=5.0, grow=3.0, jitter=2.0, spread=2.5, vel=[1.5, 0.5, 6.0], color=[0.08, 0.08, 0.08], color_end=[0.35, 0.35, 0.36], color_rate=0.8, opacity=0.75, seed=305)]
shot('s15', R0_, R1_, 'sky', 'and crashed into the ocean before it could ever fly back.',
     cam((0, CP, IMP + [-60.0, 30.0, 45.0], 42), (R1_ - R0_, CP + [V * (R1_ - R0_) * 0.25, 0, 0], IMP + [-10.0, 0.0, 6.0], 40), near=0.5, far=9000,
         impulses=[dict(t=TIMP, amp=0.5, decay=0.6, freq=8)]),
     objects=objs, effects=fx, grade=dict(flash=[[TIMP, 0.3, 0.5]]), caption=0.82,
     sfx=[dict(f=0, kind='whoosh', gain_db=-8), dict(f=int(TIMP * FPS), kind='boom', gain_db=-5), dict(f=int(TIMP * FPS) + 2, kind='splash', gain_db=-6)],
     note='seen from the formation: the burning wingman dives, rolling, and smashes into the sea in a tower of spray; smoke drifts')

# ------------------------------------------------------------------ s16 hangar: armour welded onto the engines now (mathematician watches)
S0 = R1_; S1 = W_('hundreds') - 0.16
TIPE = WELD_E + np.array([-0.06, 0.25, -0.05])
DX, DY = -5.95, -0.75
shot('s16', S0, S1, 'hangar', 'Once they armored the empty spots with zero holes,',
     cam((0, (-9.6, -3.6, 2.0), (-5.2, -0.6, 2.55), 46), (S1 - S0, (-9.3, -3.35, 2.05), (-5.2, -0.6, 2.6), 42)),
     chars=[ch('welder', [dict(t=0, pos=[DX - 0.15, DY], yaw=0)], actions=[dict(type='reach', hand='R', target=R3(TIPE + [-0.18, -0.05, -0.12]), t0=-1, t1=99, pose='grip'),
                                                                 dict(type='reach', hand='L', target=R3(WELD_E + [-0.03, -0.45, 0.1]), t0=-1, t1=99, pose='open'), dict(type='look', target=R3(TIPE), t0=-1, t1=99)],
               props=[dict(type='torch', hand='R', t0=-1, t1=99, arc=[0.2, 99])], expr=[dict(t=0, face='focused')], blink=False),
            ch('mathematician', [dict(t=0, pos=[-2.0, 0.1], yaw=194)], actions=[dict(type='look', target=R3(TIPE), t0=0, t1=99), dict(type='nod', t0=1.6, t1=2.4)],
               expr=[dict(t=0, face='neutral'), dict(t=1.4, face='smile')], props=[dict(type='book', hand='L', t0=-1, t1=99, color=[0.12, 0.12, 0.14])]),
            ch('chief', [dict(t=0, pos=[-2.5, -0.95], yaw=180)], actions=[dict(type='look', target=R3(TIPE), t0=0, t1=99), dict(type='gesture', kind='hips', hand='both', t0=0, t1=99)],
               expr=[dict(t=0, face='thinking')])],
     objects=hangar_objs(wing_plates=False, eng_plates=2, prop_turn={3: 60}), effects=weld_fx(TIPE, 0.2, S1 - S0, (1, 0, 0), seed=40),
     light_keys=[dict(name='weld_arc_w', keys=[[0, 0]]), flicker('weld_arc_e', 0.2, 99, k=0.12)], ground_boxes=[[DX - 0.72, DX + 0.72, DY - 0.52, DY + 0.52, 0.775]],
     grade=dict(exposure=0.82), caption=0.24, sfx=[dict(f=6, kind='weld', gain_db=-9)],
     note='the wing plates are gone; the welder now armours the engine nacelles while the mathematician and the officer watch')

# ------------------------------------------------------------------ s17 airfield (sunset): hundreds come home - bombers land, crew wave
U0 = S1; U1 = 46.6
def lander(x0, y0, z0, vx, sink, t_touch, decel=9.0):
    def f(t):
        if t <= t_touch: x = x0 + vx * t
        else: u = min(t - t_touch, -vx / decel); x = x0 + vx * t_touch + vx * u + 0.5 * decel * u * u
        z = max(0.0, z0 - sink * t)
        pitch = 4.0 if t < t_touch else 4.0 + 5.0 * min(1, (t - t_touch) / 1.2)
        pr = math.radians(pitch); zb = 0.55 * math.sin(pr) + (-2.05 - 0.62) * math.cos(pr)
        return np.array([x, y0, z - zb]), att(180.0, pitch, 1.5 * math.sin(t * 1.3 + x0) * (1 if t < t_touch else 0.2))
    return f
LA = lander(260.0, 92.0, 8.0, -52.0, 2.35, 3.4)
LB = lander(430.0, 94.0, 24.0, -55.0, 2.6, 99)
LC = lander(620.0, 97.0, 42.0, -57.0, 2.8, 99)
objs = aircraft('air0', AM['extra']['air0']['hubs'], LA, U1 - U0, spin=33) + aircraft('air1', AM['extra']['air1']['hubs'], LB, U1 - U0, spin=33) + aircraft('air2', AM['extra']['air2']['hubs'], LC, U1 - U0, spin=33)
objs += [hide_obj('taxi')] + [hide_obj(f'taxi_prop{i}') for i in range(4)]
fx = [SUNSET_SKY, dict(type='trail', path=follow(LB, (-1.2, 9.2, 0.3), 0, U1 - U0, 0.1), t0=0, t1=U1 - U0, rate=26, life=3.5, size=0.8, grow=4, jitter=0.2, spread=0.4, color=[0.15, 0.14, 0.14], color_end=[0.45, 0.42, 0.42], opacity=0.5, seed=400)]
CS0 = np.array([-64.0, 70.0, 3.0])
shot('s17', U0, U1, 'airfield', 'hundreds of bombers that would have vanished over the sea limped safely back to base.',
     cam((0, CS0, LA(0)[0] + [0, 0, -2.0], 34), (2.6, CS0 + [0, 0.2, 0], LA(2.6)[0] + [0, 0, -2.5], 36), (U1 - U0, CS0 + [0, 0.4, 0.1], LA(U1 - U0)[0] + [0, 0, -1.0], 40)),
     chars=[ch('mechanic', [dict(t=0, pos=[-50.6, 69.6], yaw=15)], actions=[dict(type='gesture', kind='wave_big', hand='R', t0=0.8, t1=99), dict(type='look', target='obj:air0', t0=0, t1=99)], expr=[dict(t=0, face='happy')]),
            ch('chief', [dict(t=0, pos=[-51.4, 72.4], yaw=5)], actions=[dict(type='look', target='obj:air0', t0=0, t1=99)], props=[dict(type='paper', hand='L', t0=-1, t1=99)], expr=[dict(t=0, face='relieved')]),
            ch('mathematician', [dict(t=0, pos=[-50.2, 71.2], yaw=10)], actions=[dict(type='look', target='obj:air1', t0=0, t1=99)], expr=[dict(t=0, face='smile')],
               props=[dict(type='book', hand='L', t0=-1, t1=99, color=[0.12, 0.12, 0.14])])],
     objects=objs, effects=fx, state='sunset', grade=dict(exposure=1.0, vignette=0.32), caption=0.2,
     sfx=[dict(f=0, kind='drone', gain_db=-6), dict(f=int(3.4 * FPS), kind='squeak', gain_db=-12), dict(f=40, kind='cheer', gain_db=-16)],
     note='sunset, beside the runway: battered bombers come in low toward the camera, one trailing smoke, the first touches down; the crew wave; fade out')

# ------------------------------------------------------------------ debug views (DEBUG=1 only; never assembled)
if os.environ.get('DEBUG'):
    for i, (pos, tgt, fov) in enumerate((((0, -40, 9), (0, 0, 3), 50), ((-20, -16, 11), (5, 8, 2), 60), ((19, 0, 9), (-5, 6, 2), 60), ((0, 4, 1.7), (0, -18, 3), 70))):
        SH.append(dict(id=f'dbg_h{i}', start=0, end=0.1, env='hangar', state='default', camera=cam((0, pos, tgt, fov)), characters=[], objects=hangar_objs(), effects=[OVERCAST_SKY],
                       grade=dict(exposure=0.85), caption=dict(y=0.5), narration='', note='debug'))
    SH_DBG = SH[-4:]
# ------------------------------------------------------------------ write
for a, b in zip([x for x in SH if not x['id'].startswith('dbg')], [x for x in SH if not x['id'].startswith('dbg')][1:]):
    assert abs(a['end'] - b['start']) < 1e-6, (a['id'], b['id'])
plan = dict(fps=FPS, width=720, height=1280, output=[1080, 1920], character_style='3d', fade_in=6, fade_out=16, title='Survivorship Bias: The Missing Bullet Holes',
            music=dict(file='audio/music.mp3', gain_db=0), shots=SH)
json.dump(plan, open(os.path.join(HERE, 'shots.json'), 'w'), indent=1)
with open(os.path.join(HERE, 'shot_breakdown.md'), 'w') as f:
    f.write('# video_009 shot breakdown (generated by make_shots.py)\n\n| shot | start-end | env/state | narration | staging | caption y |\n|---|---|---|---|---|---|\n')
    for s in SH:
        f.write(f"| {s['id']} | {s['start']:.2f}-{s['end']:.2f} | {s['env']}/{s['state']} | {s['narration']} | {s['note']} | {s['caption']['y']} |\n")
print(len(SH), 'shots,', sum(int(round((s['end'] - s['start']) * FPS)) for s in SH), 'frames')
