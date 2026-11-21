"""video_003 / stadium: Francis Field, St. Louis, 30 August 1904 — start and finish of the Olympic marathon. Cinder track along X
(y -3..3); finish line at x = 0 with two white posts (y +-3.3) and a breakable tape (DYNAMIC tape_l / tape_r, hinged at the
posts); start line at x = -14. North: white rail (y 5.0), a covered wooden grandstand (tiers y 6.6..14.6) with the
'OLYMPIC GAMES / ST. LOUIS 1904' banner on the roof fascia (facing -Y), bunting and flags; judges' stand at (4.2, 4.1).
South: grass infield and the brick Collegiate-Gothic gymnasium (y = -38). Blender Z-up metres."""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bpy, bmesh
from mathutils import Vector
import nature as N
TEX = os.path.join(HERE, '../_shared/tex')

K.new_scene(world_color=(0.55, 0.66, 0.88), world_strength=0.6)
cinder = K.mat_image('cinder', os.path.join(TEX, 'cinder.png'), rough=0.95, tile=3.0)
grass = K.mat_image('infield', os.path.join(TEX, 'infield.png'), rough=0.95, tile=3.0)
far_g = K.mat_pbr('ground_far_st', color=(0.34, 0.4, 0.2), rough=0.95)
white = K.mat_image('white_paint_wood', os.path.join(TEX, 'planks_white.png'), rough=0.75, tile=1.6)
stand = K.mat_image('stand_wood', os.path.join(TEX, 'planks_weathered.png'), rough=0.85, tile=1.4)
roof = K.mat_pbr('stand_roof', color=(0.2, 0.19, 0.18), rough=0.85)
green = K.mat_pbr('stand_green', color=(0.12, 0.22, 0.16), rough=0.6)
chalk = K.mat_pbr('chalk', color=(0.92, 0.92, 0.88), rough=0.95)
brick = K.mat_image('gym_brick', os.path.join(TEX, 'brick.png'), rough=0.85, tile=2.0)
stone = K.mat_pbr('gym_stone', color=(0.62, 0.58, 0.5), rough=0.85)
slate = K.mat_pbr('gym_slate', color=(0.16, 0.17, 0.19), rough=0.7)
glass = K.mat_pbr('gym_window', color=(0.08, 0.09, 0.11), rough=0.15)
redc = K.mat_pbr('bunting_red', color=(0.62, 0.06, 0.07), rough=0.85)
whitec = K.mat_pbr('bunting_white', color=(0.85, 0.83, 0.78), rough=0.85)
bluec = K.mat_pbr('bunting_blue', color=(0.08, 0.12, 0.38), rough=0.85)
tape_m = K.mat_pbr('finish_tape', color=(0.95, 0.94, 0.9), rough=0.7)
pole = K.mat_pbr('flag_pole', color=(0.85, 0.84, 0.8), rough=0.5)
bark = K.mat_pbr('st_bark', color=(0.22, 0.17, 0.12), rough=0.9)
leaf = K.mat_pbr('st_leaf', color=(0.16, 0.25, 0.09), rough=0.85)
leaf_far = K.mat_pbr('st_treeline', color=(0.2, 0.28, 0.15), rough=0.9)

# ground: track + aprons + infield (receivers), far ground
K.box('track', (84, 6.0, 0.1), loc=(0, 0, -0.05), mat=cinder, collide=False, bevel=0)
K.box('apron_n', (84, 12.0, 0.1), loc=(0, 9.0, -0.05), mat=grass, collide=False, bevel=0)
K.box('infield', (84, 22.0, 0.1), loc=(0, -14.0, -0.05), mat=grass, collide=False, bevel=0)
K.box('ground_far', (900, 900, 0.1), loc=(0, 0, -0.11), mat=far_g, collide=False, bevel=0)['no_lightmap'] = True
for sy in (-1, 1):   # wooden curbs
    K.box(f'curb{sy}', (84, 0.06, 0.08), loc=(0, sy * 3.03, 0.04), mat=white, bevel=0.005, collide=False)
K.box('finish_line', (0.09, 5.98, 0.004), loc=(0, 0, 0.002), mat=chalk, bevel=0, collide=False)
K.box('start_line', (0.09, 5.98, 0.004), loc=(-14, 0, 0.002), mat=chalk, bevel=0, collide=False)

# finish posts + FINISH board + breakable tape (DYNAMIC halves hinged at the posts)
for sy in (-1, 1):
    K.cylinder(f'finish_post{sy}', 0.05, 2.1, loc=(0, sy * 3.32, 1.05), mat=white, verts=14)
    K.cylinder(f'finish_cap{sy}', 0.07, 0.06, loc=(0, sy * 3.32, 2.13), mat=K.mat_pbr('post_cap_red', color=(0.6, 0.08, 0.08), rough=0.5), verts=14, collide=False)
for sy, nm in ((-1, 'tape_r'), (1, 'tape_l')):
    t = K.box(nm, (0.012, 3.24, 0.035), loc=(0, sy * 1.65, 1.22), mat=tape_m, bevel=0, collide=False)
    bpy.context.scene.cursor.location = (0, sy * 3.28, 1.22); bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); bpy.context.view_layer.objects.active = t
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR'); bpy.context.scene.cursor.location = (0, 0, 0)
    K.make_dynamic(t); t['collide'] = False

# north rail
parts = []
for i in range(-17, 18):
    parts.append(K.box(f'rail_post{i}', (0.08, 0.08, 1.05), loc=(i * 2.4, 5.0, 0.525), mat=white, bevel=0.006, collide=False))
for k, z in enumerate((0.5, 1.0)):
    parts.append(K.box(f'rail_bar{k}', (82, 0.05, 0.07), loc=(0, 5.0, z), mat=white, bevel=0.006, collide=False))
K.join(parts, 'north_rail')['no_lightmap'] = True

# grandstand: 8 tiers rising north, roof on columns, back wall, bunting + banner on the fascia
X0, X1 = -26.0, 26.0; L = X1 - X0
for k in range(8):
    y = 6.6 + k * 1.0; z = 0.5 + k * 0.5
    K.box(f'tier{k}', (L, 1.0, 0.5 + k * 0.5), loc=(0, y + 0.5, (0.5 + k * 0.5) / 2), mat=stand, bevel=0.004)
    K.box(f'bench{k}', (L, 0.32, 0.05), loc=(0, y + 0.3, z + 0.42), mat=stand, bevel=0.006, collide=False)
    for i in range(int(L / 3) + 1):
        K.box(f'bench_leg{k}_{i}', (0.06, 0.06, 0.42), loc=(X0 + i * 3.0, y + 0.3, z + 0.21), mat=stand, bevel=0, collide=False)['no_lightmap'] = True
K.box('stand_back', (L + 0.4, 0.3, 7.6), loc=(0, 14.85, 3.8), mat=stand, bevel=0.01)
for sx in (-1, 1):
    K.box(f'stand_end{sx}', (0.3, 8.4, 7.5), loc=(sx * (L / 2 + 0.15), 10.8, 3.75), mat=stand, bevel=0.01)
for i in range(9):
    K.cylinder(f'stand_col{i}', 0.11, 5.6, loc=(X0 + i * L / 8, 6.45, 2.8), mat=green, verts=12)
K.box('roof', (L + 1.2, 9.6, 0.16), loc=(0, 10.6, 6.85), rot=(-8, 0, 0), mat=roof, bevel=0.01, collide=False)
K.box('fascia', (L + 1.2, 0.08, 1.0), loc=(0, 6.0, 6.05), mat=green, bevel=0.006, collide=False)
K.decal('fascia_banner', K.mat_image('banner_1904', os.path.join(TEX, 'banner_1904.png'), rough=0.85), (4.6, 0.92), loc=(-13.0, 5.955, 6.05), coll_name='STATIC')
K.decal('fascia_banner2', K.mat_image('banner_1904b', os.path.join(TEX, 'banner_1904.png'), rough=0.85), (4.6, 0.92), loc=(13.0, 5.955, 6.05), coll_name='STATIC')
# hanging title banner in the centre bay (portrait-friendly): cloth on two battens, hung from the fascia
K.box('banner_cloth', (4.0, 0.02, 3.4), loc=(0, 5.86, 3.8), mat=K.mat_pbr('banner_back', color=(0.82, 0.8, 0.74), rough=0.9), bevel=0, collide=False)
K.decal('banner_title', K.mat_image('banner_vertical', os.path.join(TEX, 'banner_vertical.png'), rough=0.9), (3.98, 3.38), loc=(0, 5.848, 3.8))
for z in (2.08, 5.52):
    K.cylinder(f'banner_batten{z}', 0.035, 4.3, loc=(0, 5.86, z), rot=(0, 90, 0), mat=stand, verts=10, collide=False)
for sx in (-1, 1):
    K.cylinder(f'banner_cord{sx}', 0.008, 0.5, loc=(sx * 1.9, 5.86, 5.8), mat=K.mat_pbr('cord', color=(0.5, 0.45, 0.35), rough=0.9), verts=6, collide=False)
for i in range(26):   # bunting swags along the gallery front
    x = X0 + 1.0 + i * (L - 2) / 25; c = (redc, whitec, bluec)[i % 3]
    bm = bmesh.new(); rows = []
    for s in range(11):
        a = math.pi * s / 10; xx = x + 0.95 * math.cos(math.pi - a); zz = 5.05 - 0.38 * math.sin(a)
        rows.append((bm.verts.new((xx, 6.08, zz - 0.18 * math.sin(a))), bm.verts.new((xx, 6.08, zz + 0.12))))
    for (a1, b1), (a2, b2) in zip(rows, rows[1:]): bm.faces.new((a1, a2, b2, b1))
    ob = K.from_bmesh(f'swag{i}', bm, c, collide=False); md = ob.modifiers.new('t', 'SOLIDIFY'); md.thickness = 0.01; ob['no_lightmap'] = True
flag = K.mat_image('flag_us', os.path.join(TEX, 'flag_us_1904.png'), rough=0.8)
for i, x in enumerate((-20, -7, 7, 20)):
    K.cylinder(f'flagpole{i}', 0.04, 4.0, loc=(x, 7.0, 8.6), mat=pole, verts=10, collide=False)
    fl = K.decal(f'flag{i}', flag, (1.9, 1.0), loc=(x + 0.98, 7.0, 10.0), rot=(90, 0, 0)); fl['no_lightmap'] = True
    K.decal(f'flag_back{i}', flag, (1.9, 1.0), loc=(x + 0.98, 7.002, 10.0), rot=(90, 0, 180))['no_lightmap'] = True

# judges' stand on the north apron, beside the finish
K.box('judges_deck', (2.0, 1.6, 0.08), loc=(4.2, 4.1, 0.9), mat=stand, bevel=0.006)
for sx in (-1, 1):
    for sy in (-1, 1):
        K.box(f'judges_leg{sx}{sy}', (0.09, 0.09, 1.9), loc=(4.2 + sx * 0.95, 4.1 + sy * 0.75, 0.95), mat=stand, bevel=0.005, collide=False)
K.box('judges_rail', (2.0, 0.05, 0.05), loc=(4.2, 3.32, 1.9), mat=stand, bevel=0, collide=False)
K.box('judges_skirt', (2.0, 0.03, 0.85), loc=(4.2, 3.31, 0.45), mat=whitec, bevel=0, collide=False)
for k in range(4):
    K.box(f'judges_step{k}', (0.8, 0.3, 0.06), loc=(5.6, 4.6 - k * 0.0, 0.2 + k * 0.22), mat=stand, bevel=0.004, collide=False)

# gymnasium (south, beyond the infield): brick hall + two crenellated towers + stone trim
GY = -38.0
K.box('gym_hall', (30, 14, 11), loc=(0, GY - 7, 5.5), mat=brick, bevel=0.02, collide=False)
for sy in (-1, 1):
    K.box(f'gym_roof{sy}', (30.4, 7.6, 0.2), loc=(0, GY - 7 + sy * 3.4, 12.7), rot=(sy * 30, 0, 0), mat=slate, collide=False)
for sx in (-1, 1):
    K.box(f'gym_tower{sx}', (5.0, 5.0, 17), loc=(sx * 9, GY + 1.0, 8.49), mat=brick, bevel=0.02, collide=False)
    for i in range(4):
        for j in (-1, 1):
            K.box(f'gym_cren{sx}_{i}_{j}', (0.7, 0.5, 0.8), loc=(sx * 9 - 1.9 + i * 1.27, GY + 1.0 + j * 2.3, 17.4), mat=stone, collide=False)
    K.box(f'gym_tower_trim{sx}', (5.2, 5.2, 0.35), loc=(sx * 9, GY + 1.0, 16.8), mat=stone, collide=False)
for i in range(5):
    x = -4.8 + i * 2.4
    K.box(f'gym_win{i}', (1.4, 0.06, 4.0), loc=(x, GY + 0.02, 6.5), mat=glass, collide=False, bevel=0)
    K.box(f'gym_winhead{i}', (1.7, 0.1, 0.3), loc=(x, GY + 0.04, 8.65), mat=stone, collide=False, bevel=0)
K.box('gym_door', (3.0, 0.08, 3.8), loc=(0, GY + 0.03, 1.9), mat=K.mat_pbr('gym_door', color=(0.18, 0.1, 0.06), rough=0.7), collide=False, bevel=0)
K.box('gym_band', (30.2, 0.12, 0.4), loc=(0, GY + 0.05, 10.6), mat=stone, collide=False, bevel=0)
for o in bpy.data.objects:
    if o.name.startswith('gym_'): o['no_lightmap'] = True

# trees + far
for k, (x, y, h) in enumerate(((-34, -10, 9), (34, -12, 10), (-38, 9, 8), (38, 11, 9), (-20, -30, 8.5), (22, -31, 9))):
    N.tree(K, f'tree{k}', (x, y), h=h, spread=h * 0.42, seed=70 + k, leaf=leaf, bark=bark)
N.tree_line(K, 'treeline', leaf_far, [(x, 46 + 4 * math.sin(x / 7)) for x in range(-120, 121, 7)] + [(x, -60 + 3 * math.sin(x / 9)) for x in range(-120, 121, 8)], seed=31)

K.light('sun', 'SUN', rot=(55, 0, -25), power=6.0, color=(1.0, 0.9, 0.74), radius=0.6, mode='mask')
K.probe('field', loc=(0, 0, 1.6), box_min=(-42, -25, 0), box_max=(42, 15, 12))
K.save(__file__)
