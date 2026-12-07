# In-world printed graphics for video_006 (textures for 3D props): box front/back, Prohibition poster, store sign, calendar pages.
# Text + pictograms so the story reads with the sound off.
import os, sys, math, skia
ROOT = os.environ.get("VIDEO_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = ROOT + "/assets/labels"; os.makedirs(OUT, exist_ok=True)
FD = "/usr/share/fonts/truetype/dejavu/"
POP = os.path.join(ROOT, "..", "..", "pipeline", "fonts", "Poppins-ExtraBold.ttf")
def tf(path): return skia.Typeface.MakeFromFile(path)
SERIF = tf(FD + "DejaVuSerif-Bold.ttf"); SANS = tf(POP) or tf(FD + "DejaVuSans-Bold.ttf"); COND = tf(FD + "DejaVuSansCondensed-Bold.ttf")
INK = skia.Color(40, 26, 30)
def P(col, style='fill', w=1):
    p = skia.Paint(AntiAlias=True, Color=col)
    if style == 'stroke': p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w); p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    return p
def text(c, s, x, y, size, col, face=SANS, center=True, maxw=None):
    f = skia.Font(face, size)
    w = f.measureText(s)
    if maxw and w > maxw: f = skia.Font(face, size * maxw / w); w = maxw
    c.drawString(s, x - (w / 2 if center else 0), y, f, P(col))
def C(h, a=255): h = h.lstrip('#'); return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)

def grapes(c, x, y, r=26):
    for dx, dy in ((-1, 0), (0, 0), (1, 0), (-0.5, 0.85), (0.5, 0.85), (0, 1.7), (-1.5, -0.85), (1.5, -0.85)):
        cx, cy = x + dx * r * 1.05, y + dy * r * 1.05
        c.drawCircle(cx, cy, r, P(C('#6a2a78'))); c.drawCircle(cx, cy, r, P(INK, 'stroke', 4)); c.drawCircle(cx - r * 0.35, cy - r * 0.35, r * 0.25, P(C('#b07acb')))
    c.drawLine(x, y - r * 1.9, x + r * 0.4, y - r * 3.0, P(C('#3a7a2a'), 'stroke', 10))
    leaf = skia.Path(); leaf.moveTo(x + r * 0.3, y - r * 2.5); leaf.quadTo(x + r * 2.2, y - r * 3.8, x + r * 2.6, y - r * 2.0); leaf.quadTo(x + r * 1.4, y - r * 1.6, x + r * 0.3, y - r * 2.5)
    c.drawPath(leaf, P(C('#4a8a34'))); c.drawPath(leaf, P(INK, 'stroke', 4))

def brick_icon(c, x, y, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.drawRect(skia.Rect(-60, -30, 60, 30), P(C('#5b1f6e'))); c.drawRect(skia.Rect(-60, -30, 60, 30), P(INK, 'stroke', 6))
    top = skia.Path(); top.addPoly([(-60, -30), (-40, -48), (80, -48), (60, -30)], True); c.drawPath(top, P(C('#7a3a90'))); c.drawPath(top, P(INK, 'stroke', 6))
    c.restore()
def jug_icon(c, x, y, s=1.0, fill='#9ac8e0'):
    c.save(); c.translate(x, y); c.scale(s, s)
    j = skia.Path(); j.moveTo(-50, 60); j.lineTo(-56, -10); j.quadTo(-54, -44, -22, -52); j.lineTo(-20, -80); j.lineTo(20, -80); j.lineTo(22, -52); j.quadTo(54, -44, 56, -10); j.lineTo(50, 60); j.close()
    c.drawPath(j, P(C(fill))); c.drawPath(j, P(INK, 'stroke', 6)); c.restore()
def cupboard_icon(c, x, y, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.drawRect(skia.Rect(-55, -70, 55, 70), P(C('#3a2a22'))); c.drawRect(skia.Rect(-55, -70, 55, 70), P(INK, 'stroke', 6))
    c.drawLine(0, -70, 0, 70, P(INK, 'stroke', 5)); c.drawCircle(-10, 0, 6, P(C('#e3b43c'))); c.drawCircle(10, 0, 6, P(C('#e3b43c'))); c.restore()
def glass_icon(c, x, y, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    g = skia.Path(); g.moveTo(-40, -60); g.lineTo(40, -60); g.quadTo(44, 0, 0, 10); g.quadTo(-44, 0, -40, -60); g.close()
    c.drawPath(g, P(C('#7a0f2a'))); c.drawPath(g, P(INK, 'stroke', 6)); c.drawLine(0, 10, 0, 60, P(INK, 'stroke', 8)); c.drawLine(-28, 62, 28, 62, P(INK, 'stroke', 8)); c.restore()
def arrow(c, x, y, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s); a = skia.Path(); a.addPoly([(-30, -10), (10, -10), (10, -24), (34, 0), (10, 24), (10, 10), (-30, 10)], True)
    c.drawPath(a, P(INK)); c.restore()

def save(surf, name): surf.makeImageSnapshot().save(f"{OUT}/{name}.png", skia.kPNG); print("label", name)

def box_front():
    W, H = 1024, 768; s = skia.Surface(W, H); c = s.getCanvas(); c.clear(C('#d9b77c'))
    for k in range(0, W, 9): c.drawLine(k, 0, k, H, P(C('#cfa96c', 90), 'stroke', 2))      # cardboard fibre
    c.drawRect(skia.Rect(40, 40, W - 40, H - 40), P(C('#5b1f6e'), 'stroke', 18))
    c.drawRect(skia.Rect(70, 70, W - 70, 250), P(C('#5b1f6e')))
    text(c, "GRAPE BRICK", W / 2, 205, 128, C('#f6e7b8'), SERIF, maxw=W - 180)
    grapes(c, 250, 470, 44)
    text(c, "100% GRAPE", 640, 430, 82, C('#5b1f6e'), SANS)
    text(c, "NO ALCOHOL", 640, 540, 82, C('#a8261c'), SANS)
    text(c, "1 BRICK  =  1 GALLON", W / 2, 690, 52, INK, SANS)
    save(s, "box_front")

def box_back():
    W, H = 1024, 1024; s = skia.Surface(W, H); c = s.getCanvas(); c.clear(C('#d9b77c'))
    for k in range(0, W, 9): c.drawLine(k, 0, k, H, P(C('#cfa96c', 90), 'stroke', 2))
    c.drawRect(skia.Rect(30, 30, W - 30, H - 30), P(C('#a8261c'), 'stroke', 16))
    tri = skia.Path(); tri.addPoly([(150, 190), (210, 80), (270, 190)], True); c.drawPath(tri, P(C('#e3b43c'))); c.drawPath(tri, P(INK, 'stroke', 7))
    text(c, "!", 210, 178, 90, INK, SANS)
    text(c, "WARNING", 600, 175, 150, C('#a8261c'), SANS, maxw=640)
    lines = ["After dissolving this brick in a", "gallon of water, DO NOT leave the", "jug in a dark cupboard for 20 days,", "because then it would turn into"]
    for i, l in enumerate(lines): text(c, l, W / 2, 285 + i * 66, 56, INK, COND, maxw=W - 120)
    text(c, "WINE.", W / 2, 600, 120, C('#7a0f2a'), SERIF)
    # pictogram row: brick + jug -> cupboard x20 -> wine
    y = 790
    brick_icon(c, 120, y, 0.85); text(c, "+", 215, y + 25, 80, INK); jug_icon(c, 300, y + 5, 0.95)
    arrow(c, 405, y, 1.2); cupboard_icon(c, 510, y + 5, 0.95)
    c.drawCircle(600, y - 60, 40, P(C('#f6efe0'))); c.drawCircle(600, y - 60, 40, P(INK, 'stroke', 5)); text(c, "20", 600, y - 44, 44, C('#a8261c'))
    arrow(c, 690, y, 1.2); glass_icon(c, 800, y, 1.05)
    text(c, "= WINE?!", 800, y + 150, 46, C("#7a0f2a"), SANS)
    save(s, "box_back")

def poster():
    W, H = 768, 1024; s = skia.Surface(W, H); c = s.getCanvas(); c.clear(C('#efe2c0'))
    for k in range(0, H, 7): c.drawLine(0, k, W, k, P(C('#e3d3ac', 120), 'stroke', 2))
    c.drawRect(skia.Rect(24, 24, W - 24, H - 24), P(INK, 'stroke', 12))
    text(c, "BY ORDER OF THE LAW", W / 2, 110, 46, INK, SERIF, maxw=W - 100)
    text(c, "PROHIBITION", W / 2, 230, 118, C('#a8261c'), SERIF, maxw=W - 70)
    # bottle with a big red X
    c.save(); c.translate(W / 2, 560)
    b = skia.Path(); b.addRoundRect(skia.Rect(-70, -120, 70, 200), 30, 30); b.addRect(skia.Rect(-26, -230, 26, -110))
    c.drawPath(b, P(C('#2e5a2a'))); c.drawPath(b, P(INK, 'stroke', 8)); c.drawRect(skia.Rect(-60, -10, 60, 90), P(C('#efe6cf')))
    c.drawLine(-190, -230, 190, 230, P(C('#c41e1e'), 'stroke', 42)); c.drawLine(190, -230, -190, 230, P(C('#c41e1e'), 'stroke', 42)); c.restore()
    text(c, "ALCOHOL IS ILLEGAL", W / 2, 870, 64, INK, SANS, maxw=W - 90)
    text(c, "SELL ONE BOTTLE = PRISON", W / 2, 950, 44, C('#a8261c'), SANS, maxw=W - 90)
    save(s, "poster")

def sign():
    W, H = 1600, 360; s = skia.Surface(W, H); c = s.getCanvas(); c.clear(C('#f1e4c0'))
    c.drawRect(skia.Rect(14, 14, W - 14, H - 14), P(C('#2f5a3a'), 'stroke', 22))
    text(c, "GROCERY", W / 2, 220, 190, C('#2f5a3a'), SERIF)
    text(c, "GRAPE BRICKS SOLD HERE", W / 2, 315, 62, C('#5b1f6e'), SANS)
    save(s, "sign")

def calendar():
    os.makedirs(f"{OUT}/calendar", exist_ok=True)
    for d in range(1, 21):
        W, H = 512, 640; s = skia.Surface(W, H); c = s.getCanvas(); c.clear(C('#f6f0e0'))
        c.drawRect(skia.Rect(0, 0, W, 150), P(C('#a8261c'))); text(c, "DAY", W / 2, 115, 96, C('#f6f0e0'), SANS)
        text(c, str(d), W / 2, 520, 330, INK if d < 20 else C('#7a0f2a'), SANS)
        c.drawRect(skia.Rect(4, 4, W - 4, H - 4), P(INK, 'stroke', 8))
        s.makeImageSnapshot().save(f"{OUT}/calendar/{d:04d}.png", skia.kPNG)
    print("label calendar")

if __name__ == "__main__":
    box_front(); box_back(); poster(); sign(); calendar()
