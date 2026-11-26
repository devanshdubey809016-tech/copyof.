"""video_011 shot generator -> storyboard/shots.json + shot_breakdown.md. Timeline from analysis/vo_analysis.json (sentence gaps hand-checked).
Envs: storefront (street, night), shopfloor (store interior), station, mind (brain stage). Blender coords, Z up; yaw 90 = facing +Y, -90 = facing the street (-Y), 0 = +X, 180 = -X.
Run: python3 make_shots.py"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(HERE); FPS = 30
_MC = {}
def REST(e):
    if e not in _MC: _MC[e] = json.load(open(os.path.join(P, 'environments', e, 'bake', 'scene_meta.json')))['dynamic_rest_blender']
    return _MC[e]
def R3(v): return [round(float(x), 3) for x in v]
def cam(*ks, ease='inOut', **kw): return dict(keys=[dict(t=round(k[0], 3), pos=R3(k[1]), target=R3(k[2]), fov=k[3]) for k in ks], ease=ease, **kw)
def ch(id, path, design=None, **kw):
    d = dict(id=id, design=design or id, path=path); d.setdefault('blink', True); d.update(kw); return d
def hide(name): return dict(name=name, keys=[dict(t=0, pos=[0, 0, -800], rot=[0, 0, 0], scale=0.001)])
def objk(env, name, *ks):
    """keys (t, pos|None, rot_deg|None, scale) -> absolute object keys; None = the rest value."""
    r = REST(env)[name]; return dict(name=name, keys=[dict(t=k[0], pos=R3(k[1] if k[1] is not None else r['loc']), rot=R3(k[2] if k[2] is not None else r['rot_deg']), scale=k[3]) for k in ks])
BG = dict(storefront=[0.04, 0.05, 0.12], shopfloor=[0.02, 0.025, 0.05], station=[0.01, 0.012, 0.016], mind=[0.006, 0.008, 0.02])
SH = []; EXPO = dict(storefront=0.42, shopfloor=0.42, station=0.5, mind=0.75)
def shot(id, start, end, env, words, camera, chars=(), objects=(), effects=(), grade=None, transition=None, hide_=None, caption=0.78, sfx=(), note='', ground_height=None):
    names = {o['name'] for o in objects}
    objects = list(objects) + [hide(n) for n in {'storefront': ['ladder', 'police', 'graffiti', 'speaker_L', 'speaker_R'], 'shopfloor': ['sales_up', 'sales_down']}.get(env, []) if n not in names]
    g = dict(exposure=EXPO[env], vignette=0.28, characterAmbient3d=0.3); g.update(grade or {})
    s = dict(id=id, start=round(start, 3), end=round(end, 3), env=env, state='default', narration=words, camera=camera, characters=list(chars), objects=list(objects), effects=list(effects),
             grade=g, sfx=list(sfx), caption=dict(y=caption), note=note, background=BG[env])
    if ground_height is not None: s['ground_height'] = ground_height
    if transition: s['transition_in'] = transition
    if hide_: s['hide'] = hide_
    SH.append(s); return s
FACE = lambda *a: [dict(t=a[i], face=a[i + 1]) for i in range(0, len(a), 2)]
LOOK = lambda tgt, t0=0, t1=99, **kw: dict(type='look', target=tgt, t0=t0, t1=t1, **kw)
GEST = lambda kind, hand='both', t0=0, t1=99: dict(type='gesture', kind=kind, hand=hand, t0=t0, t1=t1)
SPK_L, SPK_R = [-0.62, -0.5, 2.3], [0.62, -0.5, 2.3]
NOTES = dict(type='embers', box=[-1.6, 1.6, -1.6, -0.5, 1.8, 3.6], count=60, speed=0.5, size=0.025, color=[1.0, 0.85, 0.55], strength=3)
def hide_spk(): return [hide('speaker_L'), hide('speaker_R'), hide('ladder'), hide('police'), hide('graffiti')]
def mount_spk(pulse=False, t_pop=(0.0, 0.0)):
    """speakers at the door; pulse = beat scale keys at 2.2 Hz (loud)."""
    out = []
    for nm, pos, tp in (('speaker_L', SPK_L, t_pop[0]), ('speaker_R', SPK_R, t_pop[1])):
        ks = [(0, pos, None, 1.0)] if tp <= 0 else [(0, [0, 0, -800], None, 0.001), (tp - 0.001, [0, 0, -800], None, 0.001), (tp, pos, None, 1.0)]
        if pulse:
            base = tp if tp > 0 else 0; t = base + 0.1
            while t < 12: ks += [(round(t, 3), pos, None, 1.12), (round(t + 0.1, 3), pos, None, 1.0)]; t += 0.45
        out.append(objk('storefront', nm, *ks))
    return out
def cut_ks(ks, dur):
    for k in ks: assert k[0] <= dur + 1e-6 or True
    return ks
# ---- the crowd: 9 teens loitering on the sidewalk (spacing >= 0.9 m); (id, design, x, y, yaw, gesture, face)
CROWD = [('t1', 'teen_a', -3.2, -2.0, 30, 'cross', 'impatient'), ('t2', 'teen_b', -1.9, -3.2, 150, 'hips', 'neutral'), ('t3', 'teen_c', -1.6, -1.7, 60, 'chin', 'neutral'),
         ('t4', 'teen_d', -0.4, -3.5, -30, 'cross', 'smile'), ('t5', 'teen_a', 0.9, -2.0, 110, 'hips', 'neutral'), ('t6', 'teen_b', 1.6, -3.2, 200, 'cross', 'impatient'),
         ('t7', 'teen_c', 2.4, -2.1, 150, 'chin', 'neutral'), ('t8', 'teen_d', 3.5, -2.0, 70, 'hips', 'smile'), ('t9', 'teen_a', 0.2, -4.6, -90, 'cross', 'neutral')]
def crowd(ids=None, face=None, extra=None, look=None):
    out = []
    for (i, d, x, y, yaw, g, f) in CROWD:
        if ids and i not in ids: continue
        a = [GEST(g, 'both' if g == 'cross' else 'R')] + ([LOOK(look)] if look else []) + (extra or {}).get(i, [])
        out.append(ch(i, [dict(t=0, pos=[x, y], yaw=yaw)], design=d, actions=a, expr=FACE(0, face or f)))
    return out
FOOT = lambda fs: [dict(f=f, kind='footstep', gain_db=-18) for f in fs]
# ================================================================= s01 hook: crane push-in on the crowd at the lit doorway
shot('s01', 0.0, 3.28, 'storefront', 'Every single night, dozens of teenagers loitered outside',
     cam((0, (-3.0, -12.5, 4.8), (0.0, -0.6, 1.8), 44), (3.28, (0.6, -9.6, 1.5), (0.0, -1.0, 1.6), 44), shake=0.06), chars=crowd(), objects=hide_spk(), caption=0.84,
     sfx=[dict(f=0, kind='whoosh', gain_db=-14), dict(f=30, kind='knock', gain_db=-26)],
     note='HOOK: crane push-in across 9 loitering teens in front of the glowing CORNER STOP 24 shopfront at night')
# ================================================================= s02 a customer walks up, sees the crowd, turns away
shot('s02', 3.28, 5.35, 'storefront', 'a convenience store, scaring away paying customers—',
     cam((0, (-7.8, -8.0, 1.5), (-4.0, -2.6, 1.35), 40), (2.07, (-7.4, -7.6, 1.45), (-3.8, -2.6, 1.35), 38)),
     chars=[ch('cust', [dict(t=-0.6, pos=[-9.0, -3.5], yaw=0), dict(t=0.9, pos=[-5.6, -3.4], yaw=0, stop=True), dict(t=1.25, pos=[-5.6, -3.4], yaw=180, turn_in=0.3), dict(t=2.07, pos=[-8.4, -3.3], yaw=180)],
                design='shopper_old', preroll=True, actions=[LOOK('char:t2:head', 0.9, 1.4)], expr=FACE(0, 'neutral', 1.0, 'afraid')),
            ] + crowd(['t1', 't2', 't3', 't4']), objects=hide_spk(), caption=0.2, sfx=FOOT([4, 18, 32, 56]),
     note='old customer approaches along the sidewalk, spots the teens, stops, turns and leaves')
# ================================================================= s03 owner rejects the idea of guards (shop interior)
shot('s03', 5.35, 7.15, 'shopfloor', 'and instead of hiring security guards,',
     cam((0, (1.6, 5.4, 1.55), (3.8, 1.2, 1.5), 42), (1.8, (2.2, 5.0, 1.55), (3.8, 1.2, 1.5), 38)),
     chars=[ch('owner', [dict(t=0, pos=[3.4, 1.0], yaw=95)], actions=[dict(type='shake', t0=0.4, t1=1.5), GEST('cross', 'both', 0.2, 99)], expr=FACE(0, 'worried', 0.5, 'determined')),
            ch('manager', [dict(t=0, pos=[4.8, 1.0], yaw=135)], actions=[LOOK('char:owner:head')], expr=FACE(0, 'impatient'))],
     objects=[objk('shopfloor', 'sales_down', (0, None, None, 1.0)), objk('shopfloor', 'sales_up', (0, [0, 0, -800], None, 0.001))], caption=0.2,
     note='behind the counter: the owner shakes his head at the idea of paying for guards, arms crossed; the manager watches')
# ================================================================= s04 owner mounts the speakers over the door
shot('s04', 7.15, 9.24, 'storefront', 'the owner mounted speakers over the door',
     cam((0, (-2.4, -3.6, 1.6), (0.0, -0.7, 2.05), 40), (2.09, (-2.0, -3.3, 1.65), (0.0, -0.7, 2.1), 36)), ground_height=0.35,
     chars=[ch('owner', [dict(t=0, pos=[0.0, -0.95], yaw=90)], actions=[dict(type='reach', hand='R', target=SPK_R, t0=0.1, t1=1.1, pose='grip'), dict(type='reach', hand='L', target=SPK_L, t0=1.0, t1=99, pose='grip'),
                                                                  LOOK(SPK_L, 1.0, 99)], expr=FACE(0, 'focused'))],
     objects=[hide('ladder'), hide('police'), hide('graffiti')] + mount_spk(t_pop=(1.3, 0.55)), caption=0.18, grade=dict(exposure=1.05),
     sfx=[dict(f=16, kind='thud', gain_db=-12), dict(f=40, kind='click', gain_db=-10), dict(f=44, kind='thud', gain_db=-12)],
     note='owner (stands on a step, framed waist-up) fixes the two speakers above the glass door')
# ================================================================= s05 music blasts: speakers pulse, teens react
shot('s05', 9.24, 10.47, 'storefront', 'and blasted Mozart at full volume.',
     cam((0, (1.2, -5.8, 1.1), (0.0, -0.7, 2.35), 54), (1.23, (0.6, -5.2, 1.6), (0.0, -0.7, 2.3), 46), shake=0.35),
     chars=[ch('owner', [dict(t=0, pos=[-2.7, -2.6], yaw=60)], actions=[LOOK(SPK_L), GEST('hips', 'both')], expr=FACE(0, 'determined'))] + crowd(['t3', 't4', 't5', 't9'], face='surprised', look=[0.0, -0.7, 2.3]),
     objects=[hide('ladder'), hide('police'), hide('graffiti')] + mount_spk(pulse=True), effects=[NOTES], caption=0.2, 
     sfx=[dict(f=0, kind='chime', gain_db=-6), dict(f=6, kind='whoosh', gain_db=-12)],
     note='low angle up at the pulsing speakers; notes drift out; teens look up startled')
# ================================================================= s06 manager thinks he has snapped
shot('s06', 10.47, 12.97, 'shopfloor', "His night manager thought he'd finally snapped.",
     cam((0, (0.5, 1.1, 1.6), (3.6, 1.0, 1.6), 38), (2.5, (0.9, 1.1, 1.62), (3.7, 1.0, 1.62), 32)),
     chars=[ch('manager', [dict(t=0, pos=[3.9, 1.0], yaw=-90)], actions=[LOOK([2.0, -3.0, 1.7], 0, 99), GEST('hips', 'both', 0.6, 99), dict(type='shake', t0=1.4, t1=2.3)], expr=FACE(0, 'surprised', 1.1, 'worried'))],
     objects=[objk('shopfloor', 'sales_down', (0, None, None, 1.0)), objk('shopfloor', 'sales_up', (0, [0, 0, -800], None, 0.001))], caption=0.18,
     sfx=[dict(f=0, kind='chime', gain_db=-14)], note='close on the manager at the till staring out at the speakers, shaking his head')
# ================================================================= s07 the quote: three customers left
shot('s07', 12.97, 16.01, 'shopfloor', '"Great, now the kids will stay and we\'ll drive away the three customers we have left!"',
     cam((0, (2.0, 7.4, 1.75), (3.9, 2.2, 1.5), 44), (3.04, (2.6, 6.6, 1.7), (3.9, 2.0, 1.55), 40)),
     chars=[ch('manager', [dict(t=0, pos=[4.0, 1.0], yaw=90)], actions=[GEST('arms_out', 'both', 0.3, 99), LOOK('camera', 0, 0.6), LOOK([-1, 6, 1.6], 1.2, 99)], expr=FACE(0, 'angry', 1.5, 'impatient'),
               talk=[[0.1, 2.9]]),
            ch('c1', [dict(t=0, pos=[3.2, 3.5], yaw=-90)], design='shopper_old', actions=[LOOK([3.2, 1.0, 1.4])], expr=FACE(0, 'neutral')),
            ch('c2', [dict(t=0, pos=[2.9, 4.8], yaw=-90)], design='shopper_old2', actions=[LOOK([2.9, 1.0, 1.4])], expr=FACE(0, 'neutral')),
            ch('c3', [dict(t=0, pos=[3.5, 6.0], yaw=-90)], design='commuter', actions=[LOOK([3.5, 1.0, 1.4])], expr=FACE(0, 'neutral'))],
     objects=[objk('shopfloor', 'sales_down', (0, None, None, 1.0)), objk('shopfloor', 'sales_up', (0, [0, 0, -800], None, 0.001))], caption=0.18,
     sfx=[dict(f=70, kind='chime', gain_db=-18)], note='manager vents with open arms; behind him exactly three shoppers browse the aisles')
# ================================================================= s08 owner calm: no fight
shot('s08', 16.01, 17.66, 'storefront', "You see, the owner didn't want a fight,",
     cam((0, (-3.5, -7.5, 1.55), (0.5, -2.0, 1.45), 40), (1.65, (-2.9, -7.0, 1.55), (0.5, -2.0, 1.45), 37)),
     chars=[ch('owner', [dict(t=0, pos=[-1.2, -5.7], yaw=90)], actions=[GEST('present', 'both', 0.2, 99)], expr=FACE(0, 'neutral', 0.7, 'smile'))] + crowd(['t3', 't4', 't5', 't6', 't9'], look='char:owner:head'),
     objects=mount_spk(), effects=[NOTES], caption=0.2, note='owner walks into the crowd with open, calm hands: no confrontation')
# ================================================================= s09 police car comes and goes
shot('s09', 17.66, 20.40, 'storefront', 'and calling the police every night only made the teens come back',
     cam((0, (11.5, -4.8, 1.5), (1.0, -8.0, 1.2), 40), (2.74, (10.0, -4.8, 1.5), (-2.0, -8.0, 1.2), 40)),
     chars=crowd(['t6', 't7', 't8', 't9'], face='smile', look=[-4.0, -8.2, 1.2]),
     objects=mount_spk() + [objk('storefront', 'police', (0, [14.0, -8.2, 0], None, 1.0), (1.4, [1.5, -8.2, 0], None, 1.0), (2.0, [1.5, -8.2, 0], None, 1.0), (2.74, [-22.0, -8.2, 0], [0, 0, 0], 1.0)),
                            hide('ladder'), hide('graffiti')], effects=[], caption=0.2,
     sfx=[dict(f=0, kind='whoosh', gain_db=-14), dict(f=40, kind='buzz', gain_db=-18), dict(f=62, kind='whoosh', gain_db=-14)],
     note='a police car with a red/blue light bar rolls in and rolls away; the teens grin and stay')
# ================================================================= s10 spray paint on the side wall
shot('s10', 20.40, 21.09, 'storefront', 'with spray paint.',
     cam((0, (11.5, 0.6, 1.5), (6.3, 4.2, 1.5), 42), (0.69, (11.0, 0.8, 1.5), (6.3, 4.4, 1.5), 40)),
     chars=[ch('t7', [dict(t=0, pos=[7.2, 4.2], yaw=0)], design='teen_c', actions=[dict(type='reach', hand='R', target=[6.45, 4.8, 1.55], t0=0, t1=99, pose='grip')], props=[dict(type='box', hand='R', t0=-1, t1=99, w=0.06, h=0.16, color=[0.9, 0.2, 0.3])], expr=FACE(0, 'smile')),
            ch('t8', [dict(t=0, pos=[7.8, 2.9], yaw=20)], design='teen_d', actions=[GEST('cross', 'both')], expr=FACE(0, 'laugh'))],
     objects=mount_spk() + [hide('police'), hide('ladder'), objk('storefront', 'graffiti', (0, None, None, 0.001), (0.15, None, None, 1.0))], caption=0.2, grade=dict(exposure=0.7), sfx=[dict(f=0, kind='scratch', gain_db=-10, params=dict(d=0.7))],
     note='a teen spray-paints the side wall; colourful tags appear')
# ================================================================= s11 the owner has an idea
shot('s11', 21.09, 23.12, 'shopfloor', 'So he used a weird psychological trick',
     cam((0, (2.0, 4.6, 1.55), (3.4, 1.0, 1.6), 36), (2.03, (2.6, 4.0, 1.58), (3.4, 1.0, 1.65), 30)),
     chars=[ch('owner', [dict(t=0, pos=[3.3, 1.0], yaw=80)], actions=[GEST('chin', 'R', 0.2, 1.2), LOOK([0.0, 5.0, 2.2], 0.2, 1.2), GEST('hand_up', 'R', 1.3, 99), LOOK('camera', 1.3, 99)], expr=FACE(0, 'thinking', 1.3, 'smile'))],
     objects=[objk('shopfloor', 'sales_down', (0, None, None, 1.0)), objk('shopfloor', 'sales_up', (0, [0, 0, -800], None, 0.001))], caption=0.18, sfx=[dict(f=40, kind='ding', gain_db=-14)],
     note='owner thinks, then has the idea: finger up and a sly smile')
# ================================================================= s12 transit station
shot('s12', 23.12, 24.59, 'station', 'discovered by transit stations.',
     cam((0, (-8.8, 1.6, 1.5), (2.0, 2.6, 1.5), 50), (1.47, (-8.0, 1.7, 1.5), (2.2, 2.6, 1.5), 48)),
     chars=[ch('com1', [dict(t=-0.5, pos=[-8.5, 2.0], yaw=0), dict(t=1.47, pos=[-3.2, 2.1], yaw=0)], design='commuter', preroll=True, expr=FACE(0, 'neutral', 0.8, 'smile')),
            ch('com2', [dict(t=0, pos=[1.0, 3.6], yaw=-150)], design='shopper_old2', actions=[GEST('think', 'R')], expr=FACE(0, 'neutral', 0.7, 'relieved')),
            ch('com3', [dict(t=0, pos=[4.5, 2.6], yaw=200)], design='teen_b', actions=[LOOK([2.0, 1.8, 2.5])], expr=FACE(0, 'worried'))],
     objects=[objk('station', 'st_speaker', (0, None, None, 1.0), (0.2, None, None, 1.12), (0.3, None, None, 1.0), (0.65, None, None, 1.12), (0.75, None, None, 1.0), (1.1, None, None, 1.12), (1.2, None, None, 1.0))],
     effects=[dict(type='embers', box=[0.5, 3.5, 0.4, 1.8, 1.6, 3.2], count=40, speed=0.4, size=0.02, color=[1.0, 0.9, 0.6], strength=3)], caption=0.2,
     sfx=FOOT([10, 24, 36]) + [dict(f=4, kind='chime', gain_db=-14)], note='underground platform: a horn speaker plays classical music; commuters wait calmly, a teen frowns')
# ================================================================= s13-s15 the brain (mind stage)
shot('s13', 24.59, 27.82, 'mind', 'Brain scans show that complex classical music forces a',
     cam((0, (0.9, -2.4, 1.55), (0.0, 0.0, 1.28), 38), (3.23, (-0.9, -2.0, 1.4), (0.0, 0.0, 1.28), 30)),
     objects=[objk('mind', f'bar{k}', (0, None, None, 1.0)) for k in range(14)] + [objk('mind', 'brain_L', (0, None, None, 1.0), (1.0, None, None, 1.06), (2.0, None, None, 1.0), (3.2, None, None, 1.06)),
             objk('mind', 'brain_R', (0, None, None, 1.0), (1.0, None, None, 1.06), (2.0, None, None, 1.0), (3.2, None, None, 1.06))] + [hide(f'orb{k}') for k in range(8)],
     effects=[dict(type='dust', box=[-1.5, 1.5, -2, 1, 0.3, 2.2], count=180, speed=0.15, size=0.008, color=[0.5, 0.8, 1.0], strength=3)], grade=dict(exposure=1.15, characterAmbient3d=0.5), caption=0.82,
     sfx=[dict(f=0, kind='beep', gain_db=-16), dict(f=45, kind='beep', gain_db=-20, pitch=1.5)], note='glowing brain on a plinth; complex cyan patterns rise around it')
shot('s14', 27.82, 30.93, 'mind', 'restless teenage brain to actively process unfamiliar patterns—',
     cam((0, (0.0, -1.7, 1.55), (0.0, 0.0, 1.5), 34), (3.11, (0.8, -1.5, 1.5), (0.0, 0.0, 1.5), 30)),
     chars=[ch('teen', [dict(t=0, pos=[0.0, 0.2], yaw=-90)], design='teen_a', actions=[LOOK([1.0, -1.5, 1.6], 0, 1.2), LOOK([-1.0, -1.5, 1.2], 1.2, 2.2), LOOK([0.6, -1.5, 1.9], 2.2, 99)], expr=FACE(0, 'neutral', 1.0, 'worried'))],
     objects=[objk('mind', 'brain_L', (0, [0, 0, -800], None, 0.001)), objk('mind', 'brain_R', (0, [0, 0, -800], None, 0.001)), objk('mind', 'brain_cb', (0, [0, 0, -800], None, 0.001))] + [objk('mind', f'bar{k}', (0, [-0.9 + 0.14 * k, -0.9 - 0.3 * (k % 3), 0.5 + 0.9 * (k % 4) / 3], None, 1.0), (3.1, [-0.9 + 0.14 * k, -0.9 - 0.3 * (k % 3), 0.5 + 0.9 * ((k + 2) % 4) / 3], None, 1.0)) for k in range(14)] + [hide(f'orb{k}') for k in range(8)],
     effects=[dict(type='dust', box=[-1.5, 1.5, -2, 1, 0.3, 2.2], count=180, speed=0.15, size=0.008, color=[0.5, 0.8, 1.0], strength=3)], grade=dict(exposure=1.2, characterAmbient3d=0.6), caption=0.82,
     note='a teenager stands among drifting unfamiliar patterns (cyan bars), eyes darting')
shot('s15', 30.93, 35.26, 'mind', 'triggering mild subconscious irritation and making them feel completely out of place,',
     cam((0, (0.35, -1.25, 1.62), (0.0, 0.0, 1.6), 30), (4.33, (0.1, -0.95, 1.6), (0.0, 0.0, 1.6), 24)),
     chars=[ch('teen', [dict(t=0, pos=[0.0, 0.2], yaw=-90)], design='teen_a', actions=[LOOK('camera', 0.2, 1.4), LOOK([-1.0, -1.5, 1.5], 1.4, 2.6), dict(type='shake', t0=2.6, t1=3.6), LOOK('camera', 3.6, 99)],
                expr=FACE(0, 'neutral', 0.9, 'impatient', 2.1, 'awkward', 3.2, 'angry'))],
     objects=[hide(n) for n in ('brain_L', 'brain_R', 'brain_cb')] + [objk('mind', f'bar{k}', (0, [-0.9 + 0.14 * k, -1.4, 0.4], None, 1.0)) for k in range(14)] + [hide(f'orb{k}') for k in range(8)],
     effects=[dict(type='dust', box=[-1.5, 1.5, -2, 1, 0.3, 2.2], count=180, speed=0.15, size=0.008, color=[1.0, 0.4, 0.6], strength=3)], grade=dict(exposure=1.2, characterAmbient3d=0.6, flash=[[2.2, 0.5, 0.3]]), caption=0.84,
     sfx=[dict(f=66, kind='buzz', gain_db=-22)], note='close-up: the teen grows visibly irritated and awkward, shifting his eyes, a little frown')
# ================================================================= s16 older shoppers find it relaxing
shot('s16', 35.26, 37.38, 'shopfloor', 'while older shoppers find it relaxing.',
     cam((0, (5.6, 8.5, 1.7), (2.8, 4.8, 1.4), 44), (2.12, (4.9, 8.1, 1.65), (2.8, 4.8, 1.4), 40)),
     chars=[ch('o1', [dict(t=0, pos=[2.2, 5.0], yaw=100)], design='shopper_old', actions=[LOOK([1.6, 6.0, 1.2])], expr=FACE(0, 'smile', 1.0, 'relieved')),
            ch('o2', [dict(t=0, pos=[3.6, 4.3], yaw=200)], design='shopper_old2', actions=[LOOK([2.4, 4.6, 1.3]), dict(type='nod', t0=0.9, t1=1.5)], expr=FACE(0, 'relieved'))],
     objects=[objk('shopfloor', 'sales_down', (0, None, None, 1.0)), objk('shopfloor', 'sales_up', (0, [0, 0, -800], None, 0.001))], caption=0.2,
     effects=[dict(type='embers', box=[-5, 3, 3, 9, 0.8, 2.8], count=40, speed=0.3, size=0.02, color=[1.0, 0.85, 0.6], strength=3)], sfx=FOOT([20, 52]), note='two older shoppers browse, smiling and relaxed to the music')
# ================================================================= s17 twenty minutes pass (clock)
HOURS = lambda a0, a1, dur: [(0, None, [0, 0, 0], 1.0)]
shot('s17', 37.38, 39.07, 'shopfloor', 'Within twenty minutes of the first',
     cam((0, (2.4, 3.4, 2.2), (5.95, 3.4, 2.4), 28), (1.69, (2.9, 3.4, 2.3), (5.95, 3.4, 2.4), 22)),
     chars=[],
     objects=[objk('shopfloor', 'clock_min', (0, None, [0, 0, 0], 1.0), (1.69, None, [-360 * 1.0, 0, 0], 1.0)), objk('shopfloor', 'clock_hour', (0, None, [0, 0, 0], 1.0), (1.69, None, [-30, 0, 0], 1.0)),
              objk('shopfloor', 'sales_down', (0, None, None, 1.0)), objk('shopfloor', 'sales_up', (0, [0, 0, -800], None, 0.001))], caption=0.84,
     sfx=[dict(f=0, kind='tick', gain_db=-14), dict(f=10, kind='tick', gain_db=-14), dict(f=20, kind='tick', gain_db=-14), dict(f=30, kind='tick', gain_db=-14), dict(f=40, kind='tick', gain_db=-14)],
     note='wall clock: the minute hand spins through twenty minutes while the music plays')
# ================================================================= s18 first violin solo: speakers swell, crowd outside
shot('s18', 39.07, 41.52, 'storefront', 'violin solo, the entire crowd outside',
     cam((0, (-5.4, -9.5, 1.6), (0.0, -1.8, 1.7), 50), (2.45, (4.8, -8.6, 1.6), (0.0, -1.8, 1.7), 48), shake=0.1),
     chars=crowd(face='awkward'), objects=mount_spk(pulse=True), effects=[NOTES, dict(type='embers', box=[-5.5, 5.5, -4.5, -0.6, 0.3, 3.0], count=70, speed=0.3, size=0.02, color=[1.0, 0.85, 0.55], strength=3)],
     caption=0.2, sfx=[dict(f=0, kind='chime', gain_db=-8), dict(f=20, kind='chime', gain_db=-12, pitch=1.2)],
     note='wide, slow arc: the speakers swell with the violin; the crowd shifts uneasily')
# ================================================================= s19 uncomfortable -> wandering off
shot('s19', 41.52, 43.38, 'storefront', 'looked uncomfortable and wandered down the street.',
     cam((0, (-2.5, -8.5, 1.5), (0.0, -2.3, 1.45), 46), (1.86, (0.8, -8.5, 1.55), (0.3, -2.3, 1.45), 50)),
     chars=[ch(i, [dict(t=0, pos=[x, y], yaw=yaw), dict(t=0.5 + 0.12 * k, pos=[x, y], yaw=yaw + (60 if k % 2 else -60)), dict(t=1.86, pos=[x + (-9.0 if x < 0 else 9.0), y - 0.4], yaw=180 if x < 0 else 0)], design=d, preroll=False,
                actions=[GEST('cross', 'both')] if k % 2 else [GEST('hips', 'both')], expr=FACE(0, 'worried', 0.8, 'awkward')) for k, (i, d, x, y, yaw, g, f) in enumerate(CROWD)],
     objects=mount_spk(pulse=True), effects=[NOTES], caption=0.2, sfx=FOOT([30, 36, 42, 48, 54]), note='teens fidget uncomfortably, then drift off down the street in both directions')
# ================================================================= s20 night two: empty sidewalk
shot('s20', 43.38, 45.85, 'storefront', 'By night two, the sidewalk was completely empty',
     cam((0, (4.6, -7.4, 1.4), (-0.5, -2.4, 1.2), 44), (2.47, (0.0, -9.4, 1.6), (0.0, -2.0, 1.45), 52)),
     chars=[ch('cust', [dict(t=0.3, pos=[8.5, -3.3], yaw=180), dict(t=2.47, pos=[1.3, -2.6], yaw=180)], design='shopper_old2', preroll=False, expr=FACE(0, 'smile'))],
     objects=mount_spk(pulse=True), effects=[NOTES], caption=0.2, grade=dict(exposure=1.05), sfx=FOOT([14, 28, 42, 56, 70]),
     note='the sidewalk is empty; a calm customer strolls up to the glowing shop')
# ================================================================= s21 register: sales +30% (finale, fade out)
shot('s21', 45.85, 48.50, 'shopfloor', '—and sales jumped thirty percent without a single argument.',
     cam((0, (3.9, 5.8, 1.65), (3.9, 1.2, 1.5), 52), (2.65, (3.9, 4.8, 1.62), (3.9, 1.2, 1.5), 46)),
     chars=[ch('owner', [dict(t=0, pos=[3.0, 1.0], yaw=85)], actions=[GEST('fist_pump', 'R', 1.6, 99), LOOK('obj:sales_up', 0, 1.5)], expr=FACE(0, 'smile', 1.3, 'laugh')),
            ch('manager', [dict(t=0, pos=[4.8, 1.0], yaw=95)], actions=[LOOK('obj:sales_up', 0, 99), GEST('cross', 'both', 0.2, 1.4), dict(type='nod', t0=1.2, t1=2.0)], expr=FACE(0, 'surprised', 0.9, 'smile'))],
     objects=[objk('shopfloor', 'sales_down', (0, [0, 0, -800], None, 0.001)), objk('shopfloor', 'sales_up', (0, [3.9, 1.55, 1.74], [90, 0, 180], 1.0))], caption=0.18, grade=dict(exposure=0.45),
     sfx=[dict(f=8, kind='ding', gain_db=-10), dict(f=24, kind='chime', gain_db=-12), dict(f=60, kind='ding', gain_db=-12)], note='register screen shows the jump; owner pumps a fist, manager stunned then smiling, a customer waits calmly')
# ---------------------------------------------------------------- write
for a, b in zip(SH, SH[1:]): assert abs(a['end'] - b['start']) < 1e-6, (a['id'], b['id'])
assert abs(SH[0]['start']) < 1e-6 and abs(SH[-1]['end'] - 48.5) < 1e-6
plan = dict(fps=FPS, width=720, height=1280, output=[1080, 1920], character_style='3d', fade_in=6, fade_out=16, title='Mozart Outside the Convenience Store', music=dict(file='audio/music.mp3', gain_db=0), shots=SH)
json.dump(plan, open(os.path.join(HERE, 'shots.json'), 'w'), indent=1)
with open(os.path.join(HERE, 'shot_breakdown.md'), 'w') as f:
    f.write('# video_011 shot breakdown (generated by make_shots.py)\n\n| shot | start-end | frames | env | narration | staging | caption y |\n|---|---|---|---|---|---|---|\n')
    for s in SH: f.write(f"| {s['id']} | {s['start']:.2f}-{s['end']:.2f} | {int(round((s['end']-s['start'])*FPS))} | {s['env']} | {s['narration']} | {s['note']} | {s['caption']['y']} |\n")
print(len(SH), 'shots,', sum(int(round((s['end'] - s['start']) * FPS)) for s in SH), 'frames')
