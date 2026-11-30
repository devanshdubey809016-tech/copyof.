"""Floating-debris detector over the whole performance: for every skinned mesh of every character, at every Nth frame, evaluate the
deformed mesh and measure each vertex's distance to the nearest bone segment of its rig. Debris (scraps left at rest positions,
torn weights, stray islands) shows up as vertices far from every bone.
  python3 debris_check.py ACTORS.blend [step]"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); step = int(a[1]) if len(a) > 1 else 15
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
LIMIT = {'KOJIRO': 0.42}                     # armour sode/kabuto reach ~0.35 m from the bone axes
worst = {}
for rig in [o for o in bpy.data.objects if o.type == 'ARMATURE']:
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' and m.object == rig for m in o.modifiers)]
    for f in range(0, sc.frame_end + 1, step):
        sc.frame_set(f); dg.update()
        H = np.array([list(rig.matrix_world @ pb.head) for pb in rig.pose.bones]); T = np.array([list(rig.matrix_world @ pb.tail) for pb in rig.pose.bones])
        D = T - H; L2 = np.maximum((D * D).sum(1), 1e-9)
        for o in meshes:
            ev = o.evaluated_get(dg); me = ev.to_mesh()
            P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
            M = np.array(ev.matrix_world); P = P @ M[:3, :3].T + M[:3, 3]; ev.to_mesh_clear()
            best = np.full(len(P), 9.0)
            for i in range(len(H)):
                t = np.clip(((P - H[i]) @ D[i]) / L2[i], 0, 1); d = np.linalg.norm(P - (H[i] + t[:, None] * D[i]), axis=1); best = np.minimum(best, d)
            lim = LIMIT.get(rig.name, 0.38); bad = int((best > lim).sum())
            k = (rig.name, o.name)
            if bad or k not in worst or best.max() > worst[k][0]:
                if k not in worst or best.max() > worst[k][0] or bad > worst[k][2]: worst[k] = (float(best.max()), f, max(bad, worst.get(k, (0, 0, 0))[2]))
for k, (m, f, bad) in sorted(worst.items()):
    print(f'{k[0]:9s} {k[1]:32s} max dist to skeleton {m:5.2f} m (frame {f:4d})  debris verts (worst frame) {bad}')
