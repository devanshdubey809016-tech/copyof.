"""video_003 / farm: the course's only water station — a farmyard well at the roadside (mile 12), 1904. Road along X (y = 0,
4.6 m wide). North: the roadside water table (2.6, 3.25) with tin cups and
a water barrel, the WATER sign (0.85, 3.25), behind a white picket fence (y 4.6) with an open gate (x -1.4..1.4) a stone well with a shingled roof and windlass (0, 6.2), a dog house (7.5, 5.4),
farmhouse (-7, 15) and barn (13, 17). South: a tall late-summer cornfield (rows along Y from y = -3.4) — where the dogs chase
a runner off the course. Blender Z-up metres."""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bpy, bmesh
from mathutils import Vector
import nature as N
TEX = os.path.join(HERE, '../_shared/tex')

K.new_scene(world_color=(0.55, 0.67, 0.9), world_strength=0.6)
road = K.mat_image('dirt_road_farm', os.path.join(TEX, 'dirt_road.png'), rough=0.95, tile=5.0)
field = K.mat_image('yard_grass', os.path.join(TEX, 'dry_field.png'), rough=0.95, tile=4.0)
soil = K.mat_image('corn_soil', os.path.join(TEX, 'corn_soil.png'), rough=0.95, tile=2.5)
far_g = K.mat_pbr('field_far_farm', color=(0.45, 0.42, 0.22), rough=0.95)
white = K.mat_image('white_planks', os.path.join(TEX, 'planks_white.png'), rough=0.8, tile=1.6)
red = K.mat_image('barn_planks', os.path.join(TEX, 'planks_red.png'), rough=0.85, tile=2.0)
grey_wood = K.mat_image('station_wood', os.path.join(TEX, 'planks_weathered.png'), rough=0.85, tile=1.2)
shingle = K.mat_pbr('shingles', color=(0.22, 0.18, 0.15), rough=0.9)
stone = K.mat_pbr('well_stone', color=(0.5, 0.47, 0.42), rough=0.9)
tin = K.mat_pbr('tin_cup', color=(0.72, 0.72, 0.7), rough=0.3, metal=1.0)
iron = K.mat_pbr('hoop_iron', color=(0.12, 0.11, 0.1), rough=0.5, metal=0.7)
barrel_wood = K.mat_pbr('barrel_oak', color=(0.42, 0.28, 0.16), rough=0.7)
rope = K.mat_pbr('rope', color=(0.62, 0.52, 0.36), rough=0.9)
water = K.mat_pbr('water_dark', color=(0.08, 0.1, 0.1), rough=0.05)
cloth = K.mat_pbr('table_cloth', color=(0.86, 0.84, 0.78), rough=0.9)
corn = K.mat_pbr('corn_leaf', color=(0.3, 0.38, 0.12), rough=0.8)
corn_dry = K.mat_pbr('corn_tassel', color=(0.62, 0.52, 0.26), rough=0.85)
corn_far = K.mat_pbr('corn_far', color=(0.3, 0.36, 0.13), rough=0.9)
bark = K.mat_pbr('elm_bark', color=(0.22, 0.17, 0.12), rough=0.9)
leaf = K.mat_pbr('elm_leaf', color=(0.16, 0.23, 0.08), rough=0.85)
leaf_far = K.mat_pbr('treeline_far_farm', color=(0.2, 0.27, 0.14), rough=0.9)
hills = K.mat_pbr('hills_far_farm', color=(0.47, 0.49, 0.28), rough=0.95)
grass = K.mat_pbr('grass_dry_farm', color=(0.56, 0.49, 0.23), rough=0.9)
glass = K.mat_pbr('window_dark', color=(0.06, 0.07, 0.08), rough=0.1)

# ground
K.box('road', (70, 4.6, 0.1), loc=(0, 0, -0.05), mat=road, collide=False, bevel=0)
K.box('yard', (70, 16, 0.1), loc=(0, 10.3, -0.05), mat=field, collide=False, bevel=0)
K.box('cornground', (70, 14, 0.1), loc=(0, -9.3, -0.05), mat=soil, collide=False, bevel=0)
K.box('ground_far', (900, 900, 0.1), loc=(0, 0, -0.11), mat=far_g, collide=False, bevel=0)['no_lightmap'] = True

# picket fence with the gate opening
parts = []
for i, x in enumerate([v * 0.16 for v in range(-200, 201)]):
    if -1.45 < x < 1.45: continue
    parts.append(K.box(f'picket{i}', (0.07, 0.025, 1.0), loc=(x, 4.6, 0.5), mat=white, bevel=0.004, collide=False))
for k, z in enumerate((0.28, 0.78)):
    for sx in (-1, 1):
        parts.append(K.box(f'fence_rail{k}{sx}', (30.6, 0.04, 0.07), loc=(sx * 16.75, 4.64, z), mat=white, bevel=0.004, collide=False))
for sx in (-1, 1):
    parts.append(K.box(f'gatepost{sx}', (0.14, 0.14, 1.35), loc=(sx * 1.52, 4.62, 0.675), mat=white, bevel=0.01, collide=False))
fence = K.join(parts, 'picket_fence'); fence['no_lightmap'] = True
# gate leaf swung open into the yard
gp = [K.box(f'gate_p{i}', (0.07, 0.025, 0.95), loc=(-1.4, 4.75 + i * 0.16, 0.5), mat=white, bevel=0.004, collide=False) for i in range(8)]
gp += [K.box(f'gate_r{k}', (0.04, 1.3, 0.07), loc=(-1.43, 5.3, z), mat=white, bevel=0.004, collide=False) for k, z in enumerate((0.25, 0.75))]
K.join(gp, 'gate')['no_lightmap'] = True

# roadside water table: trestle table, cloth, tin cups, pitcher, water barrel with a ladle
K.box('table_top', (1.6, 0.7, 0.05), loc=(2.6, 3.4, 0.86), mat=grey_wood, bevel=0.006)
for sx in (-1, 1):
    for sy in (-1, 1):
        K.box(f'table_leg{sx}{sy}', (0.05, 0.05, 0.84), loc=(2.6 + sx * 0.72, 3.4 + sy * 0.28, 0.42), mat=grey_wood, bevel=0.004, collide=False)
K.box('table_cloth', (1.62, 0.5, 0.008), loc=(2.6, 3.42, 0.889), mat=cloth, bevel=0, collide=False)
r = random.Random(3)
for k in range(7):
    x = 2.0 + k * 0.17 + r.uniform(-0.02, 0.02); y = 3.3 + r.uniform(-0.08, 0.12)
    K.lathe(f'cup{k}', [(0.0, 0.0), (0.036, 0.0), (0.04, 0.085), (0.042, 0.09)], loc=(x, y, 0.893), mat=tin, steps=16, collide=False, thickness=0.003)
    if k == 1:   # the cup a runner drinks from in s05
        c = bpy.data.objects[f'cup{k}']; c.name = 'cup_drink'; K.make_dynamic(c); c['collide'] = False
K.lathe('pitcher', [(0.0, 0.0), (0.07, 0.0), (0.085, 0.08), (0.075, 0.2), (0.055, 0.26), (0.065, 0.29)], loc=(3.25, 3.55, 0.893), mat=K.mat_pbr('enamel_blue', color=(0.18, 0.28, 0.5), rough=0.3), steps=20, collide=False, thickness=0.004)
K.lathe('barrel', [(0.0, 0.0), (0.27, 0.0), (0.31, 0.2), (0.33, 0.42), (0.31, 0.64), (0.27, 0.84), (0.24, 0.84)], loc=(4.1, 3.35, 0.0), mat=barrel_wood, steps=28, thickness=0.02)
for k, z in enumerate((0.1, 0.42, 0.74)):
    K.cylinder(f'barrel_hoop{k}', [0.29, 0.335, 0.29][k] + 0.008, 0.04, loc=(4.1, 3.35, z), mat=iron, verts=28, collide=False)
K.cylinder('barrel_water', 0.26, 0.01, loc=(4.1, 3.35, 0.76), mat=water, verts=28, collide=False)
K.cylinder('ladle_handle', 0.008, 0.5, loc=(4.0, 3.32, 0.98), rot=(0, 28, 0), mat=tin, verts=8, collide=False)
# WATER sign on a post, facing the road (-Y)
K.box('sign_post', (0.1, 0.1, 2.1), loc=(0.85, 3.25, 1.05), mat=grey_wood, bevel=0.01)
K.box('sign_board', (1.2, 0.04, 0.6), loc=(0.85, 3.2, 1.75), mat=grey_wood, bevel=0.006)
K.decal('water_sign', K.mat_image('water_sign', os.path.join(TEX, 'sign_water.png'), rough=0.85), (1.18, 0.59), loc=(0.85, 3.178, 1.75))

# stone well with a shingled gable roof, windlass, rope and bucket
K.lathe('well_wall', [(0.62, 0.0), (0.62, 0.78), (0.5, 0.78), (0.5, 0.1)], loc=(0, 6.2, 0), mat=stone, steps=32, close_bottom=False)
K.box('well_cap', (0.02, 0.02, 0.02), loc=(0, 6.2, -0.5), mat=stone, collide=False)
K.cylinder('well_water', 0.5, 0.01, loc=(0, 6.2, 0.3), mat=water, verts=32, collide=False)
for sx in (-1, 1):
    K.box(f'well_post{sx}', (0.1, 0.1, 1.9), loc=(sx * 0.62, 6.2, 1.0), mat=grey_wood, bevel=0.01)
for sy in (-1, 1):
    K.box(f'well_roof{sy}', (1.7, 0.85, 0.04), loc=(0, 6.2 + sy * 0.36, 2.1), rot=(-sy * 33, 0, 0), mat=shingle, bevel=0.01, collide=False)
K.box('well_ridge', (1.72, 0.08, 0.08), loc=(0, 6.2, 2.33), mat=grey_wood, collide=False)
K.cylinder('windlass', 0.07, 1.3, loc=(0, 6.2, 1.35), rot=(0, 90, 0), mat=grey_wood, verts=16, collide=False)
K.box('crank', (0.04, 0.04, 0.3), loc=(0.72, 6.2, 1.22), mat=iron, collide=False)
K.cylinder('rope', 0.012, 0.75, loc=(0.0, 6.2, 0.98), mat=rope, verts=6, collide=False)
K.lathe('bucket', [(0.0, 0.0), (0.12, 0.0), (0.15, 0.24), (0.155, 0.25)], loc=(0.33, 5.62, 0.78), mat=barrel_wood, steps=20, collide=False, thickness=0.01)
# dog house + chain stake
K.box('doghouse', (1.0, 1.2, 0.75), loc=(7.5, 5.4, 0.375), mat=red, bevel=0.01)
for sy in (-1, 1):
    K.box(f'doghouse_roof{sy}', (1.15, 0.75, 0.035), loc=(7.5, 5.4 + sy * 0.32, 0.92), rot=(-sy * 35, 0, 0), mat=shingle, bevel=0.005, collide=False)
K.box('doghouse_door', (0.012, 0.46, 0.5), loc=(6.995, 5.4, 0.25), mat=K.mat_pbr('doghouse_dark', color=(0.02, 0.02, 0.02), rough=0.9), bevel=0, collide=False)

# farmhouse (white clapboard, porch) and red barn
K.box('house', (8.0, 6.5, 5.0), loc=(-7, 15.5, 2.5), mat=white, bevel=0.02)
for sy in (-1, 1):
    K.box(f'house_roof{sy}', (8.6, 4.1, 0.15), loc=(-7, 15.5 + sy * 1.72, 6.0), rot=(-sy * 34, 0, 0), mat=shingle, bevel=0.01, collide=False)
K.box('house_gable', (8.0, 0.2, 0.2), loc=(-7, 15.5, 6.9), mat=shingle, collide=False)
K.box('porch_floor', (8.0, 2.0, 0.3), loc=(-7, 11.25, 0.15), mat=grey_wood, bevel=0.01)
K.box('porch_roof', (8.2, 2.3, 0.1), loc=(-7, 11.3, 2.85), rot=(-8, 0, 0), mat=shingle, collide=False)
for k in range(5):
    K.cylinder(f'porch_col{k}', 0.07, 2.6, loc=(-10.6 + k * 1.8, 10.4, 1.6), mat=white, verts=12, collide=False)
for k, x in enumerate((-9.8, -7.9, -5.2, -3.8)):
    K.box(f'win{k}', (0.9, 0.02, 1.3), loc=(x, 12.24, 1.9 if k != 2 else 1.4), mat=glass if k != 2 else grey_wood, bevel=0, collide=False)
    K.box(f'win_up{k}', (0.8, 0.02, 1.0), loc=(x, 12.24, 4.0), mat=glass, bevel=0, collide=False)
K.box('barn', (9.0, 7.0, 6.0), loc=(13, 18, 3.0), mat=red, bevel=0.02)
for sy in (-1, 1):
    K.box(f'barn_roof{sy}', (9.6, 4.6, 0.15), loc=(13, 18 + sy * 1.95, 7.3), rot=(-sy * 38, 0, 0), mat=shingle, bevel=0.01, collide=False)
K.box('barn_door', (3.0, 0.03, 3.6), loc=(13, 14.49, 1.8), mat=K.mat_pbr('barn_door_dark', color=(0.25, 0.07, 0.05), rough=0.85), bevel=0, collide=False)
for d in (-1, 1):
    K.box(f'barn_x{d}', (3.9, 0.05, 0.12), loc=(13, 14.47 - 0.004 * d, 1.8), rot=(0, d * 50, 0), mat=white, bevel=0, collide=False)

# cornfield: near stalks (rows along Y) + a far corn mass
bm = bmesh.new(); bt = bmesh.new(); r = random.Random(11)
for ix in range(-22, 26):
    x = ix * 0.95
    y = -3.5
    while y > -15.5:
        h = r.uniform(1.9, 2.5); bx, by = x + r.uniform(-0.08, 0.08), y + r.uniform(-0.05, 0.05)
        c = bmesh.ops.create_cone(bm, cap_ends=False, segments=5, radius1=0.022, radius2=0.012, depth=h)
        bmesh.ops.translate(bm, verts=c['verts'], vec=(bx, by, h / 2))
        for k in range(6):   # leaves: two-segment drooping ribbons
            a = r.uniform(0, 2 * math.pi); z0 = 0.4 + k * (h - 0.7) / 6; L = r.uniform(0.55, 0.85); w = 0.045
            d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)) * w
            p0 = Vector((bx, by, z0)); p1 = p0 + d * L * 0.5 + Vector((0, 0, L * 0.3)); p2 = p0 + d * L + Vector((0, 0, L * 0.05 - 0.15))
            v = [bm.verts.new(p0 - s * 0.4), bm.verts.new(p0 + s * 0.4), bm.verts.new(p1 + s), bm.verts.new(p1 - s), bm.verts.new(p2)]
            bm.faces.new((v[0], v[1], v[2], v[3])); bm.faces.new((v[3], v[2], v[4]))
        t = bmesh.ops.create_cone(bt, cap_ends=True, segments=5, radius1=0.05, radius2=0.0, depth=0.3)
        bmesh.ops.translate(bt, verts=t['verts'], vec=(bx, by, h + 0.12))
        y -= r.uniform(0.32, 0.42)
cornob = K.from_bmesh('corn', bm, corn, collide=False); cornob['no_lightmap'] = True
tas = K.from_bmesh('corn_tassels', bt, corn_dry, collide=False); tas['no_lightmap'] = True
bm = bmesh.new()
for ix in range(-60, 61):   # far corn mass: bumpy ribbon block
    for iy in range(0, 16):
        x0, y0 = ix * 1.0, -15.8 - iy * 1.6; h = r.uniform(2.0, 2.5)
        c = bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(1.05, 1.65, h), verts=c['verts']); bmesh.ops.translate(bm, vec=(x0, y0, h / 2), verts=c['verts'])
far = K.from_bmesh('corn_far', bm, corn_far, collide=False); far['no_lightmap'] = True
corn_side = [(x, y) for x in (-22 * 0.95 - 3, 25 * 0.95 + 3) for y in (-6, -10, -14)]

# verge grass + trees + far
N.tufts(K, 'verge_tufts', [(r.uniform(-34, 34), r.choice((-1, 1)) * r.uniform(2.3, 2.7)) for _ in range(380)] + [(r.uniform(-34, 34), r.uniform(3.0, 17)) for _ in range(500)], grass, seed=12)
N.tree(K, 'elm_yard', (-14, 6.5), h=9.0, spread=4.0, seed=5, leaf=leaf, bark=bark, blobs=13)
N.tree(K, 'elm_road', (22, 5.0), h=7.5, spread=3.4, seed=6, leaf=leaf, bark=bark)
N.far_hills(K, 'hills', hills, seed=21)
N.tree_line(K, 'treeline', leaf_far, [(x, 45 + 5 * math.sin(x / 8)) for x in range(-130, 131, 7)] + [(x, -48 + 4 * math.sin(x / 6)) for x in range(-130, 131, 8)], seed=23)

K.light('sun', 'SUN', rot=(38, 0, -28), power=6.0, color=(1.0, 0.92, 0.78), radius=0.6, mode='mask')
K.probe('farm', loc=(0, 1.0, 1.6), box_min=(-35, -16, 0), box_max=(35, 18, 12))
K.save(__file__)
