"""video_009 / airfield: wartime bomber base. Apron (lightmapped) with five survivor bombers on hardstands (DYNAMIC, bullet holes),
perimeter track + runway along X (y 70..115, no lightmap), hangar exterior (barrel roof, doors open), control tower with balcony,
Nissen huts, fuel bowser, windsock, tree lines + farm (far, no lightmap). Extra DYNAMIC bombers: taxi (gear, prop discs) for s01,
air0..air2 (gear down, prop discs) for the sunset return in s14. States: overcast (cool soft sun), sunset (low warm sun from -X)."""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bomber as B
import props as PR
import bpy, bmesh
from mathutils import Vector, Matrix, Euler

TEX = os.path.join(HERE, '../_shared/tex')
K.new_scene(world_color=(0.58, 0.62, 0.68), world_strength=1.2)
K.world_state('overcast', (0.58, 0.62, 0.68), 1.2)
K.world_state('sunset', (0.80, 0.58, 0.46), 0.75)

conc = K.mat_image('af_concrete', os.path.join(TEX, 'concrete.png'), rough=0.85, tile=5.0)
conc_far = K.mat_pbr('af_conc_far', color=(0.50, 0.49, 0.46), rough=0.9)
grass = K.mat_pbr('af_grass', color=(0.21, 0.28, 0.13), rough=0.95)
clad = K.mat_pbr('af_clad', color=(0.38, 0.40, 0.38), rough=0.55, metal=0.35)
brick = K.mat_pbr('af_render', color=(0.66, 0.63, 0.56), rough=0.85)
dark = K.mat_pbr('af_dark', color=(0.05, 0.05, 0.05), rough=0.6)
steel = K.mat_pbr('af_steel', color=(0.25, 0.27, 0.26), rough=0.5, metal=0.6)
glass = K.mat_glass('af_glass', color=(0.75, 0.8, 0.82), rough=0.08, style='thin')
M = dict(steel_dk=K.mat_pbr('pr_steel_dk', color=(0.16, 0.17, 0.17), rough=0.45, metal=0.7), rubber=K.mat_pbr('pr_rubber', color=(0.03, 0.03, 0.03), rough=0.85),
         stand=K.mat_pbr('pr_stand', color=(0.62, 0.55, 0.18), rough=0.55), chest=K.mat_pbr('pr_chest', color=(0.38, 0.12, 0.09), rough=0.45, metal=0.2),
         steel_lt=K.mat_pbr('pr_steel_lt', color=(0.6, 0.6, 0.6), rough=0.3, metal=1.0))
drum_od = K.mat_pbr('drum_od', color=(0.27, 0.29, 0.19), rough=0.6); drum_band = K.mat_pbr('drum_band', color=(0.55, 0.12, 0.08), rough=0.6)

# ------------------------------------------------------------------ ground
K.box('apron', (170, 75, 0.2), loc=(-20, -12.5, -0.1), mat=conc, bevel=0)
for k, (x0, x1, y0, y1) in enumerate(((-900, 900, 70, 115), (-120, 120, 40, 52), (-110, -96, 25, 40), (-4, 18, 24.9, 40))):
    o = K.box(f'paving{k}', (x1 - x0, y1 - y0, 0.2), loc=((x0 + x1) / 2, (y0 + y1) / 2, -0.1 + 0.002 * k), mat=conc_far, bevel=0); o['no_lightmap'] = True
for k in range(40):     # runway centre-line dashes + edge strips
    o = K.box(f'rw_dash{k}', (12, 0.5, 0.01), loc=(-780 + k * 40, 92.5, 0.006), mat=K.mat_pbr('rw_white', color=(0.75, 0.75, 0.72), rough=0.8), bevel=0, collide=False); o['no_lightmap'] = True
g = K.box('grass', (3000, 3000, 0.2), loc=(0, 0, -0.125), mat=grass, bevel=0); g['no_lightmap'] = True
for k in range(6):      # hardstand oil stains (darker patches)
    K.box(f'stain{k}', (6, 4, 0.004), loc=(-85 + 35 * k, -2, 0.002), mat=K.mat_pbr('oil_stain', color=(0.30, 0.29, 0.27), rough=0.7), bevel=0, collide=False)

# ------------------------------------------------------------------ hangar exterior (barrel roof, doors open toward +Y), at x -150
HX, HY = -150.0, -30.0
def arch(x, XW=23.0, ZW=8.0, ZR=13.0):
    R = (XW ** 2 + (ZR - ZW) ** 2) / (2 * (ZR - ZW)); return ZW + math.sqrt(max(0, R * R - x * x)) - (R - (ZR - ZW))
prof = [(-23.25, 0)] + [(x, arch(x)) for x in [-23 + i * 46 / 26 for i in range(27)]] + [(23.25, 0)]
K.extrude('hx_back', prof, 0.3, loc=(HX, HY - 18, 0), rot=(90, 0, 0), mat=clad)
fw = K.extrude('hx_front', prof, 0.3, loc=(HX, HY + 18.3, 0), rot=(90, 0, 0), mat=clad)
K.cut(fw, K.box('hx_cut', (40, 2, 17.2), loc=(HX, HY + 18, 0), bevel=0))
for sx in (-1, 1):
    K.box(f'hx_side{sx}', (0.3, 36, 8), loc=(HX + sx * 23.1, HY, 4), mat=clad, bevel=0)
bm = bmesh.new(); xs = [-23.4 + i * 46.8 / 30 for i in range(31)]
r0 = [bm.verts.new((HX + x, HY - 18.4, arch(x * 23 / 23.4) + 0.02)) for x in xs]; r1 = [bm.verts.new((HX + x, HY + 18.6, arch(x * 23 / 23.4) + 0.02)) for x in xs]
for i in range(30): bm.faces.new((r0[i], r0[i + 1], r1[i + 1], r1[i]))
roof = K.from_bmesh('hx_roof', bm, K.mat_pbr('hx_roofmat', color=(0.30, 0.31, 0.30), rough=0.6, metal=0.3), collide=False)
md = roof.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.12
inner = K.box('hx_inner_dark', (45, 0.1, 12), loc=(HX, HY - 17.6, 6), mat=K.mat_pbr('hx_in', color=(0.18, 0.18, 0.17), rough=0.8), bevel=0, collide=False)
for sx in (-1, 1):
    for k in range(3):
        K.box(f'hx_leaf{sx}{k}', (6.4, 0.18, 8.6), loc=(HX + sx * (21.7 + 3 * k + 1.5), HY + 18.7 + 0.32 * k, 4.35), mat=K.mat_pbr('hx_door', color=(0.33, 0.36, 0.30), rough=0.6, metal=0.3), bevel=0.01, collide=False)

# ------------------------------------------------------------------ control tower ("watch office"): two storeys, balcony + railing, glazed upper floor
TX, TY = 62.0, -58.0
K.box('tw_lower', (12, 9, 3.4), loc=(TX, TY, 1.7), mat=brick, bevel=0.02)
K.box('tw_upper', (10, 8, 3.0), loc=(TX, TY - 0.4, 4.9), mat=brick, bevel=0.02)
K.box('tw_slab', (13, 10, 0.25), loc=(TX, TY, 3.45), mat=brick, bevel=0.01)
K.box('tw_roof', (11, 9, 0.3), loc=(TX, TY - 0.4, 6.55), mat=brick, bevel=0.01)
K.box('tw_cabin', (3.2, 3.2, 2.4), loc=(TX, TY - 0.4, 7.9), mat=glass, bevel=0, collide=False)
K.box('tw_cabin_roof', (3.6, 3.6, 0.2), loc=(TX, TY - 0.4, 9.2), mat=dark, bevel=0.01, collide=False)
for k in range(6):
    K.box(f'tw_win{k}', (1.2, 0.05, 1.4), loc=(TX - 3.6 + k * 1.45, TY + 3.6, 5.0), mat=glass, bevel=0, collide=False)
    K.box(f'tw_winl{k}', (1.0, 0.05, 1.2), loc=(TX - 3.6 + k * 1.45, TY + 4.52, 1.8), mat=glass, bevel=0, collide=False)
for k in range(14):
    K.box(f'tw_rail{k}', (0.05, 0.05, 1.0), loc=(TX - 6.4 + k * 0.985, TY + 4.95, 4.05), mat=steel, bevel=0, collide=False)
K.box('tw_railtop', (13, 0.06, 0.06), loc=(TX, TY + 4.95, 4.56), mat=steel, bevel=0, collide=False)
K.cylinder('mast', 0.08, 14, loc=(TX + 9, TY + 4, 7), mat=steel, verts=10, bevel=0, collide=False)
sock = K.cylinder('windsock', 0.35, 2.2, loc=(TX + 10.1, TY + 4, 13.6), rot=(0, 80, 20), mat=K.mat_pbr('sock', color=(0.85, 0.45, 0.12), rough=0.8), verts=16, r2=0.15, bevel=0, collide=False)
K.make_dynamic(sock)

# ------------------------------------------------------------------ Nissen huts (half cylinders, end walls with door + windows)
hut_m = K.mat_pbr('nissen', color=(0.30, 0.32, 0.27), rough=0.6, metal=0.3)
for k, (x, y) in enumerate(((-60, -72), (-38, -72), (-16, -72), (6, -72), (-88, -60))):
    bm = bmesh.new(); n = 16; L = 16.0; R = 2.9
    a = [bm.verts.new((x - L / 2, y + R * math.cos(math.pi * i / n), R * math.sin(math.pi * i / n))) for i in range(n + 1)]
    b = [bm.verts.new((x + L / 2, y + R * math.cos(math.pi * i / n), R * math.sin(math.pi * i / n))) for i in range(n + 1)]
    for i in range(n): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    bm.faces.new(a); bm.faces.new(list(reversed(b)))
    o = K.from_bmesh(f'hut{k}', bm, hut_m, smooth=True); md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.05
    K.box(f'hut{k}_door', (0.06, 1.0, 2.0), loc=(x + L / 2 + 0.05, y, 1.0), mat=K.mat_pbr('hut_door', color=(0.22, 0.18, 0.12), rough=0.8), bevel=0, collide=False)
    for sy in (-1, 1):
        K.box(f'hut{k}_win{sy}', (0.06, 0.7, 0.7), loc=(x + L / 2 + 0.05, y + sy * 1.5, 1.5), mat=glass, bevel=0, collide=False)

# ------------------------------------------------------------------ fuel bowser (6-wheel tanker), drums, chocks, ladders
FX, FY = 38.0, -24.0
K.box('bowser_cab', (2.2, 2.3, 2.0), loc=(FX + 3.6, FY, 1.91), mat=K.mat_pbr('bowser_od', color=(0.27, 0.29, 0.19), rough=0.6), bevel=0.06)
K.box('bowser_win', (0.05, 1.9, 0.6), loc=(FX + 4.72, FY, 2.1), mat=glass, bevel=0, collide=False)
K.cylinder('bowser_tank', 1.2, 6.0, loc=(FX - 0.6, FY, 2.0), rot=(0, 90, 0), mat=K.mat_pbr('bowser_od', color=(0.27, 0.29, 0.19), rough=0.6), verts=28, bevel=0.03)
K.box('bowser_chassis', (8.6, 1.6, 0.3), loc=(FX + 0.5, FY, 0.75), mat=steel, bevel=0.01)
for k, x in enumerate((FX + 3.6, FX - 1.6, FX - 3.0)):
    for sy in (-1, 1):
        K.cylinder(f'bowser_wh{k}{sy}', 0.55, 0.4, loc=(x, FY + sy * 1.05, 0.55), rot=(90, 0, 0), mat=M['rubber'], verts=20, bevel=0.04, collide=False)
for k, (x, y) in enumerate(((-24.0, -24.0), (-23.4, -24.6), (-24.6, -24.7), (12.0, -26.0), (12.7, -25.4))):
    PR.drum(K, f'drum{k}', (x, y, 0), drum_od, drum_band)
PR.toolchest(K, 'chest0', -27.0, -21.5, 30, M)
PR.work_stand(K, 'astand0', -8.0, -14.0, 20, 1.6, M)

# ------------------------------------------------------------------ far scenery: tree lines, hedges, farm (no lightmap)
tree = K.mat_pbr('af_tree', color=(0.12, 0.17, 0.09), rough=0.95)
import random
rng = random.Random(5)
for k in range(70):
    a = rng.uniform(0, 2 * math.pi); d = rng.uniform(380, 700)
    x, y = d * math.cos(a), d * math.sin(a) + 40
    o = K.cylinder(f'tree{k}', rng.uniform(6, 12), rng.uniform(10, 18), loc=(x, y, 7), mat=tree, verts=12, r2=rng.uniform(2, 5), bevel=0, collide=False); o['no_lightmap'] = True
for k in range(4):
    o = K.box(f'farm{k}', (12 + 4 * k, 8, 6 + k), loc=(-300 + 160 * k, 260 + 30 * (k % 2), 3 + k / 2), mat=K.mat_pbr('farm', color=(0.52, 0.42, 0.36), rough=0.9), bevel=0.05, collide=False); o['no_lightmap'] = True

# ------------------------------------------------------------------ bombers (DYNAMIC)
PARKED = [(-85.0, 2.0, -86.0), (-50.0, 0.0, -92.0), (-15.0, 2.0, -88.0), (20.0, 0.0, -94.0), (55.0, 2.5, -90.0)]
meta = dict(parked=[], extra={})
for k, (x, y, yaw) in enumerate(PARKED):
    r = B.build(K, f'park{k}', TEX, holes='survivor', props='blades', gear=True, coll='DYNAMIC', seed=11 + k, hole_count=1.3, prop_phase=17 * k)
    loc, rot = B.park_transform(x, y, yaw)
    r['body'].location = loc; r['body'].rotation_euler = Euler([math.radians(a) for a in rot], 'XYZ')
    Mw = r['body'].matrix_world.copy(); bpy.context.view_layer.update(); Mw = Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot], 'XYZ').to_matrix().to_4x4()
    for p, h in zip(r['props'], r['hubs']):
        p.matrix_world = Mw @ Matrix.Translation(h)
    meta['parked'].append(dict(name=f'park{k}', loc=list(loc), rot=list(rot), hubs=r['hubs'], holes=[list(Mw @ Vector(p)) for p, n in r['holes']][:60]))
    for sg in (1, -1):
        for dx in (-0.85, 0.85):
            w = Mw @ Vector((B.MAIN_WHEEL[0] + dx, sg * B.MAIN_WHEEL[1], 0))
            K.box(f'p{k}_chock{sg}{dx}', (0.25, 0.5, 0.22), loc=(w.x, w.y, 0.11), rot=(0, 0, yaw), mat=K.mat_pbr('chock', color=(0.55, 0.42, 0.22), rough=0.8), bevel=0.02, collide=False)
for nm, hc in (('taxi', 1.0), ('air0', 0.8), ('air1', 0.6), ('air2', 0.9)):
    r = B.build(K, nm, TEX, holes='survivor', props='disc', gear=True, coll='DYNAMIC', seed={'taxi': 41, 'air0': 43, 'air1': 47, 'air2': 53}[nm], hole_count=hc)
    park = (-400.0 - 60 * len(meta['extra']), -400.0, 3.0)
    r['body'].location = park
    for p, h in zip(r['props'], r['hubs']):
        p.location = (park[0] + h[0], park[1] + h[1], park[2] + h[2])
    meta['extra'][nm] = dict(hubs=r['hubs'], park=list(park))

# ------------------------------------------------------------------ lights / probes
K.light('sun_overcast', 'SUN', rot=(0, 0, 0), power=1.6, color=(0.95, 0.96, 1.0), radius=9.0, states=['overcast'])
bpy.data.objects['sun_overcast'].rotation_euler = Euler((math.radians(42), 0, math.radians(-35)), 'XYZ')
K.light('sun_sunset', 'SUN', rot=(0, 0, 0), power=4.2, color=(1.0, 0.62, 0.36), radius=1.0, states=['sunset'])
bpy.data.objects['sun_sunset'].rotation_euler = Euler((math.radians(80), 0, math.radians(-75)), 'XYZ')     # low sun from -X / slightly +Y
K.probe('apron', (-15.0, -15.0, 3.0), (-110, -80, -0.2), (70, 40, 40))
json.dump(meta, open(os.path.join(HERE, 'airfield_meta.json'), 'w'), indent=1)
json.dump([-112, 72, -82, 42, -0.2, 22], open(os.path.join(HERE, 'vv_box.json'), 'w'))
K.save(__file__)
