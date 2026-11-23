"""video_008 / plain: the open plain behind enemy lines. Our army's ridge in the south (y < -8, crest ~ y -24, z ~ 4), a grass plain,
and the enemy (Qin-style, black banners) camp to the north: palisade of sharpened logs along y = 40 (x -70..70) with a gate at x = 0
(DYNAMIC leaves gate_L / gate_R, hinged at x = -/+3), two watchtowers, rows of tents (y 46..120), standing enemy formations,
and a supply depot inside (x 12..34, y 48..66: grain sack piles, cauldrons on hearths, carts).
DYNAMIC: gate_L, gate_R, rbanner_1..9 (the nine red banners raised along the ridge in the last shot).
Lightmapped play areas: ridge (x -24..24, y -36..-4), gate (x -16..16, y 32..58), depot (x 10..36, y 46..68); the rest is far scenery.
State: day (late-afternoon sun from the west-south-west, warm; long shadows)."""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import ancient as A
import terrain as T
import bmesh

K.new_scene(world_color=(0.45, 0.53, 0.66), world_strength=0.55)
K.world_state('day', (0.45, 0.53, 0.66), 0.55)
M = A.mats(K)
grass = K.mat_pbr('v8_grass', lib='grass_dry_field_01', tile=3.0)
dirt = K.mat_pbr('v8_mud', lib='mud_riverbank_01', tile=2.0)
R = random.Random(7)


def terrain(name, x0, x1, y0, y1, step, pick, mats_, no_lm=False):
    nx, ny = int(round((x1 - x0) / step)), int(round((y1 - y0) / step)); out = []
    for mi, mt in enumerate(mats_):
        bm = bmesh.new(); vid = {}
        def V(i, j):
            if (i, j) not in vid:
                x, y = x0 + i * step, y0 + j * step; vid[(i, j)] = bm.verts.new((x, y, T.plain_h(x, y)))
            return vid[(i, j)]
        for i in range(nx):
            for j in range(ny):
                if pick(x0 + (i + 0.5) * step, y0 + (j + 0.5) * step) == mi:
                    bm.faces.new((V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1)))
        if len(bm.faces):
            o = K.from_bmesh(f'{name}_{mi}', bm, mt, collide=False, smooth=True); o['no_lightmap'] = no_lm; out.append(o)
    return out


def trodden(x, y):     # dirt paths inside the camp / at the gate, grass elsewhere
    return 0 if (abs(x) < 4.5 + 1.5 * math.sin(y * 0.3) and y > 30) or (y > 44 and 10 < x < 36) else 1


terrain('ridge', -24, 24, -36, -4, 0.5, lambda x, y: 1, [dirt, grass])
terrain('gate', -16, 16, 32, 58, 0.5, trodden, [dirt, grass])
terrain('depot', 16, 36, 46, 68, 0.5, trodden, [dirt, grass])
# far ground (no lightmap): everything around the play areas (rectangles that do not overlap them)
FAR = [(-400, -24, -300, 32), (24, 400, -300, 32), (-24, 24, -300, -36), (-24, 24, -4, 32), (-400, -16, 32, 400), (36, 400, 32, 400), (-16, 16, 58, 400), (16, 36, 68, 400), (16, 36, 32, 46)]
for i, (x0, x1, y0, y1) in enumerate(FAR):
    st = 4.0 if (x1 - x0) * (y1 - y0) > 4000 else 1.0
    terrain(f'far_{i}', x0, x1, y0, y1, st, trodden, [dirt, grass], no_lm=True)
# distant hills and mountains around the plain
hm = K.mat_pbr('v8_hill_far', color=(0.36, 0.38, 0.40), rough=0.95); gm = K.mat_pbr('v8_hill_green', color=(0.27, 0.30, 0.17), rough=0.95)
hs = []
for i in range(12):
    a = math.radians(30 + i * 11); r = 900 + 120 * (i % 3)
    hs.append(K.cylinder(f'mtn_{i}', 260 + 60 * (i % 2), 120 + 50 * (i % 3), loc=(r * math.cos(a), r * math.sin(a), 0), mat=hm, collide=False, verts=24, r2=40, bevel=0))
for i in range(8):
    hs.append(K.cylinder(f'hl_{i}', 140 + 30 * (i % 2), 26 + 10 * (i % 3), loc=(-560 + i * 160, 420 + 40 * (i % 2), 0), mat=gm, collide=False, verts=24, r2=50, bevel=0))
K.join(hs, 'far_mountains')['no_lightmap'] = True

# ---------------- enemy palisade with gate and watchtowers
logm = K.mat_pbr('v8_log', color=(0.34, 0.25, 0.16), rough=0.85)
def palisade(name, x0, x1, y, h=3.6, gap=None):
    bm = bmesh.new(); x = x0
    while x < x1:
        if gap and gap[0] < x < gap[1]:
            x += 0.36; continue
        hh = h + R.uniform(-0.2, 0.25); z0 = T.plain_h(x, y) - 0.3
        g = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=0.17, radius2=0.17, depth=hh)
        for v in g['verts']:
            v.co.x += x; v.co.y += y + R.uniform(-0.03, 0.03); v.co.z += z0 + hh / 2
        tip = bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=0.17, radius2=0.0, depth=0.45)
        for v in tip['verts']:
            v.co.x += x; v.co.y += y; v.co.z += z0 + hh + 0.225
        x += 0.36
    return bm
K.from_bmesh('palisade_near', palisade('pn', -16, 16, 40.0, gap=(-3.05, 3.05)), logm, collide=False, smooth=False)
for side, (a, b) in (('W', (-75, -16)), ('E', (16, 75))):
    o = K.from_bmesh(f'palisade_{side}', palisade(side, a, b, 40.0), logm, collide=False); o['no_lightmap'] = True
K.box('palisade_rail_in', (32, 0.14, 0.18), loc=(0, 40.25, 2.6), mat=logm, collide=False)
for sx in (-1, 1):   # gate posts + lintel
    K.cylinder(f'gatepost_{sx}', 0.26, 5.6, loc=(sx * 3.25, 40.0, 2.6), mat=logm, collide=False, verts=10)
K.box('gate_lintel', (7.6, 0.5, 0.5), loc=(0, 40.0, 5.25), mat=logm, collide=False, bevel=0.03)
def gate_leaf(name, hinge_x, sign):
    parts = []
    for k in range(8):
        x = hinge_x + sign * (0.19 + k * 0.37)
        parts.append(K.cylinder(f'{name}_l{k}', 0.18, 3.9, loc=(x, 40.0, 1.95), mat=logm, collide=False, verts=8))
        parts.append(K.cylinder(f'{name}_t{k}', 0.18, 0.4, loc=(x, 40.0, 4.1), mat=logm, collide=False, verts=8, r2=0.0))
    for z in (0.9, 3.1):
        parts.append(K.box(f'{name}_bar{z}', (2.95, 0.16, 0.22), loc=(hinge_x + sign * 1.47, 39.78, z), mat=logm, collide=False))
    parts.append(K.box(f'{name}_diag', (3.2, 0.12, 0.18), loc=(hinge_x + sign * 1.47, 39.76, 2.0), rot=(0, sign * 36, 0), mat=logm, collide=False))
    ob = K.join(parts, name, origin=(hinge_x, 40.0, 0.0)); ob['collide'] = False; K.make_dynamic(ob); return ob
gate_leaf('gate_L', -3.0, 1); gate_leaf('gate_R', 3.0, -1)
for sx in (-1, 1):   # watchtowers
    x = sx * 9.0; parts = []
    for dx in (-1.1, 1.1):
        for dy in (-1.1, 1.1):
            parts.append(K.cylinder(f'wt{sx}_leg{dx}{dy}', 0.14, 8.0, loc=(x + dx, 41.6 + dy, 4.0), mat=logm, collide=False, verts=8))
    parts.append(K.box(f'wt{sx}_floor', (3.0, 3.0, 0.2), loc=(x, 41.6, 6.2), mat=M['plank'], collide=False))
    for dy in (-1.4, 1.4):
        parts.append(K.box(f'wt{sx}_wallx{dy}', (3.0, 0.12, 1.1), loc=(x, 41.6 + dy, 6.85), mat=M['plank'], collide=False))
    for dx in (-1.4, 1.4):
        parts.append(K.box(f'wt{sx}_wally{dx}', (0.12, 3.0, 1.1), loc=(x + dx, 41.6, 6.85), mat=M['plank'], collide=False))
    parts.append(K.cylinder(f'wt{sx}_roof', 2.4, 1.2, loc=(x, 41.6, 8.6), mat=M['plank_dark'], collide=False, verts=4, r2=0.1))
    K.join(parts, f'tower_{sx}')
    A.banner(K, M, f'tbanner_{sx}', (x + 1.3, 42.9, 6.3), color='black', H=4.0, fw=0.8, fh=1.4, yaw=150)
# black banners along the palisade + inside
for i, x in enumerate((-30, -20, 16, 26, 38)):
    o = A.banner(K, M, f'pbanner_{i}', (x, 41.0, T.plain_h(x, 41)), color='black', H=5.5, fw=1.0, fh=1.8, yaw=165); o['no_lightmap'] = abs(x) > 16

# ---------------- tents (far ones as one no-lightmap object) and enemy formations
tents = []
for r in range(13):
    for c in range(-15, 16):
        x = c * 7.0 + (r % 2) * 3.5 + R.uniform(-0.6, 0.6); y = 48 + r * 8.0 + R.uniform(-0.8, 0.8)
        if (10 < x < 37 and y < 69) or abs(x) < 6:
            continue
        tents.append(A.tent(K, M, f'etent_{r}_{c}', (x, y, T.plain_h(x, y) - 0.05), yaw=R.uniform(-8, 8)))
K.join(tents, 'enemy_tents')['no_lightmap'] = True
fig_m = K.mat_pbr('v8_qin_fig', color=(0.09, 0.09, 0.10), rough=0.7)
def formation(name, x0, y0, cols, rows, dx=1.1, dy=1.3):
    bm = bmesh.new()
    for i in range(cols):
        for j in range(rows):
            x = x0 + i * dx + R.uniform(-0.1, 0.1); y = y0 + j * dy + R.uniform(-0.1, 0.1); z = T.plain_h(x, y)
            for (r1, r2, h, zc) in ((0.2, 0.16, 1.2, 0.6), (0.11, 0.11, 0.28, 1.38)):
                g = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r1, radius2=r2, depth=h)
                for v in g['verts']:
                    v.co.x += x; v.co.y += y; v.co.z += z + zc
            g = bmesh.ops.create_cone(bm, cap_ends=False, segments=3, radius1=0.02, radius2=0.01, depth=2.6)
            for v in g['verts']:
                v.co.x += x + 0.22; v.co.y += y; v.co.z += z + 1.3
    o = K.from_bmesh(name, bm, fig_m, collide=False); o['no_lightmap'] = True; return o
formation('qin_block_0', -48, 30, 22, 6); formation('qin_block_1', 22, 30, 22, 6); formation('qin_block_2', -14, 70, 26, 5); formation('qin_block_3', -60, 95, 30, 5)
for i, (x0, y0) in enumerate(((-62, 12), (-30, 13), (2, 12), (34, 12), (-46, 20.5), (18, 20.5))):   # field army drawn up in front of the camp (hidden in shots looking out of the gate)
    formation(f'qin_field_{i}', x0, y0, 26, 7, dx=1.05, dy=1.2)

# ---------------- supply depot (inside, east of the gate road)
SACK_PILES = [(18.0, 51.0), (21.5, 50.5), (25.0, 51.2), (19.0, 56.0)]
for p, (x, y) in enumerate(SACK_PILES):
    k = 0
    for layer, (nx, ny) in enumerate(((4, 3), (3, 2), (2, 1))):
        for i in range(nx):
            for j in range(ny):
                xx = x + (i - (nx - 1) / 2) * 0.62; yy = y + (j - (ny - 1) / 2) * 0.55
                A.sack(K, M, f'dsack_{p}_{k}', (xx, yy, T.plain_h(x, y) + layer * 0.42), s=0.82, rot_z=R.uniform(-25, 25), seed=100 + p * 20 + k); k += 1
for i, (x, y) in enumerate(((28.0, 55.0), (31.5, 58.5), (27.0, 61.0))):
    A.hearth(K, M, f'dhearth_{i}', (x, y, T.plain_h(x, y)), seed=50 + i)
    A.cauldron(K, M, f'dpot_{i}', (x + 0.1, y, T.plain_h(x, y) + 0.06), scale=1.15)
# grain cart
cart = []
cart.append(K.box('cart_bed', (1.6, 2.8, 0.12), loc=(0, 0, 0.95), mat=M['plank'], collide=False))
for sx in (-0.82, 0.82):
    cart.append(K.box(f'cart_side{sx}', (0.08, 2.8, 0.45), loc=(sx, 0, 1.22), mat=M['plank'], collide=False))
    w = K.cylinder(f'cart_wheel{sx}', 0.62, 0.1, loc=(sx * 1.18, 0.1, 0.62), rot=(0, 90, 0), mat=M['plank_dark'], collide=False, verts=20); cart.append(w)
cart.append(K.cylinder('cart_shaft', 0.05, 3.0, loc=(0, 2.6, 0.75), rot=(78, 0, 0), mat=M['pole'], collide=False, verts=8))
c = K.join(cart, 'grain_cart', origin=(0, 0, 0)); c.location = (23.0, 60.5, T.plain_h(23, 60.5)); c.rotation_euler = (0, 0, math.radians(25))
for k in range(5):
    A.sack(K, M, f'cartsack_{k}', (23.0 + 0.3 * math.cos(k), 60.5 + (k - 2) * 0.5, T.plain_h(23, 60.5) + 1.0), s=0.7, rot_z=20 * k, seed=300 + k)
A.tent(K, M, 'dtent_0', (33.0, 64.0, T.plain_h(33, 64) - 0.05), yaw=90, L=5.0, W=3.4, H=2.6)
A.spear_rack(K, M, 'drack_0', (14.0, 48.0, T.plain_h(14, 48)), yaw=90)

# ---------------- ridge: our side (a few props) + nine DYNAMIC red banners lying ready along the crest
RIDGE_Y = -24.0
for i in range(9):
    x = -12.0 + i * 3.0
    b = A.banner(K, M, f'rbanner_{i + 1}', (x, RIDGE_Y + 0.6 * math.sin(i), T.plain_h(x, RIDGE_Y)), color='red', H=5.0, fw=0.95, fh=1.7, yaw=-20, coll='STATIC')
    K.make_dynamic(b)
for i, (x, y) in enumerate(((-16.0, -28.0), (15.0, -27.0))):
    A.banner(K, M, f'cbanner_{i}', (x, y, T.plain_h(x, y)), color='red', H=5.5, yaw=-30)
for i in range(3):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.9 + 0.4 * i)
    for v in bm.verts:
        v.co.z *= 0.55; v.co.x *= 1.0 + 0.2 * i
    x, y = (-7.0, 9.0, -19.0)[i], (-21.0, -19.5, -30.0)[i]
    K.from_bmesh(f'ridge_rock_{i}', bm, M['stone'], loc=(x, y, T.plain_h(x, y) - 0.2), collide=False, smooth=True)

# ---------------- lights: low warm sun from the west-south-west (behind our army on the ridge, toward the enemy camp)
K.light('sun_day', 'SUN', loc=(0, 0, 60), target=(70, 45, 60 - 20), power=4.4, color=(1.0, 0.78, 0.55), radius=1.0, states=['day'])
K.probe('probe_ridge', (0, -22, 6.0), (-40, -60, -2), (40, 0, 30))
K.probe('probe_gate', (0, 46, 1.8), (-18, 30, -1), (18, 60, 12))
K.probe('probe_depot', (24, 56, 1.8), (10, 44, -1), (38, 70, 12))
K.save(__file__)
