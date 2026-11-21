"""video_003 major asset: 1904 open touring car (right-hand drive, red tonneau body, brass radiator and acetylene lamps,
wooden artillery wheels with pale natural-rubber tyres). Built in local car space: +X forward, Z up, origin on the ground
midway between the axles. DYNAMIC objects: car_body (joined, identity rest rotation) + car_wheel_fl/fr/rl/rr (origins on
their axle centres; spin about local Y). Seat points (car-local, for `sit`): driver (0.02, -0.31, 0.93), passenger
(0.02, 0.31, 0.93); floor (feet) z 0.66 at x 0.48."""
import math, bmesh, bpy
from mathutils import Vector

WHEEL_R = 0.43
AXLE_X = (1.08, -1.08)
TRACK_Y = 0.66
SEAT = {'driver': (0.02, -0.31, 0.93), 'passenger': (0.02, 0.31, 0.93)}
FEET = {'driver': (0.48, -0.30, 0.67), 'passenger': (0.48, 0.30, 0.67)}


def _arc_strip(K, name, cx, cz, r, a0, a1, half_w, mat, y0=0.0, steps=18, thick=0.012):
    bm = bmesh.new(); rows = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps); x, z = cx + r * math.cos(a), cz + r * math.sin(a)
        rows.append((bm.verts.new((x, y0 - half_w, z)), bm.verts.new((x, y0 + half_w, z))))
    for (a, b), (c, d) in zip(rows, rows[1:]):
        bm.faces.new((a, b, d, c))
    ob = K.from_bmesh(name, bm, mat, collide=False, smooth=True)
    md = ob.modifiers.new('shell', 'SOLIDIFY'); md.thickness = thick; md.offset = 0
    return ob


def _wheel(K, name, mats):
    tyre, wood, iron, brass = mats; parts = []
    prof = [(WHEEL_R - 0.045 + 0.045 * math.cos(2 * math.pi * i / 14), 0.045 * math.sin(2 * math.pi * i / 14)) for i in range(15)]
    parts.append(K.lathe(f'{name}_tyre', prof, mat=tyre, steps=40, collide=False, close_bottom=False))
    parts.append(K.lathe(f'{name}_felloe', [(WHEEL_R - 0.11, -0.03), (WHEEL_R - 0.085, -0.035), (WHEEL_R - 0.085, 0.035), (WHEEL_R - 0.11, 0.03), (WHEEL_R - 0.11, -0.03)], mat=wood, steps=36, collide=False, close_bottom=False))
    for k in range(12):
        a = 2 * math.pi * k / 12; rr = (WHEEL_R - 0.1 + 0.07) / 2
        parts.append(K.box(f'{name}_spoke{k}', (WHEEL_R - 0.17, 0.028, 0.04), loc=(rr * math.cos(a), rr * math.sin(a), 0), rot=(0, 0, math.degrees(a)), mat=wood, bevel=0.006, collide=False))
    parts.append(K.cylinder(f'{name}_hub', 0.075, 0.12, mat=iron, verts=20, collide=False))
    parts.append(K.cylinder(f'{name}_cap', 0.045, 0.16, mat=brass, verts=16, collide=False))
    ob = K.join(parts, name)
    ob.rotation_euler = (math.radians(90), 0, 0); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return ob


def build_car(K, loc=(0, 0, 0), yaw=0.0):
    red = K.mat_pbr('car_paint_red', color=(0.42, 0.035, 0.03), rough=0.32)
    black = K.mat_pbr('car_black_iron', color=(0.03, 0.03, 0.032), rough=0.45, metal=0.6)
    leather = K.mat_pbr('car_leather', color=(0.09, 0.05, 0.035), rough=0.55)
    brass = K.mat_pbr('car_brass', color=(0.78, 0.56, 0.24), rough=0.22, metal=1.0)
    wood = K.mat_pbr('car_wheel_wood', color=(0.56, 0.36, 0.18), rough=0.5)
    tyre = K.mat_pbr('car_tyre_natural', color=(0.62, 0.6, 0.55), rough=0.8)
    lens = K.mat_pbr('car_lamp_lens', color=(0.9, 0.86, 0.7), rough=0.1)
    board = K.mat_pbr('car_running_board', color=(0.16, 0.11, 0.07), rough=0.7)
    P = []
    # chassis
    for sy in (-1, 1):
        P.append(K.box(f'car_rail{sy}', (3.05, 0.06, 0.12), loc=(0.05, sy * 0.42, 0.56), mat=black, collide=False))
        for ax in AXLE_X:   # leaf springs
            P.append(K.box(f'car_spring{sy}{ax}', (0.7, 0.06, 0.04), loc=(ax, sy * 0.42, 0.49), mat=black, collide=False))
    for ax in AXLE_X:
        P.append(K.cylinder(f'car_axle{ax}', 0.03, 2 * TRACK_Y, loc=(ax, 0, WHEEL_R), rot=(90, 0, 0), mat=black, verts=12, collide=False))
    # tub: floor, sides, rear, dash (open interior for the seats)
    P.append(K.box('car_floor', (2.0, 1.16, 0.05), loc=(-0.28, 0, 0.635), mat=board, collide=False))
    for sy in (-1, 1):
        P.append(K.box(f'car_side{sy}', (2.02, 0.05, 0.44), loc=(-0.27, sy * 0.6, 0.87), mat=red, bevel=0.02, collide=False))
        P.append(K.box(f'car_sidetrim{sy}', (2.04, 0.07, 0.025), loc=(-0.27, sy * 0.6, 1.09), mat=leather, bevel=0.008, collide=False))
    P.append(K.cylinder('car_rear', 0.62, 0.44, loc=(-1.28, 0, 0.87), mat=red, verts=40, collide=False, bevel=0.01))   # rounded tonneau back
    P.append(K.box('car_rear_fill', (0.06, 1.2, 0.44), loc=(-1.25, 0, 0.87), mat=red, collide=False))
    P.append(K.box('car_dash', (0.05, 1.2, 0.52), loc=(0.72, 0, 0.91), mat=wood, bevel=0.01, collide=False))
    # seats
    for nm, x0, x1, top, back_h in (('front', -0.26, 0.28, 0.9, 1.4), ('rear', -1.18, -0.62, 0.94, 1.45)):
        P.append(K.box(f'car_seat_{nm}', (x1 - x0, 1.08, 0.12), loc=((x0 + x1) / 2, 0, top - 0.06), mat=leather, bevel=0.035, collide=False))
        P.append(K.box(f'car_back_{nm}', (0.12, 1.1, back_h - top), loc=(x0 - 0.04, 0, (top + back_h) / 2), rot=(0, -10, 0), mat=leather, bevel=0.045, collide=False))
        P.append(K.box(f'car_seatbase_{nm}', (x1 - x0, 1.1, top - 0.72), loc=((x0 + x1) / 2, 0, (top - 0.12 + 0.66) / 2), mat=red, collide=False))
    # hood + radiator + lamps
    P.append(K.box('car_hood', (0.66, 0.78, 0.36), loc=(1.06, 0, 0.83), mat=red, bevel=0.05, collide=False))
    for k in range(5):
        for sy in (-1, 1):
            P.append(K.box(f'car_louver{k}{sy}', (0.04, 0.006, 0.18), loc=(0.86 + k * 0.09, sy * 0.392, 0.84), mat=black, bevel=0, collide=False))
    P.append(K.box('car_radiator', (0.07, 0.84, 0.62), loc=(1.42, 0, 0.82), mat=brass, bevel=0.02, collide=False))
    P.append(K.box('car_radiator_core', (0.02, 0.68, 0.48), loc=(1.457, 0, 0.82), mat=K.mat_pbr('car_core', color=(0.08, 0.06, 0.04), rough=0.6), bevel=0, collide=False))
    P.append(K.cylinder('car_filler', 0.035, 0.06, loc=(1.42, 0, 1.15), mat=brass, verts=12, collide=False))
    for sy in (-1, 1):
        P.append(K.lathe(f'car_lamp{sy}', [(0.0, 0.0), (0.1, 0.0), (0.11, 0.05), (0.1, 0.16), (0.08, 0.2), (0.0, 0.2)], loc=(1.42, sy * 0.5, 1.0), rot=(0, 90, 0), mat=brass, steps=24, collide=False))
        P.append(K.cylinder(f'car_lens{sy}', 0.085, 0.01, loc=(1.625, sy * 0.5, 1.0), rot=(0, 90, 0), mat=lens, verts=24, collide=False))
        P.append(K.box(f'car_lampbar{sy}', (0.04, 0.04, 0.2), loc=(1.45, sy * 0.5, 0.88), mat=brass, collide=False))
        P.append(K.lathe(f'car_sidelamp{sy}', [(0.0, 0.0), (0.05, 0.0), (0.06, 0.1), (0.04, 0.16), (0.0, 0.17)], loc=(0.76, sy * 0.63, 1.0), mat=brass, steps=16, collide=False))
    # fenders + running boards
    for ax in AXLE_X:
        for sy in (-1, 1):
            P.append(_arc_strip(K, f'car_fender{ax}{sy}', ax, WHEEL_R, WHEEL_R + 0.07, 10 if ax > 0 else 20, 160 if ax > 0 else 170, 0.11, black, y0=sy * TRACK_Y))
    for sy in (-1, 1):
        P.append(K.box(f'car_board{sy}', (1.25, 0.22, 0.03), loc=(0.0, sy * 0.73, 0.44), mat=board, bevel=0.005, collide=False))
        P.append(K.box(f'car_boardedge{sy}', (1.25, 0.012, 0.035), loc=(0.0, sy * 0.84, 0.44), mat=brass, bevel=0.002, collide=False))
    # steering (right-hand drive), brake lever, bulb horn
    col0, col1 = Vector((0.66, -0.31, 0.68)), Vector((0.3, -0.31, 1.24)); d = col1 - col0
    P.append(K.cylinder('car_column', 0.022, d.length, loc=tuple((col0 + col1) / 2), rot=(0, -math.degrees(math.atan2(d.x, d.z)) * -1, 0), mat=black, verts=10, collide=False))
    P.append(K.lathe('car_steer', [(0.19 + 0.018 * math.cos(2 * math.pi * i / 10), 0.018 * math.sin(2 * math.pi * i / 10)) for i in range(11)], loc=tuple(col1), rot=(0, -32, 0), mat=wood, steps=32, collide=False, close_bottom=False))
    P.append(K.cylinder('car_steer_hub', 0.03, 0.05, loc=tuple(col1), rot=(0, -32, 0), mat=brass, verts=12, collide=False))
    P.append(K.box('car_brake', (0.03, 0.03, 0.5), loc=(0.3, -0.66, 0.95), rot=(0, 12, 0), mat=black, collide=False))
    P.append(K.cylinder('car_horn', 0.018, 0.5, loc=(0.75, -0.69, 1.02), rot=(0, 80, 0), mat=brass, verts=10, collide=False, r2=0.06))
    P.append(K.lathe('car_horn_bulb', [(0, 0), (0.04, 0.02), (0.045, 0.06), (0.02, 0.1), (0, 0.1)], loc=(0.5, -0.69, 0.98), rot=(0, 90, 0), mat=K.mat_pbr('car_bulb', color=(0.08, 0.06, 0.05), rough=0.6), steps=12, collide=False))
    body = K.join(P, 'car_body', origin=(0, 0, 0))
    wheels = []
    for nm, ax, sy in (('fl', AXLE_X[0], -1), ('fr', AXLE_X[0], 1), ('rl', AXLE_X[1], -1), ('rr', AXLE_X[1], 1)):
        w = _wheel(K, f'car_wheel_{nm}', (tyre, wood, black, brass)); w.location = (ax, sy * TRACK_Y, WHEEL_R); wheels.append(w)
    # place the whole car
    cy, sy_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for o in [body] + wheels:
        x, y, z = o.location; o.location = (loc[0] + x * cy - y * sy_, loc[1] + x * sy_ + y * cy, loc[2] + z); o.rotation_euler = (0, 0, math.radians(yaw))
        if o is not body:
            bpy.ops.object.select_all(action='DESELECT')
        K.make_dynamic(o); o['collide'] = False
    for c in list(body.users_collection):
        if c.name == 'STATIC': c.objects.unlink(body)
    for w in wheels:
        for c in list(w.users_collection):
            if c.name == 'STATIC': c.objects.unlink(w)
    return body, wheels
