"""video_006 story asset: a 1970s-80s general-cargo freighter (fictional MV CORAL MERIDIAN and three sister liveries).
Ship frame (Blender): bow +X, port +Y, main deck at z = 0 at the side, keel z = -11. LOA 120 m, beam 18 m.
Light (ballast-empty) waterline z = -7.5 (draft 3.5 m); ballasted / flooded waterline z = -1.4 (6.1 m = 20 ft deeper).
Red antifouling below z = -5.0. Used by deck (static, high detail, hull above z_cut) and sea (joined DYNAMIC, whole hull).

build(K, prefix, livery, detail='deck'|'far', z_cut=None, coll='STATIC') -> list of objects
"""
import math, os, bmesh, bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, 'tex')
L_HALF, BEAM, KEEL = 60.0, 18.0, -11.0
WL_LIGHT, WL_DEEP, PAINT = -7.5, -1.4, -5.0
HOUSE = (-54.0, -42.0)            # superstructure x range (front face at -42)
HATCHES = [(-36, -24), (-20, -8), (-4, 8), (12, 24), (28, 40)]
FC_X = 47.0                       # forecastle break
LIVERIES = {
    'meridian': dict(hull=(0.035, 0.04, 0.05), boot=(0.42, 0.07, 0.05), deck=(0.17, 0.23, 0.19), house=(0.78, 0.78, 0.76), crane=(0.72, 0.56, 0.20),
                     hatch=(0.30, 0.36, 0.42), funnel=(0.78, 0.78, 0.76), band=(0.12, 0.32, 0.55), name='name_bow.png'),
    'nordic':   dict(hull=(0.10, 0.20, 0.36), boot=(0.40, 0.08, 0.06), deck=(0.30, 0.12, 0.10), house=(0.80, 0.80, 0.78), crane=(0.75, 0.75, 0.72),
                     hatch=(0.55, 0.40, 0.12), funnel=(0.10, 0.20, 0.36), band=(0.85, 0.75, 0.2), name='name_b.png'),
    'atlas':    dict(hull=(0.10, 0.25, 0.15), boot=(0.42, 0.10, 0.07), deck=(0.30, 0.30, 0.28), house=(0.82, 0.80, 0.74), crane=(0.62, 0.62, 0.60),
                     hatch=(0.45, 0.30, 0.18), funnel=(0.10, 0.10, 0.10), band=(0.8, 0.2, 0.1), name='name_c.png'),
    'lucia':    dict(hull=(0.30, 0.31, 0.32), boot=(0.38, 0.09, 0.07), deck=(0.28, 0.22, 0.18), house=(0.76, 0.74, 0.70), crane=(0.70, 0.45, 0.15),
                     hatch=(0.20, 0.30, 0.25), funnel=(0.55, 0.15, 0.10), band=(0.9, 0.9, 0.85), name='name_d.png'),
}


def z_bottom(x):
    return KEEL + (5.0 * ((-38.0 - x) / 22.0) ** 1.5 if x < -38 else 0.0)


def z_top(x):
    u = min(1.0, max(0.0, (x - (FC_X - 1.0)) / 2.0)); u = u * u * (3 - 2 * u)
    return 1.05 + 2.4 * u


def hb(x, z):
    """half breadth of the moulded hull at (x, z)"""
    h = BEAM / 2
    zb = z_bottom(x); r = 1.8
    if z < zb + r:                                  # bilge radius
        dz = zb + r - z; h = h - r + math.sqrt(max(0.0, r * r - dz * dz))
    if x > 28:                                      # bow: fine entrance, raked stem, a little flare above water
        xs = 56.5 + 3.5 * (z - KEEL) / 14.5
        s = min(1.0, max(0.0, (x - 28) / (xs - 28)))
        flare = 1.0 + 0.10 * max(0.0, min(1.0, (z + 4) / 6)) * s
        h = h * max(0.0, 1 - s ** 2.1) ** 0.75 * flare
        if s >= 1.0: h = 0.0
    if x < -38:                                     # stern: rounded run below water, transom above
        u = (-38 - x) / 22.0
        h *= 0.80 + 0.20 * (1 - u * u)
        if z < -5: h *= 1 - 0.55 * u * min(1.0, (-5 - z) / 5.0)
    return max(h, 0.0)


def stem_x(z):
    return 56.5 + 3.5 * (z - KEEL) / 14.5


def _hull(K, prefix, lv, z_cut, coll, detail):
    xs = [-60 + i * 2.0 for i in range(0, 15)] + [-32 + i * 6.0 for i in range(1, 10)] + [26 + i * 1.5 for i in range(1, 25)]
    xs = sorted(set(round(x, 3) for x in xs if x <= 61.5))
    zs = [-11.0, -10.75, -10.4, -9.9, -9.2, -8.5, -7.5, -6.25, PAINT, -3.5, -2.0, -0.8, 0.0]
    objs = []
    for part, zl in (('bottom', [z for z in zs if z <= PAINT]), ('top', [z for z in zs if z >= PAINT] + ['TOP'])):
        bm = bmesh.new(); rows = []
        for x in xs:
            row = []
            zt = z_top(x)
            for z in zl:
                zz = zt if z == 'TOP' else z
                zz = max(zz, z_bottom(x))
                if z_cut is not None: zz = max(zz, z_cut)
                h = hb(x, zz)
                if x > stem_x(zz): h = 0.0; xx = stem_x(zz)
                else: xx = x
                row.append((xx, h, zz))
            rows.append(row)
        VP = [[bm.verts.new((p[0], p[1], p[2])) for p in r] for r in rows]
        VS = [[bm.verts.new((p[0], -p[1], p[2])) for p in r] for r in rows]
        def quad(a, b, c, d):
            try: bm.faces.new((a, b, c, d))
            except ValueError: pass
        for i in range(len(xs) - 1):
            for j in range(len(zl) - 1):
                quad(VP[i][j], VP[i + 1][j], VP[i + 1][j + 1], VP[i][j + 1])
                quad(VS[i][j], VS[i][j + 1], VS[i + 1][j + 1], VS[i + 1][j])
        if part == 'bottom' and z_cut is None:          # flat bottom between the keel lines
            for i in range(len(xs) - 1):
                quad(VS[i][0], VS[i + 1][0], VP[i + 1][0], VP[i][0])
        # transom (stern face)
        ring = [VP[0][j] for j in range(len(zl))] + [VS[0][j] for j in reversed(range(len(zl)))]
        try: bm.faces.new(ring)
        except ValueError: pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.004)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        m = K.mat_pbr(f'{prefix}_hull_{part}', color=lv['boot'] if part == 'bottom' else lv['hull'], rough=0.55 if part == 'bottom' else 0.45)
        ob = K.from_bmesh(f'{prefix}_hull_{part}', bm, m, coll_name=coll, collide=False, smooth=False)   # hull AABB would swallow the whole deck
        if part == 'top':
            md = ob.modifiers.new('shell', 'SOLIDIFY'); md.thickness = 0.18; md.offset = 1.0; md.use_even_offset = True   # bulwark inner face
        objs.append(ob)
    return objs


def _deck_plate(K, prefix, lv, coll, z, x0, x1, name, inset=0.16):
    pts_p = []; x = x0
    xs = [x0 + (x1 - x0) * i / 40 for i in range(41)]
    for x in xs:
        h = hb(x, z) - inset
        if x > stem_x(z) - 0.4: continue
        pts_p.append((x, max(h, 0.05)))
    pts = pts_p + [(x, -y) for x, y in reversed(pts_p)]
    m = K.mat_pbr(f'{prefix}_deckpaint', color=lv['deck'], rough=0.7)
    return K.extrude(f'{prefix}_{name}', pts, 0.3, loc=(0, 0, z - 0.3), mat=m, coll_name=coll)


def build(K, prefix='hero', livery='meridian', detail='deck', z_cut=None, coll='STATIC', house=True):
    lv = LIVERIES[livery]; O = []
    hi = detail == 'deck'
    white = K.mat_pbr(f'{prefix}_house', color=lv['house'], rough=0.5)
    crane = K.mat_pbr(f'{prefix}_crane', color=lv['crane'], rough=0.45)
    hatch = K.mat_pbr(f'{prefix}_hatch', color=lv['hatch'], rough=0.55)
    dark = K.mat_pbr(f'{prefix}_darksteel', color=(0.05, 0.055, 0.06), rough=0.5)
    glass = K.mat_pbr(f'{prefix}_bridgeglass', color=(0.02, 0.025, 0.03), rough=0.08)
    rail = K.mat_pbr(f'{prefix}_rail', color=lv['house'], rough=0.5)
    O += _hull(K, prefix, lv, z_cut, coll, detail)
    O.append(_deck_plate(K, prefix, lv, coll, 0.0, -59.6, FC_X, 'maindeck'))
    O.append(_deck_plate(K, prefix, lv, coll, 2.4, FC_X - 0.2, 59.0, 'fcdeck'))
    O.append(K.box(f'{prefix}_fc_front', (0.25, 2 * hb(FC_X, 1.2) - 0.4, 2.36), loc=(FC_X - 0.1, 0, 1.18), mat=white, coll_name=coll))
    # hatch coamings + covers (5 hatches), numbers on the covers
    for i, (a, b) in enumerate(HATCHES):
        cx = (a + b) / 2; Lh = b - a
        O.append(K.box(f'{prefix}_coaming_{i}', (Lh, 11.0, 1.6), loc=(cx, 0, 0.8), mat=hatch if not hi else K.mat_pbr(f'{prefix}_coam', color=lv['hatch'], rough=0.6), coll_name=coll))
        for k in range(4 if hi else 1):
            n = 4 if hi else 1; seg = Lh / n
            O.append(K.box(f'{prefix}_cover_{i}_{k}', (seg - 0.06, 11.4, 0.45), loc=(a + seg * (k + 0.5), 0, 1.82), mat=hatch, coll_name=coll, bevel=0.03))
        if hi:
            for sy in (-1, 1):
                for k in range(6):
                    O.append(K.box(f'{prefix}_cstay_{i}_{sy}_{k}', (0.12, 0.35, 1.2), loc=(a + 0.8 + k * (Lh - 1.6) / 5, sy * 5.68, 0.7), mat=hatch, coll_name=coll, collide=False))
            O.append(K.decal(f'{prefix}_hnum_{i}', K.mat_image(f'{prefix}_hnum_{i}', os.path.join(TEX, f'hatch_{i + 1}.png'), rough=0.6, alpha='mask'), (2.4, 2.4), loc=(a + 1.8, 0, 2.052), rot=(0, 0, 90), coll_name=coll))
    # cranes on the centreline between hatches 1/2 and 3/4: pedestal, slewing house, jib resting forward in a cradle
    for j, x in enumerate((-22.0, 10.0)):
        O.append(K.cylinder(f'{prefix}_crane_ped_{j}', 1.3, 4.2, loc=(x, 0, 2.1), mat=crane, coll_name=coll))
        O.append(K.box(f'{prefix}_crane_house_{j}', (4.2, 3.2, 2.8), loc=(x - 0.3, 0, 5.6), mat=crane, coll_name=coll, bevel=0.05))
        O.append(K.box(f'{prefix}_crane_cab_{j}', (1.4, 1.2, 1.6), loc=(x + 1.4, 1.95, 5.2), mat=crane, coll_name=coll, bevel=0.04))
        O.append(K.box(f'{prefix}_crane_win_{j}', (0.05, 1.0, 0.7), loc=(x + 2.11, 1.95, 5.45), mat=glass, coll_name=coll, collide=False, bevel=0))
        jl = 22.0; ang = math.radians(9)
        O.append(K.box(f'{prefix}_crane_jib_{j}', (jl, 0.9, 0.9), loc=(x + 1.6 + jl / 2 * math.cos(ang), 0, 4.6 + jl / 2 * math.sin(ang) - 0.2), rot=(0, -9, 0), mat=crane, coll_name=coll, bevel=0.03))
        O.append(K.box(f'{prefix}_crane_post_{j}', (0.5, 0.5, 4.6), loc=(x + 1.6 + jl * 0.93 * math.cos(ang), 0, 2.3 + 2.0), mat=crane, coll_name=coll))
    # forecastle: mast with lights, windlasses, bitts
    O.append(K.cylinder(f'{prefix}_foremast', 0.28, 11.0, loc=(52.0, 0, 2.4 + 5.5), mat=crane, coll_name=coll, r2=0.16))
    O.append(K.box(f'{prefix}_foremast_x', (0.2, 3.2, 0.2), loc=(52.0, 0, 11.0), mat=crane, coll_name=coll))
    for sy in (-1, 1):
        O.append(K.cylinder(f'{prefix}_windlass_{sy}', 0.75, 1.4, loc=(50.0, sy * 2.6, 3.1), rot=(90, 0, 0), mat=dark, coll_name=coll))
    # superstructure (house) aft: 3 decks + bridge deck with wheelhouse windows, wings, funnel, radar mast
    if house:
        x0, x1 = HOUSE; cx = (x0 + x1) / 2
        O.append(K.box(f'{prefix}_house_main', (x1 - x0, 15.0, 8.4), loc=(cx, 0, 4.2), mat=white, coll_name=coll, bevel=0.05))
        O.append(K.box(f'{prefix}_house_bridge', (8.0, 13.0, 2.9), loc=(x1 - 4.0, 0, 9.85), mat=white, coll_name=coll, bevel=0.05))
        O.append(K.box(f'{prefix}_wing_deck', (3.3, 18.4, 0.25), loc=(x1 - 1.55, 0, 8.5), mat=white, coll_name=coll, bevel=0.02))
        O.append(K.box(f'{prefix}_bridge_roof', (8.6, 18.6, 0.3), loc=(x1 - 4.0, 0, 11.45), mat=white, coll_name=coll, bevel=0.03))
        # wheelhouse windows (front face, slightly raked) + side windows
        for k in range(9):
            y = -5.6 + k * 1.4
            O.append(K.box(f'{prefix}_bwin_{k}', (0.06, 1.15, 1.1), loc=(x1 + 0.02, y, 10.25), mat=glass, coll_name=coll, collide=False, bevel=0))
        # portholes / windows on the house front, three decks
        for dk in range(3):
            for k in range(7):
                y = -6.0 + k * 2.0
                if hi and abs(y) < 1.1: continue
                O.append(K.box(f'{prefix}_hwin_{dk}_{k}', (0.06, 0.9, 0.8), loc=(x1 + 0.02, y, 1.6 + dk * 2.8), mat=glass, coll_name=coll, collide=False, bevel=0))
        if hi:   # front door + frame, lifebuoys, ladders up the house front
            O.append(K.box(f'{prefix}_door', (0.12, 1.0, 2.0), loc=(x1 + 0.04, 0, 1.0), mat=dark, coll_name=coll, collide=False, bevel=0.01))
            O.append(K.box(f'{prefix}_doorframe', (0.1, 1.25, 2.2), loc=(x1 + 0.0, 0, 1.1), mat=K.mat_pbr(f'{prefix}_frame', color=(0.55, 0.56, 0.55), rough=0.5), coll_name=coll, collide=False, bevel=0.01))
            red = K.mat_pbr(f'{prefix}_buoyred', color=(0.75, 0.16, 0.08), rough=0.6)
            for sy in (-1, 1):
                O.append(K.lathe(f'{prefix}_lifebuoy_{sy}', [(0.26, -0.06), (0.36, -0.07), (0.40, 0.0), (0.36, 0.07), (0.26, 0.06), (0.22, 0.0), (0.26, -0.06)], loc=(x1 + 0.1, sy * 3.0, 1.5), rot=(0, 90, 0), mat=red, coll_name=coll, close_bottom=False, collide=False))
                for s in range(2):   # stair flights up to the first and second house decks along the front, outboard
                    z0 = s * 2.8; yy = sy * (5.9 - s * 0.0)
                    O.append(K.box(f'{prefix}_stair_{sy}_{s}', (3.4, 0.9, 0.12), loc=(x1 + 1.7 - s * 0.0, yy, z0 + 1.4), rot=(0, -math.degrees(math.atan2(2.8, 3.4)) * (1 if sy > 0 else 1), 0), mat=white, coll_name=coll, collide=False))
            for sy in (-1, 1):   # bridge-wing railings (front + outboard end), top bar z = 9.6
                for zz in (9.6, 9.1):
                    r = K.box(f'{prefix}_wingrail_f_{sy}_{zz}', (0.05, 2.6, 0.05), loc=(x1 - 0.02, sy * 7.85, zz), mat=rail, coll_name=coll, collide=False, bevel=0); r['no_lightmap'] = True; O.append(r)
                    r = K.box(f'{prefix}_wingrail_e_{sy}_{zz}', (3.1, 0.05, 0.05), loc=(x1 - 1.6, sy * 9.13, zz), mat=rail, coll_name=coll, collide=False, bevel=0); r['no_lightmap'] = True; O.append(r)
                for k in range(4):
                    r = K.box(f'{prefix}_wingpost_{sy}_{k}', (0.06, 0.06, 1.0), loc=(x1 - 0.02, sy * (6.62 + k * 0.84), 9.12), mat=rail, coll_name=coll, collide=False, bevel=0); r['no_lightmap'] = True; O.append(r)
            O.append(K.box(f'{prefix}_houseplat_1', (1.4, 15.0, 0.15), loc=(x1 + 0.7, 0, 2.8), mat=white, coll_name=coll, collide=False, bevel=0.01))
            O.append(K.box(f'{prefix}_houseplat_2', (1.4, 15.0, 0.15), loc=(x1 + 0.7, 0, 5.6), mat=white, coll_name=coll, collide=False, bevel=0.01))
        # funnel + band, radar mast
        O.append(K.box(f'{prefix}_funnel', (5.0, 4.2, 7.5), loc=(x0 + 3.2, 0, 8.4 + 3.75), mat=K.mat_pbr(f'{prefix}_funnelc', color=lv['funnel'], rough=0.5), coll_name=coll, bevel=0.2))
        O.append(K.box(f'{prefix}_funnel_band', (5.06, 4.26, 1.2), loc=(x0 + 3.2, 0, 13.6), mat=K.mat_pbr(f'{prefix}_bandc', color=lv['band'], rough=0.5), coll_name=coll, bevel=0.2, collide=False))
        O.append(K.box(f'{prefix}_funnel_top', (5.1, 4.3, 0.6), loc=(x0 + 3.2, 0, 16.0), mat=dark, coll_name=coll, bevel=0.15, collide=False))
        O.append(K.cylinder(f'{prefix}_radarmast', 0.18, 4.5, loc=(x1 - 4.0, 0, 11.6 + 2.25), mat=white, coll_name=coll))
        O.append(K.box(f'{prefix}_radar', (0.25, 3.2, 0.25), loc=(x1 - 4.0, 0, 14.2), mat=dark, coll_name=coll, collide=False))
    # name boards on both bows, stern name, draft marks on the stem (both sides)
    nm = K.mat_image(f'{prefix}_name', os.path.join(TEX, lv['name']), rough=0.5, alpha='mask')
    for sy in (-1, 1):
        x = 44.0; z = -1.5; h = hb(x, z) + 0.14; dh = (hb(x + 0.5, z) - hb(x - 0.5, z)); ang = math.degrees(math.atan2(dh, 1.0))
        O.append(K.decal(f'{prefix}_name_{sy}', nm, (11.0, 1.4), loc=(x, sy * h, z), rot=(90, 0, (180 if sy > 0 else 0) + (ang * sy if sy > 0 else -ang)), coll_name=coll))
        if hi or True:
            dm = K.mat_image(f'{prefix}_draft', os.path.join(TEX, 'draft_marks.png'), rough=0.5, alpha='mask')
            x = 53.4; zc = KEEL + 5.5; h = hb(x, -4.0) + 0.12; dh = (hb(x + 0.5, -4.0) - hb(x - 0.5, -4.0)); ang = math.degrees(math.atan2(dh, 1.0))
            if z_cut is None or True:
                O.append(K.decal(f'{prefix}_draft_{sy}', dm, (1.1, 11.0), loc=(x, sy * h, zc), rot=(90, 0, (180 if sy > 0 else 0) + (ang * sy if sy > 0 else -ang)), coll_name=coll))
    # rails along the main deck edges (posts + 2 bars), only for the deck-level model (thin: no lightmap)
    if hi:
        for sy in (-1, 1):
            for x in [x for x in range(-41, 46, 3)]:
                p = K.box(f'{prefix}_rpost_{sy}_{x}', (0.07, 0.07, 0.5), loc=(x, sy * (hb(x, 1.05) - 0.1), 1.3), mat=rail, coll_name=coll, collide=False, bevel=0)
                p['no_lightmap'] = True; O.append(p)
            for zz in (1.3, 1.55):
                xs = [-41 + i * 3 for i in range(30)]
                for a, b in zip(xs, xs[1:]):
                    ya, yb = sy * (hb(a, 1.05) - 0.1), sy * (hb(b, 1.05) - 0.1); ln = math.hypot(b - a, yb - ya)
                    r = K.box(f'{prefix}_rbar_{sy}_{zz}_{a}', (ln, 0.05, 0.05), loc=((a + b) / 2, (ya + yb) / 2, zz), rot=(0, 0, math.degrees(math.atan2(yb - ya, b - a))), mat=rail, coll_name=coll, collide=False, bevel=0)
                    r['no_lightmap'] = True; O.append(r)
        # mooring bitts and fairleads near the house front + vents
        for sy in (-1, 1):
            for x in (-39.5, 44.0):
                for dx in (-0.45, 0.45):
                    O.append(K.cylinder(f'{prefix}_bitt_{sy}_{x}_{dx}', 0.22, 0.8, loc=(x + dx, sy * 7.6, 0.4), mat=dark, coll_name=coll))
            O.append(K.cylinder(f'{prefix}_vent_{sy}', 0.35, 1.6, loc=(-40.0, sy * 4.2, 0.8), mat=white, coll_name=coll))
            O.append(K.cylinder(f'{prefix}_venthead_{sy}', 0.45, 0.5, loc=(-40.0, sy * 4.2, 1.75), rot=(0, 90, 0), mat=white, coll_name=coll))
    return O
