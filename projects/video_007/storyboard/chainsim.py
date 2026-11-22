"""Bead-chain simulation for video_007 (position-based dynamics, numpy). The chain is N_SEG rigid segments (environment objects
chain_00..chain_19, each built along local +X from its origin). Endpoint 0 is pinned at the anchor eye, endpoint N at the pen's tail
ferrule. Gravity, inextensible links, desk / rack collision with friction. Output: per-frame point lists -> segment keys."""
import math
import numpy as np

SEG_L, N_SEG, R_BEAD = 0.03, 20, 0.0017


class Desk:
    """axis-aligned solid boxes the chain rests on / cannot enter: [(x0, x1, y0, y1, z0, z1), ...]"""
    def __init__(self, boxes, friction=0.85):
        self.boxes = [np.array(b, float) for b in boxes]; self.fr = friction

    def collide(self, p, prev):
        for b in self.boxes:
            x0, x1, y0, y1, z0, z1 = b
            inside = (p[:, 0] > x0 - R_BEAD) & (p[:, 0] < x1 + R_BEAD) & (p[:, 1] > y0 - R_BEAD) & (p[:, 1] < y1 + R_BEAD) & (p[:, 2] < z1 + R_BEAD) & (p[:, 2] > z0)
            for i in np.nonzero(inside)[0]:
                d = [z1 + R_BEAD - p[i, 2], p[i, 0] - (x0 - R_BEAD), (x1 + R_BEAD) - p[i, 0], p[i, 1] - (y0 - R_BEAD), (y1 + R_BEAD) - p[i, 1]]
                k = int(np.argmin(d))
                if k == 0:
                    p[i, 2] = z1 + R_BEAD
                    prev[i, :2] = p[i, :2] - (p[i, :2] - prev[i, :2]) * (1 - self.fr)    # friction on the top
                    prev[i, 2] = max(prev[i, 2], p[i, 2])
                elif k == 1: p[i, 0] = x0 - R_BEAD
                elif k == 2: p[i, 0] = x1 + R_BEAD
                elif k == 3: p[i, 1] = y0 - R_BEAD
                else: p[i, 1] = y1 + R_BEAD


def initial(waypoints, n=N_SEG, L=SEG_L):
    """resample a polyline at equal arc length (n segments of length L, extra length ignored / missing length stretched)."""
    W = np.array(waypoints, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))]
    tot = d[-1]; s = np.linspace(0, tot, n + 1)
    return np.array([[np.interp(v, d, W[:, k]) for k in range(3)] for v in s])


def simulate(A, B_of_t, frames, fps, init, desk, warm=1.5, sub=8, iters=30, damp=0.96):
    """A: anchor point (fixed); B_of_t(t) -> pen-tail point (fixed per sub-step); returns [frames] arrays (N_SEG+1, 3)."""
    g = np.array([0, 0, -9.81]); p = np.array(init, float).copy(); prev = p.copy(); out = []
    A = np.array(A, float)
    def step(t, dt):
        nonlocal p, prev
        v = (p - prev) * damp; prev = p.copy(); p = p + v + g * dt * dt
        B = np.array(B_of_t(t), float)
        for _ in range(iters):
            p[0] = A; p[-1] = B
            for i in range(N_SEG):
                a, b = p[i], p[i + 1]; dd = b - a; L = np.linalg.norm(dd) + 1e-9
                if L <= SEG_L * 1.0005 and L >= SEG_L * 0.2: continue     # slack links may bunch (beads stack) but never stretch
                c = (L - SEG_L) / L
                if L < SEG_L * 0.2: c = (L - SEG_L * 0.2) / L
                wa = 0.0 if i == 0 else 0.5; wb = 0.0 if i + 1 == N_SEG else 0.5
                if wa + wb == 0: continue
                s = c / (wa + wb); p[i] += dd * s * wa; p[i + 1] -= dd * s * wb
            desk.collide(p, prev)
        p[0] = A; p[-1] = B
    nw = int(warm * fps * sub)
    for k in range(nw):
        step(0.0, 1.0 / (fps * sub))
    for f in range(frames):
        for k in range(sub):
            step((f + (k + 1) / sub) / fps, 1.0 / (fps * sub))
        out.append(p.copy())
    return out


def basis(d, up=(0, 0, 1)):
    x = np.asarray(d, float); x = x / (np.linalg.norm(x) + 1e-12); u = np.asarray(up, float)
    if abs(x @ u) > 0.98: u = np.array([0, 1.0, 0])
    y = np.cross(u, x); y /= np.linalg.norm(y); z = np.cross(x, y)
    return np.stack([x, y, z], axis=1)


def eul(R):   # Blender XYZ euler (R = Rz Ry Rx), degrees
    ry = math.asin(max(-1, min(1, -R[2, 0]))); rx = math.atan2(R[2, 1], R[2, 2]); rz = math.atan2(R[1, 0], R[0, 0])
    return [math.degrees(rx), math.degrees(ry), math.degrees(rz)]


def seg_keys(frames_pts, fps, t0=0.0, still_tol=2e-4):
    """object key lists for chain_00..chain_19 from simulated point arrays: one key per frame, or a single key when that segment
    never moves in the shot."""
    out = []
    for i in range(N_SEG):
        ks = []
        for f, P in enumerate(frames_pts):
            a, b = P[i], P[i + 1]
            ks.append(dict(t=round(t0 + f / fps, 4), pos=[round(float(v), 5) for v in a], rot=[round(v, 3) for v in eul(basis(b - a))], scale=1))
        P0 = np.array([k['pos'] for k in ks]); R0 = np.array([k['rot'] for k in ks])
        if np.abs(P0 - P0[0]).max() < still_tol and np.abs(R0 - R0[0]).max() < 0.3: ks = ks[:1]
        out.append(dict(name=f'chain_{i:02d}', keys=ks))
    return out
