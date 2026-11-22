"""video_004 shared story assets (Blender, envkit): the three-span steel tubular arch bridge (St. Louis 1874 type: 4 ribs per span,
each rib a pair of steel tube chords with lacing, spandrel posts carrying the deck), its railings, gas lamps, sky dome, trees.
The river (wide) and deck (close) environments build the SAME bridge from these functions with an offset, so they match.

River frame (Blender metres): bridge axis +X, water z = 0, road top z = 27; spans (x): west -248.5..-95.5, centre -79.5..79.5,
east 95.5..248.5; piers 16 m wide centred at x = +-87.5; abutments x = +-248.5..+-268 (west = St. Louis / city side)."""
import math, random, bmesh, bpy
from mathutils import Vector
import envkit as K

SPANS = [(-248.5, -95.5, 13.9), (-79.5, 79.5, 14.4), (95.5, 248.5, 13.9)]
PIER_X = (-87.5, 87.5); PIER_W = 16.0
Z_SPRING, CHORD, ROAD, DECK_BOT = 5.5, 3.4, 27.0, 25.0
RIBS_Y = (-5.4, -1.8, 1.8, 5.4)
HALF_W = 7.7          # deck half width (roadway +-5.0, footwalks to +-7.3, railing at +-7.45)


def ring(c, d, r, n):
    d = d.normalized(); a = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized(); b = d.cross(a)
    return [c + (a * math.cos(2 * math.pi * i / n) + b * math.sin(2 * math.pi * i / n)) * r for i in range(n)]


def sweep(bm, pts, r, n=8, caps=False):
    """Tube along a polyline (shared rings: continuous shading)."""
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        rr = r(i / (len(pts) - 1)) if callable(r) else r
        rings.append([bm.verts.new(v) for v in ring(p, d, rr, n)])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if caps:
        bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])


def tube(bm, a, b, r, n=6):
    sweep(bm, [Vector(a), Vector(b)], r, n, caps=True)


def arch_z(x, xa, xb, rise, z0=Z_SPRING):
    u = (x - (xa + xb) / 2) / ((xb - xa) / 2)
    return z0 + rise * (1 - u * u)


def bridge_steel(prefix, mats, off=(0, 0, 0), spans=None, detail=1.0, ribs=RIBS_Y, xclip=None):
    """Arch ribs (two chords each), lacing, spandrel posts + X bracing, cross struts. Returns created objects (no_lightmap:
    thin members are lit by the real-time sun + visibility volume + probe instead of starving the lightmap atlas)."""
    ox, oy, oz = off; objs = []
    for si, (xa, xb, rise) in enumerate(spans or SPANS):
        if xclip and (xb + ox < xclip[0] or xa + ox > xclip[1]):
            continue
        bm_c = bmesh.new(); bm_l = bmesh.new(); L = xb - xa
        nseg = max(12, int(60 * detail)); npan = max(8, int(36 * detail)); npost = max(6, int(24 * detail))
        for y in ribs:
            lo = [Vector((xa + L * i / nseg + ox, y + oy, arch_z(xa + L * i / nseg, xa, xb, rise) + oz)) for i in range(nseg + 1)]
            up = [p + Vector((0, 0, CHORD * (1 - 0.35 * abs(((p.x - ox) - (xa + xb) / 2) / (L / 2)) ** 2))) for p in lo]
            sweep(bm_c, lo, 0.26, 10 if detail >= 1 else 6); sweep(bm_c, up, 0.24, 10 if detail >= 1 else 6)
            cz = lambda x: CHORD * (1 - 0.35 * abs((x - (xa + xb) / 2) / (L / 2)) ** 2)
            lowp = lambda x: Vector((x + ox, y + oy, arch_z(x, xa, xb, rise) + oz)); upp = lambda x: lowp(x) + Vector((0, 0, cz(x)))
            for i in range(npan):   # Warren lacing between the chords
                x0, x1 = xa + L * i / npan, xa + L * (i + 1) / npan
                tube(bm_l, lowp(x0), upp(x1), 0.07, 5) if i % 2 == 0 else tube(bm_l, upp(x0), lowp(x1), 0.07, 5)
            for j in range(1, npost):   # spandrel posts from the upper chord to the deck + X bracing between posts
                x = xa + L * j / npost; zt = arch_z(x, xa, xb, rise) + CHORD * (1 - 0.35 * abs((x - (xa + xb) / 2) / (L / 2)) ** 2)
                if DECK_BOT - zt > 0.4:
                    tube(bm_l, (x + ox, y + oy, zt + oz), (x + ox, y + oy, DECK_BOT + oz), 0.16, 6)
                    x2 = xa + L * (j + 1) / npost; zt2 = arch_z(x2, xa, xb, rise) + CHORD * (1 - 0.35 * abs((x2 - (xa + xb) / 2) / (L / 2)) ** 2)
                    if j < npost - 1 and DECK_BOT - zt2 > 0.4:
                        tube(bm_l, (x + ox, y + oy, zt + oz), (x2 + ox, y + oy, DECK_BOT + oz), 0.045, 4); tube(bm_l, (x + ox, y + oy, DECK_BOT + oz), (x2 + ox, y + oy, zt2 + oz), 0.045, 4)
        for j in range(2, npost - 1, 2):   # cross struts between ribs (lower chord level)
            x = xa + L * j / npost; z = arch_z(x, xa, xb, rise) + oz + 0.2
            tube(bm_l, (x + ox, ribs[0] + oy, z), (x + ox, ribs[-1] + oy, z), 0.1, 6)
            for y0, y1 in zip(ribs[:-1], ribs[1:]):
                tube(bm_l, (x + ox, y0 + oy, z), (x + ox, y1 + oy, z + CHORD * 0.8), 0.05, 4)
        c = K.from_bmesh(f'{prefix}_chords_{si}', bm_c, mats['steel'], collide=False, smooth=True); c['no_lightmap'] = True; objs.append(c)
        l = K.from_bmesh(f'{prefix}_lacing_{si}', bm_l, mats['steel'], collide=False, smooth=True); l['no_lightmap'] = True; objs.append(l)
    return objs


def deck_structure(prefix, mats, x0, x1, off=(0, 0, 0), lightmap=True):
    """Deck girders (fascia), road slab, curbs, footwalks between x0 and x1 (river frame x)."""
    ox, oy, oz = off; out = []
    L = x1 - x0; cx = (x0 + x1) / 2 + ox
    out.append(K.box(f'{prefix}_fascia_S', (L, 0.35, 1.9), loc=(cx, -HALF_W - 0.05 + oy, DECK_BOT + 0.95 + oz), mat=mats['steel'], collide=False, bevel=0.02))
    out.append(K.box(f'{prefix}_fascia_N', (L, 0.35, 1.9), loc=(cx, HALF_W + 0.05 + oy, DECK_BOT + 0.95 + oz), mat=mats['steel'], collide=False, bevel=0.02))
    out.append(K.box(f'{prefix}_slab', (L, 2 * HALF_W - 0.1, 1.6), loc=(cx, oy, ROAD - 0.82 + oz), mat=mats['steel_dark'], collide=False, bevel=0))
    out.append(K.box(f'{prefix}_road', (L, 10.0, 0.06), loc=(cx, oy, ROAD - 0.03 + oz), mat=mats['road'], collide=False, bevel=0))
    for sy in (-1, 1):
        out.append(K.box(f'{prefix}_walk_{sy}', (L, 2.3, 0.2), loc=(cx, sy * 6.15 + oy, ROAD + 0.1 + oz), mat=mats['walk'], collide=True, bevel=0.01))
        out.append(K.box(f'{prefix}_curb_{sy}', (L, 0.14, 0.22), loc=(cx, sy * 5.03 + oy, ROAD + 0.11 + oz), mat=mats['curb'], collide=True, bevel=0.01))
    if not lightmap:
        for o in out:
            o['no_lightmap'] = True
    return out


def railing(prefix, mats, x0, x1, y, off=(0, 0, 0), post=2.4, balusters=True, lightmap_posts=True):
    """Cast-iron railing on the footwalk edge: posts every `post` m, top/bottom rails, balusters with a scroll band."""
    ox, oy, oz = off; z0 = ROAD + 0.2 + oz; out = []
    bm = bmesh.new(); bp = bmesh.new(); n = int((x1 - x0) / post)
    for i in range(n + 1):
        x = x0 + i * post + ox
        bmesh.ops.create_cube(bp, size=1.0, matrix=__import__('mathutils').Matrix.LocRotScale(Vector((x, y + oy, z0 + 0.6)), None, Vector((0.12, 0.12, 1.2))))
        bmesh.ops.create_cube(bp, size=1.0, matrix=__import__('mathutils').Matrix.LocRotScale(Vector((x, y + oy, z0 + 1.24)), None, Vector((0.18, 0.18, 0.08))))
    for zz, r in ((z0 + 1.12, 0.045), (z0 + 0.14, 0.035), (z0 + 0.95, 0.02)):
        tube(bm, (x0 + ox, y + oy, zz), (x1 + ox, y + oy, zz), r, 6)
    if balusters:
        k = 0; x = x0 + 0.12
        while x < x1:
            if abs(((x - x0) % post)) > 0.1:
                tube(bm, (x + ox, y + oy, z0 + 0.14), (x + ox, y + oy, z0 + 1.12), 0.012, 4)
            x += 0.16; k += 1
    p = K.from_bmesh(f'{prefix}_posts', bp, mats['iron'], collide=True); out.append(p)
    if not lightmap_posts:
        p['no_lightmap'] = True
    r = K.from_bmesh(f'{prefix}_rails', bm, mats['iron'], collide=False, smooth=True); r['no_lightmap'] = True; out.append(r)
    return out


def gas_lamp(name, loc, mats, h=3.6, lit=None):
    x, y, z = loc; bm = bmesh.new()
    sweep(bm, [Vector((x, y, z)), Vector((x, y, z + 0.5)), Vector((x, y, z + h))], lambda u: 0.1 - 0.05 * u, 10, caps=True)
    sweep(bm, [Vector((x, y, z + h + 0.62)), Vector((x, y, z + h + 0.75))], lambda u: 0.26 - 0.2 * u, 10, caps=True)   # lantern cap
    pole = K.from_bmesh(name + '_pole', bm, mats['iron'], collide=True, smooth=True)
    K.box(name + '_base', (0.32, 0.32, 0.35), loc=(x, y, z + 0.17), mat=mats['iron'], bevel=0.03, collide=True)
    g = K.box(name + '_glass', (0.36, 0.36, 0.55), loc=(x, y, z + h + 0.33), mat=lit or mats['lamp_glass'], collide=False, bevel=0.01); g['no_lightmap'] = True
    K.box(name + '_frame', (0.42, 0.42, 0.05), loc=(x, y, z + h + 0.03), mat=mats['iron'], collide=False, bevel=0.01)
    return pole


def sky_dome(name, path, radius=2000.0, strength=1.0, z0=0.0, states=None):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); nu, nv = 64, 14
    els = [math.radians(-12 + (90 + 12) * j / nv) for j in range(nv + 1)]
    V = [[bm.verts.new((radius * math.cos(e) * math.cos(2 * math.pi * i / nu), radius * math.cos(e) * math.sin(2 * math.pi * i / nu), z0 + radius * math.sin(e))) for i in range(nu + 1)] for e in els]
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((V[j][i], V[j + 1][i], V[j + 1][i + 1], V[j][i + 1]))
            for l, (a, b) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                l[uv].uv = (a / nu, max(0.0, els[b] / (math.pi / 2)))
    m = K.mat_image(name + '_mat', path, rough=1.0, emissive=strength)
    if states:
        m['states'] = list(states)
    o = K.from_bmesh(name, bm, m, collide=False, keep_uv=True); o['no_lightmap'] = True
    return o


def tree(name, loc, h, mats, rnd, lean=0.0):
    x, y, z = loc; bm = bmesh.new()
    sweep(bm, [Vector((x, y, z - 0.3)), Vector((x + lean * 0.3, y, z + h * 0.35)), Vector((x + lean, y, z + h * 0.62))], lambda u: (0.05 + 0.25 * (1 - u)) * h / 8, 8, caps=True)
    t = K.from_bmesh(name + '_trunk', bm, mats['bark'], collide=False, smooth=True)
    bc = bmesh.new()
    for k in range(rnd.randint(4, 6)):
        r = h * rnd.uniform(0.16, 0.24); c = Vector((x + lean + rnd.uniform(-0.18, 0.18) * h, y + rnd.uniform(-0.18, 0.18) * h, z + h * rnd.uniform(0.62, 0.85)))
        bmesh.ops.create_icosphere(bc, subdivisions=2, radius=r, matrix=__import__('mathutils').Matrix.LocRotScale(c, None, Vector((1, 1, 0.78))))
    c = K.from_bmesh(name + '_crown', bc, mats['leaf'], collide=False, smooth=True)
    return t, c


def masonry(prefix, stone, cornice, off=(0, 0, 0), abutments=(-1, 1)):
    """Granite / limestone piers (pointed cutwaters) and abutments, same layout in every environment."""
    ox, oy, oz = off
    for i, x in enumerate(PIER_X):
        x += ox; bm = bmesh.new(); pts = [(-8, -11), (0, -17), (8, -11), (8, 11), (0, 17), (-8, 11)]
        top = [bm.verts.new((x + px, py + oy, 7.0 + oz)) for px, py in pts]; bot = [bm.verts.new((x + px, py + oy, -2.0 + oz)) for px, py in pts]; n = len(pts)
        for k in range(n):
            bm.faces.new((bot[k], bot[(k + 1) % n], top[(k + 1) % n], top[k]))
        bm.faces.new(top); bm.faces.new(list(reversed(bot))); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        K.from_bmesh(f'{prefix}_pier{i}_cutwater', bm, stone, collide=False)
        K.box(f'{prefix}_pier{i}_shaft', (16, 22, 19.2), loc=(x, oy, 7 + 9.6 + oz), mat=stone, collide=False, bevel=0.05)
        K.box(f'{prefix}_pier{i}_cornice', (17.0, 23.0, 0.7), loc=(x, oy, 26.05 + oz), mat=cornice, collide=False, bevel=0.05)
        K.box(f'{prefix}_pier{i}_band', (16.4, 22.4, 0.5), loc=(x, oy, 7.26 + oz), mat=cornice, collide=False, bevel=0.03)
    for sx in abutments:
        x0 = sx * 258.25 + ox
        K.box(f'{prefix}_abut_{sx}', (19.5, 26, 29.0), loc=(x0, oy, 26.2 - 14.5 + oz), mat=stone, collide=False, bevel=0.05)
        K.box(f'{prefix}_abut_cornice_{sx}', (20.5, 27, 0.7), loc=(x0, oy, 26.35 + oz), mat=cornice, collide=False, bevel=0.05)
