"""Signage / label / display textures for video_001 (PIL). Run once; outputs in tex/."""
import os
from PIL import Image, ImageDraw, ImageFont
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex'); os.makedirs(D, exist_ok=True)
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; FC = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
font = lambda sz, f=F: ImageFont.truetype(f, sz)
def ctext(d, xy, t, f, fill):
    b = d.textbbox((0, 0), t, font=f); d.text((xy[0] - (b[2] - b[0]) / 2 - b[0], xy[1] - (b[3] - b[1]) / 2 - b[1]), t, font=f, fill=fill)
# button faces 256x256 (engraved black glyph on steel-grey, used on the button cap; ring glow is separate geometry)
def button(name, draw):
    im = Image.new('RGB', (256, 256), (178, 180, 184)); d = ImageDraw.Draw(im); draw(d); im.save(f'{D}/btn_{name}.png')
for n in range(1, 13):
    button(str(n), lambda d, n=n: ctext(d, (128, 128), str(n), font(120), (25, 25, 28)))
def close_icon(d):   # ▶|◀  (doors closing)
    d.polygon([(40, 78), (40, 178), (112, 128)], fill=(25, 25, 28)); d.polygon([(216, 78), (216, 178), (144, 128)], fill=(25, 25, 28)); d.rectangle([123, 70, 133, 186], fill=(25, 25, 28))
def open_icon(d):    # ◀|▶
    d.polygon([(112, 78), (112, 178), (40, 128)], fill=(25, 25, 28)); d.polygon([(144, 78), (144, 178), (216, 128)], fill=(25, 25, 28)); d.rectangle([123, 70, 133, 186], fill=(25, 25, 28))
def bell(d):
    d.pieslice([70, 60, 186, 200], 180, 360, fill=(160, 30, 25)); d.rectangle([70, 128, 186, 168], fill=(160, 30, 25)); d.rectangle([56, 166, 200, 180], fill=(160, 30, 25)); d.ellipse([116, 182, 140, 206], fill=(160, 30, 25))
button('close', close_icon); button('open', open_icon); button('alarm', bell)
# fire-service key switch label plate
im = Image.new('RGB', (512, 256), (150, 18, 16)); d = ImageDraw.Draw(im); ctext(d, (256, 70), 'FIREFIGHTERS', font(60, FC), (250, 240, 220)); ctext(d, (256, 150), 'SERVICE', font(60, FC), (250, 240, 220))
ctext(d, (110, 215), 'OFF', font(34), (250, 240, 220)); ctext(d, (400, 215), 'ON', font(34), (250, 240, 220)); im.save(f'{D}/fire_label.png')
# floor display digits (red LED on black), 256x256 each, emissive
for n in range(1, 13):
    im = Image.new('RGB', (256, 256), (0, 0, 0)); d = ImageDraw.Draw(im); ctext(d, (128, 128), str(n), font(170, FC), (255, 60, 30)); im.save(f'{D}/floor_{n}.png')
im = Image.new('RGB', (256, 256), (0, 0, 0)); d = ImageDraw.Draw(im); d.polygon([(128, 40), (210, 150), (46, 150)], fill=(255, 60, 30)); im.save(f'{D}/arrow_up.png')
# modern lobby sign
im = Image.new('RGB', (1024, 256), (28, 30, 34)); d = ImageDraw.Draw(im); ctext(d, (512, 100), 'ELEVATORS', font(110, FC), (235, 235, 230)); ctext(d, (512, 200), 'FLOORS 1 — 12', font(50), (190, 190, 185)); im.save(f'{D}/sign_elevators.png')
# 1990 wall calendar (month grid) and accessibility notice
im = Image.new('RGB', (512, 720), (246, 242, 230)); d = ImageDraw.Draw(im)
d.rectangle([0, 0, 512, 330], fill=(70, 110, 150)); ctext(d, (256, 120), '1990', font(170), (250, 248, 240)); ctext(d, (256, 270), 'JULY', font(70), (250, 248, 240))
for r in range(5):
    for c in range(7):
        x, y = 30 + c * 66, 370 + r * 66; d.rectangle([x, y, x + 58, y + 58], outline=(120, 120, 120), width=2); n = r * 7 + c + 1
        if n <= 31: d.text((x + 8, y + 6), str(n), font=font(26), fill=(60, 60, 60))
d.ellipse([30 + 4 * 66 - 6, 370 + 3 * 66 - 6, 30 + 4 * 66 + 64, 370 + 3 * 66 + 64], outline=(200, 30, 30), width=6)   # the 26th circled
im.save(f'{D}/calendar_1990.png')
im = Image.new('RGB', (512, 640), (250, 250, 245)); d = ImageDraw.Draw(im); d.rectangle([0, 0, 512, 300], fill=(20, 70, 150))
cx, cy = 256, 150; w = (250, 250, 250)   # International Symbol of Access (public symbol), simplified
d.ellipse([cx - 22, cy - 105, cx + 18, cy - 65], fill=w); d.line([(cx - 5, cy - 55), (cx - 12, cy + 20)], fill=w, width=26); d.line([(cx - 12, cy + 20), (cx + 55, cy + 20)], fill=w, width=24)
d.line([(cx + 55, cy + 20), (cx + 80, cy + 85)], fill=w, width=22); d.line([(cx - 8, cy - 25), (cx + 45, cy - 25)], fill=w, width=18)
d.arc([cx - 95, cy - 40, cx + 45, cy + 100], 60, 300, fill=w, width=20)
ctext(d, (256, 370), 'ACCESSIBLE', font(62, FC), (20, 40, 90)); ctext(d, (256, 450), 'ELEVATOR', font(62, FC), (20, 40, 90)); ctext(d, (256, 560), 'DOORS HOLD OPEN', font(40), (60, 60, 60))
im.save(f'{D}/notice_access.png')
im = Image.new('RGB', (512, 160), (40, 28, 18)); d = ImageDraw.Draw(im); ctext(d, (256, 80), 'LIFTS', font(90, '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'), (215, 175, 90)); im.save(f'{D}/sign_lifts_1990.png')
# panel cutaway labels
im = Image.new('RGB', (512, 128), (230, 220, 40)); d = ImageDraw.Draw(im); ctext(d, (256, 64), 'DOOR CLOSE — N/C', font(52, FC), (20, 20, 20)); im.save(f'{D}/tag_nc.png')
print('ok', len(os.listdir(D)))
