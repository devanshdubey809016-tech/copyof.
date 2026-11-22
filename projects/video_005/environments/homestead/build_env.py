"""video_005 / homestead: a Botswana cattle farmer's homestead on red Kalahari sand, and the neighbour's farm across the boundary.

Layout (Blender metres, Z up; most cameras look toward +Y):
  farmer's yard  centre (-2, 4): rondavel A (-7, 5) r 2.3 and B (-3, 10.5) r 1.9 (ochre mud walls, lekgapho band, conical thatch),
                 porch bench (-5.0, 2.3), PAINT BUCKET (DYNAMIC) on the sand at (-4.15, 2.0); thorn-branch kraal centre (2, 16) r 4
                 (gateway toward -Y); perimeter pole fence along y = -6 with the GATE gap at x -3.6 .. -1.4 (one leaf swung open).
  boundary       weathered post-and-rail fence along x = 7 (y -12 .. 22), rails at 0.55 / 1.05 m — the neighbour leans on it (s06).
  neighbour farm square kraal x 10.5..19.5, y 1.5..10.5 ringed by a 5-wire ELECTRIC FENCE (steel posts, white insulators), energiser
                 + solar panel on the corner post (10.5, 1.5), danger sign at (13.5, 1.5); chalk TALLY BOARD on posts at (16.0, 0.4) facing
                 -Y; lookout platform (deck z = 2.0) at (21.5, 2.5); brick house with corrugated roof at (17, 17).
  surroundings   dry-grass tufts (none in the yards), umbrella-thorn acacias, rocks, mesas on the horizon, day sky dome.
Sun: late morning from the south-west behind most cameras (mask light), sky from the emissive dome."""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import assets as A
import bmesh, bpy
from mathutils import Vector
TEX = os.path.join(HERE, '../_shared/tex')
rnd = random.Random(11)

K.new_scene(world_color=(0.55, 0.66, 0.82), world_strength=0.05)
sand = K.mat_pbr('yard_sand', lib='sand_kalahari_01', tile=3.0)
veld = K.mat_pbr('veld_ground', lib='savanna_ground_01', tile=4.0)
mud = K.mat_pbr('hut_mud', lib='mud_plaster_01', tile=2.0)
thatch = K.mat_pbr('hut_thatch', lib='thatch_grass_01', tile=0.8)
wood = K.mat_pbr('fence_wood', lib='wood_weathered_01', tile=1.0)
pole = K.mat_pbr('kraal_pole', color=(0.36, 0.28, 0.20), rough=0.9)
thorn = K.mat_pbr('thorn_branch', color=(0.30, 0.24, 0.19), rough=0.9)
steel = K.mat_pbr('galv_steel', color=(0.62, 0.64, 0.66), rough=0.3, metal=1.0)
post_green = K.mat_pbr('tpost_green', color=(0.10, 0.24, 0.14), rough=0.5, metal=0.6)
insul = K.mat_pbr('insulator_white', color=(0.92, 0.92, 0.88), rough=0.4)
grass_m = [K.mat_pbr('grass_straw', color=(0.66, 0.54, 0.30), rough=0.8), K.mat_pbr('grass_pale', color=(0.78, 0.68, 0.45), rough=0.8),
           K.mat_pbr('grass_olive', color=(0.47, 0.45, 0.24), rough=0.8)]
rock_m = K.mat_pbr('rock_red', color=(0.42, 0.28, 0.20), rough=0.85)
dark = K.mat_pbr('doorway_dark', color=(0.03, 0.025, 0.02), rough=1.0)
brick = K.mat_pbr('house_wall', color=(0.86, 0.82, 0.74), rough=0.85)
tin = K.mat_pbr('roof_tin', color=(0.55, 0.57, 0.58), rough=0.4, metal=1.0)

# ---------------------------------------------------------------- ground + sky + horizon
K.box('ground_near', (48, 38, 0.2), loc=(7, 4, -0.1), mat=sand, collide=False, bevel=0)
bm = bmesh.new(); R0, NA = 260.0, 48
outer = [bm.verts.new((R0 * math.cos(2 * math.pi * i / NA), R0 * math.sin(2 * math.pi * i / NA), -0.04)) for i in range(NA)]
bm.faces.new(outer)
far = K.from_bmesh('ground_far', bm, veld, loc=(0, 0, 0), collide=False); far['no_lightmap'] = True
A.sky_dome('sky', 'sky_day.png', radius=180.0, strength=1.0)
A.hills_ring('hills', (0.50, 0.42, 0.40), r0=80, r1=130, seed=3, hmax=12)
# veld patches on the yard edge (sand grades into grass): low tufts only, see grass below

# ---------------------------------------------------------------- rondavels
def rondavel(name, c, r, wall_h, door_deg):
    cx, cy = c
    w = K.cylinder(name + '_wall', r, wall_h, loc=(cx, cy, wall_h / 2), mat=mud, verts=48, bevel=0)
    a = math.radians(door_deg); dx, dy = math.cos(a), math.sin(a)
    cutter = K.box(name + '_doorcut', (0.95, 1.2, 1.75), loc=(cx + dx * r, cy + dy * r, 0.875), rot=(0, 0, door_deg + 90), collide=False, bevel=0)
    K.cut(w, cutter)
    K.box(name + '_doorvoid', (0.92, 0.25, 1.72), loc=(cx + dx * (r - 0.32), cy + dy * (r - 0.32), 0.86), rot=(0, 0, door_deg + 90), mat=dark, collide=False, bevel=0)
    K.box(name + '_lintel', (1.25, 0.16, 0.12), loc=(cx + dx * (r + 0.02), cy + dy * (r + 0.02), 1.86), rot=(0, 0, door_deg + 90), mat=wood, bevel=0.01, collide=False)
    # lekgapho band around the lower wall (custom UVs: pattern repeats ~ every 1.3 m)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); N = 96; rr = r + 0.012; rings = []
    for z in (0.02, 0.55):
        rings.append([bm.verts.new((cx + rr * math.cos(2 * math.pi * i / N), cy + rr * math.sin(2 * math.pi * i / N), z)) for i in range(N + 1)])
    rep = round(2 * math.pi * r / 1.3)
    for i in range(N):
        ang = 2 * math.pi * (i + 0.5) / N
        if abs(((math.degrees(ang) - door_deg) + 180) % 360 - 180) < math.degrees(0.6 / r):
            continue
        f = bm.faces.new((rings[0][i], rings[0][i + 1], rings[1][i + 1], rings[1][i]))
        for l, (u, v) in zip(f.loops, ((i / N * rep, 0), ((i + 1) / N * rep, 0), ((i + 1) / N * rep, 1), (i / N * rep, 1))):
            l[uv].uv = (u, v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    K.from_bmesh(name + '_band', bm, K.mat_image('lekgapho', os.path.join(TEX, 'lekgapho.png'), rough=0.9, tile=1.0), collide=False, keep_uv=True, smooth=True)
    roof = K.cylinder(name + '_roof', r + 0.55, 2.2, loc=(cx, cy, wall_h + 1.02), mat=thatch, verts=48, bevel=0, r2=0.05, collide=False)
    K.cylinder(name + '_eave', r + 0.56, 0.12, loc=(cx, cy, wall_h - 0.07), mat=thatch, verts=48, bevel=0, r2=r + 0.48, collide=False)
    K.cylinder(name + '_finial', 0.07, 0.35, loc=(cx, cy, wall_h + 2.2), mat=pole, verts=10, collide=False)
    return w
rondavel('hutA', (-7.0, 5.0), 2.3, 1.95, -60)
rondavel('hutB', (-3.0, 10.5), 1.9, 1.85, -95)

# porch bench (two stone blocks + plank) and the paint bucket
K.box('bench_plank', (1.5, 0.32, 0.06), loc=(-5.0, 2.3, 0.44), rot=(0, 0, 8), mat=wood, bevel=0.01)
for sx in (-1, 1):
    K.box(f'bench_leg_{sx}', (0.22, 0.28, 0.41), loc=(-5.0 + sx * 0.6, 2.3 + sx * 0.08, 0.205), rot=(0, 0, 8), mat=K.mat_pbr('bench_stone', color=(0.5, 0.40, 0.32), rough=0.9), bevel=0.02)
A.paint_bucket('paint_bucket', (-4.15, 2.0, 0.0))
K.box('water_jerrycan', (0.18, 0.3, 0.42), loc=(-6.0, 2.55, 0.21), rot=(0, 0, 20), mat=K.mat_pbr('jerrycan_yellow', color=(0.85, 0.65, 0.08), rough=0.45), bevel=0.02, collide=False)
K.cylinder('clay_pot', 0.26, 0.5, loc=(-8.9, 2.9, 0.25), mat=K.mat_pbr('pot_clay', color=(0.45, 0.22, 0.12), rough=0.7), verts=24, r2=0.16, bevel=0.03, collide=False)

# ---------------------------------------------------------------- farmer's kraal + perimeter fence + gate
A.boma('kraal', (2.0, 16.5), 4.0, -90, 26, pole, thorn, seed=7)
for sx in (-1, 1):
    K.cylinder(f'kraal_gatepost_{sx}', 0.08, 1.9, loc=(2.0 + sx * 1.0, 12.45, 0.9), mat=pole, verts=10, bevel=0)
xs = [x * 0.5 for x in range(-28, 13)]
bmp = bmesh.new()
for x in xs:
    if -3.7 < x < -1.3:
        continue
    A.add_tube(bmp, (x + rnd.uniform(-0.05, 0.05), -6.0 + rnd.uniform(-0.06, 0.06), -0.05), (x + rnd.uniform(-0.05, 0.05), -6.0 + rnd.uniform(-0.05, 0.05), rnd.uniform(1.05, 1.3)), 0.045, 0.035, 6)
for z in (0.45, 0.95):
    A.add_tube(bmp, (-14.0, -6.0, z), (-3.75, -6.0, z), 0.03, 0.03, 6); A.add_tube(bmp, (-1.25, -6.0, z), (6.2, -6.0, z), 0.03, 0.03, 6)
pf = K.from_bmesh('perimeter_fence', bmp, pole, collide=False); pf['no_lightmap'] = True
for x in (-3.75, -1.25):
    K.cylinder(f'gatepost_{x}', 0.09, 1.7, loc=(x, -6.0, 0.8), mat=wood, verts=12, bevel=0)
bmg = bmesh.new()   # gate leaf hinged at x -1.25, swung open ~100 deg into the yard
for z in (0.25, 0.7, 1.15):
    A.add_tube(bmg, (0, 0, z), (2.3, 0, z), 0.035, 0.035, 6)
for x in (0.1, 1.15, 2.25):
    A.add_tube(bmg, (x, 0, 0.12), (x, 0, 1.3), 0.04, 0.04, 6)
A.add_tube(bmg, (0.1, 0, 0.25), (2.25, 0, 1.15), 0.03, 0.03, 6)
K.from_bmesh('gate_leaf', bmg, wood, loc=(-1.25, -6.0, 0), rot=(0, 0, 98), collide=False)

# ---------------------------------------------------------------- boundary post-and-rail fence (x = 7)
for y in range(-12, 23, 3):
    K.box(f'bpost_{y}', (0.13, 0.13, 1.35), loc=(7.0, y, 0.6), rot=(0, 0, rnd.uniform(-4, 4)), mat=wood, bevel=0.01)
for z in (0.55, 1.05):
    for y0 in range(-12, 22, 3):
        K.box(f'brail_{z}_{y0}', (0.06, 3.0, 0.1), loc=(7.085, y0 + 1.5, z), mat=wood, bevel=0.008, collide=True)

# ---------------------------------------------------------------- neighbour's electric-fenced kraal
X0, X1, Y0, Y1 = 10.5, 19.5, 1.5, 10.5
corners = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
bmw = bmesh.new(); bmi = bmesh.new(); bmt = bmesh.new(); wire_z = (0.25, 0.5, 0.75, 1.0, 1.25)
for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
    L = math.hypot(bx - ax, by - ay); n = round(L / 3.0)
    for i in range(n):
        t = i / n; px, py = ax + (bx - ax) * t, ay + (by - ay) * t
        if (px, py) in corners:
            continue
        A.add_tube(bmt, (px, py, -0.05), (px, py, 1.42), 0.022, 0.022, 4)
        for z in wire_z:
            A.add_tube(bmi, (px, py - 0.03 if ay == by else py, z - 0.03), (px, py - 0.03 if ay == by else py, z + 0.03), 0.014, 0.014, 8)
    for z in wire_z:
        A.add_tube(bmw, (ax, ay, z), (bx, by, z), 0.0035, 0.0035, 4)
for k, (cx, cy) in enumerate(corners):
    K.cylinder(f'efence_corner_{k}', 0.06, 1.6, loc=(cx, cy, 0.78), mat=steel, verts=14, bevel=0)
tp = K.from_bmesh('efence_tposts', bmt, post_green, collide=False); tp['no_lightmap'] = True
ins = K.from_bmesh('efence_insulators', bmi, insul, collide=False); ins['no_lightmap'] = True
wr = K.from_bmesh('efence_wires', bmw, steel, collide=False); wr['no_lightmap'] = True
# energiser box + solar panel on the corner post, danger sign
K.box('energiser', (0.30, 0.16, 0.36), loc=(X0 - 0.03, Y0 - 0.16, 1.12), mat=K.mat_pbr('energiser_body', color=(0.16, 0.18, 0.20), rough=0.45), bevel=0.015)
K.decal('energiser_label', K.mat_image('energiser_label', os.path.join(TEX, 'energiser_label.png'), rough=0.5), (0.24, 0.15), loc=(X0 - 0.03, Y0 - 0.2425, 1.16))
K.cylinder('energiser_led', 0.012, 0.01, loc=(X0 + 0.08, Y0 - 0.243, 1.0), rot=(90, 0, 0), mat=K.mat_emit('led_red', color=(1.0, 0.08, 0.04), strength=12.0), verts=10, collide=False)
K.box('solar_panel', (0.55, 0.42, 0.03), loc=(X0, Y0 - 0.05, 1.75), rot=(-35, 0, 0), mat=K.mat_pbr('solar_cells', color=(0.04, 0.07, 0.16), rough=0.15, metal=0.3), bevel=0.005)
K.box('solar_frame', (0.04, 0.04, 0.4), loc=(X0, Y0 + 0.02, 1.55), mat=steel, bevel=0.003)
K.decal('danger_sign', K.mat_image('danger_sign', os.path.join(TEX, 'danger_sign.png'), rough=0.5), (0.48, 0.30), loc=(13.5, Y0 - 0.02, 0.88))
K.box('danger_sign_back', (0.5, 0.012, 0.32), loc=(13.5, Y0 + 0.0, 0.88), mat=steel, bevel=0.002, collide=False)
# tally board facing -Y, on two posts
K.box('tally_board', (1.3, 0.05, 0.65), loc=(16.0, 0.40, 1.95), mat=K.mat_pbr('board_back', color=(0.15, 0.12, 0.10), rough=0.9), bevel=0.01)
K.decal('tally_face', K.mat_image('tally_board', os.path.join(TEX, 'tally_board.png'), rough=0.85), (1.26, 0.62), loc=(16.0, 0.373, 1.95))
for sx in (-1, 1):
    K.box(f'tally_post_{sx}', (0.09, 0.09, 2.3), loc=(16.0 + sx * 0.55, 0.46, 1.13), mat=wood, bevel=0.008)
K.box('trough', (2.2, 0.6, 0.45), loc=(17.0, 8.5, 0.225), mat=K.mat_pbr('trough_concrete', color=(0.55, 0.55, 0.53), rough=0.8), bevel=0.02)
# lookout platform (deck top z = 2.0)
PX, PY = 21.5, 2.5
K.box('lookout_deck', (2.4, 2.4, 0.12), loc=(PX, PY, 1.94), mat=wood, bevel=0.01)
for sx in (-1, 1):
    for sy in (-1, 1):
        K.box(f'lookout_leg_{sx}_{sy}', (0.14, 0.14, 3.1), loc=(PX + sx * 1.1, PY + sy * 1.1, 1.55), mat=wood, bevel=0.01)
for sy in (1,):
    K.box('lookout_rail_back', (2.36, 0.07, 0.08), loc=(PX, PY + sy * 1.12, 2.93), mat=wood, bevel=0.008)
for sx in (-1, 1):
    K.box(f'lookout_rail_side_{sx}', (0.07, 2.36, 0.08), loc=(PX + sx * 1.12, PY, 2.95), mat=wood, bevel=0.008)
for k in range(8):
    K.box(f'ladder_rung_{k}', (0.5, 0.05, 0.05), loc=(PX + 0.4, PY - 1.45, 0.25 + k * 0.23), mat=wood, bevel=0.005, collide=False)
for sx in (-1, 1):
    K.box(f'ladder_side_{sx}', (0.06, 0.06, 2.1), loc=(PX + 0.4 + sx * 0.27, PY - 1.45, 1.0), mat=wood, bevel=0.005, collide=False)
# neighbour's house (white walls, corrugated tin roof, dark windows, door)
HX, HY = 17.0, 17.0
K.box('house', (7.0, 5.0, 2.7), loc=(HX, HY, 1.35), mat=brick, bevel=0.02)
bmr = bmesh.new()
for i in range(40):
    x = HX - 3.6 + i * 0.18
    A.add_tube(bmr, (x, HY - 2.9, 2.75), (x, HY + 2.9, 3.3), 0.05, 0.05, 6)
rf = K.from_bmesh('house_roof', bmr, tin, collide=False); rf['no_lightmap'] = True
K.box('house_roof_under', (7.3, 5.9, 0.04), loc=(HX, HY, 2.98), rot=(5.4, 0, 0), mat=tin, bevel=0, collide=False)
for x in (-2.0, 2.0):
    K.box(f'house_window_{x}', (1.1, 0.04, 0.9), loc=(HX + x, HY - 2.505, 1.6), mat=K.mat_pbr('window_dark', color=(0.08, 0.10, 0.12), rough=0.1), bevel=0)
K.box('house_door', (0.95, 0.04, 2.05), loc=(HX + 0.2, HY - 2.505, 1.025), mat=K.mat_pbr('door_green', color=(0.12, 0.30, 0.20), rough=0.5), bevel=0)

# ---------------------------------------------------------------- trees, rocks, grass
for k, (x, y, h, c) in enumerate(((-12.5, 13.0, 6.0, 5.0), (6.0, 23.0, 5.2, 4.4), (25.0, 9.0, 6.2, 5.2), (-16.0, -4.0, 4.8, 4.0), (27.0, -5.0, 5.5, 4.6),
                                  (-26.0, 26.0, 6.5, 5.5), (38.0, 28.0, 6.0, 5.0), (-34.0, 2.0, 5.5, 4.8), (12.0, 36.0, 6.4, 5.4), (45.0, -2.0, 5.8, 5.0))):
    A.acacia(f'acacia_{k}', (x, y, 0), height=h, crown=c, seed=k + 1)
A.rocks('rocks', rock_m, [(-10.5, -2.0, 0.5), (-10.0, -1.5, 0.3), (4.5, -9.0, 0.6), (24.0, 13.0, 0.7), (-14.0, 19.0, 0.8), (9.5, 26.0, 0.5), (3.5, 6.0, 0.18), (-8.6, 8.4, 0.25)])
def dens(x, y):
    d_yard = math.hypot((x + 2.0) / 9.5, (y - 4.5) / 8.0); d_nb = 1.0 if (X0 - 0.5 < x < X1 + 0.5 and Y0 - 0.5 < y < Y1 + 0.5) else 0.0
    v = max(0.0, min(1.0, (d_yard - 1.0) * 1.6))
    if d_nb:
        v *= 0.12
    if abs(x - 7.0) < 0.6:
        v *= 0.4
    if HX - 4 < x < HX + 4 and HY - 3 < y < HY + 3:
        v = 0
    if -4.5 < x < -0.5 and y < -6.0:   # track to the gate
        v *= 0.15
    return v
A.grass_field('grass', grass_m, (-30, 40, -22, 34, dens), 3200, seed=2, h=(0.22, 0.55), blades=(7, 11))

# ---------------------------------------------------------------- lights + probes
az, el = math.radians(-118), math.radians(46)
sd = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
K.light('sun', 'SUN', loc=(sd[0] * 40, sd[1] * 40, sd[2] * 40), target=(0, 0, 0), power=4.2, color=(1.0, 0.93, 0.83), radius=1.2, mode='mask')
K.probe('yard', loc=(-1.0, 1.5, 1.6), box_min=(-16, -14, 0), box_max=(7, 22, 12))
K.probe('neighbour', loc=(14.0, 0.0, 1.6), box_min=(7, -14, 0), box_max=(31, 22, 12))
K.save(__file__)
