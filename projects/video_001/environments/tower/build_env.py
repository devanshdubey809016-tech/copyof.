"""video_001 / tower: present-day office tower — elevator lobby, corridor to a window, hero elevator with a detailed cab.
Blender Z-up metres. Lobby y < 0, cab y > 0.15, corridor y < -3.6. Hero door centre x = -0.9."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bmesh, bpy
from panel import build_panel
TEX = os.path.join(HERE, '../_shared/tex')

K.new_scene(world_color=(0.42, 0.56, 0.80), world_strength=0.9)
terrazzo = K.mat_pbr('terrazzo', lib='stone_terrazzo_01', tile=1.2)
walnut = K.mat_pbr('walnut', lib='wood_walnut_01', tile=1.0)
steel = K.mat_pbr('steel', lib='steel_brushed_01', tile=0.6)
plaster = K.mat_pbr('plaster', lib='plaster_painted_01', tile=1.5)
carpet = K.mat_pbr('carpet', lib='carpet_loop_charcoal_01', tile=0.5)
ceiling = K.mat_pbr('ceiling_white', color=(0.82, 0.82, 0.80), rough=0.9)
granite = K.mat_pbr('cab_granite', color=(0.05, 0.05, 0.055), rough=0.22)
black = K.mat_pbr('black_trim', color=(0.03, 0.03, 0.035), rough=0.45)
rubber = K.mat_pbr('rubber', color=(0.02, 0.02, 0.02), rough=0.8)
doorwood = K.mat_pbr('office_door', lib='wood_walnut_01', tile=1.0)
skin_bld = K.mat_pbr('far_building', color=(0.36, 0.40, 0.46), rough=0.7)
skin_bld2 = K.mat_pbr('far_building2', color=(0.52, 0.50, 0.47), rough=0.7)
pot = K.mat_pbr('planter', color=(0.12, 0.12, 0.13), rough=0.5)
leaf = K.mat_pbr('leaf', color=(0.10, 0.28, 0.08), rough=0.6)
fabric = K.mat_pbr('bench_fabric', color=(0.12, 0.22, 0.30), rough=0.9)
pane = K.mat_glass('window_glass', rough=0.01, style='thin')
led = K.mat_emit('led_panel', color=(1.0, 0.97, 0.92), strength=6.0)
downlight = K.mat_emit('downlight', color=(1.0, 0.9, 0.75), strength=8.0)

# ---------------------------------------------------------------- lobby shell
K.box('lobby_floor', (6.0, 3.6, 0.1), loc=(0, -1.8, -0.05), mat=terrazzo, collide=False, bevel=0)
K.box('lobby_ceiling', (6.0, 3.6, 0.1), loc=(0, -1.8, 2.95), mat=ceiling, collide=False, bevel=0)
for sx in (-1, 1):
    K.box(f'lobby_wall_{sx}', (0.15, 3.6, 2.9), loc=(sx * 3.075, -1.8, 1.45), mat=plaster, collide=False, bevel=0)
    K.box(f'lobby_wainscot_{sx}', (0.02, 3.6, 1.0), loc=(sx * 2.99, -1.8, 0.5), mat=walnut, collide=False, bevel=0.002)
    K.box(f'lobby_wainscot_cap_{sx}', (0.035, 3.6, 0.03), loc=(sx * 2.985, -1.8, 1.0), mat=steel, collide=False, bevel=0.002)
fw = K.box('lobby_front_wall', (6.3, 0.15, 2.9), loc=(0, -3.675, 1.45), mat=plaster, collide=False, bevel=0)
K.cut(fw, K.box('cut_corr', (2.2, 0.6, 2.6), loc=(-0.9, -3.675, 1.3), bevel=0))
# elevator wall: core + walnut cladding (lobby) + steel lining (cab)
core = K.box('elev_wall', (6.3, 0.15, 2.9), loc=(0, 0.075, 1.45), mat=plaster, collide=False, bevel=0)
K.cut(core, K.box('cut_a', (1.1, 0.6, 2.2), loc=(-0.9, 0.075, 1.1), bevel=0)); K.cut(core, K.box('cut_b', (1.1, 0.6, 2.2), loc=(1.3, 0.075, 1.1), bevel=0))
cl = K.box('elev_cladding', (6.0, 0.02, 2.9), loc=(0, -0.01, 1.45), mat=walnut, collide=False, bevel=0)
K.cut(cl, K.box('cut_ca', (1.3, 0.2, 2.4), loc=(-0.9, -0.01, 1.2), bevel=0)); K.cut(cl, K.box('cut_cb', (1.3, 0.2, 2.4), loc=(1.3, -0.01, 1.2), bevel=0))
for cx in (-0.9, 1.3):            # steel portals around both openings
    for sx in (-1, 1):
        K.box(f'jamb_{cx}_{sx}', (0.1, 0.045, 2.2), loc=(cx + sx * 0.6, -0.0225, 1.1), mat=steel, bevel=0.004)
    K.box(f'head_{cx}', (1.3, 0.045, 0.1), loc=(cx, -0.0225, 2.25), mat=steel, bevel=0.004)
    K.box(f'sill_{cx}', (1.1, 0.2, 0.01), loc=(cx, 0.05, 0.005), mat=steel, collide=False, bevel=0.001)
    K.box(f'display_{cx}', (0.3, 0.02, 0.1), loc=(cx, -0.03, 2.48), mat=black, bevel=0.003, collide=False)
K.decal('lobby_digit_A', K.mat_image('lobby_digit', os.path.join(TEX, 'floor_1.png'), emissive=3.0), (0.08, 0.08), loc=(-0.9, -0.041, 2.48), coll_name='STATIC')
K.decal('lobby_arrow_A', K.mat_image('lobby_arrow', os.path.join(TEX, 'arrow_up.png'), emissive=2.0), (0.06, 0.06), loc=(-0.98, -0.041, 2.48), coll_name='STATIC')
# elevator B: closed doors
for sx in (-1, 1):
    K.box(f'doorB_{sx}', (0.548, 0.03, 2.2), loc=(1.3 + sx * 0.276, 0.075, 1.1), mat=steel, bevel=0.002)
# call buttons between the elevators
K.box('call_plate', (0.1, 0.012, 0.24), loc=(0.2, -0.026, 1.08), mat=steel, bevel=0.002, collide=False)
K.cylinder('call_up', 0.017, 0.006, loc=(0.2, -0.034, 1.13), rot=(90, 0, 0), mat=K.mat_emit('call_glow', color=(0.55, 0.75, 1.0), strength=1.5), verts=24, bevel=0, collide=False)
K.cylinder('call_dn', 0.017, 0.006, loc=(0.2, -0.034, 1.03), rot=(90, 0, 0), mat=steel, verts=24, bevel=0.001, collide=False)
K.decal('sign_elev', K.mat_image('sign_elev_mat', os.path.join(TEX, 'sign_elevators.png'), rough=0.5), (0.8, 0.2), loc=(0.2, -0.022, 2.62))
# lobby ceiling lights (emissive cans; light itself baked) + key spot for character shadows
for x in (-2.0, 0.2, 2.2):
    for y in (-1.0, -2.6):
        K.cylinder(f'can_{x}_{y}', 0.09, 0.02, loc=(x, y, 2.895), mat=downlight, verts=24, bevel=0, collide=False)
        K.light(f'can_light_{x}_{y}', 'AREA', loc=(x, y, 2.86), power=22, color=(1.0, 0.86, 0.68), size=0.18, mode='baked')
K.light('lobby_key', 'SPOT', loc=(-0.4, -2.2, 2.85), target=(-0.6, -1.4, 0.0), power=300, color=(1.0, 0.88, 0.72), radius=0.25, spot_deg=120, blend=0.6, mode='mask')
# furniture: bench, planter, bin, framed art
K.box('bench_seat', (1.4, 0.45, 0.08), loc=(2.35, -2.2, 0.45), rot=(0, 0, 90), mat=fabric, bevel=0.02)
for dy in (-0.6, 0.6):
    K.box(f'bench_leg_{dy}', (0.06, 0.4, 0.41), loc=(2.35, -2.2 + dy, 0.205), mat=steel, bevel=0.005)
K.lathe('planter_pot', [(0.0, 0.0), (0.2, 0.0), (0.24, 0.55), (0.22, 0.55), (0.18, 0.04), (0.0, 0.04)], loc=(2.55, -0.55, 0), mat=pot, thickness=0.0)
for i, (dx, dy, dz, r) in enumerate([(0, 0, 0.9, 0.24), (0.12, 0.05, 1.15, 0.2), (-0.1, -0.06, 1.2, 0.18), (0.02, 0.1, 1.42, 0.16), (-0.05, -0.1, 0.72, 0.2)]):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    for v in bm.verts:
        v.co *= 1.0 + 0.18 * math.sin(v.co.x * 23 + i) * math.sin(v.co.y * 17) * math.sin(v.co.z * 19)
    K.from_bmesh(f'plant_{i}', bm, leaf, loc=(2.55 + dx, -0.55 + dy, dz), smooth=True)
K.cylinder('plant_stem', 0.02, 0.6, loc=(2.55, -0.55, 0.75), mat=K.mat_pbr('stem', color=(0.15, 0.1, 0.06), rough=0.8), verts=8)
K.lathe('bin', [(0.0, 0.0), (0.15, 0.0), (0.17, 0.62), (0.155, 0.62), (0.135, 0.02), (0.0, 0.02)], loc=(0.7, -0.35, 0), mat=steel)
K.box('art_frame', (0.04, 1.2, 0.8), loc=(2.97, -1.6, 1.65), mat=black, bevel=0.004, collide=False)
K.box('art_canvas', (0.01, 1.1, 0.7), loc=(2.948, -1.6, 1.65), mat=K.mat_pbr('art', color=(0.75, 0.45, 0.2), rough=0.8), bevel=0, collide=False)
K.box('art_stripe', (0.006, 1.1, 0.12), loc=(2.944, -1.6, 1.55), mat=K.mat_pbr('art2', color=(0.1, 0.25, 0.4), rough=0.8), bevel=0, collide=False)

# ---------------------------------------------------------------- corridor to the window
K.box('corr_floor', (2.2, 10.4, 0.1), loc=(-0.9, -8.8, -0.05), mat=carpet, collide=False, bevel=0)
K.box('corr_ceiling', (2.2, 10.25, 0.1), loc=(-0.9, -8.875, 2.65), mat=ceiling, collide=False, bevel=0)
for sx in (-1, 1):
    w = K.box(f'corr_wall_{sx}', (0.15, 10.25, 2.6), loc=(-0.9 + sx * 1.175, -8.875, 1.3), mat=plaster, collide=False, bevel=0)
    K.box(f'corr_base_{sx}', (0.015, 10.25, 0.1), loc=(-0.9 + sx * 1.093, -8.875, 0.05), mat=black, collide=False, bevel=0)
    for j, y in enumerate((-5.6, -8.6, -11.6)):
        K.box(f'office_door_{sx}_{j}', (0.04, 0.92, 2.1), loc=(-0.9 + sx * 1.08, y, 1.05), mat=doorwood, bevel=0.004, collide=False)
        for dy in (-1, 1):
            K.box(f'door_frame_{sx}_{j}_{dy}', (0.06, 0.05, 2.15), loc=(-0.9 + sx * 1.085, y + dy * 0.485, 1.075), mat=steel, bevel=0.003, collide=False)
        K.box(f'door_head_{sx}_{j}', (0.056, 1.01, 0.05), loc=(-0.9 + sx * 1.085, y, 2.15), mat=steel, bevel=0.003, collide=False)
        K.cylinder(f'door_handle_{sx}_{j}', 0.012, 0.12, loc=(-0.9 + sx * 1.05, y + 0.36, 1.0), rot=(0, 90, 0), mat=steel, verts=12, collide=False)
for j, y in enumerate((-5.0, -7.8, -10.6, -13.2)):
    K.box(f'corr_light_{j}', (0.3, 1.2, 0.02), loc=(-0.9, y, 2.595), mat=led, bevel=0, collide=False)
    K.light(f'corr_light_area_{j}', 'AREA', loc=(-0.9, y, 2.57), power=70, color=(1.0, 0.95, 0.88), size=0.6, mode='baked')
ew = K.box('corr_end_wall', (2.5, 0.15, 2.7), loc=(-0.9, -14.075, 1.35), mat=plaster, collide=False, bevel=0)
K.cut(ew, K.box('cut_win', (1.5, 0.6, 1.7), loc=(-0.9, -14.075, 1.45), bevel=0))
K.box('window_pane', (1.5, 0.01, 1.7), loc=(-0.9, -14.1, 1.45), mat=pane, collide=False, bevel=0)
for dx in (-0.75, 0.0, 0.75):
    K.box(f'mullion_{dx}', (0.04, 0.08, 1.7), loc=(-0.9 + dx, -14.1, 1.45), mat=black, collide=False, bevel=0.002)
for dz in (0.6, 2.3):
    K.box(f'transom_{dz}', (1.54, 0.076, 0.04), loc=(-0.9, -14.1, dz), mat=black, collide=False, bevel=0.002)
# skyline beyond the window (seen through glass), lit by sun + sky
for i, (x, y, w, d, h, m) in enumerate([(-8, -40, 9, 8, 40, skin_bld), (6, -55, 12, 10, 60, skin_bld2), (-22, -70, 14, 10, 55, skin_bld2), (20, -48, 10, 9, 35, skin_bld), (-1, -90, 18, 12, 80, skin_bld)]):
    K.box(f'tower_far_{i}', (w, d, h), loc=(x, y, h / 2 - 20), mat=m, collide=False, bevel=0)['no_lightmap'] = True   # far scenery: no atlas space
K.box('ground_far', (200, 200, 1), loc=(0, -80, -20.5), mat=K.mat_pbr('ground', color=(0.25, 0.26, 0.27), rough=0.9), collide=False, bevel=0)['no_lightmap'] = True

# ---------------------------------------------------------------- hero cab (x -1.95..0.15, y 0.15..1.85)
K.box('cab_floor', (2.1, 1.7, 0.05), loc=(-0.9, 1.0, -0.025), mat=granite, collide=False, bevel=0)
K.box('cab_ceiling', (2.1, 1.7, 0.05), loc=(-0.9, 1.0, 2.525), mat=ceiling, collide=False, bevel=0)
K.box('cab_led', (0.9, 1.1, 0.02), loc=(-0.9, 1.0, 2.49), mat=led, collide=False, bevel=0)
K.box('cab_back', (2.1, 0.03, 2.5), loc=(-0.9, 1.865, 1.25), mat=steel, collide=False, bevel=0)
for sx, x in ((-1, -1.965), (1, 0.165)):
    K.box(f'cab_side_{sx}', (0.03, 1.7, 2.5), loc=(x, 1.0, 1.25), mat=steel, collide=False, bevel=0)
    K.box(f'cab_side_panel_{sx}', (0.012, 1.3, 1.2), loc=(x - sx * 0.021, 1.0, 1.45), mat=walnut, collide=False, bevel=0.003)
K.box('cab_back_panel', (1.5, 0.012, 1.2), loc=(-0.9, 1.844, 1.45), mat=walnut, collide=False, bevel=0.003)
cf = K.box('cab_front', (2.1, 0.03, 2.5), loc=(-0.9, 0.165, 1.25), mat=steel, collide=False, bevel=0)
K.cut(cf, K.box('cut_cf', (1.1, 0.4, 2.2), loc=(-0.9, 0.165, 1.1), bevel=0))
rail = K.mat_pbr('rail', color=(0.75, 0.76, 0.78), rough=0.2, metal=1.0)
K.cylinder('rail_back', 0.018, 1.8, loc=(-0.9, 1.79, 0.92), rot=(0, 90, 0), mat=rail, verts=16)
for sx, x in ((-1, -1.89), (1, 0.09)):
    K.cylinder(f'rail_side_{sx}', 0.018, 1.3, loc=(x, 1.05, 0.92), rot=(90, 0, 0), mat=rail, verts=16)
# kick plates along the walls (no surface may share a plane with another: coplanar faces z-fight in Three.js)
for nm, sz, lc in (('kick_L', (0.008, 1.67, 0.08), (-1.946, 1.015, 0.04)), ('kick_R', (0.008, 1.67, 0.08), (0.146, 1.015, 0.04)),
                   ('kick_back', (2.084, 0.008, 0.08), (-0.9, 1.846, 0.04)), ('kick_fl', (0.492, 0.008, 0.08), (-1.696, 0.184, 0.04)), ('kick_fr', (0.492, 0.008, 0.08), (-0.104, 0.184, 0.04))):
    K.box(nm, sz, loc=lc, mat=black, collide=False, bevel=0)
build_panel('cab', origin=(-0.12, 0.186, 1.27), rotz=180, style='modern')
# hero doors (DYNAMIC, rest = open; closed: L at x -1.175, R at x -0.625)
for nm, x in (('doorA_L', -1.175 - 0.555), ('doorA_R', -0.625 + 0.555)):
    d = K.box(nm, (0.55, 0.03, 2.2), loc=(x, 0.075, 1.1), mat=steel, bevel=0.002)
    K.make_dynamic(d)
K.light('cab_light', 'SPOT', loc=(-0.9, 1.0, 2.45), target=(-0.9, 1.0, 0.0), power=300, color=(1.0, 0.97, 0.92), radius=0.35, spot_deg=150, blend=0.8, mode='mask')
K.light('sun', 'SUN', rot=(58, 0, 8), power=3.5, color=(1.0, 0.92, 0.80), radius=1.0, mode='mask')
K.probe('lobby', loc=(-0.9, -1.8, 1.5), box_min=(-3.0, -3.6, 0), box_max=(3.0, 0.0, 2.9))
K.probe('cab', loc=(-0.9, 1.0, 1.4), box_min=(-1.95, 0.15, 0), box_max=(0.15, 1.85, 2.5))
K.probe('corridor', loc=(-0.9, -8.8, 1.4), box_min=(-2.0, -14.0, 0), box_max=(0.2, -3.6, 2.6))
K.save(__file__)
