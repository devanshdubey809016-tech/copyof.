"""video_006 textures (PIL, deterministic): ship name boards, draft marks (metres), hatch numbers, lifebuoy text, portholes,
plastic bottle label. Writes into tex/."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'tex'); os.makedirs(OUT, exist_ok=True)
SANS_B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F = lambda s: ImageFont.truetype(SANS_B, s)

def text_strip(name, text, w, h, size, color=(236, 236, 230, 255), bg=(0, 0, 0, 0), spacing=None):
    im = Image.new('RGBA', (w, h), bg); d = ImageDraw.Draw(im); f = F(size)
    if spacing:
        x = 0; widths = [d.textlength(c, font=f) for c in text]; tot = sum(widths) + spacing * (len(text) - 1); x = (w - tot) / 2
        for c, cw in zip(text, widths): d.text((x, h / 2), c, font=f, fill=color, anchor='lm'); x += cw + spacing
    else:
        d.text((w / 2, h / 2), text, font=f, fill=color, anchor='mm')
    im.save(os.path.join(OUT, name)); return im

text_strip('name_bow.png', 'CORAL MERIDIAN', 2048, 256, 170, spacing=18)
text_strip('name_stern.png', 'CORAL MERIDIAN  ·  MONROVIA', 2048, 200, 120, spacing=8)
for nm, t in (('name_b.png', 'NORDIC BAY'), ('name_c.png', 'ATLAS PIONEER'), ('name_d.png', 'SANTA LUCIA')):
    text_strip(nm, t, 1536, 256, 170, spacing=14)
# draft marks: metres on the stem, 0.1 m tall digits every 0.2 m (here: numbers at whole metres + tick marks), covering keel..deck (11 m)
H = 2200; W = 220; im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); ppm = H / 11.0
for m in range(1, 11):
    y = H - m * ppm
    d.text((W / 2, y), f'{m}M', font=F(int(0.42 * ppm)), fill=(240, 240, 232, 255), anchor='mm')
    for k in (1, 2, 3, 4):
        yy = y - k * ppm * 0.2
        d.text((W / 2, yy), f'{m}', font=F(int(0.12 * ppm)), fill=(240, 240, 232, 255), anchor='mm') if k == 2 else d.rectangle([W / 2 - 18, yy - 3, W / 2 + 18, yy + 3], fill=(240, 240, 232, 255))
im.save(os.path.join(OUT, 'draft_marks.png'))
for i in range(1, 6):
    text_strip(f'hatch_{i}.png', str(i), 256, 256, 200, color=(240, 240, 232, 255))
text_strip('lifebuoy.png', 'CORAL MERIDIAN', 512, 64, 40, color=(30, 30, 34, 255), bg=(232, 232, 226, 255))
# plastic bottle label (generic, no brand)
im = Image.new('RGB', (512, 160), (40, 120, 190)); d = ImageDraw.Draw(im)
d.rectangle([0, 50, 512, 110], fill=(235, 240, 245)); d.text((256, 80), 'SPRING WATER', font=F(34), fill=(30, 80, 140), anchor='mm')
im.save(os.path.join(OUT, 'bottle_label.png'))
print('textures ->', OUT)
