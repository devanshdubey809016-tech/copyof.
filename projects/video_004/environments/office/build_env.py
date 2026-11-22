"""video_004 / office: the city engineer's council room, St. Louis 1874. Walnut wainscot, sage damask paper, oak strip floor,
three tall east windows (afternoon sun shafts), a long conference table with the bridge elevation drawing, a drafting table by the
window with the stress calculations, bookcases, portraits, a brass gas chandelier. Room x -4.5..4.5 (windows at x = +4.5),
y -3.5..3.5, ceiling 4.6. Newspaper 'news_table' is DYNAMIC (thrown onto the table in s05)."""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bridgekit as BK
import bmesh, bpy
from mathutils import Vector
TEX = os.path.join(HERE, '../_shared/tex'); T = lambda n: os.path.join(TEX, n)
R = random.Random(9)

K.new_scene(world_color=(0.5, 0.6, 0.75), world_strength=0.6)
floor = K.mat_pbr('floor_oak', lib='wood_oak_strip_01', tile=1.2); walnut = K.mat_pbr('walnut', lib='wood_walnut_01', tile=1.0)
paper = K.mat_image('wallpaper', T('wallpaper.png'), rough=0.9, tile=1.0); ceil = K.mat_pbr('ceiling_plaster', lib='plaster_painted_01', tile=1.0)
trim = K.mat_pbr('trim_cream', color=(0.78, 0.74, 0.64), rough=0.7); brass = K.mat_pbr('brass', color=(0.75, 0.58, 0.26), rough=0.3, metal=1.0)
glass = K.mat_glass('window_glass', rough=0.01, style='thin'); green_felt = K.mat_pbr('desk_leather', color=(0.12, 0.22, 0.14), rough=0.7)
H = 4.6
K.box('floor', (9.4, 7.4, 0.1), loc=(0, 0, -0.05), mat=floor, collide=False, bevel=0)
K.box('ceiling', (9.4, 7.4, 0.12), loc=(0, 0, H + 0.06), mat=ceil, collide=False, bevel=0)
# walls (window wall x=+4.5 built from pieces around three openings)
K.box('wall_W', (0.2, 7.4, H), loc=(-4.6, 0, H / 2), mat=paper, collide=False, bevel=0)
K.box('wall_N', (9.4, 0.2, H), loc=(0, 3.6, H / 2), mat=paper, collide=False, bevel=0)
K.box('wall_S', (9.4, 0.2, H), loc=(0, -3.6, H / 2), mat=paper, collide=False, bevel=0)
WY = (-2.3, 0.0, 2.3); WW, WZ0, WZ1 = 1.2, 0.9, 3.8
ys = [-3.7] + [v for y in WY for v in (y - WW / 2, y + WW / 2)] + [3.7]
for i in range(0, len(ys), 2):
    a, b = ys[i], ys[i + 1]; K.box(f'wall_E_pier_{i}', (0.3, b - a, H), loc=(4.6, (a + b) / 2, H / 2), mat=paper, collide=False, bevel=0)
for k, y in enumerate(WY):
    K.box(f'wall_E_sill_{k}', (0.3, WW, WZ0), loc=(4.6, y, WZ0 / 2), mat=paper, collide=False, bevel=0)
    K.box(f'wall_E_head_{k}', (0.3, WW, H - WZ1), loc=(4.6, y, (H + WZ1) / 2), mat=paper, collide=False, bevel=0)
    K.box(f'win_glass_{k}', (0.01, WW, WZ1 - WZ0), loc=(4.62, y, (WZ0 + WZ1) / 2), mat=glass, collide=False, bevel=0)
    K.box(f'win_stool_{k}', (0.42, WW + 0.2, 0.05), loc=(4.4, y, WZ0 + 0.02), mat=trim, collide=False, bevel=0.005)
    for zz in (WZ0 + (WZ1 - WZ0) * f for f in (0.33, 0.66)):
        K.box(f'win_bar_{k}_{zz:.2f}', (0.04, WW, 0.04), loc=(4.6, y, zz), mat=trim, collide=False, bevel=0)
    K.box(f'win_mull_{k}', (0.04, 0.04, WZ1 - WZ0), loc=(4.6, y, (WZ0 + WZ1) / 2), mat=trim, collide=False, bevel=0)
    for sy in (-1, 1):
        K.box(f'win_casing_{k}_{sy}', (0.06, 0.12, WZ1 - WZ0 + 0.2), loc=(4.415, y + sy * (WW / 2 + 0.06), (WZ0 + WZ1) / 2), mat=trim, collide=False, bevel=0.005)
        K.box(f'curtain_{k}_{sy}', (0.12, 0.3, WZ1 - WZ0 + 0.5), loc=(4.36, y + sy * (WW / 2 + 0.22), (WZ0 + WZ1) / 2 + 0.1), mat=K.mat_pbr('curtain_red', color=(0.36, 0.08, 0.07), rough=0.9), collide=False, bevel=0.02)
# wainscot, chair rail, cornice, baseboards
for nm, size, loc in (('W', (0.04, 7.0, 1.15), (-4.48, 0, 0.575)), ('N', (8.96, 0.04, 1.15), (0, 3.48, 0.575)), ('S', (8.96, 0.04, 1.15), (0, -3.48, 0.575))):
    K.box(f'wainscot_{nm}', size, loc=loc, mat=walnut, collide=False, bevel=0)
    K.box(f'chairrail_{nm}', (size[0] + 0.04 if size[0] > 1 else 0.08, size[1] + 0.04 if size[1] > 1 else 0.08, 0.07), loc=(loc[0], loc[1], 1.17), mat=walnut, collide=False, bevel=0.01)
    K.box(f'cornice_{nm}', (size[0] + 0.1 if size[0] > 1 else 0.18, size[1] + 0.1 if size[1] > 1 else 0.18, 0.22), loc=(loc[0], loc[1], H - 0.11), mat=trim, collide=False, bevel=0.02)
for k in range(5):   # wainscot panel moulding
    for nm, x, y, rot in (('N', -3.6 + k * 1.8, 3.455, 0), ('S', -3.6 + k * 1.8, -3.455, 0)):
        K.box(f'panel_{nm}_{k}', (1.4, 0.02, 0.75), loc=(x, y, 0.58), mat=K.mat_pbr('walnut_dark', color=(0.16, 0.09, 0.05), rough=0.5), collide=False, bevel=0.01)
# door (south wall), portraits, framed drawing, bookcases, clock
K.box('door', (1.1, 0.08, 2.5), loc=(-2.6, -3.46, 1.25), mat=walnut, collide=False, bevel=0.02)
K.cylinder('door_knob', 0.035, 0.06, loc=(-2.15, -3.4, 1.05), rot=(90, 0, 0), mat=brass, verts=12, collide=False)
for k, (x, img) in enumerate(((-2.6, 'portrait_a.png'), (-0.2, 'portrait_b.png'))):
    K.box(f'pframe_{k}', (1.0, 0.06, 1.25), loc=(x, 3.47, 2.6), mat=K.mat_pbr('gilt', color=(0.6, 0.45, 0.2), rough=0.35, metal=1.0), collide=False, bevel=0.02)
    K.decal(f'portrait_{k}', K.mat_image(f'portrait_m{k}', T(img), rough=0.5), (0.8, 1.04), loc=(x, 3.435, 2.6), rot=(90, 0, 0))
K.box('drawframe', (2.3, 0.05, 1.35), loc=(2.3, 3.47, 2.55), mat=walnut, collide=False, bevel=0.02)
K.decal('drawing_wall', K.mat_image('drawing_wall_m', T('arch_drawing.png'), rough=0.7), (2.15, 1.18), loc=(2.3, 3.44, 2.55), rot=(90, 0, 0))
spine_cols = [(0.4, 0.12, 0.1), (0.15, 0.2, 0.35), (0.2, 0.3, 0.18), (0.5, 0.4, 0.25), (0.3, 0.2, 0.12), (0.1, 0.1, 0.12)]
for b in range(2):
    y0 = -2.0 + b * 2.4; K.box(f'case_{b}', (0.45, 1.9, 2.6), loc=(-4.25, y0, 1.3), mat=walnut, collide=True, bevel=0.01)
    for sh in range(5):
        z = 0.25 + sh * 0.5; K.box(f'case_shelf_{b}_{sh}', (0.4, 1.8, 0.03), loc=(-4.2, y0, z), mat=walnut, collide=False, bevel=0)
        y = y0 - 0.86
        while y < y0 + 0.82:
            w = R.uniform(0.04, 0.08); h = R.uniform(0.26, 0.4)
            K.box(f'book_{b}_{sh}_{y:.2f}', (0.26, w, h), loc=(-4.12, y + w / 2, z + 0.015 + h / 2), rot=(0, 0, 0), mat=K.mat_pbr(f'spine_{R.randrange(6)}', color=spine_cols[R.randrange(6)], rough=0.7), collide=False, bevel=0.003)['no_lightmap'] = True
            y += w + 0.004
# conference table + chairs, drawings, inkwell
TX, TY, TZ = 0.0, 0.3, 0.78
K.box('table_top', (3.0, 1.3, 0.06), loc=(TX, TY, TZ - 0.03), mat=walnut, collide=True, bevel=0.01)
K.box('table_apron', (2.8, 1.1, 0.12), loc=(TX, TY, TZ - 0.12), mat=walnut, collide=True, bevel=0.005)
for sx in (-1, 1):
    for sy in (-1, 1):
        K.lathe(f'table_leg_{sx}_{sy}', [(0, 0), (0.05, 0), (0.06, 0.15), (0.04, 0.3), (0.055, 0.5), (0.04, 0.68), (0, 0.69)], loc=(TX + sx * 1.32, TY + sy * 0.5, 0), mat=walnut, steps=16, collide=True)
K.decal('table_drawing', K.mat_image('table_drawing_m', T('arch_drawing.png'), rough=0.8), (1.3, 0.715), loc=(TX - 0.65, TY + 0.1, TZ + 0.002), rot=(0, 0, 4))
K.box('inkwell', (0.07, 0.07, 0.06), loc=(TX + 1.1, TY + 0.4, TZ + 0.03), mat=K.mat_pbr('ink_glass', color=(0.05, 0.05, 0.06), rough=0.1), collide=False, bevel=0.005)
K.cylinder('pen', 0.004, 0.16, loc=(TX + 1.0, TY + 0.38, TZ + 0.005), rot=(90, 0, 20), mat=K.mat_pbr('pen_black', color=(0.03, 0.03, 0.03), rough=0.3), verts=8, collide=False)
def chair(name, x, y, yaw):
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); P = lambda dx, dy: (x + dx * c - dy * s_, y + dx * s_ + dy * c)
    K.box(name + '_seat', (0.46, 0.46, 0.06), loc=(*P(0, 0), 0.47), rot=(0, 0, yaw), mat=K.mat_pbr('chair_leather', color=(0.28, 0.08, 0.06), rough=0.5), collide=True, bevel=0.02)
    K.box(name + '_back', (0.06, 0.44, 0.55), loc=(*P(-0.22, 0), 0.8), rot=(0, -8, yaw), mat=walnut, collide=True, bevel=0.02)
    for dx in (-0.19, 0.19):
        for dy in (-0.19, 0.19):
            K.box(f'{name}_leg_{dx}_{dy}', (0.04, 0.04, 0.45), loc=(*P(dx, dy), 0.225), rot=(0, 0, yaw), mat=walnut, collide=False, bevel=0.005)
for k, x in enumerate((-1.0, 0.0, 1.0)):
    chair(f'chairN_{k}', TX + x, TY + 1.12, -90)
chair('chairS_0', TX - 1.0, TY - 1.12, 90); chair('chairS_2', TX + 1.0, TY - 1.12, 90)
# drafting table by the middle-south window with the calculation sheet, T-square, pencil
DX, DY = 3.3, -2.3
K.box('draft_top', (0.8, 1.1, 0.04), loc=(DX, DY, 1.02), rot=(0, -14, 0), mat=K.mat_pbr('draft_board', color=(0.7, 0.62, 0.46), rough=0.7), collide=True, bevel=0.005)
for sy in (-1, 1):
    K.box(f'draft_leg_{sy}', (0.06, 0.06, 1.0), loc=(DX, DY + sy * 0.45, 0.5), mat=walnut, collide=True, bevel=0.005)
K.box('draft_foot', (0.6, 0.06, 0.06), loc=(DX, DY, 0.06), mat=walnut, collide=False, bevel=0.005)
ang = math.radians(-14); nrm = (math.sin(ang), 0, math.cos(ang))
def on_board(u, v, h=0.0):   # u along the slope (x, toward the window = up), v along y; point on the board surface
    return (DX + u * math.cos(ang) + nrm[0] * (0.021 + h), DY + v, 1.02 - u * math.sin(ang) + nrm[2] * (0.021 + h))
from mathutils import Matrix
cs = K.decal('calc_sheet', K.mat_image('calc_sheet_m', T('calc_sheet.png'), rough=0.85), (0.42, 0.56), loc=(0, 0, 0), rot=(0, 0, 0))
cs.matrix_world = Matrix.Translation(on_board(0.0, 0.05, 0.001)) @ Matrix.Rotation(ang, 4, 'Y') @ Matrix.Rotation(-math.pi / 2, 4, 'Z')
K.box('tsquare', (0.03, 0.9, 0.006), loc=on_board(-0.33, 0.0, 0.004), rot=(0, -14, 0), mat=K.mat_pbr('tsq_wood', color=(0.55, 0.38, 0.2), rough=0.5), collide=False, bevel=0.001)
K.cylinder('pencil', 0.004, 0.17, loc=on_board(-0.2, -0.38, 0.005), rot=(90, 0, 70), mat=K.mat_pbr('pencil_yellow', color=(0.8, 0.6, 0.15), rough=0.5), verts=6, collide=False)
K.decal('news_draft', K.mat_image('news_m2', T('newspaper.png'), rough=0.85), (0.4, 0.54), loc=(DX - 0.95, DY + 0.2, 0.787), rot=(0, 0, -28))
K.box('side_table', (0.6, 0.6, 0.04), loc=(DX - 0.95, DY + 0.2, 0.765), mat=walnut, collide=True, bevel=0.01)
K.box('side_table_leg', (0.08, 0.08, 0.75), loc=(DX - 0.95, DY + 0.2, 0.375), mat=walnut, collide=True, bevel=0.005)
# thrown newspaper on the conference table (DYNAMIC; rest = where it lands, headline toward -Y viewer)
nb = K.decal('news_table', K.mat_image('news_m', T('newspaper.png'), rough=0.85), (0.45, 0.61), loc=(TX + 0.25, TY - 0.25, TZ + 0.004), rot=(0, 0, 0)); K.make_dynamic(nb)
# brass gas chandelier
K.cylinder('chand_stem', 0.025, 1.2, loc=(TX, TY, H - 0.6), mat=brass, verts=10, collide=False)
K.lathe('chand_body', [(0, 0), (0.12, 0), (0.15, 0.08), (0.08, 0.2), (0, 0.24)], loc=(TX, TY, H - 1.42), mat=brass, steps=20, collide=False)
for k in range(6):
    a = 2 * math.pi * k / 6; ex, ey = TX + 0.5 * math.cos(a), TY + 0.5 * math.sin(a)
    bm = bmesh.new(); BK.sweep(bm, [Vector((TX, TY, H - 1.36)), Vector((TX + 0.3 * math.cos(a), TY + 0.3 * math.sin(a), H - 1.42)), Vector((ex, ey, H - 1.3))], 0.012, 6, caps=True)
    K.from_bmesh(f'chand_arm_{k}', bm, brass, collide=False, smooth=True)
    K.lathe(f'chand_globe_{k}', [(0, 0), (0.06, 0.02), (0.085, 0.09), (0.05, 0.17), (0.035, 0.18)], loc=(ex, ey, H - 1.3), mat=K.mat_emit('globe_glow', color=(1.0, 0.85, 0.6), strength=3.0), steps=16, collide=False)
# outside: sky card and the city beyond the windows
K.box('outside_sky', (0.1, 60, 30), loc=(40, 0, 10), mat=K.mat_image('out_sky', T('sky_day.png'), rough=1.0, emissive=1.2), collide=False, bevel=0)['no_lightmap'] = True
for k in range(8):
    K.box(f'out_bld_{k}', (10, 12, R.uniform(8, 18)), loc=(R.uniform(18, 30), -21 + k * 6, 0), mat=K.mat_image(f'out_fac_{k % 3}', T(('wh_plain', 'wh_grain', 'wh_hardware')[k % 3] + '.png'), rough=0.9, tile=12.0), collide=False, bevel=0)['no_lightmap'] = True
K.box('out_ground', (40, 60, 0.1), loc=(25, 0, -3.0), mat=K.mat_pbr('out_street', color=(0.35, 0.33, 0.3), rough=0.9), collide=False, bevel=0)['no_lightmap'] = True
# lights: afternoon sun through the windows (key), sky fill through the windows (baked), chandelier glow (baked)
K.light('sun', 'SUN', rot=(57, 0, 85), power=4.0, color=(1.0, 0.9, 0.76), radius=0.6, mode='mask')
for k, y in enumerate(WY):
    K.light(f'window_fill_{k}', 'AREA', loc=(4.3, y, 2.35), rot=(0, -90, 0), power=55, color=(0.75, 0.85, 1.0), size=1.3, mode='baked')
K.light('chandelier', 'POINT', loc=(TX, TY, H - 1.2), power=60, color=(1.0, 0.8, 0.55), radius=0.3, mode='baked')
K.probe('room', loc=(0, 0, 1.5), box_min=(-4.5, -3.5, 0), box_max=(4.5, 3.5, H))
K.probe('table', loc=(TX, TY, 1.0), box_min=(-1.5, -0.35, 0.78), box_max=(1.5, 0.95, 2.0))
K.save(__file__)
