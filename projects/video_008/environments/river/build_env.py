"""video_008 / river: the far (enemy) bank of a wide river where the army has just landed. River along X (water level z = 0, flowing
toward -X), our shore at y ~ 0, land rising to +Y (terrain: _shared/terrain.py river_h).
Areas: landing beach (x -30..30, y -6..8) with six beached river boats (bows +Y); camp terrace (x -12..18, y 12..25): hearths with iron
cauldrons, rice sacks, tents, spear racks, red banners; wreck beach (x 38..54, y -5..9): three burnt hulls, smashed cauldrons.
DYNAMIC: pot_hero (+ pot_hero_shard_0..6) for the smash shot, at its rest place in the camp.
States: dawn (low warm sun from the east/+X, cool sky), fire (dusk; burning boats + campfire = flickering mask point lights)."""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import ancient as A
import terrain as T
import bmesh

K.new_scene(world_color=(0.42, 0.50, 0.62), world_strength=0.55)
K.world_state('dawn', (0.42, 0.50, 0.62), 0.55)
K.world_state('fire', (0.035, 0.04, 0.075), 1.0)
M = A.mats(K)
mud = K.mat_pbr('v8_mud', lib='mud_riverbank_01', tile=2.0)
grass = K.mat_pbr('v8_grass', lib='grass_dry_field_01', tile=3.0)


def terrain(name, x0, x1, y0, y1, step, fn, pick, mats_, no_lm=False):
    """grid mesh from a height function; faces split between materials by pick(x, y) -> index (one object per material)."""
    nx, ny = int(round((x1 - x0) / step)), int(round((y1 - y0) / step)); out = []
    for mi, mt in enumerate(mats_):
        bm = bmesh.new(); vid = {}
        def V(i, j):
            if (i, j) not in vid:
                x, y = x0 + i * step, y0 + j * step; vid[(i, j)] = bm.verts.new((x, y, fn(x, y)))
            return vid[(i, j)]
        for i in range(nx):
            for j in range(ny):
                cx, cy = x0 + (i + 0.5) * step, y0 + (j + 0.5) * step
                if pick(cx, cy) == mi:
                    bm.faces.new((V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1)))
        if len(bm.faces):
            o = K.from_bmesh(f'{name}_{mi}', bm, mt, collide=False, smooth=True); o['no_lightmap'] = no_lm; out.append(o)
    return out


def pick_near(x, y):
    edge = 6.5 + 1.2 * math.sin(x * 0.21) + 0.8 * math.sin(x * 0.57 + 1)
    camp = (-14 < x < 20) and (11 < y < 26)
    return 0 if (y < edge or camp) else 1


# near ground (lightmapped) + far ground (no lightmap)
terrain('ground', -36, 56, -8, 28, 0.5, T.river_h, pick_near, [mud, grass])
terrain('far_ground', -260, 300, 28, 200, 4.0, lambda x, y: T.river_h(x, 28) + 0.02 * (y - 28) + 1.5 * math.sin(x * 0.02) * T._ss(40, 120, y), lambda x, y: 1, [mud, grass], no_lm=True)
for side, (xa, xb) in (('W', (-260, -36)), ('E', (56, 300))):
    terrain(f'side_{side}', xa, xb, -8, 28, 2.0, T.river_h, lambda x, y: 0 if y < 6 else 1, [mud, grass], no_lm=True)
K.box('riverbed', (700, 400, 0.2), loc=(20, -200, -1.8), mat=K.mat_pbr('v8_bed', color=(0.14, 0.12, 0.09), rough=0.95), collide=False, bevel=0)['no_lightmap'] = True
# far bank (the side they came from): low bank, trees, hills
fb = K.mat_pbr('v8_farbank', color=(0.30, 0.32, 0.18), rough=0.95)
K.box('farbank', (900, 200, 3), loc=(20, -300, 0.2), mat=fb, collide=False, bevel=0)['no_lightmap'] = True
R = random.Random(4)
tm = K.mat_pbr('v8_tree', color=(0.16, 0.22, 0.11), rough=0.95)
trees = []
for i in range(70):
    x = -320 + i * 10 + R.uniform(-4, 4); y = -205 - R.uniform(0, 30); h = R.uniform(7, 14)
    trees.append(K.cylinder(f'ftree_{i}', h * 0.32, h, loc=(x, y, 1.6 + h / 2), mat=tm, collide=False, verts=8, r2=0.4, bevel=0))
K.join(trees, 'far_trees')['no_lightmap'] = True
hills = []
hm = K.mat_pbr('v8_hill', color=(0.30, 0.34, 0.36), rough=0.95)
for i in range(9):
    hills.append(K.cylinder(f'fhill_{i}', 160 + 40 * (i % 3), 50 + 25 * (i % 2), loc=(-500 + i * 130, -480 - 40 * (i % 2), 0), mat=hm, collide=False, verts=24, r2=30, bevel=0))
K.join(hills, 'far_hills')['no_lightmap'] = True
# inland hills behind the camp (enemy territory)
ih = []
for i in range(7):
    ih.append(K.cylinder(f'ihill_{i}', 120 + 30 * (i % 3), 30 + 15 * (i % 2), loc=(-300 + i * 110, 260 + 30 * (i % 2), 0), mat=K.mat_pbr('v8_ihill', color=(0.24, 0.28, 0.16), rough=0.95), collide=False, verts=24, r2=40, bevel=0))
K.join(ih, 'inland_hills')['no_lightmap'] = True

# ---------------- landing beach: six boats, bows on the mud, sterns in the river
BOATS = [(-26.0, -2.4, 4), (-14.5, -1.6, -6), (-3.0, -2.2, 2), (8.5, -1.8, -3), (19.5, -2.5, 6), (30.0, -2.0, -2)]
for i, (x, y, yaw) in enumerate(BOATS):
    b = A.boat(K, M, f'boat_{i}', (x, y, T.river_h(x, y + 3.5) - 0.25), yaw=yaw, seed=i)
    b.rotation_euler[0] = math.radians(-3.5)      # bow up the slope
# mooring stakes + coiled ropes
for i, (x, y, yaw) in enumerate(BOATS):
    K.cylinder(f'stake_{i}', 0.06, 1.0, loc=(x + 0.6, y + 6.2, T.river_h(x, y + 6.2) + 0.35), mat=M['pole'], collide=False, verts=8)

# ---------------- camp terrace
CAMP_Z = T.river_h(2, 18)
HEARTHS = [(-6.0, 15.0), (3.0, 16.5), (11.0, 14.8), (-1.0, 22.0)]
for i, (x, y) in enumerate(HEARTHS):
    A.hearth(K, M, f'hearth_{i}', (x, y, T.river_h(x, y)), seed=i)
    if i != 1:
        A.cauldron(K, M, f'pot_{i}', (x + 0.15, y - 0.1, T.river_h(x, y) + 0.05), scale=1.0)
# hero pot (DYNAMIC) beside hearth 1 on the ground + its shards (hidden under it until the smash)
HP = (3.9, 15.2)
hp = A.cauldron(K, M, 'pot_hero', (HP[0], HP[1], T.river_h(*HP)), scale=1.0); K.make_dynamic(hp)
for o, c in A.pot_shards(K, M, 'pot_hero_shard', n=7, seed=11):
    o.location = (HP[0] + c.x, HP[1] + c.y, T.river_h(*HP) + c.z)
# smashed pots already lying by hearth 2 and 0 (static)
for i, (x, y) in enumerate(((11.9, 16.0), (-4.6, 14.3))):
    for k, (o, c) in enumerate(A.pot_shards(K, M, f'camp_shard{i}', n=6, seed=20 + i, coll='STATIC')):
        o.location = (x + c.x * 2.2, y + c.y * 2.2, T.river_h(x, y) + 0.03); o.rotation_euler = (math.radians(70 + 20 * k), 0, math.radians(40 * k))
# rice sacks (three by the hero pot: 'three days of food') + supply pile
SACKS3 = [(5.4, 17.2), (5.95, 17.0), (5.65, 17.65)]
for i, (x, y) in enumerate(SACKS3):
    A.sack(K, M, f'sack3_{i}', (x, y, T.river_h(x, y)), s=0.75, rot_z=30 * i, seed=i)
for i in range(5):
    x, y = -9.5 + 0.7 * i, 19.5 + 0.3 * (i % 2)
    A.sack(K, M, f'sackp_{i}', (x, y, T.river_h(x, y)), s=0.85, rot_z=17 * i, seed=10 + i)
for i, (x, y, yaw) in enumerate(((-11.0, 23.5, 10), (15.5, 21.5, -15), (6.5, 24.5, 5), (-4.5, 26.0, -5))):
    A.tent(K, M, f'tent_{i}', (x, y, T.river_h(x, y) - 0.02), yaw=yaw)
A.spear_rack(K, M, 'rack_0', (8.0, 19.5, T.river_h(8, 19.5)), yaw=5)
A.spear_rack(K, M, 'rack_1', (-7.5, 12.4, T.river_h(-7.5, 12.4)), yaw=-8)
for i, (x, y) in enumerate(((-13.0, 13.5), (17.0, 13.0), (1.0, 11.6), (-2.5, 25.0), (13.0, 25.5))):
    A.banner(K, M, f'banner_{i}', (x, y, T.river_h(x, y)), color='red', H=5.0, yaw=200 + 7 * i)
# firewood stack + cooking ladle bench
K.box('bench_0', (1.6, 0.4, 0.45), loc=(1.4, 18.8, T.river_h(1.4, 18.8) + 0.225), mat=M['plank_dark'], collide=False, bevel=0.02)
for k in range(6):
    K.cylinder(f'wood_{k}', 0.07, 1.2, loc=(-2.5, 17.3 + 0.15 * (k % 3), T.river_h(-2.5, 17.3) + 0.07 + 0.13 * (k // 3)), rot=(0, 90, 0), mat=M['pole'], collide=False, verts=8)

# ---------------- wreck beach (morning after): three burnt hulls, smashed cauldrons, ash
for i, (x, y, yaw) in enumerate(((40.0, -1.4, 8), (46.5, -0.6, -10), (52.5, -1.8, 4))):
    A.boat(K, M, f'wreck_{i}', (x, y, T.river_h(x, y + 3) - 0.35), yaw=yaw, charred=True, broken=0.45, seed=30 + i)
for i, (x, y) in enumerate(((43.2, 5.2), (45.0, 6.4), (47.8, 5.6))):
    for k, (o, c) in enumerate(A.pot_shards(K, M, f'wreck_shard{i}', n=6, seed=40 + i, coll='STATIC')):
        o.location = (x + c.x * 2.5, y + c.y * 2.5, T.river_h(x, y) + 0.03); o.rotation_euler = (math.radians(60 + 25 * k), 0, math.radians(55 * k + 13 * i))
K.cylinder('ashpatch_0', 2.2, 0.02, loc=(44.0, 1.5, T.river_h(44, 1.5) + 0.01), mat=M['ash'], collide=False, verts=24)
bowl = K.lathe('dirt_bowl', [(0.0, 0.0), (0.05, 0.0), (0.075, 0.03), (0.085, 0.06)], loc=(45.6, 5.8, T.river_h(45.6, 5.8) + 0.002), mat=M['plank_dark'], collide=False, thickness=0.008)

# ---------------- lights
K.light('sun_dawn', 'SUN', loc=(0, 0, 50), target=(10.4, -59.1, 50 - 19.5), power=4.2, color=(1.0, 0.80, 0.58), radius=1.2, states=['dawn'])   # low sun from inland (azimuth 100 deg)
K.light('fire_boats', 'POINT', loc=(2.0, -1.2, 4.2), power=4200.0, color=(1.0, 0.50, 0.18), radius=3.5, states=['fire'])
K.light('fire_camp', 'POINT', loc=(3.0, 16.5, 1.15), power=380.0, color=(1.0, 0.55, 0.24), radius=0.6, states=['fire'])
# probes: beach, camp, wrecks
K.probe('probe_beach', (0, 3, 1.7), (-40, -60, -2), (40, 10, 20))
K.probe('probe_camp', (2, 18, 1.7), (-16, 10, 0), (20, 28, 12))
K.probe('probe_wreck', (46, 3, 1.7), (36, -40, -2), (58, 12, 15))
K.save(__file__)
