"""video_003 story textures (PIL, deterministic): dirt road with wheel ruts, dry field, corn-row soil, cinder track, infield
grass, weathered planks, brick, the stadium banner (OLYMPIC GAMES / ST. LOUIS 1904), WATER sign, mile post, FINISH sign,
brandy + strychnine labels. Writes into tex/."""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'tex'); os.makedirs(OUT, exist_ok=True)
GEL = '/usr/share/fonts/truetype/google-fonts/ofl/gelasio/Gelasio[wght].ttf'
SERIF_B = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
CARDO = '/usr/share/fonts/truetype/google-fonts/ofl/cardo/Cardo-Regular.ttf'
FONT = lambda p, s: ImageFont.truetype(p, s)


def noise(w, h, scale, seed, amp=1.0):
    """tileable value noise in 0..1 (wraps), `scale` cells across."""
    r = random.Random(seed); g = [[r.random() for _ in range(scale)] for _ in range(scale)]
    im = Image.new('L', (scale, scale)); im.putdata([int(255 * g[y][x]) for y in range(scale) for x in range(scale)])
    big = im.resize((w * 3 // scale * scale // 3 if False else w, h), Image.BICUBIC)
    # tile-safe: resize a 3x3 tiled version and crop the centre
    t = Image.new('L', (scale * 3, scale * 3))
    for i in range(3):
        for j in range(3): t.paste(im, (i * scale, j * scale))
    t = t.resize((w * 3, h * 3), Image.BICUBIC).crop((w, h, 2 * w, 2 * h))
    return t


def fbm(w, h, seed, octaves=((6, 0.5), (16, 0.3), (48, 0.2))):
    acc = None
    for k, (sc, a) in enumerate(octaves):
        n = noise(w, h, sc, seed + k * 17)
        acc = n.point(lambda v, a=a: v * a) if acc is None else ImageChops.add(acc, n.point(lambda v, a=a: v * a))
    return acc


def colorize(n, c0, c1):
    a = Image.new('RGB', n.size, c0); b = Image.new('RGB', n.size, c1); return Image.composite(b, a, n)


def speckle(im, n, seed, cols, rmax=3):
    r = random.Random(seed); d = ImageDraw.Draw(im); W, H = im.size
    for _ in range(n):
        x, y, rr = r.randrange(W), r.randrange(H), r.uniform(0.6, rmax); c = r.choice(cols)
        for dx in (-W, 0, W):
            for dy in (-H, 0, H):
                d.ellipse([x + dx - rr, y + dy - rr, x + dx + rr, y + dy + rr], fill=c)


def dirt_road():
    """5.2 m period in both axes; v = 0 is the road centre line, v = 0.5 the edges (world UVs y / 5.2 run -0.5..0.5)."""
    W = H = 1024; base = colorize(fbm(W, H, 3), (170, 138, 98), (205, 176, 132))
    px = base.load(); ruts = fbm(W, H, 9, ((24, 0.6), (64, 0.4)))
    rp = ruts.load(); grass = fbm(W, H, 21, ((10, 0.5), (40, 0.5))); gp = grass.load()
    for y in range(H):
        v = y / H; v = v if v <= 0.5 else v - 1.0       # -0.5..0.5 around the centre
        ry = abs(v * 5.2)
        rut = math.exp(-((ry - 0.78) / 0.16) ** 2)     # wheel ruts at +-0.78 m
        hump = math.exp(-(ry / 0.25) ** 2) * 0.5       # crowned centre, lighter (dried horse track)
        edge = max(0.0, min(1.0, (ry - 2.05) / 0.5))   # edges blend into dry grass
        for x in range(W):
            c = px[x, y]; k = 1 - 0.28 * rut * (0.6 + 0.8 * rp[x, y] / 255) + 0.08 * hump
            c = tuple(int(min(255, v2 * k)) for v2 in c)
            if edge > 0:
                g = gp[x, y] / 255; e = max(0.0, min(1.0, edge * 1.4 - 0.4 + (g - 0.5) * 0.8))
                gc = (int(150 + 40 * g), int(132 + 32 * g), int(70 + 20 * g)); c = tuple(int(c[i] * (1 - e) + gc[i] * e) for i in range(3))
            px[x, y] = c
    speckle(base, 2600, 4, [(120, 98, 70), (222, 200, 160), (140, 120, 95), (95, 80, 62)], 2.2)
    base = base.filter(ImageFilter.GaussianBlur(0.7)); base.save(os.path.join(OUT, 'dirt_road.png'))


def dry_field():
    W = H = 1024; im = colorize(fbm(W, H, 31, ((5, 0.45), (20, 0.35), (80, 0.2))), (128, 112, 58), (178, 160, 92))
    d = ImageDraw.Draw(im); r = random.Random(5)
    for _ in range(9000):   # grass blades (wrap-safe enough at this density)
        x, y = r.randrange(W), r.randrange(H); L = r.uniform(5, 16); a = r.uniform(-0.5, 0.5) - math.pi / 2
        c = r.choice([(196, 178, 108), (150, 138, 70), (120, 118, 62), (210, 192, 128), (104, 98, 52)])
        d.line([(x, y), (x + L * math.cos(a), y + L * math.sin(a))], fill=c, width=1)
    speckle(im, 800, 6, [(150, 125, 85), (110, 92, 66)], 2.5)
    im.filter(ImageFilter.GaussianBlur(0.5)).save(os.path.join(OUT, 'dry_field.png'))


def corn_soil():
    W = H = 512; im = colorize(fbm(W, H, 41), (112, 86, 58), (150, 118, 82)); speckle(im, 1200, 7, [(90, 70, 50), (170, 140, 100), (122, 120, 70)], 2.0)
    im.filter(ImageFilter.GaussianBlur(0.6)).save(os.path.join(OUT, 'corn_soil.png'))


def cinder():
    W = H = 1024; im = colorize(fbm(W, H, 51, ((8, 0.5), (32, 0.3), (96, 0.2))), (120, 66, 48), (160, 92, 66))
    speckle(im, 9000, 8, [(70, 44, 36), (190, 120, 90), (95, 60, 48), (60, 58, 56)], 1.6)
    im.filter(ImageFilter.GaussianBlur(0.6)).save(os.path.join(OUT, 'cinder.png'))


def infield():
    W = H = 1024; im = colorize(fbm(W, H, 61, ((6, 0.5), (24, 0.3), (90, 0.2))), (92, 112, 52), (140, 150, 72))
    d = ImageDraw.Draw(im); r = random.Random(9)
    for _ in range(14000):
        x, y = r.randrange(W), r.randrange(H); L = r.uniform(3, 9); a = r.uniform(0, 2 * math.pi)
        d.line([(x, y), (x + L * math.cos(a), y + L * math.sin(a))], fill=r.choice([(80, 104, 46), (150, 160, 80), (170, 160, 92), (110, 128, 56)]), width=1)
    im.filter(ImageFilter.GaussianBlur(0.5)).save(os.path.join(OUT, 'infield.png'))


def planks(name, base=(146, 132, 112), seed=71, boards=8, paint=None):
    W = H = 1024; im = Image.new('RGB', (W, H), base); d = ImageDraw.Draw(im); r = random.Random(seed); bw = H // boards
    for b in range(boards):
        tone = r.uniform(0.82, 1.12); c = tuple(int(min(255, v * tone)) for v in (paint or base)); d.rectangle([0, b * bw, W, (b + 1) * bw], fill=c)
        for _ in range(26):   # grain lines
            y = b * bw + r.uniform(4, bw - 4); amp = r.uniform(1, 4); ph = r.uniform(0, 6); dc = tuple(int(v * r.uniform(0.7, 0.88)) for v in c)
            d.line([(x, y + amp * math.sin(x / r.uniform(60, 200) + ph)) for x in range(0, W + 8, 8)], fill=dc, width=1)
        d.line([(0, b * bw), (W, b * bw)], fill=tuple(int(v * 0.45) for v in c), width=3)
        for k in range(2):   # nails / knots
            x = r.randrange(40, W - 40); y = b * bw + bw // 2; d.ellipse([x - 5, y - 3, x + 5, y + 3], fill=tuple(int(v * 0.6) for v in c))
    n = fbm(W, H, seed + 3, ((8, 0.6), (40, 0.4))).point(lambda v: int(v * 0.25)); im = ImageChops.subtract(im, Image.merge('RGB', [n] * 3))
    im.filter(ImageFilter.GaussianBlur(0.5)).save(os.path.join(OUT, name + '.png'))


def brick():
    W = H = 1024; im = Image.new('RGB', (W, H), (190, 180, 160)); d = ImageDraw.Draw(im); r = random.Random(81); bh, bl = 32, 96
    for row in range(H // bh):
        off = (bl // 2) * (row % 2)
        for col in range(-1, W // bl + 1):
            x0 = col * bl + off; c = tuple(int(v * r.uniform(0.8, 1.1)) for v in (150, 70, 52)); d.rectangle([x0 + 3, row * bh + 3, x0 + bl - 3, row * bh + bh - 3], fill=c)
    n = fbm(W, H, 83, ((16, 0.5), (64, 0.5))).point(lambda v: int(v * 0.18)); im = ImageChops.subtract(im, Image.merge('RGB', [n] * 3))
    im.filter(ImageFilter.GaussianBlur(0.6)).save(os.path.join(OUT, 'brick.png'))


def cloth(w, h, seed, base=(236, 228, 206)):
    im = Image.new('RGB', (w, h), base); n = fbm(w, h, seed, ((8, 0.6), (60, 0.4))).point(lambda v: int(v * 0.12))
    return ImageChops.subtract(im, Image.merge('RGB', [n] * 3))


def centered(d, cx, y, text, font, fill, spacing=0):
    if spacing:
        widths = [d.textlength(ch, font=font) for ch in text]; tw = sum(widths) + spacing * (len(text) - 1); x = cx - tw / 2
        for ch, wd in zip(text, widths): d.text((x, y), ch, font=font, fill=fill); x += wd + spacing
    else:
        tw = d.textlength(text, font=font); d.text((cx - tw / 2, y), text, font=font, fill=fill)


def banner():
    W, H = 3000, 600; im = cloth(W, H, 91); d = ImageDraw.Draw(im)
    for i, c in enumerate([(160, 30, 36), (236, 228, 206), (28, 44, 100)]):   # tricolour borders
        d.rectangle([0, i * 18, W, i * 18 + 18], fill=c); d.rectangle([0, H - 18 - i * 18, W, H - i * 18], fill=c)
    f1 = FONT(GEL, 190); f1.set_variation_by_axes([800]); f2 = FONT(GEL, 150); f2.set_variation_by_axes([700])
    centered(d, W / 2, 70, 'OLYMPIC GAMES', f1, (28, 44, 100), spacing=24)
    centered(d, W / 2, 300, 'ST. LOUIS  ·  1904', f2, (160, 30, 36), spacing=18)
    for x in (150, W - 150):   # stars
        pts = [(x + 70 * math.cos(math.pi / 2 + k * 2 * math.pi / 5 * 2), 300 - 70 * math.sin(math.pi / 2 + k * 2 * math.pi / 5 * 2)) for k in range(5)]
        d.polygon(pts, fill=(160, 30, 36))
    im.filter(ImageFilter.GaussianBlur(0.8)).save(os.path.join(OUT, 'banner_1904.png'))


def painted_board(name, lines, size=(1200, 500), wood=(150, 128, 98), paint=(240, 236, 222), seed=101, font=SERIF_B):
    W, H = size; im = Image.new('RGB', (W, H), wood); d = ImageDraw.Draw(im); r = random.Random(seed)
    for b in range(4):
        tone = r.uniform(0.85, 1.1); c = tuple(int(min(255, v * tone)) for v in wood); d.rectangle([0, b * H // 4, W, (b + 1) * H // 4], fill=c); d.line([(0, b * H // 4), (W, b * H // 4)], fill=(80, 62, 44), width=4)
    y = sum(-s for _, s in lines) * 0 + (H - sum(s * 1.15 for _, s in lines)) / 2
    for text, s in lines:
        f = FONT(font, s); tw = d.textlength(text, font=f); x0 = (W - tw) / 2
        for ch in text:   # brush jitter
            d.text((x0 + r.uniform(-2, 2), y + r.uniform(-4, 4)), ch, font=f, fill=paint); x0 += d.textlength(ch, font=f)
        y += s * 1.15
    n = fbm(W, H, seed, ((6, 0.6), (40, 0.4))).point(lambda v: int(v * 0.3)); im = ImageChops.subtract(im, Image.merge('RGB', [n] * 3))
    im.filter(ImageFilter.GaussianBlur(1.0)).save(os.path.join(OUT, name + '.png'))


def label(name, top, big, bottom, paper=(232, 222, 190), ink=(40, 30, 24), accent=(150, 24, 24), skull=False, W=600, H=800):
    im = cloth(W, H, 111, paper); d = ImageDraw.Draw(im); d.rectangle([18, 18, W - 18, H - 18], outline=ink, width=8); d.rectangle([36, 36, W - 36, H - 36], outline=accent, width=3)
    centered(d, W / 2, 70, top, FONT(CARDO, 64), ink)
    fb = FONT(GEL, 120 if len(big) < 8 else 68); fb.set_variation_by_axes([800]); centered(d, W / 2, 300 if not skull else 380, big, fb, accent)
    centered(d, W / 2, H - 170, bottom, FONT(CARDO, 52), ink)
    if skull:   # simple skull + crossbones (poison label)
        cx, cy = W / 2, 250; d.ellipse([cx - 70, cy - 80, cx + 70, cy + 50], fill=ink); d.rectangle([cx - 40, cy + 30, cx + 40, cy + 75], fill=ink)
        for ex in (-30, 30): d.ellipse([cx + ex - 22, cy - 30, cx + ex + 22, cy + 10], fill=paper)
        for a in (1, -1): d.line([(cx - 120, cy + 70 + 50 * a), (cx + 120, cy + 70 - 50 * a)], fill=ink, width=18)
    im.save(os.path.join(OUT, name + '.png'))


def flag_us():
    """1904 US flag (45 stars) for the stadium poles; bunting fan colours."""
    W, H = 1140, 600; im = Image.new('RGB', (W, H), (236, 232, 222)); d = ImageDraw.Draw(im); sh = H / 13
    for k in range(13):
        if k % 2 == 0: d.rectangle([0, k * sh, W, (k + 1) * sh], fill=(170, 28, 40))
    d.rectangle([0, 0, W * 0.4, sh * 7], fill=(30, 40, 96))
    for row in range(6):
        n = 8 if row % 2 == 0 else 7
        for c in range(n):
            x = (c + (0.5 if row % 2 else 0) + 0.5) * W * 0.4 / 8.2; y = (row + 0.6) * sh * 7 / 6.4
            d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(236, 232, 222))
    im.save(os.path.join(OUT, 'flag_us_1904.png'))


def banner_vertical():
    """hanging cloth banner (4.0 x 3.4 m) for the grandstand centre bay: portrait-friendly title card of the scene."""
    W, H = 2000, 1700; im = cloth(W, H, 93); d = ImageDraw.Draw(im)
    for i, c in enumerate([(160, 30, 36), (236, 228, 206), (28, 44, 100)]):
        d.rectangle([0, i * 22, W, i * 22 + 22], fill=c); d.rectangle([0, H - 22 - i * 22, W, H - i * 22], fill=c)
        d.rectangle([i * 22, 0, i * 22 + 22, H], fill=c); d.rectangle([W - 22 - i * 22, 0, W - i * 22, H], fill=c)
    f1 = FONT(GEL, 172); f1.set_variation_by_axes([800]); f2 = FONT(GEL, 170); f2.set_variation_by_axes([700]); f3 = FONT(GEL, 400); f3.set_variation_by_axes([800])
    centered(d, W / 2, 150, 'OLYMPIC GAMES', f1, (28, 44, 100), spacing=8)
    centered(d, W / 2, 420, 'ST. LOUIS', f2, (160, 30, 36), spacing=30)
    d.line([(400, 690), (W - 400, 690)], fill=(28, 44, 100), width=8)
    centered(d, W / 2, 760, '1904', f3, (160, 30, 36), spacing=40)
    centered(d, W / 2, 1330, 'MARATHON RACE', FONT(CARDO, 120), (28, 44, 100), spacing=16)
    im.filter(ImageFilter.GaussianBlur(0.8)).save(os.path.join(OUT, 'banner_vertical.png'))


if __name__ == '__main__':
    dirt_road(); dry_field(); corn_soil(); cinder(); infield(); brick()
    planks('planks_weathered', base=(150, 138, 118), seed=71); planks('planks_white', base=(214, 210, 198), seed=73, paint=(222, 218, 206))
    planks('planks_red', base=(150, 52, 40), seed=75)
    banner(); flag_us(); banner_vertical()
    painted_board('sign_water', [('WATER', 210), ('RUNNERS', 90)], size=(1200, 600), wood=(132, 108, 80), seed=101)
    painted_board('sign_mile', [('ST. LOUIS', 120), ('9 MI.', 150)], size=(1000, 500), wood=(160, 142, 112), paint=(40, 34, 30), seed=103)
    painted_board('sign_finish', [('FINISH', 230)], size=(1400, 400), wood=(232, 228, 214), paint=(28, 44, 100), seed=105)
    label('label_brandy', 'FINE OLD', 'BRANDY', 'COGNAC', paper=(228, 210, 160), accent=(120, 60, 20))
    label('label_strychnine', 'POISON', 'STRYCHNINE', '1/60 GRAIN', paper=(236, 230, 214), skull=True)
    print('textures written to', OUT)
