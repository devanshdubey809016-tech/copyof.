"""Character tools for library characters (run inside Blender / bpy):
  * clean_rig(): replace a production rig (Auto-Rig Pro, Mixamo-style ...) by a constraint-free deform-only skeleton with the same bone
    names and rest transforms, so the skinned meshes deform exactly as before and every bone can be keyed directly;
  * load_ual(): import the Quaternius Universal Animation Library 1+2 (CC0) source skeleton and its 86 clips;
  * sample_clip(): world-space rest/pose rotations + pelvis position of the source for every frame of a clip;
  * Timeline: compose clips (with blends, speeds, loops) and per-bone additive offsets into one baked action on the clean rig.
Retarget rule (rest-direction aligned delta transfer): target_world(t) = [S(t) S_rest^-1] A T_rest, where A turns the target bone's rest
direction onto the source bone's rest direction (limbs only: A-pose vs T-pose); spine/head/pelvis use A = I. Translation: pelvis offset
from rest scaled by the hip-height ratio. Both skeletons face -Y with the character's left on +X (checked)."""
import bpy, math
from mathutils import Matrix, Quaternion, Vector

UAL_FILES = ['/home/claude/assets/raw/ual/Universal Animation Library[Standard]/Unreal-Godot/UAL1_Standard.glb',
             '/home/claude/assets/raw/ual2/Universal Animation Library 2[Standard]/Unreal-Godot/UAL2_Standard.glb']
LIMB_KEYS = ('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky', 'thigh', 'calf', 'foot', 'ball', 'clavicle')


def world_rest(arm, name):
    m = arm.matrix_world @ arm.data.bones[name].matrix_local
    return m


def clean_rig(arm, keep, parent_map, name='RIG', delete_others=True):
    """keep: deform bone names to keep; parent_map: name -> parent name (None = root of the new skeleton)."""
    sc = bpy.context.scene
    rests = {n: world_rest(arm, n) for n in keep}
    ad = bpy.data.armatures.new(name); rig = bpy.data.objects.new(name, ad); sc.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    for o in bpy.context.selected_objects:
        o.select_set(False)
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for n in keep:
        m = rests[n]; loc, rot, scl = m.decompose()
        L = arm.data.bones[n].length * scl.y
        eb = ad.edit_bones.new(n)
        eb.head = (0, 0, 0); eb.tail = (0, max(L, 0.01), 0)
        eb.matrix = Matrix.Translation(loc) @ rot.to_matrix().to_4x4()
        eb.use_deform = True
    for n in keep:
        p = parent_map.get(n)
        if p:
            ad.edit_bones[n].parent = ad.edit_bones[p]; ad.edit_bones[n].use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    skinned = []
    for o in list(bpy.data.objects):
        if o.type != 'MESH':
            continue
        mods = [m for m in o.modifiers if m.type == 'ARMATURE' and m.object == arm]
        if not mods:
            continue
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        for m in mods:
            m.object = rig
        skinned.append(o)
    if delete_others:
        doomed = [o for o in bpy.data.objects if o not in skinned and o != rig]
        for o in doomed:
            bpy.data.objects.remove(o, do_unlink=True)
    for o in skinned:                                                        # parent meshes to the rig (keeps world transform)
        mw = o.matrix_world.copy(); o.parent = rig; o.matrix_parent_inverse = rig.matrix_world.inverted(); o.matrix_world = mw
    rig.data.pose_position = 'POSE'
    return rig, skinned


def load_ual():
    """Import both libraries; returns (source armature, {clip name: action}). Meshes of the library are deleted."""
    acts = {}; src = None
    for f in UAL_FILES:
        before = set(bpy.data.objects); before_a = set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=f)
        new = [o for o in bpy.data.objects if o not in before]
        arm = [o for o in new if o.type == 'ARMATURE'][0]
        for a in bpy.data.actions:
            if a not in before_a:
                acts[a.name] = a
        for o in new:
            if o.type == 'MESH':
                bpy.data.objects.remove(o, do_unlink=True)
        if src is None:
            src = arm
        else:
            bpy.data.objects.remove(arm, do_unlink=True)
    src.animation_data_create()
    return src, acts


def _assign(src, action):
    src.animation_data.action = action
    if hasattr(src.animation_data, 'action_slot') and action.slots:
        src.animation_data.action_slot = action.slots[0]


def sample_clip(src, action, bones):
    """-> dict(frames=n, rot={bone:[Matrix3...]}, pelvis=[Vector...]) in world space, one entry per integer frame of the clip."""
    _assign(src, action)
    f0, f1 = int(round(action.frame_range[0])), int(round(action.frame_range[1]))
    out = dict(rot={b: [] for b in bones}, pelvis=[], f0=f0)
    sc = bpy.context.scene
    mw = src.matrix_world
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        for b in bones:
            out['rot'][b].append((mw @ src.pose.bones[b].matrix).to_3x3().normalized())
        out['pelvis'].append((mw @ src.pose.bones['pelvis'].matrix).translation.copy())
    out['frames'] = f1 - f0 + 1
    return out


class Retarget:
    def __init__(self, src, rig, mapping, limb_align=True, hip_src='pelvis', hip_dst=None):
        """mapping: target bone -> source bone (None = keep the rest pose relative to its parent)."""
        self.src, self.rig, self.map = src, rig, mapping
        self.order = [b.name for b in rig.data.bones if True]                # bones come parents-first in creation order? ensure:
        self.order = []
        def walk(b):
            self.order.append(b.name)
            for c in b.children:
                walk(c)
        for b in rig.data.bones:
            if b.parent is None:
                walk(b)
        self.Tr = {n: rig.data.bones[n].matrix_local.to_3x3().normalized() for n in self.order}           # rig at identity -> world
        self.Th = {n: rig.data.bones[n].head_local.copy() for n in self.order}
        self.Sr = {s: (src.matrix_world @ src.data.bones[s].matrix_local).to_3x3().normalized() for s in set(v for v in mapping.values() if v)}
        self.A = {}
        for t, s in mapping.items():
            if not s:
                continue
            if limb_align and any(k in s for k in LIMB_KEYS):
                ty = self.Tr[t].col[1].normalized(); sy = self.Sr[s].col[1].normalized()
                self.A[t] = ty.rotation_difference(sy).to_matrix()
            else:
                self.A[t] = Matrix.Identity(3)
        sp = (src.matrix_world @ src.data.bones[hip_src].matrix_local).translation
        self.src_hip0 = sp.copy()
        self.hip_dst = hip_dst or self.order[0]
        self.scale = self.Th[self.hip_dst].z / max(sp.z, 1e-3)

    def solve(self, S, pelvis, extra=None):
        """S: {source bone: world Matrix3 at this frame}; pelvis: source pelvis world position.
        extra: {target bone: Quaternion} additive local rotations (applied after retarget, e.g. look/aim offsets).
        -> {target bone: (Quaternion local, Vector local location or None)}"""
        W = {}; out = {}
        for n in self.order:
            b = self.rig.data.bones[n]; s = self.map.get(n)
            p = b.parent.name if b.parent else None
            if s:
                Wd = S[s] @ self.Sr[s].inverted() @ self.A[n] @ self.Tr[n]
            else:
                Wd = (W[p] @ self.Tr[p].inverted() @ self.Tr[n]) if p else self.Tr[n]
            base = (W[p] @ self.Tr[p].inverted() @ self.Tr[n]) if p else self.Tr[n]
            q = (base.inverted() @ Wd).to_quaternion()
            if extra and n in extra:
                q = q @ extra[n]
            W[n] = base @ q.to_matrix()
            loc = None
            if n == self.hip_dst:
                d = (pelvis - self.src_hip0) * self.scale
                loc = self.Tr[n].inverted() @ d
            out[n] = (q, loc)
        return out


def lerp_frames(clip, t):
    """Pose of a sampled clip at fractional frame t (clamped)."""
    n = clip['frames']; t = max(0.0, min(n - 1.0, t)); i = int(math.floor(t)); j = min(i + 1, n - 1); a = t - i
    S = {}
    for b, lst in clip['rot'].items():
        qa = lst[i].to_quaternion(); qb = lst[j].to_quaternion()
        S[b] = qa.slerp(qb, a).to_matrix()
    P = clip['pelvis'][i].lerp(clip['pelvis'][j], a)
    return S, P


def blend_poses(A, B, w):
    S = {b: A[0][b].to_quaternion().slerp(B[0][b].to_quaternion(), w).to_matrix() for b in A[0]}
    return S, A[1].lerp(B[1], w)


class Timeline:
    """Per-character list of clip segments on the video timeline (frames, 1-based like the scene)."""
    def __init__(self, clips):
        self.clips = clips; self.segs = []

    def add(self, clip, f0, f1, start=0.0, speed=1.0, loop=False, blend=6, hold_end=True, pingpong=None):
        """pingpong=(a, b): play clip frames a..b back and forth (for clips whose loopable part is a sub-range)."""
        self.segs.append(dict(clip=clip, f0=f0, f1=f1, start=start, speed=speed, loop=loop, blend=blend, hold=hold_end, pp=pingpong))
        self.segs.sort(key=lambda s: s['f0'])
        return self

    def _pose(self, seg, f):
        c = self.clips[seg['clip']]; t = seg['start'] + (f - seg['f0']) * seg['speed']
        if seg.get('pp'):
            a, b = seg['pp']; L = b - a; u = (t - a) % (2 * L)
            t = a + (u if u <= L else 2 * L - u)
        elif seg['loop']:
            t = t % (c['frames'] - 1)
        return lerp_frames(c, t)

    def pose(self, f):
        act = [s for s in self.segs if s['f0'] <= f]
        if not act:
            return self._pose(self.segs[0], self.segs[0]['f0'])
        cur = act[-1]; i = self.segs.index(cur)
        P = self._pose(cur, min(f, cur['f1']) if cur['hold'] else f)
        if i > 0 and cur['blend'] > 1 and f < cur['f0'] + cur['blend']:     # blend in from the previous segment (blend <= 1 = hard cut:
                                                                            # at f0 the old code showed the PREVIOUS clip's pose)
            prev = self.segs[i - 1]; w = (f - cur['f0']) / max(cur['blend'], 1)
            w = w * w * (3 - 2 * w)
            Pp = self._pose(prev, min(f, prev['f1']) if prev['hold'] else f)
            P = blend_poses(Pp, P, w)
        return P


def bake(rig, rt, timeline, f_start, f_end, extra_fn=None, action_name=None, step=1, smooth=1.6, breaks=None):
    """Write the retargeted timeline into one action on the clean rig (direct fcurve writes, fast)."""
    rig.animation_data_create()
    act = bpy.data.actions.new(action_name or (rig.name + '_timeline'))
    rig.animation_data.action = act
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    data = {}
    frames = list(range(f_start, f_end + 1, step))
    for f in frames:
        S, P = timeline.pose(f)
        sol = rt.solve(S, P, extra_fn(f) if extra_fn else None)
        for n, (q, loc) in sol.items():
            d = data.setdefault(n, dict(q=[], l=[]))
            d['q'].append(q)
            if loc is not None:
                d['l'].append(loc)
    # keep quaternion continuity (no flips between neighbouring keys)
    for n, d in data.items():
        for i in range(1, len(d['q'])):
            if d['q'][i].dot(d['q'][i - 1]) < 0:
                d['q'][i] = -d['q'][i]
    # de-jitter: library clips are keyed sparsely and linearly, which reads as shaky hands/heads at 30 fps. Gaussian-smooth every
    # track (sigma in frames), never across hard breaks (teleports at camera cuts)
    if smooth > 0:
        import numpy as np
        br = sorted(set([0] + [frames.index(b) for b in (breaks or []) if b in frames] + [len(frames)]))
        rad = int(3 * smooth / step) + 1; k = np.exp(-0.5 * (np.arange(-rad, rad + 1) * step / smooth) ** 2); k /= k.sum()
        def sm(A):
            out = A.copy()
            for a, b in zip(br[:-1], br[1:]):
                seg = A[a:b]
                if len(seg) < 3: continue
                pad = np.concatenate([np.repeat(seg[:1], rad, 0), seg, np.repeat(seg[-1:], rad, 0)])
                out[a:b] = np.stack([np.convolve(pad[:, c], k, 'valid') for c in range(A.shape[1])], 1)
            return out
        for n, d in data.items():
            Q = sm(np.array([list(q) for q in d['q']])); Q /= np.linalg.norm(Q, axis=1, keepdims=True)
            d['q'] = [Quaternion(q) for q in Q]
            if d['l']:
                d['l'] = [Vector(v) for v in sm(np.array([list(v) for v in d['l']]))]
    for n, d in data.items():
        pb = rig.pose.bones[n]
        for k in range(4):
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.keyframe_insert('rotation_quaternion', index=k, frame=frames[0])
        if d['l']:
            for k in range(3):
                pb.keyframe_insert('location', index=k, frame=frames[0])
    from_fc = {}
    for fc in _fcurves(act):
        from_fc[(fc.data_path, fc.array_index)] = fc
    for n, d in data.items():
        base = f'pose.bones["{n}"].'
        for k in range(4):
            fc = from_fc[(base + 'rotation_quaternion', k)]
            fc.keyframe_points.clear(); fc.keyframe_points.add(len(frames))
            co = []
            for f, q in zip(frames, d['q']):
                co += [f, q[k]]
            fc.keyframe_points.foreach_set('co', co)
            fc.keyframe_points.foreach_set('interpolation', [2] * len(frames))   # LINEAR
            fc.update()
        if d['l']:
            for k in range(3):
                fc = from_fc[(base + 'location', k)]
                fc.keyframe_points.clear(); fc.keyframe_points.add(len(frames))
                co = []
                for f, l in zip(frames, d['l']):
                    co += [f, l[k]]
                fc.keyframe_points.foreach_set('co', co)
                fc.keyframe_points.foreach_set('interpolation', [2] * len(frames))
                fc.update()
    return act


def _fcurves(act):
    if hasattr(act, 'fcurves') and len(act.fcurves):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, 'layers', []):
        for strip in layer.strips:
            for cb in getattr(strip, 'channelbags', []):
                out += list(cb.fcurves)
    return out


# ------------------------------------------------------------------ source-space IK (2026-11-30)
# Additive local "extra" rotations on a target bone do NOT carry split limb segments (ARP *_twist/*_stretch halves are each mapped to
# the same source bone and copy its WORLD rotation independently). IK is therefore applied to the SOURCE pose before the retarget:
# every target segment mapped to the edited source bone follows, and descendants (fingers) are carried by the same world delta.
class EditedTimeline:
    """Wrap a Timeline; edit(f, S, P) may replace source world rotations S[bone] (Matrix3) in place before the retarget."""
    def __init__(self, tl, edit):
        self.tl, self.edit = tl, edit

    def pose(self, f):
        S, P = self.tl.pose(f); S = dict(S); self.edit(f, S, P); return S, P


def src_for_target(rt, t, W_arm):
    """Source world rotation that makes target bone t take armature-space rotation W_arm (Matrix3)."""
    s = rt.map[t]; K = rt.Sr[s].inverted() @ rt.A[t] @ rt.Tr[t]
    return W_arm @ K.inverted()


def two_bone(Sh, W, a, b, pole):
    """Analytic 2-bone IK in world space: root Sh, end target W, segment lengths a, b, pole direction -> elbow/knee point."""
    from mathutils import Vector
    d = W - Sh; L = d.length; u = d / max(L, 1e-6); L = min(max(L, abs(a - b) + 1e-4), (a + b) * 0.9995)
    ca = (a * a + L * L - b * b) / (2 * a * L); sa = math.sqrt(max(0.0, 1 - ca * ca))
    v = pole - u * pole.dot(u)
    v = v.normalized() if v.length > 1e-6 else Vector((0, 0, -1))
    return Sh + (u * ca + v * sa) * a, Sh + u * L


def min_rot(a, b):
    """Matrix3 rotating unit vector a onto b (minimal arc)."""
    return a.rotation_difference(b).to_matrix()
