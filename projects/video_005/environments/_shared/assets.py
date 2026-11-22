"""video_005 assets shared by the homestead and bush environments: sky dome, far hills ring, dry-grass tuft fields, umbrella-thorn
(acacia) trees, rocks, thorn-branch boma ring, paint bucket. Many-part assets are built into ONE bmesh each (no atlas starvation)
and marked no_lightmap where they are thin or numerous (lit by the visibility volume + probes instead)."""
import os, math, random
import bpy, bmesh
from mathutils import Vector, Matrix
import envkit as K

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')


def add_tube(bm, p0, p1, r0, r1, segs=6):
    """Tapered cylinder between two points, added into bm (no caps at the thin end)."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
    if L < 1e-5:
        return
    q = d.normalized().to_track_quat('Z', 'Y'); M = Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r0, radius2=max(r1, 1e-4), depth=L, matrix=M)


def sky_dome(name, image, radius=150.0, strength=1.0):
    """Inward-facing hemisphere (plus a skirt below the horizon) with the sky image; emissive = the sky light of the bake.
    It must not block the sun: Cycles shadow visibility off."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); NU, NV = 64, 16; rows = []
    for j in range(NV + 2):
        v = (j - 1) / NV; el = max(-0.15, v) * math.pi / 2
        rows.append([bm.verts.new((radius * math.cos(el) * math.cos(2 * math.pi * i / NU), radius * math.cos(el) * math.sin(2 * math.pi * i / NU), radius * math.sin(el) if v >= 0 else -radius * 0.08)) for i in range(NU + 1)])
    for j in range(NV + 1):
        for i in range(NU):
            f = bm.faces.new((rows[j][i], rows[j + 1][i], rows[j + 1][i + 1], rows[j][i + 1]))
            for l, (a, b) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                l[uv].uv = (a / NU, min(0.995, max(0.005, (b - 1) / NV)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.reverse_faces(bm, faces=bm.faces)
    m = K.mat_image(name + '_mat', os.path.join(TEX, image), emissive=strength)
    ob = K.from_bmesh(name, bm, m, collide=False, keep_uv=True, smooth=True); ob['no_lightmap'] = True
    ob.visible_shadow = False
    return ob


def hills_ring(name, color, r0=70.0, r1=120.0, seed=3, hmax=14.0):
    """Flat-topped mesas and low ridges on the horizon (no_lightmap; colour pre-hazed toward the sky)."""
    rnd = random.Random(seed); bm = bmesh.new(); NA, NR = 160, 6
    peaks = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(0.15, 0.45), rnd.uniform(0.35, 1.0)) for _ in range(9)]
    def h(a):
        v = 0.12 + 0.05 * math.sin(a * 7 + seed) + 0.04 * math.sin(a * 17)
        for c, w, s in peaks:
            d = abs((a - c + math.pi) % (2 * math.pi) - math.pi) / w
            v = max(v, s * (1.0 if d < 0.6 else max(0.0, 1 - (d - 0.6) / 0.5)))   # mesa: flat top, steep sides
        return v * hmax
    rows = []
    for j in range(NR + 1):
        t = j / NR; r = r0 + (r1 - r0) * t
        rows.append([bm.verts.new((r * math.cos(2 * math.pi * i / NA), r * math.sin(2 * math.pi * i / NA), h(2 * math.pi * i / NA) * math.sin(math.pi * min(1.0, t * 1.6)) - 0.5)) for i in range(NA)])
    for j in range(NR):
        for i in range(NA):
            bm.faces.new((rows[j][i], rows[j][(i + 1) % NA], rows[j + 1][(i + 1) % NA], rows[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = K.from_bmesh(name, bm, K.mat_pbr(name + '_mat', color=color, rough=0.95), collide=False, smooth=True); ob['no_lightmap'] = True
    return ob


def grass_field(name, mats, area, count, seed=1, h=(0.25, 0.6), avoid=(), blades=(7, 12), lean=0.35, clump=0.12):
    """Dry-grass tufts scattered over area = (x0, x1, y0, y1) (or a callable density(x, y) -> 0..1 via area[4]); avoid = [(x, y, r)].
    One object per material (colour variation). Each blade: a tapered 3-vertex-row strip that bends outward."""
    rnd = random.Random(seed); bms = [bmesh.new() for _ in mats]
    dens = area[4] if len(area) > 4 else (lambda x, y: 1.0)
    n = 0; tries = 0
    while n < count and tries < count * 20:
        tries += 1; x = rnd.uniform(area[0], area[1]); y = rnd.uniform(area[2], area[3])
        if any((x - ax) ** 2 + (y - ay) ** 2 < ar * ar for ax, ay, ar in avoid) or rnd.random() > dens(x, y):
            continue
        n += 1; bm = bms[rnd.randrange(len(mats))]; H = rnd.uniform(*h) * (0.6 + 0.8 * dens(x, y) if len(area) > 4 else 1.0)
        for b in range(rnd.randint(*blades)):
            a = rnd.uniform(0, 2 * math.pi); r0 = rnd.uniform(0, clump); bx, by = x + r0 * math.cos(a), y + r0 * math.sin(a)
            hh = H * rnd.uniform(0.6, 1.1); ln = lean * rnd.uniform(0.3, 1.0) * hh; w = rnd.uniform(0.005, 0.009)
            dx, dy = math.cos(a), math.sin(a); px, py = -dy, dx
            v = [bm.verts.new((bx - px * w, by - py * w, 0)), bm.verts.new((bx + px * w, by + py * w, 0)),
                 bm.verts.new((bx + dx * ln * 0.35 - px * w * 0.6, by + dy * ln * 0.35 - py * w * 0.6, hh * 0.55)), bm.verts.new((bx + dx * ln * 0.35 + px * w * 0.6, by + dy * ln * 0.35 + py * w * 0.6, hh * 0.55)),
                 bm.verts.new((bx + dx * ln, by + dy * ln, hh))]
            bm.faces.new((v[0], v[1], v[3], v[2])); bm.faces.new((v[2], v[3], v[4]))
    obs = []
    for i, (bm, m) in enumerate(zip(bms, mats)):
        ob = K.from_bmesh(f'{name}_{i}', bm, m, collide=False); ob['no_lightmap'] = True; obs.append(ob)
    return obs


def acacia(name, loc, height=5.5, crown=4.5, seed=0, bark=None, leaf=None, lm=False):
    """Umbrella-thorn: short forked trunk, 4-6 spreading limbs, flat layered canopy of squashed blobs."""
    rnd = random.Random(seed); x0, y0, z0 = loc; bmt = bmesh.new(); bmc = bmesh.new()
    fork = Vector((x0 + rnd.uniform(-0.3, 0.3), y0 + rnd.uniform(-0.3, 0.3), z0 + height * 0.38))
    add_tube(bmt, (x0, y0, z0 - 0.1), fork, 0.22 * height / 5.5, 0.16 * height / 5.5, 10)
    tips = []
    for i in range(rnd.randint(4, 6)):
        a = i / 5.0 * 2 * math.pi + rnd.uniform(-0.4, 0.4); r = crown * rnd.uniform(0.35, 0.8)
        tip = Vector((x0 + r * math.cos(a), y0 + r * math.sin(a), z0 + height * rnd.uniform(0.78, 0.92)))
        mid = fork.lerp(tip, 0.5) + Vector((0, 0, height * 0.06))
        add_tube(bmt, fork, mid, 0.12 * height / 5.5, 0.08 * height / 5.5, 7); add_tube(bmt, mid, tip, 0.08 * height / 5.5, 0.035, 6); tips.append(tip)
    for tip in tips + [Vector((x0, y0, z0 + height * 0.93))]:
        for k in range(3):
            c = tip + Vector((rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), rnd.uniform(-0.1, 0.25)))
            sx = crown * rnd.uniform(0.28, 0.42)
            bmesh.ops.create_icosphere(bmc, subdivisions=2, radius=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((sx, sx * rnd.uniform(0.8, 1.1), height * 0.075, 1.0)))
    bark = bark or K.mat_pbr('acacia_bark', color=(0.22, 0.17, 0.13), rough=0.9)
    leaf = leaf or K.mat_pbr('acacia_leaf', color=(0.22, 0.30, 0.12), rough=0.85)
    t = K.from_bmesh(name + '_trunk', bmt, bark, collide=False, smooth=True); c = K.from_bmesh(name + '_crown', bmc, leaf, collide=False, smooth=True)
    if not lm:
        t['no_lightmap'] = True
    c['no_lightmap'] = True
    return t, c


def rocks(name, mat, spots, seed=4):
    """Low weathered boulders [(x, y, size)] in one mesh."""
    rnd = random.Random(seed); bm = bmesh.new()
    for x, y, s in spots:
        g = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=Matrix.Translation((x, y, s * 0.15)) @ Matrix.Diagonal((s * rnd.uniform(0.9, 1.3), s * rnd.uniform(0.7, 1.0), s * 0.55, 1)))
        for v in g['verts']:
            v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * s * 0.12
    return K.from_bmesh(name, bm, mat, collide=False, smooth=True)


def boma(name, centre, radius, gap_dir_deg, gap_deg, mat_pole, mat_thorn, seed=7, height=1.5):
    """Traditional kraal: a dense ring of irregular upright poles with tangled thorn branches; gap (gateway) toward gap_dir."""
    rnd = random.Random(seed); cx, cy = centre; bp = bmesh.new(); bt = bmesh.new(); n = int(2 * math.pi * radius / 0.16)
    for i in range(n):
        a = 2 * math.pi * i / n; da = abs((math.degrees(a) - gap_dir_deg + 180) % 360 - 180)
        if da < gap_deg / 2:
            continue
        r = radius + rnd.uniform(-0.08, 0.08); x, y = cx + r * math.cos(a), cy + r * math.sin(a); hh = height * rnd.uniform(0.75, 1.15)
        add_tube(bp, (x, y, -0.05), (x + rnd.uniform(-0.08, 0.08), y + rnd.uniform(-0.08, 0.08), hh), rnd.uniform(0.035, 0.06), 0.03, 6)
    for i in range(int(n * 1.6)):
        a = rnd.uniform(0, 2 * math.pi); da = abs((math.degrees(a) - gap_dir_deg + 180) % 360 - 180)
        if da < gap_deg / 2 + 4:
            continue
        r = radius + rnd.uniform(-0.25, 0.3); p0 = Vector((cx + r * math.cos(a), cy + r * math.sin(a), rnd.uniform(0.2, height * 0.9)))
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.4, 0.6))).normalized() * rnd.uniform(0.4, 1.0)
        add_tube(bt, p0, p0 + d, 0.018, 0.006, 4)
        for k in range(2):
            q = p0.lerp(p0 + d, rnd.uniform(0.3, 0.9)); e = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.5, 0.8))).normalized() * rnd.uniform(0.15, 0.35)
            add_tube(bt, q, q + e, 0.008, 0.003, 3)
    a = K.from_bmesh(name + '_poles', bp, mat_pole, collide=False); a['no_lightmap'] = True
    b = K.from_bmesh(name + '_thorn', bt, mat_thorn, collide=False); b['no_lightmap'] = True
    return a, b


def paint_bucket(name, loc, dynamic=True):
    """5 L white paint tin: tapered steel pail, white paint inside, drips down the side, wire handle with a wooden grip.
    Origin at the base centre."""
    tin = K.mat_pbr('bucket_tin', color=(0.82, 0.83, 0.84), rough=0.35, metal=1.0)
    paint = K.mat_pbr('paint_white', color=(0.93, 0.93, 0.91), rough=0.2)
    grip = K.mat_pbr('bucket_grip', color=(0.40, 0.24, 0.12), rough=0.7)
    parts = [K.lathe(name + '_pail', [(0.095, 0.0), (0.1, 0.005), (0.115, 0.2), (0.118, 0.205), (0.112, 0.205), (0.097, 0.012)], mat=tin, steps=32, collide=False, close_bottom=True)]
    parts.append(K.cylinder(name + '_paint', 0.108, 0.01, loc=(0, 0, 0.165), mat=paint, verts=32, collide=False))
    for k, (a, l) in enumerate(((20, 0.07), (75, 0.04), (200, 0.09))):
        ar = math.radians(a); parts.append(K.box(f'{name}_drip{k}', (0.014, 0.004, l), loc=(0.117 * math.cos(ar), 0.117 * math.sin(ar), 0.205 - l / 2), rot=(0, 0, a + 90), mat=paint, bevel=0.002, collide=False))
    bm = bmesh.new(); pts = [Vector((0.118 * math.cos(math.pi * t / 12), 0, 0.19 + 0.15 * math.sin(math.pi * t / 12))) for t in range(13)]
    for p, q in zip(pts, pts[1:]):
        add_tube(bm, p, q, 0.003, 0.003, 5)
    parts.append(K.from_bmesh(name + '_wire', bm, tin, collide=False))
    parts.append(K.cylinder(name + '_grip', 0.012, 0.07, loc=(0, 0, 0.34), rot=(0, 90, 0), mat=grip, verts=10, collide=False))
    ob = K.join(parts, name, origin=(0, 0, 0)); ob.location = loc; ob['collide'] = False
    if dynamic:
        K.make_dynamic(ob)
    return ob
