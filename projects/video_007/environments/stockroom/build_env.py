"""video_007 / stockroom: First City Bank back office + stationery stockroom, 1962. Steel shelving full of pen cartons (north wall),
the 1962 wall calendar (east wall, flip pages), the branch manager's desk with the stationery ledger (OVER / ON BUDGET pages),
adding machine and phone, and a free-standing workbench where bead chains are crimped onto pens (spool, crimping pliers, jig,
tray of finished chained pens). Frosted window (west), STAFF ONLY door (south), fluorescent fixtures.
Blender Z-up metres: room x -2.6..2.6, y -2.2..2.2, ceiling 2.9."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender'))
sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bmesh, bpy
from mathutils import Vector, Matrix
import assets as A
TEX = os.path.join(HERE, '../_shared/tex')
im = lambda n, f, **k: K.mat_image(n, os.path.join(TEX, f), **k)

K.new_scene(world_color=(0.70, 0.76, 0.84), world_strength=0.5)
M = A.mats()
lino = K.mat_image('lino', os.path.join(TEX, 'lino.png'), rough=0.35, tile=0.6)
wall_up = K.mat_pbr('wall_paint', color=(0.62, 0.66, 0.58), rough=0.7)
wall_lo = K.mat_pbr('wall_dado', color=(0.24, 0.34, 0.30), rough=0.55)
ceil_m = K.mat_pbr('ceiling', color=(0.72, 0.72, 0.68), rough=0.9)
shelf_m = K.mat_pbr('shelf_steel', color=(0.42, 0.46, 0.44), rough=0.45, metal=0.5)
carton = K.mat_pbr('carton', color=(0.58, 0.46, 0.30), rough=0.85)
ream = K.mat_pbr('ream_paper', color=(0.88, 0.87, 0.83), rough=0.8)
ream_band = K.mat_pbr('ream_band', color=(0.20, 0.32, 0.55), rough=0.6)
walnut = K.mat_pbr('walnut', lib='wood_walnut_01', tile=1.0)
oak = K.mat_pbr('bench_oak', lib='wood_oak_strip_01', tile=1.2)
steel = K.mat_pbr('steel', lib='steel_brushed_01', tile=0.6)
enamel = K.mat_pbr('desk_enamel', color=(0.30, 0.36, 0.34), rough=0.4)
black = K.mat_pbr('bakelite', color=(0.04, 0.04, 0.045), rough=0.35)
paper = K.mat_pbr('paper', color=(0.90, 0.89, 0.84), rough=0.85)
frost = K.mat_emit('frosted_window', color=(0.86, 0.90, 0.96), strength=2.4)
tube = K.mat_emit('fluor_tube', color=(0.95, 0.98, 1.0), strength=10.0)
NL = []

# ------------------------------------------------------------------ shell
K.box('floor', (5.2, 4.4, 0.1), loc=(0, 0, -0.05), mat=lino, collide=False, bevel=0)
K.box('ceiling', (5.2, 4.4, 0.1), loc=(0, 0, 2.95), mat=ceil_m, collide=False, bevel=0)
ww = K.box('wall_west', (0.2, 4.4, 2.9), loc=(-2.7, 0, 1.45), mat=wall_up, collide=False, bevel=0)
K.cut(ww, K.box('cut_win', (0.5, 1.4, 1.1), loc=(-2.7, 0.7, 1.75), bevel=0))
K.box('window_frost', (0.02, 1.4, 1.1), loc=(-2.74, 0.7, 1.75), mat=frost, collide=False, bevel=0)
for dz in (-0.18, 0.18):
    K.box(f'win_bar_{dz}', (0.04, 1.4, 0.04), loc=(-2.72, 0.7, 1.75 + dz), mat=enamel, collide=False, bevel=0.003)
K.box('win_sill', (0.18, 1.56, 0.04), loc=(-2.53, 0.7, 1.19), mat=enamel, collide=False, bevel=0.004)
K.box('wall_east', (0.2, 4.4, 2.9), loc=(2.7, 0, 1.45), mat=wall_up, collide=False, bevel=0)
K.box('wall_north', (5.6, 0.2, 2.9), loc=(0, 2.3, 1.45), mat=wall_up, collide=False, bevel=0)
sw = K.box('wall_south', (5.6, 0.2, 2.9), loc=(0, -2.3, 1.45), mat=wall_up, collide=False, bevel=0)
K.cut(sw, K.box('cut_door', (0.95, 0.5, 2.1), loc=(-0.6, -2.3, 1.05), bevel=0))
K.box('door_leaf', (0.92, 0.045, 2.06), loc=(-0.6, -2.26, 1.03), mat=enamel, collide=False, bevel=0.006)
K.box('door_glass', (0.6, 0.01, 0.7), loc=(-0.6, -2.234, 1.55), mat=frost, collide=False, bevel=0)
K.decal('staff_sign', im('staff_only', 'staff_only.png', rough=0.4), (0.42, 0.12), loc=(-0.6, -2.229, 1.08), rot=(90, 0, 180))
K.cylinder('door_knob', 0.028, 0.06, loc=(-0.25, -2.21, 1.0), rot=(90, 0, 0), mat=M['brass'], verts=16, bevel=0.004, collide=False)
for n, (sx, sy, x, y, rz) in {'w': (0.02, 4.4, -2.59, 0, 0), 'e': (0.02, 4.4, 2.59, 0, 0), 'n': (5.16, 0.02, 0, 2.19, 0), 's_l': (1.5, 0.02, -1.83, -2.19, 0), 's_r': (2.7, 0.02, 1.23, -2.19, 0)}.items():
    K.box(f'dado_{n}', (sx, sy, 1.0), loc=(x, y, 0.5), mat=wall_lo, collide=False, bevel=0)
# fluorescent fixtures
for k, (x, y) in enumerate(((-1.1, 0.5), (1.1, 0.5), (0.9, -1.0))):
    K.box(f'fix_body_{k}', (1.25, 0.22, 0.07), loc=(x, y, 2.86), mat=enamel, collide=False, bevel=0.006)
    for j in (-0.05, 0.05):
        K.cylinder(f'fix_tube_{k}_{j}', 0.014, 1.18, loc=(x, y + j, 2.81), rot=(0, 90, 0), mat=tube, verts=10, bevel=0, collide=False)
    K.light(f'fix_light_{k}', 'AREA', loc=(x, y, 2.78), power=110, color=(0.92, 0.97, 1.0), size=1.1, mode='baked')

# ------------------------------------------------------------------ shelving with pen cartons (north wall)
LABEL = im('pen_box', 'pen_box.png', rough=0.7)
BAYS = (-1.25, 0.0, 1.25); LV = (0.12, 0.55, 0.98, 1.41, 1.84); SY = 1.95
BW, BD, BH = 0.155, 0.24, 0.08
DYN_BOXES = []
for b, bx in enumerate(BAYS):
    for sx in (-1, 1):
        for sy in (-1, 1):
            K.box(f'shelf_post_{b}_{sx}_{sy}', (0.035, 0.035, 2.1), loc=(bx + sx * 0.6, SY + sy * 0.215, 1.05), mat=shelf_m, collide=False, bevel=0.002)
    for li, z in enumerate(LV):
        K.box(f'shelf_{b}_{li}', (1.18, 0.43, 0.025), loc=(bx, SY - 0.005, z), mat=shelf_m, collide=False, bevel=0.003)
        parts = []
        top_shelf = li == len(LV) - 1
        for c in range(7):
            x = bx - 0.5 + c * 0.166
            for st in range(1 if top_shelf else 2):
                z0 = z + 0.0125 + BH / 2 + st * (BH + 0.002)
                if top_shelf:     # reams of paper on the top shelf
                    parts += [K.box(f'ream_{b}_{c}', (0.15, 0.22, 0.055), loc=(x, SY - 0.08, z + 0.04), mat=ream, collide=False, bevel=0.002),
                              K.box(f'ream_band_{b}_{c}', (0.152, 0.05, 0.057), loc=(x, SY - 0.08, z + 0.04), mat=ream_band, collide=False, bevel=0.001)]
                    continue
                dyn = (b == 1 and li == 2)
                bx_ = K.box(f'box_{len(DYN_BOXES)}' if dyn else f'carton_{b}_{li}_{c}_{st}', (BW, BD, BH), loc=(x, SY - 0.09, z0), mat=carton, collide=False, bevel=0.002)
                lab = K.decal(f'lab_{b}_{li}_{c}_{st}', LABEL, (0.146, 0.073), loc=(x, SY - 0.09 - BD / 2 - 0.0008, z0), rot=(90, 0, 0))
                if dyn:
                    ob = K.join([bx_, lab], f'box_{len(DYN_BOXES)}', origin=(x, SY - 0.09, z0)); ob['no_lightmap'] = True; K.make_dynamic(ob); DYN_BOXES.append(ob.name)
                else:
                    parts += [bx_, lab]
        if parts:
            K.join(parts, f'shelfload_{b}_{li}')['no_lightmap'] = True
    K.box(f'shelf_back_{b}', (1.18, 0.01, 2.05), loc=(bx, SY + 0.22, 1.05), mat=shelf_m, collide=False, bevel=0)

# ------------------------------------------------------------------ 1962 wall calendar (east wall): pages flip up and away
CAL = Vector((2.575, 0.75, 1.62)); CW, CH = 0.36, 0.48
K.box('cal_back', (0.012, CW + 0.03, CH + 0.06), loc=(2.592, CAL.y, CAL.z - 0.01), mat=K.mat_pbr('cal_card', color=(0.25, 0.22, 0.2), rough=0.8), collide=False, bevel=0.002)
K.cylinder('cal_nail', 0.004, 0.02, loc=(2.585, CAL.y, CAL.z + CH / 2 + 0.03), rot=(0, 90, 0), mat=M['chrome'], verts=8, bevel=0, collide=False)
for k in range(4):     # page k = month k (JAN on top); origin on the top edge (flip pivot)
    pg = K.decal(f'cal_page_{k}', im(f'cal_{k}', f'cal_{k}.png', rough=0.8), (CW, CH), loc=(CAL.x - 0.0008 * (4 - k), CAL.y, CAL.z), rot=(90, 0, -90))
    ob = K.join([pg], f'cal_page_{k}', origin=(CAL.x - 0.0008 * (4 - k), CAL.y, CAL.z + CH / 2)); ob['no_lightmap'] = True; K.make_dynamic(ob)
# pin board with notices next to it
K.box('pinboard', (0.012, 0.7, 0.5), loc=(2.592, -0.35, 1.6), mat=K.mat_pbr('cork', color=(0.55, 0.40, 0.25), rough=0.9), collide=False, bevel=0.002)
for k, (dy, dz, rz) in enumerate(((-0.18, 0.08, 4), (0.12, 0.1, -6), (-0.05, -0.1, 2), (0.2, -0.12, 8))):
    K.box(f'notice_{k}', (0.003, 0.15, 0.2), loc=(2.584, -0.35 + dy, 1.6 + dz), rot=(rz, 0, 0), mat=paper, collide=False, bevel=0)

# ------------------------------------------------------------------ manager's desk with the stationery ledger (west half)
DX, DY, DZ = -1.4, -0.6, 0.76
K.box('desk_top', (1.4, 0.72, 0.035), loc=(DX, DY, DZ - 0.0175), mat=walnut, bevel=0.006)
for sx in (-1, 1):
    K.box(f'desk_ped_{sx}', (0.42, 0.66, DZ - 0.035), loc=(DX + sx * 0.46, DY, (DZ - 0.035) / 2), mat=enamel, bevel=0.006)
    for k in range(3):
        K.box(f'desk_drw_{sx}_{k}', (0.38, 0.008, 0.19), loc=(DX + sx * 0.46, DY - 0.334, 0.13 + k * 0.215), mat=enamel, bevel=0.003, collide=False)
        K.box(f'desk_pull_{sx}_{k}', (0.1, 0.014, 0.014), loc=(DX + sx * 0.46, DY - 0.345, 0.2 + k * 0.215), mat=M['chrome'], bevel=0.002, collide=False)
# ledger: green cloth cover, left page (history), right page OVER BUDGET / ON BUDGET (DYNAMIC swap)
LG = Vector((DX + 0.05, DY - 0.05, DZ))
K.box('ledger_cover', (0.46, 0.30, 0.008), loc=(LG.x, LG.y, DZ + 0.004), mat=K.mat_pbr('ledger_cloth', color=(0.12, 0.26, 0.18), rough=0.75), bevel=0.002)
for sx in (-1, 1):
    K.box(f'ledger_block_{sx}', (0.215, 0.285, 0.012), loc=(LG.x + sx * 0.113, LG.y, DZ + 0.014), mat=paper, bevel=0.002, collide=False)
K.decal('ledger_left', im('ledger_left', 'ledger_left.png', rough=0.8), (0.21, 0.275), loc=(LG.x - 0.113, LG.y, DZ + 0.0206), rot=(0, 0, 0))
for n in ('over', 'ok'):
    K.make_dynamic(K.decal(f'ledger_{n}', im(f'ledger_{n}', f'ledger_right_{n}.png', rough=0.8), (0.21, 0.275), loc=(LG.x + 0.113, LG.y, DZ + 0.0207 + (0.0002 if n == 'ok' else 0)), rot=(0, 0, 0)))
# adding machine, rotary phone, desk lamp, in/out tray, pencil cup
AM = (DX - 0.42, DY - 0.08, DZ)
K.box('adder_body', (0.26, 0.3, 0.1), loc=(AM[0], AM[1], DZ + 0.05), mat=K.mat_pbr('adder_grey', color=(0.55, 0.56, 0.54), rough=0.4), bevel=0.02)
for r in range(4):
    for c in range(4):
        K.cylinder(f'adder_key_{r}_{c}', 0.012, 0.02, loc=(AM[0] - 0.07 + c * 0.045, AM[1] - 0.1 + r * 0.045, DZ + 0.105), mat=black if (r + c) % 3 else K.mat_pbr('key_red', color=(0.6, 0.1, 0.08), rough=0.4), verts=12, bevel=0.002, collide=False)
K.cylinder('adder_crank', 0.008, 0.16, loc=(AM[0] + 0.15, AM[1] + 0.05, DZ + 0.12), rot=(0, 30, 0), mat=M['chrome'], verts=8, bevel=0, collide=False)
K.box('adder_tape', (0.06, 0.002, 0.12), loc=(AM[0], AM[1] + 0.14, DZ + 0.16), rot=(-15, 0, 0), mat=paper, collide=False, bevel=0)
PH = (DX + 0.5, DY + 0.15, DZ)
K.lathe('phone_body', [(0, 0), (0.11, 0), (0.1, 0.06), (0.06, 0.1), (0, 0.1)], loc=PH, mat=black, steps=24)
K.cylinder('phone_handset', 0.022, 0.22, loc=(PH[0], PH[1], DZ + 0.125), rot=(0, 90, 0), mat=black, verts=12, bevel=0.004, collide=False)
K.cylinder('phone_dial', 0.045, 0.01, loc=(PH[0], PH[1] - 0.07, DZ + 0.075), rot=(-50, 0, 0), mat=M['chrome'], verts=24, bevel=0.002, collide=False)
K.lathe('lamp_base', [(0, 0), (0.08, 0), (0.08, 0.02), (0.02, 0.04), (0, 0.04)], loc=(DX + 0.55, DY - 0.15, DZ), mat=enamel, steps=24)
K.cylinder('lamp_neck', 0.008, 0.4, loc=(DX + 0.55, DY - 0.08, DZ + 0.22), rot=(-25, 0, 0), mat=M['chrome'], verts=8, bevel=0, collide=False)
K.lathe('lamp_shade', [(0.0, 0.0), (0.03, 0.0), (0.09, -0.1), (0.088, -0.102), (0.028, -0.004), (0.0, -0.004)], loc=(DX + 0.55, DY + 0.0, DZ + 0.44), rot=(-40, 0, 0), mat=enamel, steps=24, thickness=0.002)
K.lathe('lamp_bulb', [(0, 0), (0.025, -0.02), (0, -0.05)], loc=(DX + 0.55, DY + 0.01, DZ + 0.43), rot=(-40, 0, 0), mat=K.mat_emit('bulb', color=(1.0, 0.85, 0.6), strength=10), steps=12)
K.box('tray_in', (0.26, 0.34, 0.05), loc=(DX - 0.45, DY + 0.22, DZ + 0.025), mat=K.mat_pbr('tray_wire', color=(0.3, 0.3, 0.3), rough=0.4, metal=0.8), bevel=0.003, collide=False)
for k in range(6):
    K.box(f'tray_paper_{k}', (0.21, 0.28, 0.0015), loc=(DX - 0.45, DY + 0.22, DZ + 0.01 + k * 0.004), rot=(0, 0, k * 3 - 6), mat=paper, collide=False, bevel=0)
K.box('desk_chair_seat', (0.46, 0.44, 0.06), loc=(DX, DY + 0.65, 0.47), mat=K.mat_pbr('chair_vinyl', color=(0.35, 0.12, 0.1), rough=0.5), bevel=0.02)
K.box('desk_chair_back', (0.44, 0.06, 0.4), loc=(DX, DY + 0.86, 0.82), mat=K.mat_pbr('chair_vinyl', color=(0.35, 0.12, 0.1), rough=0.5), bevel=0.02)
K.cylinder('desk_chair_post', 0.025, 0.42, loc=(DX, DY + 0.65, 0.23), mat=M['chrome'], verts=12, bevel=0)
K.cylinder('desk_chair_base', 0.26, 0.03, loc=(DX, DY + 0.65, 0.03), mat=M['chrome'], verts=5, bevel=0.005)

# ------------------------------------------------------------------ crimping workbench (free-standing, east half)
BX, BY, BZ = 0.9, -1.0, 0.92
K.box('bench_top', (1.6, 0.7, 0.05), loc=(BX, BY, BZ - 0.025), mat=oak, bevel=0.006)
for sx in (-1, 1):
    for sy in (-1, 1):
        K.box(f'bench_leg_{sx}_{sy}', (0.06, 0.06, BZ - 0.05), loc=(BX + sx * 0.74, BY + sy * 0.3, (BZ - 0.05) / 2), mat=shelf_m, bevel=0.004)
K.box('bench_shelf', (1.5, 0.6, 0.025), loc=(BX, BY, 0.18), mat=shelf_m, collide=False, bevel=0.003)
for k in range(3):     # cartons under the bench
    K.box(f'bench_carton_{k}', (0.4, 0.3, 0.22), loc=(BX - 0.45 + k * 0.45, BY, 0.305), rot=(0, 0, k * 7 - 7), mat=carton, collide=False, bevel=0.004)
# spool of bead chain on a spindle, chain running to the jig
SP = Vector((BX + 0.5, BY + 0.12, BZ))
K.box('spool_stand', (0.12, 0.14, 0.02), loc=(SP.x, SP.y, BZ + 0.01), mat=shelf_m, collide=False, bevel=0.003)
for sx in (-1, 1):
    K.box(f'spool_cheek_{sx}', (0.012, 0.03, 0.15), loc=(SP.x + sx * 0.05, SP.y, BZ + 0.09), mat=shelf_m, collide=False, bevel=0.002)
K.cylinder('spool_drum', 0.055, 0.08, loc=(SP.x, SP.y, BZ + 0.12), rot=(0, 90, 0), mat=M['nickel'], verts=32, bevel=0.003, collide=False)
for sx in (-1, 1):
    K.cylinder(f'spool_flange_{sx}', 0.075, 0.008, loc=(SP.x + sx * 0.044, SP.y, BZ + 0.12), rot=(0, 90, 0), mat=K.mat_pbr('spool_red', color=(0.55, 0.1, 0.08), rough=0.5), verts=32, bevel=0.002, collide=False)
# jig (V-block) holding the pen being crimped; the pen tail (ferrule) faces +X toward the spool
JIG = Vector((BX - 0.05, BY - 0.02, BZ))
K.box('jig_block', (0.12, 0.05, 0.025), loc=(JIG.x, JIG.y, BZ + 0.0125), mat=steel, collide=False, bevel=0.003)
cp = A.pen('crimp_pen', M, barrel='cream', chained=True)
A.place(cp, JIG + Vector((0.07, 0, 0.031)), (-1, 0, 0)); K.make_dynamic(cp)
TAIL = JIG + Vector((0.07, 0, 0.031))
pts = [TAIL + Vector((-0.002, 0, 0))]
for k in range(16):      # loose chain from the ferrule along the bench to the spool (static)
    u = (k + 1) / 16
    p = TAIL.lerp(Vector((SP.x - 0.03, SP.y - 0.06, BZ + 0.0017)), u) + Vector((0, -0.06 * math.sin(math.pi * u), 0))
    p.z = BZ + 0.0017 if u > 0.12 else TAIL.z - (TAIL.z - BZ - 0.0017) * (u / 0.12)
    pts.append(p)
for k in range(len(pts) - 1):
    a, b = pts[k], pts[k + 1]; L = (b - a).length
    s = A.chain_seg(f'bench_chain_{k}', M, L=L, beads=max(2, int(round(L / 0.0043)))); A.place(s, a, b - a)
    s['no_lightmap'] = True
up = A.chain_seg('spool_lead', M, L=0.07, beads=16); A.place(up, Vector((SP.x - 0.03, SP.y - 0.06, BZ + 0.0017)), (0.25, 0.6, 0.9))
# crimping pliers (DYNAMIC halves) resting open beside the jig; keyed in s18
pa, pb = A.pliers('pliers', M, (BX + 0.2, BY - 0.2, BZ + 0.006))
for o in (pa, pb):
    o.rotation_euler = (0, 0, math.radians(150)); K.make_dynamic(o)
# tray of finished chained pens
TR = Vector((BX - 0.5, BY + 0.12, BZ))
K.box('pen_tray_base', (0.34, 0.24, 0.012), loc=(TR.x, TR.y, BZ + 0.006), mat=K.mat_pbr('tray_tin', color=(0.45, 0.46, 0.44), rough=0.4, metal=0.8), collide=False, bevel=0.002)
for sx in (-1, 1):
    K.box(f'pen_tray_side_{sx}', (0.34, 0.01, 0.03), loc=(TR.x, TR.y + sx * 0.115, BZ + 0.015), mat=K.mat_pbr('tray_tin', color=(0.45, 0.46, 0.44), rough=0.4, metal=0.8), collide=False, bevel=0.001)
for k in range(5):
    p = A.pen(f'done_pen_{k}', M, barrel='cream', chained=True); A.place(p, TR + Vector((0.11, -0.08 + k * 0.04, 0.018)), (-1, 0.05 * (k - 2), 0))
    for j in range(3):
        c = A.chain_seg(f'done_chain_{k}_{j}', M, L=0.03, beads=7)
        c.location = TR + Vector((0.118 + j * 0.025, -0.08 + k * 0.04 + 0.01 * math.sin(j + k), 0.0135))
        c.rotation_euler = (0, 0, math.radians(20 * (j - 1) + 15 * k)); c['no_lightmap'] = True

# ------------------------------------------------------------------ lights
K.light('key', 'SPOT', loc=(0.4, -1.8, 2.75), target=(-0.2, 1.2, 1.0), power=520, color=(1.0, 0.95, 0.86), radius=0.3, spot_deg=95, blend=0.8, mode='mask')
K.light('bench_lamp', 'SPOT', loc=(1.2, -0.6, 1.9), target=(0.85, -1.0, 0.92), power=160, color=(1.0, 0.9, 0.74), radius=0.12, spot_deg=70, blend=0.6, mode='mask')
K.light('desk_lamp', 'SPOT', loc=(DX + 0.55, DY + 0.02, DZ + 0.4), target=(DX + 0.05, DY - 0.1, DZ), power=45, color=(1.0, 0.8, 0.55), radius=0.04, spot_deg=95, blend=0.5, mode='mask')
K.light('window_fill', 'AREA', loc=(-2.45, 0.7, 1.75), rot=(0, -90, 0), power=140, color=(0.82, 0.88, 1.0), size=1.3, mode='baked')
K.probe('room', loc=(0, 0, 1.5), box_min=(-2.6, -2.2, 0), box_max=(2.6, 2.2, 2.9))
K.probe('bench', loc=(BX, BY, BZ + 0.3), box_min=(-2.6, -2.2, 0), box_max=(2.6, 2.2, 2.9))
SMALL = ('shelf_post_', 'win_bar_', 'adder_', 'phone_', 'lamp_', 'tray_', 'desk_drw_', 'desk_pull_', 'spool_', 'jig_', 'pen_tray', 'done_', 'notice_', 'cal_', 'fix_',
         'bench_carton_', 'bench_leg_', 'desk_chair_', 'door_knob', 'staff_sign', 'ledger_block_', 'ledger_left')
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith(SMALL):
        o['no_lightmap'] = True
K.save(__file__)
