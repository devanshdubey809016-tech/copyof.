"""video_002 story textures (PIL): logbook pages + handwritten words, moth, tape, chalkboard writing, name plates, relay tags,
old letter page (1878), museum plaque, wall clock face, paper tape. Writes into tex/. Re-run is deterministic."""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'tex'); os.makedirs(OUT, exist_ok=True)
F = lambda n, s: ImageFont.truetype(os.path.join(HERE, 'fonts', n), s)
SYS = lambda n, s: ImageFont.truetype(n, s)
HAND = 'Caveat[wght].ttf'; HAND2 = 'ReenieBeanie.ttf'; TYPE = 'SpecialElite-Regular.ttf'
SERIF_B = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'; SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
SANS_B = '/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'
rnd = random.Random(1947)
PENCIL = (58, 56, 62, 255)


def paper(w, h, base=(236, 228, 205), seed=1, grain=10, age=0.0):
    r = random.Random(seed); im = Image.new('RGB', (w, h), base); px = im.load()
    noise = Image.effect_noise((w // 4, h // 4), grain).resize((w, h), Image.BILINEAR)
    im = ImageChops.add(im, Image.merge('RGB', [noise] * 3), scale=1.0, offset=-128)
    im = Image.blend(Image.new('RGB', (w, h), base), im, 0.25)
    if age > 0:   # darker edges, foxing spots
        vg = Image.new('L', (w, h), 0); d = ImageDraw.Draw(vg)
        for i in range(40):
            d.rectangle([i * w // 160, i * h // 160, w - 1 - i * w // 160, h - 1 - i * h // 160], outline=int(255 * (1 - i / 40) * age))
        vg = vg.filter(ImageFilter.GaussianBlur(w // 60)); im = Image.composite(Image.new('RGB', (w, h), (150, 118, 70)), im, vg.point(lambda v: v // 2))
        d = ImageDraw.Draw(im)
        for i in range(int(25 * age)):
            x, y, rr = r.randrange(w), r.randrange(h), r.randrange(3, 14)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(190, 160, 110))
        im = im.filter(ImageFilter.GaussianBlur(0.6))
    return im


def hand_text(d, xy, text, size, font=HAND, fill=PENCIL, jitter=1.5, seed=0):
    r = random.Random(seed); f = F(font, size); x, y = xy
    for ch in text:
        d.text((x + r.uniform(-jitter, jitter) * 0.3, y + r.uniform(-jitter, jitter)), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f)
    return x


def logbook():
    W, H = 1400, 2000      # one page, 0.20 x 0.286 m
    for side in ('left', 'right'):
        im = paper(W, H, (238, 232, 212), seed=3 if side == 'left' else 4, age=0.25); d = ImageDraw.Draw(im)
        for i in range(30):   # ruled lines + time column
            y = 230 + i * 58; d.line([(40, y), (W - 40, y)], fill=(150, 175, 200), width=2)
        d.line([(200, 120), (200, H - 60)], fill=(205, 120, 120), width=3)
        if side == 'left':
            d.text((W // 2 - 60, 90), '9/9', font=F(HAND, 92), fill=PENCIL)
            rows = [('0800', 'Arctan started'), ('1000', '"  stopped - arctan v'), ('', '13" sc (032) MP-MC  1.2700 9.037 847 025'),
                    ('', '      (033) PRO 2   2.130476415'), ('', 'Relays 6-2 in 033 failed special speed test'), ('', 'in relay  "10.000 test.'),
                    ('1100', 'Started Cosine Tape (Sine check)'), ('', ''), ('', '')]
        else:
            rows = [('1525', 'Started Mult + Adder Test.'), ('', ''), ('1545', 'Relay #70 Panel F'), ('', '(moth) in relay.'), ('', ''), ('', ''), ('', ''), ('', '')]
        for i, (tm, tx) in enumerate(rows):
            y = 230 + i * 58 * 2 - 70
            if tm: hand_text(d, (60, y), tm, 66, seed=i)
            if tx: hand_text(d, (230, y), tx, 66, seed=10 + i)
        im.save(os.path.join(OUT, f'log_{side}.png'))
    # "First actual case of bug being found." as separate word decals (written on in the shot)
    words = ['First', 'actual', 'case', 'of', 'bug', 'being', 'found.']
    for i, w in enumerate(words):
        f = F(HAND, 70); tw = int(ImageDraw.Draw(Image.new('L', (1, 1))).textlength(w, font=f)) + 24
        im = Image.new('RGBA', (tw, 110), (0, 0, 0, 0)); d = ImageDraw.Draw(im); hand_text(d, (10, 4), w, 70, seed=40 + i)
        im.save(os.path.join(OUT, f'word_{i}_{w.strip(".")}.png'))
    # cloth cover
    cv = Image.new('RGB', (512, 512), (36, 52, 44)); n = Image.effect_noise((512, 512), 18).convert('RGB')
    Image.blend(cv, ImageChops.multiply(cv, n.point(lambda v: 150 + v // 3)), 0.7).save(os.path.join(OUT, 'log_cover.png'))


def moth():
    W = 1024; S = 470; c = W // 2
    def smooth_poly(ctrl, n=24):   # closed Catmull-Rom through control points
        out = []; m = len(ctrl)
        for k in range(m):
            p0, p1, p2, p3 = ctrl[k - 1], ctrl[k], ctrl[(k + 1) % m], ctrl[(k + 2) % m]
            for t in [q / n for q in range(n)]:
                t2, t3 = t * t, t * t * t
                out.append(tuple(0.5 * ((2 * p1[a]) + (-p0[a] + p2[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t2 + (-p0[a] + 3 * p1[a] - 3 * p2[a] + p3[a]) * t3) for a in (0, 1)))
        return out
    fore = [(0.05, -0.16), (0.45, -0.34), (0.86, -0.40), (0.92, -0.30), (0.78, 0.02), (0.40, 0.10), (0.08, 0.06)]
    hind = [(0.06, 0.02), (0.40, 0.06), (0.62, 0.20), (0.52, 0.44), (0.24, 0.46), (0.06, 0.30)]
    P = lambda pts, sx: [(c + sx * x * S, c + y * S) for x, y in smooth_poly(pts)]
    rgb = Image.new('RGB', (W, W), (0, 0, 0)); a = Image.new('L', (W, W), 0); d = ImageDraw.Draw(rgb); da = ImageDraw.Draw(a)
    for sx in (-1, 1):
        d.polygon(P(hind, sx), fill=(158, 132, 98)); da.polygon(P(hind, sx), fill=255)
        d.polygon(P(fore, sx), fill=(122, 96, 68)); da.polygon(P(fore, sx), fill=255)
        for k in range(6):    # veins radiating from the wing root
            ang = -0.55 + k * 0.17; d.line([(c + sx * 0.06 * S, c - 0.08 * S), (c + sx * (0.06 + 0.8 * math.cos(ang)) * S, c + (-0.08 + 0.8 * math.sin(ang) * 0.55) * S)], fill=(96, 74, 52), width=3)
        d.line([(c + sx * 0.82 * S, c - 0.33 * S), (c + sx * 0.76 * S, c + 0.0 * S)], fill=(84, 64, 44), width=10)   # dark fringe band
        d.ellipse([c + sx * 0.42 * S - 20, c - 0.16 * S - 20, c + sx * 0.42 * S + 20, c - 0.16 * S + 20], fill=(70, 52, 36))   # wing spot
    tex = Image.effect_noise((W, W), 45).filter(ImageFilter.GaussianBlur(1.2))
    rgb = ImageChops.multiply(rgb, Image.merge('RGB', [tex.point(lambda v: 150 + v // 3)] * 3)); d = ImageDraw.Draw(rgb)
    body = [c - 0.05 * S, c - 0.22 * S, c + 0.05 * S, c + 0.36 * S]; head = [c - 0.055 * S, c - 0.33 * S, c + 0.055 * S, c - 0.2 * S]
    d.ellipse(body, fill=(86, 66, 46)); d.ellipse(head, fill=(70, 52, 36)); da.ellipse(body, fill=255); da.ellipse(head, fill=255)
    for k in range(6):   # body segments
        y = c + (-0.12 + k * 0.08) * S; d.line([(c - 0.045 * S, y), (c + 0.045 * S, y)], fill=(62, 46, 32), width=3)
    for sx in (-1, 1):
        pts = [(c + sx * 0.02 * S, c - 0.31 * S), (c + sx * 0.14 * S, c - 0.52 * S), (c + sx * 0.30 * S, c - 0.62 * S)]
        d.line(pts, fill=(64, 48, 34), width=6); da.line(pts, fill=255, width=6)
    rgb.putalpha(a.filter(ImageFilter.GaussianBlur(0.9))); rgb.save(os.path.join(OUT, 'moth.png'))


def tape():
    W, H = 900, 300; im = Image.new('RGBA', (W, H), (240, 232, 200, 120)); d = ImageDraw.Draw(im)
    r = random.Random(5)
    for x in range(0, W, 6):   # ragged torn ends
        for (y0, sgn) in ((0, 1), (H, -1)):
            pass
    for y in range(H):
        for side, x0 in (('l', 0), ('r', W)):
            depth = int(8 + 10 * abs(math.sin(y * 0.21 + (3 if side == 'r' else 0))) + r.randint(0, 5))
            if side == 'l': d.line([(0, y), (depth, y)], fill=(0, 0, 0, 0))
            else: d.line([(W - depth, y), (W, y)], fill=(0, 0, 0, 0))
    d.rectangle([0, 0, W, 6], fill=(220, 210, 170, 160)); d.rectangle([0, H - 6, W, H], fill=(220, 210, 170, 160))
    im.save(os.path.join(OUT, 'tape.png'))


def chalkboard():
    W, H = 2400, 1200; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); ch = (232, 232, 222, 220)
    hand_text(d, (120, 80), 'SEPT. 9, 1947', 150, font=HAND, fill=ch, seed=1)
    hand_text(d, (120, 260), 'Test run: Sine / Cosine check', 110, font=HAND, fill=ch, seed=2)
    hand_text(d, (120, 430), 'sin²x + cos²x = 1', 120, font=HAND, fill=ch, seed=3)
    hand_text(d, (1300, 430), 'tan x = sin x / cos x', 100, font=HAND, fill=ch, seed=4)
    hand_text(d, (120, 640), 'Panels A–F : relay check', 100, font=HAND, fill=ch, seed=5)
    hand_text(d, (120, 820), 'Multiply  ~ 0.75 s', 100, font=HAND, fill=ch, seed=6)
    d.line([(100, 230), (1300, 236)], fill=ch, width=8)
    im = im.filter(ImageFilter.GaussianBlur(1.2)); im.save(os.path.join(OUT, 'chalk.png'))


def plate(name, text, size=(1200, 300), fill=(176, 140, 72), ink=(40, 30, 18), font=SERIF_B, fs=170, sub=None):
    im = Image.new('RGB', size, fill); d = ImageDraw.Draw(im); n = Image.effect_noise(size, 22).convert('RGB')
    im = ImageChops.multiply(im, n.point(lambda v: 205 + v // 6)); d = ImageDraw.Draw(im)
    d.rectangle([12, 12, size[0] - 13, size[1] - 13], outline=ink, width=8)
    f = SYS(font, fs); tw = d.textlength(text, font=f); y = (size[1] - fs) // 2 - (fs // 4 if sub else 0)
    d.text(((size[0] - tw) / 2, y), text, font=f, fill=ink)
    if sub:
        fs2 = int(fs * 0.24); f2 = SYS(SERIF, fs2); tw2 = d.textlength(sub, font=f2); d.text(((size[0] - tw2) / 2, y + fs * 1.05), sub, font=f2, fill=ink)
    for x in (40, size[0] - 40):
        d.ellipse([x - 12, size[1] // 2 - 12, x + 12, size[1] // 2 + 12], fill=(120, 96, 50))
    im.save(os.path.join(OUT, name))


def tags():
    for t in tuple(str(n) for n in range(61, 82)) + tuple('ABCDEFGHIJK'):
        im = Image.new('RGB', (200, 120), (226, 220, 200)); d = ImageDraw.Draw(im); f = SYS(SERIF_B, 84)
        tw = d.textlength(t, font=f); d.text(((200 - tw) / 2, 10), t, font=f, fill=(30, 26, 22)); d.rectangle([3, 3, 196, 116], outline=(60, 50, 40), width=5)
        im.save(os.path.join(OUT, f'tag_{t}.png'))


def letter1878():
    W, H = 1500, 2000; im = paper(W, H, (226, 206, 160), seed=9, grain=14, age=0.9); d = ImageDraw.Draw(im); ink = (62, 42, 26, 255)
    hand_text(d, (W - 560, 110), 'Nov. 13th 1878', 70, font=HAND2, fill=ink, seed=1)
    lines = ['It has been just so in all of', 'my inventions. The first step is', 'an intuition, and comes with a', 'burst, then difficulties arise —',
             'this thing gives out and then', 'that "Bugs" — as such little', 'faults and difficulties are', 'called — show themselves ...']
    for i, l in enumerate(lines):
        hand_text(d, (120, 330 + i * 150), l, 92, font=HAND2, fill=ink, seed=20 + i, jitter=2.5)
    # underline "Bugs" (line 6)
    f = F(HAND2, 92); x0 = 120 + d.textlength('that "', font=f); x1 = x0 + d.textlength('Bugs', font=f)
    d.line([(x0, 330 + 5 * 150 + 100), (x1, 330 + 5 * 150 + 104)], fill=ink, width=6)
    im.save(os.path.join(OUT, 'letter_1878.png'))


def museum_plaque():
    W, H = 1400, 700; im = Image.new('RGB', (W, H), (24, 26, 30)); d = ImageDraw.Draw(im); wh = (236, 232, 222)
    d.text((70, 60), 'LOGBOOK PAGE', font=SYS(SERIF_B, 96), fill=wh)
    d.text((70, 190), 'Harvard Mark II  ·  September 9, 1947', font=SYS(SERIF, 54), fill=(205, 182, 120))
    d.line([(70, 285), (W - 70, 285)], fill=(120, 110, 90), width=3)
    for i, l in enumerate(['A moth found trapped in Relay #70, Panel F,', 'was taped into the operators\' log:', '"First actual case of bug being found."']):
        d.text((70, 330 + i * 92), l, font=SYS(SERIF, 52), fill=wh)
    im.save(os.path.join(OUT, 'museum_plaque.png'))
    im = Image.new('RGB', (2400, 500), (30, 33, 40)); d = ImageDraw.Draw(im)
    f = SYS(SERIF_B, 230); t = 'COMPUTING HISTORY'; tw = d.textlength(t, font=f); d.text(((2400 - tw) / 2, 120), t, font=f, fill=(196, 176, 128))
    im.save(os.path.join(OUT, 'museum_title.png'))


def clock_face():
    W = 1024; im = Image.new('RGB', (W, W), (240, 236, 224)); d = ImageDraw.Draw(im); c = W // 2
    d.ellipse([20, 20, W - 20, W - 20], outline=(30, 30, 30), width=18)
    f = SYS(SERIF_B, 110)
    for h in range(1, 13):
        a = math.radians(h * 30 - 90); x, y = c + 360 * math.cos(a), c + 360 * math.sin(a); t = str(h); tw = d.textlength(t, font=f)
        d.text((x - tw / 2, y - 66), t, font=f, fill=(25, 25, 25))
    for m in range(60):
        a = math.radians(m * 6 - 90); r0 = 455 if m % 5 else 430
        d.line([(c + r0 * math.cos(a), c + r0 * math.sin(a)), (c + 470 * math.cos(a), c + 470 * math.sin(a))], fill=(30, 30, 30), width=8 if m % 5 == 0 else 4)
    def hand(ang, L, wdt):
        a = math.radians(ang - 90); d.line([(c, c), (c + L * math.cos(a), c + L * math.sin(a))], fill=(15, 15, 15), width=wdt)
    hand(15.75 * 30 % 360, 230, 26); hand(45 * 6, 360, 16); d.ellipse([c - 26, c - 26, c + 26, c + 26], fill=(15, 15, 15))   # 3:45
    im.save(os.path.join(OUT, 'clock_345.png'))


def paper_tape():
    W, H = 2048, 256; im = Image.new('RGB', (W, H), (230, 222, 196)); d = ImageDraw.Draw(im); r = random.Random(7)
    for x in range(30, W, 40):
        d.ellipse([x - 5, H // 2 - 5, x + 5, H // 2 + 5], fill=(60, 55, 45))                       # sprocket holes
        for row in range(6):
            if r.random() < 0.45:
                y = 30 + row * 36 + (20 if row >= 3 else 0); d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=(45, 40, 32))
    im.save(os.path.join(OUT, 'paper_tape.png'))


def book_cover():
    im = Image.new('RGB', (512, 768), (92, 30, 24)); d = ImageDraw.Draw(im)
    d.rectangle([30, 30, 482, 738], outline=(190, 150, 80), width=6)
    f = SYS(SERIF_B, 54)
    for i, t in enumerate(['LETTERS', '& PAPERS', '1878']):
        tw = d.textlength(t, font=f); d.text(((512 - tw) / 2, 230 + i * 90), t, font=f, fill=(206, 168, 92))
    im.save(os.path.join(OUT, 'book_cover.png'))


def log_final():
    """Right page as it is today: moth taped beside the 1545 entry, note written below (museum display)."""
    pg = Image.open(os.path.join(OUT, 'log_right.png')).convert('RGBA'); W, H = pg.size
    m = Image.open(os.path.join(OUT, 'moth.png')).resize((300, 300), Image.LANCZOS)
    MX, MY = 1090, 420; pg.alpha_composite(m, (MX - 150, MY - 150))
    t = Image.open(os.path.join(OUT, 'tape.png')).resize((360, 110)); pg.alpha_composite(t, (MX - 180, MY - 55))
    x = 230
    for i, w in enumerate(['First', 'actual', 'case', 'of', 'bug', 'being', 'found.']):
        im = Image.open(os.path.join(OUT, f'word_{i}_{w.strip(".")}.png')); pg.alpha_composite(im, (x, WORD_Y - 20)); x += im.size[0] - 4
    pg.convert('RGB').save(os.path.join(OUT, 'log_right_final.png'))


WORD_Y = 230 + 4 * 58 * 2 - 70      # row 4 of the right page (below "(moth) in relay.")

if __name__ == '__main__':
    logbook(); moth(); tape(); chalkboard(); tags(); letter1878(); museum_plaque(); clock_face(); paper_tape(); book_cover()
    plate('plate_mark2.png', 'MARK II', fs=180, sub='HARVARD COMPUTATION LABORATORY')
    plate('plate_panel_f.png', 'PANEL  F', size=(900, 260), fs=150)
    log_final()
    print('textures:', len(os.listdir(OUT)))
