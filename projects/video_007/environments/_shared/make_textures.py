"""video_007 story textures (PIL): First City Bank sign + vault plate, deposit ticket + handwritten signature words, logo band for the
pens, slip-rack labels, teller window numbers, wall clock, the 2-ft radius ring, 1962 calendar pages, pen-box labels, ledger pages,
staff-door sign. Fictional bank. Writes into tex/. Deterministic."""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'tex'); os.makedirs(OUT, exist_ok=True)
F = lambda n, s: ImageFont.truetype(os.path.join(HERE, 'fonts', n), s)
SYS = lambda n, s: ImageFont.truetype(n, s)
HAND = 'Caveat[wght].ttf'; TYPE = 'SpecialElite-Regular.ttf'
SERIF_B = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'; SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
SANS = '/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'
def sans(s, w=700):
    f = SYS(SANS, s)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
INK = (24, 40, 110, 255)
def save(im, n): im.save(os.path.join(OUT, n))

def paper(w, h, base=(244, 240, 228), seed=1, grain=8):
    noise = Image.effect_noise((max(1, w // 4), max(1, h // 4)), grain).resize((w, h), Image.BILINEAR)
    im = Image.new('RGB', (w, h), base); im2 = ImageChops.add(im, Image.merge('RGB', [noise] * 3), scale=1.0, offset=-128)
    return Image.blend(im, im2, 0.2)

def ctext(d, cx, y, t, f, fill):
    w = d.textlength(t, font=f); d.text((cx - w / 2, y), t, font=f, fill=fill)

def spaced(d, cx, y, t, f, fill, sp):
    ws = [d.textlength(c, font=f) for c in t]; tot = sum(ws) + sp * (len(t) - 1); x = cx - tot / 2
    for c, w in zip(t, ws): d.text((x, y), c, font=f, fill=fill); x += w + sp

# ---- bank sign above the vault: brass letters on dark marble band (2048 x 320 -> 4.8 x 0.75 m)
def bank_sign():
    W, H = 2048, 320; im = Image.new('RGB', (W, H), (34, 30, 28)); d = ImageDraw.Draw(im)
    for i in range(60):
        x = random.Random(i).randrange(W); d.line([(x, 0), (x + 200, H)], fill=(44, 40, 37), width=3)
    d.rectangle([10, 10, W - 11, H - 11], outline=(170, 130, 60), width=6)
    f = SYS(SERIF_B, 150)
    for off, col in (((5, 6), (60, 40, 15)), ((0, 0), (214, 172, 92))):
        spaced(d, W / 2 + off[0], 28 + off[1], 'FIRST CITY BANK', f, col, 22)
    spaced(d, W / 2, 222, 'SAVINGS  ·  CHECKING  ·  EST. 1921', SYS(SERIF, 54), (190, 150, 80), 10)
    save(im, 'bank_sign.png')

def vault_plate():
    W, H = 900, 300; im = Image.new('RGB', (W, H), (178, 140, 72)); d = ImageDraw.Draw(im)
    d.rectangle([8, 8, W - 9, H - 9], outline=(110, 80, 35), width=6); d.rectangle([24, 24, W - 25, H - 25], outline=(120, 90, 40), width=3)
    ctext(d, W / 2, 50, 'CITY VAULT WORKS', SYS(SERIF_B, 82), (70, 48, 18)); ctext(d, W / 2, 160, 'TIME LOCK  ·  1921', SYS(SERIF_B, 56), (80, 56, 22))
    for x in (50, W - 50):
        for y in (50, H - 50): d.ellipse([x - 12, y - 12, x + 12, y + 12], fill=(120, 90, 40))
    save(im, 'vault_plate.png')

# ---- deposit ticket on the island (1200 x 560 -> 0.215 x 0.10 m) + signature words (alpha)
def deposit():
    W, H = 1200, 560; im = paper(W, H, (236, 242, 236), 3); d = ImageDraw.Draw(im)
    for y in range(0, H, 6): d.line([(0, y), (W, y)], fill=(226, 236, 230))
    G = (40, 95, 80)
    d.rectangle([12, 12, W - 13, H - 13], outline=G, width=4)
    d.text((40, 32), 'FIRST CITY BANK', font=SYS(SERIF_B, 64), fill=G); d.text((40, 108), 'DEPOSIT TICKET', font=sans(38, 800), fill=G)
    for i, (lab, y) in enumerate((('DATE', 190), ('NAME', 270), ('ACCOUNT No.', 350))):
        d.text((40, y), lab, font=sans(26, 600), fill=G); d.line([(240, y + 34), (700, y + 34)], fill=G, width=2)
    for i, lab in enumerate(('CURRENCY', 'COIN', 'CHECKS', 'TOTAL')):
        y = 60 + i * 110; d.rectangle([760, y, W - 40, y + 90], outline=G, width=3); d.text((775, y + 8), lab, font=sans(24, 700), fill=G)
    d.text((40, 440), 'SIGNATURE', font=sans(26, 600), fill=G); d.line([(240, 500), (700, 500)], fill=G, width=2)
    d.text((240, 160), 'March 14, 1962', font=F(HAND, 72), fill=INK[:3]); d.text((260, 318), '04-1187-2', font=F(HAND, 72), fill=INK[:3])
    d.text((820, 302), '$ 42.50', font=F(HAND, 58), fill=INK[:3]); d.text((820, 412), '$ 42.50', font=F(HAND, 58), fill=INK[:3])
    save(im, 'deposit.png')
    for i, w in enumerate(('Harold', 'P.', 'Smith')):    # name words written live on the NAME line (each its own decal)
        f = F(HAND, 84); tw = int(ImageDraw.Draw(Image.new('L', (1, 1))).textlength(w, font=f)) + 16
        im = Image.new('RGBA', (tw, 110), (0, 0, 0, 0)); ImageDraw.Draw(im).text((6, -4), w, font=f, fill=INK); save(im, f'sig_{i}.png')

def logo_band():   # printed on each logo pen barrel: gold on transparent (1000 x 110 -> 0.075 x 0.0082 m)
    W, H = 1000, 110; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([10, 12, 96, 98], outline=(232, 196, 104, 255), width=8); ctext(d, 53, 22, 'F', SYS(SERIF_B, 62), (232, 196, 104, 255))
    d.text((120, 10), 'FIRST CITY BANK', font=SYS(SERIF_B, 78), fill=(236, 200, 110, 255))
    save(im, 'logo_band.png')

def rack_labels():
    for n, t in (('lab_dep', 'DEPOSITS'), ('lab_chk', 'CHECKS'), ('lab_wd', 'WITHDRAWALS')):
        W, H = 600, 120; im = Image.new('RGB', (W, H), (190, 150, 80)); d = ImageDraw.Draw(im); d.rectangle([4, 4, W - 5, H - 5], outline=(110, 80, 35), width=5)
        ctext(d, W / 2, 26, t, SYS(SERIF_B, 58), (60, 40, 15)); save(im, f'{n}.png')
    for k in range(1, 5):
        W, H = 300, 160; im = Image.new('RGB', (W, H), (24, 26, 30)); d = ImageDraw.Draw(im); d.rectangle([4, 4, W - 5, H - 5], outline=(190, 150, 80), width=5)
        ctext(d, W / 2, 14, 'TELLER', SYS(SERIF_B, 44), (214, 172, 92)); ctext(d, W / 2, 62, str(k), SYS(SERIF_B, 80), (214, 172, 92)); save(im, f'teller_{k}.png')

def clock():   # 10:20 (morning banking)
    S = 800; im = Image.new('RGB', (S, S), (238, 232, 214)); d = ImageDraw.Draw(im); c = S / 2
    d.ellipse([6, 6, S - 7, S - 7], outline=(40, 34, 28), width=14)
    for i in range(60):
        a = math.radians(i * 6); r0 = c - 30; r1 = c - (70 if i % 5 == 0 else 48)
        d.line([(c + r0 * math.sin(a), c - r0 * math.cos(a)), (c + r1 * math.sin(a), c - r1 * math.cos(a))], fill=(30, 28, 26), width=12 if i % 5 == 0 else 4)
    for i, n in enumerate(['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']):
        a = math.radians(i * 30); r = c - 130; f = SYS(SERIF_B, 52); w = d.textlength(n, font=f)
        d.text((c + r * math.sin(a) - w / 2, c - r * math.cos(a) - 32), n, font=f, fill=(30, 28, 26))
    for ang, L, wd in ((10 * 30 + 10, 0.5, 22), (20 * 6, 0.74, 12)):
        a = math.radians(ang); d.line([(c, c), (c + c * L * math.sin(a), c - c * L * math.cos(a))], fill=(20, 18, 16), width=wd)
    d.ellipse([c - 18, c - 18, c + 18, c + 18], fill=(20, 18, 16)); save(im, 'clock.png')

def radius_ring():   # dashed 2-ft circle drawn over the desk (alpha), 1600 px = 1.30 m (ring radius 0.61 m)
    S = 1600; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = S / 2; r = 0.61 / 1.30 * S
    for i in range(48):
        a0, a1 = i * 7.5, i * 7.5 + 4.6
        d.arc([c - r, c - r, c + r, c + r], a0, a1, fill=(255, 214, 64, 255), width=14)
    d.line([(c, c), (c + r * 0.97, c)], fill=(255, 214, 64, 255), width=8)
    d.polygon([(c + r - 2, c), (c + r - 40, c - 18), (c + r - 40, c + 18)], fill=(255, 214, 64, 255))
    f = sans(92, 800); t = '2 FT'; w = d.textlength(t, font=f)
    d.rounded_rectangle([c + r * 0.5 - w / 2 - 22, c - 132, c + r * 0.5 + w / 2 + 22, c - 22], 20, fill=(20, 20, 24, 235))
    d.text((c + r * 0.5 - w / 2, c - 128), t, font=f, fill=(255, 214, 64, 255))
    save(im, 'radius_ring.png')

def calendar():   # wall calendar pages, 1962 (900 x 1200 -> 0.36 x 0.48 m)
    import calendar as C
    for k, (m, name) in enumerate(((1, 'JANUARY'), (2, 'FEBRUARY'), (3, 'MARCH'), (4, 'APRIL'))):
        W, H = 900, 1200; im = paper(W, H, (246, 243, 234), 10 + k); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, 360], fill=(176, 48, 40)); ctext(d, W / 2, 50, name, SYS(SERIF_B, 110), (250, 240, 225)); ctext(d, W / 2, 200, '1962', SYS(SERIF_B, 120), (250, 226, 160))
        for i, dn in enumerate('SMTWTFS'): ctext(d, 70 + i * 127, 385, dn, sans(40, 800), (176, 48, 40))
        rows = C.Calendar(6).monthdayscalendar(1962, m)
        for r, wk in enumerate(rows):
            for i, dd in enumerate(wk):
                if dd: ctext(d, 70 + i * 127, 450 + r * 120, str(dd), sans(56, 600), (40, 36, 32))
            if r < len(rows) - (1 if k == 3 else 0): d.line([(30, 492 + r * 120), (W - 30, 476 + r * 120)], fill=(200, 40, 40), width=9)   # crossed-off weeks
        d.text((40, H - 90), 'FIRST CITY BANK', font=SYS(SERIF_B, 40), fill=(120, 110, 100)); save(im, f'cal_{k}.png')

def pen_box():   # carton end label (600 x 300 -> 0.20 x 0.10 m)
    W, H = 600, 300; im = Image.new('RGB', (W, H), (196, 170, 128)); d = ImageDraw.Draw(im)
    d.rectangle([20, 20, W - 21, H - 21], fill=(238, 232, 214)); d.rectangle([20, 20, W - 21, 90], fill=(26, 44, 92))
    ctext(d, W / 2, 30, 'BALLPOINT PENS', sans(44, 800), (240, 220, 150)); ctext(d, W / 2, 110, '1 GROSS · 144', sans(52, 800), (26, 44, 92))
    ctext(d, W / 2, 190, 'BLUE INK · MEDIUM', sans(36, 600), (60, 60, 64)); save(im, 'pen_box.png')

def ledger():   # open ledger: left + right pages (1000 x 1300 -> 0.21 x 0.275 m each)
    for side in ('left', 'right_over', 'right_ok'):
        W, H = 1000, 1300; im = paper(W, H, (240, 236, 220), 30 + len(side)); d = ImageDraw.Draw(im)
        for i in range(24): d.line([(30, 200 + i * 46), (W - 30, 200 + i * 46)], fill=(160, 190, 205), width=2)
        d.line([(640, 160), (640, H - 40)], fill=(200, 110, 110), width=3); d.line([(820, 160), (820, H - 40)], fill=(200, 110, 110), width=3)
        if side == 'left':
            ctext(d, W / 2, 50, 'STATIONERY 1962', F(TYPE, 76), (40, 40, 44))
            rows = [('Wk 1  Pens', '1,850'), ('Wk 2  Pens', '2,100'), ('Wk 3  Pens', '2,240'), ('Wk 4  Pens', '2,380'), ('Wk 5  Pens', '2,460'), ('Wk 6  Pens', '2,610'),
                    ('Wk 7  Pens', '2,700'), ('Wk 8  Pens', '2,950'), ('Wk 9  Pens', '3,120'), ('Wk 10 Pens', '3,300')]
        elif side == 'right_over':
            ctext(d, W / 2, 50, 'PEN ORDERS', F(TYPE, 76), (40, 40, 44)); rows = [('Wk 11 Pens', '3,480'), ('Wk 12 Pens', '3,710'), ('Wk 13 Pens', '3,950')]
        else:
            ctext(d, W / 2, 50, 'PEN ORDERS', F(TYPE, 76), (40, 40, 44)); rows = [('Wk 30 Pens', '12'), ('Wk 31 Pens', '9'), ('Wk 32 Pens', '11')]
        for i, (a, b) in enumerate(rows):
            y = 205 + i * 92; d.text((50, y), a, font=F(HAND, 64), fill=(30, 40, 90)); w = d.textlength(b, font=F(HAND, 64)); d.text((800 - w, y), b, font=F(HAND, 64), fill=(170, 30, 30) if side != 'right_ok' else (30, 40, 90))
        if side == 'right_over':
            st = Image.new('RGBA', (700, 220), (0, 0, 0, 0)); sd = ImageDraw.Draw(st); sd.rounded_rectangle([8, 8, 692, 212], 24, outline=(200, 30, 30, 230), width=14)
            ctext(sd, 350, 50, 'OVER BUDGET', SYS(SERIF_B, 78), (200, 30, 30, 230)); st = st.rotate(14, expand=True, resample=Image.BICUBIC); im.paste(st, (120, 650), st)
        if side == 'right_ok':
            st = Image.new('RGBA', (700, 220), (0, 0, 0, 0)); sd = ImageDraw.Draw(st); sd.rounded_rectangle([8, 8, 692, 212], 24, outline=(30, 130, 60, 230), width=14)
            ctext(sd, 350, 50, 'ON BUDGET', SYS(SERIF_B, 90), (30, 130, 60, 230)); st = st.rotate(10, expand=True, resample=Image.BICUBIC); im.paste(st, (130, 640), st)
        save(im, f'ledger_{side}.png')

def door_sign():
    W, H = 700, 200; im = Image.new('RGB', (W, H), (30, 30, 34)); d = ImageDraw.Draw(im); d.rectangle([6, 6, W - 7, H - 7], outline=(190, 150, 80), width=6)
    ctext(d, W / 2, 50, 'STAFF ONLY', SYS(SERIF_B, 90), (214, 172, 92)); save(im, 'staff_only.png')

def door_glass():   # entrance door lettering (gold on transparent)
    W, H = 900, 300; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ctext(d, W / 2, 40, 'FIRST CITY', SYS(SERIF_B, 110), (226, 186, 96, 255)); ctext(d, W / 2, 170, 'BANK', SYS(SERIF_B, 90), (226, 186, 96, 255)); save(im, 'door_gold.png')

def lino():   # 2x2 checker of 0.3 m linoleum tiles (tile = 0.6 m), slight mottling
    S = 512; im = Image.new('RGB', (S, S)); d = ImageDraw.Draw(im); r = random.Random(5)
    for i in range(2):
        for j in range(2):
            c = (118, 40, 34) if (i + j) % 2 else (214, 204, 182)
            d.rectangle([i * S // 2, j * S // 2, (i + 1) * S // 2 - 1, (j + 1) * S // 2 - 1], fill=c)
    for k in range(900):
        x, y = r.randrange(S), r.randrange(S); v = r.randint(-14, 14); p = im.getpixel((x, y)); d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=tuple(max(0, min(255, c + v)) for c in p))
    im = im.filter(ImageFilter.GaussianBlur(1.2)); d = ImageDraw.Draw(im)
    d.line([(0, S // 2), (S, S // 2)], fill=(60, 50, 44), width=2); d.line([(S // 2, 0), (S // 2, S)], fill=(60, 50, 44), width=2)
    d.line([(0, 0), (S, 0)], fill=(60, 50, 44), width=2); d.line([(0, 0), (0, S)], fill=(60, 50, 44), width=2)
    save(im, 'lino.png')

for fn in (lino, bank_sign, vault_plate, deposit, logo_band, rack_labels, clock, radius_ring, calendar, pen_box, ledger, door_sign, door_glass): fn()
print(sorted(os.listdir(OUT)))
