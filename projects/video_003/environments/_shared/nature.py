"""video_003 rural 1904 Missouri set pieces (procedural, seeded): broadleaf trees, dry grass tufts, rocks, post-and-rail
fences, telegraph poles with wires, rolling far hills and tree lines. Everything joins into few objects (atlas-friendly)."""
import math, random, bmesh, bpy
from mathutils import Vector, noise


def _blob(bm, c, r, seed, squash=0.8, sub=2, rough=0.22):
    res = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in res['verts']:
        p = v.co.copy(); n = noise.noise(p * (2.2 / r) + Vector((seed, seed * 1.7, seed * 0.3)))
        v.co = Vector((p.x, p.y, p.z * squash)) * (1 + rough * n) + Vector(c)


def _organic(ob, voxel=0.16, smooth_iter=6):
    """fuse overlapping lobes into one continuous smooth foliage mass (voxel remesh + smooth, applied): no internal
    intersection creases / dark seams that made canopies look like broken shards (video_003 user note)."""
    r = ob.modifiers.new('remesh', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel; r.use_smooth_shade = True
    sm = ob.modifiers.new('smooth', 'SMOOTH'); sm.factor = 0.6; sm.iterations = smooth_iter
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data; mats = list(old.materials); ob.modifiers.clear(); ob.data = me
    for m in mats:
        if m.name not in [x.name for x in me.materials]: me.materials.append(m)
    for pg in me.polygons: pg.use_smooth = True
    bpy.data.meshes.remove(old)


def tree(K, name, loc, h=7.0, spread=3.2, seed=1, leaf=None, bark=None, blobs=11):
    r = random.Random(seed); x0, y0 = loc[0], loc[1]; parts = []
    trunk_h = h * 0.42
    parts.append(K.cylinder(f'{name}_trunk', 0.22 * h / 7, trunk_h, loc=(x0, y0, trunk_h / 2), mat=bark, verts=14, r2=0.15 * h / 7, collide=False))
    for k in range(4):   # main limbs
        a = r.uniform(0, 2 * math.pi); L = h * r.uniform(0.28, 0.38); tilt = r.uniform(30, 55)
        b = K.cylinder(f'{name}_limb{k}', 0.09 * h / 7, L, loc=(0, 0, 0), mat=bark, verts=8, r2=0.04, collide=False)
        d = Vector((math.cos(a) * math.sin(math.radians(tilt)), math.sin(a) * math.sin(math.radians(tilt)), math.cos(math.radians(tilt))))
        b.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); b.location = Vector((x0, y0, trunk_h * 0.92)) + d * L / 2; parts.append(b)
    bm = bmesh.new()
    for k in range(blobs * 2):   # leaf clusters: many smaller, smooth, noisy lobes (reads as foliage, not a low-poly blob)
        a = r.uniform(0, 2 * math.pi); rr = spread * math.sqrt(r.uniform(0.0, 1.0)) * 0.8
        z = trunk_h + h * 0.16 + r.uniform(-0.12, 0.36) * h * (1 - 0.7 * rr / spread)
        _blob(bm, (x0 + rr * math.cos(a), y0 + rr * math.sin(a), z), r.uniform(0.24, 0.36) * spread, seed + k, squash=0.8, sub=3, rough=0.3)
    canopy = K.from_bmesh(f'{name}_canopy', bm, leaf, collide=False, smooth=True)
    _organic(canopy, voxel=0.16 * spread / 3.2); parts.append(canopy)
    ob = K.join(parts, name); ob['no_lightmap'] = True; ob['collide'] = False
    return ob


def tufts(K, name, pts, mat, seed=3, blades=7, h=(0.18, 0.45)):
    r = random.Random(seed); bm = bmesh.new()
    for (x, y) in pts:
        hh = r.uniform(*h)
        for b in range(blades):
            a = r.uniform(0, 2 * math.pi); lean = r.uniform(0.1, 0.45); w = r.uniform(0.012, 0.022); bh = hh * r.uniform(0.6, 1.1)
            base = Vector((x + r.uniform(-0.06, 0.06), y + r.uniform(-0.06, 0.06), 0)); side = Vector((-math.sin(a), math.cos(a), 0)) * w
            tip = base + Vector((math.cos(a) * lean * bh, math.sin(a) * lean * bh, bh))
            v = [bm.verts.new(base - side), bm.verts.new(base + side), bm.verts.new(tip)]; bm.faces.new(v)
    ob = K.from_bmesh(name, bm, mat, collide=False); ob['no_lightmap'] = True
    return ob


def rock(K, name, loc, size, mat, seed=5, squash=0.6, collide=True):
    bm = bmesh.new(); _blob(bm, (0, 0, 0), 1.0, seed, squash=squash, sub=2, rough=0.28)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    ob = K.from_bmesh(name, bm, mat, loc=loc, collide=collide, smooth=True)
    return ob


def fence(K, name, x0, x1, y, post_mat, rail_mat, gap=2.4, h=1.15, rails=(0.35, 0.7, 1.02), seed=7, skip=()):
    r = random.Random(seed); parts = []; n = int((x1 - x0) / gap)
    for i in range(n + 1):
        x = x0 + i * gap
        if any(a <= x <= b for a, b in skip):
            continue
        parts.append(K.box(f'{name}_post{i}', (0.11, 0.11, h + 0.1), loc=(x, y, (h + 0.1) / 2), rot=(r.uniform(-2, 2), r.uniform(-2, 2), r.uniform(-8, 8)), mat=post_mat, bevel=0.01, collide=False))
        if i < n and not any(a <= x + gap / 2 <= b for a, b in skip):
            for k, z in enumerate(rails):
                sag = r.uniform(-0.03, 0.02)
                parts.append(K.box(f'{name}_rail{i}_{k}', (gap + 0.12, 0.05, 0.08), loc=(x + gap / 2, y + 0.07, z + sag), rot=(0, r.uniform(-1.2, 1.2), 0), mat=rail_mat, bevel=0.008, collide=False))
    ob = K.join(parts, name); ob['collide'] = False; ob['no_lightmap'] = True
    return ob


def telegraph(K, name, xs, y, pole_mat, glass_mat, wire_mat, h=7.2):
    parts, wires = [], []
    for i, x in enumerate(xs):
        parts.append(K.cylinder(f'{name}_pole{i}', 0.13, h, loc=(x, y, h / 2), mat=pole_mat, verts=10, r2=0.1, collide=False))
        parts.append(K.box(f'{name}_arm{i}', (0.1, 1.5, 0.1), loc=(x, y, h - 0.45), mat=pole_mat, collide=False))
        for k, dy in enumerate((-0.6, -0.2, 0.2, 0.6)):
            parts.append(K.cylinder(f'{name}_ins{i}_{k}', 0.035, 0.1, loc=(x, y + dy, h - 0.34), mat=glass_mat, verts=8, collide=False))
    for i in range(len(xs) - 1):
        for k, dy in enumerate((-0.6, -0.2, 0.2, 0.6)):   # sagging wire: 8 short segments
            pts = [Vector((xs[i] + (xs[i + 1] - xs[i]) * s / 8, y + dy, h - 0.3 - 0.45 * math.sin(math.pi * s / 8))) for s in range(9)]
            for s in range(8):
                a, b = pts[s], pts[s + 1]; d = b - a
                w = K.cylinder(f'{name}_w{i}_{k}_{s}', 0.006, d.length, loc=tuple((a + b) / 2), mat=wire_mat, verts=4, bevel=0, collide=False)
                w.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); wires.append(w)
    pole = K.join(parts, name); pole['no_lightmap'] = True
    wire = K.join(wires, name + '_wires'); wire['no_lightmap'] = True
    return pole, wire


def far_hills(K, name, mat, centre=(0, 0), seed=11, n=9, rmin=110, rmax=230, sizes=((60, 140), (14, 30))):
    r = random.Random(seed); bm = bmesh.new()
    for k in range(n):
        a = 2 * math.pi * k / n + r.uniform(-0.2, 0.2); L = r.uniform(*sizes[0]); H = r.uniform(*sizes[1]); d = max(r.uniform(rmin, rmax), L * 1.15 + 40)   # never enclose the set
        res = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
        for v in res['verts']:
            v.co = Vector((v.co.x * L, v.co.y * L * 0.6, v.co.z * H - H * 0.35))
        bmesh.ops.rotate(bm, verts=res['verts'], cent=(0, 0, 0), matrix=__import__('mathutils').Matrix.Rotation(a, 3, 'Z'))
        bmesh.ops.translate(bm, verts=res['verts'], vec=(centre[0] + d * math.cos(a), centre[1] + d * math.sin(a), 0))
    ob = K.from_bmesh(name, bm, mat, collide=False, smooth=True); ob['no_lightmap'] = True
    return ob


def tree_line(K, name, mat, pts, seed=13, r0=3.0, r1=6.0):
    r = random.Random(seed); bm = bmesh.new()
    for (x, y) in pts:
        rr = r.uniform(r0, r1); _blob(bm, (x, y, rr * 0.9), rr, seed + int(x), squash=0.75, sub=2, rough=0.25)
    ob = K.from_bmesh(name, bm, mat, collide=False, smooth=True); _organic(ob, voxel=0.45, smooth_iter=4); ob['no_lightmap'] = True
    return ob
