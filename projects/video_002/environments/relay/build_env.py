"""video_002 / relay: macro set of Mark II Panel F, relays 61-81 at true scale (3 rows x 7), the moth jammed between the
contact springs of Relay #70. Panel face at y = 0, relays stick out toward -y. Relay #70 centre (x 0, z 1.25).
Story assets (DYNAMIC): moth_relay (moth), tweezers. Lit by a warm inspection lamp + cool room fill."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bmesh, bpy
from assets import moth, tweezers
TEX = os.path.join(HERE, '../_shared/tex')

K.new_scene(world_color=(0.10, 0.11, 0.12), world_strength=0.5)
enamel = K.mat_pbr('enamel', lib='paint_enamel_grey_01', tile=0.8)
plate_m = K.mat_pbr('panel_plate', color=(0.09, 0.095, 0.095), rough=0.6)
bakelite = K.mat_pbr('bakelite', color=(0.045, 0.03, 0.022), rough=0.3)
copper = K.mat_pbr('coil_copper', color=(0.74, 0.37, 0.17), rough=0.28, metal=1.0)
steel = K.mat_pbr('relay_steel', color=(0.60, 0.61, 0.62), rough=0.32, metal=1.0)
silver = K.mat_pbr('contact_silver', color=(0.88, 0.88, 0.89), rough=0.18, metal=1.0)
brass = K.mat_pbr('brass_screw', color=(0.75, 0.56, 0.26), rough=0.3, metal=1.0)
wires = [K.mat_pbr(f'wire_{n}', color=c, rough=0.75) for n, c in (('black', (0.05, 0.045, 0.04)), ('red', (0.45, 0.08, 0.06)), ('yellow', (0.58, 0.47, 0.14)), ('white', (0.70, 0.68, 0.62)), ('green', (0.10, 0.26, 0.12)))]
room = K.mat_pbr('room_dark', color=(0.16, 0.16, 0.15), rough=0.8)

K.box('panel_plate', (1.4, 0.02, 1.2), loc=(0, 0.01, 1.25), mat=plate_m, bevel=0, collide=False)
for sx in (-1, 1):
    K.box(f'panel_post_{sx}', (0.06, 0.62, 1.2), loc=(sx * 0.73, -0.29, 1.25), mat=enamel, bevel=0.006, collide=False)
K.box('panel_header', (1.52, 0.62, 0.16), loc=(0, -0.29, 1.93), mat=enamel, bevel=0.008, collide=False)
K.decal('panel_label', K.mat_image('plate_panel_f', os.path.join(TEX, 'plate_panel_f.png'), rough=0.35, metal=0.5), (0.36, 0.104), loc=(0, -0.6012, 1.93), rot=(90, 0, 0))
K.box('room_floor', (8, 8, 0.1), loc=(0, -3, -0.05), mat=room, collide=False, bevel=0)['no_lightmap'] = True
K.box('room_wall', (8, 0.1, 4), loc=(0, -4.5, 2), mat=room, collide=False, bevel=0)['no_lightmap'] = True


def ridged_coil(name, loc, r=0.016, L=0.055, n=44):
    prof = [(0, 0)]
    for k in range(n + 1):
        prof.append((r + (0.0009 if k % 2 else 0.0), k * L / n))
    prof.append((0, L))
    return K.lathe(name, prof, loc=loc, rot=(90, 0, 0), mat=copper, steps=28, collide=False)


def relay(num, x, z, detailed=True):
    p = []
    p.append(K.box(f'r{num}_base', (0.062, 0.012, 0.094), loc=(x, -0.006, z), mat=bakelite, bevel=0.002, collide=False))
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.append(K.cylinder(f'r{num}_screw_{sx}_{sz}', 0.0035, 0.004, loc=(x + sx * 0.024, -0.014, z + sz * 0.038), rot=(90, 0, 0), mat=brass, verts=10, bevel=0, collide=False))
    p.append(K.box(f'r{num}_yoke_v', (0.032, 0.004, 0.06), loc=(x, -0.014, z + 0.012), mat=steel, bevel=0.0006, collide=False))
    p.append(K.box(f'r{num}_yoke_h', (0.012, 0.066, 0.004), loc=(x, -0.049, z + 0.040), mat=steel, bevel=0.0006, collide=False))
    ridged_coil(f'r{num}_coil', (x, -0.018, z + 0.014))['no_lightmap'] = True   # 1200 ridge faces: probe/vv lit, keeps the atlas for the rest
    for yy in (-0.0175, -0.0745):
        p.append(K.cylinder(f'r{num}_flange_{yy}', 0.0195, 0.003, loc=(x, yy, z + 0.014), rot=(90, 0, 0), mat=bakelite, verts=24, bevel=0, collide=False))
    p.append(K.box(f'r{num}_armature', (0.03, 0.0035, 0.022), loc=(x, -0.081, z + 0.03), rot=(8, 0, 0), mat=steel, bevel=0.0006, collide=False))
    p.append(K.box(f'r{num}_spacer', (0.02, 0.022, 0.026), loc=(x, -0.023, z - 0.036), mat=bakelite, bevel=0.001, collide=False))
    for k in range(4):           # contact spring stack with silver rivets at the tips
        zz = z - 0.027 - k * 0.0062
        p.append(K.box(f'r{num}_spring_{k}', (0.011, 0.075, 0.0007), loc=(x, -0.07, zz), mat=steel, bevel=0, collide=False))
        p.append(K.cylinder(f'r{num}_rivet_{k}', 0.0019, 0.0016, loc=(x, -0.1, zz + (0.0011 if k % 2 == 0 else -0.0011)), mat=silver, verts=12, bevel=0, collide=False))
    if detailed:                 # wires from the terminals up into the harness rail above the row
        for k in range(4):
            m = wires[(num + k) % len(wires)]
            K.cylinder(f'r{num}_wire_{k}', 0.0013, 0.055, loc=(x - 0.012 + k * 0.008, -0.004, z + 0.075), mat=m, verts=6, bevel=0, collide=False)['no_lightmap'] = True
    return K.join(p, f'relay_{num}')


ROW_Z = (1.49, 1.25, 1.01)
num = 61
for r, z in enumerate(ROW_Z):
    for c in range(7):
        x = -0.54 + c * 0.18
        relay(num, x, z)
        K.decal(f'tag_{num}', K.mat_image(f'tag_mat_{num}', os.path.join(TEX, f'tag_{num}.png'), rough=0.5), (0.034, 0.02), loc=(x, -0.0215, z - 0.062), rot=(90, 0, 0))
        num += 1
    K.box(f'tag_rail_{r}', (1.36, 0.02, 0.026), loc=(0, -0.01, z - 0.062), mat=steel, bevel=0.002, collide=False)
    K.box(f'harness_{r}', (1.36, 0.03, 0.03), loc=(0, -0.016, z + 0.112), mat=wires[0], bevel=0.01, collide=False)
    for k in range(5):
        K.cylinder(f'harness_tie_{r}_{k}', 0.018, 0.006, loc=(-0.6 + k * 0.3, -0.016, z + 0.112), rot=(0, 90, 0), mat=wires[3], verts=12, bevel=0, collide=False)
# relay 70 sits at row 1 (middle), column 2 -> x = -0.18; move the numbering so #70 is the hero at x = -0.18, z = 1.25
HERO = (-0.18, -0.1, 1.25 - 0.027 - 1.5 * 0.0062)       # between springs 1 and 2 at the tips

moth('moth_relay', (HERO[0] + 0.004, HERO[1] - 0.008, HERO[2] + 0.002), spread=0.72)
bpy.data.objects['moth_relay'].rotation_euler = (math.radians(-28), math.radians(10), math.radians(15))   # jammed, tilted, head into the gap
tweezers('tweezers', (0.6, -0.6, 0.6))      # parked out of view; shots attach it to the hand
K.light('inspection_lamp', 'SPOT', loc=(0.45, -0.75, 1.75), target=(-0.18, -0.05, 1.22), power=60, color=(1.0, 0.80, 0.55), radius=0.05, spot_deg=55, blend=0.6, mode='mask')
K.light('room_fill', 'AREA', loc=(-0.6, -1.4, 1.6), rot=(70, 0, -25), power=40, color=(0.75, 0.85, 1.0), size=1.5, mode='baked')
K.light('top_bounce', 'AREA', loc=(0.0, -0.35, 2.3), rot=(0, 0, 0), power=12, color=(1.0, 0.92, 0.82), size=1.2, mode='baked')
K.probe('panel', loc=(-0.18, -0.25, 1.25), box_min=(-0.7, -0.6, 0.6), box_max=(0.7, 0.0, 2.0))
K.save(__file__)
