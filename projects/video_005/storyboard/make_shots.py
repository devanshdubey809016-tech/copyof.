"""video_005 shot plan generator -> storyboard/shots.json. Timings come from analysis/timing_sheet.md (word starts in vo_analysis.json);
shots tile 0 .. 47.80 s (VO end 47.36 + hold). Coordinates: Blender metres of each shot's environment (see environments/*/build_env.py).
python3 make_shots.py"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))

def cam(*keys, ease='inOut', shake=0.0, near=0.05, far=400):
    return dict(keys=[dict(t=k[0], pos=list(k[1]), target=list(k[2]), fov=k[3]) for k in keys], ease=ease, shake=shake, near=near, far=far)
def path(*keys):
    out = []
    for k in keys:
        d = dict(t=k[0], pos=list(k[1]))
        if len(k) > 2 and k[2] is not None:
            d['yaw'] = k[2]
        if len(k) > 3:
            d.update(k[3])
        out.append(d)
    return out
def ch(id, p, design=None, **kw):
    d = dict(id=id, design=design or id, path=p); d.update(kw); return d
def expr(*ks):
    return [dict(t=t, face=f) for t, f in ks]
UNPAINTED = [dict(t=0, L=0, R=0)]

# rump-eye world points of the hero cow standing at (0, 4) facing +X (animal2d: rump_eyes y 0.30, z 0.43; body a .72 b .36 c .30 h .95)
def eye_pt(cx, cy, yaw_deg, side):
    yl, zl = 0.30, (-0.43 if side == 'L' else 0.43); xl = -math.sqrt(1 - yl * yl - zl * zl)
    a = math.radians(yaw_deg); fx, fy = math.cos(a), math.sin(a); rx, ry = fy, -fx    # animal right = forward x down (blender)
    return [cx + fx * xl * 0.72 + rx * zl * 0.30, cy + fy * xl * 0.72 + ry * zl * 0.30, 0.95 + yl * 0.36]

shots = []
# ------------------------------------------------------------------ s01 neighbour admires his electric fence (0.00 - 2.80)
shots.append(dict(id='s01', start=0.0, end=2.80, env='homestead', narration='While his neighbors spent thousands of dollars on electric fences',
    camera=cam((0, (8.55, -2.75, 1.05), (11.0, 1.4, 1.15), 40), (2.8, (8.95, -2.05, 1.1), (11.0, 1.45, 1.2), 38)),
    characters=[ch('neighbour', path((0, (11.0, 0.95), 205)),
        actions=[dict(type='look', target=[10.47, 1.30, 1.25], t0=0, t1=1.4), dict(type='reach', hand='R', target=[10.5, 1.3, 1.36], t0=0.1, t1=1.4, pose='open'),
                 dict(type='gesture', kind='hips', hand='L', t0=-1, t1=9), dict(type='gesture', kind='hips', hand='R', t0=1.45, t1=9), dict(type='look', target='camera', t0=1.5, t1=9)],
        expr=expr((0, 'smile'), (1.6, 'happy')))],
    grade=dict(exposure=0.92, vignette=0.22), caption=dict(y=0.17)))
# ------------------------------------------------------------------ s02 rifleman on the lookout platform (2.80 - 5.30)
shots.append(dict(id='s02', start=2.80, end=5.30, env='homestead', narration='and rifles to stop lions from killing their cattle,',
    camera=cam((0, (19.2, -2.4, 0.9), (21.45, 2.3, 2.95), 32), (2.5, (19.5, -2.0, 0.95), (21.45, 2.3, 3.0), 29)),
    characters=[ch('rifleman', path((0, (21.5, 2.25), -60), (1.1, (21.5, 2.25), -60), (1.9, (21.5, 2.25), -115)),
        props=[dict(type='rifle', hand='R', t0=-1, t1=99, angle=78)],
        actions=[dict(type='hold', hand='R', at=[0.2, -0.1, 0.18], t0=-1, t1=99), dict(type='look', target=[30, -14, 2.0], t0=0, t1=1.2), dict(type='look', target=[12, -10, 1.0], t0=1.3, t1=9)],
        expr=expr((0, 'determined'), (1.4, 'focused')))],
    ground_height=2.0, grade=dict(exposure=0.92, vignette=0.22), caption=dict(y=0.82)))
# ------------------------------------------------------------------ s03 farmer grabs the bucket of white paint (5.30 - 7.55)
shots.append(dict(id='s03', start=5.30, end=7.55, env='homestead', narration='one farmer grabbed a bucket of white paint',
    camera=cam((0, (-2.45, -1.25, 1.25), (-3.95, 2.1, 0.95), 40), (2.25, (-2.3, -1.15, 1.25), (-3.3, 1.4, 1.0), 40)),
    characters=[ch('farmer', path((0, (-3.82, 2.68), -105), (1.2, (-3.82, 2.68), -105), (2.25, (-3.05, 1.35)), (3.0, (-2.6, 0.6))),
        props=[dict(type='brush', hand='L', t0=-1, t1=99, angle=20)],
        actions=[dict(type='reach', hand='R', target='obj:paint_bucket:grip:farmer', t0=0.05, t1=1.2, ease_in=0.4, ease_out=0.5, pose='grip'),
                 dict(type='hold', hand='R', at=[0.22, -0.52, 0.05], t0=0.7, t1=99, ease_in=0.5), dict(type='look', target=[-4.15, 2.0, 0.2], t0=0, t1=1.0)],
        expr=expr((0, 'determined'), (1.0, 'smile')))],
    objects=[dict(name='paint_bucket', attach=[dict(t0=0.6, t1=99, char='farmer', hand='R', orient='upright')])],
    grade=dict(exposure=0.92, vignette=0.22), caption=dict(y=0.17)))
# ------------------------------------------------------------------ s04 painting the eyes on the cow's rump (7.55 - 11.00)
EL, ER = eye_pt(0, 4.0, 0, 'L'), eye_pt(0, 4.0, 0, 'R')
def strokes(c, t0, t1, n=5, r=0.07):
    out = []; dt = (t1 - t0) / n
    for i in range(n):
        a = 2 * math.pi * i / n + 0.6; p = [c[0] - 0.17, c[1] + r * math.cos(a), c[2] + r * math.sin(a)]
        out.append(dict(type='reach', hand='R', target=p, t0=t0 + i * dt, t1=t0 + (i + 1) * dt + 0.12, ease=0.12, pose='grip'))
    return out
shots.append(dict(id='s04', start=7.55, end=11.00, env='homestead', narration='and painted giant cartoon eyeballs on his cows\' rear ends.',
    camera=cam((0, (-4.6, 4.85, 1.45), (-0.6, 3.7, 0.95), 36), (3.45, (-4.2, 4.75, 1.4), (-0.6, 3.7, 0.95), 32)),
    characters=[ch('cow_hero', path((0, (0.0, 4.0), 0)), actions=[dict(type='look', target='char:farmer:head', t0=1.0, t1=3.3)], chew=[[0, 1.0], [3.0, 9]],
                   paint=[dict(t=0.2, L=0, R=0), dict(t=1.6, L=1, R=0), dict(t=1.75, L=1, R=0), dict(t=3.15, L=1, R=1)], expr=expr((0, 'neutral'), (1.3, 'puzzled'))),
                ch('cow_b', path((0, (3.2, 9.8), 60)), actions=[dict(type='graze', t0=-1, t1=99)], paint=UNPAINTED),
                ch('farmer', path((0, (-1.1, 3.35), 30)), props=[dict(type='brush', hand='R', t0=-1, t1=99, angle=8)],
                   actions=strokes(EL, 0.2, 1.6) + strokes(ER, 1.75, 3.15) + [dict(type='look', target=[-0.62, 4.0, 1.06], t0=0, t1=99)],
                   expr=expr((0, 'focused'), (3.2, 'smile')))],
    objects=[dict(name='paint_bucket', keys=[dict(t=0, pos=[-1.5, 2.85, 0.0], rot=[0, 0, 30])])],
    grade=dict(exposure=0.92, vignette=0.22), caption=dict(y=0.1)))
# ------------------------------------------------------------------ s05 the whole village laughs (11.00 - 12.42)
shots.append(dict(id='s05', start=11.00, end=12.42, env='homestead', narration='The whole village laughed at him.',
    camera=cam((0, (4.3, 3.1, 1.5), (8.2, 3.45, 1.3), 44), (1.42, (4.5, 3.15, 1.5), (8.2, 3.45, 1.3), 42)),
    characters=[ch('villager_w', path((0, (8.35, 2.85), 170)), actions=[dict(type='gesture', kind='clap', hand='both', t0=-1, t1=9), dict(type='nod', t0=-1, t1=9), dict(type='lean', angle=-10, t0=-1, t1=9)], expr=expr((-1, 'laugh')), talk=[[0, 1.4]]),
                ch('villager_m', path((0, (7.75, 3.4), 185)), actions=[dict(type='point', hand='R', target=[0, 4, 1.1], t0=-1, t1=9), dict(type='nod', t0=-0.6, t1=9), dict(type='gesture', kind='hips', hand='L', t0=-1, t1=9)], expr=expr((-1, 'laugh')), talk=[[0.1, 1.4]]),
                ch('neighbour', path((0, (8.6, 4.05), 195)), actions=[dict(type='gesture', kind='hips', hand='both', t0=-1, t1=9), dict(type='lean', angle=-12, t0=-1, t1=9), dict(type='nod', t0=-0.3, t1=9)], expr=expr((-1, 'laugh')), talk=[[0, 1.4]])],
    grade=dict(exposure=0.92, vignette=0.22), caption=dict(y=0.17)))
# ------------------------------------------------------------------ s06 neighbour leans over the fence (12.42 - 17.00)
shots.append(dict(id='s06', start=12.42, end=17.00, env='homestead', narration='His neighbor leaned over the fence and asked if he was trying to scare the lions away or make them die laughing.',
    camera=cam((0, (3.5, 1.8, 1.75), (7.3, 4.6, 1.42), 31), (4.58, (3.75, 2.0, 1.72), (7.3, 4.6, 1.45), 28)),
    characters=[ch('neighbour', path((0, (7.62, 4.45), 180)),
                   actions=[dict(type='lean', angle=22, t0=0.15, t1=99, ease_in=0.5), dict(type='reach2', L=[7.09, 4.72, 1.12], R=[7.09, 4.18, 1.12], t0=0.15, t1=1.6, ease_in=0.5),
                            dict(type='gesture', kind='explain', hand='R', t0=1.5, t1=3.3), dict(type='look', target='char:farmer:head', t0=0, t1=99)],
                   talk=[[0.35, 1.6], [1.75, 3.0], [3.15, 4.3]], expr=expr((0, 'smile'), (3.3, 'laugh'))),
                ch('villager_w', path((0, (8.45, 5.75), 200)), actions=[dict(type='gesture', kind='chin', hand='R', t0=-1, t1=9)], expr=expr((-1, 'smile'), (3.4, 'laugh')), talk=[[3.5, 4.5]]),
                ch('farmer', path((0, (5.45, 3.98), 18)), props=[dict(type='brush', hand='R', t0=-1, t1=99, angle=40)],
                   actions=[dict(type='hold', hand='R', at=[0.16, -0.32, 0.22], t0=-1, t1=99), dict(type='look', target='char:neighbour:head', t0=0, t1=99), dict(type='shake', t0=3.9, t1=4.5)],
                   expr=expr((0, 'neutral'), (3.6, 'smile')))],
    grade=dict(exposure=0.92, vignette=0.22), caption=dict(y=0.17)))
# ------------------------------------------------------------------ s07 lions are ambush predators (17.00 - 19.45) — bush, dusk
DUSK = dict(exposure=1.0, vignette=0.3)
shots.append(dict(id='s07', start=17.00, end=19.45, env='bush', narration='You see, lions are ambush predators.',
    camera=cam((0, (0.0, -10.3, 0.6), (-3.35, -7.45, 0.5), 38), (2.45, (-0.1, -10.2, 0.6), (-2.5, -6.25, 0.5), 37)),
    characters=[ch('lioness', path((-1.0, (-3.45, -7.55)), (2.45, (-2.55, -6.15)), (3.5, (-2.25, -5.7))), preroll=True,
                   actions=[dict(type='crouch', amount=1.0, t0=-2, t1=99), dict(type='tail', mode='low', t0=-2, t1=99)], expr=expr((-1, 'focused')))],
    grade=DUSK, caption=dict(y=0.16)))
# ------------------------------------------------------------------ s08 a prey animal looking straight at them (19.45 - 22.50)
shots.append(dict(id='s08', start=19.45, end=22.50, env='bush', narration='They never charge a prey animal that is looking straight at them—',
    camera=cam((0, (-1.6, -5.6, 0.85), (-0.4, 1.8, 0.75), 36), (3.05, (-1.55, -5.3, 0.82), (-0.4, 1.8, 0.8), 32)),
    characters=[ch('lion_m', path((-1.0, (-1.4, -4.6)), (1.85, (-0.85, -2.95)), (2.0, (-0.85, -2.95), None, dict(stop=True))), preroll=True,
                   actions=[dict(type='crouch', amount=1.0, t0=-2, t1=99), dict(type='tail', mode='low', t0=-2, t1=99), dict(type='look', target=[0.1, 1.75, 0.95], t0=1.9, t1=99)],
                   expr=expr((-1, 'focused'), (1.95, 'surprised'))),
                ch('cow_plain', path((0, (-0.5, 2.05), 0)), actions=[dict(type='graze', t0=-1, t1=1.45, ease_out=0.4), dict(type='look', target='char:lion_m:head', t0=1.35, t1=99, ease_in=0.35)],
                   chew=[[0, 1.4]], expr=expr((0, 'neutral'), (1.6, 'focused')))],
    grade=DUSK, caption=dict(y=0.16)))
# ------------------------------------------------------------------ s09 the chase wastes energy (22.50 - 26.40)
shots.append(dict(id='s09', start=22.50, end=26.40, env='bush', narration='because once they lose the element of surprise, the chase wastes too much energy and risks an injury.',
    camera=cam((0, (2.3, -6.2, 0.9), (-0.55, -2.35, 0.65), 38), (3.9, (2.0, -6.3, 0.9), (-2.3, -3.55, 0.6), 38)),
    characters=[ch('lion_m', path((0, (-0.85, -2.95), 75), (1.3, (-0.85, -2.95), 75), (2.2, (-0.85, -2.95), 205), (3.9, (-2.9, -3.75))),
                   actions=[dict(type='crouch', amount=1.0, t0=-2, t1=0.9, ease_out=0.6), dict(type='look', target=[0.1, 1.75, 0.95], t0=-1, t1=1.3), dict(type='tail', mode='swish', t0=-1, t1=99)],
                   expr=expr((0, 'surprised'), (0.8, 'annoyed'))),
                ch('cow_plain', path((0, (-0.5, 2.05), 0)), actions=[dict(type='look', target='char:lion_m:head', t0=-1, t1=99)], expr=expr((-1, 'focused')))],
    grade=DUSK, caption=dict(y=0.16)))
# ------------------------------------------------------------------ s10 a cow's rear end, from a distance (26.40 - 30.05)
shots.append(dict(id='s10', start=26.40, end=30.05, env='bush', narration="And since a cow's rear end is the exact shape of a head from a distance,",
    camera=cam((0, (0.95, -9.2, 0.72), (1.0, 2.6, 1.02), 13), (3.65, (0.95, -9.0, 0.72), (1.0, 2.7, 1.02), 9)),
    characters=[ch('cow_hero', path((0, (1.0, 3.0), 90)), actions=[dict(type='graze', t0=-1, t1=99)], chew=[[0, 9]], blink=False, paint=[dict(t=0, L=1, R=1)])],
    grade=DUSK, caption=dict(y=0.16)))
# ------------------------------------------------------------------ s11 the stalking lion thinks it has been spotted (30.05 - 33.85)
shots.append(dict(id='s11', start=30.05, end=33.85, env='bush', narration='those painted eyes tricked every stalking lion into thinking it had been spotted.',
    camera=cam((0, (0.55, -4.35, 0.72), (0.25, -6.6, 0.74), 30), (3.8, (0.5, -4.6, 0.7), (0.25, -6.75, 0.72), 34)),
    characters=[ch('lion_m', path((-1.0, (0.3, -7.75)), (0.85, (0.27, -6.75)), (1.0, (0.27, -6.75), None, dict(stop=True))), preroll=True,
                   actions=[dict(type='crouch', amount=1.0, t0=-2, t1=99), dict(type='tail', mode='low', t0=-2, t1=0.9), dict(type='tail', mode='tuck', t0=0.9, t1=99)],
                   expr=expr((-1, 'focused'), (0.85, 'surprised'), (2.4, 'afraid')))],
    grade=DUSK, caption=dict(y=0.16)))
# ------------------------------------------------------------------ s12 four years: lions creep up behind the herd (33.85 - 37.00)
HERD = [('cow_hero', (0.6, 3.0), 90), ('cow_b', (-0.9, 4.2), 84), ('cow_c', (2.0, 4.5), 98), ('cow_d', (0.4, 5.9), 93)]
def herd(look_at=None, t_look=99):
    out = []
    for i, (cid, p, y) in enumerate(HERD):
        acts = [dict(type='graze', t0=-1, t1=99)]
        out.append(ch(cid, path((0, p, y)), actions=acts, chew=[[0, 9]], paint=[dict(t=0, L=1, R=1)]))
    return out
shots.append(dict(id='s12', start=33.85, end=37.00, env='bush', narration='For four straight years, lions crept up behind his herd,',
    camera=cam((0, (-3.8, -8.9, 1.75), (0.5, 1.2, 0.75), 36), (3.15, (-3.4, -9.1, 1.7), (0.5, 1.0, 0.75), 35)),
    characters=[ch('lioness', path((-1.0, (-1.8, -4.3)), (3.15, (-0.9, -1.6))), preroll=True, actions=[dict(type='crouch', amount=1.0, t0=-2, t1=99), dict(type='tail', mode='low', t0=-2, t1=99)], expr=expr((-1, 'focused'))),
                ch('lion_m', path((-1.0, (-0.2, -5.1)), (3.15, (0.3, -2.2))), preroll=True, actions=[dict(type='crouch', amount=1.0, t0=-2, t1=99), dict(type='tail', mode='low', t0=-2, t1=99)], expr=expr((-1, 'focused')))] + herd(),
    grade=DUSK, caption=dict(y=0.16)))
# ------------------------------------------------------------------ s13 two massive eyes stare back; the lions turn around (37.00 - 40.85)
shots.append(dict(id='s13', start=37.00, end=40.85, env='bush', narration='saw two massive eyes staring right back at them, and turned around without attacking once.',
    camera=cam((0, (0.45, -8.0, 0.85), (0.45, 3.5, 0.95), 30), (3.85, (0.4, -8.3, 0.85), (0.4, 3.0, 0.9), 32)),
    characters=[ch('lioness', path((-1.0, (-0.55, -3.75)), (0.6, (-0.35, -2.6)), (0.75, (-0.35, -2.6), None, dict(stop=True)), (2.1, (-0.35, -2.6), 85), (2.9, (-0.35, -2.6), 260), (3.85, (-1.2, -5.2))), preroll=True,
                   actions=[dict(type='crouch', amount=1.0, t0=-2, t1=2.0, ease_out=0.5), dict(type='crouch', amount=0.45, t0=2.0, t1=99, ease_in=0.3), dict(type='tail', mode='low', t0=-2, t1=1.0), dict(type='tail', mode='tuck', t0=1.0, t1=99)],
                   expr=expr((-1, 'focused'), (0.8, 'surprised'), (2.3, 'afraid'))),
                ch('lion_m', path((-1.0, (1.35, -4.2)), (0.7, (1.2, -3.0)), (0.85, (1.2, -3.0), None, dict(stop=True)), (2.3, (1.2, -3.0), 95), (3.1, (1.2, -3.0), 285), (3.85, (2.0, -5.3))), preroll=True,
                   actions=[dict(type='crouch', amount=1.0, t0=-2, t1=2.2, ease_out=0.5), dict(type='crouch', amount=0.4, t0=2.2, t1=99, ease_in=0.3), dict(type='tail', mode='low', t0=-2, t1=1.0), dict(type='tail', mode='tuck', t0=1.0, t1=99)],
                   expr=expr((-1, 'focused'), (0.9, 'surprised'), (2.5, 'annoyed')))] + herd(),
    grade=DUSK, caption=dict(y=0.16)))
# ------------------------------------------------------------------ s14 the neighbours lost forty cows (40.85 - 44.15)
shots.append(dict(id='s14', start=40.85, end=44.15, env='homestead', narration='Meanwhile, his neighbors with the expensive electric fences lost forty cows—',
    camera=cam((0, (16.0, -5.4, 1.55), (16.0, 0.4, 1.55), 36), (3.3, (16.0, -3.9, 1.5), (16.0, 0.4, 1.6), 33)),
    characters=[ch('neighbour', path((0, (15.45, -0.45), 262)), actions=[dict(type='tilt', angle=-12, t0=-1, t1=99), dict(type='gesture', kind='cross', hand='both', t0=-1, t1=99)], expr=expr((-1, 'sad'))),
                ch('rifleman', path((0, (16.6, -0.4), 282)), props=[dict(type='rifle', hand='R', t0=-1, t1=99, angle=-55)],
                   actions=[dict(type='look', target=[16.3, -2.0, 0.3], t0=-1, t1=1.6), dict(type='look', target=[15.45, -0.45, 1.6], t0=1.7, t1=99), dict(type='shake', t0=2.0, t1=2.9)], expr=expr((-1, 'sad'), (1.8, 'worried')))],
    grade=dict(exposure=0.92, vignette=0.26), caption=dict(y=0.11)))
# ------------------------------------------------------------------ s15 at his gate, asking to borrow his paintbrush (44.15 - 47.80)
shots.append(dict(id='s15', start=44.15, end=47.80, env='homestead', narration='and finally showed up at his gate asking to borrow his paintbrush.',
    camera=cam((0, (-3.75, -2.55, 1.72), (-1.95, -7.2, 1.3), 40), (3.65, (-3.6, -2.85, 1.7), (-1.95, -7.2, 1.3), 37)),
    characters=[ch('farmer', path((0, (-3.15, -4.75), -63)), props=[dict(type='brush', hand='R', t0=-1, t1=99, angle=75)],
                   actions=[dict(type='hold', hand='R', at=[0.2, -0.3, 0.2], t0=-1, t1=2.9), dict(type='hold', hand='R', at=[0.36, 0.12, 0.22], t0=2.4, t1=99, ease_in=0.4), dict(type='look', target=[-2.0, -7.0, 1.62], t0=0.4, t1=99)],
                   expr=expr((0, 'neutral'), (1.4, 'smile'), (2.9, 'happy'))),
                ch('neighbour', path((-1.0, (-1.2, -9.7)), (1.3, (-2.0, -7.0)), (1.6, (-2.0, -7.0), 115)), preroll=True,
                   actions=[dict(type='point', hand='R', target=[-3.0, -4.65, 1.4], t0=2.55, t1=99), dict(type='look', target='char:farmer:head', t0=1.0, t1=99)],
                   talk=[[1.95, 2.9]], expr=expr((-1, 'awkward'))),
                ch('rifleman', path((-1.0, (-0.2, -10.3)), (1.5, (-1.2, -7.7)), (1.8, (-1.2, -7.7), 120)), preroll=True,
                   actions=[dict(type='gesture', kind='shrug', hand='both', t0=2.2, t1=3.2), dict(type='look', target='char:farmer:head', t0=1.2, t1=99)], expr=expr((-1, 'awkward')))],
    grade=dict(exposure=0.92, vignette=0.22), caption=dict(y=0.17)))

# sound effects on the visible action frames (f = frame inside the shot); kept -10..-18 dB under the narration
SFX = {
    's01': [dict(f=20, kind='zap', gain_db=-13), dict(f=30, kind='clack', gain_db=-13, pitch=0.8)],
    's02': [dict(f=8, kind='clack', gain_db=-12, pitch=0.9), dict(f=46, kind='footstep', gain_db=-15)],
    's03': [dict(f=18, kind='clank', gain_db=-11), dict(f=40, kind='footstep', gain_db=-15), dict(f=50, kind='footstep', gain_db=-15),
            dict(f=52, kind='clank', gain_db=-17, pitch=1.2), dict(f=60, kind='footstep', gain_db=-15)],
    's04': [dict(f=f, kind='brush', gain_db=-12, pitch=0.9 + 0.05 * (i % 3)) for i, f in enumerate((6, 14, 23, 31, 40, 53, 61, 70, 78, 86))]
           + [dict(f=95, kind='moo', gain_db=-14, pitch=1.15, params=dict(d=0.75))],
    's05': [dict(f=f, kind='clack', gain_db=-16, pitch=1.4) for f in (4, 12, 20, 28)],
    's06': [dict(f=9, kind='thock', gain_db=-14, pitch=0.7)],
    's07': [dict(f=10, kind='rustle', gain_db=-13), dict(f=42, kind='rustle', gain_db=-14, pitch=0.9)],
    's08': [dict(f=15, kind='rustle', gain_db=-14), dict(f=44, kind='rustle', gain_db=-15), dict(f=58, kind='whoosh', gain_db=-15, pitch=1.4, params=dict(d=0.3))],
    's09': [dict(f=30, kind='growl', gain_db=-15), dict(f=70, kind='rustle', gain_db=-13), dict(f=95, kind='rustle', gain_db=-14, pitch=0.9)],
    's10': [dict(f=15, kind='chime', gain_db=-17)],
    's11': [dict(f=24, kind='whoosh', gain_db=-12, pitch=1.3, params=dict(d=0.3)), dict(f=72, kind='rustle', gain_db=-14)],
    's12': [dict(f=20, kind='rustle', gain_db=-15), dict(f=45, kind='moo', gain_db=-19, pitch=0.95), dict(f=62, kind='rustle', gain_db=-15, pitch=0.9)],
    's13': [dict(f=22, kind='whoosh', gain_db=-13, pitch=1.3, params=dict(d=0.3)), dict(f=75, kind='rustle', gain_db=-13), dict(f=100, kind='rustle', gain_db=-13, pitch=0.9)],
    's14': [dict(f=20, kind='zap', gain_db=-17)],
    's15': [dict(f=f, kind='footstep', gain_db=-14, pitch=0.9 + 0.1 * (i % 2)) for i, f in enumerate((6, 16, 26, 36))] + [dict(f=87, kind='ding', gain_db=-15)],
}
for sh in shots:
    sh['sfx'] = SFX.get(sh['id'], [])
plan = dict(fps=30, width=720, height=1280, output=[1080, 1920], fade_in=6, fade_out=14, shots=shots, music=dict(file='audio/music.mp3', gain_db=0))
# tiling check
for a, b in zip(shots, shots[1:]):
    assert abs(a['end'] - b['start']) < 1e-6, (a['id'], b['id'])
assert shots[0]['start'] == 0 and abs(shots[-1]['end'] - 47.80) < 1e-6
for s in shots:
    s.setdefault('transition_in', dict(type='cut'))
json.dump(plan, open(os.path.join(HERE, 'shots.json'), 'w'), indent=1)
print(len(shots), 'shots,', round(sum(s['end'] - s['start'] for s in shots) * 30), 'frames')
