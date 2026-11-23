"""video_008 shot generator -> storyboard/shots.json (+ framing report). Timings from analysis/timing_sheet.md (word-level cuts).
Environments: river (states dawn / fire), plain (day). Terrain heights from environments/_shared/terrain.py (ground_grid per shot)."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); PROJ = os.path.dirname(HERE); REPO = os.path.abspath(os.path.join(PROJ, '../..'))
sys.path.insert(0, REPO + '/production_engine/utilities'); sys.path.insert(0, PROJ + '/environments/_shared')
import ocean as O
import terrain as T
FPS = 30
RH, PH = T.river_h, T.plain_h

# ------------------------------------------------------------------ looks
DAWN_SKY = dict(type='sky', zenith=[0.07, 0.16, 0.40], horizon=[0.80, 0.55, 0.36], cloud=[0.98, 0.74, 0.56], cloud_dark=[0.30, 0.27, 0.36], cover=0.42, speed=0.01,
                sun=dict(dir=100, elev=18, color=[5.0, 3.6, 2.3], size=0.035))
GLOOM_SKY = DAWN_SKY | dict(zenith=[0.12, 0.16, 0.24], horizon=[0.55, 0.48, 0.42], cloud=[0.55, 0.50, 0.48], cloud_dark=[0.18, 0.18, 0.21], cover=0.75); GLOOM_SKY.pop('sun')
DUSK_SKY = dict(type='sky', zenith=[0.012, 0.016, 0.04], horizon=[0.20, 0.09, 0.06], cloud=[0.16, 0.07, 0.05], cloud_dark=[0.01, 0.012, 0.025], cover=0.55, speed=0.015, below=[0.02, 0.015, 0.02])
DAY_SKY = dict(type='sky', zenith=[0.06, 0.16, 0.42], horizon=[0.78, 0.62, 0.44], cloud=[1.0, 0.88, 0.74], cloud_dark=[0.42, 0.40, 0.44], cover=0.38, speed=0.012,
               sun=dict(dir=213, elev=16, color=[5.5, 3.9, 2.4], size=0.035))
SUNSET_SKY = DAY_SKY | dict(zenith=[0.06, 0.10, 0.28], horizon=[1.0, 0.46, 0.20], cloud=[1.0, 0.62, 0.40], cloud_dark=[0.30, 0.20, 0.28], cover=0.5, sun=dict(dir=213, elev=9, color=[7.0, 4.0, 2.0], size=0.04))
WAVES = O.preset('calm', scale=0.22, seed_dir=185, length_scale=0.35)
def river_water(cx, cy, fire=False, **kw):
    d = dict(type='ocean', level=-0.06, center=[cx, cy], waves=WAVES, rough=0.07, env_intensity=0.9, detail=0.25, foam_amount=0.06,
             deep=[0.016, 0.022, 0.016], scatter=[0.045, 0.05, 0.026], foam=[0.7, 0.66, 0.58],
             fog=dict(color=[0.55, 0.50, 0.46], density=0.0008))
    if fire:
        d.update(deep=[0.012, 0.008, 0.008], scatter=[0.09, 0.035, 0.012], env_intensity=1.0, fog=dict(color=[0.06, 0.035, 0.03], density=0.002))
    d.update(kw); return d

BOATS = [(-26.0, -2.4, 4), (-14.5, -1.6, -6), (-3.0, -2.2, 2), (8.5, -1.8, -3), (19.5, -2.5, 6), (30.0, -2.0, -2)]
def boat_line(i, k=3.4, z=0.75):
    x, y, yaw = BOATS[i]; a = math.radians(yaw); dx, dy = -math.sin(a) * k, math.cos(a) * k
    return [[round(x - dx, 2), round(y - dy, 2), z], [round(x + dx, 2), round(y + dy, 2), z + 0.5]]
def boat_fire(i, t0=-5.0, grow=1.0, h=3.6, count=650, strength=0.85):
    return dict(type='fire', line=boat_line(i), t0=t0, grow=grow, height=h, count=count, size=0.85, strength=strength, wind=[-0.25, 0.1], hot=[1.0, 0.78, 0.38])
def boat_smoke(i, n=26):
    x, y, _ = BOATS[i]; return dict(type='smoke', at=[x, y, 3.6], count=n, life=5.0, rise=9.0, size=3.2, opacity=0.32, wind=-3.0, color=[0.08, 0.07, 0.065])
def embers(c, n=260, sz=14):
    return dict(type='embers', box=[c[0] - sz, c[0] + sz, c[1] - 6, c[1] + 6, 0.5, 9], count=n, speed=1.2, size=0.011, color=[1.0, 0.42, 0.1], strength=1.4)
FIRE_LIGHTS = [dict(name='fire_boats', flicker=0.22, rate=0.8), dict(name='fire_camp', flicker=0.3, rate=1.3)]
HEARTHS = [(-6.0, 15.0), (3.0, 16.5), (11.0, 14.8), (-1.0, 22.0)]
def hearth_fire(i, s=1.0):
    x, y = HEARTHS[i]; z = RH(x, y)
    return [dict(type='fire', at=[x, y, z + 0.12], radius=0.3 * s, height=0.95 * s, count=160, size=0.22 * s, strength=0.6),
            dict(type='smoke', at=[x, y, z + 1.3], count=10, life=4.0, rise=3.5, size=0.9, opacity=0.18, wind=-0.8, color=[0.12, 0.1, 0.09])]


def cam(t, pos, target, fov=40, roll=0):
    return dict(t=t, pos=[round(v, 4) for v in pos], target=[round(v, 4) for v in target], fov=fov, roll=roll)


def grid(fn, x0, x1, y0, y1, dx=0.25):
    nx, ny = int(round((x1 - x0) / dx)) + 1, int(round((y1 - y0) / dx)) + 1
    return dict(x0=x0, y0=y0, dx=dx, nx=nx, ny=ny, h=[round(fn(x0 + i * dx, y0 + j * dx), 3) for j in range(ny) for i in range(nx)])


def P(x, y, fn=RH, dz=0.0):
    return [round(x, 3), round(y, 3), round(fn(x, y) + dz, 3)]


SHOTS = []
def shot(id, start, end, narration, env, state, camera, **kw):
    s = dict(id=id, start=start, end=end, narration=narration, env=env, state=state, camera=camera, transition_in=kw.pop('transition_in', {'type': 'cut'}))
    s.update(kw); SHOTS.append(s); return s


def ch(id, design, path, **kw):
    d = dict(id=id, design=design, path=path); d.update(kw); return d


def stand(x, y, yaw): return [dict(t=0, pos=[x, y], yaw=yaw)]
SPEAR = lambda **k: [dict(type='spear', hand='R', t0=-1, t1=99, tilt=k.pop('tilt', 6), side=k.pop('side', 12), **k)]
TORCH = lambda **k: [dict(type='torch', hand=k.pop('hand', 'R'), t0=-1, t1=99, tilt=k.pop('tilt', 18), side=k.pop('side', 15), **k)]
HIDE_SHARDS = ['pot_hero_shard*']
HIDE_BAN = ['rbanner_*']

# ================================================================== s01 dawn landing: the army marches up from the boats (over the general's shoulder)
shot('s01', 0.0, 3.32, 'After marching his army across a wide river into enemy territory,', 'river', 'dawn',
     dict(keys=[cam(0, (1.0, 12.6, RH(1.0, 12.6) + 2.9), (-1.0, -3.0, 0.3), 50), cam(3.32, (0.75, 11.5, RH(0.75, 11.5) + 2.55), (-1.0, -3.0, 0.5), 48)], far=2500, near=0.1),
     characters=[
         ch('general', 'general', stand(0.35, 8.9, -95), actions=[dict(type='look', target=[-2, 2, 1.2], t0=0, t1=1.6), dict(type='look', target=[2, 3, 1.5], t0=1.8, t1=9)], expr=[dict(t=0, face='determined')]),
         ch('soldier1', 'soldier1', [dict(t=-1, pos=[-3.9, 0.9]), dict(t=3.4, pos=[-2.5, 6.4])], preroll=True, props=SPEAR(), expr=[dict(t=0, face='determined')]),
         ch('soldier2', 'soldier2', [dict(t=-1, pos=[-1.3, 0.2]), dict(t=3.4, pos=[-0.5, 5.6])], preroll=True, props=SPEAR(), expr=[dict(t=0, face='neutral')]),
         ch('soldier3', 'soldier3', [dict(t=-1, pos=[1.9, 1.2]), dict(t=3.4, pos=[1.3, 6.8])], preroll=True, props=SPEAR(), expr=[dict(t=0, face='focused')]),
         ch('soldier4', 'soldier4', [dict(t=-1, pos=[3.8, 0.6]), dict(t=3.4, pos=[3.0, 6.0])], preroll=True, props=[dict(type='banner', hand='R', t0=-1, t1=99, flag=[0.56, 0.08, 0.06])], actions=[dict(type='hold', hand='R', at=[0.1, -0.1, 0.25], t0=-1, t1=9)]),
         ch('cmdr_a', 'cmdr_a', [dict(t=-1, pos=[-5.6, 1.6]), dict(t=3.4, pos=[-4.4, 6.6])], preroll=True, expr=[dict(t=0, face='neutral')])],
     effects=[DAWN_SKY, river_water(-2, 6)],
     grade=dict(exposure=0.92, vignette=0.28), hide=HIDE_SHARDS + ['banner_2'], ground_grid=grid(RH, -7, 6, -1, 11, 0.25), caption=dict(y=0.16))

# ================================================================== s02 dawn: the general points his sword at the boats: burn them
shot('s02', 3.32, 5.40, 'the general ordered his men to burn every single boat', 'river', 'dawn',
     dict(keys=[cam(0, (-2.4, 3.3, RH(-2.4, 3.3) + 1.25), (1.4, 8.2, RH(1.4, 8.2) + 1.75), 42), cam(2.08, (-2.2, 3.6, RH(-2.2, 3.6) + 1.2), (1.4, 8.2, RH(1.4, 8.2) + 1.75), 39)], far=2500, near=0.08),
     characters=[
         ch('general', 'general', [dict(t=0, pos=[1.5, 8.1], yaw=-110), dict(t=0.45, pos=[1.5, 8.1], yaw=-82)], props=[dict(type='sword', hand='R', t0=-1, t1=99, angle=0)],
            actions=[dict(type='reach', hand='R', target=[9.0, -2.0, 2.9], pose='fist', t0=0.2, t1=9, ease_in=0.3), dict(type='look', target=[4.5, 10.5, 1.9], t0=0.0, t1=0.8), dict(type='look', target=[-2.4, 3.3, 1.7], t0=0.9, t1=9),
                     dict(type='gesture', kind='fist_pump', hand='L', t0=0.7, t1=9)],
            expr=[dict(t=0, face='determined'), dict(t=0.4, face='angry')], talk=[[0.05, 1.9]]),
         ch('soldier3', 'soldier3', [dict(t=-0.6, pos=[5.6, 10.6]), dict(t=0.5, pos=[4.6, 8.8]), dict(t=2.4, pos=[1.2, 3.6])], preroll=True, props=TORCH(), expr=[dict(t=0, face='determined')]),
         ch('soldier1', 'soldier1', [dict(t=-0.6, pos=[-0.4, 11.0]), dict(t=0.9, pos=[-0.6, 9.0]), dict(t=2.4, pos=[-1.0, 5.8])], preroll=True, props=TORCH(), expr=[dict(t=0, face='focused')])],
     effects=[DAWN_SKY, river_water(1, 4)],
     grade=dict(exposure=0.92, vignette=0.3), hide=HIDE_SHARDS, ground_grid=grid(RH, -4, 8, 1, 13, 0.25), caption=dict(y=0.84))

# ================================================================== s03 fire: the boats burn
shot('s03', 5.40, 6.90, 'boat', 'river', 'fire',
     dict(keys=[cam(0, (7.5, 12.0, RH(7.5, 12.0) + 4.6), (-2.5, -2.5, 0.8), 50), cam(1.5, (7.1, 11.3, RH(7.1, 11.3) + 4.4), (-2.5, -2.5, 0.8), 48)], far=2500, near=0.1, shake=0.15),
     characters=[
         ch('soldier1', 'soldier1', stand(2.2, 4.4, -110), props=TORCH(), actions=[dict(type='gesture', kind='sword_up', hand='R', t0=0.2, t1=9)], expr=[dict(t=0, face='determined')]),
         ch('soldier4', 'soldier4', stand(3.4, 3.0, -95), props=TORCH(), expr=[dict(t=0, face='focused')], actions=[dict(type='look', target=[8.5, -1.8, 1.5], t0=0, t1=9)]),
         ch('soldier3', 'soldier3', [dict(t=0, pos=[0.2, 2.8], yaw=-100), dict(t=1.5, pos=[0.2, 2.8], yaw=-100)], props=TORCH(), actions=[dict(type='reach', hand='R', target=[-1.6, -0.4, 1.4], pose='fist', t0=0.0, t1=0.45, ease_in=0.2), dict(type='gesture', kind='present', hand='R', t0=0.45, t1=9)])],
     effects=[DUSK_SKY, river_water(2, 4, fire=True)] + [boat_fire(i, t0=-5 if i in (1, 3) else (0.35 if i == 2 else -2), h=4.0 if i != 0 else 3.0) for i in range(5)] + [boat_smoke(i) for i in (1, 2, 3)] + [embers((2, 0))],
     light_anim=[dict(name='fire_boats', keys=[[0, 0.75], [0.4, 0.8], [1.0, 1.0]], flicker=0.22, rate=0.8), dict(name='fire_camp', flicker=0.3)],
     grade=dict(exposure=1.05, vignette=0.34, characterAmbient3d=0.14), hide=HIDE_SHARDS, ground_grid=grid(RH, -3, 9, 0, 8, 0.25), caption=dict(y=0.84))

# ================================================================== s04 fire: a soldier smashes the iron cauldron
HP = (3.9, 15.2); gH = RH(*HP)
SH = json.load(open(PROJ + '/environments/river/bake/scene_meta.json'))['dynamic_rest_blender'] if os.path.exists(PROJ + '/environments/river/bake/scene_meta.json') else {}
def shard_flight(t_imp, t_end, seed=5):
    """ballistic shards from the pot centre outward; land on the terrain and stop. Returns (objects, final transforms)."""
    import random
    R = random.Random(seed); objs = []; final = {}
    for k in range(7):
        nm = f'pot_hero_shard_{k}'; rest = SH.get(nm, {}).get('pos', [HP[0], HP[1], gH + 0.4])
        dx, dy = rest[0] - HP[0], rest[1] - HP[1]; L = math.hypot(dx, dy) or 1; v = R.uniform(1.6, 3.0); vz = R.uniform(1.0, 2.6)
        spin = [R.uniform(-720, 720), R.uniform(-720, 720), R.uniform(-540, 540)]
        keys = [dict(t=0.0, pos=rest, rot=[0, 0, 0], scale=0.001), dict(t=round(t_imp - 1 / FPS, 3), pos=rest, rot=[0, 0, 0], scale=0.001)]
        t = t_imp; x, y, z = rest; landed = False; rx = ry = rz = 0.0
        while t <= t_end + 1e-6:
            tt = t - t_imp
            if not landed:
                x = rest[0] + dx / L * v * tt; y = rest[1] + dy / L * v * tt; z = rest[2] + vz * tt - 4.9 * tt * tt
                gz = RH(x, y) + 0.04
                rx, ry, rz = spin[0] * tt, spin[1] * tt, spin[2] * tt
                if z <= gz and tt > 0.05:
                    z = gz; landed = True; rx = 80 + (k * 37) % 40; ry = (k * 53) % 90
            keys.append(dict(t=round(t, 3), pos=[round(x, 3), round(y, 3), round(z, 3)], rot=[round(rx, 1), round(ry, 1), round(rz, 1)], scale=1))
            t += 1 / FPS
        final[nm] = keys[-1]; objs.append(dict(name=nm, keys=keys))
    return objs, final
SHARDS4, SHARD_FINAL = shard_flight(0.40, 1.70)
UP = [HP[0] - 0.05, HP[1] + 1.05, gH + 2.15]; DOWN = [HP[0], HP[1] + 0.45, gH + 1.15]; DOWN2 = [HP[0] + 0.3, HP[1] + 0.5, gH + 0.95]
smash = [dict(type='reach2', L=UP, R=[UP[0] + 0.08, UP[1], UP[2]], t0=-1, t1=0.27, ease_out=0.06),
         dict(type='reach2', L=DOWN, R=[DOWN[0] + 0.06, DOWN[1], DOWN[2]], t0=0.25, t1=0.72, ease_in=0.13, ease_out=0.1),
         dict(type='reach2', L=UP, R=[UP[0] + 0.08, UP[1], UP[2]], t0=0.7, t1=1.12, ease_in=0.2, ease_out=0.06),
         dict(type='reach2', L=DOWN2, R=[DOWN2[0] + 0.06, DOWN2[1], DOWN2[2]], t0=1.1, t1=9, ease_in=0.12),
         dict(type='bend', angle=8, t0=0.3, t1=9, ease_in=0.15), dict(type='look', target=[HP[0], HP[1], gH + 0.5], t0=-1, t1=9)]
shot('s04', 6.90, 8.56, 'and smash all their iron cooking pots to pieces.', 'river', 'fire',
     dict(keys=[cam(0, (6.0, 12.95, gH + 1.3), (3.95, 15.75, gH + 0.95), 46), cam(1.66, (5.8, 13.2, gH + 1.25), (3.95, 15.75, gH + 0.92), 44)], far=2500, near=0.05,
          impulses=[dict(t=0.40, amp=0.9, decay=0.3, freq=14), dict(t=1.22, amp=0.5, decay=0.25, freq=14)]),
     characters=[
         ch('soldier2', 'soldier2', stand(3.95, 16.25, -90), props=[dict(type='mallet', hand='R', t0=-1, t1=99)], actions=smash, expr=[dict(t=0, face='angry')]),
         ch('soldier1', 'soldier1', stand(1.6, 17.3, -40), props=TORCH(), actions=[dict(type='look', target=[HP[0], HP[1], gH + 0.5], t0=-1, t1=9)], expr=[dict(t=0, face='focused')])],
     objects=[dict(name='pot_hero', keys=[dict(t=0, pos=[HP[0], HP[1], round(gH, 3)], scale=1), dict(t=0.39, pos=[HP[0], HP[1], round(gH, 3)], scale=1), dict(t=0.4, pos=[HP[0], HP[1], round(gH - 2, 3)], scale=0.001)])] + SHARDS4,
     effects=[DUSK_SKY] + hearth_fire(1) + hearth_fire(0) +
             [dict(type='sparks', at=[HP[0], HP[1], gH + 0.55], t0=0.40, count=60, speed=3.5, life=0.5),
              dict(type='splash', at=[HP[0], HP[1], gH + 0.3], t0=0.40, spread=0.06, count=120, dir=0, elev=40, cone=170, speed=2.2, life=0.9, size=0.16, color=[0.30, 0.27, 0.24], opacity=0.5, gravity=3.0),
              dict(type='splash', at=[HP[0] + 0.3, HP[1] + 0.1, gH + 0.1], t0=1.22, spread=0.05, count=80, dir=0, elev=30, cone=170, speed=1.6, life=0.8, size=0.14, color=[0.30, 0.27, 0.24], opacity=0.45, gravity=3.0),
              dict(type='embers', box=[1, 7, 13, 19, 0.5, 4], count=80, speed=0.8, size=0.011, color=[1.0, 0.42, 0.1], strength=1.4)],
     light_anim=[dict(name='fire_camp', flicker=0.3, rate=1.3), dict(name='fire_boats', flicker=0.2)],
     grade=dict(exposure=1.0, vignette=0.34, characterAmbient3d=0.16), ground_grid=grid(RH, 0, 7, 12.5, 19, 0.25), caption=dict(y=0.16))

# after the smash the shards stay where they landed (later camp shots)
SHARD_REST = [dict(name=n, keys=[dict(t=0, pos=k['pos'], rot=k['rot'], scale=1)]) for n, k in SHARD_FINAL.items()]
POT_GONE = dict(name='pot_hero', keys=[dict(t=0, pos=[HP[0], HP[1], round(gH - 3, 3)], scale=0.001)])

# ================================================================== s05 fire: the commanders stare in horror
gC = RH(0, 13.2)
shot('s05', 8.56, 10.64, 'His commanders stared at him in horror.', 'river', 'fire',
     dict(keys=[cam(0, (0.05, 10.55, gC + 1.62), (0.1, 13.8, gC + 1.55), 44), cam(2.08, (0.05, 10.9, gC + 1.62), (0.1, 13.8, gC + 1.55), 41)], far=2500, near=0.05),
     characters=[
         ch('cmdr_a', 'cmdr_a', stand(-0.32, 13.55, -106), actions=[dict(type='look', target=[-2.6, 8.6, gC + 1.8], t0=-1, t1=9), dict(type='gesture', kind='shrug', t0=0.9, t1=9, hand='L')],
            expr=[dict(t=0, face='surprised'), dict(t=0.9, face='afraid')], talk=[[1.1, 1.5]]),
         ch('cmdr_b', 'cmdr_b', stand(0.5, 14.05, -100), actions=[dict(type='look', target=[-2.6, 8.6, gC + 1.8], t0=-1, t1=9), dict(type='lean', angle=-5, t0=0.3, t1=9)],
            expr=[dict(t=0, face='afraid')])],
     effects=[DUSK_SKY] + hearth_fire(1) + hearth_fire(3) + [embers((0, 10), n=120, sz=8)],
     light_anim=FIRE_LIGHTS, objects=[POT_GONE] + SHARD_REST,
     grade=dict(exposure=1.05, vignette=0.36, characterAmbient3d=0.16), ground_grid=grid(RH, -3, 3, 11, 16, 0.25), caption=dict(y=0.17))

# ================================================================== s06 plain: on the ridge; the enemy camp stretches to the horizon
gR = PH(0, -23.5)
shot('s06', 10.64, 13.34, 'They were outnumbered ten-to-one, deep behind enemy lines,', 'plain', 'day',
     dict(keys=[cam(0, (0.4, -30.0, gR + 1.8), (0.3, 30.0, 1.0), 44), cam(2.7, (0.6, -33.5, gR + 7.0), (0.0, 60.0, -3.0), 48)], far=3000, near=0.1),
     characters=[
         ch('general', 'general', stand(0.3, -23.4, 90), actions=[dict(type='look', target=[0, 60, 2], t0=-1, t1=9)]),
         ch('cmdr_a', 'cmdr_a', stand(-0.7, -23.9, 96), actions=[dict(type='look', target=[-20, 50, 2], t0=-1, t1=9)]),
         ch('cmdr_b', 'cmdr_b', stand(1.25, -24.0, 82), actions=[dict(type='look', target=[25, 50, 2], t0=-1, t1=1.3), dict(type='look', target=[-10, 60, 2], t0=1.4, t1=9)]),
         ch('soldier1', 'soldier1', stand(-1.6, -24.6, 98), props=SPEAR()), ch('soldier3', 'soldier3', stand(2.1, -24.8, 84), props=SPEAR())],
     effects=[DAY_SKY] + [dict(type='smoke', at=[x, y, 2.0], count=14, life=6.0, rise=14, size=4.0, opacity=0.16, wind=3.0, color=[0.55, 0.52, 0.5]) for x, y in ((-30, 70), (12, 90), (40, 64), (-8, 110))],
     grade=dict(exposure=1.0, vignette=0.28), hide=HIDE_BAN, ground_grid=grid(PH, -4, 4, -27, -21, 0.25), caption=dict(y=0.16))

# ================================================================== s07 fire: three sacks of rice - three days of food
gS = RH(5.65, 17.3)
SK = [[5.4, 17.2, gS + 0.62], [5.95, 17.0, gS + 0.62], [5.65, 17.65, gS + 0.62]]
shot('s07', 13.34, 15.10, 'with only three days of food left', 'river', 'fire',
     dict(keys=[cam(0, (4.15, 15.55, gS + 1.75), (5.8, 17.4, gS + 0.4), 42), cam(1.76, (4.3, 15.75, gS + 1.6), (5.8, 17.4, gS + 0.38), 39)], far=2500, near=0.05),
     characters=[ch('soldier4', 'soldier4', stand(6.75, 17.55, 180), props=[dict(type='bowl', hand='L', t0=-1, t1=99)],
                    actions=[dict(type='crouch', amount=0.28, t0=-1, t1=9), dict(type='bend', angle=22, t0=-1, t1=9), dict(type='hold', hand='L', at=[-0.12, -0.3, 0.3], t0=-1, t1=9),
                             dict(type='reach', hand='R', target=SK[0], t0=0.05, t1=0.62, ease_in=0.15, ease_out=0.12, pose='open'), dict(type='reach', hand='R', target=SK[1], t0=0.62, t1=1.1, ease_in=0.12, ease_out=0.12, pose='open'),
                             dict(type='reach', hand='R', target=SK[2], t0=1.1, t1=9, ease_in=0.12, pose='open'), dict(type='look', target=[5.65, 17.3, gS + 0.4], t0=-1, t1=9)],
                    expr=[dict(t=0, face='worried'), dict(t=1.2, face='sad')])],
     effects=[DUSK_SKY] + hearth_fire(1), light_anim=FIRE_LIGHTS, objects=[POT_GONE] + SHARD_REST, hide=['rack_0'],
     grade=dict(exposure=0.9, vignette=0.36, characterAmbient3d=0.16), ground_grid=grid(RH, 3, 9, 14, 20, 0.25), caption=dict(y=0.18))

# ================================================================== s08 fire: no way back - silhouettes before the burning boats
shot('s08', 15.10, 16.42, 'and zero way to retreat.', 'river', 'fire',
     dict(keys=[cam(0, (1.2, 10.8, RH(1.2, 10.8) + 2.1), (-3.0, -3.0, 1.4), 50), cam(1.32, (1.2, 10.3, RH(1.2, 10.3) + 2.5), (-3.0, -3.0, 1.2), 48)], far=2500, near=0.1),
     characters=[ch('soldier1', 'soldier1', stand(-1.63, 4.53, -100), props=SPEAR()), ch('soldier3', 'soldier3', stand(0.08, 4.33, -95), props=SPEAR()),
                 ch('general', 'general', stand(-0.54, 5.04, -104)), ch('soldier4', 'soldier4', stand(0.65, 3.43, -92), props=TORCH()),
                 ch('soldier2', 'soldier2', stand(-2.61, 4.09, -110), props=SPEAR())],
     effects=[DUSK_SKY, river_water(-1, 2, fire=True)] + [boat_fire(i, h=4.4) for i in range(6)] + [boat_smoke(i) for i in (0, 1, 2, 3, 4)] + [embers((-2, 1))],
     light_anim=[dict(name='fire_boats', flicker=0.25, rate=0.8), dict(name='fire_camp', flicker=0.3)], objects=[POT_GONE] + SHARD_REST,
     grade=dict(exposure=1.0, vignette=0.38, characterAmbient3d=0.12), ground_grid=grid(RH, -5, 4, 1, 8, 0.25), caption=dict(y=0.84))

# ================================================================== s09 fire: the general stares into the flames; behind him one officer whispers that he has gone insane
gW = RH(0.6, 6.5)
shot('s09', 16.42, 19.56, 'One officer whispered that the general had gone completely insane.', 'river', 'fire',
     dict(keys=[cam(0, (1.5, 3.6, RH(1.5, 3.6) + 1.68), (-0.3, 10.8, RH(-0.3, 10.8) + 1.45), 40), cam(3.14, (1.45, 3.95, RH(1.45, 3.95) + 1.66), (-0.3, 10.8, RH(-0.3, 10.8) + 1.45), 37)], far=2500, near=0.05),
     characters=[
         ch('general', 'general', stand(0.43, 6.43, -100), actions=[dict(type='look', target=[-2, -3, 1.4], t0=-1, t1=9)], expr=[dict(t=0, face='determined')], blinks=[1.3]),
         ch('cmdr_a', 'cmdr_a', stand(-0.15, 10.6, -78), actions=[dict(type='look', target='char:general:head', t0=-1, t1=1.7), dict(type='look', target='char:cmdr_b:head', t0=1.9, t1=9)],
            expr=[dict(t=0, face='worried'), dict(t=2.0, face='afraid')]),
         ch('cmdr_b', 'cmdr_b', stand(0.65, 11.3, -128), actions=[dict(type='look', target='char:cmdr_a:head', t0=0.1, t1=9), dict(type='lean', angle=12, t0=0.2, t1=9), dict(type='gesture', kind='whisper', t0=0.3, t1=9)],
            expr=[dict(t=0, face='worried'), dict(t=1.5, face='impatient')], talk=[[0.45, 2.4]])],
     effects=[DUSK_SKY] + hearth_fire(1) + hearth_fire(0) + [embers((0, 6), n=120, sz=6)],
     light_anim=FIRE_LIGHTS, objects=[POT_GONE] + SHARD_REST,
     grade=dict(exposure=1.05, vignette=0.36, characterAmbient3d=0.15), ground_grid=grid(RH, -3, 4, 2, 13, 0.25), caption=dict(y=0.85))

# ================================================================== s10 dawn (what usually happens): soldiers in line, boats waiting behind them
LINE = [('soldier1', -0.9, 6.0), ('soldier2', 0.9, 5.7), ('soldier3', 2.7, 6.1), ('soldier4', -2.7, 5.6)]
shot('s10', 19.56, 22.20, "You see, when soldiers know there's a boat waiting behind them,", 'river', 'dawn',
     dict(keys=[cam(0, (0.3, 13.6, RH(0.3, 13.6) + 1.9), (0.0, 1.5, 1.0), 40), cam(2.64, (0.3, 12.4, RH(0.3, 12.4) + 1.75), (0.0, 1.5, 1.05), 38)], far=2500, near=0.1),
     characters=[ch(n, n, stand(x, y, 90), props=SPEAR(), expr=[dict(t=0, face='focused')]) for n, x, y in LINE],
     effects=[GLOOM_SKY, river_water(0, 4)], grade=dict(exposure=0.95, vignette=0.32), hide=HIDE_SHARDS, ground_grid=grid(RH, -5, 5, 3, 9, 0.25), caption=dict(y=0.17))

# ================================================================== s11 dawn: one soldier keeps glancing back over his shoulder at the boats
gL = RH(-0.9, 6.0)
shot('s11', 22.20, 25.68, 'half their brain is always looking over their shoulder for an escape route.', 'river', 'dawn',
     dict(keys=[cam(0, (0.35, 7.85, gL + 1.6), (-0.95, 5.95, gL + 1.42), 34), cam(3.48, (0.25, 7.55, gL + 1.58), (-0.95, 5.95, gL + 1.42), 30)], far=2500, near=0.05),
     characters=[
         ch('soldier1', 'soldier1', [dict(t=0, pos=[-0.9, 6.0], yaw=90), dict(t=0.35, pos=[-0.9, 6.0], yaw=90), dict(t=0.6, pos=[-0.9, 6.0], yaw=135), dict(t=1.2, pos=[-0.9, 6.0], yaw=135),
                                      dict(t=1.45, pos=[-0.9, 6.0], yaw=90), dict(t=1.75, pos=[-0.9, 6.0], yaw=90), dict(t=2.0, pos=[-0.9, 6.0], yaw=140), dict(t=2.9, pos=[-0.9, 6.0], yaw=140), dict(t=3.15, pos=[-0.9, 6.0], yaw=96)],
            props=SPEAR(), actions=[dict(type='look', target=[-3.5, -2.5, 1.2], t0=0.35, t1=1.3, ease_in=0.2, ease_out=0.2),
                                            dict(type='look', target=[-4.5, -2.0, 1.0], t0=1.85, t1=3.0, ease_in=0.2, ease_out=0.25), dict(type='look', target=[0, 30, 1.6], t0=3.0, t1=9)],
            expr=[dict(t=0, face='focused'), dict(t=0.5, face='worried'), dict(t=2.0, face='afraid'), dict(t=3.1, face='worried')]),
         ch('soldier2', 'soldier2', stand(0.9, 5.7, 90), props=SPEAR())],
     effects=[GLOOM_SKY, river_water(-1, 3)], grade=dict(exposure=0.95, vignette=0.34), hide=HIDE_SHARDS, ground_grid=grid(RH, -3, 3, 4, 9, 0.25), caption=dict(y=0.16))

# ================================================================== s12 dawn: when it gets bloody they run for the river
RUN = [('soldier1', (0.2, 8.6), (-0.9, 3.4)), ('soldier2', (1.2, 7.9), (1.9, 2.6)), ('soldier3', (-0.6, 7.3), (-1.6, 2.1)), ('soldier4', (0.9, 6.7), (0.3, 1.6))]
chars12 = []
for i, (n, a, b) in enumerate(RUN):
    tt = 0.75 + 0.08 * i
    chars12.append(ch(n, n, [dict(t=0, pos=list(a), yaw=90), dict(t=tt, pos=list(a), yaw=90), dict(t=tt + 0.35, pos=list(a), yaw=-90 - 10 * (b[0] - a[0]), stop=True), dict(t=tt + 0.36, pos=list(a)), dict(t=2.5, pos=list(b))],
                     props=SPEAR(), actions=[dict(type='gesture', kind='spear_ready', t0=-1, t1=tt)], expr=[dict(t=0, face='worried'), dict(t=tt, face='afraid')]))
shot('s12', 25.68, 28.14, 'The moment a battle gets bloody, they run for the river.', 'river', 'dawn',
     dict(keys=[cam(0, (0.5, 12.2, RH(0.5, 12.2) + 1.7), (0.2, 2.0, 0.9), 46), cam(2.46, (0.5, 11.6, RH(0.5, 11.6) + 1.6), (0.0, 0.5, 0.8), 48)], far=2500, near=0.05, shake=0.35),
     characters=chars12, effects=[GLOOM_SKY, river_water(0, 0)],
     grade=dict(exposure=0.95, vignette=0.34), hide=HIDE_SHARDS, ground_grid=grid(RH, -7, 7, -1, 10, 0.25), caption=dict(y=0.2))

# ================================================================== s13 dawn after: burnt wrecks and smashed pots
WRECKS = [(40.0, -1.4), (46.5, -0.6), (52.5, -1.8)]
wreck_smoke = [dict(type='smoke', at=[x, y, 0.6], count=16, life=6.0, rise=6.0, size=2.2, opacity=0.22, wind=-1.4, color=[0.42, 0.40, 0.39]) for x, y in WRECKS]
shot('s13', 28.14, 30.26, 'By destroying their boats and their kitchens,', 'river', 'dawn',
     dict(keys=[cam(0, (39.6, 9.6, RH(39.6, 9.6) + 2.5), (44.0, 0.0, 0.3), 46), cam(2.12, (43.2, 9.4, RH(43.2, 9.4) + 2.2), (47.4, 1.6, 0.25), 44)], far=2500, near=0.1),
     effects=[GLOOM_SKY, river_water(44, 2)] + wreck_smoke + [dict(type='embers', box=[38, 55, -3, 2, 0.2, 3], count=60, speed=0.5, size=0.02, color=[1.0, 0.45, 0.12], strength=2.0)],
     grade=dict(exposure=0.95, vignette=0.32), hide=HIDE_SHARDS, caption=dict(y=0.8))

# ================================================================== s14 dawn after: he gives his men a simple choice
gG = RH(44.6, 6.9)
shot('s14', 30.26, 31.98, 'he gave his men a simple choice:', 'river', 'dawn',
     dict(keys=[cam(0, (46.2, 13.4, RH(46.2, 13.4) + 2.45), (44.6, 6.9, gG + 1.35), 36), cam(1.72, (46.1, 12.9, RH(46.1, 12.9) + 2.4), (44.6, 6.9, gG + 1.4), 33)], far=2500, near=0.05),
     characters=[
         ch('general', 'general', stand(44.6, 6.9, 78), actions=[dict(type='gesture', kind='two_fingers', hand='R', t0=0.62, t1=9), dict(type='look', target=[46.0, 12.0, 1.8 + RH(46, 12)], t0=-1, t1=9)],
            expr=[dict(t=0, face='determined')], talk=[[0.0, 1.6]]),
         ch('soldier1', 'soldier1', stand(44.85, 9.55, -100), props=SPEAR(), actions=[dict(type='look', target='char:general:head', t0=-1, t1=9)]),
         ch('soldier3', 'soldier3', stand(46.0, 9.75, -108), props=SPEAR(), actions=[dict(type='look', target='char:general:head', t0=-1, t1=9)])],
     effects=[GLOOM_SKY, river_water(45, 3)] + wreck_smoke, grade=dict(exposure=0.98, vignette=0.32), hide=HIDE_SHARDS, ground_grid=grid(RH, 41, 49, 5, 13, 0.25), caption=dict(y=0.17))

# ================================================================== s15 plain: the enemy camp - their food
gD = PH(28.0, 55.0)
pots15 = [(28.0, 55.0), (31.5, 58.5), (27.0, 61.0)]
shot('s15', 31.98, 34.44, 'either conquer the enemy camp and eat their food,', 'plain', 'day',
     dict(keys=[cam(0, (33.2, 50.6, PH(33.2, 50.6) + 1.7), (26.4, 55.6, 0.9 + gD), 44), cam(2.46, (32.4, 50.2, PH(32.4, 50.2) + 1.6), (26.0, 55.6, 0.9 + gD), 42)], far=3000, near=0.1),
     characters=[
         ch('enemy1', 'enemy1', stand(28.0, 55.95, -90), props=[dict(type='rod', hand='R', t0=-1, t1=99, length=0.9, angle=-50, color=[0.4, 0.28, 0.16])],
            actions=[dict(type='reach', hand='R', target=[28.0 + 0.15 * math.cos(a), 55.1 + 0.12 * math.sin(a), gD + 0.95], t0=i * 0.4, t1=i * 0.4 + 0.45, ease_in=0.2, ease_out=0.2) for i, a in enumerate([0, 2, 4, 1, 3, 5, 0])] + [dict(type='bend', angle=14, t0=-1, t1=9)],
            expr=[dict(t=0, face='smile')]),
         ch('enemy2', 'enemy2', [dict(t=-0.5, pos=[25.0, 58.8]), dict(t=2.6, pos=[21.2, 56.2])], preroll=True, props=[dict(type='sack', hand='R', t0=-1, t1=99, lift=0.05)], actions=[dict(type='gesture', kind='carry_high', t0=-1, t1=9)], expr=[dict(t=0, face='neutral')])],
     effects=[DAY_SKY] + [dict(type='smoke', at=[x, y, PH(x, y) + 0.75], count=14, life=3.0, rise=2.2, size=0.7, opacity=0.26, wind=0.6, color=[0.95, 0.95, 0.95]) for x, y in pots15]
             + [dict(type='fire', at=[x, y, PH(x, y) + 0.1], radius=0.3, height=0.55, count=60, size=0.3, strength=1.3) for x, y in pots15],
     grade=dict(exposure=1.0, vignette=0.28), hide=HIDE_BAN, ground_grid=grid(PH, 18, 32, 52, 62, 0.25), caption=dict(y=0.16))

# ================================================================== s16 dawn after: or starve to death in the dirt
gB = RH(45.6, 5.8)
shot('s16', 34.44, 36.32, 'or starve to death in the dirt.', 'river', 'dawn',
     dict(keys=[cam(0, (44.55, 7.85, gB + 1.45), (45.7, 5.7, gB + 0.05), 42), cam(1.88, (44.75, 7.45, gB + 1.15), (45.7, 5.7, gB + 0.05), 40)], far=2500, near=0.02),
     objects=[dict(name=f'pot_hero_shard_{k}', keys=[dict(t=0, pos=[round(45.7 + (0.45 + 0.08 * k) * math.cos(k * 0.95 + 0.3), 3), round(5.7 + (0.45 + 0.08 * k) * math.sin(k * 0.95 + 0.3), 3), round(RH(45.6, 5.8) + 0.02, 3)], rot=[95 + 9 * k, 15 * k, 51 * k], scale=1)]) for k in range(7)],
     effects=[GLOOM_SKY, dict(type='smoke', at=[45.9, 5.6, gB + 0.05], count=8, life=4.0, rise=0.4, size=0.6, opacity=0.08, wind=-1.2, color=[0.55, 0.5, 0.45])] + wreck_smoke[1:2],
     grade=dict(exposure=0.88, vignette=0.42), hide=['dirt_bowl'], caption=dict(y=0.8))

# ================================================================== s17 plain: the general raises his sword - charge
gR2 = PH(0.4, -23.2)
shot('s17', 36.32, 38.30, 'With nowhere left to run, his outnumbered troops', 'plain', 'day',
     dict(keys=[cam(0, (1.55, -20.4, gR2 - 0.2), (0.4, -23.2, gR2 + 1.95), 42), cam(1.98, (1.45, -20.6, gR2 - 0.25), (0.4, -23.2, gR2 + 2.05), 40)], far=3000, near=0.05),
     characters=[
         ch('general', 'general', stand(0.4, -23.2, 76), props=[dict(type='sword', hand='R', t0=-1, t1=99, angle=-55)],
            actions=[dict(type='gesture', kind='sword_up', hand='R', t0=0.25, t1=9, ease_in=0.35), dict(type='look', target=[0, 20, 3.5], t0=-1, t1=9), dict(type='gesture', kind='fist_pump', hand='L', t0=0.9, t1=9)],
            expr=[dict(t=0, face='determined'), dict(t=0.8, face='angry')], talk=[[0.85, 1.98]]),
         ch('soldier1', 'soldier1', stand(-2.2, -25.4, 82), props=SPEAR(), actions=[dict(type='gesture', kind='cheer', hand='R', t0=1.0, t1=9)], expr=[dict(t=0, face='determined'), dict(t=1.0, face='angry')], talk=[[1.1, 1.98]]),
         ch('soldier3', 'soldier3', stand(2.6, -25.9, 95), props=SPEAR(), actions=[dict(type='gesture', kind='cheer', hand='R', t0=1.15, t1=9)], expr=[dict(t=0, face='determined'), dict(t=1.1, face='angry')], talk=[[1.2, 1.98]]),
         ch('soldier4', 'soldier4', stand(-0.6, -27.0, 90), props=[dict(type='banner', hand='R', t0=-1, t1=99)], actions=[dict(type='hold', hand='R', at=[0.1, -0.1, 0.25], t0=-1, t1=9)])],
     effects=[DAY_SKY], grade=dict(exposure=1.02, vignette=0.3), hide=HIDE_BAN, ground_grid=grid(PH, -5, 5, -29, -19, 0.25), caption=dict(y=0.85))

# ================================================================== s18 plain: they charge like cornered wolves
RUNNERS = [('r1', 'soldier1', (-2.4, -19.6), (-2.9, -8.6)), ('r2', 'soldier2', (1.6, -20.6), (3.2, -9.0)), ('r3', 'soldier3', (-0.3, -22.4), (0.9, -10.4)),
           ('r4', 'soldier4', (3.8, -22.8), (5.8, -11.2)), ('r5', 'soldier2', (-4.6, -23.2), (-5.6, -12.2)), ('r6', 'soldier1', (1.9, -25.2), (2.6, -13.8)),
           ('r7', 'soldier3', (-2.0, -26.0), (-2.4, -14.8)), ('r8', 'soldier4', (5.6, -26.4), (6.9, -15.6))]
gC18 = PH(1.0, -8.8)
shot('s18', 38.30, 40.08, 'charged like cornered wolves.', 'plain', 'day',
     dict(keys=[cam(0, (0.9, -7.6, gC18 + 0.45), (0.0, -24.0, PH(0, -24) + 2.2), 50), cam(1.78, (0.9, -7.2, gC18 + 0.5), (0.0, -22.0, PH(0, -22) + 1.7), 52)], far=3000, near=0.05, shake=0.5),
     characters=[ch(i, d, [dict(t=-0.8, pos=[a[0], a[1] - 3.3]), dict(t=0, pos=list(a)), dict(t=2.7, pos=[b[0], b[1] + 2.0])], preroll=True, props=SPEAR(tilt=70 + 2 * k, side=8),
                    actions=[dict(type='gesture', kind='spear_ready', t0=-1, t1=9)], expr=[dict(t=0, face='angry')], talk=[[0.1, 1.7]] if k < 3 else []) for k, (i, d, a, b) in enumerate(RUNNERS)],
     effects=[DAY_SKY, dict(type='dust', box=[-7, 8, -26, -8, 0, 2.5], count=160, size=0.012, color=[0.75, 0.65, 0.5], strength=0.5)],
     grade=dict(exposure=1.0, vignette=0.32), hide=HIDE_BAN, ground_grid=grid(PH, -8, 9, -30, -6, 0.25), caption=dict(y=0.84))

# ================================================================== s19 plain: through the gate - the front lines break
gGt = PH(0, 46)
INVADERS = [('i1', 'soldier1', (-1.0, 37.0), (-2.6, 47.0)), ('i2', 'soldier3', (0.9, 36.2), (2.0, 46.2)), ('i3', 'general', (0.0, 35.0), (0.4, 44.4)),
            ('i4', 'soldier4', (-1.6, 34.2), (-1.4, 43.8)), ('i5', 'soldier2', (1.8, 33.6), (3.2, 43.2))]
chars19 = [ch(i, d, [dict(t=-0.5, pos=[a[0], a[1] - 2.0]), dict(t=0.5, pos=list(a)), dict(t=2.95, pos=list(b))], preroll=True,
              props=(SPEAR(tilt=65, side=8) if d != 'general' else [dict(type='sword', hand='R', t0=-1, t1=99, angle=-30)]),
              actions=[dict(type='gesture', kind=('spear_ready' if d != 'general' else 'sword_up'), hand='R', t0=-1, t1=9)], expr=[dict(t=0, face='angry')], talk=[[0.6, 2.0]] if d == 'general' else [])
           for i, d, a, b in INVADERS]
chars19 += [ch('enemy1', 'enemy1', [dict(t=0, pos=[-1.2, 43.2], yaw=-90), dict(t=0.55, pos=[-1.2, 43.2], yaw=-90), dict(t=0.95, pos=[-1.2, 43.2], yaw=110, stop=True), dict(t=0.96, pos=[-1.2, 43.2]), dict(t=2.72, pos=[-4.6, 49.0])],
               props=SPEAR(), expr=[dict(t=0, face='focused'), dict(t=0.4, face='afraid')]),
            ch('enemy2', 'enemy2', [dict(t=0, pos=[1.6, 44.2], yaw=-95), dict(t=0.5, pos=[1.6, 44.2], yaw=-95), dict(t=0.9, pos=[1.6, 44.2], yaw=70, stop=True), dict(t=0.91, pos=[1.6, 44.2]), dict(t=2.72, pos=[4.8, 49.6])],
               props=SPEAR(), expr=[dict(t=0, face='surprised'), dict(t=0.4, face='afraid')])]
shot('s19', 40.08, 42.80, "They tore through the enemy's front lines in hours,", 'plain', 'day',
     dict(keys=[cam(0, (2.8, 51.0, PH(2.8, 51) + 1.6), (0.0, 40.0, 2.3), 52), cam(2.72, (3.2, 52.0, PH(3.2, 52) + 1.75), (0.0, 40.0, 2.0), 54)], far=3000, near=0.05,
          impulses=[dict(t=0.42, amp=1.1, decay=0.35, freq=12)]),
     characters=chars19,
     objects=[dict(name='gate_L', keys=[dict(t=t, pos=[-3.0, 40.0, 0.0], rot=[0, 0, r], **({'ease': 'out'} if t == 0.62 else {})) for t, r in ((0, 0), (0.4, 0), (0.62, 88), (0.8, 80), (1.0, 84))]),
              dict(name='gate_R', keys=[dict(t=t, pos=[3.0, 40.0, 0.0], rot=[0, 0, r], **({'ease': 'out'} if t == 0.64 else {})) for t, r in ((0, 0), (0.4, 0), (0.64, -92), (0.84, -83), (1.05, -87))])],
     effects=[DAY_SKY, dict(type='splash', line=[[-3, 40.2, 0.5], [3, 40.2, 3.5]], t0=0.42, spread=0.08, count=160, dir=90, elev=30, cone=90, speed=5.0, life=0.9, size=0.09, color=[0.36, 0.26, 0.16], opacity=0.9, gravity=9.8),
              dict(type='splash', line=[[-3, 40.5, 0.2], [3, 40.5, 0.2]], t0=0.42, spread=0.4, count=140, dir=90, elev=25, cone=120, speed=2.4, life=1.6, size=0.8, color=[0.62, 0.55, 0.45], opacity=0.32, gravity=-0.4),
              dict(type='dust', box=[-6, 6, 38, 50, 0, 3], count=120, size=0.012, color=[0.8, 0.7, 0.55], strength=0.5)],
     grade=dict(exposure=1.0, vignette=0.3), hide=HIDE_BAN + ['qin_field_*'], ground_grid=grid(PH, -7, 7, 27, 51, 0.25), caption=dict(y=0.16))

# ================================================================== s20 plain: they capture the supplies
gS20 = PH(20.4, 53.0)
shot('s20', 42.80, 44.04, 'captured their supplies,', 'plain', 'day',
     dict(keys=[cam(0, (19.2, 57.6, gS20 + 1.45), (20.6, 52.4, gS20 + 1.45), 44), cam(1.24, (19.3, 57.3, gS20 + 1.5), (20.6, 52.4, gS20 + 1.5), 42)], far=3000, near=0.05),
     characters=[
         ch('soldier1', 'soldier1', stand(20.06, 54.4, 100), props=[dict(type='sack', hand='R', t0=-1, t1=99, lift=0.05)], actions=[dict(type='gesture', kind='carry_high', t0=-1, t1=9)], expr=[dict(t=0, face='laugh')], talk=[[0.2, 1.1]]),
         ch('soldier3', 'soldier3', stand(20.98, 53.1, 115), props=SPEAR(), actions=[dict(type='gesture', kind='cheer', t0=-1, t1=9)], expr=[dict(t=0, face='happy')], talk=[[0.3, 1.2]]),
         ch('soldier4', 'soldier4', [dict(t=-0.5, pos=[18.6, 51.6]), dict(t=1.6, pos=[20.4, 51.3])], preroll=True, props=[dict(type='sack', hand='R', t0=-1, t1=99, lift=-0.1)], actions=[dict(type='gesture', kind='carry_high', t0=-1, t1=9)], expr=[dict(t=0, face='smile')])],
     effects=[DAY_SKY], grade=dict(exposure=1.0, vignette=0.28), hide=HIDE_BAN, ground_grid=grid(PH, 15, 25, 49, 58, 0.25), caption=dict(y=0.85))

# ================================================================== s21 plain (sunset): nine banners raised one after another along the crest - nine straight victories
gE = PH(0.4, -21.5)
bearers = []
for i in range(9):
    x = -3.0 + i * 0.75; y = -26.4 + 0.35 * math.sin(i * 1.7); t0 = 0.12 + i * 0.15
    bearers.append(ch(f'b{i + 1}', ['soldier1', 'soldier2', 'soldier3', 'soldier4'][i % 4], stand(x, y, 90 + (i - 4) * 2), props=[dict(type='banner', hand='R', t0=-1, t1=99, flag=[0.58, 0.08, 0.06], side=0, tilt_keys=[[t0 - 0.05, 72], [t0 + 0.5, 3]])],
                      actions=[dict(type='hold', hand='R', at=[0.12, -0.3, 0.2], t0=-1, t1=t0 + 0.25), dict(type='gesture', kind='sword_up', hand='R', t0=t0, t1=9, ease_in=0.3)],
                      expr=[dict(t=0, face='determined'), dict(t=t0 + 0.2, face='happy')], talk=[[t0 + 0.3, 3.4]] if i % 3 == 1 else []))
shot('s21', 44.04, 47.60, 'and won nine straight battles without losing a single camp.', 'plain', 'day',
     dict(keys=[cam(0, (0.4, -13.6, PH(0.4, -13.6) + 0.55), (0.2, -26.0, PH(0.2, -26) + 2.3), 46), cam(3.56, (0.4, -12.2, PH(0.4, -12.2) + 2.2), (0.2, -26.0, PH(0.2, -26) + 2.0), 48)], far=3000, near=0.05),
     characters=[ch('general', 'general', stand(0.4, -21.5, 90), props=[dict(type='sword', hand='R', t0=-1, t1=99, angle=-60)],
                    actions=[dict(type='look', target=[0, 20, 3], t0=-1, t1=9), dict(type='gesture', kind='sword_up', hand='R', t0=1.55, t1=9, ease_in=0.35)], expr=[dict(t=0, face='determined'), dict(t=1.6, face='smile')])] + bearers,
     effects=[SUNSET_SKY], grade=dict(exposure=1.12, vignette=0.32), hide=HIDE_BAN, ground_grid=grid(PH, -6, 6, -29, -18, 0.25), caption=dict(y=0.84))

# ------------------------------------------------------------------ sound effects (f = frame inside the shot)
def L(kind, d, g, f=0, pan=0.0): return dict(f=f, kind=kind, gain_db=g, pan=pan, params=dict(d=d))
def E(kind, f, g, pan=0.0, pitch=1.0): return dict(f=f, kind=kind, gain_db=g, pan=pan, pitch=pitch)
SFX = {
 's01': [L('river', 3.4, -14), E('footstep', 6, -18, -0.3), E('footstep', 21, -18, 0.3), E('footstep', 37, -18, -0.2), E('footstep', 52, -18, 0.2), E('footstep', 68, -18, -0.1), E('footstep', 84, -18, 0.3)],
 's02': [L('river', 2.1, -18), E('whoosh', 6, -13, -0.2), E('footstep', 14, -16, 0.4), E('footstep', 24, -16, 0.2), E('footstep', 34, -16, 0.0)],
 's03': [L('fire', 1.6, -9), E('whoosh', 10, -12, -0.2), E('crackle', 20, -12, 0.3)],
 's04': [L('fire', 1.7, -15), E('whoosh', 2, -15), E('clang', 12, -7), E('clang', 37, -11, 0.2), E('thud', 37, -12)],
 's05': [L('fire', 2.1, -16), E('crackle', 30, -16, -0.3)],
 's06': [L('wind', 2.8, -14), E('drum', 20, -12), E('drum', 50, -12)],
 's07': [L('fire', 1.8, -16), E('paper', 6, -20), E('paper', 21, -20), E('paper', 35, -20)],
 's08': [L('fire', 1.4, -9), E('creak', 12, -14), E('crackle', 25, -13)],
 's09': [L('fire', 3.2, -15), E('crackle', 50, -16, -0.4)],
 's10': [L('river', 2.7, -15), L('wind', 2.7, -18)],
 's11': [L('river', 3.5, -16), E('whoosh', 12, -19), E('whoosh', 58, -19)],
 's12': [L('river', 2.5, -16), E('footstep', 40, -14, -0.3), E('footstep', 46, -14, 0.3), E('footstep', 52, -13, -0.2), E('footstep', 58, -13, 0.4), E('footstep', 63, -12, 0.0), E('footstep', 68, -12, -0.4)],
 's13': [L('wind', 2.2, -15), L('river', 2.2, -18), E('crackle', 20, -18, 0.2)],
 's14': [L('wind', 1.8, -16), L('river', 1.8, -19)],
 's15': [L('fire', 2.5, -16), E('knock', 10, -18, 0.3), E('knock', 34, -18, 0.3), E('footstep', 20, -18, 0.2), E('footstep', 40, -18, 0.1)],
 's16': [L('wind', 1.9, -14)],
 's17': [E('drum', 2, -10), E('whoosh', 9, -12), E('drum', 25, -9), L('roar', 1.2, -9, 30)],
 's18': [L('roar', 1.8, -8), E('drum', 0, -9), E('drum', 27, -9)] + [E('footstep', f, -12, ((f * 37) % 9 - 4) / 5) for f in range(3, 54, 4)],
 's19': [E('impact', 12, -6), E('creak', 14, -10), L('roar', 2.7, -10, 8)] + [E('footstep', f, -13, ((f * 31) % 9 - 4) / 5) for f in range(16, 80, 5)],
 's20': [L('cheer', 1.3, -9)],
 's21': [E('drum', 4, -10), E('drum', 47, -10)] + [E('whoosh', int((0.12 + i * 0.15 + 0.2) * FPS), -17, (i - 4) / 6) for i in range(9)] + [L('cheer', 2.8, -12, 14)],
}
for s_ in SHOTS: s_['sfx'] = SFX.get(s_['id'], [])

plan = dict(fps=FPS, width=720, height=1280, output=[1080, 1920], character_style='3d', fade_in=8, fade_out=18,
            music=dict(file='audio/music.mp3', gain_db=0), shots=SHOTS)
json.dump(plan, open(os.path.join(HERE, 'shots.json'), 'w'))
print('shots', len(SHOTS), 'end', SHOTS[-1]['end'])
