"""video_006 / sea: open ocean + harbour. Ships are DYNAMIC (ride the ocean effect's waves via keys from make_shots):
hero (MV CORAL MERIDIAN, same design as `deck`), shipB (NORDIC BAY), shipC (ATLAS PIONEER), shipD (SANTA LUCIA). Ship origin =
main deck amidships (ship frame of _shared/freighter.py: light waterline 7.5 m below the origin, ballasted 1.4 m).
Floating props: bottle (empty PET bottle, origin at its axis), cork (float), dart (weighted, floats upright, origin at waterline).
Harbour around the origin: lighthouse at (0, 60) on a breakwater running +Y; quay, cranes, sheds, hills further +X.
Storm action is staged near (-3000, 0) (no harbour in view). States: storm (overcast), dawn (low sun from the east)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import freighter as F
import bpy

K.new_scene(world_color=(0.20, 0.22, 0.25), world_strength=1.0)
K.world_state('storm', (0.20, 0.22, 0.25), 1.0)
K.world_state('dawn', (0.72, 0.58, 0.48), 0.9)
TEX = os.path.join(HERE, '../_shared/tex')

def ship(name, livery, house=True):
    objs = F.build(K, name, livery, detail='far', z_cut=None, coll='STATIC', house=house)
    ob = K.join(objs, name, origin=(0, 0, 0)); ob['collide'] = False
    K.make_dynamic(ob); return ob

hero = ship('hero', 'meridian'); hero.location = (-3000, 0, 7.5)
for i, (nm, lv) in enumerate((('shipB', 'nordic'), ('shipC', 'atlas'), ('shipD', 'lucia'))):
    s = ship(nm, lv); s.location = (-3000 + 400 * (i + 1), 300 + 200 * i, 7.5)

# floating props (built at the origin, then parked; keys place them)
pet = K.mat_glass('pet_plastic', color=(0.85, 0.92, 0.95), rough=0.08, style='thin')
prof = [(0.0, -0.11), (0.03, -0.112), (0.034, -0.105), (0.034, 0.03), (0.03, 0.06), (0.016, 0.085), (0.0135, 0.1), (0.0135, 0.108)]
b = K.lathe('bottle_body', prof, mat=pet, close_bottom=False, collide=False)
cap = K.cylinder('bottle_cap', 0.0145, 0.018, loc=(0, 0, 0.115), mat=K.mat_pbr('cap_blue', color=(0.05, 0.25, 0.65), rough=0.4), collide=False)
lab = K.lathe('bottle_label', [(0.0352, -0.06), (0.0352, 0.0)], mat=K.mat_image('bottle_label', os.path.join(TEX, 'bottle_label.png'), rough=0.5), close_bottom=False, collide=False)
bottle = K.join([b, cap, lab], 'bottle', origin=(0, 0, 0)); bottle['collide'] = False
bottle.rotation_euler = (0, math.radians(90), 0); bpy.context.view_layer.objects.active = bottle
bpy.ops.object.select_all(action='DESELECT'); bottle.select_set(True); bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
K.make_dynamic(bottle); bottle.location = (-3200, -400, 0)
cork_m = K.mat_pbr('cork', color=(0.62, 0.45, 0.28), rough=0.95)
cork = K.cylinder('cork', 0.26, 0.42, loc=(0, 0, 0.0), mat=cork_m, collide=False, r2=0.21, verts=40, bevel=0.02)
K.make_dynamic(cork); cork.location = (-3200, -420, 0)
steel = K.mat_pbr('dart_steel', color=(0.55, 0.56, 0.58), rough=0.25, metal=1.0)
brass = K.mat_pbr('dart_brass', color=(0.62, 0.45, 0.16), rough=0.3, metal=1.0)
red = K.mat_pbr('dart_flight', color=(0.70, 0.08, 0.06), rough=0.5)
parts = [K.cylinder('dart_tip', 0.03, 0.5, loc=(0, 0, -1.55), mat=steel, collide=False, r2=0.09),
         K.cylinder('dart_barrel', 0.16, 1.1, loc=(0, 0, -0.75), mat=brass, collide=False, r2=0.12),
         K.cylinder('dart_shaft', 0.05, 1.0, loc=(0, 0, 0.3), mat=K.mat_pbr('dart_black', color=(0.04, 0.04, 0.05), rough=0.4), collide=False)]
import bmesh
for k in range(4):   # triangular flights around the shaft top
    bm = bmesh.new(); a = math.radians(45 + 90 * k); ca, sa = math.cos(a), math.sin(a)
    pts = [(0.035, 0.32), (0.13, 0.42), (0.26, 0.86), (0.035, 0.78)]
    vs = [bm.verts.new((r * ca - 0.008 * sa, r * sa + 0.008 * ca, z)) for r, z in pts] + [bm.verts.new((r * ca + 0.008 * sa, r * sa - 0.008 * ca, z)) for r, z in pts]
    bm.faces.new(vs[:4]); bm.faces.new(vs[4:][::-1])
    for i in range(4):
        j = (i + 1) % 4; bm.faces.new((vs[i], vs[4 + i], vs[4 + j], vs[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(K.from_bmesh(f'dart_fl_{k}', bm, red, collide=False))
dart = K.join(parts, 'dart', origin=(0, 0, 0)); dart['collide'] = False; K.make_dynamic(dart); dart.location = (-3200, -440, 0)

# harbour (static, lightmapped): breakwater + lighthouse, quay with cranes and sheds, hills
rock = K.mat_pbr('rock', color=(0.40, 0.38, 0.35), rough=0.92)
K.box('breakwater', (16, 360, 6), loc=(0, 240, 0.0), mat=rock, bevel=0.6)
K.cylinder('bw_head', 12, 6.3, loc=(0, 60, 0.0), mat=rock, verts=40, bevel=0.5)
lh = K.mat_pbr('lh_white', color=(0.86, 0.85, 0.82), rough=0.5); lhr = K.mat_pbr('lh_red', color=(0.62, 0.09, 0.07), rough=0.5)
K.cylinder('lh_tower', 3.4, 24, loc=(0, 60, 15), mat=lh, r2=2.5, verts=40)
for k, z in enumerate((9, 19)):
    K.cylinder(f'lh_band_{k}', 3.25 - 0.045 * (z - 3), 3.0, loc=(0, 60, z), mat=lhr, verts=40, r2=3.25 - 0.045 * (z - 3) - 0.13)
K.cylinder('lh_gallery', 3.3, 0.4, loc=(0, 60, 27.2), mat=K.mat_pbr('lh_dark', color=(0.12, 0.12, 0.12), rough=0.4), verts=40)
K.cylinder('lh_lantern', 1.8, 2.6, loc=(0, 60, 28.7), mat=K.mat_glass('lh_glass', rough=0.05, style='thin'), verts=24, collide=False)
K.cylinder('lh_lamp', 0.6, 1.0, loc=(0, 60, 28.6), mat=K.mat_emit('lh_light', color=(1.0, 0.9, 0.7), strength=20.0), verts=16, collide=False)
K.cylinder('lh_roof', 2.1, 1.4, loc=(0, 60, 30.7), mat=lhr, r2=0.3, verts=24)
conc = K.mat_pbr('quay_concrete', color=(0.56, 0.55, 0.51), rough=0.85)
K.box('quay', (500, 80, 5), loc=(500, 380, 0.0), mat=conc, bevel=0.2)
cc = K.mat_pbr('quay_crane', color=(0.78, 0.45, 0.14), rough=0.5)
for i in range(4):
    x = 330 + i * 95
    for dx in (-8, 8):
        K.box(f'qc_leg_{i}_{dx}', (2.5, 22, 38), loc=(x + dx, 360, 21.5), mat=cc, bevel=0.1)
    K.box(f'qc_beam_{i}', (20, 24, 4), loc=(x, 360, 41), mat=cc, bevel=0.1)
    K.box(f'qc_boom_{i}', (5, 80, 3.5), loc=(x, 320, 44.5), mat=cc, bevel=0.1)
for i in range(6):
    K.box(f'shed_{i}', (70, 34, 12 + 4 * (i % 3)), loc=(340 + i * 80, 450, 8.5 + 2 * (i % 3)), mat=K.mat_pbr(f'shed_c{i % 3}', color=[(0.60, 0.62, 0.66), (0.55, 0.33, 0.24), (0.72, 0.70, 0.62)][i % 3], rough=0.7), bevel=0.1)
hill = K.mat_pbr('hill_green', color=(0.20, 0.28, 0.18), rough=0.95)
for i in range(6):
    o = K.cylinder(f'hill_{i}', 380 + 60 * (i % 3), 90 + 40 * (i % 2), loc=(700 + i * 260, 900 + 150 * (i % 2), 30), mat=hill, verts=32, r2=90, bevel=0)
    o['no_lightmap'] = True

K.light('sun_storm', 'SUN', rot=(18, 10, 40), power=0.9, color=(0.86, 0.9, 1.0), radius=22, states=['storm'], shadow=False)
K.light('sun_dawn', 'SUN', rot=(82, 0, 95), power=3.0, color=(1.0, 0.72, 0.48), radius=1.0, states=['dawn'])
K.probe('probe_storm', (-3000, -3000, 20), (-9000, -9000, -50), (3000, 6000, 3000))   # away from the parked DYNAMIC ships (they show in panoramas)
K.probe('probe_harbour', (60, -60, 15), (-400, -400, -10), (900, 900, 300))
K.save(__file__)
