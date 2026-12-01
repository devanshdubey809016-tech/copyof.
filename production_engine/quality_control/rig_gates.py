"""Rig / skin integrity gates (glTF hybrid pipeline). Run on a prepared character .blend (static checks) and on the performance
actors.blend (posed checks).

  python3 rig_gates.py FILE.blend [--step N] [--rigs A,B] [--report out.json]

Checks
  1. series chains (static): a bone whose rest head sits on another bone's rest tail must be that bone's child. Rigs exported from
     constraint-driven rigs (Auto-Rig Pro *_stretch / *_twist bones) are flat in the file; parented wrongly, a rotation-only retarget
     leaves every second limb segment pivoting at its rest position (torn arms/legs, "clothes tearing").  [video_003, 2026-11-30]
  2. chain gaps (posed): posed distance between those head/tail pairs; must stay < 5 mm.
  3. edge stretch (posed): an edge is torn when > 2.2x AND > 3 cm longer than at rest (or < 0.3x); > 3 % torn edges in a mesh = FAIL,
     > 3 % = WARN (look at that frame at full resolution). Calibration in the code comment below.
Exit code 1 if any gate fails."""
import sys, json
import numpy as np

STRETCH_HI, STRETCH_LO, STRETCH_ABS = 2.2, 0.30, 0.03     # an edge is torn when > 2.2x AND > 3 cm longer (or < 0.3x)
STRETCH_FAIL, STRETCH_WARN = 0.08, 0.03                   # fraction of a mesh's edges torn in its worst frame
# calibrated 2026-12-01 on video_003 full-res renders: garments under linear-blend skinning stretch 3-7 % of edges with arms overhead
# (haori/kimono armpits) or seated hips (hakama ties) without a visible tear (S08/S02/S20 test frames). The limb-chain bug that DID tear is
# caught by the chain-gap gate (0.2-0.38 m gaps), not by this fraction. WARN frames must be looked at in the review.
GAP_MAX = 0.005


def series_problems(rig, tol=0.004):
    B = rig.data.bones; out = []
    for b in B:
        prev = [q for q in B if q is not b and (q.tail_local - b.head_local).length < tol]
        if not prev or b.parent in prev: continue
        if b.parent is not None and (b.parent.tail_local - b.head_local).length < tol: continue
        out.append((b.name, b.parent.name if b.parent else None, [q.name for q in prev]))
    return out


def skinned(rig):
    import bpy
    return [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' and m.object == rig for m in o.modifiers)]


def posed_checks(rig, frames, step_report=None):
    import bpy
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    B = rig.data.bones
    pairs = [(q.name, b.name) for b in B for q in B if q is not b and (q.tail_local - b.head_local).length < 0.004]
    meshes = skinned(rig); rest = {}
    for o in meshes:
        E = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
        R = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', R); R = R.reshape(-1, 3)
        L0 = np.linalg.norm(R[E[:, 0]] - R[E[:, 1]], axis=1)
        rest[o.name] = (E, L0, L0 > 2e-4)
    gap = {}; st = {}
    for f in frames:
        sc.frame_set(f); dg.update()
        P = rig.pose.bones
        for a, b in pairs:
            g = (P[a].tail - P[b].head).length * rig.matrix_world.to_scale().x
            if g > gap.get((a, b), (0, 0))[0]: gap[(a, b)] = (g, f)
        for o in meshes:
            ev = o.evaluated_get(dg); me = ev.to_mesh()
            X = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', X); X = X.reshape(-1, 3); ev.to_mesh_clear()
            E, L0, ok = rest[o.name]
            if len(X) != len(o.data.vertices) or not ok.any(): continue
            Lp = np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1)[ok]; r = Lp / L0[ok]
            frac = float((((r > STRETCH_HI) & (Lp - L0[ok] > STRETCH_ABS)) | (r < STRETCH_LO)).mean())
            k = o.name
            if frac > st.get(k, (-1, 0, 0))[0]: st[k] = (frac, f, float(r.max()))
    return gap, st


def main():
    import bpy
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    bpy.ops.wm.open_mainfile(filepath=a[0])
    step = int(a[a.index('--step') + 1]) if '--step' in a else 10
    only = a[a.index('--rigs') + 1].split(',') if '--rigs' in a else None
    sc = bpy.context.scene; ok = True; rep = {}
    for o in bpy.data.objects: o.hide_viewport = False
    animated = sc.frame_end > sc.frame_start and any(r.animation_data and r.animation_data.action for r in bpy.data.objects if r.type == 'ARMATURE')
    for rig in [o for o in bpy.data.objects if o.type == 'ARMATURE' and (only is None or o.name in only)]:
        sp = series_problems(rig)
        for n, p, prev in sp: print(f'FAIL series chain {rig.name}: {n} parented to {p} but its head sits on the tail of {prev}')
        ok &= not sp; rep[rig.name] = dict(series=sp)
        if animated:
            gap, st = posed_checks(rig, range(sc.frame_start, sc.frame_end + 1, step))
            bad_g = {f'{k[0]}->{k[1]}': v for k, v in gap.items() if v[0] > GAP_MAX}
            bad_s = {k: v for k, v in st.items() if v[0] > STRETCH_FAIL}
            for k, (fr, f, mx) in st.items():
                if STRETCH_WARN < fr <= STRETCH_FAIL: print(f'WARN edge stretch {rig.name} {k}: {fr * 100:.1f} % edges torn at frame {f} - look at it in the review')
            for k, (g, f) in bad_g.items(): print(f'FAIL chain gap {rig.name} {k}: {g * 1000:.0f} mm at frame {f}')
            for k, (fr, f, mx) in bad_s.items(): print(f'FAIL edge stretch {rig.name} {k}: {fr * 100:.1f} % of edges torn (> {STRETCH_HI}x and > 3 cm) at frame {f}')
            worst = max([v[0] for v in st.values()] or [0.0])
            print(f'{rig.name}: max chain gap {max([v[0] for v in gap.values()] or [0]) * 1000:.1f} mm, worst torn-edge fraction {worst * 100:.2f} %')
            ok &= not bad_g and not bad_s; rep[rig.name].update(gaps=bad_g, stretch=bad_s)
    if '--report' in a: json.dump(rep, open(a[a.index('--report') + 1], 'w'), indent=1, default=str)
    print('RIG GATES', 'PASS' if ok else 'FAIL')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
