"""video_002 story assets shared by the lab and relay environments: the moth (3D: body, folded/spread wings with the painted
moth texture as cut-out decals, antennae, legs) and steel tweezers. Both are built at the world origin with an identity rest
rotation (envkit.join applies rotation) and then moved to their rest location."""
import os, math
import bpy, bmesh
import envkit as K

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')


def moth(name, loc, spread=1.0, scale=1.0, dynamic=True):
    """Moth ~4 cm wingspan (scale 1). Body along -Y (head at -Y), wings in the XY plane lifted by (1-spread)*35 deg (spread 1 = flat,
    pinned/taped; 0.4 = resting, wings half folded). Origin = thorax."""
    s = scale; wing = K.mat_image('moth_wing', os.path.join(TEX, 'moth.png'), rough=0.75, alpha='mask')
    body_m = K.mat_pbr('moth_body', color=(0.20, 0.15, 0.10), rough=0.8)
    leg_m = K.mat_pbr('moth_leg', color=(0.12, 0.09, 0.06), rough=0.8)
    parts = []
    lift = (1 - spread) * 35
    for sx in (-1, 1):   # each half of the painted moth on its own quad, hinged at the body
        bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); W = 0.046 * s
        u0, u1 = (0.0, 0.5) if sx < 0 else (0.5, 1.0)
        xs = (-W / 2, 0.0) if sx < 0 else (0.0, W / 2)
        vs = [bm.verts.new((xs[0], -W / 2, 0)), bm.verts.new((xs[1], -W / 2, 0)), bm.verts.new((xs[1], W / 2, 0)), bm.verts.new((xs[0], W / 2, 0))]
        f = bm.faces.new(vs)
        for l, c in zip(f.loops, ((u0, 1), (u1, 1), (u1, 0), (u0, 0))):   # image top (head) -> -Y
            l[uv].uv = c
        ob = K.from_bmesh(f'{name}_wing_{sx}', bm, wing, loc=(0, 0, 0.0015 * s), rot=(0, -sx * lift, 0), collide=False, keep_uv=True)
        parts.append(ob)
    parts.append(K.lathe(f'{name}_body', [(0, 0), (0.0014 * s, 0.002 * s), (0.0017 * s, 0.007 * s), (0.0013 * s, 0.014 * s), (0.0005 * s, 0.018 * s), (0, 0.019 * s)],
                         loc=(0, -0.006 * s, 0.0016 * s), rot=(-90, 0, 0), mat=body_m, steps=12, collide=False))
    parts.append(K.lathe(f'{name}_head', [(0, 0), (0.0014 * s, 0.001 * s), (0.0013 * s, 0.0025 * s), (0, 0.0032 * s)], loc=(0, -0.0095 * s, 0.0016 * s), rot=(90, 0, 0), mat=body_m, steps=10, collide=False))
    for sx in (-1, 1):
        parts.append(K.cylinder(f'{name}_ant_{sx}', 0.0003 * s, 0.012 * s, loc=(sx * 0.003 * s, -0.017 * s, 0.003 * s), rot=(-75, sx * 25, 0), mat=leg_m, verts=4, bevel=0, collide=False))
    ob = K.join(parts, name, origin=(0, 0, 0))
    ob.location = loc
    if dynamic:
        K.make_dynamic(ob)
    return ob


def tweezers(name, loc, scale=1.0, dynamic=True):
    """Fine-point steel tweezers, 12 cm. Origin = grip (finger pads); tips point along Blender -Y (= three.js +Z, the hand's
    forearm direction when attached with snap)."""
    s = scale; m = K.mat_pbr('tweezer_steel', color=(0.78, 0.79, 0.80), rough=0.22, metal=1.0); parts = []
    for sx in (-1, 1):
        bm = bmesh.new(); L = 0.12 * s
        prof = [(0.0, 0.003), (0.03, 0.0042), (0.075, 0.0036), (0.115, 0.0012), (0.12, 0.0006)]   # (along, half-width)
        top = []; bot = []
        for (u, hw) in prof:
            x = sx * (0.0045 * s * (1 - u / 0.12) ** 0.6 + 0.0008 * s)   # prongs converge to the tips
            top.append(bm.verts.new((x - hw * 0.25, -u * s + 0.04 * s, 0.0008 * s))); bot.append(bm.verts.new((x + hw * 0.25, -u * s + 0.04 * s, -0.0008 * s)))
        # flat strip: build quads between successive sections (width in X ~ hw, thickness in Z 1.6 mm)
        sec = []
        for (u, hw), _ in zip(prof, range(len(prof))):
            x = sx * (0.0045 * s * (1 - u / 0.12) ** 0.6 + 0.0008 * s); y = -u * s + 0.04 * s
            sec.append([bm.verts.new((x - hw * s, y, 0.0008 * s)), bm.verts.new((x + hw * s, y, 0.0008 * s)), bm.verts.new((x + hw * s, y, -0.0008 * s)), bm.verts.new((x - hw * s, y, -0.0008 * s))])
        for v in top + bot:
            bm.verts.remove(v)
        for a, b in zip(sec[:-1], sec[1:]):
            for k in range(4):
                bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
        bm.faces.new(list(reversed(sec[0]))); bm.faces.new(sec[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        parts.append(K.from_bmesh(f'{name}_prong_{sx}', bm, m, collide=False, smooth=True))
    parts.append(K.box(f'{name}_joint', (0.011 * s, 0.008 * s, 0.0016 * s), loc=(0, 0.044 * s, 0), mat=m, bevel=0.0005, collide=False))
    ob = K.join(parts, name, origin=(0, 0, 0))
    ob.location = loc
    if dynamic:
        K.make_dynamic(ob)
    return ob
