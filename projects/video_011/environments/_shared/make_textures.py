"""video_011 generated textures (sign, graffiti, posters, tiles). python3 make_textures.py -> tex/*.png"""
import os, random
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(HERE, 'tex'); os.makedirs(T, exist_ok=True)
def font(sz):
    for p in ('/usr/share/fonts/truetype/montserrat/Montserrat-ExtraBold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()
# lit sign band: CORNER STOP 24
im = Image.new('RGB', (1600, 320), (14, 60, 38)); d = ImageDraw.Draw(im)
d.rectangle((16, 16, 1584, 304), outline=(250, 230, 120), width=10); sz = 190
while True:
    f = font(sz); tw = d.textlength('CORNER STOP', font=f)
    if tw <= 1120 or sz < 60: break
    sz -= 6
d.text((40 + (1160 - tw) / 2, 160 - sz * 0.62), 'CORNER STOP', font=f, fill=(255, 245, 210))
d.rounded_rectangle((1230, 60, 1560, 260), 30, fill=(230, 60, 50)); f2 = font(150); d.text((1260, 82), '24', font=f2, fill=(255, 255, 255)); im.save(os.path.join(T, 'sign.png'))
# graffiti tags on transparent-ish dark brick colour (opaque png, used on a thin plane)
rnd = random.Random(4); im = Image.new('RGBA', (1024, 512), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
for col in ((255, 60, 120), (40, 220, 255), (255, 220, 40), (150, 255, 80)):
    x, y = rnd.randint(60, 300), rnd.randint(80, 360)
    for k in range(7):
        pts = [(x + rnd.randint(-40, 140) + 110 * j, y + rnd.randint(-70, 70)) for j in range(5)]; d.line(pts, fill=col + (255,), width=rnd.randint(14, 26), joint='curve')
im.save(os.path.join(T, 'graffiti.png'))
# OPEN poster / generic product label strip
im = Image.new('RGB', (512, 256), (240, 240, 230)); d = ImageDraw.Draw(im); d.rectangle((0, 0, 511, 255), outline=(200, 40, 40), width=14); d.text((70, 60), 'OPEN', font=font(130), fill=(200, 40, 40)); im.save(os.path.join(T, 'open.png'))
# station tile + clock face
im = Image.new('RGB', (256, 256), (222, 228, 222)); d = ImageDraw.Draw(im); d.rectangle((0, 0, 255, 255), outline=(150, 160, 150), width=4); im.save(os.path.join(T, 'tile.png'))
im = Image.new('RGB', (512, 512), (245, 245, 240)); d = ImageDraw.Draw(im); d.ellipse((8, 8, 504, 504), outline=(20, 20, 20), width=14)
import math
for h in range(12):
    a = math.radians(h * 30); d.line((256 + 205 * math.sin(a), 256 - 205 * math.cos(a), 256 + 235 * math.sin(a), 256 - 235 * math.cos(a)), fill=(20, 20, 20), width=12)
im.save(os.path.join(T, 'clockface.png'))
