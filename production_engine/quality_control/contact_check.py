"""Contact gate for a whole performance (actors.blend + contacts.json written by the project's animate.py). Exact triangle-triangle
overlap (BVHTree.overlap) per frame, plus terrain contact:

  props x characters      every hand / thrown prop against every character; the holder's grip faces (hand + fingers) may touch
  props x supports        props against the boat hull etc.; oars may touch within lock_radius of their oarlock
  characters x supports   characters against the hull; only feet faces may touch (standing / kneeling on the boards is solved
                          with a gap, so knees/shins/buttocks must NOT overlap)
  character pairs         e.g. the rower and the passenger, the duellists
  prop pairs              e.g. knife x oar while carving (reported, allowed inside an event window)
  terrain                 props below the terrain (sand / seabed) by > 1 cm; characters sinking > 4 cm or (ground_contact list)
                          floating > 4 cm while on land
  events                  time windows where a named pair is SUPPOSED to touch (a strike landing) are allowed

  python3 contact_check.py ACTORS.blend CONTACTS.json [--step N] [--terrain module:function] [--report out.json]
Exit code 1 if anything is reported. Lessons: documentation/GLTF_HYBRID_ENGINE.md (contact gate)."""
import sys, json, importlib, os
import numpy as np


def main():
    import bpy
    from mathutils.bvhtree import BVHTree
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    bpy.ops.wm.open_mainfile(filepath=a[0]); C = json.load(open(a[1]))
    step = int(a[a.index('--step') + 1]) if '--step' in a else 2
    hfn = None
    if '--terrain' in a:
        mod, fn = a[a.index('--terrain') + 1].split(':'); sys.path.insert(0, os.path.dirname(mod)); hfn = getattr(importlib.import_module(os.path.basename(mod)), fn)
    sc = bpy.context.scene; FPS = sc.render.fps
    for o in bpy.data.objects: o.hide_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    bodies = {r.name: [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' and m.object == r for m in o.modifiers)] for r in rigs}
    props = {n: bpy.data.objects[n] for n in C['props'] if n in bpy.data.objects}
    supports = {n: bpy.data.objects[n] for n in C.get('supports', {}) if n in bpy.data.objects}
    dom = {}; MP = {}
    for rn, objs in bodies.items():
        for o in objs:
            gn = {g.index: g.name for g in o.vertex_groups}
            dv = [gn[max(v.groups, key=lambda g: g.weight).group] if len(v.groups) else '' for v in o.data.vertices]
            dom[o.name] = [dv[p.vertices[0]] for p in o.data.polygons]
            MP[o.name] = [tuple(p.vertices) for p in o.data.polygons]

    def bvh(o):
        ev = o.evaluated_get(dg); M = ev.matrix_world
        if M.to_scale().length < 0.01: return None, None, None
        me = ev.to_mesh(); V = [M @ v.co for v in me.vertices]; P = [tuple(p.vertices) for p in me.polygons]
        X = np.array([list(v) for v in V]); ev.to_mesh_clear()
        return BVHTree.FromPolygons(V, P, epsilon=0.0), X, P

    def in_event(x, y, t):
        return any({e['a'], e['b']} == {x, y} and e['t0'] <= t <= e['t1'] for e in C.get('events', []))

    hits = {}; depth = {}
    def add(k, f, n, d=0.0):
        hits.setdefault(k, []).append((f, n)); depth[k] = max(depth.get(k, 0.0), d)

    for f in range(sc.frame_start, sc.frame_end + 1, step):
        sc.frame_set(f); dg.update(); t = f / FPS
        B = {rn: [(o.name,) + bvh(o)[:2] for o in objs] for rn, objs in bodies.items()}
        PR = {n: bvh(o) for n, o in props.items()}
        SU = {n: bvh(o) for n, o in supports.items()}
        for pn, (pb, PX, PP) in PR.items():
            if pb is None: continue
            cfg = C['props'][pn]
            for rn, lst in B.items():
                if in_event(pn, rn, t): continue
                n = 0
                for on, bb, _ in lst:
                    if bb is None: continue
                    for i, j in pb.overlap(bb):
                        if rn == cfg.get('holder') and dom[on][j] in cfg.get('grip', []): continue
                        n += 1
                if n: add((pn, rn), f, n)
            for sn, (sb, _, _) in SU.items():
                if sb is None: continue
                al = C['supports'][sn].get('allow_props', {}).get(pn)
                pairs = pb.overlap(sb)
                if al is not None:
                    # allowed contact near the oarlock (measured in the support's parent = boat space)
                    par = supports[sn].parent; Mi = np.array((par.matrix_world if par else supports[sn].matrix_world).inverted())
                    Xl = PX @ Mi[:3, :3].T + Mi[:3, 3]
                    rad = C['supports'][sn].get('lock_radius', 0.09)
                    if C['supports'][sn].get('lock_by_support_face'):
                        # judge the contact by WHERE on the support it is: the oar shaft's faces are long, the hull's are small
                        SX = SU[sn][1] @ Mi[:3, :3].T + Mi[:3, 3]; SP = SU[sn][2]
                        nearS = np.linalg.norm(SX - np.array(al)[None], axis=1) < max(rad, 0.12)
                        pairs = [(i, j) for i, j in pairs if not nearS[list(SP[j])].any()]
                    else:
                        near = np.linalg.norm(Xl - np.array(al)[None], axis=1) < rad
                        pairs = [(i, j) for i, j in pairs if not near[list(PP[i])].any()]
                if pairs: add((pn, sn), f, len(pairs))
            if hfn is not None and pn in C.get('terrain_props', []):
                d = float((np.asarray(hfn(PX[:, 0], PX[:, 1])) - PX[:, 2]).max())
                if d > 0.01: add((pn, 'TERRAIN'), f, 1, d)
        for sn, (sb, _, _) in SU.items():
            if sb is None: continue
            cs = C['supports'][sn]; feet = cs.get('feet', []); graze = cs.get('graze', 0.008); drape = cs.get('drape', {})
            for rn, lst in B.items():
                n = 0; dmax = 0.0
                for on, bb, X in lst:
                    if bb is None: continue
                    tol = max([v for k, v in drape.items() if k in on] + [graze])
                    for i, j in sb.overlap(bb):
                        if any(k in dom[on][j] for k in feet): continue
                        # grazing contact (cloth resting on the boards, a seat under the buttocks): every vertex of the face lies
                        # within tol of the support surface -> contact, not penetration
                        d = max(sb.find_nearest(__import__('mathutils').Vector(X[v]))[3] for v in MP[on][j])
                        if d <= tol: continue
                        n += 1; dmax = max(dmax, d)
                if n: add((sn, rn), f, n, dmax)
        for x, y in C.get('character_pairs', []):
            if x not in B or y not in B or in_event(x, y, t): continue
            n = sum(len(b1.overlap(b2)) for _, b1, _ in B[x] for _, b2, _ in B[y] if b1 and b2)
            if n: add((x, y), f, n)
        for x, y in C.get('prop_pairs', []):
            if x in PR and y in PR and PR[x][0] and PR[y][0]:
                n = len(PR[x][0].overlap(PR[y][0]))
                if n and not in_event(x, y, t): add((x, y), f, n)
        if hfn is not None:
            for rn, lst in B.items():
                drape = C.get('terrain_drape', {})
                parts = [(on, X_) for on, b_, X_ in lst if b_ is not None]
                if not parts: continue
                lows = []
                for on, X_ in parts:                     # garments that drape onto the sand (a seated hakama hem) may dip by their tolerance
                    g = np.asarray(hfn(X_[:, 0], X_[:, 1])); tol = max([v for k, v in drape.items() if k in on] + [0.0])
                    lows.append((float((X_[:, 2] - g).min()) + tol, tol == 0))
                low = min(l for l, _ in lows); solid = [l for l, s_ in lows if s_]; low_solid = min(solid) if solid else low
                if low < -0.04: add((rn, 'TERRAIN sinks'), f, 1, -low)
                if rn in C.get('ground_contact', {}) and low_solid > 0.04:
                    spans = C['ground_contact'][rn]
                    if any(s0 <= t < s1 for s0, s1 in spans): add((rn, 'TERRAIN floats'), f, 1, low_solid)

    def ranges(fr):
        out = []; s = p = None; m = 0
        for f, n in fr:
            if s is None: s = p = f; m = n
            elif f - p <= step: p = f; m = max(m, n)
            else: out.append((s, p, m)); s = p = f; m = n
        if s is not None: out.append((s, p, m))
        return out

    rep = {}
    for k, fr in sorted(hits.items()):
        rr = ranges(fr); tot = sum(e - s + step for s, e, _ in rr) / FPS
        rep[f'{k[0]} x {k[1]}'] = dict(seconds=round(tot, 2), depth_m=round(depth.get(k, 0), 3), spans=[(round(s / FPS, 2), round(e / FPS, 2), m) for s, e, m in rr])
        print(f'FAIL {k[0]:16s} x {k[1]:16s} {tot:6.2f} s in {len(rr):3d} spans; worst {max(m for *_, m in rr):5d} tri pairs' +
              (f', depth {depth[k]:.3f} m' if depth.get(k) else '') + '; spans(s): ' + ', '.join(f'{s / FPS:.2f}-{e / FPS:.2f}' for s, e, _ in rr[:8]) + (' ...' if len(rr) > 8 else ''))
    if '--report' in a: json.dump(rep, open(a[a.index('--report') + 1], 'w'), indent=1)
    print('CONTACT GATE', 'PASS (0 intersections outside allowed contact)' if not hits else f'FAIL ({len(hits)} pairs)')
    sys.exit(0 if not hits else 1)


if __name__ == '__main__':
    main()
