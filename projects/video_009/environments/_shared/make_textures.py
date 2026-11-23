"""video_009 textures (PIL + numpy, deterministic): star insignia, tail serial, prop disc, chalkboard diagram (+ circles overlay),
planning map, hangar concrete floor, corrugated wall streaks. Run once: python3 make_textures.py"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(HERE, 'tex'); os.makedirs(T, exist_ok=True)
CAVEAT = os.path.join(HERE, 'fonts', 'Caveat.ttf')
BLUE = (22, 36, 84); WHITE = (238, 236, 228)


def star_pts(cx, cy, R, r, rot=-90):
    return [(cx + (R if i % 2 == 0 else r) * math.cos(math.radians(rot + 36 * i)), cy + (R if i % 2 == 0 else r) * math.sin(math.radians(rot + 36 * i))) for i in range(10)]


def insignia():
    """1943 'star and bar': blue disc, white star, white bars, blue outline. 1024 x 512, transparent around."""
    S = 4; W, H = 1024 * S, 512 * S; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy, R = W / 2, H / 2, 200 * S; o = 18 * S
    bw, bh = 430 * S, 100 * S
    d.rectangle((cx - bw - o, cy - bh / 2 - o, cx + bw + o, cy + bh / 2 + o), fill=BLUE)
    d.ellipse((cx - R - o, cy - R - o, cx + R + o, cy + R + o), fill=BLUE)
    d.rectangle((cx - bw, cy - bh / 2, cx + bw, cy + bh / 2), fill=WHITE)
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=BLUE)
    d.polygon(star_pts(cx, cy, R * 0.98, R * 0.38), fill=WHITE)
    im.resize((1024, 512), Image.LANCZOS).save(os.path.join(T, 'insignia.png'))


def serial():
    im = Image.new('RGBA', (1024, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf', 190)
    d.text((512, 128), '238471', font=f, fill=(226, 190, 60, 255), anchor='mm')
    im.save(os.path.join(T, 'serial.png'))


def prop_disc():
    """spinning 3-blade prop seen as a blur: faint dark disc, darker hub band, yellow tip ring."""
    n = 512; y, x = np.mgrid[0:n, 0:n]; r = np.hypot(x - n / 2 + 0.5, y - n / 2 + 0.5) / (n / 2); a = np.arctan2(y - n / 2, x - n / 2)
    alpha = np.clip(0.16 + 0.05 * np.cos(3 * a) * (r > 0.2), 0, 1) * (r < 0.97)
    alpha = alpha * (0.75 + 0.25 * (1 - r))
    tip = (r > 0.9) & (r < 0.97); alpha[tip] = 0.24
    rgb = np.zeros((n, n, 3)); rgb[...] = (0.05, 0.05, 0.05); rgb[tip] = (0.85, 0.7, 0.15)
    img = np.dstack([rgb * 255, alpha * 255]).astype(np.uint8)
    Image.fromarray(img, 'RGBA').filter(ImageFilter.GaussianBlur(1.2)).save(os.path.join(T, 'prop_disc.png'))


def chalk_line(d, pts, w, col, rng, closed=False):
    P = pts + ([pts[0]] if closed else [])
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        L = math.hypot(x1 - x0, y1 - y0); k = max(2, int(L / 6))
        for i in range(k):
            t0, t1 = i / k, (i + 1) / k
            j = lambda: rng.uniform(-1.2, 1.2)
            if rng.random() < 0.92:
                d.line((x0 + (x1 - x0) * t0 + j(), y0 + (y1 - y0) * t0 + j(), x0 + (x1 - x0) * t1 + j(), y0 + (y1 - y0) * t1 + j()), fill=col, width=w)


# bomber top-view diagram (nose up) in board pixels; shared by the board + the circles overlay + make_shots (dot positions)
BW, BH = 1600, 1000
CX, CY = 800, 560
def plan_shape():
    s = 30.0   # px per metre (span 31.6 m -> 950 px)
    def P(x, y): return (CX + y * s, CY - x * s)     # bomber x (forward) -> up, y (port) -> right of board centre? port on the left as seen from above
    fus = [(12.0, 0.0), (11.0, 0.8), (8.5, 1.1), (3.0, 1.2), (-2.5, 1.05), (-7.0, 0.7), (-10.6, 0.3), (-10.6, -0.3), (-7.0, -0.7), (-2.5, -1.05), (3.0, -1.2), (8.5, -1.1), (11.0, -0.8)]
    wing = [(2.6, 1.1), (0.0, 9.0), (-0.4, 15.4), (-1.0, 15.8), (-2.4, 15.2), (-3.0, 9.0), (-3.2, 1.1)]
    stab = [(-7.4, 0.5), (-8.4, 6.4), (-9.3, 6.7), (-10.2, 6.0), (-10.2, 0.5)]
    def mirror(poly): return [(x, -y) for x, y in poly]
    return s, P, fus, wing, mirror(wing), stab, mirror(stab)


def chalkboard():
    rng = random.Random(4)
    im = Image.new('RGBA', (BW, BH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    s, P, fus, wL, wR, sL, sR = plan_shape(); ch = (236, 236, 226, 235)
    for poly in (fus, wL, wR, sL, sR):
        chalk_line(d, [P(x, y) for x, y in poly], 5, ch, rng, closed=True)
    for y in (4.0, 8.3, -4.0, -8.3):     # engine nacelles
        x0 = 2.6 - 0.24 * abs(y) + 2.0
        chalk_line(d, [P(x0, y - 0.7), P(x0, y + 0.7), P(x0 - 3.2, y + 0.55), P(x0 - 3.2, y - 0.55)], 4, ch, rng, closed=True)
    f = ImageFont.truetype(CAVEAT, 88); f2 = ImageFont.truetype(CAVEAT, 62)
    d.text((70, 40), 'RETURNING AIRCRAFT', font=f, fill=ch)
    d.text((70, 140), 'hits per sq. ft.', font=f2, fill=(236, 236, 226, 200))
    # red hit dots: wings (outer panels), tail, rear fuselage; none on the engines / cockpit
    red = (205, 45, 38, 255); dots = []
    R = random.Random(9)
    def scatter(n, xr, yr, avoid=()):
        k = 0
        while k < n:
            x, y = R.uniform(*xr), R.uniform(*yr)
            if any(abs(y - ay) < 1.3 for ay in avoid): continue
            dots.append((x, y)); k += 1
    for sg in (1, -1):
        ys = (sg * 1.6, sg * 15.0)
        scatter(22, (-2.8, 0.2), tuple(sorted(ys)), avoid=(4.0 * sg, 8.3 * sg))
        scatter(8, (-10.0, -7.8), tuple(sorted((sg * 0.8, sg * 6.0))))
    scatter(12, (-9.5, -3.0), (-0.8, 0.8))
    scatter(3, (0.5, 2.0), (-0.6, 0.6))
    for x, y in dots:
        px, py = P(x, y); r = R.uniform(6, 9)
        d.ellipse((px - r, py - r, px + r, py + r), fill=red)
    im.save(os.path.join(T, 'chalk_diagram.png'))
    # overlay: chalk circles around the 4 engines + "?" and "NO HITS"
    im2 = Image.new('RGBA', (BW, BH), (0, 0, 0, 0)); d2 = ImageDraw.Draw(im2); rng = random.Random(12); yel = (245, 222, 120, 245)
    for y in (4.0, 8.3, -4.0, -8.3):
        x0 = 2.6 - 0.24 * abs(y) + 0.5; cx, cy = P(x0, y)
        pts = [(cx + 62 * math.cos(a) + rng.uniform(-3, 3), cy + 78 * math.sin(a) + rng.uniform(-3, 3)) for a in np.linspace(0, 2 * math.pi * 1.06, 40)]
        chalk_line(d2, pts, 6, yel, rng)
    d2.text((1130, 60), 'NO HITS ?', font=ImageFont.truetype(CAVEAT, 96), fill=yel)
    im2.save(os.path.join(T, 'chalk_circles.png'))


def planning_map():
    n = 1024; rng = np.random.default_rng(3)
    y, x = np.mgrid[0:n, 0:n] / n
    land = (np.sin(x * 9 + np.sin(y * 7) * 1.4) * 0.12 + np.sin(y * 13 + x * 3) * 0.06 + (x - 0.62) * 1.5 + rng.normal(0, 0.004, (n, n))) > 0
    land2 = ((x - 0.18) ** 2 / 0.02 + (y - 0.28) ** 2 / 0.05) < 1
    L = land | land2
    rgb = np.where(L[..., None], np.array([0.82, 0.78, 0.62]), np.array([0.62, 0.74, 0.80])) * 255
    im = Image.fromarray(rgb.astype(np.uint8)); d = ImageDraw.Draw(im)
    for k in range(0, n, 64):
        d.line((k, 0, k, n), fill=(120, 130, 140), width=1); d.line((0, k, n, k), fill=(120, 130, 140), width=1)
    d.line((860, 700, 520, 520, 220, 330), fill=(180, 40, 30), width=5, joint='curve')
    for px, py in ((220, 330), (520, 520), (860, 700)):
        d.ellipse((px - 10, py - 10, px + 10, py + 10), outline=(180, 40, 30), width=4)
    im.filter(ImageFilter.GaussianBlur(0.6)).save(os.path.join(T, 'map.png'))


def concrete():
    """4 m x 4 m concrete slab: low-frequency mottling, fine grain, oil stains, tyre smudges (albedo only, tiles every 4 m)."""
    n = 1024; rng = np.random.default_rng(5)
    def noise(sc, amp):
        g = rng.normal(0, 1, (n // sc + 2, n // sc + 2)); im = Image.fromarray(((g - g.min()) / (np.ptp(g)) * 255).astype(np.uint8)).resize((n + 2 * sc, n + 2 * sc), Image.BICUBIC)
        a = np.asarray(im, float)[sc:sc + n, sc:sc + n] / 255 - 0.5; return a * amp
    v = 0.56 + noise(128, 0.10) + noise(32, 0.06) + noise(4, 0.05) + rng.normal(0, 0.02, (n, n))
    y, x = np.mgrid[0:n, 0:n]
    for k in range(7):     # oil stains (wrap around)
        cx, cy, r = rng.uniform(0, n), rng.uniform(0, n), rng.uniform(25, 110)
        dx = np.minimum(abs(x - cx), n - abs(x - cx)); dy = np.minimum(abs(y - cy), n - abs(y - cy))
        m = np.clip(1 - np.hypot(dx * rng.uniform(0.7, 1.3), dy) / r, 0, 1) ** 0.7; v -= m * rng.uniform(0.12, 0.3)
    v = np.clip(v, 0.05, 0.9)
    rgb = np.dstack([v * 1.0, v * 0.98, v * 0.93])
    Image.fromarray((rgb * 255).astype(np.uint8)).save(os.path.join(T, 'concrete.png'))


if __name__ == '__main__':
    insignia(); serial(); prop_disc(); chalkboard(); planning_map(); concrete(); print('textures ->', T)
