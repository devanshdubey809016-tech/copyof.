"""Shared, deterministic scene definition for the Blender vs Three.js benchmark.
Writes: scene.json (objects, materials, lights, camera per frame, animated matrices, particle seeds)
        geom.bin (float32/uint32 mesh buffers), textures/*.png
Coordinate system: Z-up, metres. Both engines build from these exact buffers."""
import json, math, os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(OUT, 'textures'); os.makedirs(TEX, exist_ok=True)
rng = np.random.RandomState(1234)
FR = 120

# ------------------------------------------------------------------ mesh builders (pos, nrm, uv, idx)
def box(sx, sy, sz, uvs=1.0):
    P, N, U, I = [], [], [], []
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    faces = [((1, 0, 0), (0, 1, 0), (0, 0, 1), hx, sy, sz), ((-1, 0, 0), (0, -1, 0), (0, 0, 1), hx, sy, sz),
             ((0, 1, 0), (-1, 0, 0), (0, 0, 1), hy, sx, sz), ((0, -1, 0), (1, 0, 0), (0, 0, 1), hy, sx, sz),
             ((0, 0, 1), (1, 0, 0), (0, 1, 0), hz, sx, sy), ((0, 0, -1), (1, 0, 0), (0, -1, 0), hz, sx, sy)]
    for n, u, v, d, du, dv in faces:
        n, u, v = np.array(n, float), np.array(u, float), np.array(v, float)
        c = n * d; b = len(P)
        for a, bb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            P.append(c + u * a * du / 2 + v * bb * dv / 2); N.append(n)
            U.append(((a + 1) / 2 * du * uvs, (bb + 1) / 2 * dv * uvs))
        I += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    return np.array(P), np.array(N), np.array(U), np.array(I)

def lathe(prof, seg=48, uvs=1.0, cap=True):
    """prof: list of (r, z) from bottom to top. Smooth normals via profile tangent."""
    prof = np.array(prof, float); n = len(prof)
    P, N, U, I = [], [], [], []
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg; ca, sa = math.cos(a), math.sin(a)
        for j in range(n):
            r, z = prof[j]
            t = prof[min(n - 1, j + 1)] - prof[max(0, j - 1)]
            nr, nz = t[1], -t[0]; ln = math.hypot(nr, nz) or 1
            P.append((r * ca, r * sa, z)); N.append((nr / ln * ca, nr / ln * sa, nz / ln)); U.append((i / seg * 2 * math.pi * max(prof[:, 0].max(), 0.01) * uvs, L[j] * uvs))
    for i in range(seg):
        for j in range(n - 1):
            a, b = i * n + j, (i + 1) * n + j
            I += [(a, b, b + 1), (a, b + 1, a + 1)]
    P, N, U, I = np.array(P), np.array(N), np.array(U), np.array(I)
    if cap:
        for j, sgn in ((0, -1), (n - 1, 1)):
            r, z = prof[j]
            if r < 1e-6: continue
            b = len(P); c = [(0, 0, z)]; cn = [(0, 0, sgn)]; cu = [(0.5, 0.5)]
            for i in range(seg + 1):
                a = 2 * math.pi * i / seg
                c.append((r * math.cos(a), r * math.sin(a), z)); cn.append((0, 0, sgn)); cu.append((0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)))
            tri = [(b, b + 1 + i, b + 2 + i) if sgn > 0 else (b, b + 2 + i, b + 1 + i) for i in range(seg)]
            P = np.vstack([P, c]); N = np.vstack([N, cn]); U = np.vstack([U, cu]); I = np.vstack([I, tri])
    return P, N, U, I

def cyl(r, h, seg=32, r2=None):
    r2 = r if r2 is None else r2
    return lathe([(r, -h / 2), (r2, h / 2)], seg)

def sphere(r, seg=32, rings=16, sx=1, sy=1, sz=1):
    prof = [(r * math.sin(math.pi * k / rings), -r * math.cos(math.pi * k / rings)) for k in range(rings + 1)]
    P, N, U, I = lathe(prof, seg, cap=False)
    P = P * [sx, sy, sz]; N = N / [sx, sy, sz]; N /= np.linalg.norm(N, axis=1, keepdims=True)
    return P, N, U, I

def capsule(r, length, seg=16, rings=6):
    prof = [(r * math.sin(math.pi / 2 * k / rings), -r * math.cos(math.pi / 2 * k / rings)) for k in range(rings + 1)]
    prof += [(r * math.cos(math.pi / 2 * k / rings), length + r * math.sin(math.pi / 2 * k / rings)) for k in range(rings + 1)]
    return lathe(prof, seg, cap=False)

def torus(R, r, seg=48, mseg=12):
    P, N, U, I = [], [], [], []
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg
        for j in range(mseg + 1):
            b = 2 * math.pi * j / mseg
            n = (math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))
            P.append(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))); N.append(n); U.append((i / seg, j / mseg))
    for i in range(seg):
        for j in range(mseg):
            a, b = i * (mseg + 1) + j, (i + 1) * (mseg + 1) + j
            I += [(a, b, b + 1), (a, b + 1, a + 1)]
    return np.array(P), np.array(N), np.array(U), np.array(I)

def plane(sx, sy, uvs=1.0):
    P = np.array([(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0)], float)
    N = np.tile([0, 0, 1.0], (4, 1)); U = np.array([(0, 0), (sx * uvs, 0), (sx * uvs, sy * uvs), (0, sy * uvs)])
    return P, N, U, np.array([(0, 1, 2), (0, 2, 3)])

def quad(w, h):
    P = np.array([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], float)
    return P, np.tile([0, 0, 1.0], (4, 1)), np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float), np.array([(0, 1, 2), (0, 2, 3)])

def inflate(m, t):
    P, N, U, I = m
    return P + N * t, N, U, I

# ------------------------------------------------------------------ registry
MESHES, OBJECTS, MATS = [], [], {}
def add_mesh(m):
    MESHES.append(m); return len(MESHES) - 1

def T(loc=(0, 0, 0), rot=(0, 0, 0), scl=1.0):
    rx, ry, rz = rot
    Rx = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Ry = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Rz = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    M = np.eye(4); M[:3, :3] = Rz @ Ry @ Rx * scl; M[:3, 3] = loc
    return M

def obj(name, m, mat, M=None, shadow=True, outline=None, anim=None):
    mid = add_mesh(m)
    o = dict(name=name, mesh=mid, mat=mat, matrix=(M if M is not None else np.eye(4)).T.flatten().tolist(), cast_shadow=shadow)
    if outline:
        o['outline_mesh'] = add_mesh(inflate(m, outline))
    if anim is not None: o['anim'] = anim
    OBJECTS.append(o); return o

def mat(name, **k):
    MATS[name] = dict(name=name, **k); return name

# ------------------------------------------------------------------ textures (shared PNGs)
def save(img, name): img.save(os.path.join(TEX, name)); return name
F_SERIF = '/usr/share/fonts/truetype/google-fonts/ofl/cardo/Cardo-Bold.ttf'
F_SERIF_R = '/usr/share/fonts/truetype/google-fonts/ofl/cardo/Cardo-Regular.ttf'

def tex_wood(name, base=(92, 52, 28), planks=True, size=1024, seed=0):
    r = np.random.RandomState(seed)
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    g = np.zeros((size, size), np.float32)
    for o in range(1, 6):
        g += np.sin((y * (40 + 30 * o) + np.sin(x * 6 * o + r.rand() * 6) * 0.6 * o) * 2) / o
    g = (g - g.min()) / (g.max() - g.min())
    n = np.array(Image.fromarray((r.rand(64, 64) * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)) / 255.0
    v = 0.72 + 0.28 * g * 0.7 + 0.15 * (n - 0.5)
    img = np.clip(np.stack([v * base[0], v * base[1], v * base[2]], -1), 0, 255)
    if planks:
        for k in range(1, 8):
            img[:, int(k * size / 8) - 2:int(k * size / 8) + 2] *= 0.45
        for k in range(8):
            off = int((r.rand()) * size)
            img[off:off + 3, int(k * size / 8):int((k + 1) * size / 8)] *= 0.5
    return save(Image.fromarray(img.astype(np.uint8)), name)

def tex_wallpaper(size=1024):
    img = Image.new('RGB', (size, size), (58, 74, 62)); d = ImageDraw.Draw(img)
    for i in range(8):
        for j in range(8):
            cx, cy = (i + 0.5) * size / 8 + (j % 2) * size / 16, (j + 0.5) * size / 8
            d.ellipse([cx - 22, cy - 34, cx + 22, cy + 34], outline=(118, 128, 92), width=3)
            d.polygon([(cx, cy - 22), (cx + 10, cy), (cx, cy + 22), (cx - 10, cy)], fill=(96, 108, 80))
    for k in range(0, size, size // 16):
        d.line([(k, 0), (k, size)], fill=(52, 66, 55), width=2)
    return save(img.filter(ImageFilter.GaussianBlur(0.6)), 'wallpaper.png')

def tex_rug(size=1024):
    img = Image.new('RGB', (size, size), (110, 24, 26)); d = ImageDraw.Draw(img)
    for b, c in ((40, (170, 120, 50)), (70, (40, 40, 70)), (95, (170, 120, 50))):
        d.rectangle([b, b, size - b, size - b], outline=c, width=12)
    for i in range(6):
        for j in range(6):
            cx, cy = 200 + i * 125, 200 + j * 125
            d.polygon([(cx, cy - 40), (cx + 40, cy), (cx, cy + 40), (cx - 40, cy)], outline=(200, 160, 80), width=5)
            d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=(30, 40, 80))
    n = (np.random.RandomState(5).rand(size, size, 1) * 30).astype(np.int16)
    a = np.clip(np.array(img).astype(np.int16) + n - 15, 0, 255).astype(np.uint8)
    return save(Image.fromarray(a), 'rug.png')

def tex_clock(size=1024):
    img = Image.new('RGB', (size, size), (232, 222, 196)); d = ImageDraw.Draw(img)
    c = size / 2
    d.ellipse([20, 20, size - 20, size - 20], outline=(30, 25, 20), width=10)
    for k in range(60):
        a = math.radians(k * 6 - 90); L = 60 if k % 5 == 0 else 28; w = 10 if k % 5 == 0 else 4
        d.line([(c + (c - 60) * math.cos(a), c + (c - 60) * math.sin(a)), (c + (c - 60 - L) * math.cos(a), c + (c - 60 - L) * math.sin(a))], fill=(25, 20, 18), width=w)
    roman = ['XII', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
    f = ImageFont.truetype(F_SERIF, 92)
    for k, s in enumerate(roman):
        a = math.radians(k * 30 - 90); x, y = c + (c - 200) * math.cos(a), c + (c - 200) * math.sin(a)
        w = f.getlength(s); d.text((x - w / 2, y - 58), s, font=f, fill=(25, 20, 18))
    f2 = ImageFont.truetype(F_SERIF_R, 46); s = 'HOLLOWAY & CO. LONDON'; d.text((c - f2.getlength(s) / 2, c + 140), s, font=f2, fill=(60, 50, 40))
    return save(img, 'clock_face.png')

def tex_door(size=(1024, 512)):
    img = Image.new('RGB', size, (196, 202, 196)); d = ImageDraw.Draw(img)
    f = ImageFont.truetype(F_SERIF, 96); f2 = ImageFont.truetype(F_SERIF_R, 58)
    for s, ff, y in (('A. WINTERBOURNE', f, 120), ('PRIVATE INQUIRIES', f2, 270)):
        w = ff.getlength(s); d.text((size[0] / 2 - w / 2 + 3, y + 3), s, font=ff, fill=(90, 70, 30)); d.text((size[0] / 2 - w / 2, y), s, font=ff, fill=(190, 140, 50))
    a = np.array(img).astype(np.float32); a += np.random.RandomState(7).randn(*a.shape) * 6
    return save(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), 'door_glass.png')

def tex_paper(size=(768, 1024)):
    img = Image.new('RGB', size, (226, 218, 196)); d = ImageDraw.Draw(img)
    f = ImageFont.truetype(F_SERIF, 64); f2 = ImageFont.truetype(F_SERIF_R, 22)
    d.text((40, 30), 'THE EVENING CHRONICLE', font=ImageFont.truetype(F_SERIF, 58), fill=(30, 25, 20))
    d.line([(40, 110), (size[0] - 40, 110)], fill=(30, 25, 20), width=4)
    d.text((40, 130), 'JEWELS VANISH FROM', font=f, fill=(25, 20, 18)); d.text((40, 200), 'LOCKED STRONGROOM', font=f, fill=(25, 20, 18))
    r = np.random.RandomState(3)
    for col in range(2):
        for k in range(28):
            x0 = 40 + col * (size[0] // 2); w = size[0] // 2 - 70
            d.text((x0, 300 + k * 24), ''.join(r.choice(list('abcdefghij klmnopqrs tuvwxyz')) for _ in range(30)), font=f2, fill=(70, 62, 55))
    return save(img, 'newspaper.png')

def tex_night(size=(512, 1024)):
    y = np.linspace(0, 1, size[1])[:, None, None]
    top, bot = np.array([10, 16, 34]), np.array([34, 46, 70])
    a = (bot * (1 - y) + top * y) * np.ones((1, size[0], 1))
    r = np.random.RandomState(9)
    for k in range(9):   # distant lit windows
        x, yy = r.randint(20, size[0] - 60), r.randint(size[1] // 2, size[1] - 80)
        a[size[1] - yy:size[1] - yy + 40, x:x + 26] = [150, 120, 60]
    return save(Image.fromarray(np.clip(a[::-1], 0, 255).astype(np.uint8)), 'night.png')

def tex_painting(size=(768, 512)):
    y, x = np.mgrid[0:size[1], 0:size[0]] / np.array([size[1], size[0]])[:, None, None][0][0]
    img = Image.new('RGB', size, (60, 80, 70)); d = ImageDraw.Draw(img)
    for k in range(size[1]):
        t = k / size[1]; d.line([(0, k), (size[0], k)], fill=(int(200 - 120 * t), int(150 - 80 * t), int(90 + 10 * t)))
    d.polygon([(0, 380), (200, 250), (380, 330), (560, 220), (768, 340), (768, 512), (0, 512)], fill=(40, 60, 45))
    d.polygon([(300, 300), (330, 180), (360, 300)], fill=(30, 30, 30)); d.ellipse([560, 70, 650, 160], fill=(240, 220, 160))
    return save(img.filter(ImageFilter.GaussianBlur(1.2)), 'painting.png')

def tex_leather(size=512):
    r = np.random.RandomState(11)
    n = np.array(Image.fromarray((r.rand(128, 128) * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)) / 255.0
    a = np.stack([90 + 40 * n, 30 + 15 * n, 22 + 10 * n], -1)
    return save(Image.fromarray(a.astype(np.uint8)), 'leather.png')

def tex_books(size=(1024, 256)):
    img = Image.new('RGB', size, (40, 20, 15)); d = ImageDraw.Draw(img); r = np.random.RandomState(4)
    x = 0
    while x < size[0]:
        w = r.randint(18, 42); PAL = [(110, 30, 25), (30, 60, 40), (40, 40, 90), (120, 90, 40), (70, 40, 25), (25, 25, 30)]; c = PAL[r.randint(0, 6)]
        d.rectangle([x, 0, x + w - 2, size[1]], fill=c)
        for yy in (30, size[1] - 40): d.line([(x + 2, yy), (x + w - 4, yy)], fill=(190, 150, 70), width=3)
        x += w
    return save(img, 'books.png')

# ------------------------------------------------------------------ materials
mat('wall', kind='pbr', color=(1, 1, 1), tex=tex_wallpaper(), rough=0.8, uvscale=0.45)
mat('floor', kind='pbr', color=(1, 1, 1), tex=tex_wood('floor.png', (96, 56, 30), True, seed=1), rough=0.35, uvscale=0.35)
mat('wood_dark', kind='pbr', color=(1, 1, 1), tex=tex_wood('wood_dark.png', (70, 34, 18), False, seed=2), rough=0.3, uvscale=1.2)
mat('rug', kind='pbr', color=(1, 1, 1), tex=tex_rug(), rough=0.9, uvscale=1.0 / 2.6)
mat('ceiling', kind='pbr', color=(0.25, 0.22, 0.2), rough=0.9)
mat('brass', kind='pbr', color=(0.92, 0.68, 0.32), metal=1.0, rough=0.22)
mat('steel', kind='pbr', color=(0.8, 0.8, 0.82), metal=1.0, rough=0.15)
mat('gold', kind='pbr', color=(1.0, 0.78, 0.35), metal=1.0, rough=0.12)
mat('glass', kind='glass', color=(1, 1, 1), rough=0.02, ior=1.5)
mat('whiskey', kind='glass', color=(0.85, 0.45, 0.12), rough=0.02, ior=1.36)
mat('window_glass', kind='glass', color=(0.92, 0.96, 1.0), rough=0.05, ior=1.5)
mat('clock', kind='pbr', color=(1, 1, 1), tex=tex_clock(), rough=0.4, uvscale=1.0)
mat('door_glass', kind='pbr', color=(1, 1, 1), tex=tex_door(), rough=0.25, uvscale=1.0)
mat('paper', kind='pbr', color=(1, 1, 1), tex=tex_paper(), rough=0.85, uvscale=1.0)
mat('night', kind='emit', color=(1, 1, 1), tex=tex_night(), strength=1.0, uvscale=1.0)
mat('painting', kind='pbr', color=(1, 1, 1), tex=tex_painting(), rough=0.6, uvscale=1.0)
mat('leather', kind='pbr', color=(1, 1, 1), tex=tex_leather(), rough=0.45, uvscale=1.5)
mat('books', kind='pbr', color=(1, 1, 1), tex=tex_books(), rough=0.7, uvscale=1.0)
mat('shade', kind='pbr', color=(0.12, 0.32, 0.18), rough=0.35)
mat('bulb', kind='emit', color=(1.0, 0.85, 0.6), strength=12.0)
mat('rain', kind='emit_alpha', color=(0.7, 0.8, 1.0), strength=1.6, alpha=0.35)
mat('dust', kind='emit_alpha', color=(1.0, 0.92, 0.75), strength=0.9, alpha=0.6)
mat('beam', kind='emit_alpha', color=(0.6, 0.7, 1.0), strength=0.25, alpha=0.12)
mat('black', kind='pbr', color=(0.02, 0.02, 0.02), rough=0.6)
# toon materials (2-3 bands, fixed key direction shared by both engines) + outline
KEY_DIR = (-0.55, -0.35, 0.76)
mat('toon_white', kind='toon', color=(0.96, 0.95, 0.92), bands=(0.45, 0.72, 1.0), steps=(0.25, 0.6))
mat('toon_coat', kind='toon', color=(0.62, 0.48, 0.32), bands=(0.45, 0.72, 1.0), steps=(0.25, 0.6))
mat('toon_hat', kind='toon', color=(0.22, 0.2, 0.2), bands=(0.45, 0.72, 1.0), steps=(0.25, 0.6))
mat('toon_ink', kind='toon', color=(0.04, 0.04, 0.05), bands=(1.0, 1.0, 1.0), steps=(0.25, 0.6))
mat('toon_scarf', kind='toon', color=(0.62, 0.1, 0.1), bands=(0.45, 0.72, 1.0), steps=(0.25, 0.6))
mat('outline', kind='outline', color=(0.0, 0.0, 0.0))

# ------------------------------------------------------------------ environment (room 6 x 5 x 3.2)
RW, RD, RH = 6.0, 5.0, 3.2
obj('floor', plane(RW, RD), 'floor', T((0, 0, 0)))
obj('ceiling', plane(RW, RD), 'ceiling', T((0, 0, RH), (math.pi, 0, 0)))
obj('wall_back', box(RW, 0.1, RH), 'wall', T((0, RD / 2 + 0.05, RH / 2)))
obj('wall_left', box(0.1, RD, RH), 'wall', T((-RW / 2 - 0.05, 0, RH / 2)))
obj('wall_right', box(0.1, RD, RH), 'wall', T((RW / 2 + 0.05, 0, RH / 2)))
obj('wall_front', box(RW, 0.1, RH), 'wall', T((0, -RD / 2 - 0.05, RH / 2)))
for nm, sz, loc in (('skirt_b', (RW, 0.04, 0.18), (0, RD / 2 - 0.02, 0.09)), ('skirt_l', (0.04, RD, 0.18), (-RW / 2 + 0.02, 0, 0.09)),
                    ('crown_b', (RW, 0.08, 0.12), (0, RD / 2 - 0.04, RH - 0.06)), ('rail_b', (RW, 0.03, 0.05), (0, RD / 2 - 0.015, 1.0))):
    obj(nm, box(*sz), 'wood_dark', T(loc))
obj('rug', box(2.6, 1.8, 0.012), 'rug', T((0.2, 0.3, 0.006)))
# window (back wall, right of centre) with mullions, panes, night backdrop and rain volume between
WX, WZ, WW, WH = 1.1, 1.75, 1.3, 1.7
obj('night', quad(WW + 1.0, WH + 1.0), 'night', T((WX, RD / 2 + 0.9, WZ), (math.pi / 2, 0, 0)), shadow=False)
for nm, sz, loc in (('win_top', (WW + 0.16, 0.14, 0.08), (WX, RD / 2 - 0.02, WZ + WH / 2)), ('win_bot', (WW + 0.3, 0.26, 0.07), (WX, RD / 2 - 0.08, WZ - WH / 2)),
                    ('win_l', (0.08, 0.14, WH), (WX - WW / 2, RD / 2 - 0.02, WZ)), ('win_r', (0.08, 0.14, WH), (WX + WW / 2, RD / 2 - 0.02, WZ)),
                    ('win_mv', (0.04, 0.1, WH), (WX, RD / 2 - 0.02, WZ)), ('win_mh', (WW, 0.1, 0.04), (WX, RD / 2 - 0.02, WZ + 0.1))):
    obj(nm, box(*sz), 'wood_dark', T(loc))
obj('win_glass', box(WW, 0.01, WH), 'window_glass', T((WX, RD / 2 - 0.01, WZ)), shadow=False)
# cut the wall: a separate wall piece is simplified by placing the window frame proud of the wall; the window hole
# is faked by making the back-wall section behind the panes the night plane (wall box split into 4 parts)
OBJECTS[:] = [o for o in OBJECTS if o['name'] != 'wall_back']
for nm, sx, sz, x, z in (('wb_left', RD + 0.0, RH, None, None),):
    pass
obj('wb_l', box((WX - WW / 2) + RW / 2, 0.1, RH), 'wall', T((-RW / 2 + ((WX - WW / 2) + RW / 2) / 2, RD / 2 + 0.05, RH / 2)))
obj('wb_r', box(RW / 2 - (WX + WW / 2), 0.1, RH), 'wall', T((RW / 2 - (RW / 2 - (WX + WW / 2)) / 2, RD / 2 + 0.05, RH / 2)))
obj('wb_b', box(WW, 0.1, WZ - WH / 2), 'wall', T((WX, RD / 2 + 0.05, (WZ - WH / 2) / 2)))
obj('wb_t', box(WW, 0.1, RH - (WZ + WH / 2)), 'wall', T((WX, RD / 2 + 0.05, (WZ + WH / 2 + RH) / 2)))
# curtains (folded lathe-like panels)
for side in (-1, 1):
    P = []
    for i in range(24):
        P.append(i)
    m = box(0.22, 0.08, 2.4)
    obj(f'curtain{side}', m, 'leather', T((WX + side * (WW / 2 + 0.18), RD / 2 - 0.12, 1.75)))
# bookshelf on left wall
BX = -RW / 2 + 0.22
obj('shelf_back', box(0.04, 1.6, 2.4), 'wood_dark', T((BX - 0.16, 1.0, 1.2)))
for k in range(6):
    obj(f'shelf{k}', box(0.36, 1.6, 0.04), 'wood_dark', T((BX, 1.0, 0.1 + k * 0.45)))
for s in (-1, 1):
    obj(f'shelf_side{s}', box(0.36, 0.04, 2.4), 'wood_dark', T((BX, 1.0 + s * 0.8, 1.2)))
r = np.random.RandomState(21)
for k in range(5):
    y = 0.25
    while y < 1.72:
        w = r.uniform(0.03, 0.07); h = r.uniform(0.26, 0.38); dpt = r.uniform(0.18, 0.26)
        tilt = r.uniform(-0.15, 0.15) if r.rand() < 0.12 else 0.0
        obj(f'book{k}_{y:.2f}', box(dpt, w, h), 'books', T((BX + 0.02, y, 0.12 + k * 0.45 + h / 2), (tilt, 0, 0)))
        y += w + 0.004
# desk
DX, DY = 0.0, 0.85
obj('desk_top', box(1.6, 0.8, 0.05), 'wood_dark', T((DX, DY, 0.76)))
for sx in (-1, 1):
    obj(f'desk_ped{sx}', box(0.42, 0.72, 0.72), 'wood_dark', T((DX + sx * 0.56, DY, 0.37)))
    for k in range(3):
        obj(f'drawer{sx}{k}', box(0.38, 0.02, 0.2), 'wood_dark', T((DX + sx * 0.56, DY - 0.37, 0.15 + k * 0.23)))
        obj(f'knob{sx}{k}', sphere(0.018, 16, 8), 'brass', T((DX + sx * 0.56, DY - 0.39, 0.15 + k * 0.23)))
obj('desk_leather', box(0.9, 0.5, 0.004), 'leather', T((DX, DY, 0.787)))
# desk lamp (brass, green shade) with emissive bulb
LX, LY = DX + 0.55, DY + 0.18
obj('lamp_base', cyl(0.09, 0.03, 32), 'brass', T((LX, LY, 0.80)))
obj('lamp_stem', cyl(0.012, 0.36, 16), 'brass', T((LX, LY, 0.98)))
obj('lamp_arm', cyl(0.01, 0.22, 16), 'brass', T((LX - 0.08, LY - 0.03, 1.17), (0, math.radians(-65), 0)))
obj('lamp_shade', lathe([(0.03, 0.05), (0.06, 0.03), (0.13, -0.07), (0.135, -0.08)], 40), 'shade', T((LX - 0.17, LY - 0.06, 1.18)))
obj('lamp_bulb', sphere(0.03, 16, 8), 'bulb', T((LX - 0.17, LY - 0.06, 1.13)), shadow=False)
# papers, newspaper, pocket watch, decanter, glasses
obj('newspaper', quad(0.3, 0.4), 'paper', T((DX - 0.15, DY - 0.05, 0.791), (0, 0, 0.18)))
obj('paper2', quad(0.21, 0.29), 'paper', T((DX + 0.18, DY - 0.12, 0.7905), (0, 0, -0.25)))
obj('watch_case', cyl(0.026, 0.012, 32), 'gold', T((DX + 0.24, DY + 0.05, 0.796)))
obj('watch_face', cyl(0.022, 0.002, 32), 'clock', T((DX + 0.24, DY + 0.05, 0.803)))
obj('watch_chain', torus(0.04, 0.003, 32, 6), 'gold', T((DX + 0.3, DY + 0.08, 0.792), (0, 0, 0), 1.0))
dec = [(0.0, 0.0), (0.07, 0.0), (0.085, 0.04), (0.085, 0.14), (0.06, 0.2), (0.025, 0.23), (0.025, 0.29), (0.035, 0.30)]
obj('decanter', lathe(dec, 40), 'glass', T((DX - 0.55, DY + 0.18, 0.79)))
obj('dec_liquid', lathe([(0.0, 0.006), (0.075, 0.006), (0.078, 0.04), (0.078, 0.11), (0.0, 0.11)], 40), 'whiskey', T((DX - 0.55, DY + 0.18, 0.79)))
obj('stopper', sphere(0.03, 20, 10), 'glass', T((DX - 0.55, DY + 0.18, 1.12)))
for k, (gx, gy) in enumerate(((DX - 0.38, DY + 0.05), (DX - 0.42, DY + 0.25))):
    obj(f'tumbler{k}', lathe([(0.0, 0.0), (0.035, 0.0), (0.04, 0.09), (0.036, 0.09), (0.032, 0.008), (0.0, 0.008)], 32), 'glass', T((gx, gy, 0.79)))
obj('tumbler_liq', lathe([(0.0, 0.009), (0.032, 0.009), (0.034, 0.035), (0.0, 0.035)], 32), 'whiskey', T((DX - 0.38, DY + 0.05, 0.79)))
obj('inkwell', cyl(0.03, 0.05, 24), 'glass', T((DX + 0.05, DY + 0.22, 0.815)))
obj('ink', cyl(0.026, 0.03, 24), 'black', T((DX + 0.05, DY + 0.22, 0.805)))
obj('quill', cyl(0.004, 0.25, 8), 'toon_white', T((DX + 0.08, DY + 0.22, 0.9), (0.4, 0.3, 0)))
# armchair (leather) right
CX, CY = 1.9, 0.0
obj('chair_seat', box(0.7, 0.7, 0.18), 'leather', T((CX, CY, 0.42)))
obj('chair_back', box(0.7, 0.18, 0.75), 'leather', T((CX, CY + 0.33, 0.85)))
for s in (-1, 1):
    obj(f'chair_arm{s}', box(0.14, 0.7, 0.28), 'leather', T((CX + s * 0.36, CY, 0.62)))
    for t in (-1, 1):
        obj(f'chair_leg{s}{t}', cyl(0.025, 0.33, 12), 'wood_dark', T((CX + s * 0.3, CY + t * 0.3, 0.165)))
# wall clock on back wall (left of window) with animated hands
KX, KZ = -0.9, 2.15
obj('clock_case', cyl(0.26, 0.06, 48), 'wood_dark', T((KX, RD / 2 - 0.03, KZ), (math.pi / 2, 0, 0)))
obj('clock_rim', torus(0.25, 0.018, 48, 10), 'brass', T((KX, RD / 2 - 0.065, KZ), (math.pi / 2, 0, 0)))
obj('clock_face', cyl(0.235, 0.004, 48), 'clock', T((KX, RD / 2 - 0.062, KZ), (math.pi / 2, 0, 0)))
obj('clock_glass', lathe([(0.0, 0.0), (0.12, -0.004), (0.235, -0.012)], 40, cap=False), 'glass', T((KX, RD / 2 - 0.07, KZ), (-math.pi / 2, 0, 0)), shadow=False)
# framed painting + door with lettered glass on left part of back wall
obj('frame', box(0.84, 0.05, 0.6), 'brass', T((-2.0, RD / 2 - 0.03, 1.95)))
obj('painting', quad(0.76, 0.52), 'painting', T((-2.0, RD / 2 - 0.056, 1.95), (math.pi / 2, 0, 0)))
# office door on the right wall with lettered frosted glass
obj('door', box(0.06, 0.95, 2.15), 'wood_dark', T((RW / 2 - 0.03, -1.3, 1.075)))
obj('door_glass', quad(0.62, 0.42), 'door_glass', T((RW / 2 - 0.065, -1.3, 1.6), (math.pi / 2, 0, math.pi / 2)))
obj('door_knob', sphere(0.035, 16, 8), 'brass', T((RW / 2 - 0.09, -0.92, 1.0)))
# coat rack + hat
obj('rack_pole', cyl(0.025, 1.8, 16), 'wood_dark', T((-1.6, 1.9, 0.9)))
obj('rack_base', cyl(0.2, 0.04, 24), 'wood_dark', T((-1.6, 1.9, 0.02)))
for k in range(4):
    a = k * math.pi / 2
    obj(f'rack_hook{k}', capsule(0.012, 0.16, 8, 3), 'brass', T((-1.6 + 0.03 * math.cos(a), 1.9 + 0.03 * math.sin(a), 1.62), (0, 1.1, a)))
obj('rack_coat', lathe([(0.0, 0.0), (0.2, 0.02), (0.22, 0.6), (0.12, 0.95), (0.03, 1.0)], 24), 'toon_coat', T((-1.6, 1.9, 0.62)))
# light beam from window (fake volumetric), same geometry in both engines
obj('beam', lathe([(0.65, 0.0), (0.2, 2.8)], 32, cap=False), 'beam', T((WX - 0.2, RD / 2 - 0.3, 1.5), (math.radians(-118), 0, math.radians(-12))), shadow=False)

# ------------------------------------------------------------------ character: toon stickman detective (FK, per-frame world matrices)
def lerp(a, b, t): return a + (b - a) * t
def ease(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)
def keyed(keys, f):
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f0 <= f <= f1: return lerp(np.array(v0, float), np.array(v1, float), ease((f - f0) / (f1 - f0)))
    return np.array(keys[-1][1] if f > keys[-1][0] else keys[0][1], float)

OUTL = 0.012
parts = {}   # name -> (mesh builder, material, parent, local transform at rest)
CH = dict(
    root=dict(parent=None),
    hips=dict(parent='root', loc=(0, 0, 0.82)),
    torso=dict(parent='hips', loc=(0, 0, 0.0)),
    neck=dict(parent='torso', loc=(0, 0, 0.62)),
    head=dict(parent='neck', loc=(0, 0, 0.08)),
    shL=dict(parent='torso', loc=(-0.17, 0, 0.55)), shR=dict(parent='torso', loc=(0.17, 0, 0.55)),
    elL=dict(parent='shL', loc=(0, 0, -0.3)), elR=dict(parent='shR', loc=(0, 0, -0.3)),
    hdL=dict(parent='elL', loc=(0, 0, -0.28)), hdR=dict(parent='elR', loc=(0, 0, -0.28)),
    hpL=dict(parent='hips', loc=(-0.09, 0, 0)), hpR=dict(parent='hips', loc=(0.09, 0, 0)),
    knL=dict(parent='hpL', loc=(0, 0, -0.4)), knR=dict(parent='hpR', loc=(0, 0, -0.4)),
)
GEO = [  # part, joint, mesh, material, local offset/rot
    ('coat', 'torso', lathe([(0.0, -0.32), (0.24, -0.3), (0.21, 0.1), (0.2, 0.45), (0.14, 0.6), (0.06, 0.64)], 32), 'toon_coat', T((0, 0, 0))),
    ('scarf', 'torso', torus(0.08, 0.035, 24, 8), 'toon_scarf', T((0, 0, 0.6))),
    ('head', 'head', sphere(0.17, 32, 16, 1, 0.95, 1.05), 'toon_white', T((0, 0, 0.17))),
    ('eyeL', 'head', sphere(0.025, 12, 8, 1, 0.6, 1.4), 'toon_ink', T((-0.06, -0.155, 0.2))),
    ('eyeR', 'head', sphere(0.025, 12, 8, 1, 0.6, 1.4), 'toon_ink', T((0.06, -0.155, 0.2))),
    ('brow', 'head', box(0.1, 0.02, 0.018), 'toon_ink', T((0.06, -0.15, 0.27), (0, 0.25, 0))),
    ('mouth', 'head', box(0.07, 0.015, 0.012), 'toon_ink', T((0.01, -0.165, 0.1), (0, -0.1, 0))),
    ('hat', 'head', lathe([(0.0, 0.0), (0.27, 0.0), (0.27, 0.015), (0.15, 0.025), (0.15, 0.14), (0.0, 0.18)], 32), 'toon_hat', T((0, 0, 0.3), (0.12, 0, 0))),
    ('uarmL', 'shL', capsule(0.022, 0.3, 10, 3), 'toon_ink', T((0, 0, 0), (math.pi, 0, 0))),
    ('uarmR', 'shR', capsule(0.022, 0.3, 10, 3), 'toon_ink', T((0, 0, 0), (math.pi, 0, 0))),
    ('farmL', 'elL', capsule(0.02, 0.28, 10, 3), 'toon_ink', T((0, 0, 0), (math.pi, 0, 0))),
    ('farmR', 'elR', capsule(0.02, 0.28, 10, 3), 'toon_ink', T((0, 0, 0), (math.pi, 0, 0))),
    ('handL', 'hdL', sphere(0.045, 16, 8), 'toon_white', T((0, 0, -0.02))),
    ('handR', 'hdR', sphere(0.045, 16, 8), 'toon_white', T((0, 0, -0.02))),
    ('thighL', 'hpL', capsule(0.024, 0.4, 10, 3), 'toon_ink', T((0, 0, 0), (math.pi, 0, 0))),
    ('thighR', 'hpR', capsule(0.024, 0.4, 10, 3), 'toon_ink', T((0, 0, 0), (math.pi, 0, 0))),
    ('shinL', 'knL', capsule(0.022, 0.38, 10, 3), 'toon_ink', T((0, 0, 0), (math.pi, 0, 0))),
    ('shinR', 'knR', capsule(0.022, 0.38, 10, 3), 'toon_ink', T((0, 0, 0), (math.pi, 0, 0))),
    ('shoeL', 'knL', sphere(0.06, 16, 8, 0.8, 1.6, 0.6), 'toon_ink', T((0, -0.04, -0.4))),
    ('shoeR', 'knR', sphere(0.06, 16, 8, 0.8, 1.6, 0.6), 'toon_ink', T((0, -0.04, -0.4))),
    # magnifying glass in right hand: brass rim, glass lens, wooden handle
    ('mg_handle', 'hdR', cyl(0.014, 0.16, 12), 'wood_dark', T((0, 0, -0.07))),
    ('mg_rim', 'hdR', torus(0.07, 0.009, 40, 10), 'brass', T((0, 0, -0.22), (math.pi / 2, 0, 0))),
    ('mg_lens', 'hdR', sphere(0.066, 32, 12, 1, 1, 0.14), 'glass', T((0, 0, -0.22), (math.pi / 2, 0, 0))),
]
OUTLINED = {'coat', 'scarf', 'head', 'hat', 'uarmL', 'uarmR', 'farmL', 'farmR', 'handL', 'handR', 'thighL', 'thighR', 'shinL', 'shinR', 'shoeL', 'shoeR'}

def pose(f):
    """joint local rotations (x,y,z) and root placement per frame. Story: looks out of the window,
    turns to the desk, raises the magnifying glass to his eye and leans in over the newspaper."""
    R = {}
    R['root_loc'] = keyed([(0, (0.55, 1.75, 0)), (35, (0.55, 1.75, 0)), (70, (0.05, 1.4, 0)), (120, (0.0, 1.38, 0))], f)
    R['root'] = keyed([(0, (0, 0, math.radians(165))), (30, (0, 0, math.radians(165))), (62, (0, 0, math.radians(8))), (120, (0, 0, math.radians(0)))], f)
    walk = 1.0 if 32 < f < 70 else 0.0
    ph = (f - 32) / 14 * 2 * math.pi
    sw = 0.45 * math.sin(ph) * walk
    R['hpL'] = (sw, 0, 0); R['hpR'] = (-sw, 0, 0)
    R['knL'] = (max(0, -math.sin(ph)) * 0.6 * walk, 0, 0); R['knR'] = (max(0, math.sin(ph)) * 0.6 * walk, 0, 0)
    R['hips_z'] = 0.82 + 0.015 * abs(math.cos(ph)) * walk
    lean = keyed([(0, 0), (80, 0), (105, 0.32), (120, 0.36)], f)
    R['torso'] = (float(lean), 0, 0)
    R['neck'] = tuple(keyed([(0, (0.05, 0, 0)), (30, (0.1, 0, 0.25)), (60, (0, 0, 0)), (95, (0.15, 0, -0.1)), (120, (0.25, 0, -0.08))], f))
    R['head'] = tuple(keyed([(0, (0, 0, 0)), (25, (0, 0.15, 0)), (60, (0, 0, 0)), (100, (0, -0.15, 0)), (120, (0, -0.2, 0))], f))
    R['shL'] = tuple(keyed([(0, (0.1, 0.15, 0)), (60, (0.1, 0.15, 0)), (120, (-0.25, 0.2, 0))], f) + np.array([-sw * 0.6, 0, 0]))
    R['elL'] = tuple(keyed([(0, (-0.3, 0, 0)), (120, (-0.6, 0, 0))], f))
    R['shR'] = tuple(keyed([(0, (0.0, -0.15, 0)), (62, (-0.2, -0.15, 0)), (88, (-1.7, -0.35, 0.25)), (120, (-1.75, -0.3, 0.3))], f) + np.array([sw * 0.6, 0, 0]))
    R['elR'] = tuple(keyed([(0, (-0.2, 0, 0)), (62, (-0.4, 0, 0)), (88, (-0.95, 0, 0)), (120, (-1.0, 0, 0))], f))
    R['hdR'] = tuple(keyed([(0, (0, 0, 0)), (62, (0.6, 0, 0)), (88, (1.9, 0, 0.0)), (120, (1.95, 0, 0))], f))
    R['hdL'] = (0, 0, 0)
    return R

def world_mats(f):
    R = pose(f); W = {}
    for j in CH:
        p = CH[j]['parent']
        if j == 'root':
            M = T(tuple(R['root_loc']), tuple(R['root']))
        else:
            loc = CH[j].get('loc', (0, 0, 0))
            if j == 'hips': loc = (0, 0, R['hips_z'])
            M = W[p] @ T(loc, tuple(R.get(j, (0, 0, 0))))
        W[j] = M
    return W

anim_frames = [world_mats(f) for f in range(FR)]
for name, joint, m, mt, off in GEO:
    seq = [(anim_frames[f][joint] @ off).T.flatten().tolist() for f in range(FR)]
    obj('char_' + name, m, mt, np.array(seq[0]).reshape(4, 4).T, outline=OUTL if name in OUTLINED else None, anim=seq)

# clock hands (animated: second hand ticks once per second, minute hand creeps)
def clock_hand(name, length, width, ang_fn):
    seq = []
    for f in range(FR):
        a = ang_fn(f)
        seq.append((T((KX, RD / 2 - 0.068, KZ), (math.pi / 2, 0, 0)) @ T((0, 0, 0.003), (0, 0, -a)) @ T((0, length / 2 - 0.03, 0))).T.flatten().tolist())
    m = box(width, length, 0.003)
    obj(name, m, 'black', np.array(seq[0]).reshape(4, 4).T, anim=seq)
clock_hand('hand_hour', 0.13, 0.016, lambda f: math.radians(10 * 30 + 12))
clock_hand('hand_min', 0.2, 0.01, lambda f: math.radians(12 * 6 + f * 0.05))
clock_hand('hand_sec', 0.21, 0.004, lambda f: math.radians(6 * (f // 30) + 6 * 40))

# ------------------------------------------------------------------ particles (rain behind panes; dust in the moon beam)
rain = dict(count=360, seed=77, box=[WX - WW / 2 - 0.1, WX + WW / 2 + 0.1, RD / 2 + 0.25, RD / 2 + 0.75, WZ - WH / 2 - 0.2, WZ + WH / 2 + 0.3], speed=0.16, size=[0.004, 0.12])
dust = dict(count=220, seed=88, box=[WX - 1.2, WX + 0.4, 0.6, RD / 2 - 0.3, 0.5, 2.4], speed=0.0016, size=[0.0035])
rr = np.random.RandomState(rain['seed']); dr = np.random.RandomState(dust['seed'])
rain['p'] = rr.rand(rain['count'], 3).round(5).tolist(); rain['v'] = (0.8 + 0.4 * rr.rand(rain['count'])).round(5).tolist()
dust['p'] = dr.rand(dust['count'], 3).round(5).tolist(); dust['ph'] = (dr.rand(dust['count'], 3) * 6.283).round(5).tolist()
add_mesh(box(rain['size'][0], rain['size'][0], rain['size'][1])); rain['mesh'] = len(MESHES) - 1
add_mesh(sphere(dust['size'][0], 8, 4)); dust['mesh'] = len(MESHES) - 1
# particle formula (implemented identically in both engines):
#  rain: x=x0+(x1-x0)*px, y=..., z = z0 + ((pz*(z1-z0) - speed*v*f) mod (z1-z0)), slight slant x -= 0.25*dz
#  dust: base point in box + 0.06*sin(0.05*f + ph) per axis, plus slow upward drift speed*f wrapped

# ------------------------------------------------------------------ camera (Z-up), per frame: slow push-in with a gentle arc
cams = []
for f in range(FR):
    u = ease(f / (FR - 1))
    a = math.radians(lerp(-24, -8, u))
    d = lerp(3.75, 3.1, u)
    tgt = np.array([lerp(0.35, 0.05, u), lerp(1.4, 1.1, u), lerp(1.3, 1.32, u)])
    pos = tgt + np.array([math.sin(a) * d, -math.cos(a) * d, lerp(0.35, 0.25, u)])
    cams.append(dict(pos=pos.round(5).tolist(), target=tgt.round(5).tolist(), vfov=47.0))

# ------------------------------------------------------------------ lights (Blender watts; Three.js converts with one shared factor)
LIGHTS = [
    dict(name='lamp', type='point', pos=[LX - 0.17, LY - 0.06, 1.12], power=55, color=[1.0, 0.72, 0.42], radius=0.03, shadow=True),
    dict(name='moon', type='spot', pos=[WX + 0.6, RD / 2 + 1.6, 3.6], target=[WX - 0.6, 0.6, 0.4], power=1800, color=[0.62, 0.74, 1.0], angle=32, blend=0.25, radius=0.08, shadow=True),
    dict(name='fill', type='point', pos=[-1.0, -1.2, 2.6], power=60, color=[0.75, 0.8, 1.0], radius=0.4, shadow=False),
]
WORLD = dict(color=[0.02, 0.025, 0.04], strength=1.0)

# ------------------------------------------------------------------ write buffers + json
buf = bytearray(); meta = []
for P, N, U, I in MESHES:
    rec = {}
    for k, a, dt in (('pos', P, np.float32), ('nrm', N, np.float32), ('uv', U, np.float32), ('idx', I, np.uint32)):
        b = np.ascontiguousarray(a, dtype=dt).tobytes()
        rec[k] = [len(buf), len(b)]; buf += b
    rec['nverts'] = int(len(P)); rec['ntris'] = int(len(I)); meta.append(rec)
open(os.path.join(OUT, 'geom.bin'), 'wb').write(bytes(buf))
scene = dict(frames=FR, fps=30, width=720, height=1280, meshes=meta, objects=OBJECTS, materials=MATS, lights=LIGHTS,
             world=WORLD, camera=cams, rain=rain, dust=dust, key_dir=KEY_DIR, room=[RW, RD, RH])
json.dump(scene, open(os.path.join(OUT, 'scene.json'), 'w'))
tris = sum(m['ntris'] for m in meta)
print(f'objects={len(OBJECTS)} meshes={len(MESHES)} tris={tris} anim_objects={sum(1 for o in OBJECTS if "anim" in o)} textures={len(os.listdir(TEX))}')
