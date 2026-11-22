"""Generates storyboard/shots.json + shot_breakdown.md for video_004 "The Elephant on the Bridge" (timings from analysis/).
Run: python3 make_shots.py   (reads each environment's bake/scene_meta.json for DYNAMIC rest transforms when available)."""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(HERE)
ENVS = ('river', 'deck', 'office', 'creek')
META = {e: json.load(open(os.path.join(P, 'environments', e, 'bake', 'scene_meta.json'))) for e in ENVS if os.path.exists(os.path.join(P, 'environments', e, 'bake', 'scene_meta.json'))}
VO = json.load(open(os.path.join(P, 'analysis', 'vo_analysis.json')))
def word_t(w, after=0.0):
    for x in VO['words']:
        if x['start'] >= after - 1e-6 and x['w'].strip('".,—!?:').lower().startswith(w.lower()): return x['start']
    raise KeyError(w)
def REST(env, n, default=None):
    try: return META[env]['dynamic_rest_blender'][n]
    except KeyError: return default or dict(loc=[0, 0, 0], rot_deg=[0, 0, 0], scale=[1, 1, 1])
def key(t, pos, rot, scale=1.0): return dict(t=round(t, 4), pos=[round(float(v), 4) for v in pos], rot=[round(float(v), 3) for v in rot], scale=scale)
def rest_key(env, n, t, dpos=(0, 0, 0), drot=(0, 0, 0), scale=None):
    r = REST(env, n); return key(t, [a + b for a, b in zip(r['loc'], dpos)], [a + b for a, b in zip(r['rot_deg'], drot)], r['scale'][0] if scale is None else scale)
def hidden(env, n, t=0): return rest_key(env, n, t, scale=0.001)
cam = lambda *ks, **kw: dict(keys=[dict(t=k[0], pos=list(k[1]), target=list(k[2]), fov=k[3]) for k in ks], **kw)
yaw_to = lambda a, b: round(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), 1)

# ---------------------------------------------------------------- sound: music bed (audio/music.mp3) + per-shot SFX on the visible action frames
def footfalls(path, height=2.75, species='elephant', dur=3.0, fps=30, phase=(0, 0.25, 0.5, 0.75)):
    """Frames (inside the shot) where a foot lands — mirrors quadruped2d.js (gait planned in distance: lands when arc/S + phase wraps)."""
    ref, stride = {'elephant': (2.8, 1.75), 'horse': (1.6, 1.45)}[species]; S = stride * height / ref
    ks = sorted(path, key=lambda k: k['t'])
    def ease(u, k): return u if k in (None, 'linear') else u * u if k == 'in' else 1 - (1 - u) ** 2 if k == 'out' else u * u * (3 - 2 * u)
    def pos(t):
        if t <= ks[0]['t']: return ks[0]['pos']
        for a, b in zip(ks[:-1], ks[1:]):
            if t <= b['t']:
                u = ease((t - a['t']) / max(b['t'] - a['t'], 1e-6), a.get('ease')); return [a['pos'][i] + (b['pos'][i] - a['pos'][i]) * u for i in (0, 1)]
        return ks[-1]['pos']
    t0 = min(0.0, ks[0]['t']); arc = 0.0; prev = pos(t0); out = []; t = t0; last = None
    while t <= dur + 1e-6:
        q = pos(t); arc += math.hypot(q[0] - prev[0], q[1] - prev[1]); prev = q
        cur = [math.floor(arc / S + ph) for ph in phase]
        if last is not None and t >= 0 and any(c != l for c, l in zip(cur, last)): out.append(int(round(t * fps)))
        last = cur; t += 1 / fps
    return out
def fx(f, kind, gain=-10, pan=0.0, pitch=1.0, **params):
    e = dict(f=max(0, int(f)), kind=kind, gain_db=gain, pan=pan, pitch=pitch)
    if params: e['params'] = params
    return e

SH = []
EXPO = {'river': 1.0, 'deck': 1.0, 'office': 1.0, 'creek': 1.0}
def shot(id, start, end, env, words, camera, chars=(), objects=(), effects=(), grade=None, transition=None, note='', hide=(), caption=0.8, state='default', extra=None):
    for ch in chars:
        for a in ch.get('actions', []):
            if abs(a.get('t1', 0) - (end - start)) < 1e-6: a['t1'] = 99
    g = dict(exposure=EXPO[env], vignette=0.28); g.update(grade or {})
    if env in ('river', 'deck', 'creek'): camera.setdefault('far', 4000)          # sky domes are 600-2600 m away
    s = dict(id=id, start=round(start, 3), end=round(end, 3), env=env, state=state, narration=words, camera=camera, characters=list(chars), objects=list(objects),
             effects=list(effects), grade=g, note=note, caption=dict(y=caption))
    if transition: s['transition_in'] = transition
    if hide: s['hide'] = list(hide)
    s.update(extra or {}); SH.append(s)
def C(id, path, design=None, **kw):
    d = dict(id=id, design=design or id, path=path); d.update(kw); return d
A = lambda type, t0=-1, t1=99, **kw: dict(type=type, t0=t0, t1=t1, **kw)
E = lambda *pairs: [dict(t=t, face=f) for t, f in pairs]

# ---------------------------------------------------------------- environment anchors
GATE = 'gate_bar'
gate_down = lambda: dict(name=GATE, keys=[rest_key('deck', GATE, 0)])
gate_up = lambda: dict(name=GATE, keys=[rest_key('deck', GATE, 0, drot=(82, 0, 0))])
CROWD_PLAZA = ['crowd_a', 'crowd_b', 'crowd_c', 'crowd_d']
RIVER_DAY_HIDE = ['sky_gold', 'crowdr_*']
dust_deck = dict(type='dust', box=[-8, 14, -6, 6, 0.2, 4.0], count=160, strength=0.5, ambient=0.03)
CX, CY = -6.2, -2.4                     # carriage
LV = (30.0, -6.05)                      # surveyor's level

# S01 0.00-4.50 river: aerial over the Mississippi toward the new steel arch bridge, steamboat heading upstream
shot('s01', 0.0, 4.50, 'river', 'After spending years building the first giant steel arch bridge across the Mississippi River,',
     cam((0, (150, -100, 31), (-120, 0, 15), 44), (4.5, (134, -86, 28.5), (-120, 0, 16.5), 42), near=0.5, far=4000),
     objects=[dict(name='boat_moving', keys=[rest_key('river', 'boat_moving', 0, dpos=(0, -12, 0)), rest_key('river', 'boat_moving', 4.5, dpos=(0, 6, 0))])],
     hide=RIVER_DAY_HIDE, caption=0.84, note='establishing aerial from downstream: three steel arches on stone piers, St. Louis levee and warehouses, a sternwheel packet below')

# S02 4.50-7.20 deck: the engineer at the closed gate stops a carriage
shot('s02', 4.50, 7.20, 'deck', 'the engineer refused to let a single carriage cross—',
     cam((0, (8.6, 0.4, 1.95), (-6.0, -2.6, 1.55), 40), (2.7, (8.2, 0.3, 1.93), (-6.0, -2.6, 1.55), 38)),
     [C('engineer', [dict(t=0, pos=[4.3, -0.15], yaw=195)], actions=[A('reach', hand='R', target=[3.86, 0.18, 1.86], pose='open', t0=-1, ease=0.3), A('shake', t0=0.55, t1=1.4, ease=0.15), A('look', target='char:horse:head')],
        expr=E((-1, 'determined')), talk=[[0.5, 1.6]]),
      C('horse', [dict(t=0, pos=[-1.25, CY], yaw=0)], actions=[A('nod', t0=1.2, t1=1.9, ease=0.2), A('look', target=[4.3, -0.15, 1.6], t0=0.2)]),
      C('driver', [dict(t=0, pos=[CX + 0.5, CY], yaw=0)], design='cit_e', actions=[A('sit', seat=[CX + 0.52, CY, 1.53], feet=[CX + 1.05, CY, 0.98]), A('gesture', kind='shrug', hand='both', t0=1.1, t1=2.4, ease=0.3)],
        expr=E((-1, 'surprised'), (1.0, 'impatient')))],
     [gate_down()] + [dict(name=n, keys=[hidden('deck', n)]) for n in CROWD_PLAZA], [dust_deck], caption=0.15, hide=['crowd_run_*'],
     note='over the engineer\'s shoulder: horse and carriage halted at the striped barrier; the engineer behind it, palm raised, shaking his head')

# S03 7.20-9.77 deck: a circus elephant arrives with its handler
t_ele = word_t('elephant', 7.2) - 7.20
shot('s03', 7.20, 9.77, 'deck', 'until he rented a circus elephant to march over first.',
     cam((0, (8.4, -1.2, 2.0), (-8.0, 2.2, 1.9), 38), (2.57, (8.0, -1.1, 2.0), (-8.0, 2.2, 1.95), 36)),
     [C('elephant', [dict(t=-2.0, pos=[-13.6, 2.6]), dict(t=2.2, pos=[-7.4, 2.6], ease='out'), dict(t=2.57, pos=[-7.4, 2.6], yaw=0)], preroll=True,
        actions=[A('ears', t0=1.6, t1=2.6), A('trunk', pose='curl', t0=1.9, t1=2.57, ease=0.4)], expr=E((-1, 'calm'), (1.8, 'happy'))),
      C('handler', [dict(t=-2.0, pos=[-12.0, 4.3]), dict(t=2.1, pos=[-5.8, 4.2], ease='out'), dict(t=2.57, pos=[-5.8, 4.2], yaw=0)], preroll=True,
        props=[dict(type='rod', hand='R')], expr=E((-1, 'smile'))),
      C('engineer', [dict(t=0, pos=[4.3, -0.75], yaw=180)], actions=[A('gesture', kind='present', hand='R', t0=t_ele - 0.4, ease=0.4), A('look', target='char:elephant:head', t0=0.3)],
        expr=E((-1, 'smile'))),
      C('horse', [dict(t=0, pos=[-1.25, CY], yaw=0)], actions=[A('look', target='char:elephant:head', t0=1.0)])],
     [gate_down()] + [dict(name=n, keys=[hidden('deck', n)]) for n in CROWD_PLAZA], [dust_deck], caption=0.82, hide=['crowd_run_*'],
     note='over the engineer behind the gate: the red-blanketed circus elephant ambles up the street with its handler; the horse turns to look')

# S04 9.77-13.19 office: officials accuse the engineer of stalling
shot('s04', 9.77, 13.19, 'office', 'City officials thought he was stalling because the bridge was unstable.',
     cam((0, (2.0, -3.25, 1.95), (0.25, 1.4, 1.3), 46), (3.42, (1.8, -3.05, 1.92), (0.25, 1.4, 1.33), 43)),
     [C('mayor', [dict(t=0, pos=[-0.55, 1.5], yaw=-80)], actions=[A('point', hand='R', target='char:engineer:head', t0=0.2, ease=0.3), A('look', target='char:engineer:head')],
        expr=E((-1, 'angry')), talk=[[0.3, 1.7], [2.1, 3.2]]),
      C('councilman', [dict(t=0, pos=[1.05, 1.9], yaw=-105)], actions=[A('gesture', kind='cross', hand='both'), A('look', target='char:engineer:head'), A('shake', t0=1.8, t1=2.6)],
        expr=E((-1, 'impatient'))),
      C('engineer', [dict(t=0, pos=[0.05, -1.3], yaw=80)], actions=[A('gesture', kind='explain', hand='R', t0=1.5, t1=3.0, ease=0.35), A('look', target='char:mayor:head')],
        expr=E((-1, 'determined')))],
     [dict(name='news_table', keys=[hidden('office', 'news_table')])], caption=0.86,
     note='over the engineer\'s shoulder across the drawing-strewn table: the portly official jabs a finger, the councilman folds his arms')

# S05 13.19-15.95 office: the newspaper slaps onto the table; push in on the headline
shot('s05', 13.19, 15.95, 'office', 'One newspaper mocked him on the front page, asking',
     cam((0, (0.25, -0.78, 1.98), (0.25, 0.1, 0.78), 46), (2.76, (0.25, -0.58, 1.72), (0.25, 0.1, 0.78), 44)),
     objects=[dict(name='news_table', keys=[rest_key('office', 'news_table', 0, dpos=(0.5, 0.9, 0.5), drot=(-40, 10, 35)), rest_key('office', 'news_table', 0.32, dpos=(0.03, 0.02, 0.01), drot=(0, 0, 4)),
                                            rest_key('office', 'news_table', 0.45), rest_key('office', 'news_table', 2.76)])],
     caption=0.88, note='top-down on the table: the Riverfront Gazette lands on the bridge drawing, the camera pushes in to "A ZOO ANIMAL TO CHECK HIS MATH?"')
SH[-1]['camera']['impulses'] = [dict(t=0.34, amp=0.8, decay=0.2)]

# S06 15.95-18.74 office: the engineer at the drafting table, calculations vs. the newspaper
shot('s06', 15.95, 18.74, 'office', 'why a modern engineer needed a zoo animal to inspect his math.',
     cam((0, (4.28, -0.15, 1.5), (2.72, -2.2, 1.35), 42), (2.79, (4.24, -0.3, 1.5), (2.72, -2.2, 1.42), 38)),
     [C('engineer', [dict(t=0, pos=[2.72, -2.25], yaw=0)], actions=[A('look', target=[3.3, -2.25, 1.0], t1=1.3), A('look', target=[2.35, -2.1, 0.8], t0=1.3, t1=2.2, ease=0.3),
                                                                A('bend', angle=10), A('press', hand='R', target=[3.28, -2.2, 1.04], t0=0.3, t1=1.4, times=[0.7, 1.05]), A('gesture', kind='hips', hand='L', t0=1.8, ease=0.4)],
        expr=E((-1, 'focused'), (1.4, 'awkward'), (2.2, 'determined')))],
     caption=0.13, note='side light from the window: he taps his stress figures, glances at the mocking paper on the side table, sets his jaw')

# S07 18.74-22.00 river: under the centre span, looking up at the steel tube arches
shot('s07', 18.74, 22.00, 'river', 'You see, steel had never been used to build a bridge that huge before,',
     cam((0, (-71.0, -15.5, 2.6), (-20, 3, 21), 56), (3.26, (-66.0, -17.0, 2.4), (-12, 3, 22), 54), near=0.3, far=4000),
     hide=RIVER_DAY_HIDE, caption=0.86, note='from a skiff\'s height under the 520-ft centre span: four ribs of steel tubes, lacing and posts against the sky; slow lateral glide')

# S08 22.00-25.50 deck: the crowd at the entrance, terrified
shot('s08', 22.00, 25.50, 'deck', 'and the entire city was terrified the spindly metal arches',
     cam((0, (10.0, 3.4, 1.9), (-3.0, -0.3, 1.4), 38), (3.5, (9.2, 3.1, 1.85), (-3.0, -0.3, 1.45), 34)),
     [C('cit_b', [dict(t=0, pos=[-2.1, -1.4], yaw=8)], actions=[A('gesture', kind='cross', hand='both'), A('look', target=[20, 0, -6])], expr=E((-1, 'worried'))),
      C('cit_a', [dict(t=0, pos=[-2.6, 1.0], yaw=-5)], actions=[A('point', hand='R', target=[30, -2, -8], t0=0.6, ease=0.3), A('look', target=[30, -2, -6])], expr=E((-1, 'worried'), (0.7, 'afraid')), talk=[[0.8, 1.9]]),
      C('cit_c', [dict(t=0, pos=[-3.6, 2.0], yaw=-15)], actions=[A('look', target=[20, 2, -5])], expr=E((-1, 'worried'))),
      C('cit_d', [dict(t=0, pos=[-3.4, -2.4], yaw=15)], actions=[A('gesture', kind='hand_up', hand='R', t0=1.4, ease=0.3), A('look', target=[20, -3, -6])], expr=E((-1, 'afraid'))),
      C('cit_f', [dict(t=0, pos=[-1.9, 1.8], yaw=-10)], actions=[A('look', target='char:cit_a:head', t1=1.2), A('look', target=[20, 0, -6], t0=1.2)], expr=E((-1, 'surprised'), (1.3, 'worried')))],
     [gate_down()], [dust_deck], caption=0.86, hide=['crowd_run_*'], note='from the empty deck back at the entrance: citizens crowd the barrier, pointing down at the arches, afraid')

# S09 25.50-27.80 deck: vertigo look over the railing down to the river
t_snap = word_t('snap', 25.5) - 25.50
shot('s09', 25.50, 27.80, 'river', 'would snap and dump everyone into the river.',
     cam((0, (-246.0, -40.0, 3.4), (-172.0, 0.0, 21.0), 50), (1.0, (-245.0, -39.0, 3.3), (-170.0, 0.0, 17.0), 52), (2.3, (-243.5, -38.0, 3.0), (-178.0, -6.0, 1.0), 56), shake=0.3,
         impulses=[dict(t=t_snap, amp=1.4, decay=0.35)], near=0.3, far=4000),
     grade=dict(vignette=0.45), caption=0.14, hide=RIVER_DAY_HIDE, note='from the levee under the west span: the thin steel ribs high overhead, a lurch on "snap", the view drops to the brown river')

# S10 27.80-29.45 deck: load tests — wagons of stone, the engineer at his level
shot('s10', 27.80, 29.45, 'deck', 'No matter how many load tests he ran,',
     cam((0, (25.6, -6.9, 1.7), (36.0, -3.2, 1.2), 46), (1.65, (26.0, -6.8, 1.7), (36.0, -3.2, 1.25), 44)),
     [C('engineer', [dict(t=0, pos=[29.28, -6.05], yaw=0)], actions=[A('look', target=[LV[0] + 0.4, LV[1], 1.47]), A('bend', angle=14), A('reach', hand='R', target=[LV[0] - 0.05, LV[1] - 0.06, 1.41], pose='grip'),
                                                                A('reach', hand='L', target=[LV[0] - 0.22, LV[1] + 0.05, 1.5], pose='grip')], expr=E((-1, 'focused')))],
     [gate_down()], [dict(dust_deck, box=[22, 50, -7, 7, 0.2, 4])], caption=0.85, hide=['crowd_*'], extra=dict(ground_height=0.2), note='on the deck: two wagons heaped with stone, the levelling staff beyond; the engineer bent to the eyepiece of his level')

# S11 29.45-31.23 deck: nobody dares to step onto the deck
shot('s11', 29.45, 31.23, 'deck', 'nobody dared step onto the deck.',
     cam((0, (4.9, 0.9, 0.42), (-2.0, 0.2, 1.35), 50), (1.78, (4.6, 0.85, 0.42), (-2.0, 0.2, 1.4), 48)),
     [C('cit_c', [dict(t=0, pos=[-0.75, 0.25], yaw=0), dict(t=0.55, pos=[-0.15, 0.25], stop=True), dict(t=0.75, pos=[-0.15, 0.25], face=0), dict(t=1.35, pos=[-0.85, 0.25], face=0, stop=True)],
        actions=[A('look', target=[3.0, 0.2, 0.0], t0=0.0)], expr=E((-1, 'worried'), (0.6, 'afraid'))),
      C('cit_a', [dict(t=0, pos=[-1.4, -1.5], yaw=5)], actions=[A('gesture', kind='cross', hand='both')], expr=E((-1, 'worried'))),
      C('cit_b', [dict(t=0, pos=[-1.6, 1.7], yaw=-10)], actions=[A('look', target='char:cit_c:head')], expr=E((-1, 'worried'))),
      C('cit_d', [dict(t=0, pos=[-2.2, -3.0], yaw=10)], expr=E((-1, 'afraid'))),
      C('cit_f', [dict(t=0, pos=[-1.3, 3.1], yaw=-15)], actions=[A('look', target='char:cit_c:head')], expr=E((-1, 'surprised')))],
     [gate_up()], [dust_deck], caption=0.15, hide=['crowd_run_*'], note='deck-level, barrier lifted: a dockworker inches one boot onto the planks and pulls it straight back; the crowd holds the line')

# S12 31.23-34.30 deck: the engineer remembers the folk wisdom
t_folk = word_t('folk', 31.2) - 31.23; t_bel = word_t('believed', 31.2) - 31.23
shot('s12', 31.23, 34.30, 'deck', 'He knew a strange piece of folk wisdom that every citizen believed:',
     cam((0, (5.6, -2.9, 1.68), (-1.0, 0.4, 1.45), 38), (3.07, (5.2, -2.75, 1.68), (-1.0, 0.4, 1.5), 35)),
     [C('engineer', [dict(t=0, pos=[2.3, -1.65], yaw=-5)], actions=[A('gesture', kind='chin', hand='R', t1=t_bel - 0.1, ease=0.35), A('look', target='char:cit_d:head', t0=t_folk - 0.3, t1=t_bel),
                                                                A('gesture', kind='hand_up', hand='R', t0=t_bel, ease=0.25), A('look', target='camera', t0=t_bel + 0.1, ease=0.3)],
        expr=E((-1, 'thinking'), (t_bel - 0.05, 'surprised'), (t_bel + 0.45, 'smile'))),
      C('cit_b', [dict(t=0, pos=[-1.3, 0.55], yaw=95)], actions=[A('lean', angle=8), A('gesture', kind='explain', hand='L', t0=0.4, ease=0.3)], expr=E((-1, 'focused')), talk=[[0.3, 2.6]]),
      C('cit_d', [dict(t=0, pos=[-1.45, 1.75], yaw=-80)], actions=[A('look', target='char:cit_b:head'), A('nod', t0=1.6, t1=2.4)], expr=E((-1, 'worried'))),
      C('cit_a', [dict(t=0, pos=[-2.6, -2.2], yaw=10)], expr=E((-1, 'worried')))],
     [gate_up()], [dust_deck], caption=0.16, hide=['crowd_run_*'], note='the engineer, chin in hand, overhears two townswomen whispering an old belief; a raised finger — the idea')

# S13 34.30-38.79 creek: legend vignette — the elephant tests the rickety bridge and refuses
t_inst = word_t('instinct', 34.3) - 34.30; t_weak = word_t('weak', 34.3) - 34.30
PL = REST('creek', 'plank_0', dict(loc=[0.32, 0.0, 0.1], rot_deg=[0, 0, 3], scale=[1, 1, 1]))
creak = word_t('stopped', 34.3) - 34.30
shot('s13', 34.30, 38.79, 'creek', 'elephants supposedly had an instinct that stopped them from ever stepping onto a weak structure.',
     cam((0, (2.6, -5.5, 1.05), (-0.5, 0.2, 1.0), 52), (4.49, (2.3, -5.3, 1.1), (-1.2, 0.2, 1.1), 50), far=2500),
     [C('elephant', [dict(t=-2.0, pos=[-7.4, 0.0]), dict(t=1.2, pos=[-2.15, 0.0], ease='out'), dict(t=creak + 0.5, pos=[-2.15, 0.0], yaw=0),
                     dict(t=creak + 0.55, pos=[-2.15, 0.0], face=0, ease='inOut'), dict(t=creak + 2.0, pos=[-4.4, 0.0], face=0)], preroll=True,
        actions=[A('lower_head', t0=0.9, t1=creak + 0.4, ease=0.4, angle=0.32), A('look', target=[PL['loc'][0], 0, 0.1], t0=0.7, t1=creak + 0.5),
                 A('trunk', pose='reach', target=[PL['loc'][0] - 0.02, 0.0, PL['loc'][2] + 0.04], t0=1.0, t1=creak + 0.25, ease_in=0.6, ease_out=0.2),
                 A('trunk', pose='curl', t0=creak + 0.25, t1=99, ease=0.3), A('ears', t0=creak, t1=creak + 1.6, speed=9), A('shake', t0=creak + 0.7, t1=creak + 1.9, ease=0.2)],
        expr=E((-1, 'calm'), (0.9, 'focused'), (creak + 0.05, 'surprised'), (creak + 0.5, 'worried')))],
     [dict(name='plank_0', keys=[rest_key('creek', 'plank_0', 0), rest_key('creek', 'plank_0', creak), rest_key('creek', 'plank_0', creak + 0.08, dpos=(0, 0, -0.05), drot=(0, 9, 0)),
                                 rest_key('creek', 'plank_0', creak + 0.2, dpos=(0, 0, -0.035), drot=(0, 6, 1)), rest_key('creek', 'plank_0', 4.49, dpos=(0, 0, -0.035), drot=(0, 6, 1))])],
     [dict(type='dust', box=[-12, 8, -8, 8, 0.3, 5], count=160, strength=0.5, ambient=0.02)],
     grade=dict(vignette=0.42), transition=dict(type='dissolve', frames=10), caption=0.85,
     note='the old belief, told like a fable in golden light: the elephant feels the first plank with its trunk, it creaks, and the animal backs away shaking its head')
SH[-1]['camera']['impulses'] = [dict(t=creak, amp=0.6, decay=0.25)]

# S14 38.79-41.40 deck: the ten-thousand-pound elephant steps onto the deck (low angle)
shot('s14', 38.79, 41.40, 'deck', 'So he marched a ten-thousand-pound circus elephant',
     cam((0, (6.6, -3.9, 0.38), (0.2, -1.2, 1.7), 50), (2.61, (6.4, -3.8, 0.36), (1.6, -1.3, 1.8), 48)),
     [C('elephant', [dict(t=-2.0, pos=[-4.6, -1.3]), dict(t=2.61, pos=[1.5, -1.3])], preroll=True, actions=[A('ears', t0=0.5, t1=2.0, speed=4)], expr=E((-1, 'determined'))),
      C('handler', [dict(t=-2.0, pos=[-2.8, 0.6]), dict(t=2.61, pos=[3.2, 0.6])], preroll=True, props=[dict(type='rod', hand='R')], expr=E((-1, 'focused'))),
      C('engineer', [dict(t=-2.0, pos=[-0.4, 2.6]), dict(t=2.61, pos=[5.4, 2.6])], preroll=True, actions=[A('look', target='char:elephant:head')], expr=E((-1, 'determined')))],
     [gate_up()], [dust_deck], caption=0.86, hide=['crowd_run_*'],
     note='from the planks: the great grey foot lands on the deck as the elephant passes the lifted barrier, handler and engineer beside it; crowd behind')
SH[-1]['camera']['impulses'] = [dict(t=0.55, amp=0.35, decay=0.25), dict(t=1.45, amp=0.35, decay=0.25), dict(t=2.35, amp=0.35, decay=0.25)]

# S15 41.40-43.25 river: wide — the elephant crossing the centre span
shot('s15', 41.40, 43.25, 'river', 'right across the center span.',
     cam((0, (-20.0, -30.0, 39.0), (-6.5, -1.0, 25.5), 34), (1.85, (-16.5, -30.0, 39.0), (-4.0, -1.0, 25.5), 34), near=0.5, far=4000),
     [C('elephant', [dict(t=-2.0, pos=[-10.6, -1.3]), dict(t=1.85, pos=[-5.6, -1.3])], preroll=True, expr=E((-1, 'calm'))),
      C('handler', [dict(t=-2.0, pos=[-7.6, 1.3]), dict(t=1.85, pos=[-2.6, 1.3])], preroll=True, props=[dict(type='rod', hand='R')]),
      C('engineer', [dict(t=-2.0, pos=[-6.4, -3.6]), dict(t=1.85, pos=[-1.4, -3.6])], preroll=True)],
     hide=RIVER_DAY_HIDE, caption=0.86, extra=dict(ground_height=27.0, sun_shadow=dict(center=[-6, 0, 27], radius=14)),
     note='from the river side at deck height: the small grey figure walks the 520-ft span, spindly ribs beneath, brown river below')

# S16 43.25-46.10 deck: the elephant reaches the far side — trunk up; the engineer beams
t_side = word_t('side', 43.3) - 43.25
shot('s16', 43.25, 46.10, 'deck', 'The moment that elephant reached the other side without a single creak,',
     cam((0, (-5.8, 2.6, 1.7), (5.0, -1.45, 2.2), 48), (2.85, (-5.4, 2.5, 1.7), (5.0, -1.45, 2.5), 47)),
     [C('elephant', [dict(t=-2.0, pos=[11.0, -1.4]), dict(t=t_side, pos=[4.6, -1.4], ease='out'), dict(t=2.85, pos=[4.6, -1.4], yaw=180)], preroll=True,
        actions=[A('trunk', pose='up', t0=t_side + 0.1, ease=0.4), A('raise_head', t0=t_side + 0.05, ease=0.4, angle=0.3), A('ears', t0=t_side, speed=6)], expr=E((-1, 'calm'), (t_side, 'happy'))),
      C('handler', [dict(t=-2.0, pos=[12.4, 0.6]), dict(t=t_side, pos=[6.0, 0.7], ease='out'), dict(t=2.85, pos=[6.0, 0.7], yaw=190)], preroll=True, props=[dict(type='rod', hand='R')],
        actions=[A('gesture', kind='wave', hand='L', t0=t_side + 0.4, ease=0.3)], expr=E((-1, 'smile'), (t_side, 'laugh'))),
      C('engineer', [dict(t=0, pos=[2.4, 0.55], yaw=-20)], actions=[A('look', target='char:elephant:head'), A('gesture', kind='arms_out', hand='both', t0=t_side + 0.2, ease=0.35)],
        expr=E((-1, 'focused'), (t_side + 0.1, 'happy')))],
     [gate_up()], [dust_deck], caption=0.17, hide=['crowd_*'],
     note='looking onto the deck: the elephant plods up and stops beside the engineer, then lifts its trunk; not a creak')

# S17 46.10-48.35 deck: twenty thousand people rush onto the bridge
runners = [('cit_a', (-3.0, 0.6), 2.8, 'laugh'), ('cit_b', (-4.4, -0.3), 2.4, 'happy'), ('cit_c', (-2.2, -0.95), 3.1, 'laugh'), ('cit_d', (-5.6, 1.1), 2.5, 'happy'),
           ('cit_e', (-6.4, -0.7), 2.3, 'smile'), ('cit_f', (-1.6, 1.25), 3.4, 'laugh'), ('mayor', (-7.4, 0.2), 2.1, 'happy'), ('councilman', (-8.2, -1.3), 2.4, 'smile')]
chars17 = []
for i, (cid, (x, y), v, fc) in enumerate(runners):
    chars17.append(C(cid, [dict(t=-1.5, pos=[x - v * 1.5, y]), dict(t=2.25, pos=[x + v * 2.25, y])], preroll=True, expr=E((-1, fc)),
                     actions=[A('gesture', kind=('wave' if i % 3 == 0 else 'arms_out' if i % 3 == 1 else 'fist_pump'), hand='R' if i % 2 else 'L', t0=0.2 + 0.1 * i, ease=0.3)] if i in (0, 2, 5, 6) else []))
chars17 = chars17
shot('s17', 46.10, 48.35, 'deck', 'twenty thousand people rushed onto the bridge—',
     cam((0, (10.5, 0.5, 1.6), (-2.0, -0.2, 1.5), 50), (2.25, (11.2, 0.6, 1.62), (-2.0, -0.3, 1.55), 52)),
     chars17, [gate_up()] + [dict(name=f'crowd_run_{k}', keys=[rest_key('deck', f'crowd_run_{k}', 0, dpos=(-1.0, 0, 0)), rest_key('deck', f'crowd_run_{k}', 2.25, dpos=(5.5, 0, 0))]) for k in range(3)],
     [dust_deck], caption=0.86, note='from the deck back toward the entrance: the barrier up, a tide of cheering townsfolk pours onto the bridge past the elephant')

# S18 48.35-50.93 river (gold): the bridge full of people; pull back into the sunset
shot('s18', 48.35, 50.93, 'river', 'and never doubted his steel again.',
     cam((0, (58, -66, 5.0), (-40, 0, 27), 46), (2.58, (78, -92, 7.0), (-40, 0, 27), 46), near=0.5, far=4000),
     hide=['sky_day'], state='gold', caption=0.84, transition=dict(type='dissolve', frames=10),
     objects=[dict(name='boat_moving', keys=[hidden('river', 'boat_moving')])], grade=dict(exposure=0.9, vignette=0.38),
     note='evening gold: the deck crowded end to end with people, the steamboat passing under the centre span; the camera pulls away and the picture fades')


# ---------------------------------------------------------------- SFX per shot (frames inside the shot; narration stays dominant)
SX = {x['id']: x for x in SH}
def ele_steps(sid, gain=-12, pitch=0.55, pan=0.0):
    sh = SX[sid]; c = [c for c in sh['characters'] if c.get('design', c['id']) == 'elephant'][0]
    return [fx(f, 'thud', gain + (2 if i % 2 else 0), pan, pitch * (1.0 if i % 2 else 0.92)) for i, f in enumerate(footfalls(c['path'], dur=sh['end'] - sh['start']))]
F = lambda sid, t: round(t * 30)
SFX = {
 's01': [fx(0, 'water', -14, d=4.6), fx(20, 'thock', -18, pitch=0.5), fx(60, 'thock', -18, pitch=0.5), fx(100, 'thock', -18, pitch=0.5)],
 's02': [fx(0, 'crowd', -20, d=2.7), fx(4, 'creak', -16, pitch=0.8), fx(F('s02', 1.2), 'snort', -11, pan=-0.3), fx(F('s02', 0.6), 'footstep', -18)],
 's03': [fx(0, 'crowd', -20, d=2.6), fx(F('s03', 1.0), 'snort', -14, pan=-0.4)] + ele_steps('s03', -14),
 's04': [fx(4, 'paper', -18), fx(F('s04', 0.3), 'thock', -16, pitch=0.7)],
 's05': [fx(0, 'whoosh', -12, pitch=1.2), fx(9, 'paper', -8), fx(10, 'thud', -10, pitch=1.8)],
 's06': [fx(F('s06', 0.7), 'tick', -12), fx(F('s06', 1.05), 'tick', -12), fx(F('s06', 1.4), 'paper', -18)],
 's07': [fx(0, 'water', -14, d=3.3), fx(0, 'whoosh', -16, pitch=0.6)],
 's08': [fx(0, 'crowd', -11, d=3.6)],
 's09': [fx(0, 'water', -16, d=2.4), fx(F('s09', t_snap) - 2, 'creak', -6, pitch=0.45, d=0.9), fx(F('s09', t_snap), 'impact', -9, pitch=0.7), fx(F('s09', 1.1), 'whoosh', -10, pitch=0.7)],
 's10': [fx(0, 'crowd', -22, d=1.7), fx(6, 'creak', -16, pitch=0.7), fx(22, 'tick', -16), fx(36, 'tick', -16)],
 's11': [fx(0, 'crowd', -13, d=1.8), fx(F('s11', 0.5), 'footstep', -10), fx(F('s11', 1.15), 'footstep', -12), fx(F('s11', 1.35), 'footstep', -13)],
 's12': [fx(0, 'crowd', -18, d=3.1), fx(F('s12', t_bel), 'ding', -12)],
 's13': [fx(0, 'water', -15, d=4.5), fx(F('s13', creak) - 1, 'creak', -6, pitch=1.0, d=0.8), fx(F('s13', creak + 0.45), 'trumpet', -11, pitch=1.25, d=0.6)] + [e for e in ele_steps('s13', -13) if e['f'] < F('s13', 1.3) or e['f'] > F('s13', creak + 0.6)],
 's14': [fx(0, 'crowd', -16, d=2.6)] + [dict(e, kind='impact', gain_db=-7, pitch=0.55) if i % 2 == 0 else e for i, e in enumerate(ele_steps('s14', -10, pan=-0.2))],
 's15': [fx(0, 'water', -16, d=1.9)] + ele_steps('s15', -18),
 's16': [e for e in ele_steps('s16', -12) if e['f'] < F('s16', t_side) + 2] + [fx(F('s16', t_side + 0.1), 'trumpet', -8, d=1.3), fx(F('s16', 2.55), 'cheer', -12, d=1.0)],
 's17': [fx(0, 'cheer', -7, d=2.4), fx(0, 'crowd', -12, d=2.4)] + [fx(f, 'footstep', -15, pan=(-0.4 + 0.1 * (k % 9)), pitch=0.9 + 0.05 * (k % 5)) for k, f in enumerate(range(2, 66, 5))],
 's18': [fx(0, 'cheer', -13, d=2.6), fx(0, 'water', -17, d=2.6)],
}
for k, v in SFX.items():
    SX[k]['sfx'] = v

# ---------------------------------------------------------------- write
plan = dict(fps=30, width=720, height=1280, output=[1080, 1920], fade_in=6, fade_out=14, music=dict(file='audio/music.mp3', gain_db=0), shots=SH)
for i in range(len(SH) - 1):
    assert abs(SH[i]['end'] - SH[i + 1]['start']) < 1e-6, (SH[i]['id'], SH[i]['end'], SH[i + 1]['start'])
json.dump(plan, open(os.path.join(HERE, 'shots.json'), 'w'), indent=1)
L = ['# video_004 — shot breakdown', '', 'Timeline from the voiceover (analysis/timing_sheet.md). Cuts on sentence / phrase boundaries; captions are burnt in. Music: audio/music_cue.json -> audio/music.mp3.', '',
     '| shot | start–end | env | narration | camera | action | sfx | caption y |', '|---|---|---|---|---|---|---|---|']
for s in SH:
    k0, k1 = s['camera']['keys'][0], s['camera']['keys'][-1]
    L.append(f"| {s['id']} | {s['start']:.2f}–{s['end']:.2f} | {s['env']}{'/' + s['state'] if s['state'] != 'default' else ''} | {s['narration']} | fov {k0['fov']}→{k1['fov']}, {('move' if k0['pos'] != k1['pos'] else 'locked')} | {s['note']} | {', '.join(sorted({e['kind'] for e in s.get('sfx', [])}))} | {s['caption']['y']} |")
open(os.path.join(HERE, 'shot_breakdown.md'), 'w').write('\n'.join(L) + '\n')
print(len(SH), 'shots,', round(SH[-1]['end'] * 30), 'frames')
