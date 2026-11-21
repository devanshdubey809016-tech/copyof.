"""Find z-fighting risks in an environment: faces of DIFFERENT objects that lie in the same plane, face the same way and overlap.
Three.js cannot resolve such pairs (24-bit depth gives them identical depth) and they flicker frame to frame. Opposite-facing
coincident faces are reported separately only with --opposite (normally harmless: one of them is always back-facing/hidden).

usage: python3 coplanar_check.py ENV_DIR_OR_BLEND [--min-area 0.0004] [--opposite] [--include-dynamic]
Exit code 1 when same-facing overlaps are found."""
import sys, os, argparse, itertools
import bpy, bmesh
from mathutils import Vector

ap = argparse.ArgumentParser()
ap.add_argument('path'); ap.add_argument('--min-area', type=float, default=0.0004)
ap.add_argument('--opposite', action='store_true'); ap.add_argument('--include-dynamic', action='store_true')
a = ap.parse_args(sys.argv[1:])
blend = a.path if a.path.endswith('.blend') else os.path.join(a.path, 'env.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
dyn = set()
c = bpy.data.collections.get('DYNAMIC')
if c: dyn = {o.name for o in c.all_objects}

PT = 0.0002          # plane distance tolerance (m)
NT = 0.9995          # normal dot tolerance
faces = []           # (obj, normal, d, polygon world verts)
dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    if o.name in dyn and not a.include_dynamic: continue
    if o.name.startswith('cut_'): continue
    me = o.evaluated_get(dg).to_mesh(); M = o.matrix_world; N3 = M.to_3x3().inverted().transposed()
    for p in me.polygons:
        n = (N3 @ p.normal).normalized(); vs = [M @ me.vertices[i].co for i in p.vertices]
        if p.area < 1e-7: continue
        faces.append((o.name, n, n.dot(vs[0]), vs))
    o.evaluated_get(dg).to_mesh_clear()

def basis(n):
    t = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0)); u = n.cross(t).normalized(); return u, n.cross(u).normalized()

def poly2d(vs, u, v): return [(p.dot(u), p.dot(v)) for p in vs]

def clip(subject, clipper):     # Sutherland-Hodgman, convex clipper (CCW or CW handled by sign)
    def area(P): return 0.5 * sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    if area(clipper) < 0: clipper = clipper[::-1]
    out = subject
    for i in range(len(clipper)):
        A, B = clipper[i], clipper[(i + 1) % len(clipper)]; inp = out; out = []
        if not inp: break
        inside = lambda P: (B[0] - A[0]) * (P[1] - A[1]) - (B[1] - A[1]) * (P[0] - A[0]) >= -1e-9
        def inter(P, Q):
            x1, y1, x2, y2 = A[0], A[1], B[0], B[1]; x3, y3, x4, y4 = P[0], P[1], Q[0], Q[1]
            den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
            if abs(den) < 1e-15: return Q
            t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den; return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
        for j in range(len(inp)):
            P, Q = inp[j], inp[(j + 1) % len(inp)]
            if inside(Q):
                if not inside(P): out.append(inter(P, Q))
                out.append(Q)
            elif inside(P): out.append(inter(P, Q))
    return abs(area(out)) if len(out) >= 3 else 0.0

# bucket by quantised plane to avoid O(n^2)
buckets = {}
for i, (on, n, d, vs) in enumerate(faces):
    key = (round(abs(n.x), 2), round(abs(n.y), 2), round(abs(n.z), 2), round(abs(d) / 0.002))
    buckets.setdefault(key, []).append(i)
hits = {}; planes = {}
for key, idx in buckets.items():
    near = []
    for dk in (-1, 0, 1): near += buckets.get((key[0], key[1], key[2], key[3] + dk), [])
    for i in idx:
        on1, n1, d1, v1 = faces[i]
        for j in near:
            if j <= i: continue
            on2, n2, d2, v2 = faces[j]
            if on1 == on2: continue
            dot = n1.dot(n2)
            if abs(dot) < NT: continue
            same = dot > 0
            if (d1 - (d2 if same else -d2)) ** 2 > PT ** 2: continue
            if not same and not a.opposite: continue
            u, v = basis(n1); ar = clip(poly2d(v1, u, v), poly2d(v2, u, v))
            if ar < a.min_area: continue
            k = (min(on1, on2), max(on1, on2), 'same' if same else 'opposite')
            hits[k] = hits.get(k, 0) + ar; planes[k] = f'n=({n1.x:+.2f},{n1.y:+.2f},{n1.z:+.2f}) d={d1:+.3f}'
bad = sorted(((k, ar) for k, ar in hits.items()), key=lambda x: -x[1])
for (o1, o2, kind), ar in bad: print(f'{kind:8s} {ar * 1e4:9.1f} cm²  {o1}  <->  {o2}   {planes[(o1, o2, kind)]}')
n_same = sum(1 for (k, _) in bad if k[2] == 'same')
print(f'{len(faces)} faces checked; same-facing coplanar overlaps: {n_same}')
sys.exit(1 if n_same else 0)
