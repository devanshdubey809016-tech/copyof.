"""video_006 / hold: cargo hold No. 3 of MV CORAL MERIDIAN, empty. Interior x -12..12 (fwd/aft bulkheads, corrugated), y -8.5..8.5
(side shell with frames), tank top z = 0, deck underside z = 12 with the hatch opening (x -6..6, y -5.5..5.5) closed by covers.
Sea-valve manifold on the aft bulkhead (x = -12): main pipe, three hand-wheel valves (DYNAMIC wheels valve_0..2, centres at
(-11.0, -3/0/3, 1.08), rim radius 0.42), floor inlet grating at x -10.2. Ladder on the aft bulkhead at y = 6.5 with a landing at z = 6 (x -12..-10.2,
y 5.2..7.8). Work lamps high on the side walls."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender'))
import envkit as K
import bmesh, bpy

K.new_scene(world_color=(0.05, 0.06, 0.07), world_strength=0.4)
hold = K.mat_pbr('hold_paint', color=(0.30, 0.33, 0.31), rough=0.6)
hold_low = K.mat_pbr('hold_rust', color=(0.30, 0.20, 0.14), rough=0.8)
floor = K.mat_pbr('tanktop', color=(0.22, 0.20, 0.18), rough=0.75)
cover = K.mat_pbr('cover_under', color=(0.18, 0.2, 0.22), rough=0.6)
yel = K.mat_pbr('safety_yellow', color=(0.70, 0.55, 0.10), rough=0.5)
red = K.mat_pbr('valve_red', color=(0.55, 0.07, 0.05), rough=0.45)
pipe_m = K.mat_pbr('pipe_grey', color=(0.30, 0.33, 0.35), rough=0.4, metal=0.0)
dark = K.mat_pbr('grate_dark', color=(0.04, 0.04, 0.045), rough=0.6)

X0, X1, Y, H = -12.0, 12.0, 8.5, 12.0
K.box('tanktop', (24.6, 17.6, 0.3), loc=(0, 0, -0.15), mat=floor, collide=False, bevel=0)
# side shell + frames (one joined object per side), bilge hoppers
for sy in (-1, 1):
    K.box(f'shell_{sy}', (24.6, 0.3, H), loc=(0, sy * (Y + 0.15), H / 2), mat=hold, collide=False, bevel=0)
    fr = [K.box(f'frame_{sy}_{i}', (0.22, 0.38, H - 2.6), loc=(X0 + 0.7 + i * 0.75, sy * (Y - 0.19), 2.6 + (H - 2.6) / 2), mat=hold, bevel=0.01) for i in range(31)]
    K.join(fr, f'frames_{sy}')
    bm = bmesh.new(); pts = [(0, 0), (0, 2.6), (-2.2 if sy > 0 else 2.2, 0)]
    vs = [bm.verts.new((X0 - 0.3, sy * Y + p[0] * 0 + (p[0]), p[1])) for p in [(0, 0), (0, 2.6), ((-2.2 if sy > 0 else 2.2), 0)]]
    vs2 = [bm.verts.new((X1 + 0.3, v.co.y, v.co.z)) for v in vs]
    bm.faces.new(vs); bm.faces.new(list(reversed(vs2)))
    for a in range(3):
        b = (a + 1) % 3; bm.faces.new((vs[a], vs2[a], vs2[b], vs[b]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    K.from_bmesh(f'hopper_{sy}', bm, hold_low)
# corrugated bulkheads fore and aft
for sx, nm in ((-1, 'aft'), (1, 'fwd')):
    pts = []; y = -Y; k = 0
    while y < Y - 0.01:
        d = 0.0 if k % 2 == 0 else 0.45
        pts.append((d, y)); pts.append((d, min(y + 0.55, Y))); y += 0.85; k += 1
    pts = [(p[0], p[1]) for p in pts] + [(0.9, Y), (0.9, -Y)]
    poly = [(sx * (12.0 + p[0]) if sx > 0 else -(12.0 + p[0]), p[1]) for p in pts]
    if sx < 0: poly = list(reversed(poly))
    K.extrude(f'bulkhead_{nm}', poly, H, loc=(0, 0, 0), mat=hold)
    if nm == 'fwd': K.box(f'bulkhead_{nm}_stool', (1.6, 16.96, 1.2), loc=(sx * 11.6, 0, 0.6), mat=hold_low, bevel=0.02)
# deck underside with the hatch opening; coaming walls; closed covers seen from below; transverse deck beams
for nm, (cx, cy, sx_, sy_) in {'ceil_aft': (-9.0, 0, 6.6, 17.6), 'ceil_fwd': (9.0, 0, 6.6, 17.6), 'ceil_p': (0, 7.0, 12.0, 3.0), 'ceil_s': (0, -7.0, 12.0, 3.0)}.items():
    K.box(nm, (sx_, sy_, 0.3), loc=(cx, cy, H + 0.15), mat=hold, collide=False, bevel=0)
for sy in (-1, 1):
    K.box(f'coam_side_{sy}', (12.0, 0.25, 1.55), loc=(0, sy * 5.615, H + 0.825), mat=hold, collide=False, bevel=0)
for sx in (-1, 1):
    K.box(f'coam_end_{sx}', (0.25, 11.0, 1.55), loc=(sx * 6.115, 0, H + 0.825), mat=hold, collide=False, bevel=0)
for k in range(4):
    K.box(f'cover_u_{k}', (2.95, 11.4, 0.4), loc=(-4.5 + k * 3.0, 0, H + 1.8), mat=cover, collide=False, bevel=0.02)
    K.box(f'cover_rib_{k}', (0.2, 11.0, 0.35), loc=(-4.5 + k * 3.0, 0, H + 1.45), mat=cover, collide=False, bevel=0.01)
for i, x in enumerate((-10.5, -7.5, 7.5, 10.5)):
    K.box(f'beam_{i}', (0.3, 17.0, 0.6), loc=(x, 0, H - 0.3), mat=hold, bevel=0.01)
# sea-valve manifold on the aft bulkhead
K.cylinder('main_pipe', 0.24, 9.0, loc=(-11.0, 0, 0.36), rot=(90, 0, 0), mat=pipe_m)
for i, y in enumerate((-3.0, 0.0, 3.0)):
    K.cylinder(f'valve_body_{i}', 0.33, 0.5, loc=(-11.0, y, 0.36), rot=(90, 0, 0), mat=red)
    K.cylinder(f'valve_bonnet_{i}', 0.14, 0.34, loc=(-11.0, y, 0.75), mat=red)
    K.cylinder(f'valve_stem_{i}', 0.04, 0.2, loc=(-11.0, y, 1.0), mat=pipe_m)
    # hand wheel (DYNAMIC): rim torus + 4 spokes + hub, centre at (-11.0, y, 1.15)... built at the origin then placed
    bpy.ops.mesh.primitive_torus_add(major_radius=0.42, minor_radius=0.035, major_segments=40, minor_segments=8, location=(0, 0, 0))
    rim = bpy.context.active_object; rim.name = f'wrim_{i}'
    for c in list(rim.users_collection): c.objects.unlink(rim)
    K.coll('STATIC').objects.link(rim); rim.data.materials.append(red)
    parts = [rim] + [K.box(f'wspoke_{i}_{k}', (0.8, 0.05, 0.04), loc=(0, 0, 0), rot=(0, 0, k * 45), mat=red, bevel=0) for k in range(4)]
    parts.append(K.cylinder(f'whub_{i}', 0.07, 0.1, loc=(0, 0, 0), mat=pipe_m))
    w = K.join(parts, f'valve_{i}', origin=(0, 0, 0)); w.location = (-11.0, y, 1.08); w['collide'] = False
    K.make_dynamic(w)
    K.decal(f'valve_tag_{i}', K.mat_pbr(f'tag_{i}', color=(0.85, 0.82, 0.3), rough=0.5), (0.18, 0.1), loc=(-10.855, y, 0.72), rot=(90, 0, 90))
K.box('inlet_grating', (1.2, 6.8, 0.06), loc=(-9.9, 0, 0.03), mat=dark, bevel=0)
for k in range(13):
    K.box(f'grating_bar_{k}', (1.16, 0.05, 0.08), loc=(-9.9, -3.3 + k * 0.55, 0.06), mat=pipe_m, bevel=0)
for sy in (-1, 1):
    K.cylinder(f'inlet_riser_{sy}', 0.22, 1.0, loc=(-11.0, sy * 4.6, 0.5), mat=pipe_m)
    K.cylinder(f'inlet_elbow_{sy}', 0.24, 0.9, loc=(-10.6, sy * 4.6, 0.95), rot=(0, 90, 0), mat=pipe_m)
# ladder up the aft bulkhead + landing platform at z = 6 with rails
for sy in (6.2, 6.8):
    K.box(f'ladder_rail_{sy}', (0.08, 0.08, H - 0.2), loc=(-11.1, sy, (H - 0.2) / 2), mat=yel, bevel=0)
rungs = [K.box(f'rung_{k}', (0.05, 0.6, 0.05), loc=(-11.1, 6.5, 0.3 + k * 0.3), mat=yel, bevel=0) for k in range(38)]
K.join(rungs, 'rungs')
K.box('landing', (1.8, 2.6, 0.12), loc=(-11.1, 6.5, 5.94), mat=K.mat_pbr('grating_plate', color=(0.30, 0.31, 0.30), rough=0.55), bevel=0.01)
K.box('landing_rail_f', (0.05, 2.6, 0.05), loc=(-10.22, 6.5, 7.05), mat=yel, bevel=0)
K.box('landing_rail_m', (0.05, 2.6, 0.05), loc=(-10.22, 6.5, 6.55), mat=yel, bevel=0)
for y in (5.25, 6.5, 7.75):
    K.box(f'landing_post_{y}', (0.06, 0.06, 1.1), loc=(-10.22, y, 6.55), mat=yel, bevel=0)
for k in range(2):
    K.box(f'landing_brace_{k}', (1.7, 0.08, 0.08), loc=(-11.1, 5.3 + k * 2.4, 5.6), rot=(0, 25, 0), mat=yel, bevel=0)
# work lamps on the side walls (fixtures + mask spots), a cold spill under the hatch (baked)
lens = K.mat_emit('worklamp', color=(1.0, 0.84, 0.6), strength=30.0)
for i, (x, sy) in enumerate(((-6.0, -1), (6.0, 1), (-6.0, 1))):
    K.box(f'lamp_fix_{i}', (0.5, 0.3, 0.35), loc=(x, sy * 8.15, 10.0), mat=K.mat_pbr('lampbody', color=(0.15, 0.15, 0.15), rough=0.5), collide=False, bevel=0.02)
    K.box(f'lamp_lens_{i}', (0.4, 0.03, 0.25), loc=(x, sy * 7.99, 9.97), mat=lens, collide=False, bevel=0)
K.light('lamp_a', 'SPOT', loc=(-6.0, -7.8, 9.9), target=(-6.0, 1.0, 0), power=6500, color=(1.0, 0.82, 0.58), radius=0.2, spot_deg=110, blend=0.7)
K.light('lamp_b', 'SPOT', loc=(6.0, 7.8, 9.9), target=(4.0, -1.0, 0), power=6500, color=(1.0, 0.82, 0.58), radius=0.2, spot_deg=110, blend=0.7)
K.light('lamp_c', 'SPOT', loc=(-6.0, 7.8, 9.9), target=(-9.0, -1.0, 0), power=5000, color=(1.0, 0.82, 0.58), radius=0.2, spot_deg=110, blend=0.7)
K.light('fill_cold', 'AREA', loc=(0, 0, 11.6), rot=(0, 0, 0), power=500, color=(0.6, 0.7, 0.85), mode='baked', size=6.0)
K.probe('probe_hold', (0, 0, 4.0), (-12.0, -8.5, 0.0), (12.0, 8.5, 12.0))
K.save(__file__)
