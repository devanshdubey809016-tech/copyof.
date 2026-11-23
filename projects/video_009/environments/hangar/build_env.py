"""video_009 / hangar: wartime steel-truss maintenance hangar (interior 46 x 36 m, barrel roof 8 -> 13 m), sliding doors open to the
apron (-Y). Hero bomber parked inside, nose to the door (yaw -90), tail-down; holes on wings/tail; wing armour plates + engine armour
plates are DYNAMIC (shown / hidden per shot). Office corner (x 12..22.8, y 9..17.8): planning table, chalkboard with the hit diagram
(+ DYNAMIC overlay 'board_circles'), filing cabinet. Workshop along the -X wall. Writes bomber_meta.json (world points for make_shots)."""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bomber as B
import props as PR
import bpy, bmesh
from mathutils import Vector, Matrix, Euler

TEX = os.path.join(HERE, '../_shared/tex')
K.new_scene(world_color=(0.56, 0.60, 0.66), world_strength=1.1)
BX, BY, BYAW = 0.0, 2.0, -90.0
XW, Y0, Y1, ZW, ZR = 23.0, -18.0, 18.0, 8.0, 13.0       # half width, front/back wall, eave + ridge height
DOOR_X, DOOR_H = 20.0, 8.6

# ------------------------------------------------------------------ materials
conc = K.mat_image('hg_concrete', os.path.join(TEX, 'concrete.png'), rough=0.82, tile=4.0)
apron = K.mat_pbr('apron_conc', color=(0.50, 0.49, 0.46), rough=0.9)
grass = K.mat_pbr('grass', color=(0.20, 0.27, 0.13), rough=0.95)
clad = K.mat_pbr('clad', color=(0.42, 0.44, 0.42), rough=0.55, metal=0.35)
clad_in = K.mat_pbr('clad_in', color=(0.52, 0.53, 0.50), rough=0.7)
steel = K.mat_pbr('truss_steel', color=(0.28, 0.30, 0.29), rough=0.5, metal=0.6)
door_m = K.mat_pbr('door_steel', color=(0.33, 0.36, 0.30), rough=0.6, metal=0.3)
wood = K.mat_pbr('wood_table', lib='wood_oak_strip_01', tile=1.0)
board = K.mat_pbr('chalkboard', lib='slate_chalkboard_01', tile=2.0)
paint_g = K.mat_pbr('paint_grey', lib='paint_enamel_grey_01', tile=1.0)
M = dict(steel_dk=K.mat_pbr('pr_steel_dk', color=(0.16, 0.17, 0.17), rough=0.45, metal=0.7), rubber=K.mat_pbr('pr_rubber', color=(0.03, 0.03, 0.03), rough=0.85),
         oxy=K.mat_pbr('pr_oxygen', color=(0.10, 0.26, 0.14), rough=0.45), acet=K.mat_pbr('pr_acet', color=(0.36, 0.08, 0.07), rough=0.45),
         brass=K.mat_pbr('pr_brass', color=(0.72, 0.55, 0.25), rough=0.3, metal=1.0), gauge=K.mat_pbr('pr_gauge', color=(0.85, 0.84, 0.8), rough=0.3),
         stand=K.mat_pbr('pr_stand', color=(0.62, 0.55, 0.18), rough=0.55), chest=K.mat_pbr('pr_chest', color=(0.38, 0.12, 0.09), rough=0.45, metal=0.2),
         steel_lt=K.mat_pbr('pr_steel_lt', color=(0.6, 0.6, 0.6), rough=0.3, metal=1.0), engine=K.mat_pbr('pr_engine', color=(0.12, 0.12, 0.12), rough=0.45, metal=0.6),
         fins=K.mat_pbr('pr_fins', color=(0.35, 0.35, 0.36), rough=0.4, metal=0.8))
drum_od = K.mat_pbr('drum_od', color=(0.27, 0.29, 0.19), rough=0.6); drum_band = K.mat_pbr('drum_band', color=(0.55, 0.12, 0.08), rough=0.6)
armour = K.mat_pbr('armour_plate', color=(0.20, 0.21, 0.22), rough=0.62, metal=0.55)
weld = K.mat_pbr('weld_bead', color=(0.45, 0.40, 0.33), rough=0.35, metal=0.8)

# ------------------------------------------------------------------ floor, apron, ground
K.box('floor', (2 * XW, Y1 - Y0, 0.2), loc=(0, (Y0 + Y1) / 2, -0.1), mat=conc, bevel=0)
K.box('apron', (90, 60, 0.2), loc=(0, Y0 - 30 - 0.4, -0.1), mat=apron, bevel=0)['no_lightmap'] = True
for k, x in enumerate(range(-40, 41, 8)):      # apron expansion joints
    K.box(f'apron_j{k}', (0.05, 60, 0.004), loc=(x, Y0 - 30.4, 0.0015), mat=K.mat_pbr('joint', color=(0.2, 0.2, 0.19), rough=0.9), bevel=0, collide=False)['no_lightmap'] = True
g = K.box('grass', (1200, 1200, 0.2), loc=(0, -300, -0.13), mat=grass, bevel=0); g['no_lightmap'] = True

# ------------------------------------------------------------------ walls (corrugated steel), windows on the side walls
def arch_z(x):    # roof height at x (circular arc through (+-XW, ZW) and (0, ZR))
    R = (XW ** 2 + (ZR - ZW) ** 2) / (2 * (ZR - ZW)); return ZW + (math.sqrt(max(0, R * R - x * x)) - (R - (ZR - ZW)))
for sx in (-1, 1):
    w = K.box(f'wall_side{sx}', (0.25, Y1 - Y0 - 0.02, ZW - 0.02), loc=(sx * (XW + 0.125), (Y0 + Y1) / 2, (ZW - 0.02) / 2), mat=clad_in, bevel=0, collide=True)
    for k in range(5):
        c = K.box(f'wcut{sx}{k}', (1.0, 3.2, 1.6), loc=(sx * (XW + 0.125), -12 + k * 6, 5.6), bevel=0)
        K.cut(w, c)
        K.box(f'win{sx}_{k}', (0.03, 3.2, 1.6), loc=(sx * (XW + 0.08), -12 + k * 6, 5.6), mat=K.mat_glass('win_glass', color=(0.85, 0.88, 0.9), rough=0.12, style='thin'), bevel=0, collide=False)
        for j in range(3):
            K.box(f'wmul{sx}{k}{j}', (0.06, 0.05, 1.58), loc=(sx * (XW + 0.06), -12 + k * 6 - 0.8 + j * 0.8, 5.6), mat=steel, bevel=0, collide=False)
        K.box(f'wsill{sx}{k}', (0.12, 3.3, 0.06), loc=(sx * (XW + 0.02), -12 + k * 6, 4.78), mat=steel, bevel=0, collide=False)
# back + front walls up to the arch (extruded profile, 2 cm under the roof), door opening cut into the front wall
prof = [(-XW - 0.25, 0)] + [(x, arch_z(x) - 0.02) for x in [-XW + i * (2 * XW) / 26 for i in range(27)]] + [(XW + 0.25, 0)]
bw = K.extrude('wall_back', prof, 0.25, loc=(0, Y1 + 0.25, 0), rot=(90, 0, 0), mat=clad_in)
fw = K.extrude('wall_front', prof, 0.25, loc=(0, Y0, 0), rot=(90, 0, 0), mat=clad_in)
K.cut(fw, K.box('door_cut', (2 * DOOR_X, 2.0, DOOR_H * 2), loc=(0, Y0 - 0.1, 0), bevel=0))
K.box('door_head', (2 * DOOR_X + 0.2, 0.5, 0.6), loc=(0, Y0 - 0.1, DOOR_H + 0.3 - 0.001), mat=steel, bevel=0, collide=False)
K.box('door_track', (2 * XW + 14, 0.25, 0.25), loc=(0, Y0 - 0.55, DOOR_H + 0.4), mat=steel, bevel=0, collide=False)
# sliding door leaves stacked outside the opening edges (3 per side)
for sx in (-1, 1):
    for k in range(3):
        x = sx * (DOOR_X + 1.2 + 3.0 * k); y = Y0 - 0.55 - 0.32 * k
        K.box(f'door_leaf{sx}{k}', (6.4, 0.18, DOOR_H), loc=(x + sx * 1.5, y, DOOR_H / 2 + 0.05), mat=door_m, bevel=0.01, collide=False)
        for j in range(4):
            K.box(f'door_rib{sx}{k}{j}', (6.3, 0.06, 0.12), loc=(x + sx * 1.5, y - 0.11, 1.5 + j * 2.6), mat=steel, bevel=0, collide=False)
# outside cladding (exterior skin of side walls seen from the apron)
for sx in (-1, 1):
    K.box(f'wall_out{sx}', (0.05, 6, ZW + 0.5), loc=(sx * (XW + 0.3), Y0 + 2.5, (ZW + 0.5) / 2), mat=clad, bevel=0, collide=False)

# ------------------------------------------------------------------ barrel roof with two skylight bands, arched lattice trusses, purlins
NSEG = 26
xs = [-XW + i * (2 * XW) / NSEG for i in range(NSEG + 1)]
sky_bands = {8, 17}
for i in range(NSEG):
    x0, x1 = xs[i], xs[i + 1]
    def panel(nm, ya, yb):
        bm = bmesh.new(); t = 0.12
        v = [bm.verts.new(p) for p in ((x0, ya, arch_z(x0)), (x1, ya, arch_z(x1)), (x1, yb, arch_z(x1)), (x0, yb, arch_z(x0)),
                                       (x0, ya, arch_z(x0) + t), (x1, ya, arch_z(x1) + t), (x1, yb, arch_z(x1) + t), (x0, yb, arch_z(x0) + t))]
        for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            bm.faces.new([v[j] for j in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return K.from_bmesh(nm, bm, clad_in, collide=False)
    if i in sky_bands:
        for k, yc in enumerate(range(-15, 16, 6)):      # skylights between trusses: open 3 m panes (sky light), roofed elsewhere
            panel(f'roof_{i}_a{k}', yc - 3.0, yc - 1.5); panel(f'roof_{i}_b{k}', yc + 1.5, yc + 3.0)
            for j in range(3):
                K.box(f'sky_bar_{i}_{k}_{j}', (abs(x1 - x0) + 0.02, 0.05, 0.08), loc=((x0 + x1) / 2, yc - 1.5 + j * 1.5, (arch_z(x0) + arch_z(x1)) / 2 + 0.02),
                      rot=(0, -math.degrees(math.atan2(arch_z(x1) - arch_z(x0), x1 - x0)), 0), mat=steel, bevel=0, collide=False)['no_lightmap'] = True
    else:
        panel(f'roof_{i}', Y0 - 0.4, Y1 + 0.4)
truss_parts = []
for k, yc in enumerate(range(-15, 16, 6)):
    parts = []
    for i in range(NSEG):
        x0, x1 = xs[i], xs[i + 1]; za, zb = arch_z(x0) - 0.75, arch_z(x1) - 0.75
        L = math.hypot(x1 - x0, zb - za); a = -math.degrees(math.atan2(zb - za, x1 - x0))
        parts.append(K.box(f'tr{k}_ch{i}', (L + 0.05, 0.22, 0.22), loc=((x0 + x1) / 2, yc, (za + zb) / 2), rot=(0, a, 0), mat=steel, bevel=0, collide=False))
        parts.append(K.box(f'tr{k}_tc{i}', (L + 0.05, 0.18, 0.14), loc=((x0 + x1) / 2, yc, (za + zb) / 2 + 0.66), rot=(0, a, 0), mat=steel, bevel=0, collide=False))
        xm = (x0 + x1) / 2; zm = arch_z(xm) - 0.06
        for (xa, zaa) in ((x0, za), (x1, zb)):     # zig-zag web
            L2 = math.hypot(xm - xa, zm - zaa); a2 = -math.degrees(math.atan2(zm - zaa, xm - xa))
            parts.append(K.box(f'tr{k}_w{i}{xa}', (L2, 0.08, 0.08), loc=((xa + xm) / 2, yc, (zaa + zm) / 2), rot=(0, a2, 0), mat=steel, bevel=0, collide=False))
    for sx in (-1, 1):      # columns at the walls
        parts.append(K.box(f'tr{k}_col{sx}', (0.4, 0.3, ZW - 0.6), loc=(sx * (XW - 0.25), yc, (ZW - 0.6) / 2), mat=steel, bevel=0, collide=False))
    tr = K.join(parts, f'truss_{k}'); tr['collide'] = False; tr['no_lightmap'] = True
for j in range(-12, 13, 3):     # purlins
    x = j * XW / 13.5
    K.box(f'purlin{j}', (0.1, Y1 - Y0, 0.16), loc=(x, (Y0 + Y1) / 2, arch_z(x) - 0.1), mat=steel, bevel=0, collide=False)['no_lightmap'] = True

# ------------------------------------------------------------------ hanging lamps (enamel shades, emissive bulbs baked)
shade = K.mat_pbr('lamp_shade', color=(0.20, 0.27, 0.22), rough=0.4, metal=0.3); bulb = K.mat_emit('lamp_bulb', color=(1.0, 0.82, 0.58), strength=40.0)
LAMPS = [(x, y) for x in (-12, 0, 12) for y in (-9, 3, 15)]
for k, (x, y) in enumerate(LAMPS):
    zt = arch_z(x) - 0.8; zl = 7.2
    K.cylinder(f'lamp_wire{k}', 0.012, zt - zl, loc=(x, y, (zt + zl) / 2), mat=steel, verts=6, bevel=0, collide=False)
    K.lathe(f'lamp_shade{k}', [(0.6, -0.25), (0.42, -0.12), (0.18, 0.05), (0.06, 0.12)], loc=(x, y, zl), mat=shade, steps=28, collide=False, close_bottom=False, thickness=0.01)
    K.cylinder(f'lamp_bulb{k}', 0.09, 0.12, loc=(x, y, zl - 0.12), mat=bulb, verts=12, bevel=0, collide=False)
    K.light(f'lamp_fill{k}', 'POINT', loc=(x, y, zl - 0.35), power=900, color=(1.0, 0.84, 0.62), radius=0.3, mode='baked')

# ------------------------------------------------------------------ bomber (STATIC, lightmapped), parked tail-down
r = B.build(K, 'bomber', TEX, holes='survivor', props='blades', gear=True, coll='STATIC', seed=3, holes_separate=False)
loc, rot = B.park_transform(BX, BY, BYAW)
Mw = Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot], 'XYZ').to_matrix().to_4x4()
r['body'].matrix_world = Mw
K.make_dynamic(r['body'])     # DYNAMIC: probe + visibility-volume lit, real-time shadows (a lightmap this size was blotchy)
for p, (hx, hy, hz) in zip(r['props'], r['hubs']):
    p.matrix_world = Mw @ Matrix.Translation((hx, hy, hz)); K.make_dynamic(p)
W = lambda p: list(Mw @ Vector(p))
# chocks
for sg in (1, -1):
    for dx in (-0.85, 0.85):
        K.box(f'chock{sg}{dx}', (0.25, 0.5, 0.22), loc=tuple(W((B.MAIN_WHEEL[0] + dx, sg * B.MAIN_WHEEL[1], 0)))[:2] + (0.11,), rot=(0, 0, BYAW), mat=K.mat_pbr('chock', color=(0.55, 0.42, 0.22), rough=0.8), bevel=0.02, collide=False)

# armour plates (DYNAMIC): 4 on the starboard outer wing underside, hidden/shown per shot; 1 being welded in s03 ('plate_w0')
holes_bot = [(Vector(p), Vector(n)) for p, n in r['holes'] if n[2] < -0.5 and p[1] < -9.0 and p[1] > -14.5]
holes_bot.sort(key=lambda h: h[0][1])
picked = []
for p, n in holes_bot:
    if all((p - q).length > 1.25 for q, _ in picked): picked.append((p, n))
picked = picked[:4]
plates = []
def plate(name, p, n, size=(0.9, 0.6), th=0.025):
    t1 = Vector((1, 0, 0)); t1 = (t1 - n * t1.dot(n)).normalized(); t2 = n.cross(t1)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=(size[0], size[1], th), verts=bm.verts)
    for v in bm.verts: v.co.z += th / 2 + 0.004
    o = K.from_bmesh(name, bm, armour, collide=False, bevel=0.004)
    for k, (dx, dy) in enumerate(((0, size[1] / 2), (0, -size[1] / 2), (size[0] / 2, 0), (-size[0] / 2, 0))):   # weld beads on the edges
        L = size[0] if dy else size[1]
        bd = K.cylinder(f'{name}_bead{k}', 0.012, L, loc=(dx, dy, 0.01), rot=(0, 90, 0) if dy else (90, 0, 0), mat=weld, verts=8, bevel=0, collide=False)
        o2 = K.join([o, bd], name); o = o2
    Mloc = Matrix((t1, t2, n)).transposed().to_4x4(); Mloc.translation = p
    o.matrix_world = Mw @ Mloc
    bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)      # identity rest rotation (keys only scale / hide)
    K.make_dynamic(o); o['collide'] = False; return o
for k, (p, n) in enumerate(picked):
    plates.append(plate(f'plate_w{k}', p, n))
# engine armour (DYNAMIC): curved shells on the outboard-facing side of both starboard nacelles (shown in s13)
eng_plates = []
for k, yy in enumerate(B.NAC_Y):
    x0, zc = B.nacelle_front(yy); r0 = (0.72 if yy < 6 else 0.68) + 0.03
    bm = bmesh.new(); A = [math.radians(a) for a in range(-75, 106, 15)]; X = [x0 - 0.45, x0 - 1.55]; vs = []
    for x in X:
        vs.append([bm.verts.new((x, -yy - (r0 + d) * math.sin(a), zc + (r0 + d) * math.cos(a))) for a in A for d in (0,)])
    vso = [[bm.verts.new((x, -yy - (r0 + 0.03) * math.sin(a), zc + (r0 + 0.03) * math.cos(a))) for a in A] for x in X]
    for ring_a, ring_b in ((vs[0], vs[1]), (vso[1], vso[0])):
        for i in range(len(A) - 1):
            bm.faces.new((ring_a[i], ring_a[i + 1], ring_b[i + 1], ring_b[i]))
    for i in (0, len(A) - 1):
        bm.faces.new((vs[0][i], vs[1][i], vso[1][i], vso[0][i]))
    for j in (0, 1):
        for i in range(len(A) - 1):
            bm.faces.new((vs[j][i], vso[j][i], vso[j][i + 1], vs[j][i + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = K.from_bmesh(f'plate_e{k}', bm, armour, collide=False, smooth=True)
    o.matrix_world = Mw; bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    K.make_dynamic(o); eng_plates.append(o)

# ------------------------------------------------------------------ workshop (-X side): welding cart, stands, plates, drums, benches, spare engine
for o in PR.gas_cart(K, 'cart', -10.2, 7.2, 30, M): pass
PR.work_stand(K, 'stand_n', 2.6, -8.6, -90, 1.6, M)            # by the nose
PR.work_stand(K, 'stand_e', 6.0, -2.9, 0, 0.9, M)               # port inboard engine
PR.work_stand(K, 'stand_e2', -5.95, -0.75, 0, 0.75, M)          # starboard inboard engine (s16 welder)
for k, (x, y) in enumerate(((-21.6, 4.0), (-21.6, 0.6), (-21.6, -2.8))):
    K.box(f'bench{k}', (1.1, 3.2, 0.08), loc=(x, y, 0.92), mat=wood, bevel=0.01)
    for (dx, dy) in ((-0.45, -1.45), (0.45, -1.45), (-0.45, 1.45), (0.45, 1.45)):
        K.box(f'bench{k}_l{dx}{dy}', (0.07, 0.07, 0.9), loc=(x + dx, y + dy, 0.45), mat=steel, bevel=0, collide=False)
    K.box(f'bench{k}_shelf', (1.0, 3.1, 0.03), loc=(x, y, 0.25), mat=wood, bevel=0, collide=False)
K.box('vise', (0.25, 0.18, 0.18), loc=(-21.2, 4.4, 1.05), mat=M['steel_dk'], bevel=0.01, collide=False)
K.box('pegboard', (0.04, 9.0, 1.8), loc=(-22.84, 0.6, 2.2), mat=K.mat_pbr('pegboard', color=(0.55, 0.46, 0.34), rough=0.8), bevel=0, collide=False)
for k in range(14):
    K.box(f'tool{k}', (0.05, 0.04 + 0.03 * (k % 3), 0.3 + 0.12 * (k % 4)), loc=(-22.78, -3.4 + k * 0.6, 2.2 + 0.2 * ((k * 7) % 3 - 1)), mat=M['steel_dk'], bevel=0, collide=False)
for k, (x, y) in enumerate(((-17.0, 11.0), (-18.2, -6.5))):
    PR.toolchest(K, f'chest{k}', x, y, 90, M)
for k, (x, y) in enumerate(((-21.8, 13.0), (-21.2, 13.6), (-21.9, 14.3), (-21.0, 12.4), (20.6, -14.6), (21.4, -15.2), (21.5, -14.1))):
    PR.drum(K, f'drum{k}', (x, y, 0), drum_od, drum_band)
# stack of fresh armour plates on a pallet near the cart (story: "heavy steel armour")
K.box('pallet', (1.2, 1.0, 0.14), loc=(-14.6, 8.6, 0.07), mat=K.mat_pbr('pallet', color=(0.48, 0.38, 0.24), rough=0.85), bevel=0.005)
for k in range(7):
    K.box(f'plate_stack{k}', (1.0, 0.7, 0.025), loc=(-14.6 + 0.02 * (k % 2), 8.6 + 0.015 * (k % 3), 0.155 + 0.027 * k), rot=(0, 0, 2 * (k % 3) - 2), mat=armour, bevel=0.003, collide=False)
PR.radial_engine(K, 'spare_eng', (8.6, 11.4, 1.05), M, rot=(0, 0, 200))

# ------------------------------------------------------------------ office corner: partitions with windows, chalkboard, planning table, cabinet
OX0, OX1, OY0, OY1, OH = 12.0, XW - 0.01, 9.6, Y1 - 0.01, 2.7
part = K.mat_pbr('partition', color=(0.62, 0.58, 0.48), rough=0.7)
def partition(nm, a, b, door=None):
    (xa, ya), (xb, yb) = a, b; L = math.hypot(xb - xa, yb - ya); ang = math.degrees(math.atan2(yb - ya, xb - xa))
    segs = [(0, L)] if not door else [(0, door[0]), (door[1], L)]
    for j, (s0, s1) in enumerate(segs):
        cx, cy = xa + (xb - xa) * (s0 + s1) / 2 / L, ya + (yb - ya) * (s0 + s1) / 2 / L
        K.box(f'{nm}_lo{j}', (s1 - s0, 0.1, 1.1), loc=(cx, cy, 0.55), rot=(0, 0, ang), mat=part, bevel=0.005)
        K.box(f'{nm}_hi{j}', (s1 - s0, 0.1, 0.35), loc=(cx, cy, OH - 0.175), rot=(0, 0, ang), mat=part, bevel=0.005)
        K.box(f'{nm}_gl{j}', (s1 - s0, 0.02, OH - 1.45), loc=(cx, cy, 1.1 + (OH - 1.45) / 2), rot=(0, 0, ang), mat=K.mat_glass('office_glass', color=(0.9, 0.92, 0.9), rough=0.08, style='thin'), bevel=0, collide=False)
        n = max(1, int((s1 - s0) / 1.2))
        for i in range(1 if nm == 'part_s' and j == 0 else 0, n + 1):
            ss = s0 + (s1 - s0) * i / n; px, py = xa + (xb - xa) * ss / L, ya + (yb - ya) * ss / L
            K.box(f'{nm}_mul{j}{i}', (0.06, 0.12, OH - 1.47), loc=(px, py, 1.1 + (OH - 1.45) / 2), rot=(0, 0, ang), mat=part, bevel=0, collide=False)
partition('part_w', (OX0, OY0), (OX0, OY1), door=(1.0, 2.2))
partition('part_s', (OX0 + 0.051, OY0), (OX1, OY0))
K.box('board_frame', (3.4, 0.06, 2.2), loc=(17.4, Y1 - 0.06, 1.75), mat=wood, bevel=0.01, collide=False)
K.box('board', (3.2, 0.02, 2.0), loc=(17.4, Y1 - 0.1, 1.75), mat=board, bevel=0, collide=False)
K.box('board_tray', (3.2, 0.1, 0.04), loc=(17.4, Y1 - 0.14, 0.73), mat=wood, bevel=0.005, collide=False)
dg = K.decal('board_diagram', K.mat_image('chalk_diag', os.path.join(TEX, 'chalk_diagram.png'), rough=0.9, alpha='mask'), (3.1, 3.1 * 1000 / 1600), loc=(17.4, Y1 - 0.112, 1.75), rot=(90, 0, 0))
ov = K.decal('board_circles', K.mat_image('chalk_circ', os.path.join(TEX, 'chalk_circles.png'), rough=0.9, alpha='mask'), (3.1, 3.1 * 1000 / 1600), loc=(17.4, Y1 - 0.116, 1.75), rot=(90, 0, 0))
K.make_dynamic(ov); ov['collide'] = False
K.box('table_top', (2.6, 1.4, 0.06), loc=(17.0, 13.4, 0.84), mat=wood, bevel=0.01)
for (dx, dy) in ((-1.2, -0.6), (1.2, -0.6), (-1.2, 0.6), (1.2, 0.6)):
    K.box(f'table_leg{dx}{dy}', (0.08, 0.08, 0.81), loc=(17.0 + dx, 13.4 + dy, 0.405), mat=wood, bevel=0.005, collide=False)
K.decal('table_map', K.mat_image('map_img', os.path.join(TEX, 'map.png'), rough=0.8), (1.8, 1.1), loc=(17.0, 13.4, 0.872), rot=(0, 0, 0))
K.box('cabinet', (0.5, 0.65, 1.35), loc=(22.4, 11.2, 0.675), mat=paint_g, bevel=0.01)
for k in range(4):
    K.box(f'cab_dr{k}', (0.02, 0.5, 0.012), loc=(22.14, 11.2, 0.3 + 0.3 * k), mat=M['steel_lt'], bevel=0, collide=False)
K.cylinder('office_lamp_wire', 0.01, 1.6, loc=(17.0, 13.4, OH + 0.6 + 0.8), mat=steel, verts=6, bevel=0, collide=False)
K.lathe('office_lamp', [(0.35, -0.18), (0.22, -0.06), (0.06, 0.08)], loc=(17.0, 13.4, OH + 0.6), mat=shade, steps=28, collide=False, close_bottom=False, thickness=0.01)
K.cylinder('office_bulb', 0.07, 0.1, loc=(17.0, 13.4, OH + 0.5), mat=bulb, verts=12, bevel=0, collide=False)
for k, (x, y, yaw) in enumerate(((15.4, 14.6, 0), (18.7, 12.2, 180))):
    K.box(f'chair{k}_seat', (0.45, 0.45, 0.05), loc=(x, y, 0.46), rot=(0, 0, yaw), mat=wood, bevel=0.005)
    K.box(f'chair{k}_back', (0.45, 0.04, 0.5), loc=(x - 0.2 * math.sin(math.radians(yaw)), y + 0.2 * math.cos(math.radians(yaw)), 0.75), rot=(0, 0, yaw), mat=wood, bevel=0.005, collide=False)
    for (dx, dy) in ((-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2)):
        K.box(f'chair{k}_l{dx}{dy}', (0.035, 0.035, 0.44), loc=(x + dx, y + dy, 0.22), mat=wood, bevel=0, collide=False)

# ------------------------------------------------------------------ outside: control tower + hut silhouettes (far), windsock pole
far = K.mat_pbr('far_build', color=(0.46, 0.45, 0.42), rough=0.9)
for k, (x, y, w, d, h) in enumerate(((-60, -140, 10, 10, 9), (40, -170, 26, 8, 5), (75, -150, 18, 8, 4.5), (-110, -200, 30, 12, 7))):
    o = K.box(f'far_bld{k}', (w, d, h), loc=(x, y, h / 2), mat=far, bevel=0.05, collide=False); o['no_lightmap'] = True
tree = K.mat_pbr('tree_far', color=(0.13, 0.17, 0.10), rough=0.95)
for k in range(18):
    x = -200 + k * 24; o = K.cylinder(f'treeline{k}', 9 + 3 * (k % 3), 12 + 4 * ((k * 5) % 3), loc=(x, -320 - 15 * (k % 2), 7), mat=tree, verts=14, r2=4, bevel=0, collide=False); o['no_lightmap'] = True

# ------------------------------------------------------------------ lights
K.light('lamp_bay', 'SPOT', loc=(0.0, -6.0, 12.2), target=(0.0, -4.0, 0.0), power=26000, color=(1.0, 0.85, 0.64), radius=1.2, spot_deg=120, blend=0.9, mode='mask')
K.light('lamp_wing', 'SPOT', loc=(-12.0, 6.0, 11.0), target=(-11.5, 3.5, 0.0), power=9000, color=(1.0, 0.85, 0.64), radius=0.8, spot_deg=95, blend=0.9, mode='mask')
K.light('lamp_office', 'SPOT', loc=(17.0, 13.4, 3.1), target=(17.0, 13.6, 0.0), power=1400, color=(1.0, 0.84, 0.62), radius=0.2, spot_deg=130, blend=0.8, mode='mask')
K.light('door_fill', 'AREA', loc=(0, Y0 - 0.6, 5.0), rot=(90, 0, 0), power=22000, color=(0.80, 0.86, 0.95), size=30.0, mode='baked')
WP = Vector(W(picked[0][0])); WN = (Mw.to_3x3() @ picked[0][1]).normalized()
K.light('weld_arc_w', 'POINT', loc=tuple(WP + WN * 0.12), power=60.0, color=(0.72, 0.84, 1.0), radius=0.04, mode='realtime', shadow=False)
EP = Vector(W((B.nacelle_front(B.NAC_Y[0])[0] - 1.0, -B.NAC_Y[0] - 0.95, B.nacelle_front(B.NAC_Y[0])[1] + 0.1)))
K.light('weld_arc_e', 'POINT', loc=tuple(EP), power=60.0, color=(0.72, 0.84, 1.0), radius=0.04, mode='realtime', shadow=False)
# welder's stand under the plate being welded (plate_w0); deck height so a 1.75 m welder reaches it with a torch
STAND = (WP.x - 0.75, WP.y + 0.0); STAND_H = round(max(0.3, WP.z - 2.25), 2)
PR.work_stand(K, 'stand_w', STAND[0], STAND[1], 0, STAND_H, M)

# ------------------------------------------------------------------ probes
K.probe('hangar', (-8.0, -11.0, 2.5), (-XW, Y0, 0.0), (XW, Y1, ZR))
K.probe('apron', (0.0, -34.0, 3.0), (-45, -78, -0.2), (45, Y0, 30))
K.probe('wingwork', (-11.0, 4.0, 1.6), (-XW, Y0, 0.0), (XW, Y1, ZR))
K.probe('office', (16.8, 13.0, 1.6), (OX0, OY0, 0.0), (OX1, OY1, ZR))

# ------------------------------------------------------------------ metadata for make_shots (world coordinates)
meta = dict(bomber_matrix=[list(r_) for r_ in Mw], park=dict(loc=list(loc), rot=list(rot)),
            plates_w=[dict(name=o.name, center=list(o.matrix_world.translation)) for o in plates],
            plate_w_pts=[dict(p=W(p), n=list((Mw.to_3x3() @ n).normalized())) for p, n in picked],
            plates_e=[o.name for o in eng_plates],
            eng_front=[W((B.nacelle_front(yy)[0], sg * yy, B.nacelle_front(yy)[1])) for sg in (1, -1) for yy in B.NAC_Y],
            hubs=[W(h) for h in r['hubs']], weld_w=list(WP), weld_w_n=list(WN), weld_e=list(EP), stand_w=dict(xy=list(STAND), h=STAND_H), holes=[dict(p=W(p), n=list((Mw.to_3x3() @ Vector(n)).normalized())) for p, n in r['holes']])
json.dump(meta, open(os.path.join(HERE, 'bomber_meta.json'), 'w'), indent=1)
K.save(__file__)
