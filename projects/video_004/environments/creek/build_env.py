"""video_004 / creek: the folk-wisdom vignette — a wooded creek in warm late-afternoon light with a rickety log-and-plank footbridge
that an elephant tests with its trunk and refuses. Creek runs along Y (channel x 1..7, bed z -1.3, water z -0.95); bridge from
x 0.2 to 7.8 at y 0 (deck ~z 0.1, sagging); 'plank_0' (first plank) is DYNAMIC (it creaks and dips). Ground z = 0 west of the creek."""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bridgekit as BK
import bmesh, bpy
from mathutils import Vector, Matrix
TEX = os.path.join(HERE, '../_shared/tex'); T = lambda n: os.path.join(TEX, n)
R = random.Random(21)

K.new_scene(world_color=(0.58, 0.62, 0.72), world_strength=0.7)
grass = K.mat_pbr('meadow', color=(0.26, 0.34, 0.12), rough=0.95); soil = K.mat_pbr('bank_soil', color=(0.3, 0.22, 0.14), rough=0.95)
log = K.mat_pbr('old_log', color=(0.33, 0.25, 0.17), rough=0.9); plank_m = K.mat_pbr('grey_plank', color=(0.45, 0.4, 0.33), rough=0.9)
rope = K.mat_pbr('rope', color=(0.55, 0.46, 0.3), rough=0.95); rock = K.mat_pbr('creek_rock', color=(0.42, 0.4, 0.37), rough=0.85)
water = K.mat_pbr('creek_water', color=(0.05, 0.075, 0.06), rough=0.04)
TM = dict(bark=K.mat_pbr('bark', color=(0.24, 0.18, 0.12), rough=0.95), leaf=K.mat_pbr('leaf_late', color=(0.2, 0.3, 0.09), rough=0.9))
TM2 = dict(bark=TM['bark'], leaf=K.mat_pbr('leaf_gold', color=(0.42, 0.38, 0.1), rough=0.9))

def zt(x, y):   # terrain height: creek channel along Y between x 1 and 7, gentle undulation, rising far away
    ch = 0.0
    if 0.4 < x < 7.6:
        u = min(1.0, (x - 0.4) / 1.0, (7.6 - x) / 1.0); ch = -1.3 * (u * u * (3 - 2 * u))
    und = 0.18 * math.sin(x * 0.31 + 1.0) * math.sin(y * 0.27) + 0.012 * (x * x + y * y) ** 0.5 * (1 if (x * x + y * y) > 400 else 0)
    return ch + und * (0.2 if 0 < x < 8 else 1.0)
bm = bmesh.new(); N = 120; S = 70.0; vs = {}
xs = sorted(set([-S / 2 + S * i / N for i in range(N + 1)] + [0.4 + 0.2 * k for k in range(37)]))
ys = [-S / 2 + S * j / N for j in range(N + 1)]
for i, x in enumerate(xs):
    for j, y in enumerate(ys):
        vs[i, j] = bm.verts.new((x, y, zt(x, y)))
for i in range(len(xs) - 1):
    for j in range(len(ys) - 1):
        bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
ter = K.from_bmesh('terrain', bm, grass, collide=False, smooth=True)
mat_soil_obj = bmesh.new()
K.box('water', (7.4, 70, 0.04), loc=(4.0, 0, -0.95), mat=water, collide=False, bevel=0)['no_lightmap'] = True

# rickety footbridge: sagging log stringers, uneven planks (two missing), leaning posts with sagging rope rails
sag = lambda x: 0.07 - 0.26 * math.sin(math.pi * min(1, max(0, (x - 0.0) / 8.0)))
bm = bmesh.new()
for sy in (-0.48, 0.5):
    BK.sweep(bm, [Vector((x, sy, sag(x) - 0.12)) for x in [-0.6 + 0.6 * k for k in range(16)]], lambda u: 0.13 - 0.02 * u, 10, caps=True)
K.from_bmesh('stringers', bm, log, collide=True, smooth=True)
for k in range(1, 34):
    x = 0.32 + k * 0.225
    if k in (11, 19, 20):
        continue
    K.box(f'plank_{k}', (0.17, R.uniform(1.15, 1.4), 0.045), loc=(x + R.uniform(-0.02, 0.02), R.uniform(-0.06, 0.06), sag(x) + 0.035 + R.uniform(-0.01, 0.015)),
          rot=(R.uniform(-4, 4) + (9 if k == 27 else 0), R.uniform(-2, 2), R.uniform(-5, 5)), mat=plank_m, collide=True, bevel=0.01)
p0 = K.box('plank_0', (0.18, 1.3, 0.045), loc=(0.32, 0.0, sag(0.32) + 0.035), rot=(0, 0, 3), mat=plank_m, collide=False, bevel=0.01); K.make_dynamic(p0)
bm = bmesh.new()
posts = [(-0.15, -0.72), (-0.15, 0.74), (4.0, -0.7), (4.0, 0.72), (8.15, -0.72), (8.15, 0.74)]
for k, (x, y) in enumerate(posts):
    BK.sweep(bm, [Vector((x, y, sag(x) - 0.3)), Vector((x + R.uniform(-0.08, 0.08), y + R.uniform(-0.08, 0.08), sag(x) + 1.05))], 0.055, 8, caps=True)
K.from_bmesh('posts', bm, log, collide=True, smooth=True)
bm = bmesh.new()
for sy in (-1, 1):
    pts = [Vector((-0.15 + 8.3 * u, sy * 0.73, sag(-0.15 + 8.3 * u) + 1.0 - 0.22 * math.sin(math.pi * ((8.3 * u) % 4.15) / 4.15))) for u in [k / 40 for k in range(41)]]
    BK.sweep(bm, pts, 0.018, 6, caps=True)
r = K.from_bmesh('ropes', bm, rope, collide=False, smooth=True); r['no_lightmap'] = True

# banks: rocks, reeds, bushes, trees; far hills
for k in range(14):
    x = R.uniform(1.4, 6.6); y = R.uniform(-12, 12)
    if abs(y) < 1.4:
        continue
    o = K.from_bmesh(f'rock_{k}', (lambda b: (bmesh.ops.create_icosphere(b, subdivisions=2, radius=R.uniform(0.18, 0.45), matrix=Matrix.LocRotScale(Vector((x, y, -1.05)), None, Vector((1.3, 1.0, 0.6)))), b)[1])(bmesh.new()), rock, collide=False, smooth=True)
bm = bmesh.new()
for k in range(160):
    x = R.choice((R.uniform(0.1, 1.3), R.uniform(6.7, 7.9))); y = R.uniform(-14, 14)
    if abs(y) < 1.2:
        continue
    z = zt(x, y); h = R.uniform(0.5, 1.1); lean = Vector((R.uniform(-0.15, 0.15), R.uniform(-0.15, 0.15), 0))
    BK.sweep(bm, [Vector((x, y, z)), Vector((x, y, z)) + Vector((0, 0, h)) + lean], lambda u: 0.012 * (1 - u) + 0.002, 4)
rd = K.from_bmesh('reeds', bm, K.mat_pbr('reed', color=(0.38, 0.42, 0.16), rough=0.9), collide=False, smooth=True); rd['no_lightmap'] = True
bm = bmesh.new()
for k in range(26):
    x = R.uniform(-12, 14); y = R.uniform(-14, 14)
    if (-3.5 < x < 9 and abs(y) < 3.5) or (-12 < x < -2 and -9 < y < 2):
        continue
    r0 = R.uniform(0.4, 0.9); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r0, matrix=Matrix.LocRotScale(Vector((x, y, zt(x, y) + r0 * 0.5)), None, Vector((1.2, 1.0, 0.8))))
bu = K.from_bmesh('bushes', bm, K.mat_pbr('bush', color=(0.18, 0.28, 0.08), rough=0.9), collide=False, smooth=True); bu['no_lightmap'] = True
for k, (x, y, h, m) in enumerate(((-3.0, 4.6, 11, TM), (9.8, 3.8, 12, TM2), (11.5, -5.0, 9, TM), (-8.5, 7.5, 13, TM2), (3.5, 9.5, 12, TM), (-13, -3, 10, TM), (16, 8, 14, TM), (-5, 13, 12, TM2), (13, 13, 11, TM), (5, -13, 10, TM2), (-16, 12, 15, TM))):
    t, c = BK.tree(f'tree_{k}', (x, y, zt(x, y)), h, m, R, lean=R.uniform(-0.6, 0.6))
    if k > 2:
        t['no_lightmap'] = True; c['no_lightmap'] = True
for k in range(9):   # far wooded hills
    a = 2 * math.pi * k / 9 + 0.3; d = R.uniform(90, 140)
    o = K.from_bmesh(f'hill_{k}', (lambda b: (bmesh.ops.create_icosphere(b, subdivisions=3, radius=1.0, matrix=Matrix.LocRotScale(Vector((d * math.cos(a), d * math.sin(a), -8)), None, Vector((R.uniform(40, 70), R.uniform(40, 70), R.uniform(18, 30))))), b)[1])(bmesh.new()),
                     K.mat_pbr('far_hills', color=(0.2, 0.27, 0.16), rough=0.95), collide=False, smooth=True); o['no_lightmap'] = True

K.make_dynamic(BK.sky_dome('sky_folk', T('sky_folk.png'), radius=600, strength=1.0, z0=-30))
K.light('sun', 'SUN', rot=(66, 0, 40), power=3.6, color=(1.0, 0.82, 0.58), radius=0.8, mode='mask')
K.probe('creek', loc=(-1.0, 0, 1.6), box_min=(-30, -30, -1.4), box_max=(30, 30, 20))
K.visvol_box((-14, -8, -1.5), (10, 8, 5.0), cell=0.25)
K.save(__file__)
