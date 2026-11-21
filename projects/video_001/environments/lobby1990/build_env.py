"""video_001 / lobby1990: a 1990 office lobby with a brass-and-walnut elevator. Warm tungsten/fluorescent mix, burgundy carpet.
Lobby y < 0 (entrance glass at y = -4.5), cab y > 0.15. Door centre x = 0, opening 1.0 m. Story asset: wheelchair (DYNAMIC)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bmesh, bpy
from panel import build_panel, join
TEX = os.path.join(HERE, '../_shared/tex')

K.new_scene(world_color=(0.55, 0.62, 0.72), world_strength=0.7)
carpet = K.mat_pbr('carpet90', lib='carpet_1990s_burgundy_01', tile=0.8)
walnut = K.mat_pbr('walnut', lib='wood_walnut_01', tile=1.0)
paper = K.mat_pbr('wallpaper', color=(0.80, 0.72, 0.56), rough=0.85)
brass = K.mat_pbr('brass', color=(0.80, 0.58, 0.26), rough=0.25, metal=1.0)
brass_dark = K.mat_pbr('brass_dark', color=(0.55, 0.38, 0.16), rough=0.35, metal=1.0)
tile = K.mat_pbr('ceiling_tile', color=(0.78, 0.77, 0.72), rough=0.95)
grid = K.mat_pbr('tbar', color=(0.85, 0.85, 0.82), rough=0.5)
black = K.mat_pbr('black', color=(0.03, 0.03, 0.03), rough=0.5)
chrome = K.mat_pbr('chrome', color=(0.8, 0.8, 0.82), rough=0.12, metal=1.0)
vinyl = K.mat_pbr('vinyl_seat', color=(0.10, 0.10, 0.12), rough=0.55)
tyre = K.mat_pbr('tyre', color=(0.03, 0.03, 0.03), rough=0.75)
fluor = K.mat_emit('fluorescent', color=(0.92, 1.0, 0.90), strength=5.0)
bulb = K.mat_emit('cab_bulb', color=(1.0, 0.78, 0.48), strength=10.0)
pane = K.mat_glass('entrance_glass', rough=0.01, style='thin')
leaf = K.mat_pbr('ficus', color=(0.12, 0.25, 0.07), rough=0.6)
pot = K.mat_pbr('pot90', color=(0.55, 0.40, 0.28), rough=0.6)
sand = K.mat_pbr('sand', color=(0.70, 0.64, 0.52), rough=0.95)

# ---------------------------------------------------------------- lobby shell
K.box('floor', (6.0, 4.5, 0.1), loc=(0, -2.25, -0.05), mat=carpet, collide=False, bevel=0)
K.box('ceiling_slab', (6.0, 4.5, 0.05), loc=(0, -2.25, 2.78), mat=tile, collide=False, bevel=0)
for i in range(-5, 6):
    K.box(f'tbar_x_{i}', (0.025, 4.5, 0.015), loc=(i * 0.6, -2.25, 2.748), mat=grid, collide=False, bevel=0)
for j in range(0, 8):
    K.box(f'tbar_y_{j}', (6.0, 0.025, 0.015), loc=(0, -0.3 - j * 0.6, 2.748), mat=grid, collide=False, bevel=0)
for k, (x, y) in enumerate([(-1.8, -1.2), (1.8, -1.2), (-1.8, -3.0), (1.8, -3.0), (0.0, -2.1)]):
    K.box(f'troffer_{k}', (0.6, 1.2, 0.02), loc=(x, y, 2.745), mat=fluor, collide=False, bevel=0)
    K.light(f'troffer_light_{k}', 'AREA', loc=(x, y, 2.72), power=30, color=(0.95, 1.0, 0.92), size=0.6, mode='baked')
for sx in (-1, 1):
    K.box(f'wall_{sx}', (0.15, 4.5, 2.8), loc=(sx * 3.075, -2.25, 1.4), mat=paper, collide=False, bevel=0)
    K.box(f'dado_{sx}', (0.02, 4.5, 0.95), loc=(sx * 2.99, -2.25, 0.475), mat=walnut, collide=False, bevel=0.002)
    K.box(f'dado_rail_{sx}', (0.04, 4.5, 0.05), loc=(sx * 2.98, -2.25, 0.95), mat=walnut, collide=False, bevel=0.008)
ew = K.box('entrance_wall', (6.3, 0.15, 2.8), loc=(0, -4.575, 1.4), mat=paper, collide=False, bevel=0)
K.cut(ew, K.box('cut_entr', (2.4, 0.6, 2.3), loc=(-0.6, -4.575, 1.15), bevel=0))
K.box('entrance_glass', (2.4, 0.01, 2.3), loc=(-0.6, -4.6, 1.15), mat=pane, collide=False, bevel=0)
for dx in (-1.2, 0.0, 1.2):
    K.box(f'entr_mullion_{dx}', (0.05, 0.06, 2.3), loc=(-0.6 + dx, -4.6, 1.15), mat=brass_dark, collide=False, bevel=0.003)
K.box('outside_ground', (40, 30, 0.2), loc=(0, -20, -0.15), mat=K.mat_pbr('pavement', color=(0.45, 0.43, 0.40), rough=0.9), collide=False, bevel=0)['no_lightmap'] = True
K.box('outside_building', (30, 4, 12), loc=(0, -28, 6), mat=K.mat_pbr('brick_far', color=(0.45, 0.25, 0.18), rough=0.9), collide=False, bevel=0)['no_lightmap'] = True
# elevator wall
core = K.box('elev_wall', (6.3, 0.15, 2.8), loc=(0, 0.075, 1.4), mat=paper, collide=False, bevel=0)
K.cut(core, K.box('cut_door', (1.0, 0.6, 2.1), loc=(0, 0.075, 1.05), bevel=0))
dado = K.box('elev_dado', (6.0, 0.02, 0.95), loc=(0, -0.01, 0.475), mat=walnut, collide=False, bevel=0.002)
K.cut(dado, K.box('cut_dado', (1.3, 0.2, 2.4), loc=(0, -0.01, 1.2), bevel=0))
K.box('elev_dado_rail', (2.3, 0.04, 0.05), loc=(-1.8, -0.02, 0.95), mat=walnut, collide=False, bevel=0.008)
K.box('elev_dado_rail2', (2.3, 0.04, 0.05), loc=(1.8, -0.02, 0.95), mat=walnut, collide=False, bevel=0.008)
for sx in (-1, 1):
    K.box(f'portal_jamb_{sx}', (0.13, 0.07, 2.25), loc=(sx * 0.565, -0.03, 1.125), mat=brass, bevel=0.01)
K.box('portal_head', (1.26, 0.07, 0.16), loc=(0, -0.03, 2.25), mat=brass, bevel=0.01)
K.box('portal_sill', (1.0, 0.2, 0.012), loc=(0, 0.05, 0.006), mat=brass_dark, collide=False, bevel=0.001)
# analog floor dial above the door
K.cylinder('dial_back', 0.22, 0.03, loc=(0, -0.05, 2.55), rot=(90, 0, 0), mat=brass, verts=48, bevel=0.004, collide=False)
K.cylinder('dial_face', 0.19, 0.005, loc=(0, -0.066, 2.55), rot=(90, 0, 0), mat=K.mat_pbr('dial_face', color=(0.92, 0.88, 0.76), rough=0.6), verts=48, bevel=0, collide=False)
K.box('dial_needle', (0.01, 0.006, 0.16), loc=(0.03, -0.072, 2.6), rot=(0, -25, 0), mat=black, bevel=0, collide=False)
K.decal('sign_lifts', K.mat_image('sign_lifts_mat', os.path.join(TEX, 'sign_lifts_1990.png'), rough=0.4), (0.6, 0.19), loc=(-1.25, -0.03, 2.25), coll_name='STATIC')
K.decal('calendar', K.mat_image('calendar_mat', os.path.join(TEX, 'calendar_1990.png'), rough=0.8), (0.36, 0.506), loc=(-1.45, -0.026, 1.6))
K.decal('notice', K.mat_image('notice_mat', os.path.join(TEX, 'notice_access.png'), rough=0.6), (0.3, 0.375), loc=(1.0, -0.026, 1.5))
K.box('notice_frame', (0.34, 0.012, 0.415), loc=(1.0, -0.018, 1.5), mat=brass_dark, bevel=0.003, collide=False)
K.box('call_plate', (0.11, 0.012, 0.2), loc=(0.78, -0.026, 1.06), mat=brass, bevel=0.003, collide=False)
K.cylinder('call_btn', 0.02, 0.008, loc=(0.78, -0.036, 1.06), rot=(90, 0, 0), mat=K.mat_emit('call90', color=(1.0, 0.75, 0.35), strength=1.5), verts=24, bevel=0, collide=False)
# props: ashtray stand, ficus, bench, wall clock
K.lathe('ashtray', [(0.0, 0.0), (0.16, 0.0), (0.16, 0.03), (0.04, 0.05), (0.035, 0.62), (0.17, 0.64), (0.17, 0.7), (0.0, 0.7)], loc=(1.35, -0.6, 0), mat=brass)
K.cylinder('ashtray_sand', 0.15, 0.01, loc=(1.35, -0.6, 0.705), mat=sand, verts=32, bevel=0, collide=False)
K.lathe('ficus_pot', [(0.0, 0.0), (0.17, 0.0), (0.22, 0.42), (0.2, 0.42), (0.15, 0.04), (0.0, 0.04)], loc=(-2.5, -0.5, 0), mat=pot)
K.cylinder('ficus_trunk', 0.025, 1.0, loc=(-2.5, -0.5, 0.9), mat=K.mat_pbr('trunk', color=(0.25, 0.18, 0.1), rough=0.8), verts=8)
for i, (dx, dy, dz, r) in enumerate([(0, 0, 1.5, 0.3), (0.15, 0.1, 1.75, 0.22), (-0.15, -0.05, 1.8, 0.24), (0.05, -0.12, 1.25, 0.22), (-0.1, 0.12, 2.0, 0.18)]):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    for v in bm.verts:
        v.co *= 1.0 + 0.22 * math.sin(v.co.x * 29 + i) * math.sin(v.co.y * 21) * math.sin(v.co.z * 25)
    K.from_bmesh(f'ficus_leaf_{i}', bm, leaf, loc=(-2.5 + dx, -0.5 + dy, dz), smooth=True)
K.box('bench90', (0.45, 1.5, 0.08), loc=(-2.6, -2.6, 0.45), mat=walnut, bevel=0.01)
for dy in (-0.6, 0.6):
    K.box(f'bench90_leg_{dy}', (0.4, 0.06, 0.41), loc=(-2.6, -2.6 + dy, 0.205), mat=brass_dark, bevel=0.005)
K.cylinder('clock', 0.16, 0.03, loc=(2.98, -2.3, 2.1), rot=(0, 90, 0), mat=K.mat_pbr('clock_face', color=(0.9, 0.9, 0.86), rough=0.6), verts=40, collide=False)

# ---------------------------------------------------------------- cab (x -1..1, y 0.15..1.75, h 2.4)
K.box('cab_floor', (2.0, 1.6, 0.05), loc=(0, 0.95, -0.025), mat=carpet, collide=False, bevel=0)
K.box('cab_ceiling', (2.0, 1.6, 0.05), loc=(0, 0.95, 2.425), mat=brass_dark, collide=False, bevel=0)
for i, (x, y) in enumerate([(-0.5, 0.6), (0.5, 0.6), (-0.5, 1.3), (0.5, 1.3)]):
    K.cylinder(f'cab_bulb_{i}', 0.07, 0.02, loc=(x, y, 2.4), mat=bulb, verts=24, bevel=0, collide=False)
K.box('cab_back', (2.0, 0.03, 2.4), loc=(0, 1.765, 1.2), mat=walnut, collide=False, bevel=0)
for sx in (-1, 1):
    K.box(f'cab_side_{sx}', (0.03, 1.6, 2.4), loc=(sx * 1.015, 0.95, 1.2), mat=walnut, collide=False, bevel=0)
    for k in range(3):
        K.box(f'cab_side_molding_{sx}_{k}', (0.012, 0.42, 1.4), loc=(sx * 0.995, 0.42 + k * 0.53, 1.35), mat=walnut, collide=False, bevel=0.01)
K.box('cab_mirror', (1.2, 0.01, 1.0), loc=(0, 1.745, 1.45), mat=K.mat_pbr('mirror_bronze', color=(0.55, 0.45, 0.35), rough=0.05, metal=1.0), collide=False, bevel=0)
cf = K.box('cab_front', (2.0, 0.03, 2.4), loc=(0, 0.165, 1.2), mat=walnut, collide=False, bevel=0)
K.cut(cf, K.box('cut_cf', (1.0, 0.4, 2.1), loc=(0, 0.165, 1.05), bevel=0))
K.cylinder('rail_back', 0.02, 1.8, loc=(0, 1.69, 0.92), rot=(0, 90, 0), mat=brass, verts=16)
for sx in (-1, 1):
    K.cylinder(f'rail_side_{sx}', 0.02, 1.3, loc=(sx * 0.94, 0.95, 0.92), rot=(90, 0, 0), mat=brass, verts=16)
build_panel('p90', origin=(0.75, 0.186, 1.2), rotz=180, style='brass', fire=False, display=False)
for nm, x in (('door90_L', -0.25 - 0.505), ('door90_R', 0.25 + 0.505)):
    d = K.box(nm, (0.5, 0.03, 2.1), loc=(x, 0.075, 1.05), mat=brass, bevel=0.003)
    K.make_dynamic(d)

# ---------------------------------------------------------------- wheelchair (story asset; origin = seat centre at floor level; forward = local +X)
def wheelchair():
    parts = []
    tube = lambda n, a, b, r=0.012: parts.append(K.cylinder(n, r, (sum((a[i] - b[i]) ** 2 for i in range(3))) ** 0.5, loc=tuple((a[i] + b[i]) / 2 for i in range(3)),
                                                         rot=tuple(math.degrees(v) for v in __import__('mathutils').Vector([b[i] - a[i] for i in range(3)]).to_track_quat('Z', 'Y').to_euler()), mat=chrome, verts=10, bevel=0))
    for sy in (-1, 1):
        y = sy * 0.22
        tube(f'wc_rail_{sy}', (-0.22, y, 0.5), (0.22, y, 0.5)); tube(f'wc_back_{sy}', (-0.24, y, 0.48), (-0.28, y, 0.95)); tube(f'wc_front_{sy}', (0.2, y, 0.5), (0.36, y, 0.12))
        tube(f'wc_low_{sy}', (-0.2, y, 0.25), (0.3, y, 0.2)); tube(f'wc_arm_{sy}', (-0.2, y, 0.7), (0.12, y, 0.7), 0.015); tube(f'wc_armpost_{sy}', (0.1, y, 0.7), (0.1, y, 0.5))
        tube(f'wc_caster_post_{sy}', (0.33, y, 0.2), (0.33, y, 0.08)); parts.append(K.cylinder(f'wc_caster_{sy}', 0.065, 0.03, loc=(0.36, y, 0.065), rot=(90, 0, 0), mat=tyre, verts=16, bevel=0.005))
        parts.append(K.cylinder(f'wc_handle_{sy}', 0.018, 0.1, loc=(-0.33, y, 0.95), rot=(0, 90, 0), mat=tyre, verts=12, bevel=0))
    parts.append(K.box('wc_seat', (0.44, 0.44, 0.04), loc=(0.0, 0, 0.5), mat=vinyl, bevel=0.012)); parts.append(K.box('wc_backrest', (0.03, 0.44, 0.4), loc=(-0.27, 0, 0.74), rot=(0, -6, 0), mat=vinyl, bevel=0.01))
    parts.append(K.box('wc_footplate', (0.14, 0.38, 0.015), loc=(0.38, 0, 0.1), mat=black, bevel=0.003))
    ch = join(parts, 'wheelchair'); bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.select_all(action='DESELECT'); ch.select_set(True); bpy.context.view_layer.objects.active = ch; bpy.ops.object.origin_set(type='ORIGIN_CURSOR'); K.make_dynamic(ch)
    for sy in (-1, 1):
        w = K.cylinder(f'wc_wheel_{"L" if sy > 0 else "R"}', 0.3, 0.035, loc=(-0.1, sy * 0.28, 0.3), rot=(90, 0, 0), mat=tyre, verts=40, bevel=0.01)
        hub = K.cylinder(f'wc_hub_{sy}', 0.26, 0.02, loc=(-0.1, sy * 0.30, 0.3), rot=(90, 0, 0), mat=chrome, verts=40, bevel=0.003)
        rim = K.cylinder(f'wc_spoke_{sy}', 0.015, 0.5, loc=(-0.1, sy * 0.28, 0.3), rot=(0, 30, 0), mat=chrome, verts=8, bevel=0)
        rim2 = K.cylinder(f'wc_spoke2_{sy}', 0.015, 0.5, loc=(-0.1, sy * 0.28, 0.3), rot=(0, -30, 0), mat=chrome, verts=8, bevel=0)
        rim3 = K.cylinder(f'wc_spoke3_{sy}', 0.015, 0.5, loc=(-0.1, sy * 0.28, 0.3), rot=(0, 90, 0), mat=chrome, verts=8, bevel=0)
        ww = join([w, hub, rim, rim2, rim3], f'wc_wheel_{"L" if sy > 0 else "R"}'); K.make_dynamic(ww)
    return ch
wheelchair()
# park the wheelchair (rest pose) out of view by the entrance; shots key it
for o in [bpy.data.objects[n] for n in ('wheelchair', 'wc_wheel_L', 'wc_wheel_R')]:
    o.location.x += 2.2; o.location.y -= 3.8

K.light('lobby_key', 'SPOT', loc=(0.3, -2.0, 2.7), target=(0.0, -0.8, 0.0), power=300, color=(1.0, 0.80, 0.55), radius=0.25, spot_deg=120, blend=0.6, mode='mask')
K.light('cab_light', 'SPOT', loc=(0.0, 0.95, 2.35), target=(0.0, 0.95, 0.0), power=200, color=(1.0, 0.80, 0.52), radius=0.3, spot_deg=150, blend=0.8, mode='mask')
K.light('sun', 'SUN', rot=(62, 0, -15), power=3.0, color=(1.0, 0.88, 0.70), radius=1.0, mode='mask')
K.probe('lobby', loc=(0, -2.2, 1.4), box_min=(-3.0, -4.5, 0), box_max=(3.0, 0.0, 2.75))
K.probe('cab', loc=(0, 0.95, 1.3), box_min=(-1.0, 0.15, 0), box_max=(1.0, 1.75, 2.4))
K.save(__file__)
