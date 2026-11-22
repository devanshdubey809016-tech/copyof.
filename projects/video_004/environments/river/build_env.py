"""video_004 / river: the Mississippi at St. Louis, June 1874 — the new three-span steel tubular arch bridge seen from the river.
Bridge axis +X (west = St. Louis levee and warehouses, east = Illinois flats); water z = 0, road top z = 27 (see _shared/bridgekit.py).
States: default (late-morning sun from the south-east), gold (low evening sun from the west). Sky domes are DYNAMIC emissive cards
(never bake occluders); each shot hides the dome it does not use. Moving steamboat 'boat_moving' is DYNAMIC."""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bridgekit as BK
import bmesh, bpy
from mathutils import Vector
TEX = os.path.join(HERE, '../_shared/tex'); T = lambda n: os.path.join(TEX, n)
R = random.Random(4)

K.new_scene(world_color=(0.42, 0.56, 0.8), world_strength=0.55)
M = dict(steel=K.mat_pbr('bridge_steel', color=(0.16, 0.18, 0.18), rough=0.5), steel_dark=K.mat_pbr('deck_steel', color=(0.11, 0.12, 0.12), rough=0.6),
         road=K.mat_image('road_planks', T('planks.png'), rough=0.85, tile=4.0), walk=K.mat_image('walk_planks', T('planks_dark.png'), rough=0.85, tile=4.0),
         curb=K.mat_image('curb_granite', T('granite.png'), rough=0.7, tile=4.0), iron=K.mat_pbr('cast_iron', color=(0.07, 0.075, 0.08), rough=0.45),
         lamp_glass=K.mat_pbr('lamp_glass_day', color=(0.75, 0.78, 0.74), rough=0.1))
stone = K.mat_image('pier_ashlar', T('ashlar.png'), rough=0.85, tile=4.0)
water = K.mat_image('river_water', T('river_ripples.png'), rough=0.16, tile=30.0)
levee = K.mat_image('levee_cobbles', T('cobbles.png'), rough=0.8, tile=2.0)
grass = K.mat_pbr('bank_grass', color=(0.21, 0.28, 0.11), rough=0.95); mud = K.mat_pbr('bank_mud', color=(0.24, 0.2, 0.14), rough=0.95)
roof = K.mat_pbr('roof_tar', color=(0.16, 0.14, 0.13), rough=0.9); cornice = K.mat_pbr('cornice_stone', color=(0.62, 0.58, 0.5), rough=0.8)
FAC = [K.mat_image(n, T(n + '.png'), rough=0.85, tile=12.0) for n in ('wh_cotton', 'wh_grain', 'wh_plain', 'wh_hardware')]
TM = dict(bark=K.mat_pbr('bark', color=(0.2, 0.15, 0.1), rough=0.95), leaf=K.mat_pbr('leaf_summer', color=(0.17, 0.27, 0.09), rough=0.9))

# ---------------- water, banks
K.box('water', (4200, 4200, 0.1), loc=(0, 0, -0.05), mat=water, collide=False, bevel=0)['no_lightmap'] = True
def prism(name, pts_xz, y0, y1, mat, lm=False):          # extrude an X-Z profile along Y
    bm = bmesh.new(); a = [bm.verts.new((x, y0, z)) for x, z in pts_xz]; b = [bm.verts.new((x, y1, z)) for x, z in pts_xz]; n = len(pts_xz)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(list(reversed(a))); bm.faces.new(b); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = K.from_bmesh(name, bm, mat, collide=False); o['no_lightmap'] = not lm; return o
prism('levee_slope', [(-262, -1.0), (-262, 0.2), (-332, 7.0), (-332, -1.0)], -1300, 1300, levee)
prism('front_street', [(-332, -1.0), (-332, 7.0), (-1400, 7.0), (-1400, -1.0)], -1300, 1300, K.mat_image('street_cobbles', T('cobbles.png'), rough=0.85, tile=2.0))
prism('east_bank', [(262, -1.0), (262, 0.3), (272, 2.6), (1500, 3.0), (1500, -1.0)], -1300, 1300, mud)
prism('east_meadow', [(272, 2.62), (1500, 3.02), (1500, 2.9), (272, 2.5)], -1300, 1300, grass)

# ---------------- bridge: piers, abutments, approach viaduct, steel, deck, railings, lamps
def pier(name, x):
    bm = bmesh.new(); pts = [(-8, -11), (8, -11), (8, 11), (0, 17), (-8, 11)] ; pts = [(-8, -17 + 6), (0, -17), (8, -11), (8, 11), (0, 17), (-8, 11)]
    top = [bm.verts.new((x + px, py, 7.0)) for px, py in pts]; bot = [bm.verts.new((x + px, py, -2.0)) for px, py in pts]; n = len(pts)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    bm.faces.new(top); bm.faces.new(list(reversed(bot))); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    K.from_bmesh(name + '_cutwater', bm, stone, collide=False)
    K.box(name + '_shaft', (16, 22, 19.2), loc=(x, 0, 7 + 9.6), mat=stone, collide=False, bevel=0.05)
    K.box(name + '_cornice', (17.0, 23.0, 0.7), loc=(x, 0, 26.2 - 0.35 + 0.2), mat=cornice, collide=False, bevel=0.05)
    K.box(name + '_band', (16.4, 22.4, 0.5), loc=(x, 0, 7.25), mat=cornice, collide=False, bevel=0.03)
for i, x in enumerate(BK.PIER_X):
    pier(f'pier_{i}', x)
for sx in (-1, 1):
    x0 = sx * 258.25
    K.box(f'abut_{sx}', (19.5, 26, 29.0), loc=(x0, 0, 26.2 - 14.5), mat=stone, collide=False, bevel=0.05)
    K.box(f'abut_cornice_{sx}', (20.5, 27, 0.7), loc=(x0, 0, 26.35), mat=cornice, collide=False, bevel=0.05)
# west approach viaduct: stone arches over the levee and Front Street
for k in range(4):
    xc = -276 - k * 16.0; h = 26.2
    pier_k = K.box(f'via_pier_{k}', (4.0, 15.6, h + 1), loc=(xc - 8.0, 0, h / 2 - 0.5), mat=stone, collide=False, bevel=0.04)
    wall = K.box(f'via_span_{k}', (12.0, 15.6, 6.0), loc=(xc, 0, h - 3.0), mat=stone, collide=False, bevel=0.04)
    cutter = K.cylinder(f'via_cut_{k}', 6.0, 17.0, loc=(xc, 0, h - 6.5), rot=(90, 0, 0), mat=stone, verts=32, collide=False)
    K.cut(wall, cutter)
K.box('via_end', (6, 15.6, 27.2), loc=(-343, 0, 12.6), mat=stone, collide=False, bevel=0.04)
prism('east_embankment', [(268, -1.0), (268, 26.2), (300, 26.2), (420, 3.0), (420, -1.0)], -9, 9, grass)

BK.bridge_steel('br', M, detail=1.0)
BK.deck_structure('deck', M, -346, 300)
for sy in (-1, 1):
    BK.railing(f'rail_{sy}', M, -346, 300, sy * 7.45, post=2.4, balusters=False, lightmap_posts=False)
for k, x in enumerate(range(-330, 300, 30)):
    for sy in (-1, 1):
        p = BK.gas_lamp(f'lamp_{k}_{sy}', (x, sy * 7.2, BK.ROAD + 0.2), M)
for o in bpy.data.objects:
    if o.name.startswith(('lamp_', 'rail_')) and o.type == 'MESH':
        o['no_lightmap'] = True

# ---------------- St. Louis riverfront: warehouses along Front Street, the domed courthouse behind
xs = -352
for k, y in enumerate(range(-700, 700, 26)):
    if -14 < y < 14:
        continue
    h = R.choice((13, 16, 19, 22)); d = R.uniform(18, 26); m = FAC[k % 4]
    K.box(f'wh_{k}', (d, 24.6, h), loc=(xs - d / 2, y + 13, 7 + h / 2), mat=m, collide=False, bevel=0)['no_lightmap'] = True
    K.box(f'wh_roof_{k}', (d + 0.6, 25.2, 0.8), loc=(xs - d / 2, y + 13, 7 + h + 0.4), mat=cornice if k % 3 == 0 else roof, collide=False, bevel=0)['no_lightmap'] = True
for k in range(60):
    x = R.uniform(-420, -900); y = R.uniform(-900, 900); h = R.uniform(14, 34); w = R.uniform(16, 34)
    if abs(y - 60) < 40 and x > -560:
        continue
    K.box(f'city_{k}', (w, w * R.uniform(0.7, 1.3), h), loc=(x, y, 7 + h / 2), mat=FAC[k % 4], collide=False, bevel=0)['no_lightmap'] = True
cx, cy = -520, 60
K.box('court_base', (60, 60, 22), loc=(cx, cy, 18), mat=cornice, collide=False, bevel=0.2)['no_lightmap'] = True
K.cylinder('court_drum', 11, 16, loc=(cx, cy, 37), mat=cornice, verts=40, collide=False)['no_lightmap'] = True
K.lathe('court_dome', [(0, 0), (11.5, 0), (11, 4), (9, 9), (5, 13), (0, 14)], loc=(cx, cy, 45), mat=K.mat_pbr('dome_copper', color=(0.28, 0.36, 0.3), rough=0.6), steps=40, collide=False)['no_lightmap'] = True
K.cylinder('court_lantern', 2.2, 6, loc=(cx, cy, 62), mat=cornice, verts=20, collide=False)['no_lightmap'] = True
for k in range(16):   # chimneys / spires breaking the skyline
    x = R.uniform(-380, -800); y = R.uniform(-700, 700)
    K.cylinder(f'stack_{k}', 1.2, R.uniform(30, 48), loc=(x, y, 22), mat=K.mat_pbr('brick_stack', color=(0.38, 0.17, 0.11), rough=0.9), verts=12, collide=False)['no_lightmap'] = True
# east shore trees and rail sheds
for k in range(70):
    x = R.uniform(285, 1100); y = R.uniform(-900, 900)
    if abs(y) < 14 and x < 430:
        continue
    t, c = BK.tree(f'etree_{k}', (x, y, 2.9), R.uniform(10, 18), TM, R)
    t['no_lightmap'] = True; c['no_lightmap'] = True
for k in range(6):
    K.box(f'shed_{k}', (40, 12, 7), loc=(470 + k * 50, -60 - k * 9, 6.5), mat=K.mat_pbr('shed_wood', color=(0.42, 0.33, 0.24), rough=0.9), collide=False, bevel=0)['no_lightmap'] = True

# ---------------- steamboats (story atmosphere: the river trade the bridge rivals)
def steamboat(name, loc, yaw, dyn=False):
    parts = []; x0, y0, z0 = loc; white = K.mat_pbr('boat_white', color=(0.86, 0.85, 0.8), rough=0.6); trim = K.mat_pbr('boat_trim', color=(0.55, 0.12, 0.1), rough=0.6)
    black = K.mat_pbr('boat_stack', color=(0.05, 0.05, 0.05), rough=0.5); hull = K.mat_pbr('boat_hull', color=(0.3, 0.28, 0.25), rough=0.7)
    L = 64
    parts.append(K.box(name + '_hull', (L, 13, 2.2), loc=(0, 0, 0.6), mat=hull, collide=False, bevel=0.2))
    parts.append(K.box(name + '_main', (L - 8, 12, 3.0), loc=(-2, 0, 3.2), mat=white, collide=False, bevel=0.05))
    parts.append(K.box(name + '_maindeck', (L - 4, 14, 0.25), loc=(-1, 0, 4.8), mat=white, collide=False, bevel=0.02))
    parts.append(K.box(name + '_cabin', (L - 22, 9, 2.8), loc=(-6, 0, 6.3), mat=white, collide=False, bevel=0.05))
    parts.append(K.box(name + '_hurricane', (L - 18, 11, 0.22), loc=(-5, 0, 7.8), mat=white, collide=False, bevel=0.02))
    parts.append(K.box(name + '_texas', (14, 6, 2.4), loc=(4, 0, 9.1), mat=white, collide=False, bevel=0.04))
    parts.append(K.box(name + '_pilot', (4, 4, 2.6), loc=(8, 0, 11.6), mat=K.mat_pbr('pilot_glass', color=(0.2, 0.24, 0.26), rough=0.15), collide=False, bevel=0.05))
    parts.append(K.box(name + '_pilotroof', (5, 5, 0.3), loc=(8, 0, 13.05), mat=trim, collide=False, bevel=0.03))
    for sy in (-1, 1):
        parts.append(K.cylinder(f'{name}_stack_{sy}', 0.9, 19, loc=(17, sy * 2.6, 13.5), mat=black, verts=14, collide=False))
        parts.append(K.cylinder(f'{name}_crown_{sy}', 1.35, 1.2, loc=(17, sy * 2.6, 23.4), mat=black, verts=14, collide=False))
        parts.append(K.cylinder(f'{name}_wheel_{sy}', 5.5, 3.0, loc=(-4, sy * 7.6, 3.6), rot=(90, 0, 0), mat=white, verts=28, collide=False))
        parts.append(K.box(f'{name}_rail_{sy}', (L - 10, 0.1, 0.9), loc=(-2, sy * 6.95, 5.4), mat=trim, collide=False, bevel=0))
    dark = K.mat_pbr('boat_window', color=(0.08, 0.09, 0.11), rough=0.2)
    for sy in (-1, 1):
        for k in range(14):
            parts.append(K.box(f'{name}_win_{sy}_{k}', (1.0, 0.04, 1.0), loc=(-25 + k * 3.3, sy * 6.02, 3.4), mat=dark, collide=False, bevel=0))
        for k in range(10):
            parts.append(K.box(f'{name}_cwin_{sy}_{k}', (0.8, 0.04, 0.9), loc=(-22 + k * 3.6, sy * 4.52, 6.4), mat=dark, collide=False, bevel=0))
        parts.append(K.box(f'{name}_urail_{sy}', (L - 20, 0.08, 0.7), loc=(-5, sy * 5.45, 8.3), mat=trim, collide=False, bevel=0))
        parts.append(K.decal(f'{name}_nameboard_{sy}', K.mat_image('boat_name_m', T('boat_name.png'), rough=0.6), (8.0, 1.26), loc=(-4, sy * 9.13, 7.4), rot=(90, 0, 0 if sy < 0 else 180)))
    parts.append(K.box(name + '_stage', (12, 3, 0.3), loc=(L / 2 + 4, 0, 2.8), rot=(0, -10, 0), mat=K.mat_pbr('stage_wood', color=(0.4, 0.31, 0.2), rough=0.9), collide=False, bevel=0.02))
    o = K.join(parts, name, origin=(0, 0, 0))
    o.location = (x0, y0, z0); o.rotation_euler = (0, 0, math.radians(yaw)); o['no_lightmap'] = True
    if dyn:
        K.make_dynamic(o)
    return o
steamboat('boat_levee_a', (-292, -160, 0.0), 0); steamboat('boat_levee_b', (-292, -190, 0.0), 0); steamboat('boat_levee_c', (-292, 150, 0.0), 0)
steamboat('boat_moving', (-22, -70, 0.0), 90, dyn=True)

# ---------------- crowds filling the deck (final shot; DYNAMIC cut-outs, hidden in the other shots via hide: ['crowdr_*'])
CRM = K.mat_image('crowd_dense_m', T('crowd_dense.png'), rough=0.9, alpha='mask'); CRS = K.mat_image('crowd_cheer_m', T('crowd_cheer.png'), rough=0.9, alpha='mask')
for k, x in enumerate(range(-250, 251, 12)):
    for j, (y, m) in enumerate(((-3.6, CRM), (-0.2, CRS), (3.0, CRM))):
        d = K.decal(f'crowdr_{k}_{j}', m, (11.0, 2.75), loc=(x + j * 4.0, y, BK.ROAD + 1.36), rot=(90, 0, 0)); K.make_dynamic(d)

# ---------------- sky, sun, probes
for nm, img, st in (('sky_day', 'sky_day.png', 'default'), ('sky_gold', 'sky_gold.png', 'gold')):
    K.make_dynamic(BK.sky_dome(nm, T(img), radius=2600, strength=1.0, z0=-20))
K.light('sun', 'SUN', rot=(42, 0, 35), power=5.0, color=(1.0, 0.95, 0.86), radius=0.6, mode='mask', states=['default'])
K.light('sun_gold', 'SUN', rot=(78, 0, -100), power=3.2, color=(1.0, 0.7, 0.42), radius=0.8, mode='mask', states=['gold'])
K.probe('river', loc=(0, -70, 14), box_min=(-700, -700, -2), box_max=(700, 700, 260))
K.visvol_box((-272, -42, -1), (272, 42, 32), cell=1.0)
K.save(__file__)
