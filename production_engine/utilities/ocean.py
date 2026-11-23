"""Python twin of production_engine/threejs/ocean.js: the same Gerstner wave sets, sampled on the CPU so that ships (DYNAMIC
objects) ride the waves the shader draws. Use from a project's make_shots.py:

    sys.path.insert(0, REPO + '/production_engine/utilities'); import ocean as O
    W = O.preset('storm', scale=1.0, seed_dir=200)            # list of [dir_deg, length_m, amp_m, steep, phase]
    keys = O.ride_keys(W, t0, t1, fps, pos=(x, y), heading=90, length=140, beam=20, level=0.0, draft_z=0.0,
                       response=1.0, damping=0.5, time_offset=0.0)   # -> object keys [{t, pos, rot}] (rot = ZYX degrees, Blender)

Heights are sampled at the undisplaced point (the Gerstner horizontal shift is ignored), which is accurate to a few % for the steepness
used here. Hull response = average of the surface over the hull footprint (bow/stern/port/starboard + centre), then low-pass filtered
(`damping` seconds) and scaled (`response`: >1 = a light, high-floating hull that is thrown around; <1 = a heavy, low hull).
"""
import math

G = 9.81

PRESETS = {
    # dir offsets (deg) relative to the main wave direction, length (m), amplitude (m), steepness, phase
    'storm': [(0, 95, 3.4, 0.85, 0.0), (25, 61, 2.1, 0.85, 1.3), (-20, 38, 1.1, 0.85, 2.1), (50, 23, 0.55, 0.8, 0.4),
              (-45, 13, 0.28, 0.8, 3.0), (80, 7.5, 0.12, 0.7, 1.7), (-70, 4.3, 0.06, 0.6, 0.9)],
    'swell': [(0, 120, 1.6, 0.35, 0.0), (20, 70, 0.8, 0.4, 1.1), (-25, 35, 0.35, 0.5, 2.4), (60, 14, 0.12, 0.5, 0.6), (-60, 6, 0.04, 0.5, 2.0)],
    'calm': [(0, 60, 0.35, 0.3, 0.0), (30, 25, 0.15, 0.35, 1.2), (-40, 11, 0.06, 0.4, 2.2), (70, 5, 0.025, 0.4, 0.5)],
    'chop': [(0, 6, 0.10, 0.6, 0.0), (35, 3.8, 0.06, 0.6, 1.0), (-50, 2.4, 0.035, 0.6, 2.0), (80, 1.5, 0.02, 0.6, 0.3)],     # small water bodies (holds, tanks)
    'macro': [(0, 3.2, 0.16, 0.55, 0.0), (30, 1.9, 0.08, 0.6, 1.3), (-35, 1.1, 0.04, 0.6, 2.2), (70, 0.6, 0.015, 0.6, 0.7)],  # close-ups of floating objects
}


def preset(name, scale=1.0, seed_dir=0.0, length_scale=1.0):
    """Wave list for the shot file. scale multiplies amplitudes; length_scale multiplies wavelengths (and amplitudes, keeping steepness)."""
    return [[round(seed_dir + d, 3), round(L * length_scale, 4), round(a * scale * length_scale, 4), s, p] for d, L, a, s, p in PRESETS[name]]


def _prep(W):
    n = len(W); out = []
    for d, L, a, s, p in W:
        k = 2 * math.pi / L; w = math.sqrt(G * k); r = math.radians(d)
        out.append((math.cos(r), math.sin(r), k, w, a, min(1.0, s) / (k * max(a, 1e-4) * n), p))
    return out


def height(W, x, y, t, P=None, exact=True):
    """surface height at (x, y). exact: invert the Gerstner horizontal shift (fixed point), so steep short waves under small
    floating props are sampled where the shader actually draws the surface (video_006: a bottle hovered over a trough)."""
    P = P or _prep(W); x0, y0 = x, y
    for _ in range(4 if exact else 0):
        sx = sy = 0.0
        for dx, dy, k, w, a, q, p in P:
            c = math.cos(k * (dx * x0 + dy * y0) - w * t + p); sx += q * a * dx * c; sy += q * a * dy * c
        x0, y0 = x - sx, y - sy
    z = 0.0
    for dx, dy, k, w, a, q, p in P:
        z += a * math.sin(k * (dx * x0 + dy * y0) - w * t + p)
    return z


def ride_keys(W, t0, t1, fps, pos, heading, length, beam, level=0.0, draft_z=0.0, response=1.0, damping=0.5, time_offset=0.0,
              step=1, extra_roll=None, drift=(0.0, 0.0), base_rot=(0.0, 0.0)):
    """Keys (shot-local time) for a hull floating at pos (Blender xy) with its bow along `heading` (deg). draft_z = how far the object's
    origin sits above the mean waterline (origin at the waterline -> 0). extra_roll(t) -> deg adds a scripted roll (capsizing).
    drift = (vx, vy) m/s. base_rot = (roll, pitch) offsets in degrees."""
    P = _prep(W); h = math.radians(heading); bx, by = math.cos(h), math.sin(h); px, py = -by, bx
    pts = [(0, 0, 1.0), (0.42, 0, 0.7), (-0.42, 0, 0.7), (0, 0.45, 0.7), (0, -0.45, 0.7), (0.25, 0.3, 0.4), (-0.25, -0.3, 0.4), (0.25, -0.3, 0.4), (-0.25, 0.3, 0.4)]
    keys = []; state = None; n = int(round((t1 - t0) * fps)); pre = int(round(max(damping, 0.01) * 4 * fps))
    for i in range(-pre, n + 1):
        t = t0 + i / fps; tt = t + time_offset; x = pos[0] + drift[0] * t; y = pos[1] + drift[1] * t
        def hz(u, v): return height(W, x + bx * u * length + px * v * beam, y + by * u * length + py * v * beam, tt, P)
        hc = sum(wt * hz(u, v) for u, v, wt in pts) / sum(wt for _, _, wt in pts)
        hb, hs = hz(0.42, 0), hz(-0.42, 0); hp, hst = hz(0, 0.45), hz(0, -0.45)
        pitch = -math.degrees(math.atan2(hb - hs, 0.84 * length))          # bow up = negative rotation about +beam (right-hand, y=port)
        roll = math.degrees(math.atan2(hp - hst, 0.9 * beam))                # port side up = positive roll about +bow
        cur = (hc, pitch, roll)
        if state is None: state = cur
        a = 1 - math.exp(-1.0 / (fps * max(damping, 1e-3)))
        state = tuple(s + a * (c - s) for s, c in zip(state, cur))
        if i < 0 or i % step and i != n: continue
        heave, pt, rl = state
        rl = rl * response + base_rot[0] + (extra_roll(t) if extra_roll else 0.0); pt = pt * response + base_rot[1]
        # rotation: yaw (heading) then pitch then roll in the ship frame -> Blender Euler ZYX = (roll about X', pitch about Y', yaw about Z)
        keys.append({'t': round(t - t0, 4), 'pos': [round(x, 4), round(y, 4), round(level + draft_z + heave * min(1.0, response), 4)],
                     'rot': [round(rl, 3), round(pt, 3), round(heading, 3)]})
    return keys
