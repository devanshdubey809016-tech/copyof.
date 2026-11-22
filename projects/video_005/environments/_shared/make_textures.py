"""video_005 textures: sky domes (day, dusk), danger sign, tally board (40 marks), lekgapho wall band, energiser label.
python3 make_textures.py -> tex/*.png (deterministic)."""
import os, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex'); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(5)
def fbm(w, h, oct=5, seed=0, sx=1.0, sy=1.0):
    r = np.random.default_rng(seed); acc = np.zeros((h, w)); amp = 1.0; tot = 0
    for o in range(oct):
        gw, gh = int(4 * sx * 2 ** o) + 1, int(4 * sy * 2 ** o) + 1
        g = r.random((gh, gw)); g[:, -1] = g[:, 0]   # wrap horizontally
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        acc += amp * np.asarray(im) / 255.0; tot += amp; amp *= 0.5
    return acc / tot
def sky(name, zen, mid, hor, sun_u, sun_col, sun_glow, cloud_col, cloud_amt, low_haze):
    W, H = 2048, 512   # u: azimuth 0..1, v: 0 (horizon) .. 1 (zenith) (dome UVs are remapped to this in build scripts)
    v = np.linspace(0, 1, H)[:, None]; u = np.linspace(0, 1, W)[None, :]
    def lerp3(a, b, t): return np.array(a)[None, None, :] * (1 - t[..., None]) + np.array(b)[None, None, :] * t[..., None]
    t1 = np.clip(v / 0.25, 0, 1) ** 0.8; t2 = np.clip((v - 0.25) / 0.75, 0, 1) ** 0.9
    col = np.where((v < 0.25)[..., None], lerp3(hor, mid, np.broadcast_to(t1, (H, W))), lerp3(mid, zen, np.broadcast_to(t2, (H, W))))
    du = np.minimum(np.abs(u - sun_u), 1 - np.abs(u - sun_u)); g = np.exp(-(du * 7) ** 2 - (v * 3.5) ** 2) * sun_glow
    col = col + g[..., None] * np.array(sun_col)[None, None, :]
    c = fbm(W, H, 6, 11, 3.0, 1.0); band = np.exp(-((v - 0.32) / 0.16) ** 2)
    cl = np.clip((c - 0.52) * 4.0, 0, 1) * band * cloud_amt
    col = col * (1 - cl[..., None] * 0.6) + np.array(cloud_col)[None, None, :] * cl[..., None] * 0.6
    haze = np.exp(-(v / low_haze) ** 2)[..., None]; col = col * (1 - haze * 0.35) + np.array(hor)[None, None, :] * haze * 0.35
    img = (np.clip(col, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
    Image.fromarray(img[::-1]).save(os.path.join(OUT, name))   # row 0 = zenith (top of image)
sky('sky_day.png', zen=(0.10, 0.25, 0.62), mid=(0.32, 0.52, 0.82), hor=(0.78, 0.80, 0.82), sun_u=0.62, sun_col=(0.6, 0.5, 0.3), sun_glow=0.25, cloud_col=(1.0, 0.98, 0.95), cloud_amt=0.8, low_haze=0.08)
sky('sky_dusk.png', zen=(0.10, 0.10, 0.30), mid=(0.45, 0.30, 0.45), hor=(1.00, 0.55, 0.22), sun_u=0.55, sun_col=(1.0, 0.55, 0.15), sun_glow=1.0, cloud_col=(0.95, 0.45, 0.35), cloud_amt=0.9, low_haze=0.10)
def font(sz, bold=True):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()
# danger sign 512x320: yellow, black border, lightning bolt, text
im = Image.new('RGB', (512, 320), (236, 190, 22)); d = ImageDraw.Draw(im); d.rectangle((8, 8, 503, 311), outline=(15, 12, 10), width=10)
d.polygon([(70, 40), (40, 160), (78, 160), (52, 280), (130, 130), (90, 130), (120, 40)], fill=(15, 12, 10))
d.text((300, 110), 'DANGER', font=font(64), fill=(15, 12, 10), anchor='mm'); d.text((300, 200), 'ELECTRIC FENCE', font=font(40), fill=(15, 12, 10), anchor='mm')
im.save(os.path.join(OUT, 'danger_sign.png'))
# tally board 1024x512: dark weathered board with chalk tally of 40 (8 groups of 5) and '40'
W, H = 1024, 512; base = (fbm(W, H, 5, 3, 1.0, 4.0)[..., None] * np.array([38, 30, 24]) + np.array([30, 26, 22])).astype(np.uint8)
im = Image.fromarray(base); d = ImageDraw.Draw(im); r = np.random.default_rng(9)
def chalk_line(x0, y0, x1, y1, w=7):
    for k in range(5): j = r.normal(0, 1.4, 4); d.line((x0 + j[0], y0 + j[1], x1 + j[2], y1 + j[3]), fill=(int(225 - k * 8), int(222 - k * 8), 210), width=max(2, w - k))
for gi in range(8):
    gx = 60 + (gi % 4) * 175; gy = 60 + (gi // 4) * 200
    for i in range(4): x = gx + i * 30 + r.normal(0, 2); chalk_line(x, gy + r.normal(0, 3), x + r.normal(0, 4), gy + 140 + r.normal(0, 3))
    chalk_line(gx - 14, gy + 115, gx + 112, gy + 25)
d.text((880, 130), 'LOST', font=font(58), fill=(228, 226, 214), anchor='mm'); d.text((880, 300), '40', font=font(170), fill=(232, 230, 218), anchor='mm')
im = im.filter(ImageFilter.GaussianBlur(0.8)); im.save(os.path.join(OUT, 'tally_board.png'))
# lekgapho band 1024x128 (repeats around the hut): ochre/white/charcoal geometric pattern
im = Image.new('RGB', (1024, 128), (170, 100, 55)); d = ImageDraw.Draw(im)
d.rectangle((0, 0, 1024, 14), fill=(235, 225, 205)); d.rectangle((0, 114, 1024, 128), fill=(235, 225, 205))
for i in range(16):
    x = i * 64; d.polygon([(x, 100), (x + 32, 24), (x + 64, 100)], fill=(60, 45, 38)); d.polygon([(x + 14, 100), (x + 32, 56), (x + 50, 100)], fill=(235, 225, 205))
    d.ellipse((x + 26, 104, x + 38, 112), fill=(60, 45, 38))
im.save(os.path.join(OUT, 'lekgapho.png'))
# energiser label 256x160
im = Image.new('RGB', (256, 160), (40, 44, 48)); d = ImageDraw.Draw(im); d.rectangle((6, 6, 249, 153), outline=(200, 200, 200), width=3)
d.text((128, 50), 'FENCE', font=font(34), fill=(235, 235, 235), anchor='mm'); d.text((128, 98), 'ENERGISER', font=font(28), fill=(235, 190, 30), anchor='mm')
d.text((128, 136), '10 000 V', font=font(18), fill=(200, 200, 200), anchor='mm'); im.save(os.path.join(OUT, 'energiser_label.png'))
print('ok')
