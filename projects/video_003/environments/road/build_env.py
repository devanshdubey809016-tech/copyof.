"""video_003 / road: the 1904 marathon course outside St. Louis — a dusty, rutted dirt road through dry late-August farmland
under a harsh midday sun. Road along X (y = 0 centre, 5.2 m wide), post-and-rail fence on the north side (y = 4.3), telegraph
line on the south side (y = -4.2), a big shade oak at (5, -7.2) with a boulder (Carvajal's rest stop) at (5.2, -3.9), the
'ST. LOUIS 9 MI.' mile post at (-14, -3.3). Major asset: the 1904 touring car (DYNAMIC, _shared/car.py). Blender Z-up metres."""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bpy
import nature as N
from car import build_car
TEX = os.path.join(HERE, '../_shared/tex')

K.new_scene(world_color=(0.52, 0.66, 0.92), world_strength=0.6)
road = K.mat_image('dirt_road', os.path.join(TEX, 'dirt_road.png'), rough=0.95, tile=5.2)
field = K.mat_image('dry_field', os.path.join(TEX, 'dry_field.png'), rough=0.95, tile=4.0)
field_far = K.mat_pbr('field_far', color=(0.46, 0.42, 0.22), rough=0.95)
wood = K.mat_image('fence_wood', os.path.join(TEX, 'planks_weathered.png'), rough=0.85, tile=1.4)
bark = K.mat_pbr('oak_bark', color=(0.2, 0.16, 0.12), rough=0.9)
leaf = K.mat_pbr('oak_leaf', color=(0.15, 0.22, 0.07), rough=0.85)
leaf_far = K.mat_pbr('treeline_far', color=(0.2, 0.27, 0.14), rough=0.9)
hills = K.mat_pbr('hills_far', color=(0.48, 0.5, 0.28), rough=0.95)
grass = K.mat_pbr('grass_dry', color=(0.55, 0.48, 0.22), rough=0.9)
grass2 = K.mat_pbr('grass_green', color=(0.27, 0.32, 0.12), rough=0.9)
stone = K.mat_pbr('limestone', color=(0.52, 0.49, 0.44), rough=0.85)
pole_m = K.mat_pbr('pole_wood', color=(0.3, 0.24, 0.17), rough=0.85)
ins = K.mat_pbr('insulator_glass', color=(0.28, 0.5, 0.42), rough=0.15)
wire = K.mat_pbr('wire', color=(0.04, 0.04, 0.04), rough=0.6, metal=0.5)
barn_red = K.mat_pbr('barn_red_far', color=(0.38, 0.1, 0.07), rough=0.9)
white_far = K.mat_pbr('farmhouse_far', color=(0.75, 0.73, 0.68), rough=0.9)
roof_far = K.mat_pbr('roof_far', color=(0.18, 0.16, 0.15), rough=0.9)

# ground: road + near fields are lightmap receivers; far ground / hills are not (atlas density)
K.box('road', (90, 5.2, 0.1), loc=(0, 0, -0.05), mat=road, collide=False, bevel=0)
K.box('field_n', (90, 14, 0.1), loc=(0, 9.6, -0.05), mat=field, collide=False, bevel=0)
K.box('field_s', (90, 14, 0.1), loc=(0, -9.6, -0.05), mat=field, collide=False, bevel=0)
K.box('ground_far', (900, 900, 0.1), loc=(0, 0, -0.11), mat=field_far, collide=False, bevel=0)['no_lightmap'] = True

# roadside: fence, telegraph line, verge grass, stones
N.fence(K, 'fence_n', -44, 44, 4.3, wood, wood, seed=21, skip=[(18.5, 22.0)])
N.telegraph(K, 'telegraph', [-40, -22, -4, 14, 32], -4.2, pole_m, ins, wire)
r = random.Random(7); pts = []
for k in range(520):
    side = r.choice((-1, 1)); x = r.uniform(-44, 44); y = side * r.uniform(2.45, 4.4 if side > 0 else 6.0)
    if side < 0 and 3.6 < x < 7.2 and -4.6 < y < -3.2: continue   # keep the boulder clear
    pts.append((x, y))
N.tufts(K, 'verge_tufts', pts, grass, seed=8)
N.tufts(K, 'verge_tufts_green', [(r.uniform(-44, 44), r.choice((-1, 1)) * r.uniform(2.6, 3.4)) for _ in range(160)], grass2, seed=9, h=(0.1, 0.25))
N.tufts(K, 'field_tufts', [(r.uniform(-44, 44), r.choice((-1, 1)) * r.uniform(4.5, 16)) for _ in range(700)], grass, seed=10, h=(0.25, 0.6))
for k in range(26):   # stones in the ruts and verges
    x = r.uniform(-42, 42); y = r.uniform(-2.8, 2.8); s = r.uniform(0.04, 0.12)
    N.rock(K, f'pebble{k}', (x, y, s * 0.15), (s, s * 0.8, s * 0.5), stone, seed=30 + k, collide=False)['no_lightmap'] = True
N.rock(K, 'boulder', (5.2, -3.95, 0.12), (0.55, 0.42, 0.36), stone, seed=3, squash=0.9)
N.rock(K, 'boulder_b', (6.1, -4.5, 0.05), (0.3, 0.25, 0.2), stone, seed=4)

# trees: the shade oak by the boulder + scattered field trees
N.tree(K, 'oak_shade', (5.0, -7.4), h=8.0, spread=3.8, seed=2, leaf=leaf, bark=bark, blobs=13)
for k, (x, y, h) in enumerate(((-21, 8.5, 7.0), (24, 9.5, 8.5), (-35, -9.5, 6.5), (36, -12, 7.5), (-6, 14, 6.0))):
    N.tree(K, f'tree{k}', (x, y), h=h, spread=h * 0.45, seed=40 + k, leaf=leaf, bark=bark)

# mile post facing the road (+Y)
K.box('milepost', (0.1, 0.1, 1.5), loc=(-14, -3.3, 0.75), mat=pole_m, bevel=0.01)
K.box('mileboard', (1.0, 0.04, 0.5), loc=(-14, -3.25, 1.25), mat=wood, bevel=0.006)
K.decal('mile_sign', K.mat_image('mile_sign', os.path.join(TEX, 'sign_mile.png'), rough=0.85), (0.98, 0.48), loc=(-14, -3.228, 1.25), rot=(90, 0, 180))

# far: rolling hills, tree lines, a farmstead on the horizon
N.far_hills(K, 'hills', hills, seed=11)
tl = [(x, 38 + 6 * math.sin(x / 9)) for x in range(-120, 121, 7)] + [(x, -42 + 5 * math.sin(x / 7)) for x in range(-120, 121, 8)]
N.tree_line(K, 'treeline', leaf_far, tl, seed=13)
for nm, (x, y, w, d, h, m) in {'barn': (92, 74, 12, 8, 7, barn_red), 'house': (110, 68, 9, 8, 6, white_far)}.items():
    K.box(f'farm_{nm}', (w, d, h), loc=(x, y, h / 2), mat=m, collide=False, bevel=0)['no_lightmap'] = True
    K.extrude(f'farm_{nm}_roof', [(-w / 2 - 0.3, -d / 2 - 0.3), (w / 2 + 0.3, -d / 2 - 0.3), (w / 2 + 0.3, d / 2 + 0.3), (-w / 2 - 0.3, d / 2 + 0.3)], 0.3, loc=(x, y, h), mat=roof_far)['no_lightmap'] = True
    K.box(f'farm_{nm}_ridge', (w + 0.4, 0.4, 2.2), loc=(x, y, h + 1.15), rot=(0, 0, 0), mat=roof_far, collide=False, bevel=0)['no_lightmap'] = True

# the car (DYNAMIC; placed by shots)
build_car(K, loc=(-30, -1.0, 0), yaw=0)

# hand props for the Hicks scene (DYNAMIC, rest hidden below ground; attached to hands in shots). Labels face -Y and +Y.
amber = K.mat_pbr('amber_glass', color=(0.36, 0.16, 0.04), rough=0.08)
green_g = K.mat_pbr('bottle_green', color=(0.1, 0.2, 0.08), rough=0.08)
cork = K.mat_pbr('cork', color=(0.55, 0.4, 0.25), rough=0.9)
def bottle(name, prof, glass_m, label_img, lsize, lz, loc):
    parts = [K.lathe(f'{name}_glass', prof, mat=glass_m, steps=20, collide=False)]
    top = prof[-1]; parts.append(K.cylinder(f'{name}_cork', top[0] * 0.9, 0.02, loc=(0, 0, top[1] + 0.008), mat=cork, verts=12, collide=False))
    lm = K.mat_image(f'{name}_label', os.path.join(TEX, label_img), rough=0.8); rmax = max(p[0] for p in prof)
    for sgn, rz in ((-1, 0), (1, 180)):
        parts.append(K.decal(f'{name}_lab{sgn}', lm, lsize, loc=(0, sgn * (rmax + 0.0015), lz), rot=(90, 0, rz)))
    ob = K.join(parts, name, origin=(0, 0, 0)); ob.location = loc; K.make_dynamic(ob); ob['collide'] = False; ob['no_lightmap'] = True
    return ob
bottle('vial', [(0.0, 0.0), (0.017, 0.0), (0.018, 0.06), (0.012, 0.072), (0.008, 0.08), (0.009, 0.088)], amber, 'label_strychnine.png', (0.03, 0.04), 0.032, (-30, -8, -2))
bottle('brandy', [(0.0, 0.0), (0.035, 0.0), (0.036, 0.12), (0.03, 0.15), (0.012, 0.18), (0.012, 0.22)], green_g, 'label_brandy.png', (0.056, 0.075), 0.065, (-30, -8.5, -2))

# light: harsh high sun from the south-south-east, bright hazy sky
K.light('sun', 'SUN', rot=(33, 0, 22), power=6.0, color=(1.0, 0.93, 0.80), radius=0.6, mode='mask')
K.probe('roadprobe', loc=(0, 0, 1.6), box_min=(-45, -16, 0), box_max=(45, 16, 14))
K.save(__file__)
