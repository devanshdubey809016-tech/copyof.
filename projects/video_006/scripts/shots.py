# Shot definitions for video_006 "Grape Bricks". Run: python3 shots.py SID [preview|full]
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
PIPE = _os.environ.get("PIPELINE", _os.path.join(ROOT, "..", "..", "pipeline"))
_sys.path.insert(0, PIPE); _sys.path.insert(0, _os.path.join(ROOT, "scripts"))
import sys, math, random, time, os, json
from shotkit import *
from sprites import *
from army import *
from shotkit import _fcurves

FPS = 30
def F(t): return int(round(t * FPS)) + 1
VO_T = 46.666
TOTAL = F(VO_T) - 1
from looks import V
import world as W

LIGHT['day'] = dict(elev=52, az=150, E=4.6, col=(1.0, 0.92, 0.80), sky=0.30, aer=1.2, haze=(0.78, 0.80, 0.84), mist=(120, 1600), exp=-1.05, hazemax=0.35)
LIGHT['store'] = dict(elev=24, az=8, E=4.2, col=(1.0, 0.86, 0.66), sky=0.25, aer=1.4, haze=(0.85, 0.78, 0.70), mist=(60, 900), exp=0.25, hazemax=0.15)
LIGHT['cupboard'] = dict(elev=2, az=8, E=0.0, col=(1.0, 0.7, 0.4), sky=0.01, aer=1.0, haze=(0.2, 0.16, 0.14), mist=(40, 600), exp=1.6, hazemax=0.05)
LIGHT['jail'] = dict(elev=35, az=150, E=0.9, col=(0.55, 0.68, 1.0), sky=0.012, aer=1.0, haze=(0.10, 0.14, 0.24), mist=(60, 900), exp=0.9, hazemax=0.25)

# id: (start_s, end_s, light, transition-in)
SHOTS = {
 'S01': (0.00, 2.40, 'day', 'cut'), 'S02': (2.40, 4.44, 'day', 'cut'), 'S03': (4.44, 6.68, 'day', 'cut'),
 'S04': (6.68, 8.62, 'day', 'cut'), 'S05': (8.62, 10.80, 'day', 'cut'), 'S06': (10.80, 12.36, 'jail', 'cut'),
 'S07': (12.36, 15.70, 'day', 'cut'), 'S08': (15.70, 18.60, 'day', 'cut'), 'S09': (18.60, 21.30, 'store', 'cut'),
 'S10': (21.30, 24.70, 'store', 'cut'), 'S11': (24.70, 27.90, 'day', 'cut'), 'S12': (27.90, 30.40, 'store', 'cut'),
 'S13': (30.40, 34.40, 'store', 'cut'), 'S14': (34.40, 36.20, 'store', 'cut'), 'S15': (36.20, 39.10, 'store', 'cut'),
 'S16': (39.10, 41.00, 'store', 'cut'), 'S17': (41.00, 45.20, 'store', 'cut'), 'S18': (45.20, VO_T, 'day', 'cut'),
}
LAST = 'S18'
HDRI = {}
HDRI_DEF = 'kloofendal_48d_partly_cloudy_puresky'
SKY_STR = {'day': 1.25, 'store': 1.0, 'cupboard': 0.0, 'jail': 0.0}
_set_light0 = set_light
def set_light(state, sun_az_override=None):
    """physical sky + sun light the scene; the camera sees a real cloudy sky (Poly Haven HDRI, CC0); night states see a dark sky"""
    p = _set_light0(state, sun_az_override)
    w = bpy.context.scene.world; N = w.node_tree.nodes; L = w.node_tree.links
    bg = N["Background"]; out = [n for n in N if n.type == 'OUTPUT_WORLD'][0]
    env = N.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(f"{ROOT}/assets/hdri/{HDRI.get(state, HDRI_DEF)}.hdr", check_existing=True)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(p['az'] + 180))
    L.new(tc.outputs["Generated"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], env.inputs["Vector"])
    bg2 = N.new("ShaderNodeBackground"); L.new(env.outputs["Color"], bg2.inputs["Color"]); bg2.inputs["Strength"].default_value = SKY_STR.get(state, 1.0)
    if state == 'jail':
        bg2.inputs["Color"].default_value = (0.01, 0.015, 0.035, 1)
        for l in list(bg2.inputs["Color"].links): L.remove(l)
        bg2.inputs["Strength"].default_value = 1.0
    lp = N.new("ShaderNodeLightPath"); mx = N.new("ShaderNodeMixShader")
    L.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"]); L.new(bg.outputs[0], mx.inputs[1]); L.new(bg2.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs["Surface"])
    if state == 'cupboard':
        for o in bpy.data.objects:
            if o.name.startswith("StoreLamp"): o.data.energy = 90; o.data.color = (1.0, 0.62, 0.32)
    return p

HANDLE = 4
def frange(sid):
    a, b, _, _ = SHOTS[sid]
    f0 = F(a); f1 = F(b) - 1 if sid != LAST else TOTAL
    return max(1, f0 - HANDLE), min(TOTAL, f1 + HANDLE), f0, f1

def _seq_key(drawfn, box, ppu, n):
    """sprites are cached by frame count only: also key them on the draw code + chars.py/looks.py, so an edited pose re-draws"""
    import hashlib, inspect
    src = inspect.getsource(drawfn) + repr(box) + repr(ppu) + str(n)
    for f in (f"{PIPE}/chars.py", f"{ROOT}/scripts/looks.py", f"{ROOT}/scripts/shots.py"):
        if f.endswith("shots.py"): continue
        src += open(f).read()
    return hashlib.md5(src.encode()).hexdigest()

def seq(name, sid, drawfn, box=(-450, -1000, 450, 80), ppu=1.0):
    r0, r1, _, _ = frange(sid); n = r1 - r0 + 1
    key = _seq_key(drawfn, box, ppu, n); kf_ = f"{SPR}/{sid}_{name}/key.txt"
    force = not (os.path.exists(kf_) and open(kf_).read() == key)
    m = make_seq(f"{sid}_{name}", n, lambda c, i: drawfn(c, i / FPS), box, ppu, force=force)
    open(kf_, "w").write(key)
    return m, r0

def put(name, sid, meta_r0, loc, cam_obj, seqname=None, allow_cut=None, allow_air=False, **kw):
    meta, r0 = meta_r0
    o = card(f"C_{sid}_{name}", f"{SPR}/{sid}_{seqname or name}", meta, loc, cam_obj, start=r0, **kw)
    if allow_cut: o["allow_cut"] = allow_cut
    if allow_air: o["allow_air"] = 1
    return o

def F_(sid, t): return frange(sid)[0] + int(round(t * FPS))
CB = (-460, -1150, 460, 80)      # default character box (room for hats + raised props)

def gz(x, y):
    from mathutils import Vector as _V
    best = None
    for o in bpy.data.objects:
        if not o.name.startswith(("YardGround", "StoreFloor", "Road", "Boardwalk", "StreetGround")) or o.type != 'MESH': continue
        mi = o.matrix_world.inverted()
        hit, loc, nrm, idx = o.ray_cast(mi @ _V((x, y, 300.0)), (mi.to_3x3() @ _V((0, 0, -1))).normalized())
        if hit:
            z = (o.matrix_world @ loc).z
            if best is None or z > best: best = z
    return best if best is not None else 0.0

def key_path(o, pts, interp='LINEAR'):
    for f, p in pts:
        o.location = p; o.keyframe_insert("location", frame=f)
    for fc in _fcurves(o.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = interp

def key_prop(o, path, pts, interp='BEZIER', index=-1):
    for f, v in pts:
        setattr(o, path, v); o.keyframe_insert(path, frame=f, index=index)
    for fc in _fcurves(o.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = interp

def clear_veg(x, y, r, prefixes=("Tuft",)):
    for o in bpy.data.objects:
        if o.parent is None and o.name.startswith(prefixes) and math.hypot(o.location.x - x, o.location.y - y) < r:
            for ch in o.children: ch.hide_render = True

# ------------------------------------------------------------------ 2D extras for this story
def bubble(c, x, y, kind, t, appear=0.0, size=1.0):
    """pictogram thought bubble (no words needed): pops in at `appear`"""
    u = ease((t - appear) / 0.22)
    if u <= 0: return
    c.save(); c.translate(x, y); c.scale(size * u, size * u)
    for k, (dx, dy, r) in enumerate(((-120, 190, 14), (-80, 150, 22))): c.drawPath(circle_path(dx, dy, r), P(C('#fbf8f0'))); c.drawPath(circle_path(dx, dy, r), ink(5))
    cl = skia.Path()
    for ang in range(0, 360, 40):
        a = math.radians(ang); cl.addCircle(math.cos(a) * 140, math.sin(a) * 90, 62)
    cl.addOval(skia.Rect(-150, -100, 150, 100))
    c.drawPath(cl, P(C('#fbf8f0')))
    outline = skia.Path()
    for ang in range(0, 360, 40):
        a = math.radians(ang); outline.addCircle(math.cos(a) * 140, math.sin(a) * 90, 62)
    c.save(); c.clipPath(skia.Path().addOval(skia.Rect(-150, -100, 150, 100)), skia.ClipOp.kDifference, True); c.drawPath(outline, ink(6)); c.restore()
    c.drawPath(skia.Path().addOval(skia.Rect(-146, -96, 146, 96)), P(C('#fbf8f0')))
    if kind == 'farm_x':        # little farmhouse, crossed out
        hs = poly([(-70, 50), (-70, -10), (0, -60), (70, -10), (70, 50)]); shape(c, hs, C('#c0504a'), w=6)
        shape(c, poly([(-15, 50), (-15, 10), (15, 10), (15, 50)]), C('#6a3a2a'), w=4)
        if t > appear + 0.45:
            v = ease((t - appear - 0.45) / 0.18)
            c.drawLine(-95, -75, -95 + 190 * v, -75 + 150 * v, P(C('#d01e1e'), 'stroke', 18))
            if v >= 1: c.drawLine(95, -75, 95 - 190 * ease((t - appear - 0.63) / 0.18), -75 + 150 * ease((t - appear - 0.63) / 0.18), P(C('#d01e1e'), 'stroke', 18))
    elif kind == 'cup_x':       # a brick held over a cup: nothing pours -> red X
        c.drawRect(skia.Rect(-60, -80, 40, -30), P(C('#5b1f6e'))); c.drawRect(skia.Rect(-60, -80, 40, -30), ink(5))
        shape(c, poly([(-40, 0), (40, 0), (30, 70), (-30, 70)]), C('#e8e2d4'), w=5)
        if t > appear + 0.4:
            v = ease((t - appear - 0.4) / 0.2)
            c.drawLine(-90, -80, -90 + 180 * v, -80 + 160 * v, P(C('#d01e1e'), 'stroke', 16)); c.drawLine(90, -80, 90 - 180 * v, -80 + 160 * v, P(C('#d01e1e'), 'stroke', 16))
    elif kind == 'money_x':     # nobody pays: coin crossed out
        c.drawPath(circle_path(0, 0, 60), P(C('#e3b43c'))); c.drawPath(circle_path(0, 0, 60), ink(6))
        f = skia.Font(None, 80); c.drawString("$", -22, 28, f, P(C('#8a6a1a')))
        if t > appear + 0.35:
            v = ease((t - appear - 0.35) / 0.2); c.drawLine(-80, -70, -80 + 160 * v, -70 + 140 * v, P(C('#d01e1e'), 'stroke', 16))
    c.restore()

def jail_bars_icon(c, x, y, t): pass

def pop_lines(c, x, y, t, col='#3a2a22'):
    """cartoon surprise marks around a head"""
    a = int(255 * max(0, 1 - abs(t - 0.35) / 0.35))
    if a <= 0: return
    for k in range(5):
        ang = math.radians(-160 + k * 35); r0, r1 = 150, 200 + 20 * math.sin(t * 20)
        c.drawLine(x + math.cos(ang) * r0, y + math.sin(ang) * r0, x + math.cos(ang) * r1, y + math.sin(ang) * r1, P(skia.Color(58, 42, 34, a), 'stroke', 9))

def laugh_tears(c, t, x=0, y=-560):
    for s_ in (-1, 1):
        ph = (t * 3 + (0.5 if s_ > 0 else 0)) % 1.0
        c.drawPath(oval_path(x + s_ * (60 + 40 * ph), y - 10 + 120 * ph * ph, 9, 14), P(skia.Color(120, 190, 240, int(255 * (1 - ph)))))

def head_y(lk=None): return -(LEG + TORSO + R * 0.95)

def draw_with_hat_pop(c, lk, p, t, t_pop, lift=260):
    """draw a character whose hat pops off the head in surprise at t_pop (the hat is part of the 2D drawing)"""
    import dataclasses
    if t < t_pop: draw_character(c, lk, p); return
    nh = dataclasses.replace(lk, hat=''); draw_character(c, nh, p)
    u = min(1.0, (t - t_pop) / 0.35); dy = -lift * math.sin(u * math.pi * 0.5) + (0 if u < 1 else min(lift * 0.6, (t - t_pop - 0.35) * 600))
    dy = -lift * (4 * u * (1 - u)) if u < 1 else 0
    c.save(); c.translate(p.x, p.y + dy); c.rotate(25 * math.sin(u * math.pi) * (1 if lk.name.endswith('1') else -1))
    hx = p.look * 4; hy = head_y()
    c.translate(hx, hy); c.scale(HEADSCALE, HEADSCALE); c.translate(-hx, -hy)
    hat(c, lk, hx, hy, p); c.restore()

def steam(c, t):
    rr = random.Random(5)
    for k in range(14):
        ph = (t * 0.6 + k / 14) % 1.0; x0 = rr.uniform(-160, 160)
        r_ = 40 + 120 * ph; a = int(150 * math.sin(ph * math.pi))
        c.drawPath(circle_path(x0 + 40 * math.sin(t * 2 + k), -ph * 900, r_), P(skia.Color(250, 248, 245, a)))

# ------------------------------------------------------------------ customers for the queue (strips)
def cust_strips(force=False):
    metas = {}
    ck = ('cust1', 'cust2', 'cust3', 'cust4', 'farmer1', 'farmer2')
    for var in range(4):
        rnd = random.Random(70 + var * 11); sol = []
        for i in range(NSOL):
            sol.append(dict(lk=V[ck[rnd.randrange(len(ck))]], ph=rnd.random(), dx=rnd.uniform(-30, 30), dy=rnd.uniform(-8, 8), look=rnd.uniform(-0.6, -0.2),
                            prop=rnd.choice([None, None, 'box', 'cup']), mouth=rnd.choice(['smile', 'grin', 'smirk', 'o']), brows=rnd.choice(['raised', 'neutral'])))
        def draw(c, f, sol=sol):
            t = f / 12.0
            for i, sd in enumerate(sol):
                x = (i - (NSOL - 1) / 2) * SPACING_U + sd['dx']
                sw = math.sin((t + sd['ph']) * math.pi * 2)
                p = Pose(x=x, y=sd['dy'], look=sd['look'], mouth=sd['mouth'], brows=sd['brows'], lean=2.5 * sw, ll=96 + 4 * sw, rl=84 - 4 * sw)
                if sd['prop'] == 'box': p.rprop = 'box'; p.ra = (40, -10)
                elif sd['prop'] == 'cup': p.ra = (-40, -80)
                draw_character(c, sd['lk'], p)
        half = (NSOL / 2 + 1) * SPACING_U
        metas[f"front{var}"] = make_seq(f"strip_front{var}", 12, draw, box=(-half, -1100, half, 60), ppu=0.36, force=force)
        d = f"{SPR}/strip_front{var}"
        if not os.path.exists(d + "_far.png"):
            import lodtex; lodtex.make_lods(d)
    return metas

# ================================================================== SHOTS
TOWER_TOP = 42 * W.BRICK[2]
AG1 = (-0.6, -1.9); AG2 = (0.65, -1.8)

def agents_at_tower(sid, cam_o, t_pop=None, look_up=True, mouths=('o', 'o')):
    for k, (lk, (x, y), side) in enumerate((('agent1', AG1, 1), ('agent2', AG2, -1))):
        def d(c, t, lk=lk, side=side, k=k):
            sur = t_pop is not None and t > t_pop
            p = Pose(look=0.35 * side, look_y=-0.7 if look_up else 0, eyes='wide' if sur else 'dot', brows='raised' if sur else 'furrow',
                     mouth=mouths[k] if sur else 'flat', la=(110, 100) if not sur else (200, 240), ra=(70, 80) if not sur else (-20, -60),
                     lean=-4 * side * (1 if sur else 0), sweat=2 if sur else 0)
            if t_pop is not None: draw_with_hat_pop(c, V[lk], p, t, t_pop + 0.05 * k)
            else: draw_character(c, V[lk], p)
            if t_pop is not None: pop_lines(c, 0, head_y(), t - t_pop)
        m = seq(lk, sid, d, box=(-500, -1500, 500, 80)); put(lk, sid, m, (x, y, 0.0), cam_o)

def S01(cam_o, f0, f1, r0, r1):
    """HOOK (frame 1 already in motion): a purple brick hurtles past the camera and slams onto a towering stack of grape bricks
    in front of two federal agents — purple dust bursts, the tower wobbles, their hats fly off."""
    fb = W.brick("FlyBrick", (0, 0, 0), 0, {'paste': bpy.data.materials["M_paste"]}, bpy.context.scene.collection)
    t_land = 0.75
    land = (0.0, 0.0, TOWER_TOP + W.BRICK[2] / 2)
    land = (0.2, 0.0, TOWER_TOP + W.BRICK[2] / 2)
    # frame 1: the brick is already huge in the lens, spinning, on its way up to the top of the wall
    key_path(fb, [(r0, (0.30, -3.55, 1.30)), (F_('S01', 0.22), (0.30, -2.9, 2.6)), (F_('S01', 0.5), (0.26, -1.4, 5.6)), (F_('S01', t_land), land), (r1, land)], 'BEZIER')
    for f, rz, rx in ((r0, 1.6, 1.1), (F_('S01', t_land), 0.0, 0.0), (r1, 0.0, 0.0)):
        fb.rotation_euler = (rx, 0, rz); fb.keyframe_insert("rotation_euler", frame=f)
    agents_at_tower('S01', cam_o, t_pop=t_land + 0.03 + 4 / 30)
    # the impact knocks three loose bricks off the top: they tumble down and thud into the dirt right by the agents' feet
    for k, (x, y, dl, spin) in enumerate(((-0.15, -0.9, 0.55, 3.0), (0.45, -1.1, 0.68, -2.4), (-1.35, -0.7, 0.62, 2.2))):
        lb = W.brick(f"LooseBrick{k}", (0, 0, 0), 0, {'paste': bpy.data.materials["M_paste"]}, bpy.context.scene.collection)
        ta = t_land + 0.02 * k; tb = ta + dl
        top = (x * 0.4, -0.05, TOWER_TOP + 0.1)
        key_path(lb, [(r0, top), (F_('S01', ta), top), (F_('S01', ta + dl * 0.35), (x * 0.7, y * 0.45, TOWER_TOP + 0.35)), (F_('S01', tb), (x, y, W.BRICK[2] / 2)), (r1, (x, y, W.BRICK[2] / 2))], 'BEZIER')
        for f, a in ((F_('S01', ta), 0.0), (F_('S01', tb), spin), (r1, spin)):
            lb.rotation_euler = (a * 0.5, a * 0.2, a); lb.keyframe_insert("rotation_euler", frame=f)
        lb["allow_air"] = 1
    dm = dust_material("M_dust_purple", (0.58, 0.32, 0.66), 0.85, F_('S01', t_land), r1 + 10, speed=0.03)
    dd = dust_card("brickdust", (0.2, 0.0, TOWER_TOP - 0.1), 2.6, 1.2, cam_o, dm)
    dd.scale = (0.05,) * 3; dd.keyframe_insert("scale", frame=F_('S01', t_land)); dd.scale = (1.0,) * 3; dd.keyframe_insert("scale", frame=F_('S01', t_land + 0.35))
    dd.scale = (1.25,) * 3; dd.keyframe_insert("scale", frame=r1)
    # camera: low hero angle close to the agents, tilts up with the brick, settles on wall + agents (no shake)
    cam_keys(cam_o, [(r0, (0.05, -4.15, 0.6), (0.2, -1.5, 2.0)), (F_('S01', t_land), (0.03, -4.25, 0.55), (0.05, 0.0, 2.3)), (r1, (0.03, -4.4, 0.55), (0.05, 0.0, 2.3))], [(r0, 21), (F_('S01', t_land), 20), (r1, 20)])
    return dict(samples=4, mblur=True)

def vint_pose(**kw):
    p = Pose(eyes='dot', brows='raised', mouth='grin')
    for k, v in kw.items(): setattr(p, k, v)
    return p

def S02(cam_o, f0, f1, r0, r1):
    """...boiled his harvest: the winemaker tips a basket of grapes into the boiling cauldron and stirs the thick purple paste."""
    cx, cy = -5.5, 6.0
    def d(c, t):
        st = math.sin(t * 6)
        p = vint_pose(look=-0.6, mouth=step(t, [(0, 'grin'), (1.2, 'smile')]), rprop='paddle', ra=(-150 + 20 * st, -120 + 20 * st), prop_ang=-25 + 15 * st, la=(200, 230), sweat=1)
        draw_character(c, V['vint'], p)
    m = seq("vint", 'S02', d, box=(-620, -1350, 520, 80)); put("vint", 'S02', m, (cx + 1.3, cy - 0.9, 0), cam_o)
    stm = dust_material("M_steam", (0.96, 0.95, 0.94), 0.55, r0, r1 + 10, speed=0.05)
    st_ = dust_card("steam", (cx, cy, 1.55), 1.0, 1.1, cam_o, stm)
    key_path(st_, [(r0, (cx, cy, 1.55)), (r1, (cx, cy, 2.1))])
    def gr(c, t):    # grapes tumbling from the basket into the pot
        rr = random.Random(2)
        for k in range(26):
            t0 = rr.uniform(0.0, 0.8); u = t - t0
            if u < 0 or u > 0.6: continue
            x = rr.uniform(-80, 80) - 60 * u; y = -380 + 900 * u * u + rr.uniform(-20, 20)
            c.drawPath(circle_path(x, y, 18), P(C('#5b1f6e'))); c.drawPath(circle_path(x, y, 18), ink(3))
    jl = bpy.data.objects["JuiceSurface"]
    for f, z in ((r0, 1.15), (r1, 1.16)): jl.location.z = z; jl.keyframe_insert("location", frame=f, index=2)
    cam_keys(cam_o, [(r0, (cx + 1.1, cy - 3.2, 2.2), (cx + 0.55, cy, 1.25)), (r1, (cx + 1.0, cy - 2.8, 2.05), (cx + 0.62, cy, 1.25))], [(r0, 29), (r1, 29.5)])
    dof(cam_o, dist=3.0, fstop=4.0)
    return dict(samples=4)

def S03(cam_o, f0, f1, r0, r1):
    """...and stacked them right in front of federal agents: he slaps brick after brick onto a growing pile right between the two agents."""
    M = {'paste': bpy.data.materials["M_paste"]}; C_ = bpy.context.scene.collection
    bx, by = 0.05, -2.35
    per = 0.32; n = 0
    for layer in range(6):
        for i in range(2):
            k = layer * 2 + i; ta = 0.15 + k * per * 0.5
            o = W.brick(f"Pile{k}", (bx - 0.19 + i * 0.38, by, layer * W.BRICK[2] + W.BRICK[2] / 2), 0, M, C_)
            fa = F_('S03', ta)
            o.scale = (0.001,) * 3; o.keyframe_insert("scale", frame=min(fa - 1, r1)); o.keyframe_insert("scale", frame=r0)
            o.scale = (1.0,) * 3; o.keyframe_insert("scale", frame=min(fa + 1, r1))
    def d(c, t):
        ph = ((t - 0.15) / (per * 0.5)) % 1.0
        p = vint_pose(look=-0.1, mouth='grin', brows='raised', ra=(-30 + 70 * ph, -70 + 90 * ph), rprop='brick' if ph < 0.6 else None, prop_ang=0,
                      la=(150, 120), lean=6 * math.sin(ph * math.pi))
        draw_character(c, V['vint'], p)
    m = seq("vint", 'S03', d, box=(-520, -1350, 520, 80)); put("vint", 'S03', m, (bx + 0.1, by + 0.55, 0.0), cam_o)
    for k, (lk, (x, y), side) in enumerate((('agent1', (-0.95, -2.55), 1), ('agent2', (1.05, -2.5), -1))):
        def da(c, t, lk=lk, side=side, k=k):
            p = Pose(look=0.45 * side, look_y=0.2, eyes='dot', brows='furrow', mouth=step(t, [(0, 'flat'), (1.0 + k * 0.3, 'frown')]),
                     la=(150, 30) if k == 0 else (110, 100), ra=(30, 150) if k == 0 else (60, -60), rprop=None if k == 0 else 'magnifier', prop_ang=10)
            draw_character(c, V[lk], p)
        ma = seq(lk, 'S03', da); put(lk, 'S03', ma, (x, y, 0.0), cam_o)
    cam_keys(cam_o, [(r0, (0.5, -6.3, 1.45), (0.05, -2.3, 1.2)), (r1, (0.4, -5.5, 1.4), (0.05, -2.3, 1.25))], [(r0, 28), (r1, 30)])
    return dict(samples=4)

def S04(cam_o, f0, f1, r0, r1):
    """Alcohol was newly illegal: an agent slaps the PROHIBITION poster onto the board — ALCOHOL IS ILLEGAL — camera punches in."""
    px, py = -5.5, -7.66
    def d(c, t):
        hit = (t * 2.4) % 1.0
        p = Pose(look=0.5, eyes='dot', brows='angry', mouth='tight', ra=(-40 + 30 * math.sin(hit * math.pi * 2), -90 + 30 * math.sin(hit * math.pi * 2)), la=(-10, -40))
        draw_character(c, V['agent2'], p)
    m = seq("agent", 'S04', d); put("agent", 'S04', m, (px - 0.95, py - 0.3, 0.0), cam_o)
    ps = bpy.data.objects["PosterYard"]
    for f, sc_ in ((r0, 1.5), (F_('S04', 0.2), 0.92), (F_('S04', 0.32), 1.0), (r1, 1.0)):
        ps.scale = (1.05 * sc_, 1.4 * sc_, 1); ps.keyframe_insert("scale", frame=f)
    cam_keys(cam_o, [(r0, (px - 0.6, py - 4.4, 1.65), (px - 0.35, py, 1.6)), (r1, (px - 0.35, py - 2.9, 1.7), (px - 0.3, py, 1.65))], [(r0, 28), (r1, 30)])
    return dict(samples=4)

def S05(cam_o, f0, f1, r0, r1):
    """...selling one bottle meant losing his farm: he holds up a wine bottle, looks at his farmhouse — a thought bubble crosses the farm out."""
    x, y = 1.2, 12.5
    def d(c, t):
        p = vint_pose(look=step(t, [(0, 0.2), (0.6, -0.4)]), mouth=step(t, [(0, 'smile'), (0.9, 'frown')]), brows=step(t, [(0, 'raised'), (0.9, 'worried')]),
                      rprop='bottle', ra=(-40, -90), prop_ang=0, la=(110, 100), sweat=step(t, [(0, 0), (1.2, 2)]), eyes=step(t, [(0, 'dot'), (1.2, 'wide')]))
        draw_character(c, V['vint'], p)
        bubble(c, 250, -980, 'farm_x', t, appear=0.45, size=1.0)
    m = seq("vint", 'S05', d, box=(-520, -1350, 560, 80)); put("vint", 'S05', m, (x, y, 0.0), cam_o)
    cam_keys(cam_o, [(r0, (x + 1.5, y - 2.8, 1.45), (x - 0.1, y + 1.2, 1.75)), (r1, (x + 1.25, y - 2.4, 1.45), (x - 0.1, y + 1.2, 1.8))], [(r0, 28), (r1, 30)])
    dof(cam_o, dist=2.9, fstop=4.0)
    return dict(samples=4)

def S06(cam_o, f0, f1, r0, r1):
    """...and going straight to prison: night falls, iron bars slam down in front of him; he grips them, sweating."""
    x, y = 1.2, 12.5
    C_ = bpy.context.scene.collection
    iron = bpy.data.materials.get("M_iron")
    if iron is None:      # the world no longer uses M_iron (cupboard is a shell now), so it is not saved in world.blend
        iron = bpy.data.materials.new("M_iron"); iron.use_nodes = True; b_ = iron.node_tree.nodes["Principled BSDF"]
        b_.inputs["Base Color"].default_value = (0.10, 0.10, 0.11, 1); b_.inputs["Metallic"].default_value = 0.8; b_.inputs["Roughness"].default_value = 0.5
    bars = bpy.data.objects.new("Bars", None); C_.objects.link(bars)
    for k in range(9): W.box(f"Bar{k}", (0.05, 0.05, 2.6), (-1.0 + k * 0.25, 0, 1.3), iron, C_).parent = bars
    for zz in (0.12, 2.48): W.box("BarRail", (2.2, 0.07, 0.07), (0.0, 0, zz), iron, C_).parent = bars
    key_path(bars, [(r0, (x, y - 0.75, 3.2)), (F_('S06', 0.22), (x, y - 0.75, 0.0)), (r1, (x, y - 0.75, 0.0))], 'LINEAR')
    def d(c, t):
        g = t > 0.35
        p = vint_pose(look=0.0, eyes='wide', brows='worried', mouth='wavy' if g else 'o', ra=(-60, -110) if g else (70, 80), la=(-120, -70) if g else (110, 100), sweat=2)
        draw_character(c, V['vint'], p)
    m = seq("vint", 'S06', d); put("vint", 'S06', m, (x, y, 0.0), cam_o)
    bpy.ops.object.light_add(type='SPOT', location=(x, y - 3.0, 4.2)); sp = bpy.context.active_object; sp.data.energy = 900; sp.data.spot_size = math.radians(40)
    sp.data.color = (0.75, 0.82, 1.0); sp.rotation_euler = (math.radians(35), 0, 0)
    cam_keys(cam_o, [(r0, (x + 0.2, y - 3.8, 1.55), (x, y, 1.65)), (r1, (x + 0.15, y - 3.3, 1.55), (x, y, 1.7))], [(r0, 32), (r1, 34)])
    return dict(samples=4)

def S07(cam_o, f0, f1, r0, r1):
    """Other farmers watched him box up dry grape paste and laughed: he packs a box; the neighbours at the fence point and howl."""
    def d(c, t):
        p = vint_pose(look=-0.45, mouth='tight', brows='furrow', rprop='box', ra=(40 + 10 * math.sin(t * 5), -10), prop_ang=0, la=(150, 120), lean=2 * math.sin(t * 3))
        draw_character(c, V['vint'], p)
    m = seq("vint", 'S07', d); put("vint", 'S07', m, (3.7, -8.35, 0.0), cam_o)
    for k, (lk, x) in enumerate((('farmer1', 4.4), ('farmer2', 5.0))):
        def df(c, t, lk=lk, k=k):
            b = abs(math.sin(t * 9 + k))
            p = Pose(look=-0.5, eyes='dot', brows='raised', mouth='shout', lean=-6 * b if k != 1 else 8 * b, y=-12 * b,
                     ra=(60, 70), la=(190, 200))
            if k == 0: p.la = (180, 185)          # pointing at him
            if k == 1: p.ra = (-150, -120); p.la = (-30, -60)     # arms up, howling
            draw_character(c, V[lk], p); laugh_tears(c, t + k * 0.3)
        mf = seq(f"f{k}", 'S07', df); put(f"f{k}", 'S07', mf, (x, -9.55, 0.0), cam_o)
    cam_keys(cam_o, [(r0, (4.1, -6.3, 1.25), (4.1, -9.0, 1.0)), (r1, (4.1, -6.4, 1.25), (4.1, -9.0, 1.0))], [(r0, 24), (r1, 24.3)])
    return dict(samples=4)

def S08(cam_o, f0, f1, r0, r1):
    """"Nobody's buying solid juice!": a farmer turns a brick upside down over a cup and shakes it — nothing pours. You're finished."""
    x, y = 4.0, -9.7
    def d(c, t):
        sh = 18 * math.sin(t * 22) if 0.3 < t < 1.6 else 0
        p = Pose(look=0.2, eyes='dot', brows='raised', mouth=step(t, [(0, 'grin'), (1.7, 'shout')]), rprop='brick', ra=(-40, -100 + sh * 0.3), prop_ang=180 + sh,
                 lprop='cup', la=(90, 40))
        if t > 1.9: p.rprop = None; p.ra = (-60, -120)
        draw_character(c, V['farmer2'], p)
        bubble(c, 300, -960, 'cup_x', t, appear=0.9, size=0.85)
        if t > 1.9: laugh_tears(c, t)
    m = seq("farmer", 'S08', d, box=(-520, -1300, 600, 80)); put("farmer", 'S08', m, (x, y, 0.0), cam_o)
    cam_keys(cam_o, [(r0, (x + 0.06, y - 2.45, 1.35), (x + 0.06, y, 1.4)), (r1, (x + 0.06, y - 2.35, 1.35), (x + 0.06, y, 1.42))], [(r0, 27), (r1, 28)])   # his side of the fence: the yard + wall behind him
    dof(cam_o, dist=2.7, fstop=3.2)
    return dict(samples=4)

SX = W.STORE.x
def S09(cam_o, f0, f1, r0, r1):
    """Even federal agents inspected a brick at the store: one holds the brick up by his face and stares at it, the other peers at it through a magnifying glass."""
    for k, (lk, x, y) in enumerate((('agent1', SX - 0.28, -0.3), ('agent2', SX + 0.34, 0.0))):
        def d(c, t, lk=lk, k=k):
            bob = 6 * math.sin(t * 4)
            if k == 0:   # brick held up beside his head (screen right), eyes on it
                p = Pose(look=0.7, eyes='wide', brows='furrow', mouth=step(t, [(0, 'tight'), (1.4, 'o')]), rprop='brick', ra=(-20, -70 + bob), prop_ang=0, la=(110, 100), head_tilt=4)
            else:        # magnifier held up beside his head (screen left) — right over the brick
                p = Pose(look=-0.7, eyes='wide', brows='raised', mouth='tight', lprop='magnifier', la=(200 - bob, 250), prop_ang=10, ra=(70, 80), head_tilt=-4)
            draw_character(c, V[lk], p)
        m = seq(lk, 'S09', d); put(lk, 'S09', m, (x, y, 0.0), cam_o)
    cam_keys(cam_o, [(r0, (SX + 0.03, -2.2, 1.6), (SX + 0.03, 0.3, 1.12)), (r1, (SX + 0.03, -2.0, 1.6), (SX + 0.03, 0.3, 1.14))], [(r0, 24), (r1, 25)])
    dof(cam_o, dist=2.1, fstop=4.0)
    return dict(samples=4)

def S10(cam_o, f0, f1, r0, r1):
    """...walked out empty-handed, not a drop of alcohol inside: shakes it over a glass — nothing; shows empty hands, shrugs; they leave."""
    def d(c, t):
        if t < 1.3:
            sh = 16 * math.sin(t * 22)
            p = Pose(look=-0.2, eyes='dot', brows='furrow', mouth='tight', rprop='brick', ra=(-50, -110), prop_ang=180 + sh, lprop='cup', la=(80, 30))
        else:
            p = Pose(look=0.0, eyes='dot', brows='worried', mouth='wavy', la=(200, 300), ra=(-20, -60), lean=2 * math.sin(t * 4))   # palms up: empty-handed
        draw_character(c, V['agent2'], p)
        if 0.6 < t < 1.3:
            bubble(c, 200, -960, 'cup_x', t, appear=0.6, size=0.72)
    m = seq("agent2", 'S10', d, box=(-560, -1300, 600, 80)); put("agent2", 'S10', m, (SX + 0.25, -0.4, 0.0), cam_o)
    def d1(c, t):
        if t < 2.2:
            p = Pose(look=0.4, eyes='dot', brows='raised', mouth='flat', la=(200, 300), ra=(-20, -60))
        else:   # walks out toward the door (screen right), facing the way he goes
            w = walk(t, 1.4, 22); p = Pose(look=0.6, ll=w['ll'], rl=w['rl'], y=w['y'], la=w['la'], ra=w['ra'], eyes='dot', brows='furrow', mouth='frown')
        draw_character(c, V['agent1'], p)
    m1 = seq("agent1", 'S10', d1); o1 = put("agent1", 'S10', m1, (SX - 0.55, -0.3, 0.0), cam_o, allow_cut="any")   # walks out of frame on purpose
    key_path(o1, [(r0, (SX - 0.55, -0.3, 0.0)), (F_('S10', 2.2), (SX - 0.55, -0.3, 0.0)), (r1, (SX + 1.5, -0.9, 0.0))], 'LINEAR')
    follow_contacts()
    hb = boxmesh = bpy.data.objects["CounterBox0"]
    cam_keys(cam_o, [(r0, (SX + 0.0, -2.2, 1.6), (SX + 0.0, 0.3, 1.15)), (r1, (SX + 0.1, -2.35, 1.6), (SX + 0.1, 0.3, 1.15))], [(r0, 22), (r1, 22)])
    return dict(samples=4)

def S11(cam_o, f0, f1, r0, r1):
    """Yet within weeks, lines wrapped around every block: street level — a queue runs from the GROCERY door down the boardwalk past us; crane up to see it go on."""
    TX = W.STREET.x; A = coll("Queue"); rnd = random.Random(11)
    looks = ('cust1', 'cust2', 'cust3', 'cust4', 'farmer1', 'farmer2', 'agent2')
    metas = {}
    for k, lk in enumerate(looks):          # one looping idle per look (bounce on toes, crane toward the door)
        def d(c, t, lk=lk, k=k):
            ph = t * 2.2 + k * 0.9; b_ = abs(math.sin(ph * math.pi))
            p = Pose(y=-18 * b_, look=-0.55, brows='raised', mouth=('grin', 'smile', 'o', 'grin')[k % 4], lean=-4 + 3 * math.sin(ph),
                     ra=(40, -10) if k % 3 == 0 else (68, 80), rprop='box' if k % 3 == 0 else None, la=(200, 250) if k % 3 == 1 else (112, 100))
            draw_character(c, V[lk], p)
        metas[lk] = seq(lk, 'S11', d)
    def qcard(nm, m_, lk, loc, cam_obj, start):
        o = card(f"C_S11_{nm}", f"{SPR}/S11_{lk}", m_[0], loc, cam_obj, start=start, cyclic=True); o["allow_cut"] = "any"; return o
    for i in range(46):                      # boardwalk y=6.2, from the door (x=TX+1.5) to the corner and beyond
        x = TX + 1.6 + i * 0.92 + rnd.uniform(-0.12, 0.12); y = 6.2 + rnd.uniform(-0.45, 0.35)
        lk = looks[rnd.randrange(len(looks))]
        qcard(f"q{i}", metas[lk], lk, (x, y, 0.2), cam_o, r0 - rnd.randrange(0, 40))
    for i in range(10):                      # ...and round the corner up the cross street
        qcard(f"qx{i}", metas[looks[i % len(looks)]], looks[i % len(looks)], (TX + 46.4 + rnd.uniform(-0.3, 0.3), 9.0 + i * 0.95, 0.2), cam_o, r0 - rnd.randrange(0, 40))
    cam_keys(cam_o, [(r0, (TX + 25.0, 4.3, 1.55), (TX + 0.0, 6.9, 2.4)), (r1, (TX + 26.5, 3.9, 3.6), (TX + 0.0, 7.0, 1.6))], [(r0, 24), (r1, 24)])   # down the line: it recedes to the GROCERY sign
    return dict(samples=4)

def S12(cam_o, f0, f1, r0, r1):
    """...millions of bricks vanished off the shelves: customers grab box after box; the shelves empty in seconds."""
    rnd = random.Random(12)
    boxes = sorted([o for o in bpy.data.objects if o.name.startswith("ShelfBox_")], key=lambda o: rnd.random())
    n = len(boxes); r_ = r1 - r0
    for i, o in enumerate(boxes):
        fv = r0 + 6 + int(i / n * (r_ - 18))
        o.scale = (1, 1, 1); o.keyframe_insert("scale", frame=fv); o.scale = (0.001,) * 3; o.keyframe_insert("scale", frame=fv + 3)
        for fc in _fcurves(o.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    for k, (lk, x) in enumerate((('cust1', SX - 0.62), ('cust3', SX + 0.62))):
        def d(c, t, lk=lk, k=k):
            ph = (t * 1.8 + k * 0.27) % 1.0
            reach = ph < 0.5
            p = Pose(facing='back', ra=(-70, -100) if reach else (40, -10), la=(-110, -80) if reach else (140, 190), rprop=None if reach else 'box', lean=3 * math.sin(t * 5))
            draw_character(c, V[lk], p)
        m = seq(lk, 'S12', d); put(lk, 'S12', m, (x, 2.55 + 0.05 * k, 0.0), cam_o)
    cam_keys(cam_o, [(r0, (SX, 0.55, 1.5), (SX, 3.4, 1.65)), (r1, (SX, 0.75, 1.5), (SX, 3.4, 1.68))], [(r0, 18), (r1, 18.5)])
    return dict(samples=4)

def hero_box(name="HeroBox"):
    M = {'box_front': bpy.data.materials["M_boxfront"], 'box_back': bpy.data.materials["M_boxback"], 'card': bpy.data.materials["M_card"]}
    b = W.boxmesh_uv(name, (0.62, 0.42, 0.62), [M['box_front'], M['box_back'], M['card']], bpy.context.scene.collection)
    return b

def S13(cam_o, f0, f1, r0, r1):
    """The secret was printed right on the back of the box: the box spins round on the counter — WARNING — camera pushes into the label."""
    b = hero_box(); b.location = (SX - 0.2, 0.62, 1.11 + 0.31)
    for f, a in ((r0, 0.0), (F_('S13', 0.55), 0.0), (F_('S13', 1.25), 180.0), (r1, 180.0)):
        b.rotation_euler = (0, 0, math.radians(a)); b.keyframe_insert("rotation_euler", frame=f, index=2)
    for o in bpy.data.objects:
        if o.name.startswith("CounterBox"): o.hide_render = True
    def d(c, t):   # the winemaker behind the counter taps the label
        p = vint_pose(look=-0.3, mouth=step(t, [(0, 'smirk'), (1.6, 'grin')]), eyes='dot', brows='raised', ra=(150, 200) if t > 1.4 else (70, 80), la=(110, 100))
        draw_character(c, V['vint'], p)
    m = seq("vint", 'S13', d); put("vint", 'S13', m, (SX + 0.55, 1.35, 0.0), cam_o, allow_cut='any')   # the push-in to the label crops him on purpose
    cam_keys(cam_o, [(r0, (SX - 0.2, -1.4, 1.55), (SX - 0.2, 0.62, 1.4)), (F_('S13', 1.3), (SX - 0.2, -0.75, 1.45), (SX - 0.2, 0.62, 1.42)),
                     (r1, (SX - 0.2, -0.38, 1.43), (SX - 0.2, 0.62, 1.42))], [(r0, 30), (F_('S13', 1.3), 32), (r1, 34)])
    return dict(samples=4)

def S14(cam_o, f0, f1, r0, r1):
    """After dissolving this brick in a gallon of water: a hand drops a brick into the glass jar — the water swirls purple."""
    j = bpy.data.objects["Jug"]; jx, jy, jz = j.location
    M = {'paste': bpy.data.materials["M_paste"]}
    sb = W.box("SmallBrick", (0.2, 0.12, 0.08), (0, 0, 0), M['paste'], bpy.context.scene.collection, bevel=0.01)
    key_path(sb, [(r0, (jx, jy, jz + 0.85)), (F_('S14', 0.3), (jx, jy, jz + 0.85)), (F_('S14', 0.62), (jx, jy, jz + 0.12)), (r1, (jx, jy, jz + 0.06))], 'LINEAR')
    for f, a in ((r0, 0.0), (F_('S14', 0.62), 35.0), (r1, 50.0)):
        sb.rotation_euler = (math.radians(a * 0.4), 0, math.radians(a)); sb.keyframe_insert("rotation_euler", frame=f)
    lm = bpy.data.materials["M_liquid"]; bc = lm.node_tree.nodes["Principled BSDF"].inputs["Base Color"]; tw = lm.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"]
    for f, col, tr in ((r0, (0.55, 0.75, 0.85, 1), 0.6), (F_('S14', 0.65), (0.55, 0.75, 0.85, 1), 0.6), (F_('S14', 1.5), (0.22, 0.03, 0.26, 1), 0.15), (r1, (0.22, 0.03, 0.26, 1), 0.15)):
        bc.default_value = col; bc.keyframe_insert("default_value", frame=f); tw.default_value = tr; tw.keyframe_insert("default_value", frame=f)
    def sw(c, t):   # swirl marks on the surface as it dissolves
        if t < 0.65 or t > 1.7: return
        a = int(255 * min(1, (t - 0.65) / 0.2) * min(1, (1.7 - t) / 0.3))
        for k in range(3):
            r_ = 60 + k * 40; ang = t * 6 + k
            p_ = skia.Path(); p_.addArc(skia.Rect(-r_, -r_ * 0.3, r_, r_ * 0.3), math.degrees(ang) % 360, 220); c.drawPath(p_, P(skia.Color(240, 230, 250, a), 'stroke', 7))
    s_ = seq("swirl", 'S14', sw, box=(-200, -80, 200, 80)); put("swirl", 'S14', s_, (jx, jy, jz + 0.31), cam_o, contact=False, shadow=False, allow_air=True)
    cam_keys(cam_o, [(r0, (jx + 0.32, jy - 0.95, jz + 0.95), (jx, jy, jz + 0.16)), (r1, (jx + 0.26, jy - 0.78, jz + 0.80), (jx, jy, jz + 0.14))], [(r0, 30), (r1, 32)])
    dof(cam_o, focus_obj=j, fstop=3.5)
    return dict(samples=4, bounces=8)

def hide_table():
    for o in bpy.data.objects:
        q = o
        while q is not None:
            if q.name.startswith(("KitchenTable", "Jug")): o.hide_render = True; break
            q = q.parent

def S15(cam_o, f0, f1, r0, r1):
    """...do NOT leave the jug in a dark cupboard for twenty days: the cupboard door swings shut on the jar; the calendar races 1 -> 20."""
    hz = bpy.data.objects["CupDoorHinge"]
    for f, a in ((r0, -105.0), (F_('S15', 0.25), -105.0), (F_('S15', 0.75), 0.0), (r1, 0.0)):
        hz.rotation_euler = (0, 0, math.radians(a)); hz.keyframe_insert("rotation_euler", frame=f, index=2)
    lm2 = bpy.data.materials["M_liquid2"].node_tree.nodes["Principled BSDF"]
    lm2.inputs["Base Color"].default_value = (0.22, 0.03, 0.26, 1); lm2.inputs["Transmission Weight"].default_value = 0.15
    cal = bpy.data.objects["Calendar"]; t_ = [n for n in cal.active_material.node_tree.nodes if n.type == 'TEX_IMAGE'][0]
    # pages 1..20 between t=0.9 s and t=2.6 s (sequence frame offset driven by keyframes)
    iu = t_.image_user; iu.frame_start = 1; iu.use_auto_refresh = True; iu.frame_duration = 20
    a0 = F_('S15', 0.9); a1 = F_('S15', 2.6)
    for f in range(r0, r1 + 1):
        k = 0 if f < a0 else min(19, int((f - a0) / max(1, (a1 - a0)) * 19 + 0.5))
        iu.frame_offset = k - 19; iu.keyframe_insert("frame_offset", frame=f)
    for fc in _fcurves(cal.active_material.node_tree.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    hide_table()
    cam_keys(cam_o, [(r0, (297.2, -2.35, 1.35), (296.8, -0.2, 1.2)), (F_('S15', 0.8), (297.05, -2.0, 1.4), (296.8, -0.3, 1.3)), (r1, (296.85, -1.45, 1.4), (296.8, -0.3, 1.36))], [(r0, 26), (F_('S15', 0.8), 26), (r1, 30)])
    return dict(samples=4, bounces=8)

def S16(cam_o, f0, f1, r0, r1):
    """...because then it would turn into wine: the door bursts open — the jar is deep ruby red and glowing; the customer's jaw drops."""
    hz = bpy.data.objects["CupDoorHinge"]
    for f, a in ((r0, 0.0), (F_('S16', 0.15), 0.0), (F_('S16', 0.45), -98.0), (r1, -100.0)):
        hz.rotation_euler = (0, 0, math.radians(a)); hz.keyframe_insert("rotation_euler", frame=f, index=2)
    lm2 = bpy.data.materials["M_liquid2"].node_tree.nodes["Principled BSDF"]
    lm2.inputs["Base Color"].default_value = (0.22, 0.0, 0.03, 1); lm2.inputs["Transmission Weight"].default_value = 0.12
    lm2.inputs["Emission Color"].default_value = (0.9, 0.05, 0.1, 1); lm2.inputs["Emission Strength"].default_value = 0.45
    bpy.ops.object.light_add(type='POINT', location=(W.STORE.x - 3.2, -0.05, 1.25)); pl = bpy.context.active_object; pl.data.energy = 25; pl.data.color = (1.0, 0.25, 0.25)
    hide_table()
    kx, ky = W.STORE.x - 3.0, -1.6
    def d(c, t):
        p = Pose(look=-0.4, eyes=step(t, [(0, 'dot'), (0.45, 'wide')]), brows='raised', mouth=step(t, [(0, 'flat'), (0.45, 'o'), (1.2, 'grin')]), la=(200, 240), ra=(-20, -60))
        draw_character(c, V['cust3'], p); pop_lines(c, 0, head_y(), t - 0.45)
    m = seq("cust", 'S16', d); put("cust", 'S16', m, (297.65, -0.2, 0.0), cam_o)
    cam_keys(cam_o, [(r0, (297.35, -1.95, 1.35), (297.2, -0.3, 1.15)), (r1, (297.33, -1.85, 1.33), (297.18, -0.3, 1.14))], [(r0, 22), (r1, 22.5)])
    return dict(samples=4, bounces=8)

def S17(cam_o, f0, f1, r0, r1):
    """He gave America the exact recipe while begging them to obey the law: he wags a finger and winks; customers wink back, arms full."""
    def d(c, t):
        wag = math.sin(t * 9)
        wink = 1.8 < t < 2.3
        p = vint_pose(look=0.0, eyes='wink' if wink else 'dot', brows='raised', mouth='smirk', ra=(-70 + 10 * wag, -110 + 25 * wag), lprop='box:back', la=(140, 190))
        draw_character(c, V['vint'], p)
    m = seq("vint", 'S17', d); put("vint", 'S17', m, (SX + 0.02, -0.65, 0.0), cam_o)
    for k, (lk, x) in enumerate((('cust1', SX - 0.75), ('cust2', SX + 0.76))):
        def dc(c, t, lk=lk, k=k):
            wink = 2.4 + k * 0.15 < t < 2.9 + k * 0.15
            p = Pose(facing='front', look=0.3, eyes='wink' if wink else 'dot', brows='raised', mouth='grin' if t > 2.4 else 'smile', rprop='box', ra=(40, -10), la=(112, 100))
            draw_character(c, V[lk], p)
        mc = seq(lk, 'S17', dc); put(lk, 'S17', mc, (x, 0.0 - 0.08 * k, 0.0), cam_o)
    for o in bpy.data.objects:
        if o.name.startswith("CounterBox"): o.hide_render = True
    cam_keys(cam_o, [(r0, (SX + 0.0, -2.65, 1.42), (SX + 0.0, 0.6, 1.25)), (r1, (SX + 0.0, -2.5, 1.42), (SX + 0.0, 0.6, 1.27))], [(r0, 21), (r1, 21.5)])
    return dict(samples=4)

def S18(cam_o, f0, f1, r0, r1):
    """...and it all started the day — loop: back in the yard he grabs the first brick off the table and hurls it straight at us (-> S01)."""
    def d(c, t):
        u = ease((t - 0.55) / 0.35)
        p = vint_pose(look=0.0, eyes='dot', brows='raised', mouth=step(t, [(0, 'smirk'), (0.5, 'grin')]),
                      ra=kf(t, [(0, (40, -10)), (0.5, (-120, -160)), (0.9, (-60, -60))]), rprop='brick' if t < 0.88 else None, prop_ang=0, la=(150, 120), lean=kf(t, [(0, 0), (0.5, -8), (0.9, 10)]))
        draw_character(c, V['vint'], p)
    m = seq("vint", 'S18', d, box=(-520, -1350, 520, 80)); put("vint", 'S18', m, (0.6, -1.4, 0.0), cam_o)
    fb = W.brick("ThrowBrick", (0, 0, 0), 0, {'paste': bpy.data.materials["M_paste"]}, bpy.context.scene.collection)
    fb.hide_render = True; fb.keyframe_insert("hide_render", frame=r0)
    fb.hide_render = False; fb.keyframe_insert("hide_render", frame=F_('S18', 0.88))
    key_path(fb, [(F_('S18', 0.88), (0.75, -1.55, 1.75)), (r1, (0.76, -3.15, 1.40))], 'LINEAR')   # ends filling the lens -> S01 frame 1 has it flying away
    for f, rz in ((F_('S18', 0.88), 0.0), (r1, 1.2)): fb.rotation_euler = (0.9 * (f > F_('S18', 0.88)), 0, rz); fb.keyframe_insert("rotation_euler", frame=f)
    cam_keys(cam_o, [(r0, (0.72, -3.85, 1.35), (0.6, -1.4, 1.3)), (r1, (0.74, -3.55, 1.38), (0.66, -1.4, 1.35))], [(r0, 24), (r1, 24)])
    return dict(samples=4, mblur=True)
def army_lod(cam_o, r0, r1):
    """Distant army strips: prefiltered (1/4 res) animated sequence beyond 25 m, static 1/8 image beyond 110 m.
    Cycles has no mipmaps; full-res sprites minified 5-20x shimmer and boil when the camera moves."""
    sc = bpy.context.scene; cams = []
    for f in (r0, (r0 + r1) // 2, r1):
        sc.frame_set(f); cams.append(cam_o.matrix_world.translation.copy())
    emit = 0.72 * 2 ** (-sc.view_settings.exposure); n_q = n_f = 0
    for o in list(bpy.data.objects):
        if o.type != 'MESH' or not o.material_slots or not o.material_slots[0].material: continue
        mn = o.material_slots[0].material.name
        if not mn.startswith('M_strip_'): continue
        key = mn[len('M_strip_'):]
        sc.frame_set((r0 + r1) // 2)
        d = min((o.matrix_world.translation - c).length for c in cams)
        if d < 25: continue
        if d < 110:
            m = bpy.data.materials.get(f"M_stripq_{key}")
            if m is None:
                m = card_material(f"M_stripq_{key}", f"{SPR}/strip_{key}_q/0001.png", 12, True, emit=emit, diffuse=0.45, start=1, offset=0)
                for nd in m.node_tree.nodes:
                    if nd.type == 'TEX_IMAGE': nd.interpolation = 'Linear'
            n_q += 1
        else:
            m = bpy.data.materials.get(f"M_stripfar_{key}")
            if m is None:
                m = card_material(f"M_stripfar_{key}", f"{SPR}/strip_{key}_far.png", 1, False, emit=emit, diffuse=0.45)
                for nd in m.node_tree.nodes:
                    if nd.type == 'TEX_IMAGE': nd.interpolation = 'Linear'
            n_f += 1
        o.material_slots[0].material = m
    sc.frame_set(r0)
    if n_q or n_f: print("ARMY LOD", n_q, "quarter-res,", n_f, "static far")

def cal_day(day, r0, r1):
    cal = bpy.data.objects["Calendar"]; iu = [n for n in cal.active_material.node_tree.nodes if n.type == 'TEX_IMAGE'][0].image_user
    iu.frame_start = 1; iu.use_cyclic = False
    iu.frame_offset = day - 20          # Blender clamps the sequence frame to [1, 20] BEFORE adding the offset (scene frames are > 20)

def run(sid, mode='preview'):
    r0, r1, f0, f1 = frange(sid)
    a, b, light, _ = SHOTS[sid]
    s = open_world()
    set_light(light)
    comp(light, vignette=0, bloom=0)
    cam_o = cam(name="Cam_" + sid, lens=30)
    s.frame_set(r0)
    if "Calendar" in bpy.data.objects: cal_day(1 if sid < 'S15' else 20, r0, r1)
    opts = globals()[sid](cam_o, f0, f1, r0, r1) or {}
    s.cycles.max_bounces = 2; s.cycles.diffuse_bounces = 2; s.cycles.glossy_bounces = 1
    s.cycles.transparent_max_bounces = 64      # deep crowds: many overlapping alpha cards (8 renders them black)
    if opts.get('bounces'): s.cycles.max_bounces = opts['bounces']; s.cycles.transmission_bounces = opts['bounces']; s.cycles.glossy_bounces = 4
    army_lod(cam_o, r0, r1)
    s.cycles.filter_width = 1.7
    hide_c = opts.get('hide', None)
    if hide_c and hide_c in bpy.data.collections: bpy.data.collections[hide_c].hide_render = True
    spp = opts.get('spp', 4)
    out = f"{ROOT}/renders/{sid}"
    if mode == 'preview':
        s.render.resolution_percentage = 50; s.cycles.samples = 4
        os.makedirs(ROOT + "/qa/prev_shots", exist_ok=True)
        for k, f in enumerate((r0 + HANDLE, (r0 + r1) // 2, r1 - HANDLE)):
            s.frame_set(f); s.render.filepath = f"{ROOT}/qa/prev_shots/{sid}_{k}.png"
            t0 = time.time(); bpy.ops.render.render(write_still=True); print("PREV", sid, f, round(time.time() - t0, 1))
    elif mode == 'test':
        spp_t = int(os.environ.get('SPP', spp)); n = int(os.environ.get('N', 16))
        m = (r0 + r1) // 2; a_ = int(os.environ.get('F0', m - n // 2))
        o = f"{ROOT}/qa/test/{sid}_{spp_t}{os.environ.get('TAG','')}"
        import shutil; shutil.rmtree(o, ignore_errors=True)
        t0 = time.time(); render_frames(o, a_, a_ + n - 1, spp_t, opts.get('mblur', False))
        print("TEST", sid, spp_t, n, round((time.time() - t0) / n, 1), "s/frame")
    elif mode == 'still':
        f = int(sys.argv[3]) if len(sys.argv) > 3 else (r0 + r1) // 2
        s.frame_set(f); s.cycles.samples = spp; s.render.filepath = f"{ROOT}/qa/still_{sid}_{f}.png"
        t0 = time.time(); bpy.ops.render.render(write_still=True); print("STILL", sid, f, round(time.time() - t0, 1))
    else:
        s.frame_start = r0; s.frame_end = r1          # QA samples the shot's own frames (saved before render_frames sets them)
        bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/renders/{sid}.blend", compress=False)
        t0 = time.time()
        render_frames(out, r0, r1, spp, opts.get('mblur', False))
        print("DONE", sid, r1 - r0 + 1, "frames", round(time.time() - t0, 1), "s")

GRADES = {}

if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'preview')
