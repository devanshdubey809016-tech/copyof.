"""Contact-aware staging helpers for the glTF hybrid pipeline (Blender side, used by a project's animate.py).

Why: in video_003 v1 every hand prop was bone-parented with ONE grip orientation taken from one reference pose; in other clips the
same rigid grip pushed the bokken/katana/knife/oar through the body for seconds at a time, and boat occupants were placed at guessed
anchor points (a character standing inside a thwart, a kneeling one 7 cm under the floor boards). Nothing measured contact.

What this gives
  skin_capsules(rig, meshes)        per-bone capsule radii measured from the rest-pose skin INCLUDING garments/armour
  BodyObstacle / FieldObstacle / GroundObstacle
                                    penetration of sample points (with radii) into a character, a static mesh (distance field) or terrain
  prop_profile(obj, along)          centre-line samples + section radii of a prop (handle end = local origin, blade = +Z)
  solve_prop(...)                   per frame, the smallest rotation of a held prop ABOUT ITS GRIP POINT that keeps it out of every
                                    obstacle, with temporal coherence; returns world rotations (key them bone-relative or world)
  support_offset(...)               lift/lower a character so its lowest skin points rest on a support surface (floor boards, a seat)
  solve_limb(...)                   Nelder-Mead additive rotations on a bone chain so an end effector reaches a world target (hands on
                                    oar handles, hand on a hilt); deterministic, no IK constraint
All distances in metres. Exact verification is done afterwards by quality_control/contact_check.py (triangle overlap)."""
import math
import numpy as np
from mathutils import Vector, Matrix, Quaternion

FINGERS = ('index', 'middle', 'ring', 'pinky', 'thumb')


def _is_finger(name):
    n = name.lower(); return any(k in n for k in FINGERS)


# ------------------------------------------------------------------ bodies
def skin_capsules(rig, meshes, pct=55.0, margin=0.0, min_verts=10, rmax=0.16):
    """{bone: radius}: pct-percentile distance from the bone segment of the rest-pose vertices whose dominant weight is that bone.
    Pass the SKIN (body) mesh: with pct 55 the capsules are the solid core (well inside the skin, no false contacts). Loose garments (wide sleeves, hakama, armour skirts) inflate every
    spine/hip radius to the cap and are handled by SkinObstacle (posed surface proximity) instead."""
    Minv = rig.matrix_world.inverted(); B = rig.data.bones
    acc = {}
    for o in meshes:
        gn = {g.index: g.name for g in o.vertex_groups}
        M = Minv @ o.matrix_world
        for v in o.data.vertices:
            if not len(v.groups): continue
            g = max(v.groups, key=lambda g: g.weight); n = gn.get(g.group)
            if n in B: acc.setdefault(n, []).append(M @ v.co)
    out = {}
    for n, pts in acc.items():
        if len(pts) < min_verts: continue
        P = np.array([list(p) for p in pts]); h = np.array(B[n].head_local); t = np.array(B[n].tail_local); d = t - h
        u = np.clip(((P - h) @ d) / max(d @ d, 1e-9), 0, 1); dist = np.linalg.norm(P - (h + u[:, None] * d), axis=1)
        out[n] = min(float(np.percentile(dist, pct)) + margin, rmax)
    return out


def _seg_dist(P, H, T):
    """P (N,3), segments H/T (C,3) -> distances (N,C)."""
    D = T - H; L2 = np.maximum((D * D).sum(1), 1e-12)
    u = np.clip(np.einsum('ncd,cd->nc', P[:, None, :] - H[None], D) / L2[None], 0, 1)
    Q = H[None] + u[..., None] * D[None]
    return np.linalg.norm(P[:, None, :] - Q, axis=2)


class BodyObstacle:
    """A character as capsules (posed each frame). exclude: bone names (e.g. the gripping hand and its fingers)."""
    def __init__(self, rig, radii, exclude=()):
        self.rig = rig; self.names = [n for n in radii if n not in exclude]
        self.r = np.array([radii[n] for n in self.names])

    def update(self, f=None):
        M = self.rig.matrix_world; P = self.rig.pose.bones
        self.H = np.array([list(M @ P[n].head) for n in self.names]); self.T = np.array([list(M @ P[n].tail) for n in self.names])

    def pen(self, X, rx):
        if not len(self.names): return np.zeros(len(X))
        d = _seg_dist(X, self.H, self.T) - self.r[None] - rx[:, None]
        return np.maximum(0, -d).max(1)


class SkinObstacle:
    """Posed surface of a character (all garments): a point closer than r + pad to any posed vertex counts as penetration.
    Together with the core capsules (inside test) this catches props crossing clothes and armour. Meshes must be visible
    (hide_viewport False) so the depsgraph evaluates them. exclude: bones whose dominant vertices are ignored (the gripping hands)."""
    def __init__(self, meshes, exclude=(), pad=0.02):
        self.meshes = meshes; self.pad = pad; self.keep = {}
        for o in meshes:
            gn = {g.index: g.name for g in o.vertex_groups}
            dom = [gn[max(v.groups, key=lambda g: g.weight).group] if len(v.groups) else '' for v in o.data.vertices]
            self.keep[o.name] = np.array([d not in exclude for d in dom])

    def update(self, f=None):
        import bpy
        from scipy.spatial import cKDTree
        dg = bpy.context.evaluated_depsgraph_get(); P = []
        for o in self.meshes:
            ev = o.evaluated_get(dg); M = np.array(ev.matrix_world)
            if np.linalg.norm(M[:3, :3], axis=0).min() < 0.01: continue
            me = ev.to_mesh(); X = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', X)
            # face centres too: garment panels have 3-5 cm triangles, a prop could slip between vertices
            C = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('center', C)
            ls = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_start', ls)
            lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv); ev.to_mesh_clear()
            X = X.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; C = C.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            k = self.keep[o.name]
            if len(k) == len(X): P += [X[k], C[k[lv[ls]]]]
            else: P += [X, C]
        self.tree = cKDTree(np.concatenate(P)) if P else None

    def pen(self, X, rx):
        if self.tree is None: return np.zeros(len(X))
        d = self.tree.query(X, distance_upper_bound=0.3, workers=-1)[0]
        return np.maximum(0, rx + self.pad - np.minimum(d, 0.3))


class TimedObstacle:
    """Wrap an obstacle so it only counts inside [f0, f1) (e.g. the opponent after a strike has landed)."""
    def __init__(self, obs, f0, f1): self.o, self.f0, self.f1, self.on = obs, f0, f1, False

    def update(self, f=None):
        self.on = f is not None and self.f0 <= f < self.f1
        if self.on: self.o.update(f)

    def pen(self, X, rx):
        return self.o.pen(X, rx) if self.on else np.zeros(len(X))


class MeshField:
    """Unsigned distance field of a static mesh in its OWN local space (built once), sampled trilinearly."""
    def __init__(self, obj, res=0.02, pad=0.25, surf_step=0.008):
        from scipy.spatial import cKDTree
        me = obj.data; V = np.array([list(v.co) for v in me.vertices])
        pts = [V]
        for p in me.polygons:                      # dense surface samples so big faces are represented
            vs = V[list(p.vertices)]; c = vs.mean(0)
            for i in range(len(vs)):
                a, b = vs[i], vs[(i + 1) % len(vs)]
                n = int(max(np.linalg.norm(a - c), np.linalg.norm(b - c), np.linalg.norm(a - b)) / surf_step) + 1
                if n <= 1: continue
                s, t = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n)); m = s + t <= 1
                pts.append(c + s[m, None] * (a - c) + t[m, None] * (b - c))
        S = np.concatenate(pts); tree = cKDTree(S)
        self.lo = V.min(0) - pad; hi = V.max(0) + pad; self.res = res
        self.shape = np.ceil((hi - self.lo) / res).astype(int) + 1
        g = [self.lo[i] + np.arange(self.shape[i]) * res for i in range(3)]
        G = np.stack(np.meshgrid(*g, indexing='ij'), -1).reshape(-1, 3)
        self.D = tree.query(G, workers=-1)[0].reshape(self.shape).astype(np.float32)
        self.obj = obj

    def dist_local(self, X):
        from scipy.ndimage import map_coordinates
        c = ((X - self.lo) / self.res).T
        return map_coordinates(self.D, c, order=1, mode='nearest')


class FieldObstacle:
    """A static mesh obstacle (boat hull, rock) given by its MeshField; matrix_fn(f) -> world matrix of the field's local space."""
    def __init__(self, field, matrix_fn, allow=None):
        self.F = field; self.mfn = matrix_fn; self.allow = allow      # allow(Xlocal) -> bool mask of points where contact is OK

    def update(self, f):
        M = self.mfn(f); self.Minv = np.array(M.inverted())

    def pen(self, X, rx):
        Xl = X @ self.Minv[:3, :3].T + self.Minv[:3, 3]
        p = np.maximum(0, rx - self.F.dist_local(Xl))
        if self.allow is not None: p[self.allow(Xl)] = 0
        return p


class GroundObstacle:
    def __init__(self, height_fn, clearance=0.0):
        self.h = height_fn; self.c = clearance

    def update(self, f=None): pass

    def pen(self, X, rx):
        return np.maximum(0, np.asarray(self.h(X[:, 0], X[:, 1])) + rx + self.c - X[:, 2])


# ------------------------------------------------------------------ props
def prop_profile(obj, along, n=40, skip=0.09, blade_only=False):
    """Centre-line sample points (prop local space, origin = handle end, +Z = tip) and section radii, EXCLUDING the part inside
    the fist (|z - along| < skip; use ~0.15 for a sword so the guard next to the fist does not count as the blade). Low-poly shafts with vertices only at the ends are interpolated."""
    V = np.array([list(v.co) for v in obj.data.vertices]); z = V[:, 2]; L = z.max()
    zs = np.linspace(0.0, L, n); w = L / (n - 1)
    C = np.zeros((n, 2)); R = np.full(n, np.nan)
    for i, zz in enumerate(zs):
        m = np.abs(z - zz) <= w * 0.75
        if m.sum() >= 3:
            C[i] = V[m, :2].mean(0); R[i] = np.max(np.linalg.norm(V[m, :2] - C[i], axis=1))
    ok = ~np.isnan(R)
    R = np.interp(zs, zs[ok], R[ok]); C = np.stack([np.interp(zs, zs[ok], C[ok, k]) for k in (0, 1)], 1)
    keep = np.abs(zs - along) >= skip
    if blade_only: keep &= zs > along            # two-handed weapons: the pommel end lives next to the other hand/wrist by design
    P = np.concatenate([C, zs[:, None]], 1)[keep]
    return P, np.maximum(R[keep], 0.008), L


def _cone_dirs(max_deg, n=700):
    i = np.arange(n) + 0.5; phi = np.arccos(1 - 2 * i / n); th = math.pi * (1 + 5 ** 0.5) * i
    D = np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)
    return D[D[:, 2] >= math.cos(math.radians(max_deg))]


def _min_rot(c):
    """3x3 rotation taking +Z to unit vector c (minimal arc)."""
    return np.array(Vector((0, 0, 1)).rotation_difference(Vector(c)).to_matrix())


def solve_prop(frames, set_frame, grip_fn, R0_fn, profile, along, obstacles, max_dev=110.0, w_pen=2500.0, w_dev=1.0, w_t=25.0,
               smooth=1.5, breaks=(), log=None, dev_weight=None):
    """For each frame f: grip point G (world, grip_fn(f)), preferred world rotation R0 (3x3 numpy, R0_fn(f)) of the prop.
    Search rotations R = R0 @ Rot(+Z -> c) about the grip that minimise  w_pen*penetration + w_dev*dev^2 + w_t*change^2.
    dev_weight(f) -> multiplier of w_dev (e.g. 40 inside a choreographed strike: keep the authored grip unless it penetrates).
    Returns {f: (R world 3x3 numpy, G world numpy, residual penetration m)}."""
    P, rad, _ = profile; Pg = P - np.array([0, 0, along])
    C = _cone_dirs(max_dev); Rots = np.stack([_min_rot(c) for c in C]); dev = np.arccos(np.clip(C[:, 2], -1, 1))
    loc = _cone_dirs(7.0, 4000)
    out = {}; cprev = np.array([0, 0, 1.0]); chosen = []
    for f in frames:
        set_frame(f)
        for o in obstacles: o.update(f)
        G = np.asarray(grip_fn(f)); R0 = np.asarray(R0_fn(f)); wd = w_dev * (dev_weight(f) if dev_weight else 1.0)
        def cost(Rs, cs):
            X = np.einsum('ij,kjl,pl->kpi', R0, Rs, Pg) + G                         # (K, NP, 3)
            K, NP, _ = X.shape; Xf = X.reshape(-1, 3); rr = np.tile(rad, K)
            pen = np.zeros(len(Xf))
            for o in obstacles: pen = np.maximum(pen, o.pen(Xf, rr))
            pen = pen.reshape(K, NP).sum(1)
            dv = np.arccos(np.clip(cs[:, 2], -1, 1)); ch = np.arccos(np.clip(cs @ cprev, -1, 1))
            return w_pen * pen + wd * dv ** 2 + w_t * ch ** 2, pen
        c0, p0 = cost(Rots, C); k = int(np.argmin(c0)); cb = C[k]
        Rb = _min_rot(cb); L = np.einsum('ij,kj->ki', Rb, loc); L = L[(L @ np.array([0, 0, 1])) >= math.cos(math.radians(max_dev))]
        if len(L):
            c1, p1 = cost(np.stack([_min_rot(c) for c in L[::8]]), L[::8]); k1 = int(np.argmin(c1))
            if c1[k1] < c0[k]: cb = L[::8][k1]
        cprev = cb; chosen.append((f, cb, G, R0))
    # temporal smoothing of the local offset direction (never across breaks)
    fr = [c[0] for c in chosen]; Cd = np.array([c[1] for c in chosen])
    if smooth > 0 and len(Cd) > 3:
        br = sorted(set([0, len(fr)] + [i for i, f in enumerate(fr) if f in set(breaks)]))
        rad_k = int(3 * smooth) + 1; ker = np.exp(-0.5 * (np.arange(-rad_k, rad_k + 1) / smooth) ** 2); ker /= ker.sum()
        for a, b in zip(br[:-1], br[1:]):
            seg = Cd[a:b]
            if len(seg) < 3: continue
            pad = np.concatenate([np.repeat(seg[:1], rad_k, 0), seg, np.repeat(seg[-1:], rad_k, 0)])
            Cd[a:b] = np.stack([np.convolve(pad[:, i], ker, 'valid') for i in range(3)], 1)
        Cd /= np.linalg.norm(Cd, axis=1, keepdims=True)
    # residual repair: smoothing (or a too-strong temporal term) can leave single frames touching; re-search those frames alone
    repaired = 0
    for idx, ((f, _, G, R0), c) in enumerate(zip(chosen, Cd)):
        set_frame(f)
        for o in obstacles: o.update(f)
        def pen_of(cs):
            Rs = np.stack([_min_rot(x) for x in cs]); X = np.einsum('ij,kjl,pl->kpi', R0, Rs, Pg) + G
            K, NP, _ = X.shape; Xf = X.reshape(-1, 3); rr = np.tile(rad, K); p = np.zeros(len(Xf))
            for o in obstacles: p = np.maximum(p, o.pen(Xf, rr))
            return p.reshape(K, NP).max(1)
        if pen_of(np.array([c]))[0] > 0.003:
            cand = np.concatenate([[c], C]); p = pen_of(cand)
            ang = np.arccos(np.clip(cand @ c, -1, 1)); score = p * 1000 + ang
            Cd[idx] = cand[int(np.argmin(score))]; repaired += 1
    for (f, _, G, R0), c in zip(chosen, Cd):
        R = R0 @ _min_rot(c)
        out[f] = (R, G, 0.0)
    if log and repaired: log(f'solve_prop: residual repair on {repaired} frames')
    if log:
        devs = np.degrees(np.arccos(np.clip(Cd[:, 2], -1, 1)))
        log(f'solve_prop: {len(fr)} frames, deviation from preferred grip mean {devs.mean():.1f} deg, max {devs.max():.1f} deg')
    return out


def residual_pen(sol, set_frame, profile, along, obstacles):
    """Max penetration (m) per frame of a solved prop (after smoothing)."""
    P, rad, _ = profile; Pg = P - np.array([0, 0, along]); res = {}
    for f, (R, G, _) in sol.items():
        set_frame(f)
        for o in obstacles: o.update(f)
        X = Pg @ R.T + G; pen = np.zeros(len(X))
        for o in obstacles: pen = np.maximum(pen, o.pen(X, rad))
        res[f] = float(pen.max())
    return res


# ------------------------------------------------------------------ support + limbs
def support_offset(points_world, support_fn, gap=0.004):
    """Vertical offset to add so the lowest of the given points rests `gap` above the support surface support_fn(x, y) -> z."""
    X = np.asarray(points_world); s = np.asarray(support_fn(X[:, 0], X[:, 1]))
    return float(gap - (X[:, 2] - s).min())


def solve_limb(rig, dofs, effector_fn, target, x0=None, extra_cost=None, reg=0.02, iters=300, starts=None):
    """dofs: [(bone, axes 'XYZ'-subset)] additive local Euler rotations on top of the CURRENT pose (rig action must be detached by
    the caller or the pose otherwise frozen). effector_fn() -> world Vector of the end effector. Returns (x, error m)."""
    from scipy.optimize import minimize
    from mathutils import Euler
    pb = [rig.pose.bones[b] for b, _ in dofs]; q0 = [p.rotation_quaternion.copy() for p in pb]
    idx = []
    for b, ax in dofs:
        idx.append([('XYZ'.index(a)) for a in ax])
    n = sum(len(i) for i in idx)
    import bpy
    def apply(x):
        k = 0
        for p, q, ii in zip(pb, q0, idx):
            e = [0.0, 0.0, 0.0]
            for j in ii: e[j] = x[k]; k += 1
            p.rotation_quaternion = q @ Euler(e, 'XYZ').to_quaternion()
        bpy.context.view_layer.update()
    def obj(x):
        apply(x); c = (effector_fn() - Vector(target)).length + reg * float(np.sum(np.square(x)))
        if extra_cost: c += extra_cost()
        return c
    best = None
    for s in (starts or [x0 if x0 is not None else np.zeros(n)]):
        r = minimize(obj, np.array(s, float), method='Nelder-Mead', options=dict(maxiter=iters, xatol=1e-3, fatol=1e-5))
        if best is None or r.fun < best.fun: best = r
    apply(best.x); err = (effector_fn() - Vector(target)).length
    for p, q in zip(pb, q0): p.rotation_quaternion = q
    bpy.context.view_layer.update()
    return best.x, err
