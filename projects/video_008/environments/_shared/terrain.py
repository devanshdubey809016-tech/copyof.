"""video_008 terrain height functions (Blender metres). Shared by build_env.py (mesh) and storyboard/make_shots.py (ground_grid for feet)."""
import math


def _n(x, y, s=1.0):
    return (math.sin(x * 0.31 * s + 1.3) * math.cos(y * 0.27 * s + 0.4) + 0.5 * math.sin(x * 0.73 * s + y * 0.41 * s + 2.1) + 0.25 * math.sin(x * 1.9 * s - y * 1.3 * s))


def _ss(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a))); return u * u * (3 - 2 * u)


def river_h(x, y):
    """river along X; our (landing) shore line ~ y = 0; land rises gently to +Y; camp terrace around y 12..24."""
    if y < 0:
        h = max(-1.6, 0.16 * y)
    else:
        h = 0.045 * y + 0.22 * _ss(0, 5, y)
    h += 0.06 * _n(x, y) * _ss(-2, 3, y)
    # flatten the camp terrace and the wreck beach a little
    flat = _ss(10, 13, y) * (1 - _ss(25, 28, y)) * _ss(-14, -11, x) * (1 - _ss(18, 21, x))
    return h * (1 - 0.6 * flat) + 0.6 * flat * (0.045 * 18 + 0.22)


def plain_h(x, y):
    """open plain; the ridge (our side) at y < -10 rises to ~4 m at y = -30; the enemy camp lies flat around y 40..110."""
    ridge = 4.2 * _ss(-8, -30, y)
    return ridge + 0.12 * _n(x, y, 0.7) + 0.35 * _n(x * 0.2, y * 0.2)
