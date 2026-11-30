"""Interpenetration gate for a whole performance (actors.blend): exact triangle-triangle overlap (BVHTree.overlap) per frame between
  - every hand prop / thrown prop and every character body (the holding hand, its fingers and forearm are allowed to touch the grip)
  - every character and the boat hull (feet on the floor boards are allowed contact)
  - the scull oar and the boatman
  python3 intersect_check.py ACTORS.blend [step] [--report out.json]
Prints, per pair, the frame ranges where they intersect and the worst depth proxy (number of overlapping triangle pairs)."""
import bpy, sys, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); step = int(a[1]) if len(a) > 1 and not a[1].startswith('--') else 3
REPORT = a[a.index('--report') + 1] if '--report' in a else None
sc = bpy.context.scene
for o in bpy.data.objects: o.hide_viewport = False
dg = bpy.context.evaluated_depsgraph_get()
FPS = sc.render.fps

rigs = {o.name: o for o in bpy.data.objects if o.type == 'ARMATURE'}
bodies = {}
for o in bpy.data.objects:
    if o.type == 'MESH':
        arm = [m.object for m in o.modifiers if m.type == 'ARMATURE' and m.object]
        if arm: bodies.setdefault(arm[0].name, []).append(o)
PROPS = [n for n in ('KOJ_KATANA', 'KOJ_KATANA_DRAW', 'MUS_BOKKEN', 'MUS_OAR', 'MUS_KNIFE', 'KOJ_SAYA_HAND', 'KOJ_SAYA_FLY', 'BOAT_SCULL') if n in bpy.data.objects]
HULL = bpy.data.objects.get('BOAT_hull')
GRIP_OK = {'KOJ_KATANA': ('KOJIRO', ('RightHand', 'RightForeArm')), 'KOJ_KATANA_DRAW': ('KOJIRO', ('RightHand', 'RightForeArm')),
           'MUS_BOKKEN': ('MUSASHI', ('hand.r', 'forearm')), 'MUS_KNIFE': ('MUSASHI', ('hand.r', 'forearm')), 'MUS_OAR': ('MUSASHI', ('hand.l', 'forearm')),
           'KOJ_SAYA_HAND': ('KOJIRO', ('LeftHand', 'LeftForeArm'))}


def tri_bvh(o, dg):
    ev = o.evaluated_get(dg); me = ev.to_mesh(); M = ev.matrix_world
    if M.to_scale().length < 0.01: ev.to_mesh_clear(); return None, None     # hidden via scale keys
    V = [M @ v.co for v in me.vertices]; P = [tuple(p.vertices) for p in me.polygons]
    dom = None
    if o.vertex_groups:
        gn = {g.index: g.name for g in o.vertex_groups}
        dom = [gn[max(v.groups, key=lambda g: g.weight).group] if len(v.groups) else '' for v in o.data.vertices]
        dom = [dom[p.vertices[0]] if p.vertices[0] < len(dom) else '' for p in me.polygons]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(V, P, epsilon=0.0), dom


def allowed(face_bone, keys):
    return any(k.lower() in (face_bone or '').lower() for k in keys) or any(f in (face_bone or '') for f in ('index', 'middle', 'ring', 'pinky', 'thumb', 'Index', 'Middle', 'Ring', 'Pinky', 'Thumb'))


hits = {}
for f in range(0, sc.frame_end + 1, step):
    sc.frame_set(f); dg.update()
    bvh_body = {}
    for rn, objs in bodies.items():
        bvh_body[rn] = [tri_bvh(o, dg) for o in objs]
    prop_bvh = {n: tri_bvh(bpy.data.objects[n], dg)[0] for n in PROPS}
    hull_bvh = tri_bvh(HULL, dg)[0] if HULL else None
    for pn, pb in prop_bvh.items():
        if pb is None: continue
        for rn, lst in bvh_body.items():
            n = 0
            for (bb, dom) in lst:
                if bb is None: continue
                for i, j in pb.overlap(bb):
                    if pn in GRIP_OK and GRIP_OK[pn][0] == rn and dom and allowed(dom[j], GRIP_OK[pn][1]): continue
                    n += 1
            if n: hits.setdefault((pn, rn), []).append((f, n))
    if hull_bvh:
        for rn, lst in bvh_body.items():
            n = 0
            for (bb, dom) in lst:
                if bb is None: continue
                for i, j in hull_bvh.overlap(bb):
                    if dom and any(k in (dom[j] or '') for k in ('foot', 'Foot', 'toes', 'ToeBase')): continue   # standing on the boards
                    n += 1
            if n: hits.setdefault(('BOAT_hull', rn), []).append((f, n))


def ranges(fr):
    out = []; s = p = None
    for f, n in fr:
        if s is None: s = p = f; m = n
        elif f - p <= step: p = f; m = max(m, n)
        else: out.append((s, p, m)); s = p = f; m = n
    if s is not None: out.append((s, p, m))
    return out


rep = {}
for k, fr in sorted(hits.items()):
    rr = ranges(fr); rep[f'{k[0]} x {k[1]}'] = [(round(s / FPS, 2), round(e / FPS, 2), m) for s, e, m in rr]
    tot = sum(e - s + step for s, e, _ in rr) / FPS
    print(f'{k[0]:16s} x {k[1]:9s} {tot:6.1f} s in {len(rr):3d} spans; worst {max(m for *_, m in rr):5d} tri pairs; spans(s): ' +
          ', '.join(f'{s / FPS:.1f}-{e / FPS:.1f}' for s, e, _ in rr[:8]) + (' ...' if len(rr) > 8 else ''))
if not hits: print('NO INTERSECTIONS')
if REPORT: json.dump(rep, open(REPORT, 'w'), indent=1)
