"""Mesh integrity audit (and optional repair) for skinned library characters.
  python3 mesh_audit.py CHAR.blend [--fix OUT.blend]
Reports per skinned mesh: loose islands (count, tiny ones), degenerate faces, non-manifold / inconsistent normals per island,
vertex weights (zero, unnormalised, >4 influences, weights to bones missing from the rig) and islands whose dominant bone
disagrees with their neighbours (torn weights)."""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
SRC = args[0]; FIX = args[args.index('--fix') + 1] if '--fix' in args else None
bpy.ops.wm.open_mainfile(filepath=SRC)
rig = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
BONES = set(b.name for b in rig.data.bones)
TINY = 0.004            # islands smaller than 4 mm across are debris at any viewing distance in this video


def islands(bm):
    bm.verts.ensure_lookup_table(); cid = -np.ones(len(bm.verts), int); comps = []
    for v in bm.verts:
        if cid[v.index] >= 0: continue
        st = [v]; cur = []
        while st:
            x = st.pop()
            if cid[x.index] >= 0: continue
            cid[x.index] = len(comps); cur.append(x.index); st.extend(e.other_vert(x) for e in x.link_edges)
        comps.append(np.array(cur))
    return comps, cid


report = {}
for o in [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]:
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    co = np.array([v.co[:] for v in bm.verts])
    comps, cid = islands(bm)
    ext = np.array([np.ptp(co[c], axis=0).max() if len(c) > 1 else 0 for c in comps])
    nface = np.zeros(len(comps), int)
    for f in bm.faces: nface[cid[f.verts[0].index]] += 1
    tiny = [i for i in range(len(comps)) if ext[i] < TINY or nface[i] == 0]
    degen = [f.index for f in bm.faces if f.calc_area() < 1e-10]
    # normals: an island is 'inconsistent' if recalculating outward normals flips a large share of its faces
    bm2 = bm.copy(); bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces[:]); bm2.faces.ensure_lookup_table()
    flipped = np.array([bm.faces[i].normal.dot(bm2.faces[i].normal) < 0 for i in range(len(bm.faces))])
    fl_isl = {}
    for f in bm.faces:
        if flipped[f.index]: fl_isl[cid[f.verts[0].index]] = fl_isl.get(cid[f.verts[0].index], 0) + 1
    bm2.free()
    # weights
    gname = {g.index: g.name for g in o.vertex_groups}
    W = [[(gname[g.group], g.weight) for g in v.groups if g.weight > 1e-6] for v in me.vertices]
    nz = np.array([len(w) for w in W]); sums = np.array([sum(x for _, x in w) for w in W])
    missing = sorted(set(n for w in W for n, _ in w if n not in BONES))
    dom = np.array([max(w, key=lambda t: t[1])[0] if w else '' for w in W], dtype=object)
    # torn weights: islands whose vertices disagree wildly about their dominant bone family (e.g. half on a leg, half on the hips)
    torn = []
    for i, c in enumerate(comps):
        if len(c) < 8: continue
        d = dom[c]; vals, cnt = np.unique(d, return_counts=True)
        if len(vals) > 1 and cnt.max() / len(c) < 0.5 and ext[i] < 0.15: torn.append(i)
    r = dict(verts=len(co), faces=len(bm.faces), islands=len(comps), tiny_islands=len(tiny), tiny_verts=int(sum(len(comps[i]) for i in tiny)),
             degenerate_faces=len(degen), islands_with_flipped_faces=len(fl_isl), flipped_faces=int(flipped.sum()),
             zero_weight_verts=int((sums < 1e-4).sum()), unnormalised_verts=int((np.abs(sums - 1) > 0.01).sum()),
             over4_influences=int((nz > 4).sum()), max_influences=int(nz.max()), weights_to_missing_bones=missing, torn_islands=len(torn))
    report[o.name] = r
    print('AUDIT', o.name, r)
    if FIX:
        # 1) delete debris islands + degenerate faces
        kill_v = set(int(v) for i in tiny for v in comps[i])
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in sorted(kill_v)], context='VERTS')
        bm.faces.ensure_lookup_table()
        bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
        # 2) consistent outward normals on CLOSED islands only (open armour plates have no inside/outside: those are rendered
        #    double-sided instead, see the material flag below)
        comps2, cid2 = islands(bm); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
        open_isl = set(cid2[e.verts[0].index] for e in bm.edges if len(e.link_faces) != 2)
        closed_faces = [f for f in bm.faces if cid2[f.verts[0].index] not in open_isl]
        if closed_faces: bmesh.ops.recalc_face_normals(bm, faces=closed_faces)
        print('normals recalculated on', len(comps2) - len(open_isl), 'closed islands;', len(open_isl), 'open shells -> double-sided')
        bm.to_mesh(me); bm.free(); me.update()
        # 3) weights: drop groups of missing bones, max 4 influences, normalised (what glTF/three can represent exactly)
        for g in list(o.vertex_groups):
            if g.name not in BONES: o.vertex_groups.remove(g)
        bpy.context.view_layer.objects.active = o
        for ob in bpy.context.selected_objects: ob.select_set(False)
        o.select_set(True)
        bpy.ops.object.vertex_group_clean(group_select_mode='ALL', limit=0.01)
        bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
        zero = [v.index for v in me.vertices if sum(g.weight for g in v.groups) < 1e-4]
        if zero:                                    # orphan verts -> weight to the nearest bone head
            heads = {b.name: (rig.matrix_world @ b.head_local) for b in rig.data.bones}
            for vi in zero:
                p = o.matrix_world @ me.vertices[vi].co; n = min(heads, key=lambda k: (heads[k] - p).length)
                (o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([vi], 1.0, 'REPLACE')
        else:
            bm = None
        for m in me.materials:
            if m: m.use_backface_culling = False       # exported as glTF doubleSided: open shells never vanish (the 'shin hole')
        print('FIXED', o.name, 'removed islands', len(tiny), 'verts', len(kill_v), 'orphan verts reweighted', len(zero))
    else:
        bm.free()
if FIX:
    bpy.ops.wm.save_as_mainfile(filepath=FIX)
    print('SAVED', FIX)
