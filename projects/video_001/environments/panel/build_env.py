"""video_001 / panel: macro set of the cab operating panel and the wall cavity behind it (cutaway view for "dummy switch"
and "unplugged the wiring"). Faceplate faces -Y (cab side, camera y < 0); cavity / hoistway at y > 0."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bmesh, bpy
from mathutils import Vector
from panel import build_panel, join, FLOOR_ROWS
TEX = os.path.join(HERE, '../_shared/tex')

K.new_scene(world_color=(0.05, 0.05, 0.06), world_strength=0.3)
steel = K.mat_pbr('steel', lib='steel_brushed_01', tile=0.6)
walnut = K.mat_pbr('walnut', lib='wood_walnut_01', tile=1.0)
encl = K.mat_pbr('enclosure', color=(0.42, 0.44, 0.45), rough=0.45, metal=1.0)
concrete = K.mat_pbr('shaft_concrete', lib='plaster_painted_01', tile=1.0)
blackp = K.mat_pbr('switch_black', color=(0.025, 0.025, 0.028), rough=0.35)
tin = K.mat_pbr('terminal', color=(0.82, 0.80, 0.74), rough=0.25, metal=1.0)
pcb = K.mat_pbr('terminal_block', color=(0.06, 0.32, 0.15), rough=0.5)
WIRE = {c: K.mat_pbr(f'wire_{c}', color=v, rough=0.45) for c, v in dict(red=(0.6, 0.05, 0.04), blue=(0.05, 0.15, 0.6), yellow=(0.75, 0.6, 0.05), black=(0.02, 0.02, 0.02), white=(0.8, 0.8, 0.78), green=(0.05, 0.4, 0.12)).items()}
rail = K.mat_pbr('guide_rail', color=(0.30, 0.30, 0.31), rough=0.4, metal=1.0)
led = K.mat_emit('cab_led', color=(1.0, 0.97, 0.92), strength=6.0)

# cab front wall section (steel) with the operating panel; opening behind the faceplate shows the cavity
wall = K.box('cab_wall', (1.4, 0.03, 2.4), loc=(0.25, 0.015, 1.2), mat=steel, collide=False, bevel=0)
K.cut(wall, K.box('cut_panel', (0.2, 0.2, 0.86), loc=(0, 0.015, 1.27), bevel=0))
K.box('door_edge', (0.06, 0.06, 2.2), loc=(-0.42, -0.03, 1.1), mat=steel, bevel=0.004)        # door jamb at the left of frame
K.box('rubber_edge', (0.012, 0.02, 2.2), loc=(-0.452, -0.05, 1.1), mat=blackp, bevel=0, collide=False)
K.box('side_walnut', (0.6, 0.012, 1.1), loc=(0.62, -0.006, 1.45), mat=walnut, bevel=0.003, collide=False)
K.box('cab_floor', (2.0, 2.0, 0.05), loc=(0.2, -1.0, -0.025), mat=K.mat_pbr('granite', color=(0.05, 0.05, 0.055), rough=0.22), collide=False, bevel=0)
K.box('cab_ceiling', (2.0, 2.0, 0.05), loc=(0.2, -1.0, 2.425), mat=K.mat_pbr('ceil', color=(0.82, 0.82, 0.8), rough=0.9), collide=False, bevel=0)
K.box('cab_led', (0.9, 1.1, 0.02), loc=(0.0, -0.9, 2.39), mat=led, collide=False, bevel=0)
build_panel('mp', origin=(0, -0.006, 1.27), rotz=0, style='modern')
# enclosure behind the faceplate (open at the back = cutaway)
for nm, size, loc in (('encl_top', (0.24, 0.09, 0.006), (0, 0.045, 1.27 + 0.472)), ('encl_bot', (0.24, 0.09, 0.006), (0, 0.045, 1.27 - 0.472)),
                      ('encl_l', (0.006, 0.09, 0.95), (-0.117, 0.045, 1.27)), ('encl_r', (0.006, 0.09, 0.95), (0.117, 0.045, 1.27))):
    K.box(nm, size, loc=loc, mat=encl, bevel=0.001, collide=False)
# switch bodies behind every button + terminal tabs
zs = [0.28 - i * 0.062 for i in range(6)]
pos = [(x, z) for z in zs for x in (-0.048, 0.048)] + [(-0.048, -0.15), (0.048, -0.15), (-0.048, -0.225)]
for i, (x, z) in enumerate(pos):
    K.cylinder(f'sw_body_{i}', 0.013, 0.028, loc=(x, 0.02, 1.27 + z), rot=(90, 0, 0), mat=blackp, verts=20, bevel=0.0015, collide=False)
    for dz in (-0.006, 0.006):
        K.box(f'sw_tab_{i}_{dz}', (0.006, 0.012, 0.002), loc=(x, 0.04, 1.27 + z + dz), mat=tin, bevel=0, collide=False)

def wire(name, pts, color, r=0.0016):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 2; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new(name, cu); ob.data.materials.append(WIRE[color]); K.coll('STATIC').objects.link(ob); ob['collide'] = False
    return ob
# harness: every switch wired to the bundle on the right, down to the terminal block — except DOOR CLOSE (index 13)
cols = ['red', 'blue', 'yellow', 'white', 'black', 'green']
hx = 0.085
for i, (x, z) in enumerate(pos):
    if i == 13:
        continue
    for k, dz in enumerate((-0.006, 0.006)):
        z0 = 1.27 + z + dz; c = cols[(i + k) % len(cols)]
        wire(f'w_{i}_{k}', [(x, 0.046, z0), (x + 0.02, 0.055, z0 - 0.004), (hx + 0.004 * k, 0.06, z0 - 0.015), (hx + 0.004 * k, 0.062, 1.27 - 0.36)], c)
K.box('term_block', (0.16, 0.02, 0.05), loc=(0.02, 0.055, 1.27 - 0.40), mat=pcb, bevel=0.002, collide=False)
for k in range(10):
    K.box(f'term_screw_{k}', (0.008, 0.006, 0.008), loc=(-0.05 + k * 0.016, 0.068, 1.27 - 0.40), mat=tin, bevel=0, collide=False)
K.cylinder('harness_tie', 0.012, 0.01, loc=(hx, 0.062, 1.27 - 0.2), mat=WIRE['black'], verts=12, collide=False)
# DOOR CLOSE: plug + pigtail, DYNAMIC; origin = pivot where the pigtail leaves the harness (shots swing it free)
x13, z13 = pos[13][0], 1.27 + pos[13][1]
plug = K.box('dc_plug', (0.018, 0.012, 0.022), loc=(x13, 0.049, z13), mat=K.mat_pbr('plug_white', color=(0.85, 0.84, 0.80), rough=0.4), bevel=0.0015, collide=False)
pig = []
for k, c in enumerate(('red', 'black')):
    w = wire(f'dc_wire_{k}', [(x13 - 0.003 + 0.006 * k, 0.055, z13), (x13 + 0.01, 0.07, z13 - 0.03), (hx - 0.012, 0.075, z13 - 0.09)], c, 0.0018)
    bpy.context.view_layer.objects.active = w; w.select_set(True); bpy.ops.object.convert(target='MESH'); pig.append(w)
tag = K.decal('dc_tag', K.mat_image('tag_mat', os.path.join(TEX, 'tag_nc.png'), rough=0.6), (0.06, 0.015), loc=(x13 + 0.004, 0.066, z13 - 0.045), rot=(90, 0, 180))
conn = join([plug] + pig + [tag], 'dc_connector')
bpy.context.scene.cursor.location = (hx - 0.012, 0.075, z13 - 0.09)
bpy.ops.object.select_all(action='DESELECT'); conn.select_set(True); bpy.context.view_layer.objects.active = conn; bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
K.make_dynamic(conn)
# hoistway beyond: concrete wall + guide rail + brackets
K.box('shaft_wall', (3.0, 0.2, 3.0), loc=(0.2, 0.9, 1.3), mat=concrete, collide=False, bevel=0)
K.box('guide_rail', (0.09, 0.06, 3.0), loc=(0.55, 0.75, 1.3), mat=rail, bevel=0.004, collide=False)
for z in (0.4, 1.4, 2.4):
    K.box(f'rail_bracket_{z}', (0.2, 0.15, 0.03), loc=(0.55, 0.82, z), mat=rail, bevel=0.003, collide=False)
K.box('cab_frame_beam', (0.08, 0.08, 2.4), loc=(0.17, 0.1, 1.2), mat=encl, bevel=0.003, collide=False)
K.light('cab_light', 'SPOT', loc=(0.0, -0.9, 2.35), target=(0.0, 0.0, 1.2), power=220, color=(1.0, 0.97, 0.92), radius=0.35, spot_deg=120, blend=0.8, mode='mask')
K.light('work_light', 'SPOT', loc=(0.35, 0.55, 1.75), target=(0.0, 0.03, 1.2), power=26, color=(0.75, 0.85, 1.0), radius=0.05, spot_deg=60, blend=0.4, mode='mask')
K.light('fill_cab', 'AREA', loc=(-0.6, -1.2, 1.5), rot=(90, 0, -30), power=40, size=1.0, color=(1.0, 0.95, 0.9), mode='baked')
K.probe('front', loc=(0.0, -0.5, 1.3), box_min=(-0.8, -2.0, 0), box_max=(1.2, 0.0, 2.4))
K.probe('cavity', loc=(0.0, 0.4, 1.3), box_min=(-1.3, 0.03, 0), box_max=(1.7, 0.8, 2.8))
K.save(__file__)
