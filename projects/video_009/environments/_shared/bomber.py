"""video_009 major asset: generic 1943 four-engine heavy bomber (B-17-like silhouette; fictional serial), built with envkit + bmesh.

Aircraft frame (Blender): +X forward (nose), +Y port (left wing), +Z up; origin on the fuselage centre line at the wing root mid-chord.
Length 22.7 m, span 31.6 m. Parked: tail-down attitude PARK_PITCH (nose up) with main wheels + tail wheel on the ground; the origin then
sits PARK_Z above the ground (see park()).

build(K, name, tex_dir, holes=..., props='blades'|'disc', gear=True, coll='STATIC', seed=0) -> dict(body=obj, props=[4 objs], hole_pts=[...])
  holes: None | 'survivor' (wings outer panels, stabilisers, fin, rear fuselage) | list of extra regions
  The body is ONE joined object (identity rest rotation); props are separate objects with origins at their hubs (spin about local +X).
"""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

NAC_Y = (4.0, 8.3)                 # nacelle spanwise stations (both sides)
PROP_R = 1.78
PARK_PITCH = 9.0                  # deg nose-up on the ground
MAIN_WHEEL = (0.55, 4.0, -2.05, 0.62)    # x, |y|, z centre, radius
TAIL_WHEEL = (-8.1, 0.0, -1.0, 0.3)


def wing_le(y):  # main wing leading edge x, chord, z of chord line, thickness ratio at span station |y|
    a = min(1.0, max(0.0, (abs(y) - 1.1) / (15.4 - 1.1)))
    le = 2.6 + (-0.4 - 2.6) * a ** 0.9
    te = -3.2 + (-2.4 + 3.2) * a
    z = -0.35 + (abs(y) - 1.1) * math.tan(math.radians(4.5))
    t = 0.18 + (0.10 - 0.18) * a
    return le, le - te, z, t


def nacelle_front(y):
    le, c, z, t = wing_le(y); return le + 2.0, z - 0.02


def _airfoil(n=14, camber=0.02):
    """closed airfoil loop (u along chord 0=LE..1=TE, v thickness/chord units): upper TE->LE then lower LE->TE (no duplicate)."""
    us = [0.5 - 0.5 * math.cos(math.pi * i / n) for i in range(n + 1)]      # cosine spacing, 0..1
    def yt(u): return 5 * (0.2969 * math.sqrt(u) - 0.1260 * u - 0.3516 * u * u + 0.2843 * u ** 3 - 0.1036 * u ** 4)
    def yc(u): return camber * (2 * 0.4 * u - u * u) / 0.16 if u < 0.4 else camber * (1 - 0.8 + 2 * 0.4 * u - u * u) / 0.36
    up = [(u, yc(u) + 0.5 * yt(u)) for u in reversed(us)]
    lo = [(u, yc(u) - 0.5 * yt(u)) for u in us[1:-1]]
    return up + lo, len(up)


def lifting_surface(bm, stations, span_axis, thick_axis, camber=0.02, n=14, mats=None):
    """stations: [(le_point(Vector), chord, thickness_ratio, chord_scale_for_tip)], chord runs toward -X.
    thick_axis: unit vector of section 'up'. Returns created faces. mats: fn(face, u_lo, u_hi, is_upper, station_idx) -> material index."""
    loop, nup = _airfoil(n, camber)
    rings = []
    for (P, c, t) in stations:
        rings.append([bm.verts.new(Vector(P) + Vector((-u * c, 0, 0)) + thick_axis * (v * c * t)) for (u, v) in loop])
    faces = []; m = len(loop)
    for si, (a, b) in enumerate(zip(rings, rings[1:])):
        for i in range(m):
            j = (i + 1) % m
            f = bm.faces.new((a[i], a[j], b[j], b[i])); faces.append(f)
            if mats:
                f.material_index = mats(f, loop[i][0], loop[j][0], i < nup - 1, si)
    # caps
    f = bm.faces.new(list(reversed(rings[0]))); faces.append(f)
    f = bm.faces.new(rings[-1]); faces.append(f)
    return faces


def _mesh_obj(K, name, bm, mats, coll, smooth=True, collide=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    K.box_uv(me, 1.0)
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(name, me); K.coll(coll).objects.link(ob)
    for p in me.polygons: p.use_smooth = smooth
    ob['collide'] = collide
    try:
        me.set_sharp_from_angle(angle=math.radians(40))
    except Exception:
        pass
    return ob


def materials(K, tex_dir):
    M = dict(
        od=K.mat_pbr('bmb_olive', color=(0.235, 0.245, 0.16), rough=0.62),
        grey=K.mat_pbr('bmb_grey', color=(0.40, 0.41, 0.42), rough=0.6),
        boot=K.mat_pbr('bmb_deicer', color=(0.03, 0.03, 0.03), rough=0.75),
        dark=K.mat_pbr('bmb_dark', color=(0.05, 0.05, 0.05), rough=0.5),
        engine=K.mat_pbr('bmb_engine', color=(0.10, 0.10, 0.10), rough=0.45, metal=0.6),
        metal=K.mat_pbr('bmb_metal', color=(0.62, 0.63, 0.64), rough=0.32, metal=1.0),
        bare=K.mat_pbr('bmb_bare', color=(0.74, 0.74, 0.72), rough=0.28, metal=1.0),
        tyre=K.mat_pbr('bmb_tyre', color=(0.03, 0.03, 0.03), rough=0.85),
        blade=K.mat_pbr('bmb_blade', color=(0.03, 0.03, 0.035), rough=0.45),
        tip=K.mat_pbr('bmb_tip', color=(0.85, 0.65, 0.08), rough=0.5),
        glass=K.mat_glass('bmb_glass', color=(0.75, 0.82, 0.85), rough=0.05, style='thin'),
        hole=K.mat_pbr('bmb_hole', color=(0.012, 0.012, 0.012), rough=0.9),
        star=K.mat_image('bmb_star', f'{tex_dir}/insignia.png', rough=0.6, alpha='mask'),
        serial=K.mat_image('bmb_serial', f'{tex_dir}/serial.png', rough=0.6, alpha='mask'),
        disc=K.mat_image('bmb_propdisc', f'{tex_dir}/prop_disc.png', rough=0.6, alpha='blend'),
    )
    return M


ORDER = ['od', 'grey', 'boot', 'dark', 'engine', 'metal', 'bare', 'tyre', 'glass']


def _idx(k): return ORDER.index(k)


def fuselage(bm):
    prof = [(-10.66, 0.12, 0.20, 0.45), (-10.2, 0.34, 0.42, 0.42), (-9.0, 0.52, 0.62, 0.36), (-7.0, 0.72, 0.84, 0.27), (-5.0, 0.90, 1.02, 0.20),
            (-2.5, 1.06, 1.18, 0.14), (0.0, 1.15, 1.28, 0.12), (3.0, 1.18, 1.30, 0.12), (6.0, 1.15, 1.25, 0.10), (8.5, 1.07, 1.14, 0.05),
            (10.0, 0.97, 1.0, 0.02), (10.55, 0.90, 0.92, 0.0)]
    seg = 28; rings = []
    # densify along x
    xs = []
    for (a, b) in zip(prof, prof[1:]):
        k = max(2, int((b[0] - a[0]) / 0.7))
        for i in range(k):
            t = i / k; xs.append(tuple(a[j] + (b[j] - a[j]) * (0.5 - 0.5 * math.cos(math.pi * t)) if j else a[0] + (b[0] - a[0]) * t for j in range(4)))
    xs.append(prof[-1])
    for (x, w, h, zc) in xs:
        rings.append([bm.verts.new((x, w * math.sin(2 * math.pi * i / seg), zc + h * math.cos(2 * math.pi * i / seg))) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg; f = bm.faces.new((a[i], b[i], b[j], a[j]))
            ang = 2 * math.pi * (i + 0.5) / seg; f.material_index = _idx('grey') if math.cos(ang) < -0.25 else _idx('od')
    bm.faces.new(list(reversed(rings[0])))
    f = bm.faces.new(rings[-1]); f.material_index = _idx('dark')
    return xs


def build(K, name, tex_dir, holes='survivor', props='blades', gear=True, coll='STATIC', seed=0, hole_count=1.0, prop_phase=0.0, holes_separate=False):
    M = materials(K, tex_dir); mats = [M[k] for k in ORDER]
    parts = []
    # --- fuselage
    bm = bmesh.new(); fuselage(bm); parts.append(_mesh_obj(K, f'{name}_fus', bm, mats, coll))
    # --- main wing (both sides): boots on the leading edge of the outer panels, grey underside
    def wing_mats(f, u0, u1, upper, si):
        if min(u0, u1) < 0.06 and si >= 1: return _idx('boot')
        return _idx('od') if upper else _idx('grey')
    for sg in (1, -1):
        bm = bmesh.new(); st = []
        for yy in [0.6, 1.1, 2.6, 4.0, 5.6, 7.0, 8.3, 9.8, 11.5, 13.2, 14.6, 15.2]:
            le, c, z, t = wing_le(yy); st.append(((le, sg * yy, z), c, t))
        for yy, sc in ((15.5, 0.86), (15.72, 0.62), (15.82, 0.3)):     # rounded tip
            le, c, z, t = wing_le(15.2); c2 = c * sc; st.append(((le - (c - c2) * 0.42, sg * yy, z + (yy - 15.2) * 0.07), c2, t * (0.5 + 0.5 * sc)))
        lifting_surface(bm, st, None, Vector((0, 0, 1)), camber=0.025, mats=wing_mats)
        parts.append(_mesh_obj(K, f'{name}_wing{sg}', bm, mats, coll))
    # --- horizontal stabiliser
    for sg in (1, -1):
        bm = bmesh.new(); st = []
        for yy, le, c in ((0.3, -7.2, 3.0), (1.5, -7.55, 2.7), (3.5, -8.05, 2.15), (5.4, -8.55, 1.6), (6.2, -8.9, 1.2), (6.6, -9.25, 0.75), (6.75, -9.55, 0.35)):
            st.append(((le, sg * yy, 0.38), c, 0.11))
        lifting_surface(bm, st, None, Vector((0, 0, 1)), camber=0.0, mats=lambda f, u0, u1, up, si: _idx('od') if up else _idx('grey'))
        parts.append(_mesh_obj(K, f'{name}_stab{sg}', bm, mats, coll))
    # --- vertical fin with the long dorsal fillet
    bm = bmesh.new(); st = []
    for z, le, c in ((0.75, -2.0, 8.6), (1.05, -3.3, 7.3), (1.45, -4.9, 5.7), (2.0, -6.1, 4.5), (2.8, -7.2, 3.4), (3.6, -8.2, 2.4), (4.05, -8.85, 1.7), (4.3, -9.35, 1.1), (4.42, -9.7, 0.6)):
        st.append(((le, 0.0, z), c, 0.10 if z > 1.2 else 0.07))
    lifting_surface(bm, st, None, Vector((0, 1, 0)), camber=0.0, mats=lambda f, u0, u1, up, si: _idx('od'))
    parts.append(_mesh_obj(K, f'{name}_fin', bm, mats, coll))
    # --- nacelles + engine faces
    prop_hubs = []
    for sg in (1, -1):
        for yy in NAC_Y:
            x0, zc = nacelle_front(yy); r0 = 0.72 if yy < 6 else 0.68
            le, c, zw, t = wing_le(yy); xe = le - c - (0.35 if yy < 6 else -0.4)
            hw = 0.5 * t * c                              # wing half thickness at this station
            # (radius y, radius z, x): round cowling in front, then a fairing flattened into the wing, ending at / just past the TE
            prof = [(0.0, 0.0, x0 + 0.02), (r0 * 0.86, r0 * 0.86, x0), (r0, r0, x0 - 0.28), (r0 * 1.02, r0 * 1.02, x0 - 0.9), (r0 * 0.97, r0 * 0.95, x0 - 1.7),
                    (r0 * 0.86, max(hw * 1.25, r0 * 0.7), le - 0.5), (r0 * 0.66, hw * 1.12, le - c * 0.45), (r0 * 0.42, hw * 0.75, le - c * 0.85), (0.1, 0.08, xe)]
            bm = bmesh.new(); seg = 24; rings = []
            for (ry, rz, x) in prof:
                rings.append([bm.verts.new((x, sg * yy + ry * math.sin(2 * math.pi * i / seg), zc + rz * math.cos(2 * math.pi * i / seg))) for i in range(seg)])
            for k, (a, b) in enumerate(zip(rings, rings[1:])):
                for i in range(seg):
                    j = (i + 1) % seg; f = bm.faces.new((a[i], b[i], b[j], a[j]))
                    ang = 2 * math.pi * (i + 0.5) / seg
                    f.material_index = _idx('engine') if k == 0 else (_idx('grey') if math.cos(ang) < -0.3 else _idx('od'))
            bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
            parts.append(_mesh_obj(K, f'{name}_nac{sg}_{yy}', bm, mats, coll))
            # cowl flaps ring line + exhaust stub under the nacelle (turbo)
            parts.append(K.cylinder(f'{name}_turbo{sg}_{yy}', 0.17, 0.5, loc=(x0 - 2.4, sg * yy, zc - r0 * 0.92), rot=(0, 90, 0), mat=M['metal'], verts=14, bevel=0, coll_name=coll, collide=False))
            prop_hubs.append((x0 + 0.32, sg * yy, zc))
    # --- nose glazing + frame, cockpit, turrets, guns
    bm = bmesh.new(); seg = 28; rings = []
    for (x, r) in ((10.5, 0.93), (11.0, 0.86), (11.5, 0.72), (11.85, 0.52), (12.05, 0.3), (12.15, 0.08)):
        rings.append([bm.verts.new((x, r * math.sin(2 * math.pi * i / seg), r * 1.02 * math.cos(2 * math.pi * i / seg))) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg; bm.faces.new((a[i], b[i], b[j], a[j]))
    parts.append(_mesh_obj(K, f'{name}_nose', bm, [M['glass']], coll))
    for k, x in enumerate((10.52, 11.25, 11.8)):    # nose frames
        r = {10.52: 0.935, 11.25: 0.8, 11.8: 0.56}[x]
        parts.append(K.cylinder(f'{name}_nfr{k}', r + 0.012, 0.05, loc=(x, 0, 0), rot=(0, 90, 0), mat=M['dark'], verts=28, bevel=0, coll_name=coll, collide=False))
    cock = K.extrude(f'{name}_cockpit', [(6.4, 0.0), (8.95, 0.0), (8.25, 0.62), (6.7, 0.66)], 1.5, loc=(0, 0.75, 0), rot=(90, 0, 0), mat=M['glass'], coll_name=coll, collide=False)
    cock.location = (0, 0.75, 1.0); parts.append(cock)
    for k, (x0, z0, x1, z1) in enumerate(((8.95, 1.0, 8.25, 1.62), (7.6, 1.0, 7.5, 1.645), (6.4, 1.0, 6.7, 1.66))):
        for sy in (0.76, -0.76, 0.0):
            L = math.hypot(x1 - x0, z1 - z0); a = math.degrees(math.atan2(x1 - x0, z1 - z0))
            parts.append(K.box(f'{name}_cfr{k}_{sy}', (0.05, 0.05, L), loc=((x0 + x1) / 2, sy, (z0 + z1) / 2), rot=(0, a, 0), mat=M['dark'], bevel=0, coll_name=coll, collide=False))
    parts.append(K.box(f'{name}_croof', (1.6, 1.54, 0.05), loc=(7.47, 0, 1.655), mat=M['dark'], bevel=0, coll_name=coll, collide=False))
    # top turret (glass dome on a ring) + twin guns
    tt = K.lathe(f'{name}_ttur', [(0.58, 0.0), (0.56, 0.18), (0.48, 0.36), (0.3, 0.5), (0.0, 0.56)], loc=(5.5, 0, 1.22), mat=M['glass'], steps=28, coll_name=coll, collide=False); parts.append(tt)
    parts.append(K.cylinder(f'{name}_tring', 0.6, 0.12, loc=(5.5, 0, 1.22), mat=M['dark'], verts=28, bevel=0, coll_name=coll, collide=False))
    for sy in (0.12, -0.12):
        parts.append(K.cylinder(f'{name}_tgun{sy}', 0.025, 1.3, loc=(6.15, sy, 1.55), rot=(0, 82, 0), mat=M['dark'], verts=8, bevel=0, coll_name=coll, collide=False))
    # ball turret under the waist
    parts.append(K.lathe(f'{name}_ball', [(0.0, -0.56), (0.4, -0.4), (0.56, 0.0), (0.4, 0.4), (0.0, 0.56)], loc=(-1.2, 0, -1.42), mat=M['grey'], steps=28, coll_name=coll, collide=False))
    parts.append(K.cylinder(f'{name}_ballwin', 0.2, 0.05, loc=(-0.72, 0, -1.55), rot=(0, 70, 0), mat=M['glass'], verts=20, bevel=0, coll_name=coll, collide=False))
    for sy in (0.12, -0.12):
        parts.append(K.cylinder(f'{name}_bgun{sy}', 0.025, 1.2, loc=(-0.3, sy, -1.66), rot=(0, 95, 0), mat=M['dark'], verts=8, bevel=0, coll_name=coll, collide=False))
    # chin turret + tail guns + waist windows/guns
    parts.append(K.lathe(f'{name}_chin', [(0.0, -0.32), (0.3, -0.18), (0.36, 0.0), (0.33, 0.1)], loc=(10.9, 0, -0.85), mat=M['grey'], steps=20, coll_name=coll, collide=False))
    for sy in (0.1, -0.1):
        parts.append(K.cylinder(f'{name}_cgun{sy}', 0.022, 0.9, loc=(11.45, sy, -0.98), rot=(0, 90, 0), mat=M['dark'], verts=8, bevel=0, coll_name=coll, collide=False))
        parts.append(K.cylinder(f'{name}_tlgun{sy}', 0.022, 0.8, loc=(-11.0, sy, 0.42), rot=(0, 90, 0), mat=M['dark'], verts=8, bevel=0, coll_name=coll, collide=False))
    parts.append(K.box(f'{name}_tailwin', (0.3, 0.42, 0.34), loc=(-10.55, 0, 0.5), mat=M['glass'], bevel=0, coll_name=coll, collide=False))
    for sy in (1, -1):
        parts.append(K.box(f'{name}_waist{sy}', (1.3, 0.06, 0.55), loc=(-3.6, sy * 1.02, 0.42), mat=M['dark'], bevel=0, coll_name=coll, collide=False))
        parts.append(K.cylinder(f'{name}_wgun{sy}', 0.022, 1.0, loc=(-3.6, sy * 1.35, 0.42), rot=(90, 0, 0), mat=M['dark'], verts=8, bevel=0, coll_name=coll, collide=False))
        for k in range(4):    # side windows of the radio room / nose
            parts.append(K.box(f'{name}_swin{sy}_{k}', (0.32, 0.05, 0.24), loc=(9.3 - 0.45 * k if k < 2 else -0.2 - 0.5 * (k - 2), sy * (1.03 if k < 2 else 1.13), 0.45), mat=M['glass'], bevel=0, coll_name=coll, collide=False))
    parts.append(K.cylinder(f'{name}_mast', 0.03, 0.6, loc=(3.2, 0, 1.6), rot=(0, -20, 0), mat=M['dark'], verts=6, bevel=0, coll_name=coll, collide=False))
    # --- insignia + serial: grids conformed (ray-cast) onto the skin, 6 mm proud
    T = _bvhs([p for p in parts if any(k in p.name for k in ('_wing', '_fus', '_fin'))])
    for sy in (1, -1):
        parts.append(conform_decal(K, f'{name}_star_f{sy}', M['star'], (2.0, 1.0), (-6.1, sy * 3.0, 0.36), Vector((0, -sy, 0)), Vector((1, 0, 0)) if sy < 0 else Vector((-1, 0, 0)), T, coll))
        parts.append(conform_decal(K, f'{name}_serial{sy}', M['serial'], (2.0, 0.5), (-8.2, sy * 3.0, 2.45), Vector((0, -sy, 0)), Vector((1, 0, 0)) if sy < 0 else Vector((-1, 0, 0)), T, coll))
    parts.append(conform_decal(K, f'{name}_star_wl', M['star'], (3.0, 1.5), (-1.1, 11.2, 4.0), Vector((0, 0, -1)), Vector((0, 1, 0)), T, coll))
    parts.append(conform_decal(K, f'{name}_star_wr', M['star'], (3.0, 1.5), (-1.1, -11.2, -4.0), Vector((0, 0, 1)), Vector((0, -1, 0)), T, coll))
    # --- landing gear
    if gear:
        for sg in (1, -1):
            x, y, z, r = MAIN_WHEEL
            parts.append(K.cylinder(f'{name}_tyre{sg}', r, 0.42, loc=(x, sg * y, z), rot=(90, 0, 0), mat=M['tyre'], verts=32, bevel=0.06, coll_name=coll, collide=False))
            parts.append(K.cylinder(f'{name}_hub{sg}', r * 0.5, 0.44, loc=(x, sg * y, z), rot=(90, 0, 0), mat=M['metal'], verts=20, bevel=0, coll_name=coll, collide=False))
            for dy in (-0.27, 0.27):
                parts.append(K.box(f'{name}_strut{sg}{dy}', (0.12, 0.08, 1.55), loc=(x + 0.05, sg * y + dy, z + 0.85), rot=(0, -8, 0), mat=M['metal'], bevel=0, coll_name=coll, collide=False))
        x, y, z, r = TAIL_WHEEL
        parts.append(K.cylinder(f'{name}_ttyre', r, 0.18, loc=(x, 0, z), rot=(90, 0, 0), mat=M['tyre'], verts=24, bevel=0.03, coll_name=coll, collide=False))
        parts.append(K.box(f'{name}_tstrut', (0.1, 0.1, 0.55), loc=(x + 0.12, 0, z + 0.35), rot=(0, -20, 0), mat=M['metal'], bevel=0, coll_name=coll, collide=False))
    # --- bullet holes, ray-cast onto the surfaces before joining
    hole_pts = []
    if holes:
        hole_pts = add_holes(K, name, parts, M, coll, seed, hole_count)
        if not holes_separate: parts.append(bpy.data.objects[f'{name}_holes'])
    body = K.join(parts, name, origin=(0, 0, 0)); body['collide'] = False
    # --- propellers (separate, origin at hub, spin about local +X)
    props_out = []
    for k, (hx, hy, hz) in enumerate(prop_hubs):
        props_out.append(propeller(K, f'{name}_prop{k}', M, (hx, hy, hz), mode=props, coll=coll, phase=prop_phase + 37 * k))
    return dict(body=body, props=props_out, hubs=prop_hubs, holes=hole_pts, holes_obj=bpy.data.objects.get(f'{name}_holes') if holes_separate else None)


def propeller(K, name, M, hub, mode='blades', coll='STATIC', phase=0.0):
    parts = [K.lathe(name + '_spin', [(0.26, 0.0), (0.24, 0.16), (0.16, 0.3), (0.0, 0.38)], loc=(0, 0, 0), rot=(0, 90, 0), mat=M['metal'], steps=20, coll_name=coll, collide=False)]
    if mode == 'blades':
        for b in range(3):
            a = math.radians(phase + 120 * b)
            bm = bmesh.new(); pts = []
            prof = [(0.2, 0.09), (0.45, 0.13), (0.9, 0.135), (1.35, 0.115), (1.62, 0.085), (PROP_R, 0.04)]
            for r, w in prof:
                pts.append((r, w))
            vs = []
            for side in (1, -1):
                for r, w in (prof if side == 1 else list(reversed(prof))):
                    vs.append((r, side * w))
            ring_a = [bm.verts.new((0.035, w, r)) for r, w in vs]; ring_b = [bm.verts.new((-0.035, w * 0.92, r)) for r, w in vs]
            m = len(vs)
            for i in range(m):
                j = (i + 1) % m; f = bm.faces.new((ring_a[i], ring_a[j], ring_b[j], ring_b[i])); f.material_index = 1 if vs[i][0] > 1.55 else 0
            bm.faces.new(ring_a); bm.faces.new(list(reversed(ring_b)))
            for v in bm.verts:     # twist + rotate to blade angle
                tw = math.radians(28 * (1 - v.co.z / PROP_R) + 6)
                y, x = v.co.y, v.co.x; v.co.x, v.co.y = x * math.cos(tw) - y * math.sin(tw), x * math.sin(tw) + y * math.cos(tw)
                y, z = v.co.y, v.co.z; v.co.y, v.co.z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
            parts.append(_mesh_obj(K, f'{name}_b{b}', bm, [M['blade'], M['tip']], coll, smooth=False))
    else:
        bm = bmesh.new(); seg = 40
        c = bm.verts.new((0.0, 0, 0)); rim = [bm.verts.new((0.0, PROP_R * math.cos(2 * math.pi * i / seg), PROP_R * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
        uv_l = bm.loops.layers.uv.new('UVMap')
        for i in range(seg):
            j = (i + 1) % seg; f = bm.faces.new((c, rim[i], rim[j]))
            for l in f.loops:
                l[uv_l].uv = (0.5 + l.vert.co.y / (2 * PROP_R), 0.5 + l.vert.co.z / (2 * PROP_R))
        me = bpy.data.meshes.new(name + '_disc'); bm.to_mesh(me); bm.free(); me.materials.append(M['disc'])
        ob = bpy.data.objects.new(name + '_disc', me); K.coll(coll).objects.link(ob); ob['collide'] = False; parts.append(ob)
    ob = K.join(parts, name, origin=(0, 0, 0)); ob.location = hub; ob['collide'] = False
    return ob


def _bvhs(objs):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for p in objs:
        bm = bmesh.new(); bm.from_object(p, dg); bm.transform(p.matrix_world); out.append((p.name, BVHTree.FromBMesh(bm))); bm.free()
    return out


def conform_decal(K, name, mat, size, origin, d, u_axis, T, coll, nx=16, ny=8, off=0.006):
    """decal grid (UV 0..1) centred on the ray origin + d, u along u_axis, v = d x u; vertices ray-cast along d onto the nearest surface."""
    d = d.normalized(); u = u_axis.normalized(); v = d.cross(u).normalized()
    if v.z < 0 and abs(d.z) < 0.5: v = -v
    o = Vector(origin); bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); G = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            a, b = (i / nx - 0.5) * size[0], (j / ny - 0.5) * size[1]; q = o + u * a + v * b
            best = None
            for nm, t in T:
                h = t.ray_cast(q, d, 20)
                if h[0] is not None and (best is None or (h[0] - q).length < (best[0] - q).length): best = h
            p = best[0] - d * off if best else q + d * 3
            row.append(bm.verts.new(p))
        G.append(row)
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]))
            for l, (ii, jj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                l[uvl].uv = (ii / nx, jj / ny)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); K.coll(coll).objects.link(ob); ob['collide'] = False
    for p in me.polygons: p.use_smooth = True
    return ob


def add_holes(K, name, parts, M, coll, seed, count=1.0):
    """bullet / flak holes: dark irregular disc + torn bare-metal petals, ray-cast onto the outer wing panels (top + bottom), stabilisers,
    fin and rear fuselage. Avoids the nacelles (|y - NAC_Y| > 1.3) and the cockpit/nose. Returns [(pos, normal)] in the aircraft frame."""
    rng = random.Random(seed)
    dg = bpy.context.evaluated_depsgraph_get()
    targets = {}
    for p in parts:
        if any(s in p.name for s in ('_wing', '_stab', '_fin', '_fus')):
            bm = bmesh.new(); bm.from_object(p, dg); bm.transform(p.matrix_world); targets[p.name] = BVHTree.FromBMesh(bm); bm.free()
    out = []
    def shoot(n, xr, yr, zdir, keys, avoid_nac=True):
        k = 0; tries = 0; dv = Vector((0, 0, -1 if zdir == 'down' else 1))
        while k < n and tries < n * 30:
            tries += 1
            x, y = rng.uniform(*xr), rng.uniform(*yr)
            if avoid_nac and any(abs(abs(y) - ny) < 1.35 for ny in NAC_Y): continue
            o = Vector((x, y, 8 if zdir == 'down' else -8)); best = None
            for nm, T in targets.items():
                if not any(key in nm for key in keys): continue
                hit = T.ray_cast(o, dv, 20)
                if hit[0] is not None and (best is None or (o - hit[0]).length < (o - best[0]).length): best = hit
            if best is None: continue
            p, nrm = best[0], best[1]
            if nrm.dot(dv) > 0: nrm = -nrm
            out.append((p.copy(), nrm.copy())); k += 1
    N = lambda v: max(1, int(round(v * count)))
    for sg in (1, -1):
        shoot(N(26), (-3.0, 0.4), tuple(sorted((sg * 1.6, sg * 15.0))), 'down', ['_wing'])
        shoot(N(10), (-3.0, 0.4), tuple(sorted((sg * 1.6, sg * 15.0))), 'up', ['_wing'])
        shoot(N(9), (-10.0, -7.4), tuple(sorted((sg * 0.9, sg * 6.4))), 'down', ['_stab'])
    # fin + rear fuselage from the sides
    for sg in (1, -1):
        for k in range(N(8)):
            x = rng.uniform(-10.2, -6.5); z = rng.uniform(1.4, 3.9)
            o = Vector((x, 6 * sg, z)); dv = Vector((0, -sg, 0)); hit = targets[f'{name}_fin'].ray_cast(o, dv, 20)
            if hit[0] is not None: out.append((hit[0].copy(), (hit[1] if hit[1].dot(dv) < 0 else -hit[1]).copy()))
        for k in range(N(12)):
            x = rng.uniform(-9.5, -2.8); z = rng.uniform(-0.3, 0.9)
            o = Vector((x, 6 * sg, z)); dv = Vector((0, -sg, 0)); hit = targets[f'{name}_fus'].ray_cast(o, dv, 20)
            if hit[0] is not None and abs(x + 6.1) > 1.25: out.append((hit[0].copy(), (hit[1] if hit[1].dot(dv) < 0 else -hit[1]).copy()))
    # geometry
    bm = bmesh.new()
    for (p, n) in out:
        r = rng.uniform(0.035, 0.075) if rng.random() < 0.85 else rng.uniform(0.09, 0.16)     # bullets / flak
        t1 = n.orthogonal().normalized(); t2 = n.cross(t1).normalized(); m = 11
        c = bm.verts.new(p + n * 0.004)
        rim = []
        for i in range(m):
            a = 2 * math.pi * i / m; rr = r * rng.uniform(0.7, 1.15)
            rim.append(bm.verts.new(p + n * 0.004 + (t1 * math.cos(a) + t2 * math.sin(a)) * rr))
        for i in range(m):
            f = bm.faces.new((c, rim[i], rim[(i + 1) % m])); f.material_index = 0
        for i in range(m):     # torn petals: bare aluminium triangles bent outwards
            if rng.random() < 0.35: continue
            a0, a1 = 2 * math.pi * i / m, 2 * math.pi * (i + 1) / m; am = (a0 + a1) / 2
            ro = r * rng.uniform(1.35, 1.8)
            v0 = rim[i]; v1 = rim[(i + 1) % m]
            v2 = bm.verts.new(p + n * rng.uniform(0.006, 0.03) + (t1 * math.cos(am) + t2 * math.sin(am)) * ro)
            f = bm.faces.new((v0, v1, v2)); f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f'{name}_holes'); bm.to_mesh(me); bm.free(); K.box_uv(me, 1.0)
    me.materials.append(M['hole']); me.materials.append(M['bare'])
    ob = bpy.data.objects.new(f'{name}_holes', me); K.coll(coll).objects.link(ob); ob['collide'] = False
    return [(tuple(p), tuple(n)) for p, n in out]


def park_transform(x, y, yaw, ground=0.0):
    """Blender loc/rot for a parked aircraft: tail-down pitch, wheels on the ground. Returns (loc, rot_deg) for keys / object placement."""
    p = math.radians(PARK_PITCH)
    # rotate main-wheel bottom point about origin by pitch (nose up = rotation -p about +Y), place it on the ground
    mx, mz = MAIN_WHEEL[0], MAIN_WHEEL[2] - MAIN_WHEEL[3]
    zb = -mx * math.sin(-p) + mz * math.cos(-p)
    xb = mx * math.cos(-p) + mz * math.sin(-p)
    return (x, y, ground - zb), (0.0, -PARK_PITCH, yaw)
