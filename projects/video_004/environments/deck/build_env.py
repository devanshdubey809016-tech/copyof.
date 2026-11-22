"""video_004 / deck: the bridge's west entrance (St. Louis side), June 1874 — on the roadway. Deck frame = river frame shifted
(x + 268, z - 27): road top z = 0, the entrance (city edge) at x = 0, the deck runs +X over the arches; the city street (x < 0)
between brick warehouses. Story assets: barrier gate with the BRIDGE CLOSED board (DYNAMIC 'gate_bar', pivot at the south post),
a brougham carriage, two stone-loaded test wagons, a surveyor's level + levelling staff, painted crowd cut-outs (DYNAMIC 'crowd_*')."""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bridgekit as BK
import bmesh, bpy
from mathutils import Vector
TEX = os.path.join(HERE, '../_shared/tex'); T = lambda n: os.path.join(TEX, n)
R = random.Random(7); OFF = (268.0, 0.0, -27.0)

K.new_scene(world_color=(0.42, 0.56, 0.8), world_strength=0.55)
M = dict(steel=K.mat_pbr('bridge_steel', color=(0.16, 0.18, 0.18), rough=0.5), steel_dark=K.mat_pbr('deck_steel', color=(0.11, 0.12, 0.12), rough=0.6),
         road=K.mat_image('road_planks', T('planks.png'), rough=0.85, tile=4.0), walk=K.mat_image('walk_planks', T('planks_dark.png'), rough=0.85, tile=4.0),
         curb=K.mat_image('curb_granite', T('granite.png'), rough=0.7, tile=4.0), iron=K.mat_pbr('cast_iron', color=(0.07, 0.075, 0.08), rough=0.45),
         lamp_glass=K.mat_pbr('lamp_glass_day', color=(0.75, 0.78, 0.74), rough=0.1))
stone = K.mat_image('pier_ashlar', T('ashlar.png'), rough=0.85, tile=4.0); cornice = K.mat_pbr('cornice_stone', color=(0.62, 0.58, 0.5), rough=0.8)
water = K.mat_image('river_water', T('river_ripples.png'), rough=0.16, tile=30.0)
cob = K.mat_image('street_cobbles', T('cobbles.png'), rough=0.85, tile=2.0); flag = K.mat_image('sidewalk_granite', T('granite.png'), rough=0.75, tile=4.0)
roof = K.mat_pbr('roof_tar', color=(0.16, 0.14, 0.13), rough=0.9)
FAC = [K.mat_image(n, T(n + '.png'), rough=0.85, tile=12.0) for n in ('wh_cotton', 'wh_grain', 'wh_plain', 'wh_hardware')]
TM = dict(bark=K.mat_pbr('bark', color=(0.2, 0.15, 0.1), rough=0.95), leaf=K.mat_pbr('leaf_summer', color=(0.17, 0.27, 0.09), rough=0.9))
wood = K.mat_pbr('wagon_wood', color=(0.42, 0.3, 0.18), rough=0.8); wood_dk = K.mat_pbr('wheel_wood', color=(0.24, 0.16, 0.1), rough=0.8)
paint_w = K.mat_pbr('gate_white', color=(0.85, 0.84, 0.8), rough=0.6); paint_r = K.mat_pbr('gate_red', color=(0.62, 0.08, 0.08), rough=0.6)
brass = K.mat_pbr('brass', color=(0.75, 0.58, 0.26), rough=0.3, metal=1.0)

# ---------------- the bridge (same geometry as the river environment, shifted)
BK.masonry('br', stone, cornice, off=OFF, abutments=(-1,))
BK.bridge_steel('brA', M, off=OFF, spans=BK.SPANS[:1], detail=1.0)
BK.bridge_steel('brB', M, off=OFF, spans=BK.SPANS[1:], detail=0.5)
BK.deck_structure('deck', M, -268, -173, off=OFF, lightmap=True)            # near section: x 0..95 (baked)
BK.deck_structure('deckfar', M, -173, 300, off=OFF, lightmap=False)        # far section
for sy in (-1, 1):
    BK.railing(f'rail_{sy}', M, -268, -173, sy * 7.45, off=OFF, post=2.4, balusters=True, lightmap_posts=True)
    BK.railing(f'railfar_{sy}', M, -173, 300, sy * 7.45, off=OFF, post=2.4, balusters=False, lightmap_posts=False)
for k, x in enumerate(range(15, 560, 30)):
    for sy in (-1, 1):
        BK.gas_lamp(f'lamp_{k}_{sy}', (x, sy * 7.15, 0.2), M)
        if x > 95:
            for o in bpy.data.objects:
                if o.name.startswith(f'lamp_{k}_{sy}'):
                    o['no_lightmap'] = True
K.box('water', (3000, 3000, 0.1), loc=(268, 0, -27.05), mat=water, collide=False, bevel=0)['no_lightmap'] = True
def prism(name, pts_xz, y0, y1, mat, lm=False):
    bm = bmesh.new(); a = [bm.verts.new((x, y0, z)) for x, z in pts_xz]; b = [bm.verts.new((x, y1, z)) for x, z in pts_xz]; n = len(pts_xz)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(list(reversed(a))); bm.faces.new(b); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = K.from_bmesh(name, bm, mat, collide=False); o['no_lightmap'] = not lm; return o
prism('levee_slope', [(6, -28), (6, -26.8), (-64, -20.0), (-64, -28)], -900, 900, K.mat_image('levee_cobbles', T('cobbles.png'), rough=0.8, tile=2.0))
prism('east_bank', [(530, -28), (530, -26.7), (540, -24.4), (1400, -24.0), (1400, -28)], -900, 900, K.mat_pbr('bank_grass', color=(0.21, 0.28, 0.11), rough=0.95))
for k in range(40):
    x = R.uniform(560, 1000); y = R.uniform(-500, 500)
    t, c = BK.tree(f'etree_{k}', (x, y, -24.1), R.uniform(10, 18), TM, R); t['no_lightmap'] = True; c['no_lightmap'] = True

# ---------------- approach street (x < 0): cobbles, granite sidewalks, warehouses both sides, gas lamps
K.box('street', (140, 30, 0.3), loc=(-70.0, 0, -0.15), mat=cob, collide=False, bevel=0)
for sy in (-1, 1):
    K.box(f'sidewalk_{sy}', (140, 4.0, 0.18), loc=(-70.0, sy * 13.0, 0.09), mat=flag, collide=True, bevel=0.01)
    K.box(f'swcurb_{sy}', (140, 0.2, 0.2), loc=(-70.0, sy * 10.9, 0.1), mat=K.mat_pbr('curb_dark', color=(0.32, 0.31, 0.3), rough=0.8), collide=True, bevel=0.01)
    x = -12.0; k = 0
    while x > -140:
        w = R.uniform(14, 22); h = R.choice((12.0, 14.5, 17.0)); m = FAC[(k + (sy > 0)) % 4]
        b = K.box(f'bld_{sy}_{k}', (w - 0.3, 14, h), loc=(x - w / 2, sy * 22.0, h / 2), mat=m, collide=False, bevel=0)
        if x < -40:
            b['no_lightmap'] = True
        K.box(f'bld_roof_{sy}_{k}', (w, 14.6, 0.7), loc=(x - w / 2, sy * 22.0, h + 0.35), mat=cornice if k % 2 else roof, collide=False, bevel=0)['no_lightmap'] = True
        K.box(f'bld_awn_{sy}_{k}', (w * 0.7, 1.6, 0.08), loc=(x - w / 2, sy * 14.3, 3.4), rot=(sy * -12, 0, 0), mat=K.mat_pbr(f'awning_{k % 3}', color=((0.5, 0.18, 0.12), (0.2, 0.3, 0.22), (0.62, 0.55, 0.4))[k % 3], rough=0.9), collide=False, bevel=0)
        x -= w; k += 1
    for j, x in enumerate((-6, -28, -50, -72)):
        BK.gas_lamp(f'slamp_{sy}_{j}', (x, sy * 11.4, 0.18), M)
K.box('bld_end', (14, 60, 18), loc=(-150, 0, 9), mat=FAC[1], collide=False, bevel=0)['no_lightmap'] = True
for sy in (-1, 1):   # entrance pylons with lanterns
    K.box(f'pylon_{sy}', (1.5, 1.5, 4.0), loc=(-0.8, sy * 8.4, 2.0), mat=stone, collide=True, bevel=0.03)
    K.box(f'pylon_cap_{sy}', (1.8, 1.8, 0.35), loc=(-0.8, sy * 8.4, 4.17), mat=cornice, collide=False, bevel=0.03)
    K.box(f'pylon_lamp_{sy}', (0.5, 0.5, 0.7), loc=(-0.8, sy * 8.4, 4.7), mat=M['lamp_glass'], collide=False, bevel=0.01)
    K.box(f'pylon_lampcap_{sy}', (0.62, 0.62, 0.12), loc=(-0.8, sy * 8.4, 5.1), mat=M['iron'], collide=False, bevel=0.01)

# ---------------- barrier gate (DYNAMIC bar with the BRIDGE CLOSED board, pivot at the south post)
for sy in (-1, 1):
    K.box(f'gate_post_{sy}', (0.22, 0.22, 1.25), loc=(3.0, sy * 5.45, 0.625), mat=paint_w, collide=True, bevel=0.02)
    K.box(f'gate_postcap_{sy}', (0.28, 0.28, 0.06), loc=(3.0, sy * 5.45, 1.28), mat=paint_r, collide=False, bevel=0.01)
parts = []
for i in range(10):
    parts.append(K.box(f'gate_seg_{i}', (0.12, 1.1, 0.12), loc=(3.0, -5.45 + 0.55 + i * 1.1, 1.1), mat=paint_r if i % 2 else paint_w, collide=False, bevel=0.004))
parts.append(K.box('gate_board', (0.04, 1.7, 0.6), loc=(3.0, -0.55, 0.68), mat=K.mat_pbr('board_back', color=(0.16, 0.2, 0.15), rough=0.85), collide=False, bevel=0.004))
parts.append(K.decal('gate_sign', K.mat_image('sign_closed', T('sign_closed.png'), rough=0.8), (1.65, 0.578), loc=(2.975, -0.55, 0.68), rot=(90, 0, -90)))
gate = K.join(parts, 'gate_bar', origin=(3.0, -5.45, 1.1)); K.make_dynamic(gate)

# ---------------- brougham carriage (static, on the street before the gate; the 2D horse stands in the shafts)
CX, CY = -6.2, -2.4
def wheel(name, x, y, z, r):
    K.cylinder(name, r, 0.07, loc=(x, y, z), rot=(90, 0, 0), mat=wood_dk, verts=28, collide=False, bevel=0.01)
    K.cylinder(name + '_hub', 0.08, 0.2, loc=(x, y, z), rot=(90, 0, 0), mat=brass, verts=12, collide=False, bevel=0.005)
for sy in (-1, 1):
    wheel(f'car_wr_{sy}', CX - 0.9, CY + sy * 0.78, 0.6, 0.6); wheel(f'car_wf_{sy}', CX + 0.85, CY + sy * 0.78, 0.42, 0.42)
K.box('car_body', (1.5, 1.25, 1.15), loc=(CX - 0.55, CY, 1.32), mat=K.mat_pbr('carriage_green', color=(0.08, 0.16, 0.12), rough=0.35), collide=True, bevel=0.06)
K.box('car_roof', (1.62, 1.35, 0.08), loc=(CX - 0.55, CY, 1.93), mat=K.mat_pbr('carriage_black', color=(0.03, 0.03, 0.03), rough=0.4), collide=False, bevel=0.03)
for sy in (-1, 1):
    K.box(f'car_window_{sy}', (0.55, 0.02, 0.45), loc=(CX - 0.3, CY + sy * 0.63, 1.55), mat=K.mat_pbr('carriage_glass', color=(0.12, 0.14, 0.15), rough=0.08), collide=False, bevel=0.005)
    K.box(f'car_door_{sy}', (0.6, 0.02, 0.05), loc=(CX - 0.3, CY + sy * 0.63, 1.2), mat=brass, collide=False, bevel=0)
K.box('car_box', (0.6, 1.1, 0.5), loc=(CX + 0.55, CY, 1.15), mat=K.mat_pbr('carriage_black2', color=(0.05, 0.05, 0.05), rough=0.4), collide=True, bevel=0.03)
K.box('car_seat', (0.45, 1.0, 0.1), loc=(CX + 0.5, CY, 1.47), mat=K.mat_pbr('seat_leather', color=(0.25, 0.08, 0.06), rough=0.5), collide=True, bevel=0.02)
K.box('car_foot', (0.35, 1.0, 0.04), loc=(CX + 1.0, CY, 0.95), rot=(0, -20, 0), mat=wood_dk, collide=False, bevel=0.005)
bm = bmesh.new()
for sy in (-1, 1):
    BK.sweep(bm, [Vector((CX + 0.9, CY + sy * 0.42, 0.7)), Vector((CX + 2.4, CY + sy * 0.4, 0.95)), Vector((CX + 3.9, CY + sy * 0.36, 1.08))], 0.03, 6, caps=True)
K.from_bmesh('car_shafts', bm, wood_dk, collide=False, smooth=True)

# ---------------- load test: two freight wagons heaped with stone blocks; surveyor's level + levelling staff
for w, (wx, wy) in enumerate(((36.0, -2.4), (42.5, 2.2))):
    K.box(f'wag_bed_{w}', (4.2, 2.0, 0.25), loc=(wx, wy, 1.05), mat=wood, collide=True, bevel=0.02)
    for sy in (-1, 1):
        K.box(f'wag_side_{w}_{sy}', (4.2, 0.08, 0.45), loc=(wx, wy + sy * 0.96, 1.38), mat=wood, collide=True, bevel=0.01)
        for sx in (-1, 1):
            K.cylinder(f'wag_wheel_{w}_{sy}_{sx}', 0.62, 0.1, loc=(wx + sx * 1.5, wy + sy * 1.06, 0.62), rot=(90, 0, 0), mat=wood_dk, verts=28, collide=False, bevel=0.01)
            K.cylinder(f'wag_hub_{w}_{sy}_{sx}', 0.1, 0.24, loc=(wx + sx * 1.5, wy + sy * 1.06, 0.62), rot=(90, 0, 0), mat=M['iron'], verts=12, collide=False, bevel=0.005)
    K.box(f'wag_tongue_{w}', (2.2, 0.08, 0.08), loc=(wx + 3.1, wy, 0.75), rot=(0, 10, 0), mat=wood_dk, collide=False, bevel=0.005)
    for i in range(3):
        for j in range(2):
            for k in range(2 if i != 1 else 3):
                K.box(f'wag_block_{w}_{i}_{j}_{k}', (1.2, 0.85, 0.5), loc=(wx - 1.35 + i * 1.32, wy - 0.45 + j * 0.92, 1.43 + k * 0.52), rot=(0, 0, R.uniform(-3, 3)), mat=stone, collide=True, bevel=0.02)
LV = (30.0, -6.05)
bm = bmesh.new()
for a in (0, 120, 240):
    BK.tube(bm, (LV[0], LV[1], 1.36), (LV[0] + 0.42 * math.cos(math.radians(a)), LV[1] + 0.42 * math.sin(math.radians(a)), 0.2), 0.018, 6)
K.from_bmesh('level_tripod', bm, wood, collide=False, smooth=True)
K.cylinder('level_head', 0.07, 0.06, loc=(LV[0], LV[1], 1.39), mat=brass, verts=16, collide=False, bevel=0.005)
K.cylinder('level_scope', 0.035, 0.46, loc=(LV[0], LV[1], 1.47), rot=(0, 90, 0), mat=brass, verts=16, collide=False, bevel=0.004)
K.cylinder('level_eyepiece', 0.022, 0.06, loc=(LV[0] - 0.255, LV[1], 1.47), rot=(0, 90, 0), mat=M['iron'], verts=12, collide=False, bevel=0.003)
for i in range(10):   # levelling staff on the north curb, red/white bands
    K.box(f'staff_{i}', (0.09, 0.045, 0.3), loc=(55.0, 5.25, 0.37 + i * 0.3), mat=paint_r if i % 2 else paint_w, collide=False, bevel=0.002)

# ---------------- painted crowd cut-outs (DYNAMIC: shots hide or move them)
CR = {'crowd_stand': K.mat_image('crowd_stand_m', T('crowd_stand.png'), rough=0.9, alpha='mask'), 'crowd_cheer': K.mat_image('crowd_cheer_m', T('crowd_cheer.png'), rough=0.9, alpha='mask'),
      'crowd_dense': K.mat_image('crowd_dense_m', T('crowd_dense.png'), rough=0.9, alpha='mask')}
crowd_rows = [('crowd_a', 'crowd_stand', -9.0, 0.0, 12.0), ('crowd_b', 'crowd_dense', -12.5, 1.0, 13.0), ('crowd_c', 'crowd_stand', -16.0, -1.2, 14.0), ('crowd_d', 'crowd_dense', -20.0, 0.6, 15.0)]
for nm, img, x, y, w in crowd_rows:
    d = K.decal(nm, CR[img], (w, w / 4), loc=(x, y, w / 8 - 0.02), rot=(90, 0, 90)); K.make_dynamic(d)
for k in range(3):   # crowds on the deck (rush shot), facing -X (toward the camera that looks back at the entrance)
    d = K.decal(f'crowd_run_{k}', CR['crowd_cheer'], (11.0, 2.75), loc=(-10.0 - k * 3.5, (-1.2, 1.4, 0.0)[k], 1.36), rot=(90, 0, 90)); K.make_dynamic(d)

# ---------------- sky, sun, probes
K.make_dynamic(BK.sky_dome('sky_day', T('sky_day.png'), radius=2400, strength=1.0, z0=-40))
K.light('sun', 'SUN', rot=(42, 0, 35), power=5.0, color=(1.0, 0.95, 0.86), radius=0.6, mode='mask')
K.probe('deck', loc=(20, 0, 1.6), box_min=(-140, -30, -28), box_max=(600, 30, 40))
K.probe('street_probe', loc=(-12, 0, 1.6), box_min=(-140, -15, -0.3), box_max=(0, 15, 20))
K.visvol_box((-32, -12, -0.5), (72, 12, 6.0), cell=0.25)
K.save(__file__)
