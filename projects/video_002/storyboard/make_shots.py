"""Generates storyboard/shots.json and shot_breakdown.md for video_002 "The First Computer Bug" (timings from the VO analysis).
Run: python3 make_shots.py   (needs each environment's bake/scene_meta.json for DYNAMIC rest transforms)."""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(HERE)
ENVS = ('lab', 'relay', 'museum')
META = {e: json.load(open(os.path.join(P, 'environments', e, 'bake', 'scene_meta.json'))) for e in ENVS if os.path.exists(os.path.join(P, 'environments', e, 'bake', 'scene_meta.json'))}
REST = lambda env, n: META[env]['dynamic_rest_blender'][n]
VO = json.load(open(os.path.join(P, 'analysis', 'vo_analysis.json')))
def word_t(w, after=0.0):   # start time of the first word `w` (punctuation stripped) at or after `after`
    for x in VO['words']:
        if x['start'] >= after - 1e-6 and x['w'].strip('".,—!?').lower() == w.lower(): return x['start']
    raise KeyError(w)

def Rx(a): a = math.radians(a); return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
def Ry(a): a = math.radians(a); return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
def Rz(a): a = math.radians(a); return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
def eul(R):
    ry = math.asin(max(-1, min(1, -R[2, 0]))); rx = math.atan2(R[2, 1], R[2, 2]); rz = math.atan2(R[1, 0], R[0, 0]); return [math.degrees(rx), math.degrees(ry), math.degrees(rz)]
def Rof(e): return Rz(e[2]) @ Ry(e[1]) @ Rx(e[0])
def key(t, pos, rot, scale=1.0, **kw): return dict(t=round(t, 4), pos=[round(float(v), 5) for v in pos], rot=[round(float(v), 4) for v in rot], scale=scale, **kw)
def axis_rot(t):   # moth eases from its jammed tilt toward level while being drawn out
    return Rx(min(1.0, max(0.0, (t - 0.85) / 1.4)) * 35)
def rest_key(env, n, t, scale=None, dpos=(0, 0, 0), R=None, **kw):
    r = REST(env, n); rot = eul(R @ Rof(r['rot_deg'])) if R is not None else r['rot_deg']
    return key(t, np.array(r['loc']) + np.array(dpos), rot, r['scale'][0] if scale is None else scale, **kw)
def hidden(env, n, t=0): return rest_key(env, n, t, scale=0.001)
yaw_to = lambda a, b: math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
cam = lambda *ks, **kw: dict(keys=[dict(t=k[0], pos=list(k[1]), target=list(k[2]), fov=k[3]) for k in ks], **kw)

SH = []
EXPO = {'lab': 0.85, 'relay': 1.0, 'museum': 1.0}
def shot(id, start, end, env, words, camera, chars=(), objects=(), effects=(), grade=None, transition=None, note='', hide=None, lights_off=None, caption=None):
    for ch in chars:
        for a in ch.get('actions', []):
            if abs(a.get('t1', 0) - (end - start)) < 1e-6: a['t1'] = 99
    g = dict(exposure=EXPO[env], vignette=0.32); g.update(grade or {})
    s = dict(id=id, start=round(start, 3), end=round(end, 3), env=env, state='default', narration=words, camera=camera, characters=list(chars), objects=list(objects),
             effects=list(effects), grade=g, note=note)
    if transition: s['transition_in'] = transition
    if hide: s['hide'] = hide
    if lights_off: s['lights_off'] = lights_off
    s['caption'] = caption or dict(y=0.74)       # caption block centre, fraction of frame height from the top
    SH.append(s)

# ------------------------------------------------------------------ lab coordinates (Blender metres)
PF = -0.45                       # Panel F centre x; panel front (post faces) at y 3.33, relay faces ~ y 3.73
DX, DY, DZ = -2.6, -1.4, 0.76    # desk
CHAIR = (-2.6, -0.68, 0.48)
SEAT = [CHAIR[0], CHAIR[1], CHAIR[2] + 0.03]
MOTH_LAB = REST('lab', 'moth_lab')['loc'] if 'lab' in META else [-2.714, -1.533, 0.781]
WORDS = [REST('lab', f'word_{i}')['loc'] for i in range(7)] if 'lab' in META else [[-2.6, -1.5, 0.78]] * 7
def wtg(i):   # writing hand just right of (and below) the end of word i, so the written words stay readable
    xe = (WORDS[i][0] + WORDS[i + 1][0]) / 2 if i < 6 else WORDS[6][0] - 0.014
    return [xe - 0.03, WORDS[i][1] + 0.075, WORDS[i][2] + 0.03]
dust_lab = dict(type='dust', box=[-5.5, 4.5, -4.0, 4.0, 0.2, 3.6], count=420, strength=1.3, ambient=0.08)
dust_relay = dict(type='dust', box=[-0.6, 0.6, -0.8, -0.02, 0.8, 1.8], count=160, strength=0.8, ambient=0.05)
dust_mus = dict(type='dust', box=[-1.5, 1.5, -2.5, 1.0, 0.3, 3.0], count=160, strength=0.9, ambient=0.04)
FRANK_PANEL = (-0.32, 2.82)
lab_still = lambda extra=(): [dict(name='alarm_glow', keys=[hidden('lab', 'alarm_glow')])] + list(extra)
words_hidden = [dict(name=f'word_{i}', keys=[hidden('lab', f'word_{i}')]) for i in range(7)]
MROT = [0, 0, 0]      # head toward the top of the page (as in the real log and the museum page)
desk_final = [dict(name='moth_lab', keys=[key(0, MOTH_LAB, MROT)]), dict(name='tape_lab', keys=[rest_key('lab', 'tape_lab', 0)])]
desk_empty = [dict(name='moth_lab', keys=[hidden('lab', 'moth_lab')]), dict(name='tape_lab', keys=[hidden('lab', 'tape_lab')])]
tw_hidden = [dict(name='tweezers_lab', keys=[hidden('lab', 'tweezers_lab')])]

HERO = [-0.176, -0.113, 1.214]          # moth jammed at the contact tips, wings facing out of the panel (toward the lens)
MOTH_ROT = [-78, 8, 172]
moth_hold = lambda t: key(t, HERO, MOTH_ROT)
# S01 0.00-2.41  "Imagine spending hours trying to fix a computer,"
shot('s01', 0.0, 2.41, 'lab', 'Imagine spending hours trying to fix a computer,',
     cam((0, (1.75, 2.95, 1.52), (-0.38, 3.0, 1.38), 44), (2.41, (1.55, 2.97, 1.52), (-0.38, 3.0, 1.4), 40)),
     [dict(id='frank', path=[dict(t=0, pos=list(FRANK_PANEL), yaw=96)],
           actions=[dict(type='reach', hand='R', target=[PF + 0.05, 3.62, 1.36], t0=-1, t1=99, ease=0.01, pose='grip'), dict(type='bend', angle=10, t0=-1, t1=99, ease=0.01),
                    dict(type='look', target=[PF - 0.05, 3.72, 1.3], t0=-1, t1=99, ease=0.01), dict(type='shake', t0=1.15, t1=1.9, ease=0.15),
                    dict(type='gesture', kind='hips', hand='L', t0=0.4, t1=99, ease=0.4)],
           props=[dict(type='flashlight', hand='R')], expr=[dict(t=-1, face='worried'), dict(t=1.1, face='angry')])],
     lab_still(desk_empty + words_hidden + tw_hidden), [dust_lab], caption=dict(y=0.76), note='profile along Panel F: tired engineer, sleeves rolled, flashlight on the relays, shakes his head')

# S02 2.41-5.80  "only to discover that the problem was an actual insect."  relay macro reveal
shot('s02', 2.41, 5.80, 'relay', 'only to discover that the problem was an actual insect.',
     cam((0, (0.30, -0.36, 1.33), (0.16, -0.06, 1.24), 38), (1.6, (0.02, -0.33, 1.31), (-0.10, -0.07, 1.23), 34), (3.39, (-0.115, -0.235, 1.265), (-0.178, -0.1, 1.214), 26), near=0.01),
     [], [dict(name='tweezers', keys=[hidden('relay', 'tweezers')]), dict(name='moth_relay', keys=[moth_hold(0)])], [dust_relay], caption=dict(y=0.22), note='macro dolly along the relays of Panel F to #70: a moth jammed in the contacts')

# S03 5.80-11.30  "In 1947, engineers at Harvard University were testing a massive computer called the Mark II."
shot('s03', 5.80, 11.30, 'lab', 'In 1947, engineers at Harvard University were testing a massive computer called the Mark II.',
     cam((0, (-3.7, -1.75, 2.15), (-6.0, -1.22, 2.36), 44), (1.5, (-3.75, -2.35, 2.18), (-5.5, 0.0, 2.0), 46), (5.5, (-2.55, -4.15, 2.3), (-0.55, 3.1, 1.5), 54)),
     [dict(id='ruth', path=[dict(t=0, pos=[1.55, 0.5], yaw=90)], actions=[dict(type='press', hand='R', target=[1.35, 0.98, 0.92], t0=0.5, t1=99, times=[1.3, 2.6, 4.1]), dict(type='look', target=[1.6, 1.3, 1.0], t0=-1, t1=99)], expr=[dict(t=-1, face='focused')]),
      dict(id='walter', path=[dict(t=0, pos=[-3.3, -0.2]), dict(t=4.6, pos=[-1.2, 1.75], stop=True), dict(t=5.5, pos=[-1.2, 1.75], yaw=70)], props=[dict(type='paper', hand='L')], actions=[dict(type='hold', hand='L', t0=-1, t1=99)], expr=[dict(t=-1, face='thinking')]),
      dict(id='frank', path=[dict(t=0, pos=list(FRANK_PANEL), yaw=96)], actions=[dict(type='reach', hand='R', target=[PF + 0.05, 3.62, 1.36], t0=-1, t1=99, ease=0.01, pose='grip'), dict(type='bend', angle=8, t0=-1, t1=99, ease=0.01)], props=[dict(type='flashlight', hand='R')])],
     lab_still(desk_empty + words_hidden + tw_hidden + [dict(name='tape_strip', keys=[rest_key('lab', 'tape_strip', 0, dpos=(-0.4, 0, 0)), rest_key('lab', 'tape_strip', 5.5, dpos=(0.4, 0, 0))])]),
     [dust_lab], transition=dict(type='dissolve', frames=8), caption=dict(y=0.80), note='from the chalkboard date (Sept. 9, 1947) the camera swings to the whole room: Mark II panels A-K, Ruth at the console, Walter with notes')

# S04 11.30-13.30  "Suddenly, something went wrong."
t_wr = word_t('wrong', 11.3) - 11.30 - 0.25
alarm = [hidden('lab', 'alarm_glow', 0), hidden('lab', 'alarm_glow', t_wr - 0.01)]
for k in range(5):
    t = t_wr + k * 0.34; alarm += [rest_key('lab', 'alarm_glow', t), rest_key('lab', 'alarm_glow', t + 0.2), hidden('lab', 'alarm_glow', t + 0.21), hidden('lab', 'alarm_glow', t + 0.33)]
shot('s04', 11.30, 13.30, 'lab', 'Suddenly, something went wrong.',
     cam((0, (2.5, 2.05, 1.25), (1.7, 0.6, 1.12), 52), (2.0, (2.46, 1.98, 1.25), (1.7, 0.6, 1.15), 47), impulses=[dict(t=t_wr, amp=1.2, decay=0.25)]),
     [dict(id='ruth', path=[dict(t=0, pos=[1.55, 0.5], yaw=90)], actions=[dict(type='press', hand='R', target=[1.35, 0.98, 0.92], t0=-1, t1=t_wr + 0.1, times=[0.3]), dict(type='look', target=[2.28, 1.5, 1.0], t0=t_wr, t1=99, ease=0.15),
                                                                        dict(type='gesture', kind='hand_up', hand='both', t0=t_wr + 0.1, t1=99, ease=0.2)],
           expr=[dict(t=-1, face='focused'), dict(t=t_wr + 0.05, face='surprised')])],
     [dict(name='alarm_glow', keys=alarm), dict(name='tape_strip', keys=[rest_key('lab', 'tape_strip', 0, dpos=(-0.25, 0, 0)), rest_key('lab', 'tape_strip', t_wr, dpos=(0.0, 0, 0)), rest_key('lab', 'tape_strip', 2.0, dpos=(0.0, 0, 0))])]
     + desk_empty + words_hidden + tw_hidden, [dust_lab], caption=dict(y=0.12), note='across the console: the red alarm lamp blinks, the paper tape stops, Ruth startled')

# S05 13.30-(trapped)  "After investigating, they discovered a moth"
t_trap = word_t('trapped', 13.3); t_moth = word_t('moth', 13.3) - 13.30
shot('s05', 13.30, t_trap - 0.05, 'lab', 'After investigating, they discovered a moth',
     cam((0, (2.35, 3.12, 1.5), (-0.45, 2.86, 1.38), 40), (t_trap - 13.35, (2.15, 3.12, 1.49), (-0.45, 2.86, 1.38), 35)),
     [dict(id='frank', path=[dict(t=0, pos=[-0.18, 2.86], yaw=100)], props=[dict(type='flashlight', hand='R')],
           actions=[dict(type='reach', hand='R', target=[PF + 0.12, 3.58, 1.33], t0=-1, t1=99, ease=0.01, pose='grip'), dict(type='bend', angle=14, t0=-1, t1=99, ease=0.01), dict(type='look', target=[PF, 3.75, 1.25], t0=-1, t1=99)],
           expr=[dict(t=-1, face='focused'), dict(t=t_moth, face='surprised')]),
      dict(id='walter', path=[dict(t=0, pos=[-0.72, 2.42], yaw=68)], props=[dict(type='magnifier', hand='L')],
           actions=[dict(type='reach', hand='L', target=[PF - 0.05, 3.48, 1.32], t0=0.2, t1=99, ease=0.5, pose='grip'), dict(type='bend', angle=18, t0=0.0, t1=99, ease=0.5), dict(type='look', target=[PF, 3.75, 1.25], t0=-1, t1=99)],
           expr=[dict(t=-1, face='thinking'), dict(t=t_moth + 0.1, face='surprised')])],
     lab_still(desk_empty + words_hidden + tw_hidden), [dust_lab], caption=dict(y=0.78), note='side view along Panel F: Frank with the flashlight, Walter with a magnifier, leaning in; both startled on "moth"')

# relay macro: tweezers held by Frank (snap to the hand, tips along the forearm), moth jammed at rest
def basis_tips(d):     # rotation whose local -Y (tweezer tips) points along d
    yc = -np.array(d, float) / np.linalg.norm(d); xc = np.cross(yc, [0, 0, 1.0]); xc /= np.linalg.norm(xc); zc = np.cross(xc, yc); return np.stack([xc, yc, zc], axis=1)
D_TW = np.array([-0.85, 0.18, -0.5]); D_TW /= np.linalg.norm(D_TW); R_TWr = basis_tips(D_TW); TIPL = np.array([0, -0.08, 0])
H = np.array(HERO); tip_grip = H - D_TW * 0.004
tw_r = lambda t, tip: key(t, tip - R_TWr @ TIPL, eul(R_TWr))
# S06 (trapped)-17.95 "trapped inside one of the computer's electrical components."
d06 = 17.95 - t_trap + 0.05
shot('s06', t_trap - 0.05, 17.95, 'relay', "trapped inside one of the computer's electrical components.",
     cam((0, (0.11, -0.31, 1.33), (-0.17, -0.1, 1.22), 34), (d06, (0.07, -0.29, 1.32), (-0.172, -0.1, 1.218), 29), near=0.01),
     [], [dict(name='tweezers', keys=[tw_r(0, H - D_TW * 0.3), tw_r(0.8, H - D_TW * 0.3), tw_r(2.0, H - D_TW * 0.02), tw_r(d06, H - D_TW * 0.014)]),
          dict(name='moth_relay', keys=[moth_hold(0)])], [dust_relay],
     caption=dict(y=0.20), note='macro on relay #70: the moth between the contact springs; tweezers ease in from the right')
# S07 17.95-20.20 "But instead of simply throwing it away,"  tweezers pull the moth out
pull = [(0.0, H - D_TW * 0.014), (0.6, tip_grip), (0.85, tip_grip), (1.6, H - D_TW * 0.09 + [0, -0.02, 0.03]), (2.25, H - D_TW * 0.16 + [0, -0.05, 0.06])]
off = H - tip_grip; mr = MOTH_ROT
shot('s07', 17.95, 20.20, 'relay', 'But instead of simply throwing it away,',
     cam((0, (0.20, -0.44, 1.38), (-0.12, -0.11, 1.24), 40), (2.25, (0.18, -0.46, 1.40), (-0.08, -0.14, 1.27), 38), near=0.01),
     [], [dict(name='tweezers', keys=[tw_r(t, p) for t, p in pull]),
          dict(name='moth_relay', keys=[moth_hold(0), moth_hold(0.85)] + [key(t, p + off, eul(axis_rot(t) @ Rof(mr))) for t, p in pull[3:]])], [dust_relay],
     caption=dict(y=0.20), note='the tweezers grip the moth and draw it out of the contacts')

# S08 20.20-23.10 "they taped the dead moth into their logbook."  tweezers lay the moth on the page, tape laid over it
d08 = 23.10 - 20.20
ML = np.array(MOTH_LAB); TIP = np.array([0, -0.08, 0])       # tweezers tip in their local frame (tips along -Y)
R_tw = Rz(205) @ Rx(48)
def tw_at(t, p_tip, R=R_tw): return key(t, p_tip - R @ TIP, eul(R))
path08 = [(0.0, ML + [0.16, -0.10, 0.16]), (0.9, ML + [0.03, -0.01, 0.035]), (1.25, ML + [0, 0, 0.004]), (1.45, ML + [0, 0, 0.004]), (2.0, ML + [0.12, -0.08, 0.14]), (d08, ML + [0.2, -0.12, 0.2])]
tw_keys = [tw_at(t, p) for t, p in path08]
moth_keys = [key(t, p + [0, 0, -0.002], MROT) for t, p in path08[:3]] + [key(1.3, MOTH_LAB, MROT)]
tape_keys = [hidden('lab', 'tape_lab', 0), hidden('lab', 'tape_lab', 1.6), rest_key('lab', 'tape_lab', 1.61, dpos=(0.07, -0.02, 0.03)), rest_key('lab', 'tape_lab', 2.05, dpos=(0, 0, 0.002)), rest_key('lab', 'tape_lab', 2.2)]
shot('s08', 20.20, 23.10, 'lab', 'they taped the dead moth into their logbook.',
     cam((0, (-2.69, -1.27, 1.12), (-2.70, -1.53, 0.78), 40), (d08, (-2.70, -1.31, 1.08), (-2.71, -1.535, 0.78), 34)),
     [], lab_still([dict(name='tweezers_lab', keys=tw_keys), dict(name='moth_lab', keys=moth_keys), dict(name='tape_lab', keys=tape_keys)] + words_hidden), [dust_lab],
     caption=dict(y=0.82), note='over the logbook: the moth is laid beside the 15:45 entry, a strip of tape pressed over it')

# S09 23.10-25.40 "And someone wrote a hilarious note beside it."
ruth_seated = lambda extra=(), expr=None, props=(): dict(id='ruth', path=[dict(t=0, pos=[CHAIR[0], CHAIR[1] + 0.02], yaw=-90)],
                                                        actions=[dict(type='sit', seat=SEAT, feet=[CHAIR[0], CHAIR[1] - 0.38, 0.0], t0=-1, t1=99, ease=0.01)] + list(extra),
                                                        props=list(props), expr=expr or [dict(t=-1, face='smile')])
shot('s09', 23.10, 25.40, 'lab', 'And someone wrote a hilarious note beside it.',
     cam((0, (-2.55, -3.35, 1.45), (-2.6, -0.9, 1.15), 42), (2.3, (-2.56, -3.25, 1.44), (-2.6, -0.9, 1.15), 39)),
     [ruth_seated([dict(type='reach', hand='R', target=wtg(0), t0=0.1, t1=99, ease=0.35, pose='grip')] + [dict(type='reach', hand='R', target=wtg(i), t0=0.3 + 0.32 * i, t1=99, ease=0.3, pose='grip') for i in range(1, 6)] + [dict(type='look', target=[-2.7, -1.45, 0.78], t0=-1, t1=99)], [dict(t=-1, face='smile'), dict(t=1.0, face='happy')], [dict(type='pencil', hand='R')]),
      dict(id='frank', path=[dict(t=0, pos=[-3.05, -0.5], yaw=-70)], actions=[dict(type='look', target=[-2.7, -1.45, 0.78], t0=-1, t1=99), dict(type='gesture', kind='hips', hand='both', t0=-1, t1=99)], expr=[dict(t=-1, face='laugh')], talk=[[0.4, 1.6]]),
      dict(id='walter', path=[dict(t=0, pos=[-2.12, -0.45], yaw=-112)], actions=[dict(type='look', target=[-2.7, -1.45, 0.78], t0=-1, t1=99), dict(type='gesture', kind='chin', hand='L', t0=-1, t1=99)], expr=[dict(t=-1, face='smile')])],
     lab_still(desk_final + words_hidden + tw_hidden), [dust_lab], caption=dict(y=0.20), note='front of the desk: Ruth writes, Frank laughs, Walter strokes his chin')

# S10 25.40-27.62 "First actual case of bug being found."  the note appears word by word under her pencil
s10 = 25.40
wt = [word_t(w, 25.3) - s10 for w in ('First', 'actual', 'case', 'of', 'bug', 'being', 'found')]
wk = []
for i in range(7):
    ks = [hidden('lab', f'word_{i}', 0), hidden('lab', f'word_{i}', wt[i] - 0.01), rest_key('lab', f'word_{i}', wt[i] + 0.12)]
    wk.append(dict(name=f'word_{i}', keys=ks))
reach_w = [dict(type='reach', hand='R', target=wtg(0), t0=-1, t1=99, ease=0.01, pose='grip')] + \
          [dict(type='reach', hand='R', target=wtg(i), t0=wt[i] - 0.2, t1=(wt[i + 1] if i < 6 else 99) + 0.12, ease=0.2, pose='grip') for i in range(1, 7)]
shot('s10', 25.40, 27.62, 'lab', '"First actual case of bug being found."',
     cam((0, (-2.635, -1.16, 1.58), (-2.645, -1.5, 0.78), 30), (2.22, (-2.64, -1.18, 1.54), (-2.648, -1.505, 0.78), 27)),
     [ruth_seated(reach_w, [dict(t=-1, face='smile')], [dict(type='pencil', hand='R')])],
     lab_still(desk_final + wk + tw_hidden), [dust_lab], caption=dict(y=0.16), note='top-down on the page: the pencil writes the famous line, word by word with the narration')

# S11 27.62-30.40 "That's right. An actual bug had been found inside a computer."
shot('s11', 27.62, 30.40, 'lab', "That's right. An actual bug had been found inside a computer.",
     cam((0, (-0.95, -3.25, 1.58), (-2.35, -0.95, 1.2), 42), (2.78, (-1.0, -3.15, 1.57), (-2.35, -0.95, 1.2), 39)),
     [ruth_seated([dict(type='look', target='char:walter:head', t0=-1, t1=99)], [dict(t=-1, face='laugh')]),
      dict(id='walter', path=[dict(t=0, pos=[-1.85, -1.02], yaw=-172)], props=[dict(type='magnifier', hand='R')],
           actions=[dict(type='reach', hand='R', target=[-2.42, -1.5, 1.0], t0=-1, t1=99, ease=0.01, pose='grip'), dict(type='bend', angle=8, t0=-1, t1=99, ease=0.01), dict(type='look', target=list(MOTH_LAB), t0=-1, t1=1.6, ease=0.55), dict(type='look', target='camera', t0=1.05, t1=99, ease=0.55)],
           expr=[dict(t=-1, face='surprised'), dict(t=1.2, face='laugh')], talk=[[1.4, 2.6]]),
      dict(id='frank', path=[dict(t=0, pos=[-3.25, -0.5], yaw=-60)], actions=[dict(type='gesture', kind='clap', hand='both', t0=0.6, t1=99, ease=0.2)], expr=[dict(t=-1, face='laugh')])],
     lab_still(desk_final + [dict(name=f'word_{i}', keys=[rest_key('lab', f'word_{i}', 0)]) for i in range(7)] + tw_hidden), [dust_lab], caption=dict(y=0.12),
     note='Walter studies the moth through his magnifier, then laughs at the camera; Ruth and Frank laugh')

# S12a 30.40-32.42 "The funny part is that the word "bug" was already being used"
s12b0 = 32.42
shot('s12a', 30.40, s12b0, 'lab', 'The funny part is that the word "bug" was already being used',
     cam((0, (-3.35, -3.1, 1.6), (-4.72, -2.0, 1.48), 42), (s12b0 - 30.40, (-3.45, -3.0, 1.58), (-4.72, -2.0, 1.5), 38)),
     [dict(id='walter', path=[dict(t=0, pos=[-4.55, -1.85], yaw=-140)], props=[dict(type='book', hand='R', color=[0.32, 0.10, 0.07])],
           actions=[dict(type='hold', hand='R', at=[0.1, -0.22, 0.30], t0=-1, t1=99), dict(type='gesture', kind='explain', hand='L', t0=0.2, t1=99, ease=0.3), dict(type='look', target='camera', t0=-1, t1=99)],
           expr=[dict(t=-1, face='smile'), dict(t=0.9, face='happy')], talk=[[0.2, 1.8]])],
     lab_still(desk_final + words_hidden + tw_hidden), [dust_lab], caption=dict(y=0.14), note='by the bookshelf: Walter holds up an old book of letters and explains')

# S12b 32.42-36.55 "for technical problems long before this incident."  close on the 1878 letter: "Bugs"
shot('s12b', s12b0, 36.55, 'lab', 'for technical problems long before this incident.',
     cam((0, (-5.02, -2.46, 1.0), (-5.02, -2.18, 0.738), 36), (4.13, (-5.055, -2.33, 0.86), (-5.065, -2.21, 0.738), 24)),
     [], lab_still(desk_final + words_hidden + tw_hidden), [dust_lab], transition=dict(type='dissolve', frames=8), caption=dict(y=0.16),
     note='slow push-in over the yellowed 1878 letter to the underlined word "Bugs"')

# S13 36.55-39.25 "But this little moth helped make the connection famous."  press photo with flash
t_fam = word_t('famous', 36.5) - 36.55
shot('s13', 36.55, 39.25, 'lab', 'But this little moth helped make the connection famous.',
     cam((0, (-1.75, -4.15, 1.95), (-2.55, -1.0, 1.28), 44), (2.7, (-1.8, -4.08, 1.93), (-2.55, -1.0, 1.3), 41)),
     [ruth_seated([dict(type='look', target=[-2.55, -2.75, 1.6], t0=-1, t1=99)], [dict(t=-1, face='happy')]),
      dict(id='frank', path=[dict(t=0, pos=[-3.15, -0.45], yaw=-75)], actions=[dict(type='look', target=[-2.55, -2.75, 1.6], t0=-1, t1=99), dict(type='gesture', kind='hips', hand='L', t0=-1, t1=99)], expr=[dict(t=-1, face='smile')]),
      dict(id='walter', path=[dict(t=0, pos=[-2.0, -0.42], yaw=-105)], actions=[dict(type='look', target=[-2.55, -2.75, 1.6], t0=-1, t1=99), dict(type='point', hand='R', target=list(MOTH_LAB), t0=-1, t1=99, ease=0.01)], expr=[dict(t=-1, face='happy')]),
      dict(id='press', path=[dict(t=0, pos=[-2.55, -2.75], yaw=88)], props=[dict(type='press_camera', hand='R', flash=[t_fam, t_fam + 0.25])],
           actions=[dict(type='hold', hand='R', at=[0.02, 0.18, 0.26], t0=-1, t1=99), dict(type='reach', hand='L', target=[-2.46, -2.48, 1.66], t0=-1, t1=99, ease=0.01, pose='grip')], expr=[dict(t=-1, face='focused')])],
     lab_still(desk_final + [dict(name=f'word_{i}', keys=[rest_key('lab', f'word_{i}', 0)]) for i in range(7)] + tw_hidden), [dust_lab],
     grade=dict(flash=[[t_fam, 0.14, 2.4]]), caption=dict(y=0.20), note='over the press photographer: the team poses with the logbook, the flash fires on "famous"')

# S14 39.25-43.00 "And that's how one insect became part of computer history."  museum
MOTH_MUS = [0.164, 0.08, 1.05]
shot('s14', 39.25, 43.0, 'museum', 'And that\'s how one insect became part of computer history.',
     cam((0, (0.55, -2.15, 1.6), (-0.18, 0.0, 1.2), 44), (1.6, (0.55, -1.35, 1.55), (-0.02, 0.02, 1.12), 40), (3.75, (0.36, -0.5, 1.45), (MOTH_MUS[0] - 0.02, MOTH_MUS[1] - 0.02, MOTH_MUS[2]), 30)),
     [dict(id='visitor', path=[dict(t=0, pos=[-0.3, -0.52], yaw=62)], actions=[dict(type='bend', angle=16, t0=0.3, t1=99, ease=0.8), dict(type='look', target=list(MOTH_MUS), t0=-1, t1=99)], expr=[dict(t=-1, face='smile'), dict(t=1.8, face='surprised')])],
     [], [dust_mus], transition=dict(type='fade_black', frames=10), caption=dict(y=0.13), note='a present-day visitor leans over the vitrine; the camera settles on the taped moth')

plan = dict(fps=30, width=720, height=1280, output=[1080, 1920], fade_in=0, fade_out=14, title='The First Computer Bug', captions=dict(style='video_002'), shots=SH)
json.dump(plan, open(os.path.join(HERE, 'shots.json'), 'w'), indent=1)
L = ['# video_002 shot breakdown', '', 'Generated by make_shots.py from the VO timing (analysis/vo_analysis.json). Coordinates are Blender metres of each environment.', '',
     '| shot | start–end (s) | env | narration | framing / action | camera | characters | caption y |', '|---|---|---|---|---|---|---|---|']
for s in SH:
    c = s['camera']['keys']; mv = 'static' if len(c) == 1 else ('push-in' if c[-1]['fov'] < c[0]['fov'] else 'move')
    L.append(f"| {s['id']} | {s['start']:.2f}–{s['end']:.2f} | {s['env']} | {s['narration']} | {s['note']} | fov {c[0]['fov']}→{c[-1]['fov']}, {mv} | {', '.join(ch['id'] for ch in s['characters']) or '—'} | {s['caption']['y']} |")
open(os.path.join(HERE, 'shot_breakdown.md'), 'w').write('\n'.join(L) + '\n')
print(len(SH), 'shots', sum(round((s['end'] - s['start']) * 30) for s in SH), 'frames')
