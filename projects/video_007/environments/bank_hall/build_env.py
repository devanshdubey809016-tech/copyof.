"""video_007 / bank_hall: "First City Bank" banking hall, March 1962, ~10:20 am. Grand marble-and-brass hall: the open round vault
door (north wall) with cash shelves and gold inside, brass-grilled teller counter (east), tall arched west windows with low morning
sun, entrance doors (south), and the story object in the middle: the customers' stand-up writing island with the deposit-slip rack,
the chained pen (bead chain to a brass anchor), a logo-pen cup, a loose-pen tray and (later shots) the bolted cast-iron pen base.
Blender Z-up metres: hall x -7..7, y -7..7, ceiling 5.2; island centre (0, -1.0), top z = 1.06; vault opening centre (0, 7, 1.45)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender'))
sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bmesh, bpy
from mathutils import Vector, Matrix
import assets as A
TEX = os.path.join(HERE, '../_shared/tex')

K.new_scene(world_color=(0.70, 0.78, 0.90), world_strength=0.7)
M = A.mats()
terrazzo = K.mat_pbr('terrazzo', lib='stone_terrazzo_01', tile=1.4)
plaster = K.mat_pbr('plaster', color=(0.56, 0.50, 0.40), rough=0.75)   # warm ochre lime wash
walnut = K.mat_pbr('walnut', lib='wood_walnut_01', tile=1.0)
steel_b = K.mat_pbr('vault_steel', lib='steel_brushed_01', tile=0.8)
marble_w = K.mat_pbr('marble_white', color=(0.74, 0.71, 0.66), rough=0.14)
marble_g = K.mat_pbr('marble_green', color=(0.10, 0.17, 0.14), rough=0.12)
marble_dk = K.mat_pbr('marble_dark', color=(0.16, 0.14, 0.13), rough=0.18)
cream = K.mat_pbr('cream_paint', color=(0.84, 0.80, 0.70), rough=0.6)
ceil_m = K.mat_pbr('ceiling', color=(0.62, 0.57, 0.47), rough=0.85)
brass = M['brass']; chrome = M['chrome']
brass_dull = K.mat_pbr('brass_dull', color=(0.70, 0.52, 0.26), rough=0.4, metal=1.0)
steel_pol = K.mat_pbr('steel_polished', color=(0.78, 0.79, 0.80), rough=0.16, metal=1.0)
steel_dk = K.mat_pbr('steel_dark', color=(0.36, 0.37, 0.38), rough=0.35, metal=1.0)
vault_wall = K.mat_pbr('vault_wall', color=(0.30, 0.32, 0.33), rough=0.45, metal=0.3)
cash_g = K.mat_pbr('cash_green', color=(0.38, 0.50, 0.36), rough=0.8)
cash_band = K.mat_pbr('cash_band', color=(0.88, 0.86, 0.78), rough=0.7)
gold = K.mat_pbr('gold_bar', color=(0.95, 0.70, 0.28), rough=0.2, metal=1.0)
canvas = K.mat_pbr('money_bag', color=(0.62, 0.55, 0.42), rough=0.9)
velvet = K.mat_pbr('velvet_red', color=(0.45, 0.04, 0.06), rough=0.8)
pane = K.mat_glass('window_glass', rough=0.01, style='thin')
sky_out = K.mat_emit('sky_outside', color=(0.72, 0.82, 0.96), strength=1.8)
globe = K.mat_emit('globe_glow', color=(1.0, 0.86, 0.64), strength=7.0)
fluor = K.mat_emit('vault_tube', color=(0.86, 0.94, 1.0), strength=9.0)
stone_out = K.mat_pbr('facade_stone', color=(0.58, 0.54, 0.48), rough=0.9)
street = K.mat_pbr('street', color=(0.34, 0.33, 0.32), rough=0.9)
paper = K.mat_pbr('slip_paper', color=(0.88, 0.92, 0.88), rough=0.85)
im = lambda n, f, **k: K.mat_image(n, os.path.join(TEX, f), **k)
NL = []      # names of small detail objects -> no_lightmap

# ------------------------------------------------------------------ shell
K.box('floor', (14.0, 14.0, 0.1), loc=(0, 0, -0.05), mat=terrazzo, collide=False, bevel=0)
for i in range(-6, 7):        # brass divider strips (inlaid 1 mm proud)
    if i: K.box(f'strip_x_{i}', (14.0, 0.012, 0.002), loc=(0, i * 1.0 + 0.0, 0.001), mat=brass_dull, collide=False, bevel=0)
K.box('ceiling', (14.0, 14.0, 0.1), loc=(0, 0, 5.25), mat=ceil_m, collide=False, bevel=0)
for i, x in enumerate((-4.67, -2.33, 0.0, 2.33, 4.67)):
    K.box(f'beam_x_{i}', (0.3, 14.0, 0.36), loc=(x, 0, 5.02), mat=ceil_m, collide=False, bevel=0.01)
for i, y in enumerate((-4.67, -2.33, 2.33, 4.67)):
    for j in range(6):
        x0 = (-7.0, -4.52, -2.18, 0.15, 2.48, 4.82)[j]; x1 = (-4.82, -2.48, -0.15, 2.18, 4.52, 7.0)[j]
        K.box(f'beam_y_{i}_{j}', (x1 - x0, 0.3, 0.3), loc=((x0 + x1) / 2, y, 5.05), mat=ceil_m, collide=False, bevel=0.01)

# north wall: thick vault wall with the round opening
WT = 0.9
nw = K.box('wall_north', (14.0, WT, 5.2), loc=(0, 7.0 + WT / 2, 2.6), mat=plaster, collide=False, bevel=0)
VC = Vector((0, 7.0, 1.45)); VR = 1.22
K.cut(nw, K.cylinder('cut_vault', VR, WT + 0.4, loc=(0, 7.0 + WT / 2, VC.z), rot=(90, 0, 0), verts=64, bevel=0))
# steel lining ring of the opening + stepped frame on the hall face
K.lathe('vault_lining', [(VR - 0.012, 0), (VR - 0.004, 0), (VR - 0.004, WT), (VR - 0.012, WT), (VR - 0.012, 0)], loc=(0, 7.0, VC.z), rot=(-90, 0, 0), mat=steel_dk, steps=64, collide=False, close_bottom=False)
K.lathe('vault_frame', [(VR - 0.012, 0), (VR + 0.34, 0), (VR + 0.34, 0.05), (VR + 0.22, 0.1), (VR - 0.012, 0.1), (VR - 0.012, 0)], loc=(0, 6.995, VC.z), rot=(90, 0, 0), mat=steel_pol, steps=64, collide=False, close_bottom=False)
for k in range(24):   # rivets around the frame
    a = 2 * math.pi * k / 24; r = VR + 0.28
    K.cylinder(f'frame_rivet_{k}', 0.018, 0.02, loc=(r * math.cos(a), 6.94, VC.z + r * math.sin(a)), rot=(90, 0, 0), mat=steel_pol, verts=10, bevel=0.003, collide=False)
# wainscot: dark green marble with a brass cap (all walls of the hall, inset so they never touch the vault frame)
K.box('wains_n_l', (4.46, 0.03, 1.2), loc=(-4.73, 6.985, 0.6), mat=marble_g, collide=False, bevel=0)
K.box('wains_n_r', (4.46, 0.03, 1.2), loc=(4.73, 6.985, 0.6), mat=marble_g, collide=False, bevel=0)
for sx in (-1, 1):
    K.box(f'cap_n_{sx}', (4.46, 0.05, 0.04), loc=(sx * 4.73, 6.975, 1.22), mat=brass_dull, collide=False, bevel=0.004)
K.decal('bank_sign', im('bank_sign', 'bank_sign.png', rough=0.25, metal=0.3), (4.8, 0.75), loc=(0, 6.99, 3.65), rot=(90, 0, 0))
K.box('bank_sign_back', (4.9, 0.03, 0.9), loc=(0, 6.995, 3.65), mat=marble_dk, collide=False, bevel=0.005)

# west wall (x -7): three tall arched windows with low morning sun
ww = K.box('wall_west', (0.4, 14.0, 5.2), loc=(-7.2, 0, 2.6), mat=plaster, collide=False, bevel=0)
WIN_Y = (-4.2, 0.0, 4.2)
for j, y in enumerate(WIN_Y):
    K.cut(ww, K.box(f'cut_w_{j}', (1.0, 1.6, 2.8), loc=(-7.2, y, 2.6), bevel=0))
    K.cut(ww, K.cylinder(f'cut_wa_{j}', 0.8, 1.0, loc=(-7.2, y, 4.0), rot=(0, 90, 0), verts=40, bevel=0))
    K.box(f'win_glass_{j}', (0.01, 1.6, 2.8), loc=(-7.25, y, 2.6), mat=pane, collide=False, bevel=0)
    K.cylinder(f'win_glass_a_{j}', 0.8, 0.01, loc=(-7.257, y, 4.0), rot=(0, 90, 0), mat=pane, verts=40, bevel=0, collide=False)
    for dy in (-0.4, 0.4):
        K.box(f'win_mull_{j}_{dy}', (0.05, 0.05, 3.5), loc=(-7.24, y + dy, 2.95), mat=brass_dull, collide=False, bevel=0.004)
    for dz in (1.9, 2.8, 3.7):
        K.box(f'win_bar_{j}_{dz}', (0.045, 1.6, 0.045), loc=(-7.24, y, dz), mat=brass_dull, collide=False, bevel=0.004)
    K.box(f'win_sill_{j}', (0.32, 1.8, 0.06), loc=(-6.86, y, 1.18), mat=marble_w, collide=False, bevel=0.006)
K.box('wains_w', (0.03, 14.0, 1.12), loc=(-6.985, 0, 0.56), mat=marble_g, collide=False, bevel=0)
K.box('cap_w', (0.05, 14.0, 0.04), loc=(-6.975, 0, 1.14), mat=brass_dull, collide=False, bevel=0.004)
# waiting benches under the windows' piers
for j, y in enumerate((-2.1, 2.1)):
    K.box(f'bench_seat_{j}', (0.5, 1.8, 0.06), loc=(-6.6, y, 0.46), mat=walnut, bevel=0.01)
    K.box(f'bench_back_{j}', (0.06, 1.8, 0.5), loc=(-6.88, y, 0.8), rot=(0, -8, 0), mat=walnut, bevel=0.01)
    for sy in (-1, 1):
        K.box(f'bench_leg_{j}_{sy}', (0.45, 0.06, 0.43), loc=(-6.6, y + sy * 0.8, 0.215), mat=walnut, bevel=0.005)

# east wall (x +7) and south wall with the entrance
K.box('wall_east', (0.4, 14.0, 5.2), loc=(7.2, 0, 2.6), mat=plaster, collide=False, bevel=0)
sw = K.box('wall_south', (14.8, 0.4, 5.2), loc=(0, -7.2, 2.6), mat=plaster, collide=False, bevel=0)
K.cut(sw, K.box('cut_door', (2.6, 1.0, 3.2), loc=(0, -7.2, 1.6), bevel=0))
K.box('wains_s_l', (5.52, 0.03, 1.12), loc=(-4.19, -6.985, 0.56), mat=marble_g, collide=False, bevel=0)
K.box('wains_s_r', (5.52, 0.03, 1.12), loc=(4.19, -6.985, 0.56), mat=marble_g, collide=False, bevel=0)
for sx in (-1, 1):
    K.box(f'door_jamb_{sx}', (0.14, 0.44, 3.21), loc=(sx * 1.36, -7.2, 1.595), mat=brass_dull, collide=False, bevel=0.006)
K.box('door_head', (2.88, 0.44, 0.14), loc=(0, -7.2, 3.26), mat=brass_dull, collide=False, bevel=0.006)
for sx in (-1, 1):   # two glass door leaves, slightly ajar
    x = sx * 0.64
    K.box(f'door_leaf_{sx}', (1.12, 0.04, 2.84), loc=(x, -7.05, 1.47), mat=pane, collide=False, bevel=0)
    K.box(f'door_stile_o_{sx}', (0.08, 0.06, 2.9), loc=(x + sx * 0.56, -7.05, 1.47), mat=brass, collide=False, bevel=0.004)
    K.box(f'door_stile_i_{sx}', (0.08, 0.06, 2.9), loc=(x - sx * 0.56, -7.05, 1.47), mat=brass, collide=False, bevel=0.004)
    K.box(f'door_rail_t_{sx}', (1.04, 0.06, 0.1), loc=(x, -7.05, 2.87), mat=brass, collide=False, bevel=0.004)
    K.box(f'door_rail_b_{sx}', (1.04, 0.06, 0.25), loc=(x, -7.05, 0.145), mat=brass, collide=False, bevel=0.004)
    K.cylinder(f'door_push_{sx}', 0.016, 0.9, loc=(x - sx * 0.42, -6.99, 1.15), mat=brass, verts=12, bevel=0.002, collide=False)
    K.decal(f'door_gold_{sx}', im('door_gold', 'door_gold.png', rough=0.3, metal=0.6, alpha='mask'), (0.72, 0.24), loc=(x, -7.027, 1.9), rot=(90, 0, 180))
# outside: street, facades opposite, sky card (far scenery: no lightmap)
for n, sz, loc, m in (('street_out', (40, 20, 0.2), (0, -18, -0.12), street), ('facade_opp', (40, 1, 14), (0, -24, 6), stone_out),
                      ('sky_s', (60, 0.1, 30), (0, -40, 10), sky_out), ('sky_w', (0.1, 60, 30), (-40, 0, 10), sky_out),
                      ('facade_w', (1, 40, 12), (-22, 0, 4), stone_out), ('street_w', (20, 40, 0.2), (-17, 0, -0.13), street)):
    K.box(n, sz, loc=loc, mat=m, collide=False, bevel=0)['no_lightmap'] = True
for k in range(6):   # windows on the facade opposite the entrance
    K.box(f'facade_win_{k}', (1.2, 0.05, 2.0), loc=(-7.5 + k * 3.0, -23.48, 5.0), mat=K.mat_pbr('facade_glass', color=(0.12, 0.14, 0.18), rough=0.1), collide=False, bevel=0)['no_lightmap'] = True

# ------------------------------------------------------------------ marble columns
for k, (x, y) in enumerate(((-4.6, -3.4), (4.0, -3.4), (-4.6, 2.6), (4.0, 2.6))):
    K.box(f'col_plinth_{k}', (0.9, 0.9, 0.3), loc=(x, y, 0.15), mat=marble_dk, bevel=0.01)
    K.lathe(f'col_shaft_{k}', [(0, 0), (0.38, 0), (0.38, 0.06), (0.33, 0.14), (0.32, 4.2), (0.36, 4.3), (0.45, 4.42), (0.45, 4.5), (0, 4.5)],
            loc=(x, y, 0.3), mat=marble_w, steps=40)
    K.box(f'col_abacus_{k}', (1.0, 1.0, 0.12), loc=(x, y, 4.86), mat=marble_w, collide=False, bevel=0.01)

# ------------------------------------------------------------------ vault: door (open), interior with cash, gold and money bags
VZ = VC.z; T = 0.56
# interior room behind the opening
K.box('vault_floor', (4.8, 3.2, 0.1), loc=(0, 9.5, 0.18), mat=steel_dk, collide=False, bevel=0)
K.box('vault_ceil', (4.8, 3.2, 0.1), loc=(0, 9.5, 3.05), mat=vault_wall, collide=False, bevel=0)
K.box('vault_back', (4.8, 0.1, 3.0), loc=(0, 11.15, 1.6), mat=vault_wall, collide=False, bevel=0)
for sx in (-1, 1):
    K.box(f'vault_side_{sx}', (0.1, 3.2, 3.0), loc=(sx * 2.45, 9.5, 1.6), mat=vault_wall, collide=False, bevel=0)
for k in range(4):   # wall panel seams + rivet strips
    K.box(f'vault_seam_{k}', (0.03, 0.01, 2.8), loc=(-1.8 + k * 1.2, 11.095, 1.6), mat=steel_dk, collide=False, bevel=0)
for sx in (-1, 1):   # steel shelving with cash bricks on both side walls
    xs = sx * 2.1
    for r in range(4):
        z = 0.55 + r * 0.6
        K.box(f'vshelf_{sx}_{r}', (0.55, 2.8, 0.03), loc=(xs, 9.55, z), mat=steel_pol, collide=False, bevel=0.003)
        for c in range(13):
            for st in range(2 if r < 3 else 1):
                y = 8.35 + c * 0.2; bz = z + 0.015 + 0.04 + st * 0.08
                K.box(f'cash_{sx}_{r}_{c}_{st}', (0.17, 0.155, 0.075), loc=(xs + sx * 0.1, y, bz), mat=cash_g, collide=False, bevel=0.004)
                K.box(f'cashb_{sx}_{r}_{c}_{st}', (0.172, 0.04, 0.077), loc=(xs + sx * 0.1, y, bz), mat=cash_band, collide=False, bevel=0.002)
    for p in range(2):
        K.box(f'vpost_{sx}_{p}', (0.04, 0.04, 2.6), loc=(xs - sx * 0.25, 8.15 + p * 2.8, 1.45), mat=steel_pol, collide=False, bevel=0.003)
for r in range(3):    # back wall: cash shelves seen straight through the round opening
    z = 1.05 + r * 0.55
    K.box(f'vbshelf_{r}', (3.4, 0.4, 0.03), loc=(0, 10.9, z), mat=steel_pol, collide=False, bevel=0.003)
    for c in range(16):
        for st in range(3):
            K.box(f'cashk_{r}_{c}_{st}', (0.155, 0.17, 0.075), loc=(-1.5 + c * 0.2, 10.9, z + 0.055 + st * 0.08), mat=cash_g, collide=False, bevel=0.004)
            K.box(f'cashkb_{r}_{c}_{st}', (0.04, 0.172, 0.077), loc=(-1.5 + c * 0.2, 10.9, z + 0.055 + st * 0.08), mat=cash_band, collide=False, bevel=0.002)
# gold bars on a cart at the back + money bags
K.box('cart_top', (1.4, 0.7, 0.05), loc=(0, 10.0, 0.75), mat=steel_pol, collide=False, bevel=0.006)
for sx in (-1, 1):
    for sy in (-1, 1):
        K.cylinder(f'cart_leg_{sx}_{sy}', 0.02, 0.52, loc=(sx * 0.65, 10.0 + sy * 0.3, 0.49), mat=steel_pol, verts=10, bevel=0, collide=False)
bm = bmesh.new()
for lvl in range(4):
    nx = 6 - lvl
    for i in range(nx):
        for j in range(2):
            x = (i - (nx - 1) / 2) * 0.19; y = 9.9 + j * 0.2; z = 0.775 + lvl * 0.06
            v = [bm.verts.new((x + a * 0.085, y + b * 0.042, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            u = [bm.verts.new((x + a * 0.07, y + b * 0.03, z + 0.055)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            bm.faces.new(v[::-1]); bm.faces.new(u)
            for q in range(4):
                bm.faces.new((v[q], v[(q + 1) % 4], u[(q + 1) % 4], u[q]))
K.from_bmesh('gold_stack', bm, gold, collide=False)
for k, (x, y) in enumerate(((-1.1, 10.6), (-0.95, 10.25), (1.05, 10.55), (1.2, 10.2), (0.9, 10.85))):
    K.lathe(f'money_bag_{k}', [(0, 0), (0.17, 0.02), (0.21, 0.15), (0.17, 0.32), (0.07, 0.4), (0.05, 0.46), (0.08, 0.5), (0, 0.52)], loc=(x, y, 0.23), mat=canvas, steps=20)
    K.cylinder(f'bag_tie_{k}', 0.055, 0.025, loc=(x, y, 0.69), mat=K.mat_pbr('rope', color=(0.4, 0.3, 0.18), rough=0.9), verts=12, bevel=0, collide=False)
for k in range(3):    # ceiling tube fixtures
    K.box(f'vault_tube_{k}', (0.06, 1.2, 0.04), loc=(-1.2 + k * 1.2, 9.5, 2.97), mat=fluor, collide=False, bevel=0)
    K.box(f'vault_tube_box_{k}', (0.16, 1.3, 0.05), loc=(-1.2 + k * 1.2, 9.5, 2.985), mat=steel_dk, collide=False, bevel=0.003)
# day gate: open barred gate folded against the left jamb inside
for k in range(9):
    K.cylinder(f'gate_bar_{k}', 0.012, 2.2, loc=(-2.25 + 0.01 * k, 8.05 + k * 0.11, 1.32), mat=brass_dull, verts=8, bevel=0, collide=False)
for z in (0.3, 1.3, 2.35):
    K.box(f'gate_rail_{z}', (0.03, 0.95, 0.03), loc=(-2.21, 8.49, z + (0.06 if z > 2 else 0)), mat=brass_dull, collide=False, bevel=0.003)

# the round door, built closed (front face toward -Y) then swung open ~100 deg about the hinge on its right (+X) side
HX, HY = VR + 0.24, 7.0 - 0.42      # hinge stands out from the wall so the door can swing nearly flat
dparts = []
yF = 7.0 - T     # front face plane (closed)
dparts.append(K.cylinder('vd_plug', VR - 0.02, T, loc=(0, 7.0 - T / 2 + 0.06, VZ), rot=(90, 0, 0), mat=steel_pol, verts=72, bevel=0.01, collide=False))
dparts.append(K.cylinder('vd_flange', VR + 0.16, 0.16, loc=(0, yF + 0.08, VZ), rot=(90, 0, 0), mat=steel_pol, verts=72, bevel=0.012, collide=False))
for k, (r0, r1) in enumerate(((0.95, 1.0), (0.6, 0.66))):   # concentric engraved rings on the front
    dparts.append(K.lathe(f'vd_ring_{k}', [(r0, 0), (r1, 0), (r1, 0.012), (r0, 0.012), (r0, 0)], loc=(0, yF, VZ), rot=(90, 0, 0), mat=steel_dk, steps=64, collide=False, close_bottom=False))
dparts.append(K.cylinder('vd_hub', 0.12, 0.08, loc=(0, yF - 0.04, VZ), rot=(90, 0, 0), mat=chrome, verts=32, bevel=0.01, collide=False))
for k in range(4):       # spoked handwheel
    a = math.radians(45 + k * 90)
    dparts.append(K.cylinder(f'vd_spoke_{k}', 0.025, 0.42, loc=(0.21 * math.cos(a), yF - 0.09, VZ + 0.21 * math.sin(a)), rot=(0, 90 - math.degrees(a), 0), mat=chrome, verts=12, bevel=0, collide=False))
    dparts.append(K.lathe(f'vd_knob_{k}', [(0, 0), (0.035, 0.0), (0.045, 0.05), (0, 0.07)], loc=(0.44 * math.cos(a), yF - 0.09, VZ + 0.44 * math.sin(a)), rot=(0, 90 - math.degrees(a), 0), mat=chrome, steps=16, collide=False))
dparts.append(K.cylinder('vd_dial', 0.09, 0.05, loc=(0, yF - 0.03, VZ + 0.72), rot=(90, 0, 0), mat=brass, verts=32, bevel=0.006, collide=False))
dparts.append(K.decal('vd_plate', im('vault_plate', 'vault_plate.png', rough=0.3, metal=0.5), (0.54, 0.18), loc=(0, yF - 0.002, VZ - 0.62), rot=(90, 0, 0)))
# inner face (vault side, +Y when closed): bolt-work cover with a glass window, gear, bolt bars and the locking bolts
yB = 7.0 + 0.06
dparts.append(K.cylinder('vd_cover', 0.9, 0.06, loc=(0, yB + 0.03, VZ), rot=(90, 0, 0), mat=steel_b, verts=64, bevel=0.006, collide=False))
dparts.append(K.cylinder('vd_gear', 0.32, 0.05, loc=(0, yB + 0.085, VZ), rot=(90, 0, 0), mat=brass, verts=48, bevel=0.004, collide=False))
for k in range(28):
    a = 2 * math.pi * k / 28
    dparts.append(K.box(f'vd_tooth_{k}', (0.05, 0.05, 0.04), loc=(0.34 * math.cos(a), yB + 0.085, VZ + 0.34 * math.sin(a)), rot=(0, -math.degrees(a), 0), mat=brass, bevel=0.003, collide=False))
for k in range(4):
    a = k * math.pi / 2
    dparts.append(K.box(f'vd_bar_{k}', (0.62, 0.05, 0.08), loc=(0.62 * math.cos(a), yB + 0.08, VZ + 0.62 * math.sin(a)), rot=(0, -math.degrees(a), 0), mat=steel_pol, bevel=0.006, collide=False))
for k in range(20):      # locking bolts radiating out of the plug edge
    a = 2 * math.pi * (k + 0.5) / 20
    dparts.append(K.cylinder(f'vd_bolt_{k}', 0.055, 0.22, loc=((VR + 0.05) * math.cos(a), 7.0 - 0.22, VZ + (VR + 0.05) * math.sin(a)), rot=(0, 90 - math.degrees(a), 0), mat=chrome, verts=20, bevel=0.008, collide=False))
for k in range(12):      # bolt heads on the cover
    a = 2 * math.pi * k / 12
    dparts.append(K.cylinder(f'vd_cbolt_{k}', 0.025, 0.03, loc=(0.82 * math.cos(a), yB + 0.07, VZ + 0.82 * math.sin(a)), rot=(90, 0, 0), mat=chrome, verts=6, bevel=0.002, collide=False))
# hinge arm
dparts.append(K.box('vd_arm', (0.34, 0.22, 0.5), loc=(VR + 0.1, yF + 0.1, VZ), mat=steel_pol, bevel=0.02, collide=False))
door = K.join(dparts, 'vault_door', origin=(HX, HY, VZ))
door.rotation_euler = (0, 0, math.radians(150))     # bolt-work face toward the hall
door['collide'] = True
K.cylinder('vd_hinge_post', 0.13, 2.6, loc=(HX, HY, VZ), mat=steel_pol, verts=32, bevel=0.01, collide=False)
for dz in (-1.05, 1.05):
    K.box(f'vd_hinge_bracket_{dz}', (0.36, 0.56, 0.22), loc=(HX + 0.05, 6.72, VZ + dz), mat=steel_pol, collide=False, bevel=0.015)

# ------------------------------------------------------------------ east: teller counter with brass grille
CX0, CX1 = 4.6, 5.4; CY0, CY1 = -5.0, 4.0; CH_ = 1.1
K.box('counter_body', (CX1 - CX0, CY1 - CY0, CH_ - 0.05), loc=((CX0 + CX1) / 2, (CY0 + CY1) / 2, (CH_ - 0.05) / 2), mat=marble_g, bevel=0.004)
K.box('counter_top', (CX1 - CX0 + 0.1, CY1 - CY0 + 0.1, 0.05), loc=((CX0 + CX1) / 2, (CY0 + CY1) / 2, CH_ - 0.025), mat=marble_w, bevel=0.008)
K.box('counter_kick', (0.02, CY1 - CY0, 0.14), loc=(CX0 - 0.011, (CY0 + CY1) / 2, 0.07), mat=marble_dk, collide=False, bevel=0)
for k in range(10):
    K.box(f'counter_panel_{k}', (0.012, 0.76, 0.7), loc=(CX0 - 0.007, CY0 + 0.45 + k * 0.9, 0.58), mat=marble_w, collide=False, bevel=0.004)
GX = (CX0 + CX1) / 2 + 0.1
K.box('grille_base', (0.12, CY1 - CY0, 0.12), loc=(GX, (CY0 + CY1) / 2, CH_ + 0.06), mat=brass_dull, bevel=0.004, collide=False)
K.box('grille_head', (0.12, CY1 - CY0, 0.18), loc=(GX, (CY0 + CY1) / 2, 2.45), mat=brass_dull, bevel=0.004, collide=False)
WIN_C = [-3.6, -1.4, 0.8, 3.0]
y = CY0 + 0.03
k = 0
while y < CY1 - 0.02:
    if not any(abs(y - c) < 0.42 for c in WIN_C):
        K.cylinder(f'grille_bar_{k}', 0.011, 1.18, loc=(GX, y, CH_ + 0.12 + 0.59), mat=brass, verts=8, bevel=0, collide=False)
    k += 1; y += 0.09
for i, c in enumerate(WIN_C):
    for sy in (-1, 1):
        K.box(f'tw_post_{i}_{sy}', (0.1, 0.07, 1.18), loc=(GX, c + sy * 0.45, CH_ + 0.71), mat=brass, collide=False, bevel=0.005)
    K.box(f'tw_lintel_{i}', (0.1, 0.83, 0.07), loc=(GX, c, 1.92), mat=brass, collide=False, bevel=0.004)
    for j in range(9):
        K.cylinder(f'tw_bar_{i}_{j}', 0.008, 0.38, loc=(GX, c - 0.36 + j * 0.09, 2.15), mat=brass, verts=8, bevel=0, collide=False)
    K.box(f'tw_shelf_{i}', (0.34, 0.8, 0.025), loc=(GX - 0.13, c, CH_ + 0.012), mat=marble_w, collide=False, bevel=0.004)
    K.decal(f'tw_num_{i}', im(f'teller_{i + 1}', f'teller_{i + 1}.png', rough=0.35), (0.28, 0.15), loc=(GX - 0.062, c, 2.47), rot=(90, 0, -90))
# working desks behind the counter (teller side)
K.box('teller_ledge', (0.5, CY1 - CY0, 0.04), loc=(CX1 + 0.25, (CY0 + CY1) / 2, 0.92), mat=walnut, collide=False, bevel=0.004)
K.decal('wall_clock', im('clock', 'clock.png', rough=0.3), (0.9, 0.9), loc=(6.985, -0.5, 3.4), rot=(90, 0, -90))
K.cylinder('wall_clock_case', 0.5, 0.06, loc=(6.99, -0.5, 3.4), rot=(0, 90, 0), mat=walnut, verts=48, bevel=0.01, collide=False)
K.box('wains_e', (0.03, 14.0, 1.12), loc=(6.985, 0, 0.56), mat=marble_g, collide=False, bevel=0)

# velvet-rope queue line toward the tellers
POSTS = [(3.4, -4.4), (3.4, -3.0), (3.4, -1.6), (3.4, -0.2)]
for k, (x, y) in enumerate(POSTS):
    K.lathe(f'stanchion_{k}', [(0, 0), (0.14, 0), (0.14, 0.02), (0.03, 0.05), (0.025, 0.9), (0.045, 0.93), (0.04, 0.98), (0, 1.0)], loc=(x, y, 0), mat=brass, steps=24)
for k in range(3):
    (x0, y0), (x1, y1) = POSTS[k], POSTS[k + 1]
    pts = [(x0, y0 + 0.05 + (y1 - y0 - 0.1) * i / 10, 0.88 - 0.22 * math.sin(math.pi * i / 10)) for i in range(11)]
    for i in range(10):
        a, b = Vector(pts[i]), Vector(pts[i + 1]); d = b - a
        ob = K.cylinder(f'rope_{k}_{i}', 0.018, d.length + 0.01, loc=(a + b) / 2, mat=velvet, verts=10, bevel=0, collide=False)
        ob.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()

# globe pendants
for k, (x, y) in enumerate(((-2.6, -3.6), (2.0, -3.6), (-2.6, 2.4), (2.0, 2.4), (-0.3, -0.6))):
    K.cylinder(f'pend_rod_{k}', 0.01, 1.3, loc=(x, y, 4.45), mat=brass_dull, verts=8, bevel=0, collide=False)
    K.lathe(f'pend_cap_{k}', [(0, 0), (0.1, 0), (0.06, 0.06), (0, 0.07)], loc=(x, y, 3.72), mat=brass_dull, steps=24, collide=False)
    K.lathe(f'pend_globe_{k}', [(0, 0), (0.12, 0.04), (0.21, 0.22), (0.16, 0.4), (0.07, 0.44), (0, 0.44)], loc=(x, y, 3.3), mat=globe, steps=32, collide=False)
    K.light(f'pend_light_{k}', 'POINT', loc=(x, y, 3.52), power=160, color=(1.0, 0.84, 0.62), radius=0.2, mode='baked')

# ------------------------------------------------------------------ the writing island (story object)
IX, IY, TOP = 0.0, -1.0, 1.06
K.box('island_base', (1.6, 0.6, TOP - 0.16), loc=(IX, IY, (TOP - 0.16) / 2 + 0.1), mat=walnut, bevel=0.008)
K.box('island_plinth', (1.66, 0.66, 0.1), loc=(IX, IY, 0.05), mat=marble_dk, bevel=0.005)
for sy in (-1, 1):
    for k in range(4):
        K.box(f'island_panel_{sy}_{k}', (0.34, 0.012, 0.6), loc=(IX - 0.6 + k * 0.4, IY + sy * 0.306, 0.55), mat=walnut, collide=False, bevel=0.004)
K.box('island_apron', (1.84, 0.84, 0.06), loc=(IX, IY, TOP - 0.07), mat=walnut, bevel=0.006)
K.box('island_top', (1.9, 0.9, 0.04), loc=(IX, IY, TOP - 0.02), mat=marble_w, bevel=0.004)
for sy in (-1, 1):
    K.box(f'island_edge_{sy}', (1.9, 0.012, 0.012), loc=(IX, IY + sy * 0.457, TOP - 0.03), mat=brass, collide=False, bevel=0.002)
# slip holder: low walnut trough along the SOUTH edge (customers write on the north side; cameras from the south see over it)
RY = IY - 0.37
K.box('rack_body', (1.3, 0.12, 0.07), loc=(IX, RY, TOP + 0.035), mat=walnut, bevel=0.005)
for i, (lab, x) in enumerate((('lab_dep', -0.42), ('lab_chk', 0.0), ('lab_wd', 0.42))):
    K.decal(f'rack_label_{i}', im(lab, f'{lab}.png', rough=0.3, metal=0.5), (0.2, 0.04), loc=(IX + x, RY + 0.0605, TOP + 0.035), rot=(90, 0, 180))
    for j in range(2):
        K.box(f'rack_slips_{i}_{j}', (0.1, 0.002, 0.075), loc=(IX + x - 0.07 + j * 0.14, RY + 0.012, TOP + 0.09), rot=(-14, 0, 0), mat=paper, collide=False, bevel=0)
# the deposit ticket in front of the north writing place (text upright for a customer standing north, facing -Y)
SLIP = (IX + 0.02, IY + 0.27)
K.decal('slip', im('deposit', 'deposit.png', rough=0.8), (0.215, 0.10), loc=(SLIP[0], SLIP[1], TOP + 0.0006), rot=(0, 0, 180))
for k in range(5):
    K.box(f'slip_stack_{k}', (0.215, 0.1, 0.0008), loc=(IX - 0.38, IY + 0.33, TOP + 0.0004 + k * 0.0009), rot=(0, 0, 176 + k * 2), mat=paper, collide=False, bevel=0)
# signature words, revealed live (DYNAMIC)
SIG_PX = 0.215 / 1200; x_px = 250
for i in range(3):
    fn = os.path.join(TEX, f'sig_{i}.png'); img = bpy.data.images.load(fn); wpx, hpx = img.size
    u = (x_px + wpx / 2) / 1200; v = (232 + hpx / 2) / 560        # texture coords on the NAME line
    cx = SLIP[0] - (u - 0.5) * 0.215; cy = SLIP[1] - (0.5 - v) * 0.10 * -1 * -1 + 0.0
    cy = SLIP[1] + (v - 0.5) * 0.10
    K.make_dynamic(K.decal(f'sig_{i}', K.mat_image(f'sig_mat_{i}', fn, rough=0.8, alpha='mask'), (wpx * SIG_PX, hpx * SIG_PX), loc=(cx, cy, TOP + 0.0009), rot=(0, 0, 180)))
    x_px += wpx - 2
# chained pen: brass anchor, 20 bead-chain segments, the pen (all DYNAMIC: keyed per shot)
ANC = Vector((IX + 0.42, IY + 0.24, TOP))
anc = [K.cylinder('anchor_base', 0.024, 0.006, loc=ANC + Vector((0, 0, 0.003)), mat=brass, verts=32, bevel=0.002, collide=False),
       K.lathe('anchor_dome', [(0, 0), (0.019, 0), (0.016, 0.01), (0.007, 0.016), (0, 0.017)], loc=ANC + Vector((0, 0, 0.006)), mat=brass, steps=24, collide=False),
       K.lathe('anchor_eye', [(0.0035, 0), (0.0045, 0), (0.0045, 0.003), (0.0035, 0.003), (0.0035, 0)], loc=ANC + Vector((0, 0.0015, 0.0215)), rot=(90, 0, 0), mat=brass, steps=16, collide=False, close_bottom=False)]
for k in range(3):
    a = 2 * math.pi * k / 3 + 0.5
    anc.append(K.cylinder(f'anchor_screw_{k}', 0.003, 0.002, loc=ANC + Vector((0.017 * math.cos(a), 0.017 * math.sin(a), 0.0065)), mat=chrome, verts=10, bevel=0, collide=False))
anchor = K.join(anc, 'anchor', origin=ANC); anchor['no_lightmap'] = True; K.make_dynamic(anchor)
for k in range(A.N_SEG):
    s = A.chain_seg(f'chain_{k:02d}', M); s.location = ANC + Vector((0.0, 0, 0.026)) + Vector((-k * A.SEG_L * 0.7, -k * 0.012, 0)); K.make_dynamic(s)
cp = A.pen('chained_pen', M, barrel='cream', chained=True)
A.place(cp, ANC + Vector((-0.35, -0.12, 0.007)), (-0.4, 0.6, 0)); K.make_dynamic(cp)
# logo pens in a brass cup (north-west writing place)
CUP = Vector((IX - 0.55, IY + 0.25, TOP))
K.lathe('pen_cup', [(0, 0), (0.036, 0), (0.038, 0.004), (0.034, 0.09), (0.037, 0.095), (0.032, 0.095), (0.03, 0.006), (0, 0.006)], loc=CUP, mat=brass, steps=32, collide=False)
LOGO_POSE = []
for k in range(8):
    a = 2 * math.pi * k / 8 + 0.3; r = 0.018 if k < 6 else 0.006
    base = CUP + Vector((r * math.cos(a), r * math.sin(a), 0.008)); lean = Vector((math.cos(a) * 0.22, math.sin(a) * 0.22, 1.0))
    p = A.pen(f'logo_pen_{k}', M, barrel='navy', logo=True)
    # tip down in the cup, tail up: local +X (tail->tip) points down; turn so the printed band faces the hall front (-Y)
    d = -lean.normalized(); A.place(p, base - d * A.PEN_L, d, up=(1, 0, 0)); K.make_dynamic(p)
# loose pen on a brass tray (the free pen of the 1960s problem shots)
TRAY = Vector((IX - 0.22, IY + 0.33, TOP))
K.box('pen_tray', (0.2, 0.06, 0.006), loc=TRAY + Vector((0, 0, 0.003)), mat=brass, collide=False, bevel=0.002)
fp = A.pen('free_pen', M, barrel='navy', logo=True); A.place(fp, TRAY + Vector((-0.07, 0.0, 0.0125)), (1, 0, 0), up=(0, 0, 1)); K.make_dynamic(fp)
# heavy cast-iron base with its two-part pen (DYNAMIC, keyed visible only in the bolting / unscrewing shots)
BASE = (IX + 0.16, IY + 0.27, TOP)
hb, tip, dirn = A.heavy_base('heavy_base', M, BASE, lean_deg=32, face_y=1); K.make_dynamic(hb)
lo, ba = A.split_pen('base_pen', M, tip, dirn); K.make_dynamic(lo); K.make_dynamic(ba)
# 2-ft radius ring (graphic overlay on the desk around the anchor; DYNAMIC, hidden except its shot)
K.make_dynamic(K.decal('radius_ring', K.mat_image('radius_ring', os.path.join(TEX, 'radius_ring.png'), rough=0.6, emissive=1.6, alpha=True), (1.30, 1.30), loc=(ANC.x, ANC.y, TOP + 0.0012), rot=(0, 0, 0)))
# ------------------------------------------------------------------ lights
K.light('sun', 'SUN', loc=(0, 0, 0), target=(0.78, 0.22, -0.58), power=5.0, color=(1.0, 0.86, 0.66), radius=0.7, mode='mask')
K.light('island_key', 'SPOT', loc=(-1.8, -3.0, 4.6), target=(0.0, -0.8, 1.0), power=900, color=(1.0, 0.9, 0.76), radius=0.35, spot_deg=70, blend=0.8, mode='mask')
K.light('vault_key', 'SPOT', loc=(-0.6, 5.0, 3.6), target=(0.4, 8.6, 0.8), power=700, color=(0.9, 0.95, 1.0), radius=0.3, spot_deg=80, blend=0.7, mode='mask')
K.light('vault_fill', 'AREA', loc=(0, 9.5, 2.85), rot=(0, 0, 0), power=520, color=(0.86, 0.93, 1.0), size=2.5, mode='baked')
K.light('window_fill', 'AREA', loc=(-6.6, 0, 2.8), rot=(0, -90, 0), power=600, color=(0.82, 0.88, 1.0), size=6.0, mode='baked')
K.light('door_fill', 'AREA', loc=(0, -6.7, 2.2), rot=(-90, 0, 0), power=260, color=(0.85, 0.9, 1.0), size=2.4, mode='baked')
K.light('teller_fill', 'AREA', loc=(6.2, -0.5, 3.6), rot=(0, 0, 0), power=380, color=(1.0, 0.88, 0.7), size=3.0, mode='baked')
K.probe('hall', loc=(0, -1.5, 1.7), box_min=(-7.0, -7.0, 0), box_max=(7.0, 7.0, 5.2))
K.probe('island', loc=(IX, IY + 0.3, TOP + 0.35), box_min=(-7.0, -7.0, 0), box_max=(7.0, 7.0, 5.2))
K.probe('vault', loc=(0, 9.4, 1.5), box_min=(-2.4, 7.9, 0.23), box_max=(2.4, 11.1, 3.0))
SMALL = ('strip_', 'frame_rivet_', 'cash', 'vbshelf_', 'gold_', 'money_bag_', 'bag_tie_', 'vault_tube', 'gate_', 'grille_bar_', 'tw_bar_', 'tw_post_', 'stanchion_', 'rope_',
         'pend_', 'rack_slot_', 'rack_slips_', 'rack_label_', 'slip_stack_', 'pen_tray', 'pen_cup', 'blotter', 'island_edge_', 'win_mull_', 'win_bar_', 'door_push_',
         'door_stile_', 'door_rail_', 'cart_leg_', 'vd_hinge', 'vpost_', 'bench_leg_', 'counter_panel_', 'island_panel_', 'tw_num_', 'door_gold_', 'col_abacus_')
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith(SMALL):
        o['no_lightmap'] = True
K.save(__file__)
