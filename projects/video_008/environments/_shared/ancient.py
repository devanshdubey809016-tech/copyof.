"""video_008 story assets (late Warring States / Chu-Qin era army): river boat, iron cauldron (+ shards), tent, banner, rice sack,
camp hearth, spear rack, palisade, watchtower, grain cart. Built with envkit; every builder returns the created objects.
All dimensions in metres, Blender Z-up. Boat frame: bow toward +Y, keel at z=0, centre at the origin."""
import math, bmesh, random
from mathutils import Vector


def mats(K):
    M = {}
    M['plank'] = K.mat_pbr('v8_plank', lib='wood_weathered_planks_01', tile=1.5)
    M['plank_dark'] = K.mat_pbr('v8_plank_dark', color=(0.16, 0.12, 0.09), rough=0.85)
    M['char'] = K.mat_pbr('v8_char', color=(0.035, 0.03, 0.028), rough=0.95)
    M['char_wood'] = K.mat_pbr('v8_char_wood', color=(0.09, 0.065, 0.05), rough=0.9)
    M['iron'] = K.mat_pbr('v8_iron', color=(0.16, 0.15, 0.14), rough=0.5, metal=0.6)
    M['iron_in'] = K.mat_pbr('v8_iron_in', color=(0.06, 0.05, 0.045), rough=0.75, metal=0.3)
    M['canvas'] = K.mat_pbr('v8_canvas', lib='canvas_hemp_01', tile=1.0)
    M['sack'] = K.mat_pbr('v8_sack', color=(0.46, 0.37, 0.24), rough=0.95)
    M['rope'] = K.mat_pbr('v8_rope', color=(0.48, 0.40, 0.26), rough=0.9)
    M['pole'] = K.mat_pbr('v8_pole', color=(0.32, 0.22, 0.13), rough=0.75)
    M['red'] = K.mat_pbr('v8_banner_red', color=(0.56, 0.08, 0.06), rough=0.85)
    M['black'] = K.mat_pbr('v8_banner_black', color=(0.05, 0.05, 0.055), rough=0.85)
    M['stone'] = K.mat_pbr('v8_stone', color=(0.36, 0.34, 0.31), rough=0.9)
    M['ash'] = K.mat_pbr('v8_ash', color=(0.12, 0.11, 0.10), rough=0.95)
    M['mat_sail'] = K.mat_pbr('v8_mat_sail', color=(0.48, 0.40, 0.26), rough=0.9)
    M['rice'] = K.mat_pbr('v8_rice', color=(0.86, 0.82, 0.72), rough=0.8)
    M['bamboo'] = K.mat_pbr('v8_bamboo', color=(0.55, 0.47, 0.28), rough=0.7)
    return M


def _hull_mesh(L, W, D, bow_rise, stern_rise, n=22, m=9, low=1.0):
    """open flat-bottomed river boat hull: cross-sections along y (stern -L/2 .. bow +L/2), U shaped (flat floor, flared sides)."""
    bm = bmesh.new(); rows = []
    for i in range(n + 1):
        u = i / n; y = -L / 2 + L * u
        taper = math.sin(math.pi * (0.08 + 0.84 * u)) ** 0.55           # beam along the length
        w = W / 2 * taper; rise = bow_rise * max(0, u - 0.72) ** 2 / 0.28 ** 2 + stern_rise * max(0, 0.22 - u) ** 2 / 0.22 ** 2
        zb = rise * 0.65; zt = D * low + rise
        ring = []
        for j in range(m + 1):
            a = j / m                                                   # 0 = port gunwale .. 1 = starboard gunwale
            th = math.pi * a; sx = -math.cos(th); sz = math.sin(th)
            x = sx * w * (0.75 + 0.25 * sz) if abs(sx) > 0.001 else 0
            z = zt - (zt - zb) * (sz ** 0.6)
            ring.append(bm.verts.new((x, y, z)))
        rows.append(ring)
    for i in range(n):
        for j in range(m):
            bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
    # transom + bow board
    bm.faces.new(list(reversed(rows[0]))); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def boat(K, M, name, loc, yaw=0.0, L=9.0, W=2.5, D=0.85, coll='STATIC', charred=False, broken=0.0, seed=1):
    """returns [hull, ...details]; charred=True: black burnt shell, low sides; broken (0..1): fraction of side planks gone."""
    R = random.Random(seed); objs = []
    bm = _hull_mesh(L, W, D, 0.9, 0.6, low=(0.55 if charred else 1.0))
    if broken > 0:
        kill = [f for f in bm.faces if f.calc_center_median().z > 0.25 and R.random() < broken]
        bmesh.ops.delete(bm, geom=kill, context='FACES')
    hull = K.from_bmesh(name + '_hull', bm, M['char'] if charred else M['plank'], coll_name=coll, collide=False, smooth=True)
    md = hull.modifiers.new('sol', 'SOLIDIFY'); md.thickness = 0.06; md.offset = 1.0
    objs.append(hull)
    wood = M['char_wood'] if charred else M['plank_dark']
    if not charred:
        for k, yy in enumerate((-2.6, -0.6, 1.4, 3.0)):     # thwarts / benches
            w = W * (0.82 if abs(yy) < 2 else 0.62)
            objs.append(K.box(f'{name}_thwart{k}', (w, 0.26, 0.06), loc=(0, yy, D * 0.72), mat=wood, coll_name=coll, collide=False, bevel=0.01))
        objs.append(K.cylinder(name + '_mast', 0.09, 6.0, loc=(0, 1.0, 3.0), mat=M['pole'], coll_name=coll, collide=False, verts=12, r2=0.06))
        objs.append(K.cylinder(name + '_yard', 0.05, 3.2, loc=(0, 1.0, 4.4), rot=(0, 90, 0), mat=M['pole'], coll_name=coll, collide=False, verts=10))
        objs.append(K.cylinder(name + '_sailroll', 0.17, 3.0, loc=(0, 1.0, 4.26), rot=(0, 90, 0), mat=M['mat_sail'], coll_name=coll, collide=False, verts=14))
        objs.append(K.cylinder(name + '_oar1', 0.035, 4.2, loc=(0.55, -0.8, D * 0.78), rot=(90, 0, 4), mat=M['pole'], coll_name=coll, collide=False, verts=8))
        objs.append(K.cylinder(name + '_oar2', 0.035, 4.2, loc=(-0.5, -0.6, D * 0.8), rot=(90, 0, -3), mat=M['pole'], coll_name=coll, collide=False, verts=8))
        # stern canopy (bamboo mat half-barrel)
        bm2 = bmesh.new(); seg = 10
        for i in range(seg + 1):
            a = math.pi * i / seg
            for yy in (-L / 2 + 0.5, -L / 2 + 2.3):
                bm2.verts.new((0.95 * math.cos(a), yy, D * 1.25 + 0.95 * math.sin(a) * 0.8))
        bm2.verts.ensure_lookup_table(); V = bm2.verts
        for i in range(seg):
            bm2.faces.new((V[2 * i], V[2 * i + 2], V[2 * i + 3], V[2 * i + 1]))
        cn = K.from_bmesh(name + '_canopy', bm2, M['bamboo'], coll_name=coll, collide=False, smooth=True)
        m2 = cn.modifiers.new('sol', 'SOLIDIFY'); m2.thickness = 0.04; objs.append(cn)
        for sx in (-0.9, 0.9):
            for yy in (-L / 2 + 0.55, -L / 2 + 2.25):
                objs.append(K.cylinder(f'{name}_cpost{sx}{yy}', 0.03, 0.75, loc=(sx, yy, D * 1.25 - 0.1), mat=M['pole'], coll_name=coll, collide=False, verts=8))
    else:
        for k in range(7):                                   # burnt ribs sticking up
            yy = -L / 2 + 1.0 + k * (L - 2) / 6; sx = R.choice((-1, 1))
            objs.append(K.box(f'{name}_rib{k}', (0.09, 0.07, 0.5 + 0.5 * R.random()), loc=(sx * W * 0.38, yy, 0.45), rot=(R.uniform(-15, 15), sx * 18, 0), mat=wood, coll_name=coll, collide=False, bevel=0.01))
        objs.append(K.cylinder(name + '_mast', 0.08, 4.5, loc=(1.6, 0.6, 0.2), rot=(84, 0, 28), mat=M['char_wood'], coll_name=coll, collide=False, verts=10, r2=0.05))
    ob = K.join(objs, name, origin=(0, 0, 0))
    ob.location = loc; ob.rotation_euler = (0, 0, math.radians(yaw)); ob['collide'] = False
    return ob


POT_PROF = [(0.0, 0.02), (0.18, 0.03), (0.34, 0.09), (0.43, 0.2), (0.45, 0.31), (0.42, 0.42), (0.38, 0.47), (0.40, 0.5), (0.41, 0.52)]


def cauldron(K, M, name, loc, scale=1.0, coll='STATIC', legs=True, rot_z=0.0):
    """round-bellied iron cooking cauldron with rim and two ring handles (+ three stubby legs)."""
    objs = [K.lathe(name + '_body', [(r * scale, z * scale) for r, z in POT_PROF], mat=M['iron'], coll_name=coll, collide=False, close_bottom=True, thickness=0.02 * scale)]
    for sx in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.02 * scale, radius2=0.02 * scale, depth=0.12 * scale)
        h = K.from_bmesh(f'{name}_ear{sx}', bm, M['iron'], loc=(sx * 0.42 * scale, 0, 0.55 * scale), rot=(0, 0, 0), coll_name=coll, collide=False)
        objs.append(h)
        objs.append(K.box(f'{name}_earbar{sx}', (0.03 * scale, 0.14 * scale, 0.03 * scale), loc=(sx * 0.42 * scale, 0, 0.62 * scale), mat=M['iron'], coll_name=coll, collide=False))
    if legs:
        for k in range(3):
            a = 2 * math.pi * k / 3
            objs.append(K.cylinder(f'{name}_leg{k}', 0.035 * scale, 0.14 * scale, loc=(0.24 * scale * math.cos(a), 0.24 * scale * math.sin(a), 0.03 * scale), mat=M['iron'], coll_name=coll, collide=False, verts=8, r2=0.025 * scale))
        for o in objs:
            o.location.z += 0.08 * scale
    ob = K.join(objs, name, origin=(0, 0, 0)); ob.location = loc; ob.rotation_euler = (0, 0, math.radians(rot_z)); ob['collide'] = False
    return ob


def pot_shards(K, M, name, n=7, scale=1.0, coll='DYNAMIC', seed=3):
    """n curved shards of the cauldron belly (each its own object, origin at its centre, built at the pot position (0,0,0));
    returns list of (object, centre_vector) so shots can throw them outward from the pot."""
    R = random.Random(seed); out = []
    cuts = sorted(R.uniform(0, 2 * math.pi) for _ in range(n)); cuts.append(cuts[0] + 2 * math.pi)
    for k in range(n):
        a0, a1 = cuts[k], cuts[k + 1]; z0, z1 = R.uniform(0.05, 0.22), R.uniform(0.38, 0.5)
        bm = bmesh.new(); prof = [(r, z) for r, z in POT_PROF if z0 - 0.05 <= z <= z1 + 0.05]; prof = prof or POT_PROF[2:5]
        segs = 6; rows = []
        for (r, z) in prof:
            jag = R.uniform(-0.25, 0.25) * (a1 - a0)
            row = [bm.verts.new((r * scale * math.cos(a0 + (a1 - a0) * (s_ / segs) + (jag if s_ in (0, segs) else 0)), r * scale * math.sin(a0 + (a1 - a0) * (s_ / segs) + (jag if s_ in (0, segs) else 0)), (z + 0.08) * scale)) for s_ in range(segs + 1)]
            rows.append(row)
        for i in range(len(rows) - 1):
            for j in range(segs):
                bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
        o = K.from_bmesh(f'{name}_{k}_tmp', bm, M['iron'], coll_name='STATIC', collide=False, smooth=True)
        md = o.modifiers.new('sol', 'SOLIDIFY'); md.thickness = 0.025 * scale
        c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
        o = K.join([o], f'{name}_{k}', origin=tuple(c))
        if coll == 'DYNAMIC':
            K.make_dynamic(o)
        else:
            o['no_lightmap'] = True
        out.append((o, c.copy()))
    return out


def hearth(K, M, name, loc, coll='STATIC', seed=5):
    R = random.Random(seed); objs = []
    for k in range(11):
        a = 2 * math.pi * k / 11 + R.uniform(-0.1, 0.1)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.13)
        for v in bm.verts:
            v.co.x *= R.uniform(0.8, 1.3); v.co.z *= 0.65
        objs.append(K.from_bmesh(f'{name}_st{k}', bm, M['stone'], loc=(0.62 * math.cos(a), 0.62 * math.sin(a), 0.06), coll_name=coll, collide=False))
    objs.append(K.cylinder(name + '_ash', 0.55, 0.03, loc=(0, 0, 0.015), mat=M['ash'], coll_name=coll, collide=False, verts=20))
    for k in range(4):
        a = math.pi * k / 4 + 0.3
        objs.append(K.cylinder(f'{name}_log{k}', 0.06, 0.8, loc=(0, 0, 0.12), rot=(90, 0, math.degrees(a)), mat=M['char_wood'], coll_name=coll, collide=False, verts=8))
    ob = K.join(objs, name, origin=(0, 0, 0)); ob.location = loc; ob['collide'] = False
    return ob


def tent(K, M, name, loc, yaw=0.0, L=3.2, W=2.6, H=2.0, coll='STATIC'):
    objs = []
    slope = math.degrees(math.atan2(H, W / 2)); sl = math.hypot(H, W / 2)
    for sx in (-1, 1):
        objs.append(K.box(f'{name}_side{sx}', (0.03, L, sl), loc=(sx * W / 4, 0, H / 2), rot=(0, -sx * (90 - slope), 0), mat=M['canvas'], coll_name=coll, collide=False, bevel=0))
    objs.append(K.cylinder(name + '_ridge', 0.04, L + 0.4, loc=(0, 0, H + 0.02), rot=(90, 0, 0), mat=M['pole'], coll_name=coll, collide=False, verts=8))
    for yy in (-L / 2 - 0.1, L / 2 + 0.1):
        objs.append(K.cylinder(f'{name}_post{yy}', 0.04, H + 0.25, loc=(0, yy, (H + 0.25) / 2), mat=M['pole'], coll_name=coll, collide=False, verts=8))
    # back gable
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((-W / 2, L / 2, 0), (W / 2, L / 2, 0), (0, L / 2, H))]; bm.faces.new(vs)
    g = K.from_bmesh(name + '_gable', bm, M['canvas'], coll_name=coll, collide=False); m = g.modifiers.new('sol', 'SOLIDIFY'); m.thickness = 0.03; objs.append(g)
    ob = K.join(objs, name, origin=(0, 0, 0)); ob.location = loc; ob.rotation_euler = (0, 0, math.radians(yaw)); ob['collide'] = False
    return ob


def banner(K, M, name, loc, color='red', H=4.5, fw=0.9, fh=1.6, yaw=0.0, coll='STATIC', wave=0.12):
    objs = [K.cylinder(name + '_pole', 0.045, H, loc=(0, 0, H / 2), mat=M['pole'], coll_name=coll, collide=False, verts=8)]
    bm = bmesh.new(); nu, nv = 8, 5; rows = []
    for i in range(nu + 1):
        u = i / nu
        rows.append([bm.verts.new((0.06 + fw * u, wave * math.sin(u * 4.0) * u, H - 0.15 - fh * (j / nv) + 0.08 * u * (j / nv))) for j in range(nv + 1)])
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
    f = K.from_bmesh(name + '_flag', bm, M[color], coll_name=coll, collide=False, smooth=True); m = f.modifiers.new('sol', 'SOLIDIFY'); m.thickness = 0.02; objs.append(f)
    objs.append(K.cylinder(name + '_cross', 0.025, fw + 0.1, loc=(fw / 2 + 0.04, 0, H - 0.13), rot=(0, 90, 0), mat=M['pole'], coll_name=coll, collide=False, verts=6))
    objs.append(K.cylinder(name + '_finial', 0.06, 0.25, loc=(0, 0, H + 0.1), mat=M['iron'], coll_name=coll, collide=False, verts=8, r2=0.0))
    ob = K.join(objs, name, origin=(0, 0, 0)); ob.location = loc; ob.rotation_euler = (0, 0, math.radians(yaw)); ob['collide'] = False
    return ob


def sack(K, M, name, loc, s=1.0, coll='STATIC', rot_z=0.0, seed=1):
    R = random.Random(seed)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.3 * s)
    for v in bm.verts:
        z = v.co.z / (0.3 * s)                                  # -1 .. 1
        k = 1.0 if z < 0.55 else max(0.38, 1.0 - (z - 0.55) * 1.6)   # gathered neck
        v.co.x *= 1.08 * k; v.co.y *= 0.86 * k; v.co.z = v.co.z * 1.05 if z > 0 else v.co.z * 0.62
        v.co.z += 0.19 * s; v.co.x += R.uniform(-0.008, 0.008) * s; v.co.y += R.uniform(-0.008, 0.008) * s
    o = K.from_bmesh(name + '_b', bm, M['sack'], coll_name=coll, collide=False, smooth=True)
    t = K.cylinder(name + '_tie', 0.035 * s, 0.07 * s, loc=(0, 0, 0.53 * s), mat=M['sack'], coll_name=coll, collide=False, verts=10, r2=0.06 * s)
    r = K.cylinder(name + '_cord', 0.05 * s, 0.025 * s, loc=(0, 0, 0.5 * s), mat=M['rope'], coll_name=coll, collide=False, verts=10)
    ob = K.join([o, t, r], name, origin=(0, 0, 0)); ob.location = loc; ob.rotation_euler = (0, 0, math.radians(rot_z)); ob['collide'] = False
    return ob


def spear_rack(K, M, name, loc, yaw=0.0, n=6, coll='STATIC'):
    objs = []
    for sx in (-1, 1):
        objs.append(K.cylinder(f'{name}_a{sx}', 0.04, 1.5, loc=(sx * 0.9, 0, 0.7), rot=(18, 0, 0), mat=M['pole'], coll_name=coll, collide=False, verts=8))
        objs.append(K.cylinder(f'{name}_b{sx}', 0.04, 1.5, loc=(sx * 0.9, 0.4, 0.7), rot=(-18, 0, 0), mat=M['pole'], coll_name=coll, collide=False, verts=8))
    objs.append(K.cylinder(name + '_bar', 0.035, 2.0, loc=(0, 0.2, 1.38), rot=(0, 90, 0), mat=M['pole'], coll_name=coll, collide=False, verts=8))
    for k in range(n):
        x = -0.75 + 1.5 * k / (n - 1)
        objs.append(K.cylinder(f'{name}_sp{k}', 0.018, 2.6, loc=(x, 0.0, 1.3), rot=(-12, 0, 0), mat=M['pole'], coll_name=coll, collide=False, verts=6))
        objs.append(K.cylinder(f'{name}_tip{k}', 0.03, 0.22, loc=(x, -0.27, 2.66), rot=(-12, 0, 0), mat=M['iron'], coll_name=coll, collide=False, verts=4, r2=0.0))
    ob = K.join(objs, name, origin=(0, 0, 0)); ob.location = loc; ob.rotation_euler = (0, 0, math.radians(yaw)); ob['collide'] = False
    return ob


def reeds(K, M, name, center, n=120, spread=(3, 1.2), H=1.6, seed=9, mat=None):
    R = random.Random(seed); bm = bmesh.new()
    for i in range(n):
        x = center[0] + R.gauss(0, spread[0]); y = center[1] + R.gauss(0, spread[1]); h = H * R.uniform(0.6, 1.2)
        lean = (R.uniform(-0.25, 0.25), R.uniform(-0.25, 0.25))
        geom = bmesh.ops.create_cone(bm, cap_ends=False, segments=3, radius1=0.018, radius2=0.002, depth=h)
        for v in geom['verts']:
            k = (v.co.z + h / 2) / h; v.co.x += x + lean[0] * k * h; v.co.y += y + lean[1] * k * h; v.co.z += center[2] + h / 2
    o = K.from_bmesh(name, bm, mat or K.mat_pbr('v8_reed', color=(0.42, 0.40, 0.20), rough=0.8), collide=False)
    o['no_lightmap'] = True
    return o
