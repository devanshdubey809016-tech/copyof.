"""Generates storyboard/shots.json and shot_breakdown.md for video_007 "Why Banks Chain Their Pens" (timings from the VO analysis).
Run: python3 make_shots.py   (needs each environment's bake/scene_meta.json for DYNAMIC rest transforms)."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import chainsim as CS
ENVS = ('bank_hall', 'stockroom')
META = {e: json.load(open(os.path.join(P, 'environments', e, 'bake', 'scene_meta.json'))) for e in ENVS if os.path.exists(os.path.join(P, 'environments', e, 'bake', 'scene_meta.json'))}
REST = lambda env, n: META[env]['dynamic_rest_blender'][n]
VO = json.load(open(os.path.join(P, 'analysis', 'vo_analysis.json')))
FPS = 30
def word_t(w, after=0.0):   # start time of the first word `w` (punctuation stripped) at or after `after`
    for x in VO['words']:
        if x['start'] >= after - 1e-6 and x['w'].strip('".,—!?').lower().startswith(w.lower()): return x['start']
    raise KeyError(w)

def Rx(a): a = math.radians(a); return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
def Ry(a): a = math.radians(a); return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
def Rz(a): a = math.radians(a); return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
def Rof(e): return Rz(e[2]) @ Ry(e[1]) @ Rx(e[0])
def Raxis(axis, deg):
    a = np.asarray(axis, float); a = a / np.linalg.norm(a); t = math.radians(deg); K_ = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K_ + (1 - math.cos(t)) * K_ @ K_
eul = CS.eul; basis = CS.basis
def key(t, pos, rot, scale=1.0, **kw): return dict(t=round(t, 4), pos=[round(float(v), 5) for v in pos], rot=[round(float(v), 4) for v in rot], scale=scale, **kw)
def rest_key(env, n, t, scale=None, dpos=(0, 0, 0), **kw):
    r = REST(env, n); return key(t, np.array(r['loc']) + np.array(dpos), r['rot_deg'], r['scale'][0] if scale is None else scale, **kw)
def hidden(env, n, t=0): return rest_key(env, n, t, scale=0.001)
def hide(env, names): return [dict(name=n, keys=[hidden(env, n)]) for n in names]
def at_rest(env, names): return [dict(name=n, keys=[rest_key(env, n, 0)]) for n in names]
cam = lambda *ks, **kw: dict(keys=[dict(t=k[0], pos=list(k[1]), target=list(k[2]), fov=k[3]) for k in ks], **kw)
nf = lambda a, b: int(round((b - a) * FPS))

SH = []
EXPO = {'bank_hall': 0.62, 'stockroom': 0.75}
def shot(id, start, end, env, words, camera, chars=(), objects=(), effects=(), grade=None, transition=None, note='', hide_=None, lights_off=None, caption=None, sfx=()):
    for ch in chars:
        for a in ch.get('actions', []):
            if abs(a.get('t1', 0) - (end - start)) < 1e-6: a['t1'] = 99
    g = dict(exposure=EXPO[env], vignette=0.3); g.update(grade or {})
    s = dict(id=id, start=round(start, 3), end=round(end, 3), env=env, state='default', narration=words, camera=camera, characters=list(chars), objects=list(objects),
             effects=list(effects), grade=g, note=note, sfx=list(sfx))
    if transition: s['transition_in'] = transition
    if hide_: s['hide'] = hide_
    if lights_off: s['lights_off'] = lights_off
    s['caption'] = caption or dict(y=0.76)
    SH.append(s)

# ------------------------------------------------------------------ bank_hall coordinates (Blender metres)
TOP = 1.06; IX, IY = 0.0, -1.0
ANC = np.array([0.42, -0.76, TOP]); EYE = ANC + [0, 0.0015, 0.0245]     # chain start (anchor eyelet)
SLIP = np.array([0.02, -0.73, TOP])
CUP = np.array([-0.55, -0.75, TOP])
VAULT = np.array([0.0, 7.0, 1.45])
GUARD_POS = [-0.3, 5.55]
DESK = CS.Desk([(-0.95, 0.95, -1.45, -0.55, 0.0, TOP), (-0.655, 0.655, -1.43, -1.31, TOP, TOP + 0.07), (0.396, 0.444, -0.784, -0.736, TOP, TOP + 0.012)])
PEN_L = 0.142
CHAIN = [f'chain_{k:02d}' for k in range(20)]
LOGO = [f'logo_pen_{k}' for k in range(8)]
SIG = ['sig_0', 'sig_1', 'sig_2']
BASE = ['heavy_base', 'base_pen_lower', 'base_pen_barrel']
dust_hall = dict(type='dust', box=[-3.0, 3.0, -3.5, 6.5, 0.3, 4.5], count=380, strength=1.2, ambient=0.06)
dust_desk = dict(type='dust', box=[-0.9, 0.9, -1.6, 0.2, 1.0, 1.9], count=140, strength=0.8, ambient=0.04)

def pen_key(t, tail, d, up=(0, 0, 1)): return key(t, tail, eul(basis(d, up)))
# chained pen resting on the desk (tail at REST_B, pointing at the slip) + a relaxed chain path over the desk
REST_B = np.array([0.175, -0.645, TOP + 0.006]); REST_D = np.array([-0.86, -0.51, 0.0])
def rest_chain_path():
    W = [EYE, [0.405, -0.79, TOP + 0.0013], [0.33, -0.86, TOP + 0.0013], [0.21, -0.875, TOP + 0.0013], [0.10, -0.83, TOP + 0.0013], [0.075, -0.75, TOP + 0.0013],
         [0.11, -0.675, TOP + 0.0013], REST_B]
    return W
def chain_pen_rest(t=0): return pen_key(t, REST_B, REST_D)

def chain_run(B_of_t, n_frames, init=None, warm=1.5):
    init = CS.initial(init or rest_chain_path())
    return CS.simulate(EYE, B_of_t, n_frames, FPS, init, DESK, warm=warm)
_REST_CHAIN = None
def rest_chain_objs():
    global _REST_CHAIN
    if _REST_CHAIN is None: _REST_CHAIN = chain_run(lambda t: REST_B, 1, warm=2.5)
    return CS.seg_keys(_REST_CHAIN, FPS)
chain_era_hidden = lambda: hide('bank_hall', ['free_pen'] + LOGO + BASE + ['radius_ring'] + SIG)
def chained_desk(extra=()):     # chain-era desk at rest
    return rest_chain_objs() + [dict(name='chained_pen', keys=[chain_pen_rest()]), dict(name='anchor', keys=[rest_key('bank_hall', 'anchor', 0)])] + chain_era_hidden() + list(extra)
def free_desk(extra=(), free_pen=True, logo=True, base=False, sig=False):     # before chains: no anchor / chain
    o = hide('bank_hall', ['anchor', 'chained_pen', 'radius_ring'] + CHAIN)
    o += at_rest('bank_hall', ['free_pen']) if free_pen else hide('bank_hall', ['free_pen'])
    o += at_rest('bank_hall', LOGO) if logo else hide('bank_hall', LOGO)
    o += at_rest('bank_hall', BASE) if base else hide('bank_hall', BASE)
    o += (at_rest('bank_hall', SIG) if sig else hide('bank_hall', SIG))
    names = {x['name'] for x in extra}
    return [x for x in o if x['name'] not in names] + list(extra)

PEN_PROP = dict(type='pencil', hand='R', color=[0.06, 0.10, 0.26])
guard_post = lambda **k: dict(id='guard', path=[dict(t=0, pos=list(GUARD_POS), yaw=-88)], actions=[dict(type='gesture', kind='cross', hand='both', t0=-1, t1=99)] + k.get('actions', []),
                               expr=k.get('expr', [dict(t=-1, face='determined')]), blinks=[0.9, 3.1])
teller_at = lambda y=-1.4, **k: dict(id='teller', path=[dict(t=0, pos=[5.95, y], yaw=180)], actions=[dict(type='gesture', kind='write', hand='R', t0=-1, t1=99), dict(type='look', target=[5.3, y - 0.05, 1.12], t0=-1, t1=99)],
                                     expr=[dict(t=-1, face='focused')])
HAR = [0.06, -0.22]     # harold's writing place (north side of the island, facing -Y)

# =========================================================== S01 0.00-4.10 "Banks guard millions of dollars behind reinforced steel and armed security,"
shot('s01', 0.0, 4.10, 'bank_hall', 'Banks guard millions of dollars behind reinforced steel and armed security,',
     cam((0, (0.2, 0.5, 0.38), (0.55, 7.0, 2.05), 54), (2.2, (0.15, 1.6, 0.85), (0.6, 7.2, 1.75), 52), (4.1, (0.05, 2.55, 1.25), (0.55, 7.4, 1.55), 50)),
     [guard_post(actions=[dict(type='nod', t0=3.15, t1=3.7)], expr=[dict(t=-1, face='determined')])],
     free_desk(free_pen=False, logo=False), [dust_hall], caption=dict(y=0.80), lights_off=['island_key'],
     note='low crane up the terrazzo to the open round vault door: steel bolt-work, cash shelves and gold inside, an armed guard with crossed arms nods on "security"',
     sfx=[dict(f=0, kind='whoosh', gain_db=-16), dict(f=int(3.2 * FPS), kind='thud', gain_db=-14)])

# S02 4.10-6.06 "yet the only thing they physically chain to the"  chained pen foreground, vault behind
shot('s02', 4.10, 6.06, 'bank_hall', 'yet the only thing they physically chain to the',
     cam((0, (0.22, -1.58, 1.31), (0.26, 3.0, 0.86), 48), (1.96, (0.2, -1.46, 1.29), (0.26, 3.0, 0.88), 44)),
     [guard_post()], chained_desk(), [dust_hall, dust_desk], caption=dict(y=0.86),
     note='rack from the vault down to the foreground: on the marble writing island lies a cheap pen on a bead chain; vault and guard behind')

# S03 6.06-8.40 "counter is a fifty-cent plastic pen."  macro along the chain to the pen
shot('s03', 6.06, 8.40, 'bank_hall', 'counter is a fifty-cent plastic pen.',
     cam((0, (0.50, -0.98, 1.16), (0.40, -0.77, 1.075), 34), (1.2, (0.36, -0.98, 1.15), (0.24, -0.76, 1.07), 32), (2.34, (0.17, -0.90, 1.14), (0.13, -0.67, 1.065), 28)),
     [], chained_desk(), [dust_desk], caption=dict(y=0.22),
     note='macro: brass anchor screwed to the marble, the bead chain, then the plain cream ballpoint',
     sfx=[dict(f=int(1.68 * FPS), kind='tick', gain_db=-18)])

# S04 8.40-10.60 "It isn't because customers are master thieves—"  imagined cartoon burglar sneaks up to the island
t_th = word_t('thieves', 8.4) - 8.40
shot('s04', 8.40, 10.60, 'bank_hall', "It isn't because customers are master thieves—",
     cam((0, (-1.75, -3.3, 1.05), (-0.75, 0.2, 1.05), 40), (2.2, (-1.6, -3.0, 1.05), (-0.55, 0.1, 1.0), 38)),
     [dict(id='thief', design='harold_thief', path=[dict(t=-0.6, pos=[-2.7, 0.75]), dict(t=1.6, pos=[-0.75, -0.1], stop=True), dict(t=2.2, pos=[-0.75, -0.1], yaw=-70)], preroll=True,
           actions=[dict(type='crouch', amount=0.22, t0=-1, t1=1.7, ease=0.3), dict(type='bend', angle=14, t0=-1, t1=1.8, ease=0.3),
                    dict(type='look', target=[1.5, 2.0, 1.4], t0=-1, t1=0.5, ease=0.25), dict(type='look', target=[-2.0, 3.0, 1.3], t0=0.5, t1=1.1, ease=0.25),
                    dict(type='look', target='camera', t0=t_th - 0.15, t1=99, ease=0.2), dict(type='gesture', kind='shush', hand='R', t0=t_th - 0.1, t1=99, ease=0.25)],
           expr=[dict(t=-1, face='determined'), dict(t=t_th, face='smile')], blinks=[0.4])],
     free_desk(), [dust_hall], caption=dict(y=0.16),
     note='cartoon "master thief" (mask, striped jumper) tiptoes to the writing island, glances around, shushes at the camera',
     sfx=[dict(f=f, kind='footstep', gain_db=-20) for f in (6, 22, 38)])

# S05 10.60-13.10 "because of a glitch in human muscle memory."  the ordinary customer, glitch flash
t_gl = word_t('glitch', 10.6) - 10.60
shot('s05', 10.60, 13.10, 'bank_hall', "because of a glitch in human muscle memory.",
     cam((0, (0.12, -2.75, 1.56), (0.06, -0.4, 1.33), 36), (2.5, (0.12, -2.55, 1.55), (0.06, -0.4, 1.34), 33), impulses=[dict(t=t_gl, amp=1.4, decay=0.22)]),
     [dict(id='harold', path=[dict(t=0, pos=list(HAR), yaw=-90)], props=[PEN_PROP],
           actions=[dict(type='reach', hand='R', target=[SLIP[0] + 0.03, SLIP[1] + 0.02, TOP + 0.04], t0=-1, t1=0.35, ease=0.2, pose='grip'),
                    dict(type='look', target='camera', t0=-1, t1=99), dict(type='gesture', kind='chin', hand='R', t0=0.15, t1=99, ease=0.35), dict(type='tilt', angle=8, t0=t_gl, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='neutral'), dict(t=t_gl + 0.05, face='surprised'), dict(t=t_gl + 0.7, face='thinking')], blinks=[0.3, 2.0])],
     free_desk(free_pen=False), [dust_desk], grade=dict(flash=[[t_gl, 0.18, 1.6]]), caption=dict(y=0.17),
     note='the real customer, an ordinary man in a tan suit, pen in hand; a glitch flash + jolt on "glitch", he strokes his chin',
     sfx=[dict(f=int(t_gl * FPS), kind='buzz', gain_db=-12)])

# S06 13.10-15.50 "When you sign a check or fill out a deposit slip,"  over-the-shoulder on the deposit ticket, his name appears word by word
SIGP = [np.array(REST('bank_hall', s)['loc']) for s in SIG] if 'bank_hall' in META else [SLIP + [0.05, 0, 0]] * 3
s06 = 13.10
wt6 = [0.35, 1.05, 1.45]
HALFW = [0.022, 0.007, 0.02]
def wr_tg(i, fin=False):    # text runs toward -X (screen right in the top-down view); the hand sits right of / below the current word end
    x = SIGP[i][0] - HALFW[i] * (1 if fin else 0.3)
    return [x - 0.05, SIGP[i][1] + 0.075, TOP + 0.03]
sig_k = [dict(name=SIG[i], keys=[hidden('bank_hall', SIG[i], 0), hidden('bank_hall', SIG[i], wt6[i] + 0.25), rest_key('bank_hall', SIG[i], wt6[i] + 0.45)]) for i in range(3)]
wr6 = [dict(type='reach', hand='R', target=wr_tg(0), t0=-1, t1=wt6[0] + 0.45, ease=0.01, pose='grip')]
for i in range(3):
    wr6.append(dict(type='reach', hand='R', target=wr_tg(i, True), t0=wt6[i] + 0.05, t1=(wt6[i + 1] + 0.45) if i < 2 else 99, ease=0.2, pose='grip'))
shot('s06', s06, 15.50, 'bank_hall', 'When you sign a check or fill out a deposit slip,',
     cam((0, (0.015, -0.695, 1.62), (0.01, -0.725, 1.06), 42), (2.4, (0.01, -0.70, 1.56), (0.005, -0.725, 1.06), 40)),
     [dict(id='harold', path=[dict(t=0, pos=[0.12, -0.2], yaw=-92)], props=[PEN_PROP], actions=wr6 + [dict(type='look', target=list(SLIP), t0=-1, t1=99), dict(type='bend', angle=10, t0=-1, t1=99, ease=0.01)],
           expr=[dict(t=-1, face='focused')])],
     free_desk(free_pen=False, extra=sig_k), [dust_desk], caption=dict(y=0.2),
     note='over his left shoulder onto the First City Bank deposit ticket: "Harold P. Smith" is written live',
     sfx=[dict(f=int((wt6[i] + 0.25) * FPS), kind='scratch', gain_db=-14) for i in range(3)])

# S07 15.50-17.10 "your brain goes on autopilot,"  close-up: eyes drift away, hand keeps writing
shot('s07', 15.50, 17.10, 'bank_hall', 'your brain goes on autopilot,',
     cam((0, (0.1, -2.3, 1.62), (0.11, -0.2, 1.56), 34), (1.6, (0.1, -2.1, 1.62), (0.11, -0.2, 1.57), 30)),
     [dict(id='harold', path=[dict(t=0, pos=[0.12, -0.2], yaw=-92)], props=[PEN_PROP],
           actions=[dict(type='reach', hand='R', target=wr_tg(2, True), t0=-1, t1=99, ease=0.01, pose='grip'), dict(type='bend', angle=6, t0=-1, t1=99, ease=0.01),
                    dict(type='look', target=list(SLIP), t0=-1, t1=0.45, ease=0.3), dict(type='look', target=[-1.4, -1.8, 2.7], t0=0.35, t1=99, ease=0.5)],
           expr=[dict(t=-1, face='focused'), dict(t=0.45, face='relieved')], blinks=[0.7, 1.35])],
     free_desk(free_pen=False, sig=True), [dust_desk], caption=dict(y=0.82),
     note='close-up: his eyes drift up to the ceiling, a contented blank look - autopilot')

# S08 17.10-18.65 "your hand drops to your side,"  side view: the pen hand falls to his side
shot('s08', 17.10, 18.65, 'bank_hall', 'your hand drops to your side,',
     cam((0, (-2.25, -0.75, 1.2), (0.05, -0.3, 1.0), 40), (1.55, (-2.1, -0.72, 1.18), (0.05, -0.3, 0.98), 38)),
     [dict(id='harold', path=[dict(t=0, pos=[0.12, -0.2], yaw=-92)], props=[PEN_PROP],
           actions=[dict(type='reach', hand='R', target=wr_tg(2, True), t0=-1, t1=0.5, ease=0.25, pose='grip'), dict(type='hand', hand='R', pose='grip', t0=-1, t1=99),
                    dict(type='look', target=[-1.4, -1.8, 2.7], t0=-1, t1=99, ease=0.4)],
           expr=[dict(t=-1, face='relieved')], blinks=[1.1])],
     free_desk(free_pen=False, sig=True), [dust_hall], caption=dict(y=0.16),
     note='side view from the west: still gazing away, his writing hand swings down to his side, pen still in it')

# S09 18.65-20.62 "and the pen slides straight into your pocket"  hip close-up
POCKET = [-0.07, -0.25, 0.92]
shot('s09', 18.65, 20.62, 'bank_hall', 'and the pen slides straight into your pocket',
     cam((0, (-2.35, -0.6, 1.02), (0.05, -0.2, 0.95), 31), (1.97, (-2.2, -0.58, 1.0), (0.03, -0.2, 0.93), 28)),
     [dict(id='harold', path=[dict(t=0, pos=[0.12, -0.2], yaw=-92)], props=[dict(PEN_PROP, t1=1.25)],
           actions=[dict(type='hold', hand='R', at=[0.21, -0.47, 0.1], t0=0.3, t1=99, ease=0.45), dict(type='hold', hand='R', at=[0.2, -0.55, 0.07], t0=1.05, t1=99, ease=0.25), dict(type='hand', hand='R', pose='grip', t0=-1, t1=99),
                    dict(type='look', target=[-1.4, -1.8, 2.7], t0=-1, t1=99)],
           expr=[dict(t=-1, face='relieved')])],
     free_desk(free_pen=False, sig=True), [dust_desk], caption=dict(y=0.16),
     note='hip height: the hand slips the pen into his jacket pocket without a glance', sfx=[dict(f=int(1.1 * FPS), kind='paper', gain_db=-16)])

# S10 20.62-22.40 "without you ever noticing."  he strolls off; the empty tray in the foreground
shot('s10', 20.62, 22.40, 'bank_hall', 'without you ever noticing.',
     cam((0, (-0.9, 0.75, 1.45), (-1.0, -3.5, 0.75), 50), (1.78, (-0.9, 0.68, 1.45), (-1.0, -3.5, 0.78), 48)),
     [dict(id='harold', path=[dict(t=-0.5, pos=[-0.62, -0.32]), dict(t=0.45, pos=[-1.08, -0.62]), dict(t=1.3, pos=[-0.88, -2.0]), dict(t=1.78, pos=[-0.72, -2.75])], preroll=True,
           actions=[dict(type='look', target=[-0.4, -7.0, 1.7], t0=-1, t1=99)], expr=[dict(t=-1, face='happy')], talk=[[0.2, 1.7]]),
      teller_at(-1.4)],
     free_desk(free_pen=False, sig=True), [dust_hall], caption=dict(y=0.13),
     note='from behind the island: the brass pen tray in the foreground is empty while he strolls off whistling toward the doors',
     sfx=[dict(f=f, kind='footstep', gain_db=-18) for f in (8, 24, 40)])


# =========================================================== S12 26.75-29.36 "Even worse, when customers accidentally walked off with pens"
LPEN = dict(type='pencil', hand='R', color=[0.06, 0.10, 0.26])
shot('s12', 26.75, 29.36, 'bank_hall', 'Even worse, when customers accidentally walked off with pens',
     cam((0, (-1.95, -3.45, 1.72), (-0.45, -0.55, 1.1), 44), (2.61, (-2.0, -3.5, 1.7), (-0.75, -0.8, 1.05), 44)),
     [dict(id='harold', path=[dict(t=0, pos=[0.3, -0.22], yaw=-92), dict(t=0.75, pos=[0.3, -0.22], yaw=175), dict(t=1.55, pos=[-0.45, -0.25]), dict(t=2.61, pos=[-1.05, -0.65])], props=[LPEN],
           actions=[dict(type='reach', hand='R', target=[0.28, -0.72, TOP + 0.03], t0=-1, t1=0.6, ease=0.25, pose='grip'), dict(type='look', target=[-3.5, -3.0, 1.6], t0=0.6, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='focused'), dict(t=0.7, face='relieved')], talk=[[1.2, 2.4]]),
      dict(id='margaret', path=[dict(t=0, pos=[-0.45, -0.2], yaw=-88), dict(t=0.5, pos=[-0.45, -0.2], yaw=-160), dict(t=1.3, pos=[-1.15, -0.55]), dict(t=2.3, pos=[-1.4, -1.65]), dict(t=2.61, pos=[-1.45, -1.95])],
           props=[LPEN], actions=[dict(type='reach', hand='R', target=[-0.35, -0.72, TOP + 0.03], t0=-1, t1=0.4, ease=0.2, pose='grip'), dict(type='look', target=[-3.0, -6.0, 1.5], t0=0.4, t1=99, ease=0.3)],
           expr=[dict(t=-1, face='focused'), dict(t=0.5, face='smile')]),
      teller_at(-1.4)],
     free_desk(free_pen=False), [dust_hall], caption=dict(y=0.13),
     note='wide over the writing island: two customers finish their slips and wander off toward the doors, each still holding a navy bank pen',
     sfx=[dict(f=f, kind='footstep', gain_db=-20) for f in (20, 36, 52, 68)])

# S13 29.36-31.00 "covered in the bank's logo,"  macro on the cup of logo pens
shot('s13', 29.36, 31.00, 'bank_hall', "covered in the bank's logo,",
     cam((0, (-0.66, -1.16, 1.21), (-0.55, -0.75, 1.14), 30), (1.64, (-0.46, -1.15, 1.22), (-0.55, -0.75, 1.14), 27)),
     [], free_desk(free_pen=False), [dust_desk], caption=dict(y=0.2),
     note='macro arc around the brass cup: every navy pen carries the gold FIRST CITY BANK logo', sfx=[dict(f=4, kind='chime', gain_db=-22)])

# S14 31.00-35.50 "they assumed the pens were free promotional giveaways—which made them take even more."
s14 = 31.0
t_free = word_t('free', s14) - s14; t_more = word_t('even', 34.0) - s14
GR = [0.55, 1.45, 2.3, 3.05, 3.7]                  # grab times
order = [0, 3, 5, 1, 6]
m_act = [dict(type='hold', hand='L', at=[0.06, -0.17, 0.2], t0=0.2, t1=99, ease=0.3), dict(type='bend', angle=8, t0=-1, t1=99, ease=0.01), dict(type='look', target=list(CUP + [0, 0, 0.12]), t0=-1, t1=t_more, ease=0.2),
         dict(type='look', target='camera', t0=t_more - 0.1, t1=99, ease=0.2)]
m_obj = []
for g, k in zip(GR, order):
    n = f'logo_pen_{k}'
    m_act += [dict(type='reach', hand='R', target=f'obj:{n}@0.03,0,0', t0=g - 0.38, t1=g + 0.06, ease=0.18, pose='grip'),
              dict(type='reach', hand='R', target='char:margaret:handL', t0=g + 0.02, t1=g + 0.5, ease=0.18, pose='grip')]
    m_obj.append(dict(name=n, attach=[dict(t0=g, t1=g + 0.42, char='margaret', hand='R'), dict(t0=g + 0.42, t1=99, char='margaret', hand='L')]))
shot('s14', s14, 35.50, 'bank_hall', 'they assumed the pens were free promotional giveaways—which made them take even more.',
     cam((0, (-0.5, -2.4, 1.85), (-0.56, -0.5, 1.2), 38), (4.5, (-0.52, -2.2, 1.82), (-0.56, -0.5, 1.22), 35)),
     [dict(id='margaret', path=[dict(t=0, pos=[-0.6, -0.16], yaw=-90)], actions=m_act,
           expr=[dict(t=-1, face='smile'), dict(t=t_free, face='happy'), dict(t=t_more, face='laugh')], talk=[[t_more, t_more + 0.6]])],
     free_desk(free_pen=False, extra=m_obj), [dust_desk], caption=dict(y=0.14),
     note='she grabs pen after pen from the cup into a growing fistful, delighted; laughs at the camera on "take even more"',
     sfx=[dict(f=int((g + 0.02) * FPS), kind='clack', gain_db=-16) for g in GR])

# S15 35.50-38.20 "So banks tried bolting heavy metal bases to the desks,"  the manager bolts down a cast-iron pen base
BOLT = [[0.16 - 0.048, -0.73 - 0.03, TOP + 0.06], [0.16 + 0.048, -0.73 - 0.03, TOP + 0.06]]
TURNS = [0.55, 0.95, 1.35, 1.75, 2.15]
b_act = [dict(type='bend', angle=18, t0=-1, t1=99, ease=0.01), dict(type='look', target=[0.16, -0.73, TOP], t0=-1, t1=99), dict(type='reach', hand='L', target=[0.3, -0.62, TOP + 0.03], t0=-1, t1=99, ease=0.01, pose='open')]
for i, t in enumerate(TURNS):
    b = BOLT[0] if i < 3 else BOLT[1]
    b_act.append(dict(type='reach', hand='R', target=[b[0] - 0.05, b[1] + 0.05, b[2] + 0.04], t0=t - 0.25, t1=t + 0.02, ease=0.12, pose='grip'))
    b_act.append(dict(type='reach', hand='R', target=[b[0] + 0.05, b[1] + 0.02, b[2] + 0.02], t0=t - 0.02, t1=t + 0.22, ease=0.12, pose='grip'))
shot('s15', 35.50, 38.20, 'bank_hall', 'So banks tried bolting heavy metal bases to the desks,',
     cam((0, (0.88, -2.35, 1.5), (0.16, -0.55, 1.22), 36), (2.7, (0.8, -2.2, 1.48), (0.16, -0.55, 1.22), 33), impulses=[dict(t=t, amp=0.35, decay=0.12) for t in TURNS]),
     [dict(id='manager', path=[dict(t=0, pos=[0.18, -0.22], yaw=-90)], props=[dict(type='tool', hand='R', color=[0.55, 0.56, 0.58], handle=[0.5, 0.52, 0.55])], actions=b_act,
           expr=[dict(t=-1, face='determined')])],
     free_desk(free_pen=False, logo=False, base=True), [dust_desk], caption=dict(y=0.15),
     note='the branch manager, wrench in hand, bolts a heavy cast-iron pen base to the marble',
     sfx=[dict(f=int(t * FPS), kind='clack', gain_db=-10) for t in TURNS])

# S16 38.20-40.32 "but customers just unscrewed the pen caps"  macro: the barrel is twisted off its socketed tip
s16 = 38.2
br = REST('bank_hall', 'base_pen_barrel') if 'bank_hall' in META else dict(loc=[0.16, -0.71, 1.137], rot_deg=[0, -58, 90])
J = np.array(br['loc']); R0 = Rof(br['rot_deg']); DAX = R0[:, 0]
def barrel_key(t):
    th = 900 * min(1, max(0, (t - 0.45) / 1.0)) ** 1.0
    lift = 0.05 * min(1, max(0, (t - 1.35) / 0.3)); away = min(1, max(0, (t - 1.7) / 0.42))
    p = J + DAX * lift + np.array([0.0, 0.12, 0.14]) * (away * away * (3 - 2 * away))
    return key(t, p, eul(Raxis(DAX, -th) @ R0))
shot('s16', s16, 40.32, 'bank_hall', 'but customers just unscrewed the pen caps',
     cam((0, (0.42, -1.12, 1.21), (0.16, -0.72, 1.15), 30), (2.12, (0.38, -1.14, 1.22), (0.16, -0.72, 1.16), 27)),
     [dict(id='harold', path=[dict(t=0, pos=[0.2, -0.2], yaw=-92)],
           actions=[dict(type='reach', hand='R', target='obj:base_pen_barrel@0.115,0,0', t0=0.0, t1=99, ease=0.35, pose='grip'), dict(type='bend', angle=12, t0=-1, t1=99, ease=0.01),
                    dict(type='look', target=[0.16, -0.72, 1.13], t0=-1, t1=99)],
           expr=[dict(t=-1, face='focused'), dict(t=1.7, face='smile')])],
     free_desk(free_pen=False, logo=False, base=True, extra=[dict(name='base_pen_barrel', keys=[barrel_key(f / FPS) for f in range(0, nf(s16, 40.32) + 1, 2)])]),
     [dust_desk], caption=dict(y=0.17),
     note='macro: a hand twists the barrel off the pen whose tip is locked in the bolted socket - the gold logo spins round',
     sfx=[dict(f=int(t * FPS), kind='tick', gain_db=-16) for t in (0.6, 0.85, 1.1, 1.3)] + [dict(f=int(1.4 * FPS), kind='pop', gain_db=-12)])

# S17 40.32-42.45 "and walked off with the ink barrels instead."  wide: he strolls off with the barrel, the manager throws up his arms
shot('s17', 40.32, 42.45, 'bank_hall', 'and walked off with the ink barrels instead.',
     cam((0, (2.7, -4.7, 1.75), (0.6, -0.8, 1.12), 40), (2.13, (2.6, -4.5, 1.72), (0.75, -0.9, 1.12), 38)),
     [dict(id='harold', path=[dict(t=-0.3, pos=[0.28, -0.18]), dict(t=0.7, pos=[1.12, -0.52]), dict(t=1.55, pos=[1.55, -1.55]), dict(t=2.13, pos=[1.75, -2.05])], preroll=True,
           props=[dict(type='rod', hand='R', length=0.12, radius=0.009, color=[0.06, 0.10, 0.26], angle=75, back=0.1)],
           actions=[dict(type='hold', hand='R', at=[0.14, 0.02, 0.36], t0=-1, t1=99, ease=0.01), dict(type='look', target=[2.5, -5.0, 1.6], t0=-1, t1=99)],
           expr=[dict(t=-1, face='happy')], talk=[[0.3, 1.8]]),
      dict(id='manager', path=[dict(t=0, pos=[-0.32, -0.24], yaw=-60)],
           actions=[dict(type='look', target='char:harold:head', t0=-1, t1=99), dict(type='gesture', kind='arms_out', hand='both', t0=0.45, t1=99, ease=0.25)],
           expr=[dict(t=-1, face='surprised'), dict(t=0.6, face='angry')])],
     free_desk(free_pen=False, logo=False, base=True, extra=hide('bank_hall', ['base_pen_barrel'])), [dust_hall], caption=dict(y=0.14),
     note='he strolls off whistling, the bare ink barrel held up like a prize; behind him the manager throws his arms out',
     sfx=[dict(f=f, kind='footstep', gain_db=-20) for f in (10, 26, 42)])

# S19 45.90-47.95 "so the pen couldn't leave a two-foot radius."  high angle: he walks off, the chain snaps taut; the 2-ft circle appears
s19 = 45.9; d19 = 47.95 - s19
RAD = 0.585
def clamp(B):
    v = np.asarray(B, float) - EYE; L = np.linalg.norm(v); return EYE + v * min(1.0, RAD / L)
D_WRITE = np.array([0.25, -0.5, -0.82]); D_WRITE /= np.linalg.norm(D_WRITE)
TIP0 = np.array([0.04, -0.73, TOP + 0.001])
def pen19(t):
    """tip path: writing wiggle, then carried off with his hand toward his walk direction (east/north), clamped by the chain"""
    if t < 0.35:
        tip = TIP0 + [-0.03 * t / 0.35, 0.004 * math.sin(t * 40), 0]; d = D_WRITE
    else:
        u = min(1, (t - 0.35) / 0.55); u = u * u * (3 - 2 * u)
        tip = (TIP0 + [-0.03, 0, 0]) * (1 - u) + np.array([0.55, 0.05, 1.02]) * u
        d = D_WRITE * (1 - u) + np.array([-0.1, -0.25, -0.96]) * u; d /= np.linalg.norm(d)
    tail = tip - d * PEN_L
    tail = clamp(tail)
    return tail, d
f19 = nf(s19, 47.95)
sim19 = chain_run(lambda t: pen19(t)[0], f19 + 1)
pk19 = [pen_key(f / FPS, *pen19(f / FPS)) for f in range(f19 + 1)]
t_taut = next((f / FPS for f in range(f19 + 1) if np.linalg.norm(pen19(f / FPS)[0] - EYE) > RAD - 1e-3), 0.8)
t_rad = word_t('two', s19) - s19
ring = [hidden('bank_hall', 'radius_ring', 0), hidden('bank_hall', 'radius_ring', t_rad - 0.05), rest_key('bank_hall', 'radius_ring', t_rad + 0.25, scale=1.0)]
shot('s19', s19, 47.95, 'bank_hall', "so the pen couldn't leave a two-foot radius.",
     cam((0, (0.12, -2.05, 2.05), (0.4, -0.5, 1.15), 48), (d19, (0.14, -1.98, 2.02), (0.4, -0.5, 1.15), 46), impulses=[dict(t=t_taut, amp=0.5, decay=0.15)]),
     [dict(id='harold', path=[dict(t=0, pos=list(HAR), yaw=-92), dict(t=0.4, pos=list(HAR), yaw=-92), dict(t=0.95, pos=[0.34, -0.12], yaw=10, stop=True), dict(t=d19, pos=[0.34, -0.12], yaw=10)],
           actions=[dict(type='reach', hand='R', target='obj:chained_pen@0.1,0,0', t0=-1, t1=99, ease=0.01, pose='grip'), dict(type='look', target=list(SLIP), t0=-1, t1=0.4, ease=0.2),
                    dict(type='look', target=[1.0, 3.0, 1.5], t0=0.4, t1=t_taut + 0.15, ease=0.2), dict(type='look', target='obj:chained_pen', t0=t_taut + 0.1, t1=99, ease=0.2)],
           expr=[dict(t=-1, face='focused'), dict(t=0.45, face='relieved'), dict(t=t_taut + 0.05, face='surprised')])],
     CS.seg_keys(sim19, FPS) + [dict(name='chained_pen', keys=pk19), dict(name='anchor', keys=[rest_key('bank_hall', 'anchor', 0)]), dict(name='radius_ring', keys=ring)]
     + hide('bank_hall', ['free_pen'] + LOGO + BASE + SIG), [dust_desk], caption=dict(y=0.12),
     note='high angle over the island: he writes, turns to go - the bead chain snaps taut; a dashed 2-FT circle rings the anchor',
     sfx=[dict(f=int(t_taut * FPS), kind='clack', gain_db=-9), dict(f=int((t_rad + 0.05) * FPS), kind='chime', gain_db=-16)])

# S20 47.95-51.62 "Which means that little metal chain isn't there to stop bank robbers—"  macro along the chain, rack up to the vault
shot('s20', 47.95, 51.62, 'bank_hall', "Which means that little metal chain isn't there to stop bank robbers—",
     cam((0, (0.06, -1.0, 1.105), (0.15, -0.68, 1.066), 32), (1.6, (0.3, -1.08, 1.11), (0.4, -0.77, 1.075), 32), (3.67, (0.42, -1.3, 1.2), (0.2, 3.0, 1.25), 44)),
     [guard_post(actions=[dict(type='look', target='camera', t0=2.2, t1=99, ease=0.4)], expr=[dict(t=-1, face='determined')])], chained_desk(), [dust_desk, dust_hall], caption=dict(y=0.82),
     note='macro glides along the bead chain to the anchor, then racks up to the vault and the guard far behind',
     sfx=[dict(f=int(2.3 * FPS), kind='whoosh', gain_db=-18)])

# S22 54.00-55.95 "from your own subconscious."  his hand drifts to his pocket again - the chain stops it
s22 = 54.0; d22 = 55.95 - s22
H22 = [0.22, -0.22]
POCK22 = np.array([H22[0] - 0.17, H22[1] + 0.02, 0.92])
def pen22(t):
    if t < 0.3:
        tip = TIP0 + [0.02 - 0.02 * t / 0.3, 0.003 * math.sin(t * 40), 0]; d = D_WRITE
    else:
        u = min(1, (t - 0.3) / 0.6); u = u * u * (3 - 2 * u)
        tip = TIP0 * (1 - u) + (POCK22 + [0, -0.02, -0.03]) * u; d = D_WRITE * (1 - u) + np.array([0.05, -0.15, -0.99]) * u; d /= np.linalg.norm(d)
    return clamp(tip - d * PEN_L), d
f22 = nf(s22, 55.95)
sim22 = chain_run(lambda t: pen22(t)[0], f22 + 1)
t_t22 = next((f / FPS for f in range(f22 + 1) if np.linalg.norm(pen22(f / FPS)[0] - EYE) > RAD - 1e-3), 0.8)
shot('s22', s22, 55.95, 'bank_hall', 'from your own subconscious.',
     cam((0, (0.32, -1.85, 1.62), (0.18, -0.45, 1.14), 40), (d22, (0.31, -1.74, 1.6), (0.18, -0.45, 1.15), 37), impulses=[dict(t=t_t22, amp=0.4, decay=0.15)]),
     [dict(id='harold', path=[dict(t=0, pos=list(H22), yaw=-92)],
           actions=[dict(type='reach', hand='R', target='obj:chained_pen@0.1,0,0', t0=-1, t1=99, ease=0.01, pose='grip'), dict(type='look', target=[-1.4, -1.8, 2.7], t0=-1, t1=t_t22, ease=0.3),
                    dict(type='look', target='obj:chained_pen', t0=t_t22, t1=t_t22 + 0.55, ease=0.2), dict(type='look', target='camera', t0=t_t22 + 0.5, t1=99, ease=0.25)],
           expr=[dict(t=-1, face='relieved'), dict(t=t_t22 + 0.05, face='surprised'), dict(t=t_t22 + 0.6, face='awkward')], blinks=[0.3])],
     CS.seg_keys(sim22, FPS) + [dict(name='chained_pen', keys=[pen_key(f / FPS, *pen22(f / FPS)) for f in range(f22 + 1)]), dict(name='anchor', keys=[rest_key('bank_hall', 'anchor', 0)])]
     + hide('bank_hall', ['free_pen', 'radius_ring'] + LOGO + BASE + SIG), [dust_desk], caption=dict(y=0.14),
     note='his hand drifts toward his pocket with the pen again - the chain jerks it to a stop; he looks down, then gives the camera an awkward grin',
     sfx=[dict(f=int(t_t22 * FPS), kind='clack', gain_db=-9)])

# =========================================================== stockroom (1962 back office)
BOXES = [f'box_{k}' for k in range(14)]
CALP = [f'cal_page_{k}' for k in range(4)]
def cal_flip(n, t0, dur=0.45):
    r = REST('stockroom', n); R0 = Rof(r['rot_deg']); ks = [key(0, r['loc'], r['rot_deg'])]
    for i in range(0, 7):
        u = i / 6; th = 165 * (u * u * (3 - 2 * u))
        ks.append(key(t0 + u * dur, r['loc'], eul(Ry(th) @ R0), 1.0))
    ks.append(key(t0 + dur + 0.03, r['loc'], eul(Ry(165) @ R0), 0.001))
    return dict(name=n, keys=ks)
def pop_out(n, t):
    return dict(name=n, keys=[rest_key('stockroom', n, 0), rest_key('stockroom', n, t), rest_key('stockroom', n, t + 0.1, scale=0.001)])
stock_rest = lambda: at_rest('stockroom', BOXES + CALP + ['crimp_pen', 'pliers_a', 'pliers_b']) + hide('stockroom', ['ledger_ok']) + at_rest('stockroom', ['ledger_over'])
def stock(extra):
    names = {x['name'] for x in extra}; return [x for x in stock_rest() if x['name'] not in names] + list(extra)
dust_room = dict(type='dust', box=[-2.4, 2.4, -2.0, 2.0, 0.4, 2.6], count=220, strength=0.9, ambient=0.05)

# S11 22.40-26.75 "In the 1960s, branches were burning through thousands of pens every single week."
s11 = 22.40; t_burn = word_t('burning', s11) - s11; t_week = word_t('every', s11) - s11
gone = [13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2]
vt = list(np.linspace(t_burn + 0.1, 4.15, len(gone)) ** 1.0)
shot('s11', s11, 26.75, 'stockroom', 'In the 1960s, branches were burning through thousands of pens every single week.',
     cam((0, (1.55, -0.15, 1.66), (2.6, 0.72, 1.6), 40), (1.55, (1.5, -0.25, 1.62), (2.6, 0.72, 1.58), 38), (2.6, (1.4, -1.0, 1.58), (0.4, 2.0, 1.25), 44),
         (4.35, (1.3, -1.15, 1.56), (0.2, 2.0, 1.22), 44)),
     [],
     stock([cal_flip(CALP[k], 0.35 + 0.42 * k) for k in range(3)] + [pop_out(f'box_{b}', t) for b, t in zip(gone, vt)]),
     [dust_room], grade=dict(saturation=0.92, warmth=0.06), transition=dict(type='dissolve', dur=0.35), caption=dict(y=0.17),
     note='1962 stockroom: the wall calendar flips January-February-March, then the camera swings to the shelf where the pen cartons vanish one after another',
     sfx=[dict(f=int((0.35 + 0.42 * k) * FPS), kind='paper', gain_db=-14) for k in range(3)] + [dict(f=int(t * FPS), kind='tick', gain_db=-18) for t in vt])

# S18 42.45-45.90 "Finally, they started crimping thin bead chains directly into the plastic body"
s18 = 42.45; d18 = 45.90 - s18
t_cr = word_t('crimping', s18) - s18; t_dir = word_t('directly', s18) - s18
FER = np.array([0.914, -1.02, 0.951])
PD = np.array([-0.96, 0.0, -0.28]); PD /= np.linalg.norm(PD)
PIV = FER - PD * 0.041
RB = basis(PD)
def plier_keys(half, sgn):
    ks = []
    for f in range(0, nf(s18, 45.90) + 1, 1):
        t = f / FPS; th = 13.0
        for tc in (t_cr, t_dir):
            if tc - 0.15 <= t <= tc + 0.45:
                u = (t - (tc - 0.15)) / 0.6; th = 13.0 - 11.5 * math.sin(math.pi * min(1, u)) ** 0.6
        ks.append(key(t, PIV + np.array([0, 0, 0.0015 * (13 - th) / 11.5]), eul(RB @ Rz(sgn * th))))
    return dict(name=half, keys=ks)
t_split = 44.30 - s18
man18 = lambda: dict(id='manager', path=[dict(t=0, pos=[0.88, -1.6], yaw=90)],
           actions=[dict(type='reach', hand='R', target='obj:pliers_a@-0.11,0.0,0', t0=-1, t1=99, ease=0.01, pose='grip'), dict(type='reach', hand='L', target=[0.85, -1.02, 0.97], t0=-1, t1=99, ease=0.01, pose='grip'),
                    dict(type='bend', angle=16, t0=-1, t1=99, ease=0.01), dict(type='look', target=list(FER), t0=-1, t1=99)],
           expr=[dict(t=-1, face='focused'), dict(t=t_dir - t_split + 0.6, face='smile')])
def shift(o, dt):
    return dict(o, keys=[dict(k, t=round(k['t'] - dt, 4)) for k in o['keys'] if k['t'] >= dt - 1e-6])
pa18, pb18 = plier_keys('pliers_a', 1), plier_keys('pliers_b', -1)
shot('s18', s18, 44.30, 'stockroom', 'Finally, they started crimping thin bead chains',
     cam((0, (1.04, -0.8, 1.13), (0.905, -1.02, 0.955), 32), (t_split, (1.0, -0.82, 1.1), (0.905, -1.02, 0.955), 27), impulses=[dict(t=t_cr + 0.12, amp=0.4, decay=0.15)]),
     [], stock([pa18, pb18]), [dust_room], grade=dict(saturation=0.92, warmth=0.06), caption=dict(y=0.16),
     note='macro on the workbench: crimping pliers bite the brass ferrule, locking the bead chain from the spool into the pen',
     sfx=[dict(f=int((t_cr + 0.1) * FPS), kind='clack', gain_db=-9), dict(f=int((t_cr + 0.15) * FPS), kind='click', gain_db=-12)])
shot('s18b', 44.30, 45.90, 'stockroom', 'directly into the plastic body',
     cam((0, (2.45, 0.35, 1.8), (0.9, -1.2, 1.08), 34), (45.90 - 44.30, (2.35, 0.25, 1.76), (0.9, -1.2, 1.08), 32), impulses=[dict(t=t_dir - t_split + 0.12, amp=0.4, decay=0.15)]),
     [man18()], stock([shift(pa18, t_split), shift(pb18, t_split)]), [dust_room], grade=dict(saturation=0.92, warmth=0.06), caption=dict(y=0.14),
     note='wider: the branch manager squeezes the pliers again at his workbench, satisfied',
     sfx=[dict(f=int((t_dir - t_split + 0.1) * FPS), kind='clack', gain_db=-9)])

# S21 51.62-54.00 "it's just there to protect the branch's stationery budget"  stamping ON BUDGET, shelves full again
s21 = 51.62; t_bud = word_t('budget', s21) - s21
LGP = np.array(REST('stockroom', 'ledger_over')['loc']) if 'stockroom' in META else np.array([-1.237, -0.65, 0.78])
shot('s21', s21, 54.00, 'stockroom', "it's just there to protect the branch's stationery budget",
     cam((0, (-1.65, -2.2, 1.62), (-1.1, -0.35, 1.12), 40), (2.38, (-1.62, -2.05, 1.6), (-1.1, -0.35, 1.13), 37), impulses=[dict(t=t_bud, amp=0.6, decay=0.15)]),
     [dict(id='manager', path=[dict(t=0, pos=[-0.92, -0.02], yaw=-110)], props=[dict(type='rod', hand='R', length=0.075, radius=0.02, color=[0.42, 0.16, 0.1], angle=-70, back=0.5)],
           actions=[dict(type='reach', hand='R', target=[LGP[0], LGP[1], LGP[2] + 0.22], t0=0.6, t1=t_bud - 0.12, ease=0.3, pose='fist'),
                    dict(type='reach', hand='R', target=[LGP[0], LGP[1], LGP[2] + 0.07], t0=t_bud - 0.16, t1=t_bud + 0.3, ease=0.08, pose='fist'),
                    dict(type='bend', angle=14, t0=0.5, t1=99, ease=0.3), dict(type='look', target='camera', t0=-1, t1=0.7, ease=0.2), dict(type='look', target=list(LGP), t0=0.6, t1=99, ease=0.25)],
           expr=[dict(t=-1, face='relieved'), dict(t=t_bud, face='happy')])],
     stock([dict(name='ledger_over', keys=[rest_key('stockroom', 'ledger_over', 0), rest_key('stockroom', 'ledger_over', t_bud), rest_key('stockroom', 'ledger_over', t_bud + 0.04, scale=0.001)]),
            dict(name='ledger_ok', keys=[hidden('stockroom', 'ledger_ok', 0), hidden('stockroom', 'ledger_ok', t_bud), rest_key('stockroom', 'ledger_ok', t_bud + 0.04)])]),
     [dust_room], grade=dict(saturation=0.92, warmth=0.06), caption=dict(y=0.14),
     note='the manager, shelves full again behind him, rubber-stamps the stationery ledger: OVER BUDGET becomes ON BUDGET',
     sfx=[dict(f=int(t_bud * FPS), kind='thud', gain_db=-8)])

# ==================================================================================================== output
SH.sort(key=lambda s: s['start'])
plan = dict(fps=FPS, width=720, height=1280, output=[1080, 1920], fade_in=0, fade_out=14, title='Why Banks Chain Their Pens', captions=dict(style='video_007'),
            music=dict(file='audio/music.mp3', gain_db=0), shots=SH)
json.dump(plan, open(os.path.join(HERE, 'shots.json'), 'w'), indent=1)
L = ['# video_007 shot breakdown', '', 'Generated by make_shots.py from the VO timing (analysis/vo_analysis.json). Coordinates are Blender metres of each environment.', '',
     '| shot | start–end (s) | env | narration | framing / action | camera | characters | sfx | caption y |', '|---|---|---|---|---|---|---|---|---|']
for s in SH:
    c = s['camera']['keys']; mv = 'static' if len(c) == 1 else ('push-in' if c[-1]['fov'] < c[0]['fov'] else 'move')
    L.append(f"| {s['id']} | {s['start']:.2f}–{s['end']:.2f} | {s['env']} | {s['narration']} | {s['note']} | fov {c[0]['fov']}→{c[-1]['fov']}, {mv} | "
             f"{', '.join(ch.get('design', ch['id']) for ch in s['characters']) or '—'} | {', '.join(x['kind'] for x in s['sfx']) or '—'} | {s['caption']['y']} |")
open(os.path.join(HERE, 'shot_breakdown.md'), 'w').write('\n'.join(L) + '\n')
print(len(SH), 'shots', sum(round((s['end'] - s['start']) * 30) for s in SH), 'frames')
