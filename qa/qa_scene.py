#!/usr/bin/env python3
"""Scene QA for one shot, run on the saved shot file (renders/SID.blend, written by `shots.py SID full|save`).
  python3 tools/qa_scene.py PROJECT_ROOT SID [SID ...]          -> prints PASS/FAIL lines, exit 1 on any FAIL
Checks (2D-cutout-in-3D style):
  eyes        every character sequence: closed-eye frames <= 12 % (blinks/winks only)
  walk_dir    a walking character that moves sideways on screen must face/look the way it moves (no moonwalk / backwards)
  grounded    character cards: feet on the surface below them (|gap| <= 0.10 m) at first/mid/last frame (riding/seated skipped)
  inside      animated meshes (doors, poles, props): < 15 % of their vertices inside a static closed mesh
  attached    rules in data/continuity.json "attached": child must be parented (chain) to the parent pattern and touch it
  continuity  rules in data/continuity.json "state": e.g. objects hidden / rotated from a given shot on
  framing     character cards: the drawn character (opaque pixels of the sprite) stays inside the frame, never cut by an edge
              (head, body, limbs, props). Intentional crops only with the card property "allow_cut" = "feet" (bottom edge) or "any"
  render      720x1280, 30 fps, fixed seed, no camera noise modifiers (no shake), transparent bounces >= 64 when puffs exist
"""
import sys, os, json, glob, fnmatch, math
import bpy, mathutils
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

ROOT = sys.argv[1]; SIDS = sys.argv[2:]
CONT = json.load(open(f"{ROOT}/data/continuity.json")) if os.path.exists(f"{ROOT}/data/continuity.json") else {}
SHOT_ORDER = CONT.get("order", [])
CLOSED = {'closed'}
fails = 0


def report(sid, name, ok, msg):
    global fails
    print(f"{sid} {name:11s} {'PASS' if ok else 'FAIL'}  {msg}")
    if not ok: fails += 1


def rendered(o):
    if o.hide_render: return False
    for c in o.users_collection:
        if c.hide_render: return False
    return True if o.parent is None else rendered(o.parent)


def seq_meta(o):
    m = o.material_slots[0].material if o.material_slots else None
    if not m or not m.node_tree: return None
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            d = os.path.dirname(bpy.path.abspath(n.image.filepath))
            mf = os.path.join(d, "meta.json")
            if os.path.exists(mf): return json.load(open(mf)), d
    return None


def frame_of(o, f, meta):
    """sequence frame index shown at scene frame f (cards start at image_user.frame_start)."""
    m = o.material_slots[0].material
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE':
            iu = n.image_user; k = f - iu.frame_start
            if iu.use_cyclic: k %= meta['n']
            return max(0, min(meta['n'] - 1, k))
    return 0


def check(sid):
    path = f"{ROOT}/renders/{sid}.blend"
    if not os.path.exists(path): report(sid, "file", False, "missing " + path); return
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene; cam = sc.camera; f0, f1 = sc.frame_start, sc.frame_end
    fm = (f0 + f1) // 2
    cards = [o for o in sc.objects if o.type == 'MESH' and o.name.startswith('C_') and rendered(o)]
    # ---- render settings
    c = sc.cycles; msgs = []
    if (sc.render.resolution_x, sc.render.resolution_y) != (720, 1280): msgs.append("res %dx%d" % (sc.render.resolution_x, sc.render.resolution_y))
    if sc.render.fps != 30: msgs.append("fps %d" % sc.render.fps)
    if c.use_animated_seed: msgs.append("animated seed")
    shake = False
    for ob in (cam, cam.parent) if cam.parent else (cam,):
        ad = ob.animation_data
        if ad and ad.action:
            for fc in _fcurves(ad.action):
                if any(m.type == 'NOISE' for m in fc.modifiers): shake = True
    if shake: msgs.append("camera NOISE modifier (shake)")
    if any(o.name.startswith(tuple(['dust', 'wisp', 'kick', 'rd', 'doordust'])) for o in sc.objects) and c.transparent_max_bounces < 64:
        msgs.append("transparent bounces %d < 64 with dust puffs" % c.transparent_max_bounces)
    report(sid, "render", not msgs, ", ".join(msgs) or "ok")
    # ---- eyes + walk direction
    bad_eyes = []; bad_walk = []
    for o in cards:
        r = seq_meta(o)
        if not r: continue
        meta, d = r
        if 'eyes' in meta and meta['n'] >= 24:
            fr = [e for e in meta['eyes'] if e]
            closed = sum(1 for e in fr if any(x in CLOSED for x in e))
            if fr and closed / len(fr) > 0.12: bad_eyes.append(f"{o.name} {100 * closed / len(fr):.0f}%")
        if 'poses' in meta:
            # screen motion per frame vs. the look of the drawing
            prev = None; wrong = tot = 0
            for f in range(f0, f1 + 1, 2):
                sc.frame_set(f); p = world_to_camera_view(sc, cam, o.matrix_world.translation)
                if prev is not None:
                    dx = p.x - prev.x
                    k = frame_of(o, f, meta); ps = meta['poses'][k] if k < len(meta['poses']) else []
                    if ps and abs(dx) > 0.002:
                        look, facing, ll, rl, lift, sitting = ps[0]
                        lls = [q[0][2] for q in meta['poses'] if q]
                        walking = (max(lls) - min(lls) > 6) or lift > 0
                        if walking and not sitting and facing == 'front' and lift == 0:
                            tot += 1
                            if look * dx <= 0 or abs(look) < 0.25: wrong += 1
                prev = p
            if tot >= 3 and wrong / tot > 0.3: bad_walk.append(f"{o.name} {wrong}/{tot} frames face against travel")
    report(sid, "eyes", not bad_eyes, "; ".join(bad_eyes) or f"{len(cards)} cards ok")
    report(sid, "walk_dir", not bad_walk, "; ".join(bad_walk) or "ok")
    # ---- framing: no character cut by the frame edge unless intentional
    import numpy as _np
    _bbox_cache = {}
    def opaque_bbox(png):
        if png not in _bbox_cache:
            img = bpy.data.images.load(png, check_existing=True); w, h = img.size
            a = _np.array(img.pixels[:], dtype=_np.float32).reshape(h, w, 4)[::-1, :, 3]     # blender rows start at the bottom
            ys, xs = _np.where(a > 0.5)
            _bbox_cache[png] = None if len(xs) == 0 else (xs.min() / w, xs.max() / w, ys.min() / h, ys.max() / h)   # uv, origin bottom-left
            bpy.data.images.remove(img)
        return _bbox_cache[png]
    cut = []
    for f in range(f0 + 4, f1 - 3, max(1, (f1 - f0) // 6)):
        sc.frame_set(f)
        for o in cards:
            mode = o.get('allow_cut', '')
            if mode == 'any': continue
            r = seq_meta(o)
            if not r: continue
            meta, d = r; k = frame_of(o, f, meta)
            pngs = sorted(glob.glob(os.path.join(d, '*.png')))
            if not pngs: continue
            bb = opaque_bbox(pngs[min(k, len(pngs) - 1)])
            if not bb: continue
            me = o.data; uv = me.uv_layers.active.data
            # card is a quad: map uv -> world with the 4 corners (bilinear)
            cs = {}
            for poly in me.polygons:
                for li in poly.loop_indices:
                    u_, v_ = uv[li].uv; cs[(round(u_), round(v_))] = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            if len(cs) < 4: continue
            def P(u_, v_): return (cs[(0, 0)] * (1 - u_) * (1 - v_) + cs[(1, 0)] * u_ * (1 - v_) + cs[(0, 1)] * (1 - u_) * v_ + cs[(1, 1)] * u_ * v_)
            x0, x1, y0, y1 = bb      # y from top of image -> v = 1 - y
            pts = {'left': P(x0, 1 - (y0 + y1) / 2), 'right': P(x1, 1 - (y0 + y1) / 2), 'top': P((x0 + x1) / 2, 1 - y0), 'bottom': P((x0 + x1) / 2, 1 - y1)}
            for side, wp in pts.items():
                c2 = world_to_camera_view(sc, cam, wp)
                if c2.z <= 0: continue
                out = c2.x < -0.005 or c2.x > 1.005 or c2.y < -0.005 or c2.y > 1.005
                if out and not (mode == 'feet' and side == 'bottom'):
                    cut.append(f"{o.name}@{f} {side} off-frame"); break
    report(sid, "framing", not cut, "; ".join(sorted(set(cut))[:6]) or "ok")
    # ---- grounded
    deps = bpy.context.evaluated_depsgraph_get(); floating = []
    skip = ('C_', 'puff', 'dust', 'Contact', 'CloudLayer', 'contact')
    for f in (f0 + 4, fm, f1 - 4):
        sc.frame_set(f); deps = bpy.context.evaluated_depsgraph_get()
        for o in cards:
            if o.get('allow_air'): continue
            r = seq_meta(o)
            if r and r[0].get('poses') and any(q and q[0][5] for q in r[0]['poses']): continue   # riding / seated
            pos = o.matrix_world.translation.copy()
            hit = None; start = pos + mathutils.Vector((0, 0, 0.6)); dirv = mathutils.Vector((0, 0, -1))
            for _ in range(8):
                ok, loc, nrm, idx, ob, mx = sc.ray_cast(deps, start, dirv, distance=50)
                if not ok: break
                if ob.name.startswith(skip) or ob.hide_render: start = loc + dirv * 0.002; continue
                hit = loc; break
            if hit is None: continue
            gap = pos.z - hit.z
            if abs(gap) > 0.10: floating.append(f"{o.name}@{f} gap {gap:+.2f} m")
    report(sid, "grounded", not floating, "; ".join(floating[:6]) or "ok")
    # ---- animated meshes inside static meshes
    statics = [o for o in sc.objects if o.type == 'MESH' and not o.animation_data and rendered(o) and not o.parent
               and not o.name.startswith(skip) and len(o.data.polygons) > 4 and len(o.data.polygons) < 200000]
    movers = [o for o in sc.objects if o.type == 'MESH' and rendered(o) and (o.animation_data or (o.parent and o.parent.animation_data))
              and not o.name.startswith(skip) and not o.name.startswith(('Banner', 'Cam', 'merlon')) and '/' not in o.name]   # '/' = parts inside imported library assets (their own baked animation)
    def mw(o, f): sc.frame_set(f); return o.matrix_world.copy()
    movers = [o for o in movers if (mw(o, f0).translation - mw(o, f1).translation).length > 0.02 or
              abs((mw(o, f0).to_quaternion().rotation_difference(mw(o, f1).to_quaternion())).angle) > 0.05]
    inside = []
    if movers:
        sc.frame_set(f1); deps = bpy.context.evaluated_depsgraph_get()
        trees = []
        import bmesh
        for s_ in statics:
            ev = s_.evaluated_get(deps); me = ev.to_mesh()
            bm = bmesh.new(); bm.from_mesh(me); closed = all(e.is_manifold for e in bm.edges); bm.free()
            if not closed: ev.to_mesh_clear(); continue          # parity test needs closed meshes (skip planes/terrain)
            trees.append((s_.name, BVHTree.FromPolygons([s_.matrix_world @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])))
            ev.to_mesh_clear()
        for o in movers:
            ev = o.evaluated_get(deps); me = ev.to_mesh(); vs = [o.matrix_world @ v.co for v in me.vertices][::max(1, len(me.vertices) // 200)]
            if len(me.vertices) <= 4: ev.to_mesh_clear(); continue     # flat sprite planes (army strips, cards)
            piv = o.matrix_world.translation
            vs = [v for v in vs if (v - piv).length > 0.45] or vs     # hinge/pivot region of rotating parts may overlap its post
            cen = sum(vs, mathutils.Vector()) / len(vs)
            vs = [v + (cen - v).normalized() * min(0.08, (cen - v).length * 0.5) for v in vs]   # tolerate contact (sitting on a floor, hinge)
            ev.to_mesh_clear()
            if not vs: continue
            n_in = 0
            for v in vs:
                for name, t in trees:
                    # parity test along +X
                    cnt = 0; st = v.copy()
                    for _ in range(20):
                        h = t.ray_cast(st, mathutils.Vector((1, 0.0013, 0.0007)))
                        if h[0] is None: break
                        cnt += 1; st = h[0] + mathutils.Vector((1, 0.0013, 0.0007)) * 1e-3
                    if cnt % 2 == 1: n_in += 1; break
            if n_in / len(vs) > 0.15: inside.append(f"{o.name} {100 * n_in / len(vs):.0f}% inside")
    report(sid, "inside", not inside, "; ".join(inside[:6]) or f"{len(movers)} movers ok")
    # ---- attachment + continuity
    msgs = []
    for child_pat, parent_pat in CONT.get("attached", {}).items():
        for o in sc.objects:
            if not fnmatch.fnmatch(o.name, child_pat) or o.hide_render: continue
            p = o.parent; chain = []
            while p: chain.append(p.name); p = p.parent
            if not any(fnmatch.fnmatch(n, parent_pat) for n in chain): msgs.append(f"{o.name} not parented to {parent_pat}"); continue
            par = next(sc.objects[n] for n in chain if fnmatch.fnmatch(n, parent_pat))
            pv = [par.matrix_world @ v.co for v in par.data.vertices]; cv = [o.matrix_world @ v.co for v in o.data.vertices]
            lo = mathutils.Vector([min(v[i] for v in pv) for i in range(3)]); hi = mathutils.Vector([max(v[i] for v in pv) for i in range(3)])
            dist = min(math.sqrt(sum(max(0, lo[i] - v[i], v[i] - hi[i]) ** 2 for i in range(3))) for v in cv)
            if dist > 0.15: msgs.append(f"{o.name} {dist:.2f} m from {par.name}")
    if SHOT_ORDER and sid in SHOT_ORDER:
        idx = SHOT_ORDER.index(sid)
        for rule in CONT.get("state", []):
            if idx < SHOT_ORDER.index(rule["from"]): continue
            for o in sc.objects:
                if not fnmatch.fnmatch(o.name, rule["objects"]): continue
                if rule.get("hidden") and not o.hide_render: msgs.append(f"{o.name} visible after {rule['from']}")
                if "min_rot_z_deg" in rule:
                    sc.frame_set(f1)
                    if abs(math.degrees(o.matrix_world.to_euler().z)) < rule["min_rot_z_deg"]: msgs.append(f"{o.name} not open ({rule['from']}+)")
    report(sid, "continuity", not msgs, "; ".join(msgs[:6]) or "ok")


def _fcurves(action):
    try:
        return list(action.fcurves)
    except AttributeError:
        out = []
        for l in action.layers:
            for st in l.strips:
                for cb in st.channelbags: out += list(cb.fcurves)
        return out


for sid in SIDS:
    try:
        check(sid)
    except Exception as e:
        import traceback; traceback.print_exc(); report(sid, "qa", False, f"crashed: {e}")
print("QA SCENE", "FAIL" if fails else "PASS", fails, "failures")
sys.exit(1 if fails else 0)
