# Shot definitions for video_004 "Empty Fort". Run: python3 shots.py SID [preview|full]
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
TOTAL = F(65.267) - 1   # 1958 frames

# id: (start_s, end_s, light, transition-in)
SHOTS = {
 'S01': (0.00, 3.40, 'dust', 'cut'),  'S02': (3.40, 5.00, 'day', 'dis'),  'S03': (5.00, 6.45, 'day', 'cut'),
 'S04': (6.45, 8.15, 'golden', 'dis'), 'S05': (8.15, 10.35, 'day', 'dis'), 'S06': (10.35, 12.25, 'dust', 'dis'),
 'S07': (12.25, 14.85, 'dust', 'dis'), 'S08': (14.85, 16.20, 'day', 'dis'), 'S09': (16.20, 19.55, 'inside', 'dis'),
 'S10': (19.55, 21.45, 'inside', 'cut'), 'S11': (21.45, 23.85, 'inside', 'dis'), 'S12': (23.85, 27.35, 'day', 'dis'),
 'S13': (27.35, 29.05, 'day', 'cut'), 'S14': (29.05, 31.55, 'day', 'dis'), 'S15': (31.55, 35.00, 'day', 'dis'),
 'S16': (35.00, 36.70, 'golden', 'dis'), 'S17': (36.70, 37.65, 'golden', 'cut'), 'S18': (37.65, 39.75, 'golden', 'dis'),
 'S19': (39.75, 42.95, 'golden', 'dis'), 'S20': (42.95, 44.45, 'golden', 'cut'), 'S21': (44.45, 46.25, 'golden', 'dis'),
 'S22': (46.25, 48.25, 'golden', 'cut'), 'S23': (48.25, 52.95, 'inside', 'dis'), 'S24': (52.95, 54.90, 'golden', 'dis'),
 'S25': (54.90, 57.40, 'ambush', 'dis'), 'S26': (57.40, 59.15, 'golden', 'cut'), 'S27': (59.15, 62.10, 'sunset', 'dis'),
 'S28': (62.10, 63.65, 'sunset', 'dis'), 'S29': (63.65, 65.267, 'sunset', 'cut'),
}
HANDLE = 4
def frange(sid):
    a, b, _, _ = SHOTS[sid]
    f0 = F(a); f1 = F(b) - 1 if sid != 'S29' else TOTAL
    return max(1, f0 - HANDLE), min(TOTAL, f1 + HANDLE), f0, f1

def lt(f, f0): return (f - f0) / FPS   # local seconds

# --------------------------------------------------------------- sprite helpers
def seq(name, sid, drawfn, box=(-450, -1000, 450, 80), ppu=1.0):
    r0, r1, _, _ = frange(sid); n = r1 - r0 + 1
    return make_seq(f"{sid}_{name}", n, lambda c, i: drawfn(c, i / FPS), box, ppu), r0

def put(name, sid, meta_r0, loc, cam_obj, seqname=None, **kw):
    meta, r0 = meta_r0
    return card(f"C_{sid}_{name}", f"{SPR}/{sid}_{seqname or name}", meta, loc, cam_obj, start=r0, **kw)

def horse_rider(c, t, look='sima', pose=None, phase_speed=1.2, speed=1.0, rear=0.0, coat='#4a2e20'):
    c.save(); c.scale(1.5, 1.5); draw_horse(c, (t * phase_speed) % 1.0, coat=coat, speed=speed, rear=rear); c.restore()
    c.save(); c.translate(-20, -495 + 60 - rear * 40); c.rotate(-rear * 12)
    p = pose or Pose(riding=True)
    p.riding = True
    draw_character(c, LOOKS[look], p); c.restore()

HB = (-560, -1500, 720, 90)   # horse+rider box

def zither_pose(t, eyes='closed', mouth='smile', brows='calm', tempo=1.0, sway=1.0):
    ph = t * 2 * math.pi * 1.6 * tempo
    return Pose(seated=True, eyes=eyes, brows=brows, mouth=mouth, head_tilt=4 * math.sin(t * 2.1) * sway, lean=1.5 * math.sin(t * 1.3) * sway,
                la=(125 + 6 * math.sin(ph), 40 + 18 * math.sin(ph * 1.5)), ra=(55 + 6 * math.sin(ph + 1.7), 140 - 18 * math.sin(ph * 1.3 + 0.5)),
                blink=(int(t * 10) % 37 == 0 and eyes == 'calm'))

# --------------------------------------------------------------- shots
def S01(cam_o, f0, f1, r0, r1):
    metas = strip_sprites()
    A = coll("Army"); rnd = random.Random(3)
    # the army seen from behind, marching on the city; the drone flies over their helmets toward the wall
    for d in range(62, 330, 13):
        nr = 8
        half = 14 + (d - 60) * 0.55
        for x in range(-int(half // 24) * 24 - 12, int(half // 24) * 24 + 13, 24):
            army_block(metas, (x + rnd.uniform(-2, 2), -d, 0), nr, 1.55, 'back', 1.3, r0, r1, A, f"blk{d}_{x}", rnd, march=1)
    dm = dust_material("M_dust_back", (0.80, 0.66, 0.50), 0.55, r0, r1, speed=0.008)
    # dust only along the front ranks, far ahead of the camera (it flies from y=-196 to -150), so it never fills the frame
    for i, d in enumerate((62, 84)):
        dust_card(f"dust_l{i}", (rnd.uniform(-10, 10), -d, -1), 120, 4.0, cam_o, dm, A)
    cam_keys(cam_o, [(r0, (2.0, -196, 15.5), (0, -60, 5.0)), (r1, (0.8, -150, 11.0), (0, 0, 8.0))], [(r0, 24), (r1, 26)])
    bpy.context.scene.cycles.transparent_max_bounces = max(bpy.context.scene.cycles.transparent_max_bounces, 24)
    return dict(samples=12)

def S02(cam_o, f0, f1, r0, r1):
    def d(c, t):
        p = Pose(eyes='dot', brows='raised', mouth='smirk', look=0.3, la=(160 - 40 * ease(t / 0.6), 200 - 50 * ease(t / 0.6)), ra=(20 + 40 * ease(t / 0.6), -20 + 50 * ease(t / 0.6)))
        p.la = (kf(t, [(0, (110, 100)), (0.35, (175, 215)), (1.4, (178, 218))])); p.ra = kf(t, [(0, (70, 80)), (0.35, (5, -35)), (1.4, (2, -38))])
        p.head_tilt = kf(t, [(0, 0), (0.4, -8)]); p.lean = 1.5 * math.sin(t * 3)
        p.y = -abs(math.sin(min(t, 0.35) / 0.35 * math.pi)) * 25
        p.rprop = 'fan'; p.prop_ang = -20
        draw_character(c, LOOKS['zhuge'], p)
    z = seq("zhuge", 'S02', d, ppu=1.1)
    put("zhuge", 'S02', z, (-24.0, -1.0, 11.08), cam_o)
    # a dropped spear and empty racks emphasise the emptiness; wind dust across the walkway
    cam_keys(cam_o, [(r0, (-27.8, -2.6, 12.25), (-24.0, -1.0, 12.05)), (r1, (-28.6, -3.0, 12.35), (-24.0, -1.0, 12.0))], [(r0, 62), (r1, 54)])
    dof(cam_o, dist=4.2, fstop=3.2)
    return dict(samples=12)

def S03(cam_o, f0, f1, r0, r1):
    s = bpy.context.scene; s.view_settings.exposure += 0.7
    def d(c, t):
        p = Pose(facing='back', la=kf(t, [(0, (100, 95)), (0.25, (200, 185)), (0.6, (215, 205))]), ra=kf(t, [(0, (80, 85)), (0.25, (-20, -5)), (0.6, (-35, -25))]),
                 ll=kf(t, [(0, 95), (0.4, 105)]), rl=kf(t, [(0, 85), (0.4, 75)]))
        draw_character(c, LOOKS['zhuge'], p)
    z = seq("zhuge", 'S03', d, ppu=1.1)
    put("zhuge", 'S03', z, (0.0, -2.2, 0.0), cam_o)
    for nm, side in (("DoorL", -1), ("DoorR", 1)):
        o = bpy.data.objects[nm]
        o.rotation_euler.z = 0; o.keyframe_insert("rotation_euler", frame=f0 + 3)
        o.rotation_euler.z = math.radians(side * 90); o.keyframe_insert("rotation_euler", frame=f0 + 20)
        set_interp(o)
    # warm bounce light inside the tunnel so the brick and the doors read
    ld = bpy.data.lights.new("TunnelFill", 'AREA'); ld.energy = 900; ld.size = 5; ld.color = (1.0, 0.78, 0.55)
    lo = bpy.data.objects.new("TunnelFill", ld); s.collection.objects.link(lo); lo.location = (0, 4.0, 5.2); lo.rotation_euler = (math.radians(-75), 0, 0)
    metas = strip_sprites(); A = coll("Army"); rnd = random.Random(5)
    for x in range(-96, 97, 24): army_block(metas, (x, -330, 0), 5, 1.8, 'front', 1.2, r0, r1, A, f"b{x}", rnd)
    dm = dust_material("M_dust_far", (0.80, 0.66, 0.50), 1.1, r0, r1)
    dust_card("dust_wall", (0, -380, -2), 700, 70, cam_o, dm, A)
    cam_keys(cam_o, [(r0, (0.5, 5.0, 1.45), (0, -20, 2.9)), (r1, (0.25, 2.6, 1.4), (0, -20, 2.7))], [(r0, 24), (r1, 24)])
    bpy.context.scene.cycles.transparent_max_bounces = max(bpy.context.scene.cycles.transparent_max_bounces, 16)
    return dict(spp=6)

def S04(cam_o, f0, f1, r0, r1):
    def d(c, t):
        draw_character(c, LOOKS['zhuge'], zither_pose(t, eyes='closed', mouth='smile'))
        notes(c, 170, -640, t, 3)
    z = seq("zhuge", 'S04', d, ppu=1.4)
    put("zhuge", 'S04', z, (0.0, -4.75, 11.36), cam_o, contact=False)
    smoke(cam_o, 'S04', r0)
    cam_keys(cam_o, [(r0, (0.9, -8.6, 12.75), (0, -4.8, 12.15)), (r1, (0.55, -7.7, 12.65), (0, -4.8, 12.15))], [(r0, 38), (r1, 38)])
    dof(cam_o, dist=3.6, fstop=2.2)
    return dict(samples=14)

def smoke(cam_o, sid, r0, loc=(1.55, -5.7, 11.9), scale=1.0):
    def d(c, t):
        for k in range(3):
            ph = (t * 0.35 + k / 3) % 1.0
            a = int(150 * min(1, (1 - ph) * 2) * min(1, ph * 5))
            pth = skia.Path(); x = 0; y = 0; pth.moveTo(0, 0)
            for j in range(1, 14):
                yy = -j * 40 - ph * 80; xx = 22 * math.sin(j * 0.6 + t * 2.5 + k * 2) * (j / 6)
                pth.lineTo(xx + k * 10, yy)
            pp = P(skia.Color(240, 236, 230, a), 'stroke', 10 + k * 4); c.drawPath(pth, pp)
    m = seq("smoke", sid, d, box=(-200, -700, 200, 20), ppu=1.0)
    return put("smoke", sid, m, loc, cam_o, contact=False, shadow=False, scale=scale)

def S05(cam_o, f0, f1, r0, r1):
    rnd = random.Random(2)
    dm = dust_material("M_dust_wisp", (0.82, 0.70, 0.56), 0.35, r0, r1, speed=0.012)
    # wisps BEHIND the stele (it sits at y=-40): the "228 AD" text must stay readable
    for i in range(3): dust_card(f"wisp{i}", (rnd.uniform(-4, 14), -33 + i * 5, 0), 22, 3.0, cam_o, dm)
    cam_keys(cam_o, [(r0, (9.6, -47.8, 1.7), (7.5, -40.2, 2.4)), (r1, (8.9, -46.4, 2.0), (5.5, -30.0, 4.4))], [(r0, 30), (r1, 26)])
    dof(cam_o, focus_obj=bpy.data.objects["Stele"], fstop=4.0)
    return dict(samples=6)

def S06(cam_o, f0, f1, r0, r1):
    def d(c, t):
        p = Pose(facing='back', la=(110, 100), ra=kf(t, [(0, (80, 85)), (0.45, (-60, -55))]), lean=kf(t, [(0, 0), (0.45, 4)]))
        draw_character(c, LOOKS['officer'], p)
    o = seq("lookout", 'S06', d, ppu=1.0)
    put("lookout", 'S06', o, (-35.1, -5.6, 11.08), cam_o)
    A = coll("Army"); metas = strip_sprites(); rnd = random.Random(9)
    for x in range(-300, 301, 24): army_block(metas, (x, -520, 0), 3, 2.0, 'front', 1.2, r0, r1, A, f"far{x}", rnd)
    dm = dust_material("M_dust_rise", (0.86, 0.64, 0.42), 2.2, r0, r1, speed=0.007)
    for i, (x, w, h) in enumerate(((-140, 420, 260), (150, 480, 300), (0, 900, 160))):
        dc = dust_card(f"dustrise{i}", (x, -560 - i * 40, -10), w, h, cam_o, dm)
        dc.scale = (1, 1, 0.3); dc.keyframe_insert("scale", frame=r0); dc.scale = (1, 1, 1.0); dc.keyframe_insert("scale", frame=r1)
    cam_keys(cam_o, [(r0, (-36.9, -1.3, 13.1), (-31, -420, 14)), (r1, (-36.7, -2.1, 13.0), (-30, -420, 18))], [(r0, 26), (r1, 30)])
    dof(cam_o, dist=4.0, fstop=8)
    bpy.context.scene.cycles.transparent_max_bounces = max(bpy.context.scene.cycles.transparent_max_bounces, 12)
    return dict(samples=12)

def solo_seqs():
    out = {}
    for lk in ('sol_wei1', 'sol_wei2'):
        for ph in (0.0, 0.33, 0.66):
            def d(c, i, lk=lk, ph=ph):
                w = walk(i / 12.0 + ph, 1.0, 18)
                p = Pose(y=w['y'], ll=w['ll'], rl=w['rl'], la=w['la'], ra=(55, -75), rprop='spear', prop_ang=8, look=0.85, lean=4,
                         mouth=random.Random(int(ph * 10)).choice(['flat', 'frown', 'tight']))
                draw_character(c, LOOKS[lk], p)
            out[(lk, ph)] = make_seq(f"solo_{lk}_{int(ph*100)}", 12, d, ppu=0.6)
    return out

def S07(cam_o, f0, f1, r0, r1):
    def d(c, t):
        pz = Pose(eyes='narrow', brows='angry', mouth='smirk', look=0.7, la=(110, 100), ra=kf(t, [(0, (40, 60)), (0.8, (-12, -8)), (2.6, (-14, -10))]))
        horse_rider(c, t, 'sima', pz, phase_speed=1.6, speed=1.2)
    hr = seq("sima", 'S07', d, box=HB, ppu=0.9)
    speed = 2.6; dist = speed * (r1 - r0) / FPS
    A = coll("Army")
    def move(o):
        o.keyframe_insert("location", frame=r0); o.location.y += dist; o.keyframe_insert("location", frame=r1)
        for fc in _fcurves(o.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    rider = put("sima", 'S07', hr, (0, -330, 0), cam_o); move(rider)
    solos = solo_seqs(); keys = list(solos.keys()); rnd = random.Random(21)
    k = 0
    for row in range(8):
        for col in range(9):
            x = -2.6 - row * 1.8 + rnd.uniform(-0.3, 0.3); y = -338 + col * 1.7 + row * 0.35 + rnd.uniform(-0.3, 0.3)
            if row == 0 and abs(y + 330) < 2.6: continue
            key = keys[k % len(keys)]; k += 1
            o = card(f"sol{row}_{col}", f"{SPR}/solo_{key[0]}_{int(key[1]*100)}", solos[key], (x, y, 0), cam_o, cyclic=True, start=1, coll_=A, contact=False)
            move(o)
    follow_contacts()
    metas = strip_sprites()
    for i, x in enumerate(range(-150, -40, 24)):
        for o in army_block(metas, (-70, -340 + i * 0, 0), 1, 1, 'front', 0, r0, r1, A, f"bg{i}", rnd): 
            o.location.x = -55 - i * 18; o.rotation_euler.z = math.radians(-90); o.keyframe_insert("location", frame=r0); o.keyframe_insert("rotation_euler", frame=r0)
    dm = dust_material("M_dust_kick", (0.80, 0.66, 0.50), 0.7, r0, r1, speed=0.012)
    dk = dust_card("kick", (-14, -338, -0.5), 40, 4, cam_o, dm, A); move(dk)
    y0 = -330; y1 = y0 + dist
    cam_keys(cam_o, [(r0, (7.2, y0 - 2.2, 2.3), (0, y0 + 0.4, 2.4)), (r1, (6.8, y1 - 1.2, 2.3), (0, y1 + 0.8, 2.5))], [(r0, 50), (r1, 50)], interp='LINEAR')
    dof(cam_o, focus_obj=rider, fstop=4.0)
    bpy.context.scene.cycles.transparent_max_bounces = max(bpy.context.scene.cycles.transparent_max_bounces, 20)
    return dict(samples=12)

exec(open(_os.path.join(ROOT, 'scripts', 'shots_b.py')).read())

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

def run(sid, mode='preview'):
    r0, r1, f0, f1 = frange(sid)
    a, b, light, _ = SHOTS[sid]
    s = open_world()
    set_light(light)
    comp(light, vignette=0, bloom=0)
    cam_o = cam(name="Cam_" + sid, lens=30)
    s.frame_set(r0)
    opts = globals()[sid](cam_o, f0, f1, r0, r1) or {}
    s.cycles.max_bounces = 2; s.cycles.diffuse_bounces = 2; s.cycles.glossy_bounces = 1
    army_lod(cam_o, r0, r1)
    s.cycles.filter_width = 1.7
    hide_c = opts.get('hide', 'Inside' if light not in ('inside',) else None)
    order = list(SHOTS)
    if order.index(sid) > order.index('S12'):      # continuity: banners were taken down in S12
        for o in bpy.data.objects:
            if o.name.startswith(('BannerPole', 'BannerFlag', 'BannerFinial')): o.hide_render = True; o.hide_viewport = True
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
        bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/renders/{sid}.blend", compress=False)
        t0 = time.time()
        render_frames(out, r0, r1, spp, opts.get('mblur', False))
        print("DONE", sid, r1 - r0 + 1, "frames", round(time.time() - t0, 1), "s")

GRADES = {}

if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'preview')
