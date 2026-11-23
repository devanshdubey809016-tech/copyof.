"""video_009 story props shared by the hangar and airfield (1940s USAAF ground equipment). All return lists of objects (STATIC unless coll)."""
import math


def drum(K, name, loc, mat, band, rot=0, coll='STATIC'):
    o = [K.cylinder(name, 0.29, 0.88, loc=(loc[0], loc[1], loc[2] + 0.44), mat=mat, verts=28, bevel=0.01, coll_name=coll)]
    for k, z in enumerate((0.3, 0.6)):
        o.append(K.cylinder(f'{name}_r{k}', 0.297, 0.03, loc=(loc[0], loc[1], loc[2] + z), mat=band, verts=28, bevel=0, coll_name=coll, collide=False))
    o.append(K.cylinder(f'{name}_cap', 0.03, 0.02, loc=(loc[0] + 0.15, loc[1], loc[2] + 0.89), mat=band, verts=10, bevel=0, coll_name=coll, collide=False))
    return o


def gas_cart(K, name, x, y, yaw, M, coll='STATIC'):
    """two-bottle oxy-acetylene cart: steel frame, two wheels, green oxygen + maroon acetylene bottles, gauges, hoses coiled on the handle."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    W = lambda lx, ly, z=0: (x + lx * c - ly * s, y + lx * s + ly * c, z)
    o = []
    o.append(K.box(f'{name}_base', (0.5, 0.42, 0.04), loc=W(0, 0, 0.12), rot=(0, 0, yaw), mat=M['steel_dk'], bevel=0.005, coll_name=coll))
    for k, ly in enumerate((-0.24, 0.24)):
        o.append(K.cylinder(f'{name}_wh{k}', 0.16, 0.05, loc=W(-0.12, ly, 0.16), rot=(90, 0, yaw), mat=M['rubber'], verts=20, bevel=0.01, coll_name=coll, collide=False))
        o.append(K.box(f'{name}_up{k}', (0.03, 0.03, 1.25), loc=W(-0.24, ly * 0.85, 0.75), rot=(0, -6, yaw), mat=M['steel_dk'], bevel=0, coll_name=coll, collide=False))
    o.append(K.cylinder(f'{name}_handle', 0.018, 0.5, loc=W(-0.3, 0, 1.36), rot=(90, 0, yaw), mat=M['steel_dk'], verts=10, bevel=0, coll_name=coll, collide=False))
    for k, (ly, col, h) in enumerate(((-0.11, M['oxy'], 1.38), (0.11, M['acet'], 1.12))):
        r = 0.11 if k == 0 else 0.13
        o.append(K.lathe(f'{name}_b{k}', [(r * 0.9, 0.0), (r, 0.03), (r, h - 0.2), (r * 0.75, h - 0.08), (0.03, h)], loc=W(0, ly, 0.14), mat=col, steps=24, coll_name=coll))
        o.append(K.cylinder(f'{name}_v{k}', 0.025, 0.08, loc=W(0, ly, 0.14 + h + 0.04), mat=M['brass'], verts=10, bevel=0, coll_name=coll, collide=False))
        o.append(K.cylinder(f'{name}_g{k}', 0.035, 0.02, loc=W(0.05, ly, 0.14 + h + 0.1), rot=(0, 90, yaw), mat=M['gauge'], verts=14, bevel=0, coll_name=coll, collide=False))
    for k in range(3):     # hose coil on the handle
        o.append(K.box(f'{name}_hz{k}', (0.02, 0.36, 0.02), loc=W(-0.3, 0, 1.1 - k * 0.05), rot=(0, 0, yaw), mat=M['rubber'], bevel=0.008, coll_name=coll, collide=False))
    return o


def work_stand(K, name, x, y, yaw, h, M, coll='STATIC'):
    """rolling maintenance stand: platform at height h with rail, ladder steps on one side, four castors."""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    W = lambda lx, ly, z=0: (x + lx * c - ly * s, y + lx * s + ly * c, z)
    o = [K.box(f'{name}_deck', (1.4, 1.0, 0.05), loc=W(0, 0, h), rot=(0, 0, yaw), mat=M['stand'], bevel=0.005, coll_name=coll)]
    for k, (lx, ly) in enumerate(((-0.65, -0.45), (0.65, -0.45), (-0.65, 0.45), (0.65, 0.45))):
        o.append(K.box(f'{name}_leg{k}', (0.05, 0.05, h - 0.1), loc=W(lx, ly, (h - 0.1) / 2 + 0.1), rot=(0, 0, yaw), mat=M['stand'], bevel=0, coll_name=coll, collide=False))
        o.append(K.cylinder(f'{name}_cas{k}', 0.05, 0.04, loc=W(lx, ly, 0.05), rot=(90, 0, yaw), mat=M['rubber'], verts=12, bevel=0, coll_name=coll, collide=False))
        o.append(K.box(f'{name}_post{k}', (0.035, 0.035, 0.95), loc=W(lx, ly, h + 0.5), rot=(0, 0, yaw), mat=M['stand'], bevel=0, coll_name=coll, collide=False))
    for ly in (-0.45, 0.45):
        o.append(K.box(f'{name}_rail{ly}', (1.29, 0.03, 0.03), loc=W(0, ly, h + 0.95), rot=(0, 0, yaw), mat=M['stand'], bevel=0, coll_name=coll, collide=False))
    o.append(K.box(f'{name}_brace', (1.3, 0.03, 0.03), loc=W(0, -0.45, h * 0.45), rot=(0, 0, yaw), mat=M['stand'], bevel=0, coll_name=coll, collide=False))
    n = max(2, int(h / 0.25))
    for k in range(n):      # ladder steps on the -x side
        z = h * (k + 0.5) / n
        o.append(K.box(f'{name}_step{k}', (0.22, 0.8, 0.03), loc=W(-0.8 - 0.22 * (n - 1 - k) * 0.5, 0, z), rot=(0, 0, yaw), mat=M['stand'], bevel=0, coll_name=coll, collide=False))
    return o


def toolchest(K, name, x, y, yaw, M, coll='STATIC'):
    o = [K.box(f'{name}_body', (0.7, 0.45, 0.9), loc=(x, y, 0.5), rot=(0, 0, yaw), mat=M['chest'], bevel=0.01, coll_name=coll)]
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for k in range(4):
        z = 0.2 + k * 0.2
        o.append(K.box(f'{name}_dr{k}', (0.6, 0.02, 0.02), loc=(x - 0.235 * s, y + 0.235 * c, z + 0.07), rot=(0, 0, yaw), mat=M['steel_lt'], bevel=0, coll_name=coll, collide=False))
    o.append(K.box(f'{name}_top', (0.72, 0.47, 0.18), loc=(x, y, 1.04), rot=(0, 0, yaw), mat=M['chest'], bevel=0.02, coll_name=coll))
    for k, lx in enumerate((-0.3, 0.3)):
        o.append(K.cylinder(f'{name}_cas{k}', 0.05, 0.04, loc=(x + lx * c, y + lx * s, 0.05), rot=(90, 0, yaw), mat=M['rubber'], verts=12, bevel=0, coll_name=coll, collide=False))
    return o


def radial_engine(K, name, loc, M, rot=(0, 0, 0), coll='STATIC'):
    """spare 9-cylinder radial on a stand (story object: 'the engines')."""
    x, y, z = loc; o = [K.cylinder(f'{name}_case', 0.32, 0.45, loc=(x, y, z), rot=(0, 90, rot[2]), mat=M['engine'], verts=28, bevel=0.01, coll_name=coll)]
    for k in range(9):
        a = 2 * math.pi * k / 9; d = 0.48
        cy, cz = math.cos(a) * d, math.sin(a) * d
        dx, dy = -math.sin(math.radians(rot[2])) * cy, math.cos(math.radians(rot[2])) * cy
        o.append(K.cylinder(f'{name}_cyl{k}', 0.11, 0.42, loc=(x + dx, y + dy, z + cz), rot=(math.degrees(a) - 90, 0, rot[2]), mat=M['fins'], verts=16, bevel=0.005, coll_name=coll, collide=False))
        o.append(K.cylinder(f'{name}_head{k}', 0.12, 0.1, loc=(x + dx * 1.45, y + dy * 1.45, z + cz * 1.45), rot=(math.degrees(a) - 90, 0, rot[2]), mat=M['engine'], verts=16, bevel=0.01, coll_name=coll, collide=False))
    o.append(K.cylinder(f'{name}_nose', 0.2, 0.35, loc=(x + 0.3 * math.cos(math.radians(rot[2])), y + 0.3 * math.sin(math.radians(rot[2])), z), rot=(0, 90, rot[2]), mat=M['engine'], verts=20, bevel=0.01, coll_name=coll, collide=False))
    o.append(K.box(f'{name}_stand', (0.8, 0.9, 0.06), loc=(x, y, 0.35), mat=M['stand'], bevel=0.005, coll_name=coll))
    for k, (lx, ly) in enumerate(((-0.35, -0.4), (0.35, -0.4), (-0.35, 0.4), (0.35, 0.4))):
        o.append(K.box(f'{name}_sl{k}', (0.05, 0.05, 0.35), loc=(x + lx, y + ly, 0.17), mat=M['stand'], bevel=0, coll_name=coll, collide=False))
    o.append(K.box(f'{name}_post', (0.12, 0.12, z - 0.38), loc=(x, y, 0.38 + (z - 0.38) / 2), mat=M['stand'], bevel=0, coll_name=coll, collide=False))
    return o
