# 2D cut-out character renderer (Skia) for the "2D characters in a lit 3D world" style.
# Units: head radius R = 100. Origin at the feet centre, +y downwards (Skia).
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.getcwd())          # project folder
PIPE = _os.path.dirname(_os.path.abspath(__file__))
_sys.path.insert(0, PIPE)
import skia, math, os, json
from dataclasses import dataclass, field

INK = skia.Color(53, 37, 44)
FRAME = None        # set by sprites.make_seq: frame index, drives automatic blinks
SEQ_SEED = 0
EYE_LOG = []        # (eyes actually drawn) per draw_character call, for QA
POSE_LOG = []       # (look, facing, ll, rl, lift, riding/seated) per draw_character call, for QA
INK_W = 10.0
WHITE = skia.Color(252, 248, 245)

def C(hexs, a=255):
    hexs = hexs.lstrip('#'); return skia.Color(int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16), a)

def P(color, style='fill', w=INK_W, cap='round'):
    p = skia.Paint(AntiAlias=True, Color=color)
    if style == 'stroke':
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w)
        p.setStrokeCap(skia.Paint.kRound_Cap if cap == 'round' else skia.Paint.kButt_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    return p

def ink(w=INK_W): return P(INK, 'stroke', w)

def shape(c, path, fill, outline=True, w=INK_W, shade=None):
    c.drawPath(path, P(fill))
    if shade is not None:            # soft cel band on one side, clipped to the shape
        c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
        c.drawPath(shade[0], P(shade[1])); c.restore()
    if outline: c.drawPath(path, ink(w))

def circle_path(x, y, r):
    p = skia.Path(); p.addCircle(x, y, r); return p

def oval_path(x, y, rx, ry):
    p = skia.Path(); p.addOval(skia.Rect(x - rx, y - ry, x + rx, y + ry)); return p

def poly(pts, close=True):
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    if close: p.close()
    return p

def smooth(pts, close=True):
    """Catmull-Rom through points -> cubic path."""
    p = skia.Path(); n = len(pts); p.moveTo(*pts[0])
    rng = range(n) if close else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if close or i > 0 else pts[i]
        p1 = pts[i]; p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if close or i + 2 < n else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        p.cubicTo(*c1, *c2, *p2)
    if close: p.close()
    return p

def dashed(c, path, color, w=3.5, on=9, off=7):
    p = P(color, 'stroke', w); p.setPathEffect(skia.DashPathEffect.Make([on, off], 0)); c.drawPath(path, p)

# --------------------------------------------------------------------------------------------
@dataclass
class Look:
    name: str
    robe: str = '#e9e2d0'          # main garment colour
    trim: str = '#2c3e6b'          # collar / hem trim
    belt: str = '#2c3e6b'
    robe_len: float = 0.85         # 0 = tunic to hips, 1 = to ankles
    armor: str = None              # lamellar colour or None
    armor_trim: str = '#c9a24a'
    cape: str = None
    hat: str = None                # 'lunjin','helmet_gen','helmet_sol','helmet_off','futou','straw','topknot','hood',None
    hat_col: str = '#2a2f45'
    plume: str = '#c8312b'
    beard: str = None              # 'zhuge','sima','long_white','stubble',None
    brows: str = 'normal'          # 'normal','thick','white'
    head_tint: str = None
    extras: list = field(default_factory=list)   # 'bandage_head','sling','patch'
    limb: float = 1.0              # limb thickness multiplier
    height: float = 1.0

@dataclass
class Pose:
    x: float = 0; y: float = 0     # body offset (units) – bob / hop
    lean: float = 0                # degrees, whole body
    head_tilt: float = 0
    look: float = 0.0              # -1..1 eye/face shift left/right
    look_y: float = 0.0
    eyes: str = 'dot'              # dot, closed, narrow, wide, shut_tight, cold, glow
    brows: str = 'neutral'         # neutral, raised, angry, worried, calm, furrow
    mouth: str = 'smile'           # smile, grin, flat, frown, o, shout, smirk, tight, wavy
    la: tuple = (112, 100)         # left arm: upper, lower angle (deg, 0 = pointing +x, 90 = down)
    ra: tuple = (68, 80)           # right arm
    ll: float = 95; rl: float = 85 # leg angles (deg, 90 = straight down)
    lk: float = 0; rk: float = 0   # knee bend
    llift: float = 0; rlift: float = 0   # foot lift (units) for walking toward/away from camera
    seated: bool = False
    riding: bool = False
    kneel: bool = False
    facing: str = 'front'          # front, back
    lprop: str = None; rprop: str = None
    prop_ang: float = 0
    sweat: int = 0
    steam: bool = False
    pale: float = 0.0              # 0..1 blue-white pallor
    squash: float = 1.0
    notes: float = -1              # music notes phase (-1 = none)
    blink: bool = False

# --------------------------------------------------------------------------------------------
R = 100.0
LEG = 150.0
TORSO = 185.0
HEADSCALE = 1.18

def limb(c, x0, y0, a1, a2, l1, l2, w):
    x1 = x0 + l1 * math.cos(math.radians(a1)); y1 = y0 + l1 * math.sin(math.radians(a1))
    x2 = x1 + l2 * math.cos(math.radians(a2)); y2 = y1 + l2 * math.sin(math.radians(a2))
    p = skia.Path(); p.moveTo(x0, y0); p.quadTo(x1, y1, x2, y2) if False else (p.lineTo(x1, y1), p.lineTo(x2, y2))
    c.drawPath(p, ink(w)); return (x2, y2), (x1, y1)

def draw_prop(c, kind, x, y, ang, look):
    c.save(); c.translate(x, y); c.rotate(ang)
    if kind == 'fan':          # crane-feather fan
        c.drawLine(0, 0, 0, -38, ink(9))
        fan = smooth([(0, -30), (-46, -75), (-50, -130), (-18, -168), (18, -168), (50, -130), (46, -75)])
        shape(c, fan, C('#f7f3ea'), shade=(oval_path(30, -110, 40, 80), C('#d9d2c4')))
        for k in (-28, -12, 4, 20, 34):
            c.drawLine(0, -40, k * 1.1, -150, P(C('#b9b0a0'), 'stroke', 3))
        c.drawPath(oval_path(0, -40, 10, 8), P(C('#7a4b2a'))); c.drawPath(oval_path(0, -40, 10, 8), ink(5))
    elif kind == 'spear':
        c.drawLine(0, 120, 0, -260, P(C('#6b4a2f'), 'stroke', 12)); c.drawLine(0, 120, 0, -260, ink(4))
        tip = poly([(0, -330), (16, -270), (0, -255), (-16, -270)]); shape(c, tip, C('#cfd6dc'), w=6)
        c.drawPath(oval_path(0, -250, 13, 9), P(C('#c8312b'))); c.drawPath(oval_path(0, -250, 13, 9), ink(5))
    elif kind == 'broom':
        c.drawLine(0, -120, 0, 150, P(C('#8a6a3e'), 'stroke', 11)); c.drawLine(0, -120, 0, 150, ink(4))
        b = poly([(-8, 140), (8, 140), (45, 235), (-45, 235)]); shape(c, b, C('#d9b860'), w=7)
        for k in range(-36, 40, 12): c.drawLine(k * 0.25, 150, k, 230, P(C('#a98a3c'), 'stroke', 3))
        c.drawLine(-14, 160, 14, 160, ink(6))
    elif kind == 'scroll':
        r = skia.Rect(-14, -60, 14, 40); shape(c, skia.Path().addRoundRect(r, 8, 8), C('#efe3c2'), w=6)
        for yy in (-60, 40): c.drawPath(oval_path(0, yy, 18, 7), P(C('#7a4b2a'))); c.drawPath(oval_path(0, yy, 18, 7), ink(5))
    elif kind == 'brush':
        c.drawLine(0, 10, 0, -70, P(C('#6b4a2f'), 'stroke', 8)); c.drawLine(0, -70, 0, -95, P(INK, 'stroke', 10))
    elif kind == 'crutch':
        c.drawLine(0, -10, 0, 210, P(C('#8a6a3e'), 'stroke', 12)); c.drawLine(0, -10, 0, 210, ink(4))
        c.drawLine(-30, -10, 30, -10, P(C('#8a6a3e'), 'stroke', 14)); c.drawLine(-30, -10, 30, -10, ink(4))
    elif kind == 'stick':
        c.drawLine(0, 20, 0, -80, P(C('#8a5a2e'), 'stroke', 10)); c.drawPath(circle_path(0, -82, 11), P(C('#c8312b'))); c.drawPath(circle_path(0, -82, 11), ink(5))
    elif kind == 'incense':
        c.drawLine(0, 0, 0, -70, P(C('#a0522d'), 'stroke', 5)); c.drawPath(circle_path(0, -72, 5), P(C('#ff9a3c')))
    elif kind == 'bow':
        p = skia.Path(); p.moveTo(0, -120); p.quadTo(70, 0, 0, 120); c.drawPath(p, P(C('#5a3b22'), 'stroke', 10)); c.drawPath(p, ink(3))
        c.drawLine(0, -120, -40, 0, P(C('#e8e0d0'), 'stroke', 2.5)); c.drawLine(-40, 0, 0, 120, P(C('#e8e0d0'), 'stroke', 2.5))
        c.drawLine(-40, 0, 110, 0, P(C('#6b4a2f'), 'stroke', 5)); shape(c, poly([(110, -8), (132, 0), (110, 8)]), C('#cfd6dc'), w=3)
    elif kind == 'banner_wei':
        c.drawLine(0, 140, 0, -520, P(C('#5a3b22'), 'stroke', 12)); c.drawLine(0, 140, 0, -520, ink(4))
        f = smooth([(4, -515), (90, -500), (190, -520), (185, -380), (95, -365), (4, -380)]); shape(c, f, C('#25407a'), w=7)
        dashed(c, poly([(14, -505), (176, -505)], False), C('#d9b45a'), 3)
        tf = skia.Typeface.MakeFromFile('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'); ft = skia.Font(tf, 90)
        c.drawString('魏', 52, -405, ft, P(C('#f3e7c8')))
    elif kind == 'banner':
        c.drawLine(0, 120, 0, -300, P(C('#5a3b22'), 'stroke', 12)); c.drawLine(0, 120, 0, -300, ink(4))
        f = poly([(4, -290), (150, -280), (140, -120), (4, -130)]); shape(c, f, C('#b8322b'), w=7)
    c.restore()

def hat(c, lk, hx, hy, pose):
    k = lk.hat; col = C(lk.hat_col)
    if k == 'lunjin_tails':
        c.save(); c.translate(hx, hy)
        for s_ in (-1, 1):
            tails = smooth([(s_*62, -70), (s_*84, -10), (s_*92, 110), (s_*74, 116), (s_*68, 0), (s_*48, -60)])
            shape(c, tails, C('#1d2236'), w=7)
        c.restore()
    elif k == 'lunjin':       # Zhuge Liang's dark silk scholar cap
        c.save(); c.translate(hx, hy)
        cap = smooth([(-82, -45), (-70, -98), (-30, -128), (30, -130), (70, -100), (84, -46), (40, -60), (0, -64), (-40, -60)])
        shape(c, cap, col, shade=(oval_path(40, -100, 60, 50), C('#3a4266')))
        band = smooth([(-84, -46), (-40, -62), (0, -66), (40, -62), (84, -48), (80, -34), (40, -46), (0, -50), (-40, -46), (-80, -32)])
        shape(c, band, C('#3b4a7a'), w=6)
        dashed(c, smooth([(-60, -100), (0, -116), (60, -102)], False), C('#6b78a8'), 3)
        c.restore()
    elif k in ('helmet_gen', 'helmet_sol', 'helmet_off'):
        c.save(); c.translate(hx, hy)
        steel = C('#5d6b7a') if k != 'helmet_off' else C('#7a3a2a')
        if k == 'helmet_gen': steel = C('#3d4656')
        shd = C('#2a3140') if k == 'helmet_gen' else (C('#5e2a1e') if k == 'helmet_off' else C('#46525e'))
        if k in ('helmet_gen', 'helmet_off'):
            pl = smooth([(0, -150), (-28, -205), (-8, -250), (12, -235), (30, -190)])
            shape(c, pl, C(lk.plume), w=7)
        dome = smooth([(-96, -20), (-92, -80), (-55, -128), (0, -142), (55, -128), (92, -80), (96, -20), (60, -40), (0, -46), (-60, -40)])
        shape(c, dome, steel, shade=(oval_path(70, -60, 50, 90), shd))
        rim = smooth([(-100, -22), (-50, -48), (0, -52), (50, -48), (100, -22), (98, -8), (50, -32), (0, -36), (-50, -32), (-98, -8)])
        shape(c, rim, C(lk.armor_trim), w=6)
        c.drawLine(0, -46, 0, -138, P(C(lk.armor_trim), 'stroke', 8)); c.drawLine(0, -46, 0, -138, ink(3))
        if k == 'helmet_sol':
            c.drawPath(circle_path(0, -146, 13), P(C(lk.plume))); c.drawPath(circle_path(0, -146, 13), ink(5))
        c.restore()
    elif k == 'futou':
        c.save(); c.translate(hx, hy)
        for s in (-1, 1):
            w_ = poly([(s * 60, -95), (s * 150, -112), (s * 150, -96), (s * 60, -80)]); shape(c, w_, col, w=5)
        cap = skia.Path().addRoundRect(skia.Rect(-66, -150, 66, -60), 22, 22); shape(c, cap, col, shade=(oval_path(40, -110, 40, 50), C('#3a3f55')))
        c.restore()
    elif k == 'straw':
        c.save(); c.translate(hx, hy)
        cone = poly([(-150, -40), (0, -150), (150, -40), (0, -25)]); shape(c, cone, C('#d8b866'), shade=(poly([(0, -150), (150, -40), (0, -25)]), C('#b89848')))
        for a in range(-120, 130, 30): c.drawLine(0, -145, a, -36, P(C('#a8883e'), 'stroke', 3))
        c.restore()
    elif k == 'topknot':
        c.save(); c.translate(hx, hy)
        shape(c, circle_path(0, -112, 24), C('#efeeea'), w=7)
        c.drawLine(-20, -100, 20, -100, P(C('#7a4b2a'), 'stroke', 8))
        c.restore()
    elif k == 'hood':
        c.save(); c.translate(hx, hy)
        hd = smooth([(-110, 40), (-112, -60), (-60, -125), (0, -138), (60, -125), (112, -60), (110, 40), (70, -20), (0, -40), (-70, -20)])
        shape(c, hd, col); c.restore()
    elif k == 'headband':
        c.save(); c.translate(hx, hy)
        b = skia.Path().addRoundRect(skia.Rect(-98, -62, 98, -40), 8, 8); shape(c, b, col, w=6)
        shape(c, smooth([(90, -52), (130, -30), (126, -10), (88, -40)]), col, w=5)
        c.restore()

def face(c, lk, pose, hx, hy, r):
    lx = pose.look * 22; ly = pose.look_y * 14
    ex = 36; ey = -6
    # Eyes stay OPEN (user rule): legacy closed styles map to open variants; only blinks / winks close them.
    e0 = {'closed': 'calm', 'shut_tight': 'narrow'}.get(pose.eyes, pose.eyes)
    if FRAME is not None and e0 not in ('glow',):
        ph = (FRAME + SEQ_SEED) % 97
        if ph == 1: e0 = 'closed'
        elif ph in (0, 2): e0 = 'half'
    if pose.blink: e0 = 'closed'
    EYE_LOG.append(e0)
    for s in (-1, 1):
        e = e0 if e0 != 'wink' else ('closed' if s < 0 else 'dot')
        x = hx + s * ex + lx; y = hy + ey + ly
        if e == 'dot':
            c.drawPath(oval_path(x, y, 9.5, 14), P(INK))
            c.drawPath(circle_path(x + 3, y - 5, 3), P(skia.ColorWHITE))
        elif e == 'closed':
            p = skia.Path(); p.moveTo(x - 14, y + 2); p.quadTo(x, y - 12, x + 14, y + 2); c.drawPath(p, ink(7))
        elif e == 'calm':      # open, relaxed: pupil under a soft upper lid
            c.save(); c.clipRect(skia.Rect(x - 20, y - 9, x + 20, y + 20)); c.drawPath(oval_path(x, y, 10, 14), P(INK)); c.restore()
            p = skia.Path(); p.moveTo(x - 15, y - 7); p.quadTo(x, y - 15, x + 15, y - 7); c.drawPath(p, ink(5))
            c.drawPath(circle_path(x + 3, y - 3, 2.8), P(skia.ColorWHITE))
        elif e == 'half':      # blink in-between
            c.save(); c.clipRect(skia.Rect(x - 20, y + 1, x + 20, y + 20)); c.drawPath(oval_path(x, y, 10, 14), P(INK)); c.restore()
            c.drawLine(x - 14, y + 1, x + 14, y + 1, ink(6))
        elif e == 'narrow':    # open but wary: half-lid, pupil clearly visible
            c.save(); c.clipRect(skia.Rect(x - 20, y - 6, x + 20, y + 20)); c.drawPath(oval_path(x + lx * 0.15, y + 1, 9.5, 13), P(INK)); c.restore()
            c.drawLine(x - 16, y - 6, x + 16, y - 6, ink(6))
            c.drawPath(circle_path(x + 3, y - 1, 2.4), P(skia.ColorWHITE))
        elif e == 'wide' or e == 'cold':
            c.drawPath(circle_path(x, y, 20), P(skia.ColorWHITE)); c.drawPath(circle_path(x, y, 20), ink(5))
            c.drawPath(circle_path(x + lx * 0.3, y + ly * 0.3, 5 if e == 'cold' else 7), P(INK))
        elif e == 'glow':
            c.drawPath(oval_path(x, y, 12, 7), P(C('#ffdd55')))
    # brows
    b = pose.brows; bw = 9 if lk.brows != 'thick' else 13
    bc = INK if lk.brows != 'white' else C('#f2f0ea')
    for s in (-1, 1):
        x = hx + s * ex + lx; y = hy + ey - 30 + ly
        p = skia.Path()
        if b == 'neutral': p.moveTo(x - 17, y + 2); p.quadTo(x, y - 7, x + 17, y + 2)
        elif b == 'raised': p.moveTo(x - 17, y - 6); p.quadTo(x, y - 18, x + 17, y - 6)
        elif b == 'angry': p.moveTo(x - 18 * s, y - 8); p.lineTo(x + 16 * s, y + 8)
        elif b == 'worried': p.moveTo(x - 18 * s, y + 6); p.lineTo(x + 16 * s, y - 8)
        elif b == 'calm': p.moveTo(x - 17, y); p.quadTo(x, y - 4, x + 17, y)
        elif b == 'furrow': p.moveTo(x - 18 * s, y - 2); p.quadTo(x, y + 8, x + 16 * s, y + 6)
        pp = P(bc, 'stroke', bw)
        c.drawPath(p, pp)
        if lk.brows == 'white': c.drawPath(p, ink(2.5))
    # mouth
    mx = hx + lx * 0.9; my = hy + 42 + ly
    m = pose.mouth
    if m == 'smile':
        p = skia.Path(); p.moveTo(mx - 24, my - 4); p.quadTo(mx, my + 14, mx + 24, my - 4); c.drawPath(p, ink(7))
    elif m == 'smirk':
        p = skia.Path(); p.moveTo(mx - 20, my + 2); p.quadTo(mx + 6, my + 8, mx + 24, my - 8); c.drawPath(p, ink(7))
    elif m == 'flat':
        c.drawLine(mx - 18, my + 2, mx + 18, my + 2, ink(7))
    elif m == 'tight':
        c.drawLine(mx - 12, my + 2, mx + 12, my + 2, ink(7))
    elif m == 'frown':
        p = skia.Path(); p.moveTo(mx - 22, my + 8); p.quadTo(mx, my - 8, mx + 22, my + 8); c.drawPath(p, ink(7))
    elif m == 'wavy':
        p = skia.Path(); p.moveTo(mx - 24, my + 2)
        for i in range(4): p.quadTo(mx - 18 + i * 12, my + (-7 if i % 2 == 0 else 7), mx - 12 + i * 12, my + 2)
        c.drawPath(p, ink(6))
    elif m in ('grin', 'shout', 'o'):
        if m == 'grin':
            p = smooth([(mx - 36, my - 8), (mx, my - 2), (mx + 36, my - 8), (mx + 24, my + 18), (mx, my + 26), (mx - 24, my + 18)])
        elif m == 'shout':
            p = smooth([(mx - 34, my - 14), (mx, my - 18), (mx + 34, my - 14), (mx + 30, my + 26), (mx, my + 46), (mx - 30, my + 26)])
        else:
            p = oval_path(mx, my + 6, 13, 17)
        c.drawPath(p, P(C('#5a1f24')))
        if m != 'o':
            c.save(); c.clipPath(p, skia.ClipOp.kIntersect, True)
            c.drawRect(skia.Rect(mx - 40, my - 20, mx + 40, my + (2 if m == 'grin' else -4)), P(skia.ColorWHITE))
            for k in range(-24, 30, 12): c.drawLine(mx + k, my - 20, mx + k, my + 2, ink(2.5))
            c.drawPath(oval_path(mx, my + (24 if m == 'grin' else 40), 18, 9), P(C('#d9707a')))
            c.restore()
        c.drawPath(p, ink(6))
    # facial hair (drawn over mouth area)
    bd = lk.beard
    if bd == 'zhuge':
        for s in (-1, 1):
            p = skia.Path(); p.moveTo(mx + s * 4, my - 12); p.cubicTo(mx + s * 30, my - 16, mx + s * 44, my - 2, mx + s * 52, my + 26); c.drawPath(p, ink(5.5))
        g = smooth([(mx - 9, my + 22), (mx + 9, my + 22), (mx + 5, my + 58), (mx, my + 66), (mx - 5, my + 58)]); shape(c, g, INK, w=1)
    elif bd == 'sima':
        mu = smooth([(mx - 52, my - 2), (mx - 26, my - 22), (mx, my - 14), (mx + 26, my - 22), (mx + 52, my - 2), (mx + 26, my - 8), (mx, my - 4), (mx - 26, my - 8)])
        shape(c, mu, C('#2b2022'), w=4)
        g = smooth([(mx - 16, my + 28), (mx + 16, my + 28), (mx + 8, my + 52), (mx - 8, my + 52)]); shape(c, g, C('#2b2022'), w=4)
    elif bd == 'long_white':
        g = smooth([(mx - 46, my - 12), (mx, my - 18), (mx + 46, my - 12), (mx + 40, my + 60), (mx + 10, my + 120), (mx, my + 130), (mx - 10, my + 120), (mx - 40, my + 60)])
        shape(c, g, C('#f3f1ec'), w=7, shade=(oval_path(mx + 40, my + 80, 40, 70), C('#d7d3cb')))
        c.drawLine(mx - 14, my + 10, mx + 14, my + 10, ink(5))
    elif bd == 'stubble':
        for k in range(-3, 4): c.drawPath(circle_path(mx + k * 11, my + 26 + (k % 2) * 6, 2.5), P(C('#6b5b60')))

def draw_character(c, lk: Look, pose: Pose):
    """Draw at origin = feet centre. Returns nothing. Character height ~ 580 units (*lk.height)."""
    POSE_LOG.append((round(pose.look, 2), pose.facing, round(pose.ll, 1), round(pose.rl, 1), round(pose.llift + pose.rlift, 1), pose.riding or pose.seated))
    c.save(); c.translate(pose.x, pose.y); c.rotate(pose.lean); c.scale(1.0, pose.squash)
    hgt = lk.height
    lw = 22 * lk.limb
    hip_y = -LEG * hgt if not (pose.seated or pose.riding) else -60
    if pose.kneel: hip_y = -100
    sh_y = hip_y - TORSO * 0.82
    head_y = hip_y - TORSO - R * 0.95
    robe = C(lk.robe); trim = C(lk.trim)
    back = pose.facing == 'back'
    # cape behind body
    if lk.cape:
        cp = smooth([(-70, sh_y - 5), (70, sh_y - 5), (110, hip_y + 60), (60, hip_y + 110), (-60, hip_y + 110), (-110, hip_y + 60)])
        shape(c, cp, C(lk.cape), shade=(oval_path(90, hip_y, 60, 160), C('#7a1d1a')))
    # legs
    if pose.riding:
        p = skia.Path(); p.moveTo(10, hip_y); p.lineTo(60, hip_y + 90); p.lineTo(40, hip_y + 170); c.drawPath(p, ink(lw))
        c.drawPath(oval_path(52, hip_y + 172, 18, 10), P(INK))
    elif pose.seated:
        for s in (-1, 1):
            p = skia.Path(); p.moveTo(s * 30, hip_y); p.lineTo(s * 110, hip_y + 30); p.lineTo(-s * 10, hip_y + 48); c.drawPath(p, ink(lw))
    elif pose.kneel:
        for s in (-1, 1):
            p = skia.Path(); p.moveTo(s * 30, hip_y); p.lineTo(s * 56, -14); c.drawPath(p, ink(lw)); c.drawPath(oval_path(s * 56, -12, 20, 12), P(INK))
    else:
        for s, a, k in ((-1, pose.ll, pose.lk), (1, pose.rl, pose.rk)):
            hx0 = s * 30; l1 = LEG * hgt * 0.52; l2 = LEG * hgt * 0.5
            x1 = hx0 + l1 * math.cos(math.radians(a)); y1 = hip_y + l1 * math.sin(math.radians(a))
            x2 = x1 + l2 * math.cos(math.radians(a + k)); y2 = y1 + l2 * math.sin(math.radians(a + k))
            lf = pose.llift if s < 0 else pose.rlift
            if lf: y2 -= lf; y1 -= lf * 0.45; x1 += s * lf * 0.18
            p = skia.Path(); p.moveTo(hx0, hip_y); p.lineTo(x1, y1); p.lineTo(x2, y2); c.drawPath(p, ink(lw))
            c.drawPath(oval_path(x2 + 8 * s, y2, 15, 9), P(INK))
    # arm behind (left arm drawn behind torso when facing back)
    def arm(side):
        a1, a2 = (pose.la if side < 0 else pose.ra)
        x0 = side * 58; y0 = sh_y + 8
        (hx, hy), _ = limb(c, x0, y0, a1, a2, 88 * hgt, 82 * hgt, lw)
        c.drawPath(circle_path(hx, hy, lw * 0.75), P(INK))
        prop = pose.lprop if side < 0 else pose.rprop
        if prop: draw_prop(c, prop, hx, hy, pose.prop_ang if side > 0 else -pose.prop_ang, pose.look)
    # torso / robe
    tb = hip_y + (0 if lk.robe_len <= 0.05 else LEG * hgt * lk.robe_len * (0.55 if pose.seated or pose.kneel else 1.0))
    if pose.seated or pose.riding: tb = hip_y + 40
    half_top = 64; half_bot = 80 + 40 * lk.robe_len
    body = smooth([(-half_top, sh_y - 20), (0, sh_y - 34), (half_top, sh_y - 20), (half_top + 16, (sh_y + hip_y) / 2), (half_bot, tb - 8),
                   (half_bot - 20, tb + 6), (0, tb + 10), (-half_bot + 20, tb + 6), (-half_bot, tb - 8), (-half_top - 16, (sh_y + hip_y) / 2)])
    shade_path = oval_path(-half_bot - 10, (sh_y + tb) / 2, 55, (tb - sh_y) * 0.7)
    shade_col = skia.Color(0, 0, 0, 34)
    if back: arm(-1); arm(1)
    shape(c, body, robe, shade=(shade_path, shade_col))
    c.save(); c.clipPath(body, skia.ClipOp.kIntersect, True)
    # hem trim
    c.drawRect(skia.Rect(-200, tb - 26, 200, tb + 20), P(trim))
    c.drawLine(-200, tb - 26, 200, tb - 26, ink(5))
    if lk.armor and not back:
        ar = skia.Path().addRoundRect(skia.Rect(-half_top - 10, sh_y - 10, half_top + 10, hip_y + 20), 30, 30)
        c.drawPath(ar, P(C(lk.armor)))
        for row, yy in enumerate(range(int(sh_y + 8), int(hip_y + 20), 24)):
            for xx in range(-90 + (row % 2) * 12, 100, 24):
                p = skia.Path(); p.moveTo(xx - 11, yy); p.quadTo(xx, yy + 16, xx + 11, yy); c.drawPath(p, P(C(lk.armor_trim, 140), 'stroke', 3))
        c.drawPath(ar, ink(6))
        disc = circle_path(0, sh_y + 46, 24); shape(c, disc, C(lk.armor_trim), w=6)
    elif lk.armor and back:
        ar = skia.Path().addRoundRect(skia.Rect(-half_top - 10, sh_y - 10, half_top + 10, hip_y + 20), 30, 30); c.drawPath(ar, P(C(lk.armor))); c.drawPath(ar, ink(6))
    if not back and not lk.armor:
        # crossed collar (jiaoling) – right over left
        col1 = poly([(-30, sh_y - 32), (-6, sh_y - 32), (40, hip_y - 40), (24, hip_y - 30)])
        col2 = poly([(30, sh_y - 32), (6, sh_y - 32), (-16, sh_y + 50), (-2, sh_y + 58)])
        shape(c, col2, trim, w=5); shape(c, col1, trim, w=5)
        dashed(c, poly([(-62, sh_y + 10), (-74, tb - 30)], False), skia.Color(255, 255, 255, 110))
        dashed(c, poly([(62, sh_y + 10), (74, tb - 30)], False), skia.Color(255, 255, 255, 110))
    # belt / sash
    bl = skia.Path().addRoundRect(skia.Rect(-200, hip_y - 22, 200, hip_y + 4), 6, 6)
    c.drawPath(bl, P(C(lk.belt))); c.drawLine(-200, hip_y - 22, 200, hip_y - 22, ink(4)); c.drawLine(-200, hip_y + 4, 200, hip_y + 4, ink(4))
    if not back and lk.armor: shape(c, skia.Path().addRoundRect(skia.Rect(-18, hip_y - 26, 18, hip_y + 8), 5, 5), C(lk.armor_trim), w=4)
    if 'patch' in lk.extras:
        pt = poly([(20, sh_y + 60), (55, sh_y + 55), (58, sh_y + 92), (22, sh_y + 96)]); shape(c, pt, C('#8a6a4a'), w=4)
        dashed(c, poly([(24, sh_y + 62), (54, sh_y + 58), (56, sh_y + 90), (24, sh_y + 93)]), C('#e8dcc0'), 2.5, 5, 4)
    c.restore()
    c.drawPath(body, ink())
    if 'sling' in lk.extras and not back:
        sl = poly([(-58, sh_y + 4), (60, sh_y + 70), (-20, sh_y + 110)]); shape(c, sl, C('#f1ede4'), w=6)
    if not back: arm(-1); arm(1)
    # head
    hx = pose.look * 4; hy = head_y
    c.save(); c.translate(hx, hy); c.rotate(pose.head_tilt); c.translate(-hx, -hy)
    c.translate(hx, hy); c.scale(HEADSCALE, HEADSCALE); c.translate(-hx, -hy)
    if lk.hat == 'lunjin':
        lk2 = Look(**{**lk.__dict__, 'hat': 'lunjin_tails'}); hat(c, lk2, hx, hy, pose)
        if back: hat(c, lk, hx, hy, pose)
    head = oval_path(hx, hy, R * 1.05, R)
    hc = WHITE if not lk.head_tint else C(lk.head_tint)
    if pose.pale > 0:
        t = pose.pale; hc = skia.Color(int(252 - 70 * t), int(248 - 30 * t), int(245 + 8 * t))
    shade = (oval_path(hx - 40, hy + 40, 95, 80), skia.Color(0, 0, 0, 22))
    if pose.pale > 0.5: shade = (oval_path(hx, hy + 70, 120, 60), skia.Color(80, 120, 230, int(90 * pose.pale)))
    shape(c, head, hc, shade=shade)
    if back:   # back of the head: hair mass with a knot
        c.save(); c.clipPath(head, skia.ClipOp.kIntersect, True)
        hair = smooth([(hx - 130, hy - 140), (hx + 130, hy - 140), (hx + 125, hy + 60), (hx + 60, hy + 88), (hx, hy + 92), (hx - 60, hy + 88), (hx - 125, hy + 60)])
        c.drawPath(hair, P(C('#2a2226'))); c.restore()
        for k in (-50, -15, 20, 55): c.drawLine(hx + k, hy - 50, hx + k * 1.15, hy + 80, P(C('#4a3e44'), 'stroke', 3))
    if not back:
        face(c, lk, pose, hx, hy, R)
        if 'bandage_head' in lk.extras:
            c.save(); c.clipPath(head, skia.ClipOp.kIntersect, True)
            b = poly([(-120, -62), (120, -82), (120, -48), (-120, -28)]); c.translate(hx, hy); shape(c, b, C('#f4f0e6'), w=5)
            c.drawPath(circle_path(40, -60, 10), P(C('#c84a4a', 200))); c.restore()
    if lk.hat and not (lk.hat == 'lunjin' and back): hat(c, lk, hx, hy, pose)
    # sweat / steam / notes
    for i in range(pose.sweat):
        sx = hx + 92 + i * 18; sy = hy - 40 + i * 30
        d = smooth([(sx, sy - 22), (sx + 12, sy), (sx, sy + 10), (sx - 12, sy)]); shape(c, d, C('#9fd3f5'), w=4)
    if pose.steam:
        for s in (-1, 1):
            st = smooth([(hx + s * 80, hy - 120), (hx + s * 120, hy - 150), (hx + s * 105, hy - 190), (hx + s * 140, hy - 215), (hx + s * 95, hy - 230), (hx + s * 65, hy - 160)])
            shape(c, st, C('#f2f2f2'), w=5)
    c.restore()
    c.restore()

# ---------------------------------------------------------------------------------------------
def draw_horse(c, phase=0.0, coat='#6b3f26', mane='#2a1a14', tack='#b8322b', speed=1.0, rear=0.0):
    """Side-view horse facing +x, origin at ground under the belly centre. ~ body length 420 units."""
    c.save(); c.rotate(-rear * 14)
    bob = math.sin(phase * 2 * math.pi * 2) * 6 * speed
    c.translate(0, bob)
    by = -250
    legs = [(-150, 0.0), (-115, 0.5), (130, 0.25), (165, 0.75)]
    for i, (lx, ph) in enumerate(legs):
        if i in (0, 2): continue
        a = math.sin((phase + ph) * 2 * math.pi) * 22 * speed
        _leg(c, lx, by + 40, a, mane, back=True)
    tail = smooth([(-200, by - 30), (-260, by + 10), (-275, by + 100), (-250, by + 120), (-238, by + 40), (-205, by - 5)])
    shape(c, tail, C(mane))
    body = smooth([(-210, by - 20), (-150, by - 70), (0, by - 75), (150, by - 70), (215, by - 40), (210, by + 40), (140, by + 70), (0, by + 75), (-150, by + 70), (-215, by + 30)])
    shape(c, body, C(coat), shade=(oval_path(0, by + 90, 260, 70), skia.Color(0, 0, 0, 40)))
    neck = smooth([(150, by - 50), (210, by - 150), (250, by - 220), (300, by - 225), (310, by - 180), (260, by - 120), (220, by + 10)])
    shape(c, neck, C(coat))
    hd = smooth([(245, by - 230), (305, by - 265), (410, by - 195), (412, by - 150), (360, by - 138), (295, by - 160)])
    shape(c, hd, C(coat), shade=(oval_path(380, by - 150, 40, 20), skia.Color(0, 0, 0, 40)))
    ear = poly([(270, by - 238), (285, by - 285), (298, by - 236)]); shape(c, ear, C(coat), w=7)
    mn = smooth([(200, by - 140), (235, by - 215), (275, by - 245), (262, by - 200), (232, by - 150), (215, by - 90)])
    shape(c, mn, C(mane), w=7)
    c.drawPath(circle_path(318, by - 205, 9), P(INK)); c.drawPath(circle_path(321, by - 208, 3), P(skia.ColorWHITE))
    c.drawPath(circle_path(380, by - 170, 6), P(INK))
    # tack
    c.drawLine(300, by - 220, 360, by - 160, P(C(tack), 'stroke', 9)); c.drawLine(300, by - 220, 360, by - 160, ink(3))
    c.drawLine(300, by - 160, 330, by - 240, P(C(tack), 'stroke', 9)); c.drawLine(300, by - 160, 330, by - 240, ink(3))
    sad = smooth([(-70, by - 80), (60, by - 80), (70, by + 10), (-80, by + 10)]); shape(c, sad, C(tack), w=7)
    dashed(c, smooth([(-60, by - 60), (55, by - 60)], False), C('#f0c860'), 3)
    c.drawPath(circle_path(0, by - 20, 14), P(C('#d8b04a'))); c.drawPath(circle_path(0, by - 20, 14), ink(4))
    for i, (lx, ph) in enumerate(legs):
        if i not in (0, 2): continue
        a = math.sin((phase + ph) * 2 * math.pi) * 22 * speed
        _leg(c, lx, by + 40, a, mane)
    c.restore()

def _leg(c, x, y, a, hoof, back=False):
    l1, l2 = 120, 115
    x1 = x + l1 * math.sin(math.radians(a)); y1 = y + l1 * math.cos(math.radians(a))
    k = max(0.0, -a) * 0.9
    x2 = x1 + l2 * math.sin(math.radians(a - k)); y2 = y1 + l2 * math.cos(math.radians(a - k))
    w = 38
    col = INK if not back else C('#3a2a26')
    p = skia.Path(); p.moveTo(x, y); p.lineTo(x1, y1); p.lineTo(x2, y2); c.drawPath(p, P(col, 'stroke', w))
    c.drawPath(skia.Path().addRoundRect(skia.Rect(x2 - 20, y2 - 6, x2 + 22, y2 + 16), 6, 6), P(C('#2a1a14')))

# ---------------------------------------------------------------------------------------------
def render(drawfn, out, w, h, ox, oy, scale):
    """Render a drawing callback to PNG. (ox,oy) = canvas position of the origin in px; scale = px per unit."""
    surf = skia.Surface(w, h); c = surf.getCanvas(); c.clear(skia.ColorTRANSPARENT)
    c.translate(ox, oy); c.scale(scale, scale)
    drawfn(c)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    surf.makeImageSnapshot().save(out, skia.kPNG)

def notes(c, x, y, t, n=3):
    for i in range(n):
        ph = (t * 0.7 + i / n) % 1.0
        nx = x + 40 * math.sin(ph * 6 + i) + i * 30; ny = y - ph * 260
        a = int(255 * min(1, (1 - ph) * 3) * min(1, ph * 6))
        p = P(skia.Color(40, 30, 35, a)); c.drawPath(oval_path(nx, ny, 16, 12), p)
        c.drawLine(nx + 14, ny, nx + 14, ny - 50, P(skia.Color(40, 30, 35, a), 'stroke', 6))
        c.drawLine(nx + 14, ny - 50, nx + 34, ny - 36, P(skia.Color(40, 30, 35, a), 'stroke', 6))

# ---------------------------------------------------------------------------------------------
LOOKS = {
    'zhuge': Look('zhuge', robe='#ece6d6', trim='#2d3f73', belt='#2d3f73', robe_len=0.92, hat='lunjin', hat_col='#232842', beard='zhuge'),
    'sima': Look('sima', robe='#3a2a3a', trim='#8a1f1f', belt='#5a2a1a', robe_len=0.3, armor='#3b4252', armor_trim='#d4a94a', cape='#a8282a',
                 hat='helmet_gen', plume='#c8312b', beard='sima', brows='thick'),
    'sol_wei1': Look('sol_wei1', robe='#3d5a8a', trim='#25344f', belt='#4a3426', robe_len=0.2, armor='#56606e', armor_trim='#a9b3bd', hat='helmet_sol', plume='#2f4f8f'),
    'sol_wei2': Look('sol_wei2', robe='#2f4a73', trim='#1e2a40', belt='#4a3426', robe_len=0.2, armor='#4a5563', armor_trim='#c0c7cf', hat='helmet_sol', plume='#c8312b'),
    'officer': Look('officer', robe='#8a2a22', trim='#3a1a14', belt='#3a2414', robe_len=0.3, armor='#7a5a3a', armor_trim='#d6b25a', hat='helmet_off', plume='#e0c050', brows='thick', beard='stubble'),
    'officer2': Look('officer2', robe='#6e2a2a', trim='#2a1414', belt='#3a2414', robe_len=0.3, armor='#5e4a36', armor_trim='#cfa84e', hat='helmet_off', plume='#f0f0f0', brows='thick'),
    'clerk': Look('clerk', robe='#5b7f95', trim='#2c3e4f', belt='#2c3e4f', robe_len=0.8, hat='futou', hat_col='#1f2330'),
    'clerk2': Look('clerk2', robe='#7a8a6a', trim='#3a4630', belt='#3a4630', robe_len=0.8, hat='futou', hat_col='#1f2330'),
    'wounded': Look('wounded', robe='#a08a6a', trim='#5a4a36', belt='#5a3a26', robe_len=0.25, extras=['bandage_head', 'sling', 'patch'], beard='stubble'),
    'wounded2': Look('wounded2', robe='#8a7a62', trim='#4a3e2e', belt='#5a3a26', robe_len=0.25, extras=['bandage_head', 'patch'], hat='headband', hat_col='#a8282a'),
    'oldman': Look('oldman', robe='#9a7b52', trim='#5a4630', belt='#6b4a2f', robe_len=0.7, hat='straw', beard='long_white', brows='white', extras=['patch']),
    'oldman2': Look('oldman2', robe='#7d6a55', trim='#4a3a2a', belt='#4a3426', robe_len=0.7, hat='topknot', beard='long_white', brows='white'),
    'boy': Look('boy', robe='#d8d0bc', trim='#7a3a2a', belt='#7a3a2a', robe_len=0.6, hat='topknot', height=0.8),
    'archer': Look('archer', robe='#2a2328', trim='#1a1418', belt='#1a1418', robe_len=0.3, hat='hood', hat_col='#2a2328'),
    'drummer': Look('drummer', robe='#8a2a22', trim='#3a1a14', belt='#3a2414', robe_len=0.25, hat='headband', hat_col='#e0c050'),
}


def shade_rgb(hexs, k):
    hexs = hexs.lstrip('#'); r, g, b = (int(hexs[i:i + 2], 16) for i in (0, 2, 4))
    return skia.Color(int(r * k), int(g * k), int(b * k))

def draw_horse_rear(c, phase=0.0, coat='#4a2e20', mane='#2a1a14', tack='#b8322b', step=1.0):
    """Horse seen from BEHIND (for riders seen from the back): hind legs, rump, swishing tail, neck/ears beyond.
    Ground at y=0, withers ~ -480 (same scale as draw_horse before its 1.5x)."""
    ph = phase * 2 * math.pi
    co = C(coat); dk = shade_rgb(coat, 0.72)
    # far front legs (between the hind legs), alternate lift
    for s in (-1, 1):
        lift = max(0.0, math.sin(ph + (0 if s < 0 else math.pi))) * 26 * step
        shape(c, smooth([(s * 34 - 13, -290), (s * 34 + 13, -290), (s * 32 + 11, -14 - lift), (s * 32 - 11, -14 - lift)]), dk)
        c.drawPath(oval_path(s * 32, -10 - lift, 15, 9), P(C('#2a1c16')))
    # neck + head beyond the body
    shape(c, smooth([(-42, -380), (42, -380), (40, -505), (0, -545), (-40, -505)]), co)
    for s in (-1, 1): shape(c, poly([(s * 16, -536), (s * 34, -585), (s * 40, -530)]), co)
    c.drawPath(smooth([(-14, -545), (14, -545), (10, -470), (-10, -470)]), P(C(mane)))
    # hind legs, alternate lift (diagonal to the front pair)
    for s in (-1, 1):
        lift = max(0.0, math.sin(ph + (math.pi if s < 0 else 0))) * 30 * step
        shape(c, smooth([(s * 86 - 42, -320), (s * 86 + 40, -320), (s * 80 + 26, -170), (s * 74 + 17, -14 - lift), (s * 74 - 17, -14 - lift), (s * 80 - 30, -170)]), co)
        c.drawPath(oval_path(s * 74, -10 - lift, 21, 11), P(C('#2a1c16'))); c.drawPath(oval_path(s * 74, -10 - lift, 21, 11), ink(5))
    # rump (two lobes) with the cel shadow on the lower half
    rump = smooth([(-158, -345), (-146, -425), (-75, -462), (0, -446), (75, -462), (146, -425), (158, -345), (110, -272), (0, -258), (-110, -272)])
    shape(c, rump, co, shade=(oval_path(0, -250, 170, 70), dk))
    c.drawLine(0, -440, 0, -330, ink(5))
    # saddle cloth across the back
    shape(c, smooth([(-140, -440), (140, -440), (134, -398), (-134, -398)]), C(tack))
    # tail
    sw = 26 * math.sin(ph * 0.5)
    c.drawPath(smooth([(0, -425), (sw * 0.3, -360), (sw, -290), (sw * 1.2, -240)], close=False), P(C(mane), 'stroke', 34))
