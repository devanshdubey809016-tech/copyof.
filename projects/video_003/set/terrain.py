"""Ganryujima islet height field (Blender Z-up metres, water level z=0). Shared by the set builder and the water heightmap."""
import numpy as np

X0, X1, Y0, Y1 = -96.0, 96.0, -46.0, 104.0      # terrain extent
CX, CY, RX, RY = 0.0, 46.0, 78.0, 52.0          # island ellipse


def _noise(x, y, seed=0):
    """Cheap smooth value noise (sum of rotated sines) - deterministic, tile-free at this scale."""
    r = np.zeros_like(x)
    rng = np.random.default_rng(seed)
    for k in range(7):
        a = rng.uniform(0, np.pi); f = 0.035 * (1.9 ** k); ph = rng.uniform(0, 6.3, 2)
        u = x * np.cos(a) + y * np.sin(a)
        v = -x * np.sin(a) + y * np.cos(a)
        r += (np.sin(u * f + ph[0]) * np.sin(v * f * 1.3 + ph[1])) / (1.8 ** k)
    return r


def inland(x, y):
    """Approximate metres inland from the shoreline (negative = under water)."""
    e = np.sqrt(((x - CX) / RX) ** 2 + ((y - CY) / RY) ** 2)
    d = (1.0 - e) * 56.0
    d += 2.2 * np.sin(x * 0.085 + 0.4) + 1.0 * np.sin(x * 0.21 + 1.3) + 0.8 * _noise(x, y, 3)
    return d


def _ss(a, b, t):
    t = np.clip((t - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def height(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    d = inland(x, y)
    h = np.where(d < 0, -4.6 * (1 - np.exp(d / 28.0)) + 0.055 * d * np.exp(d / 10.0), 0.055 * d)   # shelf under water
    h = np.where(d > 0, np.minimum(h, 0.055 * 14 + 0.02 * (d - 14)), h)
    dune = 1.7 * _ss(13, 30, d) + 0.9 * _ss(28, 46, d)
    h = h + dune
    h += 0.05 * _noise(x * 3.1, y * 3.1, 7) * _ss(-6, 4, d)            # beach ripples
    h += 0.45 * _noise(x * 1.3, y * 1.3, 11) * _ss(12, 30, d)          # dune lumps
    h += 0.10 * np.sin(d * 1.6) * _ss(2, 8, d) * (1 - _ss(10, 16, d))  # wrack line berm
    return h


def shore_y(x):
    """y of the waterline at a given x (searching from the sea)."""
    ys = np.linspace(Y0, CY, 4000)
    hs = height(np.full_like(ys, x), ys)
    i = np.argmax(hs > 0)
    return float(ys[i])
