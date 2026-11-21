"""Elevator car operating panel (story asset of video_001), shared by `tower` (in the cab), `panel` (macro cutaway) and,
in 'brass' style, `lobby1990`. Built in a local frame: faceplate in the X-Z plane, front face toward -Y, origin at the
faceplate centre. place(origin, rotz) maps it into the environment.

Names (DYNAMIC unless noted): <p>_btn_close (cap + icon), <p>_glow_close (press flash), <p>_digit_N (floor display 1..12),
<p>_fire_key (3D key in the switch, hidden until inserted)."""
import math, os, bpy, bmesh
from mathutils import Vector, Matrix, Euler
import envkit as K

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')
FLOOR_ROWS = [(12, 11), (10, 9), (8, 7), (6, 5), (4, 3), (2, 1)]


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    for o in objs:                         # bake modifiers before joining
        bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); objs[0].name = name; return objs[0]


class Placer:
    def __init__(self, origin, rotz):
        self.o = Vector(origin); self.rz = rotz; self.R = Matrix.Rotation(math.radians(rotz), 3, 'Z')

    def p(self, x, y, z):
        return tuple(self.o + self.R @ Vector((x, y, z)))

    def r(self, rx=0, ry=0, rz=0):
        return (rx, ry, rz + self.rz)


def build_panel(pre, origin, rotz, style='modern', coll='STATIC', fire=True, display=True, mats=None):
    P = Placer(origin, rotz); M = mats or {}
    face_mat = M.get('face') or (K.mat_pbr(f'{pre}_face', lib='steel_brushed_01', tile=0.4) if style == 'modern' else K.mat_pbr(f'{pre}_face', color=(0.78, 0.56, 0.24), rough=0.28, metal=1.0))
    cap_mat = K.mat_pbr(f'{pre}_cap', color=(0.72, 0.73, 0.75), rough=0.25, metal=1.0)
    bezel = K.mat_pbr(f'{pre}_bezel', color=(0.05, 0.05, 0.055), rough=0.4)
    ring_on = K.mat_emit(f'{pre}_ring', color=(0.55, 0.75, 1.0) if style == 'modern' else (1.0, 0.72, 0.35), strength=1.2)
    flash = K.mat_emit(f'{pre}_flash', color=(0.6, 0.85, 1.0) if style == 'modern' else (1.0, 0.8, 0.4), strength=8.0)
    out = {}
    W, H, T = 0.24, 0.95, 0.012
    out['face'] = K.box(f'{pre}_faceplate', (W, T, H), loc=P.p(0, 0, 0), rot=P.r(), mat=face_mat, bevel=0.002, coll_name=coll, collide=True)
    for sx in (-1, 1):                                                                           # screws
        for sz in (-1, 1):
            K.cylinder(f'{pre}_screw_{sx}{sz}', 0.005, 0.003, loc=P.p(sx * (W / 2 - 0.016), -T / 2 - 0.0015, sz * (H / 2 - 0.016)), rot=P.r(90, 0, 0), mat=cap_mat, verts=12, bevel=0, coll_name=coll, collide=False)

    def button(name, x, z, icon, dyn=False):
        y0 = -T / 2
        ring = K.cylinder(f'{pre}_ring_{name}', 0.0215, 0.003, loc=P.p(x, y0 - 0.0015, z), rot=P.r(90, 0, 0), mat=ring_on, verts=32, bevel=0, coll_name=coll, collide=False)
        bz = K.cylinder(f'{pre}_bezel_{name}', 0.0195, 0.004, loc=P.p(x, y0 - 0.003, z), rot=P.r(90, 0, 0), mat=bezel, verts=32, bevel=0.0008, coll_name=coll, collide=False)
        cap = K.cylinder(f'{pre}_capb_{name}', 0.0165, 0.006, loc=P.p(x, y0 - 0.006, z), rot=P.r(90, 0, 0), mat=cap_mat, verts=32, bevel=0.0012, coll_name=coll, collide=False)
        dec = K.decal(f'{pre}_icon_{name}', K.mat_image(f'{pre}_iconmat_{name}', os.path.join(TEX, f'btn_{icon}.png'), rough=0.35, metal=0.6), (0.024, 0.024), loc=P.p(x, y0 - 0.0092, z), rot=P.r(90, 0, 0), coll_name=coll)
        b = join([cap, dec], f'{pre}_btn_{name}')
        if dyn:
            K.make_dynamic(b)
        return b
    zs = [0.28 - i * 0.062 for i in range(6)]
    for (a, b), z in zip(FLOOR_ROWS, zs):
        button(str(a), -0.048, z, str(a)); button(str(b), 0.048, z, str(b))
    button('open', -0.048, -0.15, 'open'); out['close'] = button('close', 0.048, -0.15, 'close', dyn=True)
    g = K.cylinder(f'{pre}_glow_close', 0.0225, 0.0035, loc=P.p(0.048, -T / 2 - 0.0016, -0.15), rot=P.r(90, 0, 0), mat=flash, verts=32, bevel=0, coll_name=coll, collide=False)
    K.make_dynamic(g); out['glow'] = g
    button('alarm', -0.048, -0.225, 'alarm')
    if fire:
        K.decal(f'{pre}_fire_label', K.mat_image(f'{pre}_firelabel', os.path.join(TEX, 'fire_label.png'), rough=0.5), (0.12, 0.06), loc=P.p(0, -T / 2 - 0.0008, -0.37), rot=P.r(90, 0, 0), coll_name=coll)
        K.cylinder(f'{pre}_keyswitch', 0.017, 0.012, loc=P.p(0.0, -T / 2 - 0.006, -0.30), rot=P.r(90, 0, 0), mat=cap_mat, verts=32, bevel=0.0015, coll_name=coll, collide=False)
        K.box(f'{pre}_keyslot', (0.003, 0.002, 0.016), loc=P.p(0.0, -T / 2 - 0.0122, -0.30), rot=P.r(), mat=bezel, bevel=0, coll_name=coll, collide=False)
        brass = K.mat_pbr(f'{pre}_keybrass', color=(0.85, 0.65, 0.3), rough=0.3, metal=1.0)
        blade = K.box(f'{pre}_keyblade', (0.0025, 0.03, 0.012), loc=P.p(0.0, -T / 2 - 0.02, -0.30), rot=P.r(), mat=brass, bevel=0.0005, coll_name=coll, collide=False)
        bow = K.cylinder(f'{pre}_keybow', 0.014, 0.003, loc=P.p(0.0, -T / 2 - 0.043, -0.30), rot=P.r(0, 90, 0), mat=brass, verts=24, bevel=0.0005, coll_name=coll, collide=False)
        key = join([blade, bow], f'{pre}_fire_key'); K.make_dynamic(key); key.scale = (0.001, 0.001, 0.001); out['key'] = key   # hidden until inserted
    if display:
        K.box(f'{pre}_display', (0.15, 0.004, 0.075), loc=P.p(0, -T / 2 - 0.002, 0.39), rot=P.r(), mat=bezel, bevel=0.001, coll_name=coll, collide=False)
        for n in range(1, 13):
            d = K.decal(f'{pre}_digit_{n}', K.mat_image(f'{pre}_digitmat_{n}', os.path.join(TEX, f'floor_{n}.png'), emissive=3.0), (0.065, 0.065), loc=P.p(0.025, -T / 2 - 0.0045, 0.39), rot=P.r(90, 0, 0), coll_name='DYNAMIC')
            if n != 1:
                d.scale = (0.001, 0.001, 0.001)   # shots switch floors by scale keys
        K.decal(f'{pre}_arrow', K.mat_image(f'{pre}_arrowmat', os.path.join(TEX, 'arrow_up.png'), emissive=2.0), (0.04, 0.04), loc=P.p(-0.045, -T / 2 - 0.0045, 0.39), rot=P.r(90, 0, 0), coll_name=coll)
    return out
