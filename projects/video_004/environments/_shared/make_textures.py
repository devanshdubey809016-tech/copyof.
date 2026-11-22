"""video_004 "The Elephant on the Bridge" (St. Louis, June 1874): story textures generated in code (deterministic).
Run: python3 make_textures.py  -> tex/*.png
Newspaper, masthead and businesses are fictional; the bridge drawing follows the real three-arch layout (502 / 520 / 502 ft)."""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'tex'); os.makedirs(OUT, exist_ok=True)
LIB = '/usr/share/fonts/truetype/liberation/'; DJ = '/usr/share/fonts/truetype/dejavu/'
F = lambda name, size: ImageFont.truetype(name, size)
SERIF, SERIF_B, SERIF_I = LIB + 'LiberationSerif-Regular.ttf', LIB + 'LiberationSerif-Bold.ttf', LIB + 'LiberationSerif-Italic.ttf'
COND_B = DJ + 'DejaVuSerifCondensed-Bold.ttf'; HAND = os.path.join(HERE, 'fonts', 'Caveat[wght].ttf')
R = random.Random(1874)
INK = (28, 24, 20)

def centered(d, y, txt, font, fill=INK, W=None):
    w = d.textlength(txt, font=font); d.text(((W - w) / 2, y), txt, font=font, fill=fill)

def greek_lines(d, x0, y0, x1, y1, step=15, fill=(70, 64, 56), h=5, para=9):
    y = y0; k = 0
    while y < y1:
        e = x1 if (k % para) != para - 1 else x0 + (x1 - x0) * R.uniform(0.35, 0.8)
        s = x0 + (14 if k % para == 0 else 0); d.rectangle((s, y, e, y + h), fill=fill); y += step; k += 1

# ------------------------------------------------------------------ newspaper front page (the mocking story + cartoon)
def newspaper():
    W, H = 1400, 1900; im = Image.new('RGB', (W, H), (226, 216, 190)); d = ImageDraw.Draw(im)
    for _ in range(2500):   # paper fibre / foxing
        x, y = R.randrange(W), R.randrange(H); c = R.randint(205, 225); d.point((x, y), fill=(c, c - 8, c - 30))
    centered(d, 46, 'THE RIVERFRONT GAZETTE', F(COND_B, 92), W=W)
    d.line((40, 168, W - 40, 168), fill=INK, width=4); d.line((40, 176, W - 40, 176), fill=INK, width=1)
    f = F(SERIF, 26); d.text((48, 184), 'VOL. XII.  No. 163', font=f, fill=INK); centered(d, 184, 'ST. LOUIS, SATURDAY, JUNE 13, 1874', f, W=W)
    d.text((W - 210, 184), 'PRICE 5 CENTS', font=f, fill=INK); d.line((40, 222, W - 40, 222), fill=INK, width=4)
    centered(d, 250, 'A ZOO ANIMAL', F(COND_B, 136), W=W)
    centered(d, 402, 'TO CHECK HIS MATH?', F(COND_B, 106), W=W)
    centered(d, 548, 'The Great Steel Bridge Stands Finished — and Empty', F(SERIF_I, 52), W=W)
    centered(d, 610, 'Its Engineer Bars Every Carriage and Sends for the Circus', F(SERIF, 40), W=W)
    d.line((40, 670, W - 40, 670), fill=INK, width=2)
    # cartoon panel: an elephant in spectacles reading a long scroll of sums
    px0, py0, px1, py1 = 470, 700, 1350, 1330; d.rectangle((px0, py0, px1, py1), outline=INK, width=4)
    cx, cy = 870, 1080; g = (120, 116, 112)
    d.ellipse((cx - 250, cy - 120, cx + 150, cy + 130), fill=g, outline=INK, width=6)            # body
    for lx in (-200, -110, 20, 100):
        d.rectangle((cx + lx, cy + 60, cx + lx + 60, cy + 210), fill=g, outline=INK, width=6)
    d.ellipse((cx + 90, cy - 210, cx + 290, cy - 10), fill=g, outline=INK, width=6)             # head
    d.ellipse((cx + 40, cy - 190, cx + 150, cy - 30), fill=(150, 140, 136), outline=INK, width=5)   # ear
    d.line((cx + 270, cy - 80, cx + 300, cy + 30, cx + 300, cy + 90), fill=INK, width=34, joint='curve'); d.line((cx + 270, cy - 80, cx + 300, cy + 30, cx + 300, cy + 90), fill=g, width=24, joint='curve')
    for ex in (cx + 205, cx + 255):
        d.ellipse((ex - 26, cy - 150, ex + 26, cy - 98), outline=INK, width=5)                # spectacles
    d.line((cx + 231, cy - 124, cx + 229, cy - 124), fill=INK, width=5)
    d.rectangle((cx + 250, cy + 80, cx + 430, cy + 260), fill=(240, 232, 210), outline=INK, width=4)   # scroll held by the trunk
    fh = F(HAND, 30)
    for i, l in enumerate(('2 x 520 = 1040', '4.6 / 0 = ?', '13 x 7 = ??', 'carry the 1...')):
        d.text((cx + 260, cy + 90 + i * 42), l, font=fh, fill=INK)
    centered(d, py0 + 18, '“MY CALCULATIONS ARE QUITE IN ORDER.”', F(SERIF_I, 34), W=2 * ((px0 + px1) // 2))
    # columns of (deliberately unreadable) body text
    for x0 in (48, 1360):
        pass
    greek_lines(d, 52, 700, 440, 1330)
    for c in range(3):
        x0 = 52 + c * 440; greek_lines(d, x0, 1370, x0 + 400, H - 60)
        if c < 2:
            d.line((x0 + 418, 1360, x0 + 418, H - 50), fill=INK, width=1)
    d.line((40, 1350, W - 40, 1350), fill=INK, width=2)
    im = im.filter(ImageFilter.GaussianBlur(0.6)); im.save(os.path.join(OUT, 'newspaper.png'))

# ------------------------------------------------------------------ elevation drawing of the three-arch bridge (ink on linen)
def arch_drawing():
    W, H = 2000, 1100; im = Image.new('RGB', (W, H), (232, 226, 206)); d = ImageDraw.Draw(im); blue = (40, 52, 92)
    d.rectangle((20, 20, W - 20, H - 20), outline=blue, width=4); d.rectangle((34, 34, W - 34, H - 34), outline=blue, width=1)
    sx = 1.08; base = 760; deck = 430; x = 110
    spans = (502, 520, 502)
    d.line((60, base + 40, W - 60, base + 40), fill=(80, 110, 150), width=2)     # water line
    for i in range(18):
        d.line((60 + i * 105, base + 60, 110 + i * 105, base + 60), fill=(80, 110, 150), width=2)
    for k, sp in enumerate(spans):
        L = sp * sx; x0, x1 = x, x + L
        for off in (0, 26):
            pts = [(x0 + L * u, base - off - 290 * math.sin(math.pi * u) * 1.0) for u in [i / 60 for i in range(61)]]
            d.line(pts, fill=blue, width=4)
        for i in range(1, 24):
            u = i / 24; xa = x0 + L * u; ya = base - 26 - 290 * math.sin(math.pi * u)
            d.line((xa, ya, xa, deck + 20), fill=blue, width=2)
        d.text(((x0 + x1) / 2 - 80, base + 70), f'{sp} FT. SPAN', font=F(SERIF_B, 34), fill=blue)
        d.line((x0, base + 120, x1, base + 120), fill=blue, width=2)
        for xx in (x0, x1):
            d.line((xx, base + 105, xx, base + 135), fill=blue, width=2)
        x = x1 + 60
        if k < 2:
            d.rectangle((x1, base - 40, x1 + 60, base + 40), outline=blue, width=4)
    d.rectangle((140, deck, x - 60, deck + 20), outline=blue, width=4)
    d.text((70, 60), 'ILLINOIS & ST. LOUIS BRIDGE — ELEVATION', font=F(SERIF_B, 50), fill=blue)
    d.text((70, 130), 'STEEL TUBULAR ARCHES.  SCALE: 1 IN. = 50 FT.', font=F(SERIF_I, 34), fill=blue)
    fh = F(HAND, 44)
    for i, l in enumerate(('rise 47 ft 1 in', 'chord 18 in dia. steel', 'test load: 14 locomotives')):
        d.text((1380, 70 + i * 52), l, font=fh, fill=(30, 30, 40))
    im = im.filter(ImageFilter.GaussianBlur(0.5)); im.save(os.path.join(OUT, 'arch_drawing.png'))

def calc_sheet():
    W, H = 900, 1200; im = Image.new('RGB', (W, H), (238, 233, 214)); d = ImageDraw.Draw(im)
    for y in range(120, H, 52):
        d.line((40, y, W - 40, y), fill=(170, 186, 210), width=2)
    d.line((110, 0, 110, H), fill=(210, 140, 140), width=2)
    fh = F(HAND, 46); fh2 = F(HAND, 54)
    lines = ['Centre span  520 ft.', 'rise  f = 47.1 ft', 'H = w L² / 8 f', '  = 3.2 x 520² / 377', '  = 2295 tons', 'per rib (4):  574 t',
             'chord area 24 sq.in.', 'stress = 11.9 t / sq.in', 'limit (steel) 30 t', 'factor of safety  2.5  OK', '', 'deflection under test:', '  < 1 in.   SAFE']
    for i, l in enumerate(lines):
        d.text((130, 70 + i * 52), l, font=fh2 if i in (4, 9, 12) else fh, fill=(30, 30, 52))
    d.ellipse((120, 70 + 12 * 52 - 6, 520, 70 + 13 * 52 + 4), outline=(150, 30, 30), width=4)
    im.save(os.path.join(OUT, 'calc_sheet.png'))

def sign_closed():
    W, H = 1200, 420; im = Image.new('RGB', (W, H), (232, 224, 200)); d = ImageDraw.Draw(im)
    for y in range(0, H, 6):
        c = R.randint(220, 236); d.line((0, y, W, y), fill=(c, c - 6, c - 26))
    d.rectangle((14, 14, W - 14, H - 14), outline=(120, 20, 20), width=12)
    centered(d, 50, 'BRIDGE CLOSED', F(COND_B, 150), fill=(150, 24, 24), W=W)
    centered(d, 250, 'NO CARRIAGES • NO FOOT TRAFFIC', F(SERIF_B, 58), fill=(40, 30, 24), W=W)
    centered(d, 325, 'by order of the Chief Engineer', F(SERIF_I, 46), fill=(40, 30, 24), W=W)
    im.save(os.path.join(OUT, 'sign_closed.png'))

# ------------------------------------------------------------------ painted crowd strips (2D toon people, alpha cut-out) for far crowds
SKINS = [(236, 196, 164), (214, 168, 130), (180, 130, 96), (240, 206, 180), (150, 104, 74)]
CLOTH = [(40, 46, 64), (70, 72, 78), (110, 84, 58), (30, 30, 34), (120, 30, 40), (52, 76, 120), (90, 100, 70), (140, 120, 90), (60, 40, 30), (170, 160, 140)]
def person(d, x, y, h, cheer=False, rnd=R):
    w = h * 0.26; hr = h * 0.12; ow = max(2, int(h / 40)); woman = rnd.random() < 0.38; c = rnd.choice(CLOTH)
    if woman:
        d.polygon([(x - w * 0.45, y - h * 0.72), (x + w * 0.45, y - h * 0.72), (x + w * 0.95, y), (x - w * 0.95, y)], fill=c, outline=(0, 0, 0), width=ow)
    else:
        d.polygon([(x - w * 0.5, y - h * 0.72), (x + w * 0.5, y - h * 0.72), (x + w * 0.55, y - h * 0.32), (x - w * 0.55, y - h * 0.32)], fill=c, outline=(0, 0, 0), width=ow)
        for lx in (-0.25, 0.25):
            d.line((x + lx * w, y - h * 0.33, x + lx * w * 1.2, y), fill=(0, 0, 0), width=ow + 3); d.line((x + lx * w, y - h * 0.33, x + lx * w * 1.2, y), fill=(40, 38, 40), width=max(1, ow))
    for sd in (-1, 1):
        if cheer and rnd.random() < 0.75:
            d.line((x + sd * w * 0.45, y - h * 0.68, x + sd * w * 0.9, y - h * 1.02), fill=(0, 0, 0), width=ow + 4); d.line((x + sd * w * 0.45, y - h * 0.68, x + sd * w * 0.9, y - h * 1.02), fill=c, width=ow + 1)
        else:
            d.line((x + sd * w * 0.48, y - h * 0.68, x + sd * w * 0.6, y - h * 0.38), fill=(0, 0, 0), width=ow + 4); d.line((x + sd * w * 0.48, y - h * 0.68, x + sd * w * 0.6, y - h * 0.38), fill=c, width=ow + 1)
    sk = rnd.choice(SKINS); hy = y - h * 0.72 - hr * 0.9
    d.ellipse((x - hr, hy - hr, x + hr, hy + hr), fill=sk, outline=(0, 0, 0), width=ow)
    hat = rnd.random(); hc = rnd.choice([(20, 20, 22), (60, 44, 30), (90, 80, 70), (30, 34, 50)])
    if woman:
        if hat < 0.6:
            d.chord((x - hr * 1.25, hy - hr * 1.3, x + hr * 1.25, hy + hr * 0.6), 180, 360, fill=rnd.choice([(200, 190, 160), (120, 40, 50), (60, 70, 100)]), outline=(0, 0, 0), width=ow)
        else:
            d.chord((x - hr * 1.02, hy - hr * 1.05, x + hr * 1.02, hy + hr * 0.5), 180, 360, fill=(50, 34, 24), outline=(0, 0, 0), width=ow)
    elif hat < 0.35:
        d.rectangle((x - hr * 0.8, hy - hr * 2.2, x + hr * 0.8, hy - hr * 0.6), fill=hc, outline=(0, 0, 0), width=ow); d.line((x - hr * 1.3, hy - hr * 0.6, x + hr * 1.3, hy - hr * 0.6), fill=(0, 0, 0), width=ow + 3)
    elif hat < 0.75:
        d.chord((x - hr * 0.95, hy - hr * 1.7, x + hr * 0.95, hy - 0.1 * hr), 180, 360, fill=hc, outline=(0, 0, 0), width=ow); d.line((x - hr * 1.2, hy - hr * 0.85, x + hr * 1.2, hy - hr * 0.85), fill=(0, 0, 0), width=ow + 2)
    else:
        d.chord((x - hr * 1.05, hy - hr * 1.2, x + hr * 1.05, hy + hr * 0.4), 180, 360, fill=hc, outline=(0, 0, 0), width=ow)
    if rnd.random() < 0.15 and not woman:
        d.line((x + hr * 0.2, hy + hr * 0.5, x + hr * 0.2, hy + hr * 0.5), fill=(0, 0, 0))

def crowd(name, W, H, rows, cheer=False, seed=0, dens=1.0):
    rnd = random.Random(seed); im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for r in range(rows):
        y = H * (0.55 + 0.45 * (r + 1) / rows); h = H * (0.42 + 0.22 * r / max(rows - 1, 1)); x = rnd.uniform(0, h * 0.2)
        while x < W:
            g = person.__globals__; person(d, x, y, h * rnd.uniform(0.9, 1.06), cheer, rnd); x += h * rnd.uniform(0.26, 0.42) / dens
    im.save(os.path.join(OUT, name + '.png'))

# ------------------------------------------------------------------ brick warehouse facades (levee) with painted signs
def facade(name, sign, base=(132, 62, 44), seed=0, floors=3, arched=True):
    rnd = random.Random(seed); W = H = 1024; im = Image.new('RGB', (W, H), base); d = ImageDraw.Draw(im)
    for y in range(0, H, 12):
        off = 0 if (y // 12) % 2 == 0 else 14
        for x in range(-28 + off, W, 28):
            c = tuple(max(0, min(255, v + rnd.randint(-14, 14))) for v in base); d.rectangle((x + 1, y + 1, x + 26, y + 10), fill=c)
    fh = H / floors
    for fl in range(floors):
        for k in range(4):
            x0 = 60 + k * 245; y0 = fl * fh + fh * 0.22; x1 = x0 + 120; y1 = y0 + fh * 0.6
            d.rectangle((x0 - 10, y1, x1 + 10, y1 + 14), fill=(196, 186, 160))
            if arched:
                d.chord((x0, y0 - 40, x1, y0 + 60), 180, 360, fill=(36, 34, 36)); d.chord((x0 - 8, y0 - 48, x1 + 8, y0 + 56), 180, 360, outline=(170, 150, 120), width=8)
            d.rectangle((x0, y0 + 10, x1, y1), fill=(36, 34, 36))
            for gx in (x0 + 60,):
                d.line((gx, y0, gx, y1), fill=(220, 214, 200), width=5)
            d.line((x0, (y0 + y1) / 2, x1, (y0 + y1) / 2), fill=(220, 214, 200), width=5)
            if rnd.random() < 0.3:
                d.rectangle((x0 + 4, y0 + 14, x1 - 4, y1 - 4), fill=(60, 72, 80))
    if sign:
        f = F(COND_B, 86); w = d.textlength(sign, font=f); d.rectangle(((W - w) / 2 - 30, 8, (W + w) / 2 + 30, 120), fill=(200, 190, 160)); d.text(((W - w) / 2, 14), sign, font=f, fill=(40, 30, 24))
    im = im.filter(ImageFilter.GaussianBlur(0.8)); im.save(os.path.join(OUT, name + '.png'))

def sky(name, zen=(38, 92, 188), hor=(150, 182, 220), seed=3, clouds=40, warm=None):
    rnd = random.Random(seed); W, H = 2048, 512; im = Image.new('RGB', (W, H)); px = im.load()
    for y in range(H):
        u = (H - 1 - y) / (H - 1)
        k = u ** 0.42
        c = tuple(int(hor[i] * (1 - k) + zen[i] * k) for i in range(3))
        for x in range(W):
            px[x, y] = c
    cl = Image.new('L', (W, H), 0); d = ImageDraw.Draw(cl)
    for _ in range(clouds):
        x = rnd.uniform(0, W); y = H - rnd.uniform(40, 330); s = rnd.uniform(40, 140)
        for _ in range(9):
            dx, dy = rnd.uniform(-1.6, 1.6) * s, rnd.uniform(-0.25, 0.25) * s; r = s * rnd.uniform(0.35, 0.7)
            for xx in (x + dx, x + dx - W, x + dx + W):
                d.ellipse((xx - r * 1.6, y + dy - r * 0.6, xx + r * 1.6, y + dy + r * 0.6), fill=170)
    cl = cl.filter(ImageFilter.GaussianBlur(14))
    white = Image.new('RGB', (W, H), warm or (250, 248, 242)); im = Image.composite(white, im, cl)
    im.save(os.path.join(OUT, name + '.png'))

def portrait(name, coat=(30, 30, 40), bg=(70, 58, 40), seed=0):
    rnd = random.Random(seed); W, H = 400, 520; im = Image.new('RGB', (W, H), bg); d = ImageDraw.Draw(im)
    d.ellipse((60, 330, 340, 640), fill=coat); d.ellipse((130, 110, 270, 270), fill=(220, 186, 160), outline=(30, 24, 20), width=4)
    d.chord((130, 90, 270, 200), 180, 360, fill=rnd.choice([(60, 50, 40), (180, 180, 176), (30, 24, 20)]))
    d.chord((140, 200, 260, 300), 0, 180, fill=rnd.choice([(120, 110, 100), (60, 50, 40)]))
    for ex in (172, 228):
        d.ellipse((ex - 7, 175, ex + 7, 189), fill=(20, 16, 14))
    im = im.filter(ImageFilter.GaussianBlur(1.5)); im.save(os.path.join(OUT, name + '.png'))

def boat_name():
    W, H = 1400, 220; im = Image.new('RGB', (W, H), (236, 232, 220)); d = ImageDraw.Draw(im)
    centered(d, 30, 'MOLLIE HARPER', F(COND_B, 150), fill=(150, 30, 30), W=W); im.save(os.path.join(OUT, 'boat_name.png'))


# ------------------------------------------------------------------ tiling surface textures (world UVs: 1 UV = 1 m; mat_image tile = metres per image)
def ashlar(name='ashlar', base=(176, 166, 146), seed=11, bw=150, bh=75):   # dressed limestone blocks, 4 m per image (block 1.2 x 0.6 m)
    rnd = random.Random(seed); W = H = 512; im = Image.new('RGB', (W, H), (120, 112, 98)); d = ImageDraw.Draw(im)
    for r in range(0, H // bh + 1):
        off = (r % 2) * bw // 2
        for c in range(-1, W // bw + 2):
            x0 = c * bw + off; y0 = r * bh; t = rnd.randint(-16, 16); col = tuple(max(0, min(255, v + t + rnd.randint(-5, 5))) for v in base)
            d.rectangle((x0 + 2, y0 + 2, x0 + bw - 3, y0 + bh - 3), fill=col)
            for _ in range(40):
                x, y = rnd.randint(x0 + 3, x0 + bw - 4), rnd.randint(y0 + 3, y0 + bh - 4); k = rnd.randint(-18, 10); d.point((x, y), fill=tuple(max(0, min(255, v + k)) for v in col))
    im = im.filter(ImageFilter.GaussianBlur(0.7)); im.save(os.path.join(OUT, name + '.png'))

def cobbles(name='cobbles', seed=12):   # granite setts, 2 m per image
    rnd = random.Random(seed); W = H = 512; im = Image.new('RGB', (W, H), (60, 56, 50)); d = ImageDraw.Draw(im)
    for r in range(0, 16):
        off = (r % 2) * 16
        for c in range(-1, 17):
            x0 = c * 32 + off + rnd.randint(-2, 2); y0 = r * 32 + rnd.randint(-2, 2); g = rnd.randint(98, 150); col = (g, g - 4, g - 12)
            d.rounded_rectangle((x0 + 2, y0 + 2, x0 + 30, y0 + 30), radius=7, fill=col)
            d.rounded_rectangle((x0 + 5, y0 + 4, x0 + 24, y0 + 14), radius=5, fill=tuple(min(255, v + 14) for v in col))
    im = im.filter(ImageFilter.GaussianBlur(0.9)); im.save(os.path.join(OUT, name + '.png'))

def planks(name='planks', base=(128, 98, 66), seed=13, pw=32):   # weathered deck planks across the image (x), 4 m per image
    rnd = random.Random(seed); W = H = 512; im = Image.new('RGB', (W, H), base); d = ImageDraw.Draw(im)
    for r in range(0, H // pw):
        y0 = r * pw; t = rnd.randint(-18, 14); col = tuple(max(0, min(255, v + t)) for v in base)
        d.rectangle((0, y0, W, y0 + pw - 2), fill=col)
        for _ in range(26):
            y = rnd.randint(y0 + 2, y0 + pw - 4); x = rnd.randint(0, W); L = rnd.randint(40, 200); k = rnd.randint(-22, 8)
            d.line((x, y, x + L, y), fill=tuple(max(0, min(255, v + k)) for v in col), width=1)
        jx = rnd.randint(0, W); d.line((jx, y0, jx, y0 + pw - 2), fill=(40, 30, 22), width=2)
        for nx in (jx - 8, jx + 8):
            d.point((nx, y0 + 8), fill=(30, 26, 22)); d.point((nx, y0 + pw - 10), fill=(30, 26, 22))
        d.line((0, y0 + pw - 2, W, y0 + pw - 2), fill=(36, 28, 20), width=2)
    im = im.filter(ImageFilter.GaussianBlur(0.6)); im.save(os.path.join(OUT, name + '.png'))

def wallpaper(name='wallpaper', seed=14):   # 1870s damask-like wall stripe, 1 m per image
    W = H = 256; im = Image.new('RGB', (W, H), (120, 132, 104)); d = ImageDraw.Draw(im)
    for x in range(0, W, 64):
        d.rectangle((x, 0, x + 30, H), fill=(112, 124, 96))
        for y in range(0, H, 64):
            d.ellipse((x + 40, y + 20, x + 56, y + 44), fill=(132, 142, 112)); d.ellipse((x + 44, y + 8, x + 52, y + 18), fill=(132, 142, 112))
    im = im.filter(ImageFilter.GaussianBlur(1.0)); im.save(os.path.join(OUT, name + '.png'))

def ripples(name='river_ripples', seed=17):   # muddy river surface: long current streaks + small chop (30 m per image)
    rnd = random.Random(seed); W = H = 1024; im = Image.new('RGB', (W, H), (112, 92, 58)); d = ImageDraw.Draw(im)
    for _ in range(900):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H); L = rnd.uniform(30, 160); k = rnd.randint(-22, 26); w = rnd.randint(1, 4)
        c = tuple(max(0, min(255, v + k)) for v in (112, 92, 58))
        for dx in (0, -W, W):
            d.line((x + dx, y, x + dx + L, y + rnd.uniform(-3, 3)), fill=c, width=w)
    im = im.filter(ImageFilter.GaussianBlur(1.6)); im.save(os.path.join(OUT, name + '.png'))

if __name__ == '__main__':
    ripples()
    ashlar(); ashlar('granite', base=(150, 148, 142), seed=15, bw=128, bh=64); cobbles(); planks(); planks('planks_dark', base=(92, 72, 52), seed=16); wallpaper()
    newspaper(); arch_drawing(); calc_sheet(); sign_closed(); boat_name()
    crowd('crowd_stand', 2048, 512, 3, seed=1); crowd('crowd_cheer', 2048, 512, 3, cheer=True, seed=2); crowd('crowd_dense', 2048, 512, 4, cheer=True, seed=5, dens=1.25)
    facade('wh_cotton', 'COTTON FACTORS', seed=1); facade('wh_grain', 'GRAIN & FLOUR', base=(150, 92, 60), seed=2); facade('wh_plain', None, base=(120, 70, 52), seed=3, floors=4)
    facade('wh_hardware', 'IRON WORKS', base=(110, 60, 48), seed=4, arched=False)
    sky('sky_day', clouds=14); sky('sky_gold', zen=(96, 120, 170), hor=(246, 200, 140), seed=7, clouds=30, warm=(255, 226, 190)); sky('sky_folk', zen=(120, 160, 190), hor=(250, 220, 160), seed=9, clouds=25, warm=(255, 240, 210))
    portrait('portrait_a', seed=1); portrait('portrait_b', coat=(50, 30, 30), bg=(40, 50, 44), seed=2)
    print(sorted(os.listdir(OUT)))
