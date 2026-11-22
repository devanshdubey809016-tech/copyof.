"""video_007 story assets shared by bank_hall and stockroom: the 1962 desk pens (plain / logo / chained), bead-chain segments,
the heavy cast-iron desk pen base, crimping pliers. Built along local +X (pens: origin at the tail / chain end) so shot keys
can orient them with a single basis. All story-specific: they stay in this project."""
import math, os, sys
import bpy, bmesh
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../production_engine/blender'))
import envkit as K
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')

PEN_L = 0.142          # pen length (tail -> tip)
SEG_L = 0.03           # bead-chain segment length (20 segments = 0.60 m = "two-foot radius")
N_SEG = 20


def mats():
    M = {}
    M['nickel'] = K.mat_pbr('chain_nickel', color=(0.80, 0.80, 0.78), rough=0.22, metal=1.0)
    M['chrome'] = K.mat_pbr('pen_chrome', color=(0.86, 0.86, 0.88), rough=0.12, metal=1.0)
    M['brass'] = K.mat_pbr('brass_polished', color=(0.80, 0.60, 0.30), rough=0.25, metal=1.0)
    M['cream'] = K.mat_pbr('pen_cream', color=(0.90, 0.88, 0.82), rough=0.3)
    M['navy'] = K.mat_pbr('pen_navy', color=(0.06, 0.10, 0.26), rough=0.28)
    M['black'] = K.mat_pbr('pen_black', color=(0.025, 0.025, 0.03), rough=0.35)
    M['iron'] = K.mat_pbr('cast_iron_black', color=(0.05, 0.05, 0.055), rough=0.45, metal=0.6)
    M['ink'] = K.mat_pbr('ink_refill', color=(0.12, 0.2, 0.55), rough=0.35)
    M['logo'] = K.mat_image('pen_logo', os.path.join(TEX, 'logo_band.png'), rough=0.3, alpha='mask')
    M['grip_red'] = K.mat_pbr('plier_grip', color=(0.62, 0.08, 0.06), rough=0.55)
    M['steel'] = K.mat_pbr('plier_steel', color=(0.55, 0.56, 0.58), rough=0.3, metal=1.0)
    return M


def _lx(name, prof, x0, mat, steps=24):
    """lathe along +X starting at x0 (profile (r, z) with z along the pen)."""
    return K.lathe(name, prof, loc=(x0, 0, 0), rot=(0, 90, 0), mat=mat, steps=steps, collide=False)


def pen(name, M, barrel='cream', logo=False, chained=False):
    """Desk ballpoint pen along +X: tail at x=0 (brass chain ferrule when chained), barrel, black grip, chrome cone + ball tip."""
    parts = []
    if chained:
        parts.append(_lx(name + '_fer', [(0, 0), (0.0035, 0), (0.0045, 0.003), (0.0048, 0.009), (0, 0.009)], 0, M['brass']))
        parts.append(_lx(name + '_eye', [(0, 0), (0.0016, 0), (0.0016, 0.004), (0, 0.004)], -0.0035, M['brass'], 12))
        x = 0.009
    else:
        parts.append(_lx(name + '_end', [(0, 0), (0.004, 0), (0.0055, 0.003), (0.0055, 0.006), (0, 0.006)], 0, M['chrome'])); x = 0.006
    parts.append(_lx(name + '_bar', [(0, 0), (0.0058, 0), (0.0060, 0.06), (0.0058, 0.103 - x), (0, 0.103 - x)], x, M[barrel]))
    parts.append(_lx(name + '_grp', [(0, 0), (0.0057, 0), (0.0054, 0.024), (0, 0.024)], 0.103, M['black']))
    parts.append(_lx(name + '_tip', [(0, 0), (0.0052, 0), (0.0042, 0.008), (0.0012, 0.0145), (0.0005, 0.0155), (0, 0.0155)], 0.127, M['chrome']))
    if logo:   # printed band on the barrel side (faces -Y in the pen frame)
        parts.append(K.decal(name + '_logo', M['logo'], (0.07, 0.0077), loc=(0.058, -0.00615, 0), rot=(90, 0, 0)))
    ob = K.join(parts, name, origin=(0, 0, 0))
    ob['no_lightmap'] = True
    return ob


def chain_seg(name, M, L=SEG_L, beads=7):
    """One rigid piece of ball chain along +X (origin at its start): nickel beads on a thin link wire."""
    bm = bmesh.new()
    for i in range(beads):
        x = (i + 0.5) * L / beads
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.0017, matrix=Matrix.Translation((x, 0, 0)))   # 3.4 mm beads: chunky enough to read on screen
    ob = K.from_bmesh(name, bm, M['nickel'], collide=False, smooth=True)
    rod = K.cylinder(name + '_w', 0.0006, L, loc=(L / 2, 0, 0), rot=(0, 90, 0), mat=M['nickel'], verts=6, bevel=0, collide=False)
    ob = K.join([ob, rod], name, origin=(0, 0, 0))
    ob['no_lightmap'] = True
    return ob


def basis(d, up=(0, 0, 1)):
    """rotation matrix taking local +X to d (local Z as close to `up` as possible)."""
    x = Vector(d).normalized(); u = Vector(up)
    if abs(x.dot(u)) > 0.98: u = Vector((0, 1, 0))
    y = u.cross(x).normalized(); z = x.cross(y)
    return Matrix((x, y, z)).transposed()


def place(ob, pos, d, up=(0, 0, 1)):
    ob.matrix_world = Matrix.Translation(pos) @ basis(d, up).to_4x4()
    return ob


def heavy_base(name, M, loc, lean_deg=35, face_y=1):
    """1950s cast-iron desk pen base: chamfered block, four hex bolt heads, a funnel socket leaning toward +Y*face_y.
    Returns (base object, socket point, pen axis direction). The pen tip sits in the socket."""
    x, y, z = loc
    parts = [K.box(name + '_blk', (0.13, 0.09, 0.028), loc=(x, y, z + 0.014), mat=M['iron'], bevel=0.008, collide=False)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(K.cylinder(f'{name}_bolt_{sx}_{sy}', 0.0068, 0.006, loc=(x + sx * 0.048, y + sy * 0.03, z + 0.031), mat=M['chrome'], verts=6, bevel=0.0006, collide=False))
            parts.append(K.cylinder(f'{name}_wsh_{sx}_{sy}', 0.0085, 0.0012, loc=(x + sx * 0.048, y + sy * 0.03, z + 0.0285), mat=M['chrome'], verts=16, bevel=0, collide=False))
    a = math.radians(lean_deg)
    d = Vector((0, math.sin(a) * face_y, math.cos(a)))
    sock = Vector((x, y - 0.012 * face_y, z + 0.028))
    funnel = K.lathe(name + '_sock', [(0, 0), (0.008, 0), (0.0105, 0.03), (0.0135, 0.034), (0.0118, 0.035), (0.0088, 0.006), (0, 0.006)], loc=sock, mat=M['brass'], steps=24, collide=False)
    funnel.rotation_euler = (-a * face_y, 0, 0)
    parts.append(funnel)
    ob = K.join(parts, name, origin=(x, y, z))
    ob['no_lightmap'] = True
    tip = sock + d * 0.012
    return ob, tip, d


def split_pen(name, M, tip, d, barrel='navy'):
    """Pen standing tip-down in a socket, in two parts: <name>_lower (chrome cone + black grip, stays in the socket; origin at the tip)
    and <name>_barrel (unscrews: barrel + ink refill end; origin at the thread joint, local +X along the pen away from the tip)."""
    lo = [_lx(name + '_lt', [(0, 0), (0.0005, 0), (0.0012, 0.001), (0.0042, 0.0075), (0.0052, 0.0155), (0, 0.0155)], 0, M['chrome']),
          _lx(name + '_lg', [(0, 0), (0.0054, 0), (0.0057, 0.03), (0, 0.03)], 0.0155, M['black'])]
    lower = K.join(lo, name + '_lower', origin=(0, 0, 0))
    hi = [_lx(name + '_bb', [(0, 0), (0.0058, 0), (0.006, 0.05), (0.0058, 0.094), (0, 0.094)], 0, M[barrel]),
          _lx(name + '_be', [(0, 0), (0.0055, 0), (0.004, 0.006), (0, 0.006)], 0.094, M['chrome']),
          _lx(name + '_bi', [(0, 0), (0.0022, 0), (0.0022, 0.016), (0, 0.016)], -0.016, M['ink'], 12),
          _lx(name + '_bt', [(0, 0), (0.0035, 0), (0.0035, 0.004), (0, 0.004)], -0.002, M['chrome'], 16),
          K.decal(name + '_logo', M['logo'], (0.07, 0.0077), loc=(0.047, -0.00615, 0), rot=(90, 0, 0))]   # printed band: shows the unscrewing spin
    barrel_ob = K.join(hi, name + '_barrel', origin=(0, 0, 0))
    place(lower, tip, d, up=(0, -1, 0))
    place(barrel_ob, Vector(tip) + Vector(d) * 0.0455, d, up=(0, -1, 0))
    for o in (lower, barrel_ob): o['no_lightmap'] = True
    return lower, barrel_ob


def pliers(name, M, loc):
    """Crimping pliers in two halves pivoting about local Z at the origin (jaws toward +X, handles toward -X).
    <name>_a and <name>_b; rotate each about Z by +/- half the opening angle."""
    out = []
    for k, s in (('a', 1), ('b', -1)):
        p = [K.box(f'{name}_{k}_jaw', (0.045, 0.007, 0.009), loc=(0.024, s * 0.0045, 0), mat=M['steel'], bevel=0.0015, collide=False),
             K.box(f'{name}_{k}_tooth', (0.008, 0.004, 0.007), loc=(0.042, s * 0.0015, 0), mat=M['steel'], bevel=0.001, collide=False),
             K.box(f'{name}_{k}_arm', (0.06, 0.007, 0.008), loc=(-0.028, s * 0.008, 0), rot=(0, 0, s * 10), mat=M['steel'], bevel=0.0015, collide=False),
             K.cylinder(f'{name}_{k}_grip', 0.0065, 0.1, loc=(-0.105, s * 0.022, 0), rot=(0, 90, s * 14), mat=M['grip_red'], verts=12, bevel=0.002, collide=False)]
        if k == 'a':
            p.append(K.cylinder(f'{name}_pivot', 0.007, 0.014, loc=(0, 0, 0), mat=M['chrome'], verts=16, bevel=0.001, collide=False))
        ob = K.join(p, f'{name}_{k}', origin=(0, 0, 0))
        ob.location = loc; ob['no_lightmap'] = True; out.append(ob)
    return out
