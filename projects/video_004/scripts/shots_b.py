# Shots S08-S28 (exec'd inside shots.py namespace)

import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
PIPE = _os.environ.get("PIPELINE", _os.path.join(ROOT, "..", "..", "pipeline"))
_sys.path.insert(0, PIPE); _sys.path.insert(0, _os.path.join(ROOT, "scripts"))
def move_lin(o, r0, r1, dx=0, dy=0, dz=0):
    o.keyframe_insert("location", frame=r0); o.location.x += dx; o.location.y += dy; o.location.z += dz; o.keyframe_insert("location", frame=r1)
    for fc in _fcurves(o.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

def sign_board(lines, loc, w=2.2, h=1.5):
    M = bpy.data.materials
    b = box("SignBoard", (w, 0.08, h), (loc[0], loc[1], loc[2] + 1.2 + h / 2), M['M_wood'], None, bevel=0.02)
    for sx in (-1, 1): box("SignPost", (0.1, 0.1, 1.2 + h + 0.2), (loc[0] + sx * (w / 2 - 0.15), loc[1] + 0.06, loc[2] + (1.2 + h + 0.2) / 2), M['M_timber'])
    for k, (txt, z, sz, col) in enumerate(lines):
        bpy.ops.object.text_add(location=(loc[0], loc[1] - 0.05, loc[2] + 1.2 + z), rotation=(math.radians(90), 0, 0)); t = bpy.context.active_object
        t.data.body = txt; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = sz; t.data.extrude = 0.005
        t.data.font = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", check_existing=True)
        t.data.materials.append(flat(f"M_signtxt{k}", col, 0.8, noise=0))
    return b

def open_doors():
    for nm, side in (("DoorL", -1), ("DoorR", 1)): bpy.data.objects[nm].rotation_euler.z = math.radians(side * 90)

def S08(cam_o, f0, f1, r0, r1):
    wl = {}
    for nm, lk in (('c1', 'clerk'), ('w1', 'wounded'), ('c2', 'clerk2')):
        def d(c, t, lk=lk, nm=nm):
            w = walk(t + len(nm) * 0.3, 1.1, 16)
            p = Pose(y=w['y'], ll=w['ll'], rl=w['rl'], la=w['la'], ra=w['ra'], mouth='flat', look=0.4)
            if lk == 'wounded': p.rprop = 'crutch'; p.ra = (80, 90)
            if lk == 'clerk': p.lprop = 'scroll'; p.la = (140, 70)
            draw_character(c, LOOKS[lk], p)
        wl[nm] = seq(nm, 'S08', d, ppu=0.8)
    for nm, (x, y, dy) in zip(wl, ((-2.5, 30, 1.0), (1.8, 34, -0.8), (-0.6, 40, 1.2))):
        o = put(nm, 'S08', wl[nm], (x, y, 0), cam_o); move_lin(o, r0, r1, dy=dy * (r1 - r0) / FPS)
    follow_contacts()
    cam_keys(cam_o, [(r0, (24.0, -24.0, 8.0), (18, 0, 12.0)), ((r0 + r1) // 2, (16.0, -1.0, 16.5), (6, 20, 9.0)), (r1, (2.0, 18.0, 6.0), (0, 34, 1.4))], [(r0, 24), (r1, 26)])
    return dict(hide=None, mblur=True)

def S09(cam_o, f0, f1, r0, r1):
    def d(c, t):
        p = Pose(rprop='fan', ra=kf(t, [(0, (68, 80)), (1.4, (-10, -40)), (3.3, (-12, -42))]), prop_ang=kf(t, [(0, 0), (1.4, 60)]),
                 eyes='calm', brows='calm', mouth='smirk', look=kf(t, [(0, 0), (1.4, 0.7)]), head_tilt=kf(t, [(0, 0), (1.4, 6)]))
        draw_character(c, LOOKS['zhuge'], p)
    put("zhuge", 'S09', seq("zhuge", 'S09', d, ppu=1.0), (-1.3, 30.0, 0), cam_o)
    sign_board([("GARRISON", 1.12, 0.24, (0.05, 0.04, 0.04)), ("2,000", 0.62, 0.56, (0.65, 0.03, 0.02)), ("MEN", 0.16, 0.24, (0.05, 0.04, 0.04))], (1.2, 30.6, 0), w=1.8, h=1.4)
    extras = [('w1', 'wounded', (2.8, 34.0)), ('c1', 'clerk', (-3.0, 34.5)), ('w2', 'wounded2', (0.5, 35.5)), ('c2', 'clerk2', (4.6, 36.0))]
    for nm, lk, (x, y) in extras:
        def d2(c, t, lk=lk):
            p = Pose(mouth=random.Random(len(lk)).choice(['wavy', 'flat', 'o']), brows='worried', head_tilt=3 * math.sin(t * 2 + len(lk)), y=-abs(math.sin(t * 2.4 + len(lk))) * 4)
            if lk.startswith('wounded'): p.rprop = 'crutch'; p.ra = (80, 90)
            else: p.lprop = 'scroll'; p.la = (140, 70)
            draw_character(c, LOOKS[lk], p)
        put(nm, 'S09', seq(nm, 'S09', d2, ppu=0.8), (x, y, 0), cam_o)
    cam_keys(cam_o, [(r0, (0.6, 24.6, 1.75), (0.1, 30.5, 1.45)), (r1, (0.3, 25.6, 1.7), (0.1, 30.4, 1.5))], [(r0, 38), (r1, 42)])
    dof(cam_o, dist=5.0, fstop=3.2)
    return dict(hide='Outside')

def S10(cam_o, f0, f1, r0, r1):
    cast = [('clerk', dict(lprop='scroll', la=(140, 70), rprop='brush', ra=(40, -60), mouth='o', brows='raised', sweat=1)),
            ('wounded', dict(rprop='crutch', ra=(80, 90), mouth='wavy', brows='worried')),
            ('clerk2', dict(lprop='scroll', la=(140, 70), mouth='frown', brows='worried', eyes='wide')),
            ('wounded2', dict(rprop='crutch', ra=(80, 90), mouth='grin', brows='raised', eyes='closed')),
            ('clerk', dict(mouth='wavy', brows='worried', sweat=2, la=(160, 200), ra=(20, -20)))]
    for i, (lk, kw) in enumerate(cast):
        def d(c, t, lk=lk, kw=kw, i=i):
            p = Pose(**kw); p.y = -abs(math.sin(t * 3 + i)) * 6; p.head_tilt = 4 * math.sin(t * 2 + i)
            if i == 1: p.lean = 6 * math.sin(t * 1.7)
            draw_character(c, LOOKS[lk], p)
        put(f"p{i}", 'S10', seq(f"p{i}", 'S10', d, ppu=1.0), (-3.6 + i * 1.8, 40.0 + (i % 2) * 0.4, 0), cam_o)
    cam_keys(cam_o, [(r0, (-4.4, 36.2, 1.6), (-3.6, 40.4, 1.25)), (r1, (3.4, 36.2, 1.6), (3.8, 40.4, 1.25))], [(r0, 52), (r1, 52)])
    dof(cam_o, dist=4.2, fstop=3.2)
    return dict(hide='Outside')

def S11(cam_o, f0, f1, r0, r1):
    def dz(c, t):
        p = Pose(rprop='fan', ra=(20, -60), prop_ang=-10 + 25 * math.sin(t * 5), eyes='calm', brows='calm', mouth='smile', head_tilt=-5)
        draw_character(c, LOOKS['zhuge'], p)
    put("zhuge", 'S11', seq("zhuge", 'S11', dz, ppu=1.0), (0.4, 29.0, 0), cam_o)
    for i, lk in enumerate(('officer', 'officer2')):
        def d(c, t, lk=lk, i=i):
            ph = t * 7 + i * 1.3
            p = Pose(kneel=True, mouth='shout', eyes='wide', brows='worried', sweat=2, look=-0.6 if i == 0 else 0.6,
                     la=(200 + 15 * math.sin(ph), 245 + 15 * math.sin(ph)), ra=(-20 - 15 * math.sin(ph), -65 - 15 * math.sin(ph)), y=-abs(math.sin(ph)) * 8)
            if i == 1 and t > 1.0: p.la = (110, 100); p.ra = (-10, -15); p.look = -1
            draw_character(c, LOOKS[lk], p)
        put(f"off{i}", 'S11', seq(f"off{i}", 'S11', d, ppu=1.0), (-1.05 + i * 2.2, 26.6 + i * 0.3, 0), cam_o)
    cam_keys(cam_o, [(r0, (0.7, 23.6, 1.05), (0.3, 28.5, 1.25)), (r1, (0.5, 24.2, 1.08), (0.3, 28.5, 1.3))], [(r0, 36), (r1, 40)])
    dof(cam_o, dist=5.4, fstop=4)
    return dict(hide='Outside')

def pivot_pole(i, f_down0, f_down1, angle=88):
    pole = bpy.data.objects[f"BannerPole{i}"]
    cx = sum((pole.matrix_world @ v.co).x for v in pole.data.vertices) / len(pole.data.vertices)
    cy = sum((pole.matrix_world @ v.co).y for v in pole.data.vertices) / len(pole.data.vertices)
    base = Vector((cx, cy, 11.0))
    e = bpy.data.objects.new(f"Pivot{i}", None); bpy.context.scene.collection.objects.link(e); e.location = base
    bpy.context.view_layer.update()
    mw = pole.matrix_world.copy(); pole.parent = e; pole.matrix_parent_inverse = e.matrix_world.inverted()
    e.rotation_euler.y = 0; e.keyframe_insert("rotation_euler", frame=f_down0)
    e.rotation_euler.y = math.radians(angle); e.keyframe_insert("rotation_euler", frame=f_down1); set_interp(e)
    return e

def S12(cam_o, f0, f1, r0, r1):
    def dz(c, t):
        p = Pose(rprop='fan', eyes='narrow', brows='calm', mouth='flat', look=-0.8,
                 ra=kf(t, [(0, (68, 80)), (0.5, (-80, -100)), (1.6, (-82, -102)), (2.2, (40, 60))]), prop_ang=kf(t, [(0, 0), (0.5, -30)]))
        draw_character(c, LOOKS['zhuge'], p)
    put("zhuge", 'S12', seq("zhuge", 'S12', dz, ppu=1.0), (-11.2, -1.4, 11.08), cam_o)
    t_down = [(1.9, 2.6), (2.1, 2.9), (2.4, 3.2)]
    for k, (i, (a, b)) in enumerate(zip((3, 2, 1), t_down)):
        pole = bpy.data.objects[f"BannerPole{i}"]; px = sum((pole.matrix_world @ v.co).x for v in pole.data.vertices) / len(pole.data.vertices)
        pivot_pole(i, f0 + int(a * FPS), f0 + int(b * FPS), angle=-84)
        def d(c, t, k=k, a=a):
            pull = t > a - 0.3
            p = Pose(mouth='grin' if not pull else 'tight', eyes='dot' if not pull else 'shut_tight', brows='neutral' if not pull else 'furrow',
                     la=(200, 200) if pull else (110, 100), ra=(-20, -20) if pull else (70, 80), lean=-8 if pull else 0, look=0.8)
            draw_character(c, LOOKS['drummer'], p)
        put(f"bm{k}", 'S12', seq(f"bm{k}", 'S12', d, ppu=0.9), (px + 1.2, 0.3, 11.08), cam_o)
    pivot_pole(0, f0 + int(2.6 * FPS), f0 + int(3.4 * FPS), angle=-84)   # the far banner comes down too (no flag left up)
    cam_keys(cam_o, [(r0, (-8.4, 1.6, 12.55), (-20, -4.6, 13.4)), (r1, (-8.6, 1.2, 12.6), (-22, -4.8, 13.0))], [(r0, 30), (r1, 32)])
    dof(cam_o, dist=4.2, fstop=5.6)
    return dict()

def S13(cam_o, f0, f1, r0, r1):
    def d(c, t):
        hit = t < 0.55
        p = Pose(lprop='stick', rprop='stick', mouth='grin' if hit else ('o' if t < 1.0 else 'wavy'), eyes='dot' if hit else 'wide', brows='raised' if hit else 'worried',
                 la=kf(t, [(0, (200, 230)), (0.45, (215, 250)), (0.6, (200, 240)), (1.2, (110, 100))]), ra=kf(t, [(0, (-20, -50)), (0.45, (-35, -70)), (0.6, (-20, -60)), (1.2, (70, 80))]),
                 sweat=0 if t < 1.0 else 2, look=-0.4)
        draw_character(c, LOOKS['drummer'], p)
    put("drummer", 'S13', seq("drummer", 'S13', d, ppu=1.1), (-12.0, -2.0, 11.08), cam_o)
    cl = bpy.data.materials.new("M_cloth"); cl.use_nodes = True; cl.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.08, 0.10, 0.22, 1)
    cl.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(-12, -3.5, 22.0), segments=48, ring_count=24)
    cov = bpy.context.active_object; cov.name = "DrumCover"; cov.data.materials.append(cl); cov.scale = (1.0, 0.78, 1.0)
    for v in cov.data.vertices:
        if v.co.z < -0.2: v.co.z = -0.2 - (v.co.z + 0.2) * 0.15 + 0.03 * math.sin(v.co.x * 14)
    wv = cov.modifiers.new("wr", "DISPLACE"); tx = bpy.data.textures.new("wr", 'CLOUDS'); tx.noise_scale = 0.35; wv.texture = tx; wv.strength = 0.06
    cov.keyframe_insert("location", frame=f0 + 12); cov.location.z = 12.75; cov.keyframe_insert("location", frame=f0 + 22)
    cov.scale = (1, 1, 1); cov.keyframe_insert("scale", frame=f0 + 22); cov.scale = (1.04, 1.04, 0.94); cov.keyframe_insert("scale", frame=f0 + 25); cov.scale = (1, 1, 1); cov.keyframe_insert("scale", frame=f0 + 29)
    set_interp(cov)
    cam_keys(cam_o, [(r0, (-9.3, -0.3, 12.75), (-11.6, -2.8, 12.55)), (r1, (-9.6, -0.7, 12.75), (-11.6, -2.9, 12.5))], [(r0, 32), (r1, 35)])
    dof(cam_o, dist=3.4, fstop=4)
    return dict()

def S14(cam_o, f0, f1, r0, r1):
    for nm, side in (("DoorL", -1), ("DoorR", 1)):
        o = bpy.data.objects[nm]
        o.rotation_euler.z = 0; o.keyframe_insert("rotation_euler", frame=f0 + 6)
        o.rotation_euler.z = math.radians(side * 90); o.keyframe_insert("rotation_euler", frame=f0 + 30)
        set_interp(o)
    def dz(c, t):
        p = Pose(la=kf(t, [(0, (110, 100)), (0.3, (200, 200))]), ra=kf(t, [(0, (70, 80)), (0.3, (-20, -20))]), eyes='closed', mouth='grin', brows='calm')
        draw_character(c, LOOKS['zhuge'], p)
    put("zhuge", 'S14', seq("zhuge", 'S14', dz, ppu=0.7), (0.0, -5.2, 11.36), cam_o, contact=False)
    dm = dust_material("M_dust_door", (0.84, 0.72, 0.58), 0.9, r0, r1, speed=0.02)
    dd = dust_card("doordust", (0, -8.5, -0.5), 14, 3.5, cam_o, dm)
    dd.scale = (0.3, 1, 0.2); dd.keyframe_insert("scale", frame=f0 + 14); dd.scale = (1, 1, 1); dd.keyframe_insert("scale", frame=f0 + 40)
    cam_keys(cam_o, [(r0, (3.0, -38.0, 1.9), (0, -7.0, 7.5)), (r1, (1.8, -30.5, 2.6), (0, -7.0, 8.0))], [(r0, 24), (r1, 24)])
    return dict(hide=None)

def S15(cam_o, f0, f1, r0, r1):
    for i, (lk, x, y) in enumerate((('oldman', -2.2, -11.0), ('oldman2', 1.2, -13.2), ('oldman', 3.9, -10.2))):
        def d(c, t, lk=lk, i=i):
            ph = t * 2 * math.pi * 0.9 + i * 2.1
            p = Pose(rprop='broom', ra=(60 + 18 * math.sin(ph), 70 + 22 * math.sin(ph)), la=(100 + 10 * math.sin(ph), 60), prop_ang=-25 * math.sin(ph),
                     eyes='closed' if i != 1 else 'calm', mouth='smile' if i != 2 else ('o' if (t % 3) < 0.8 else 'smile'), lean=4 * math.sin(ph), look=-0.3)
            draw_character(c, LOOKS[lk], p)
            for k in range(3):
                pp = (t * 0.9 + k / 3 + i * 0.2) % 1.0; a = int(150 * (1 - pp))
                c.drawPath(circle_path(60 + 60 * math.sin(ph) + k * 30, -20 - pp * 80, 18 + pp * 40), P(skia.Color(220, 196, 160, a)))
        put(f"old{i}", 'S15', seq(f"old{i}", 'S15', d, box=(-450, -1000, 600, 80), ppu=1.0), (x, y, 0), cam_o)
    open_doors()
    cam_keys(cam_o, [(r0, (-1.0, -18.5, 0.6), (0.6, -10, 1.8)), (r1, (0.4, -17.2, 0.7), (0.8, -9, 2.3))], [(r0, 34), (r1, 34)])
    dof(cam_o, dist=7.5, fstop=4)
    return dict(hide=None)

def S16(cam_o, f0, f1, r0, r1):
    # Zhuge climbs the inner stair TOWARD the camera (front view = direction of travel), eyes open, fan held still.
    SPS = 2.4                                   # steps per second
    def d(c, t):
        w = walk_toward(t, SPS / 2, lift=30, sway=3)
        p = Pose(y=w['y'], ll=w['ll'], rl=w['rl'], llift=w['llift'], rlift=w['rlift'], la=w['la'],
                 rprop='fan', ra=(58, -62), prop_ang=-8 + 3 * math.sin(t * 2.0), eyes='dot', brows='calm', mouth='smile',
                 look=0.0, look_y=0.15, head_tilt=2 * math.sin(t * 2.4))
        draw_character(c, LOOKS['zhuge'], p)
    z = put("zhuge", 'S16', seq("zhuge", 'S16', d, ppu=1.0), (0, 8.5, 0), cam_o, contact=False)
    i0 = 22; T = (r1 - r0) / FPS; nst = int(T * SPS) + 2
    for k in range(nst + 1):
        i = i0 + k; fr = r0 + int(round(k / SPS * FPS))
        z.location = (14 + 0.55 * i, 8.5, 0.25 * (i + 1)); z.keyframe_insert("location", frame=fr)
        if k < nst:   # mid-stride: body between treads, slightly raised
            z.location = (14 + 0.55 * (i + 0.5), 8.5, 0.25 * (i + 1) + 0.16); z.keyframe_insert("location", frame=fr + int(round(0.5 / SPS * FPS)))
    set_interp(z)
    xe = 14 + 0.55 * (i0 + nst); ze = 0.25 * (i0 + nst + 1)
    cam_keys(cam_o, [(r0, (xe + 4.5, 9.4, ze + 3.6), (xe - 4.2, 8.5, ze - 0.5)), (r1, (xe + 5.0, 9.5, ze + 3.8), (xe - 2.4, 8.5, ze + 0.1))], [(r0, 58), (r1, 62)])
    dof(cam_o, dist=7.6, fstop=5.6)
    return dict(hide=None)

def S17(cam_o, f0, f1, r0, r1):
    gm = bpy.data.materials.new("M_ember"); gm.use_nodes = True; b = gm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.3, 0.1, 0.05, 1); b.inputs["Emission Color"].default_value = (1.0, 0.45, 0.12, 1)
    b.inputs["Emission Strength"].default_value = 0.0; b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f0 + 3)
    b.inputs["Emission Strength"].default_value = 12.0; b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f0 + 10)
    stick = flat("M_stick", (0.45, 0.18, 0.08), 0.8, noise=0.05)
    for k, (dx, ang) in enumerate(((-0.03, -6), (0.0, 0), (0.03, 7))):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.004, depth=0.24, location=(1.55 + dx, -5.7, 11.99), rotation=(0, math.radians(ang), 0), vertices=6)
        bpy.context.active_object.data.materials.append(stick)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.006, location=(1.55 + dx + 0.12 * math.sin(math.radians(ang)), -5.7, 12.11), segments=8, ring_count=4)
        bpy.context.active_object.data.materials.append(gm)
    sm = smoke(cam_o, 'S17', r0, loc=(1.55, -5.7, 12.1), scale=0.35)
    # smoke only after the tips are lit: it grows up out of the embers
    for fr, sz in ((r0, 0.0), (f0 + 7, 0.0), (f0 + 24, 1.0)):
        sm.scale = (0.4 + 0.6 * sz, 1.0, max(sz, 0.001)); sm.keyframe_insert("scale", frame=fr)
    def dh(c, t):
        x = kf(t, [(0, 0), (0.5, 260)]); c.save(); c.translate(x, 0)
        c.drawLine(-40, -10, 400, -60, ink(30)); c.drawPath(circle_path(-40, -10, 24), P(INK))
        sl = smooth([(220, -150), (520, -170), (560, 40), (240, 60)]); shape(c, sl, C('#ece6d6'))
        c.restore()
    cam_keys(cam_o, [(r0, (1.95, -6.45, 12.12), (1.55, -5.7, 12.05)), (r1, (1.9, -6.35, 12.16), (1.55, -5.7, 12.12))], [(r0, 50), (r1, 52)])
    dof(cam_o, dist=0.86, fstop=2.8)
    return dict(spp=6)

def S18(cam_o, f0, f1, r0, r1):
    def d(c, t):
        draw_character(c, LOOKS['zhuge'], zither_pose(t, eyes='closed', mouth='smile'))
        notes(c, 170, -640, t, 3)
    put("zhuge", 'S18', seq("zhuge", 'S18', d, ppu=1.4), (0.0, -4.75, 11.36), cam_o, contact=False)
    for i, x in enumerate((-1.9, 1.9)):
        def db(c, t, i=i):
            p = Pose(eyes='closed' if i else 'dot', mouth='smile', head_tilt=5 * math.sin(t * 2 + i), y=-abs(math.sin(t * 2.4 + i)) * 4)
            if i == 0: p.lprop = 'scroll'; p.la = (140, 70)
            draw_character(c, LOOKS['boy'], p)
        put(f"boy{i}", 'S18', seq(f"boy{i}", 'S18', db, ppu=1.0), (x, -4.2, 11.36), cam_o)
    smoke(cam_o, 'S18', r0)
    cam_keys(cam_o, [(r0, (-1.8, -9.0, 12.75), (0, -4.8, 12.05)), (r1, (1.7, -9.1, 12.8), (0, -4.8, 12.05))], [(r0, 62), (r1, 62)])
    dof(cam_o, dist=5.2, fstop=4)
    return dict()

def S19(cam_o, f0, f1, r0, r1):
    T = (r1 - r0) / FPS
    def pos(t): return -48.0 + 22.0 * (1 - (1 - min(t / 2.4, 1)) ** 2)
    def d2(c, t):
        sp = max(0.0, 1 - t / 2.4)
        pz = Pose(eyes='narrow', brows='furrow', mouth='flat', look=0.6, la=(110, 100), ra=(60, 40))
        if t > 2.3: pz.ra = (-20, -10); pz.eyes = 'dot'; pz.brows = 'raised'
        ph = (1.6 * (t - t * t / (2 * 2.4)) if t < 2.4 else 1.6 * 1.2) % 1.0
        rear = kf(t, [(2.2, 0), (2.5, 0.5), (2.9, 0.0)])
        c.save(); c.scale(1.5, 1.5); draw_horse(c, ph, coat='#4a2e20', speed=0.3 + 0.9 * sp, rear=rear); c.restore()
        c.save(); c.translate(-20 - rear * 30, -435 - rear * 60); c.rotate(-rear * 12); pz.riding = True; draw_character(c, LOOKS['sima'], pz); c.restore()
    rider = put("sima", 'S19', seq("sima", 'S19', d2, box=HB, ppu=0.9), (0.3, -48.0, 0), cam_o)
    for k in range(0, r1 - r0 + 1, 3):
        rider.location.y = pos(k / FPS); rider.keyframe_insert("location", frame=r0 + k)
    open_doors()
    for i, (lk, x, y) in enumerate((('oldman', -2.0, -11.0), ('oldman2', 1.6, -12.6))):
        def d3(c, t, lk=lk, i=i):
            ph = t * 2 * math.pi * 0.9 + i * 2.1
            p = Pose(rprop='broom', ra=(60 + 18 * math.sin(ph), 70 + 22 * math.sin(ph)), la=(100, 60), prop_ang=-25 * math.sin(ph), eyes='closed', mouth='smile')
            draw_character(c, LOOKS[lk], p)
        put(f"old{i}", 'S19', seq(f"old{i}", 'S19', d3, ppu=0.8), (x, y, 0), cam_o)
    solos = solo_seqs(); keys = list(solos.keys()); rnd = random.Random(31); A = coll("Army")
    for k in range(40):
        x = rnd.uniform(-8, 3); y = -60 - rnd.uniform(0, 20); key = keys[k % len(keys)]
        o = card(f"sol{k}", f"{SPR}/solo_{key[0]}_{int(key[1]*100)}", solos[key], (x, y, 0), cam_o, cyclic=True, start=1, coll_=A, contact=False)
        move_lin(o, r0, r1, dy=1.0 * T)
    cam_keys(cam_o, [(r0, (5.2, -49.0, 1.9), (0.3, -45.0, 2.2)), (r1, (5.0, -31.5, 2.0), (0.3, -23.5, 3.2))], [(r0, 34), (r1, 30)])
    return dict(hide=None)

def S20(cam_o, f0, f1, r0, r1):
    def d(c, t):
        p = Pose(facing='back', riding=True, la=(110, 100), ra=(70, 80), head_tilt=kf(t, [(0, 0), (0.8, -6)]))
        c.save(); c.scale(1.5, 1.5); draw_horse_rear(c, t * 0.6, coat='#4a2e20', step=0.35); c.restore()
        c.save(); c.translate(0, -560); draw_character(c, LOOKS['sima'], p); c.restore()
    put("sima", 'S20', seq("sima", 'S20', d, box=HB, ppu=0.9), (0.3, -26.0, 0), cam_o, contact=False)
    def dz(c, t):
        draw_character(c, LOOKS['zhuge'], zither_pose(t, eyes='closed', mouth='smile')); notes(c, 170, -640, t, 3)
    put("zhuge", 'S20', seq("zhuge", 'S20', dz, ppu=0.8), (0.0, -4.75, 11.36), cam_o, contact=False)
    open_doors()
    cam_keys(cam_o, [(r0, (1.2, -30.5, 2.3), (0.3, -24, 2.6)), (r1, (1.0, -30.0, 2.2), (0, -5, 12.6))], [(r0, 30), (r1, 36)])
    return dict(hide=None)

def S21(cam_o, f0, f1, r0, r1):
    def d(c, t):
        draw_character(c, LOOKS['zhuge'], zither_pose(t, eyes='closed', mouth='smile', tempo=0.8, sway=0.6)); notes(c, 170, -660, t * 0.8, 4)
    put("zhuge", 'S21', seq("zhuge", 'S21', d, ppu=2.0), (0.0, -4.75, 11.36), cam_o, contact=False)
    smoke(cam_o, 'S21', r0)
    cam_keys(cam_o, [(r0, (0.35, -7.4, 12.4), (0, -4.75, 12.2)), (r1, (0.25, -6.9, 12.38), (0, -4.75, 12.22))], [(r0, 50), (r1, 52)])
    dof(cam_o, dist=2.4, fstop=2.0)
    return dict()

def sima_close(sid, pose_fn, ppu=1.6):
    def d(c, t):
        p = pose_fn(t); p.riding = True
        c.save(); c.scale(1.5, 1.5); draw_horse(c, 0.1, coat='#4a2e20', speed=0.05); c.restore()
        c.save(); c.translate(-20, -435); draw_character(c, LOOKS['sima'], p); c.restore()
    return seq("sima", sid, d, box=HB, ppu=ppu)

def S22(cam_o, f0, f1, r0, r1):
    m = sima_close('S22', lambda t: Pose(eyes='narrow', brows='furrow', mouth='flat', look=-0.2, look_y=-0.7, la=(110, 100), ra=(70, 80),
                                         head_tilt=kf(t, [(0, 0), (1.5, 8)]), sweat=1 if t > 1.2 else 0))
    put("sima", 'S22', m, (0.3, -26.0, 0), cam_o, contact=False)
    open_doors()
    cam_keys(cam_o, [(r0, (1.9, -28.9, 2.3), (0.3, -26.0, 2.25)), (r1, (1.7, -28.6, 2.3), (0.3, -26.0, 2.28))], [(r0, 80), (r1, 85)])
    dof(cam_o, dist=3.4, fstop=2.2)
    return dict(hide=None)

def S23(cam_o, f0, f1, r0, r1):
    rk = bpy.data.objects.new("Pebble", bpy.data.meshes["rock"]); bpy.context.scene.collection.objects.link(rk); rk.location = (0.0, 32.0, 0.08); rk.scale = (0.32, 0.27, 0.2)
    def d(c, t):
        p = Pose(rprop='fan', eyes='wide', brows='worried', mouth='tight', look=0.0, look_y=0.8, ra=(70, 80))
        if t < 0.6:
            w = walk(t, 1.0, 14); p.ll, p.rl, p.y = w['ll'], w['rl'], w['y']; p.eyes = 'calm'; p.brows = 'calm'; p.mouth = 'smile'; p.look_y = 0
        elif t < 2.4:
            p.lean = 14; p.ra = (30, 70 + 15 * math.sin(t * 9)); p.prop_ang = 120 + 10 * math.sin(t * 9); p.sweat = 1 if t > 1.2 else 0
        else:
            w = walk(t, 0.8, 22); p.ll, p.rl, p.y = w['ll'], w['rl'], w['y'] - 20; p.eyes = 'narrow'; p.look = 0.8; p.look_y = 0.5; p.mouth = 'tight'; p.sweat = 2
            p.la = (180, 200); p.ra = (0, -20)
        draw_character(c, LOOKS['zhuge'], p)
    z = put("zhuge", 'S23', seq("zhuge", 'S23', d, ppu=1.0), (-0.9, 30.0, 0), cam_o)
    keys = [(0, (-0.9, 30.0)), (0.6, (-0.4, 31.2)), (2.4, (-0.4, 31.2)), (3.2, (-1.4, 32.2)), (4.0, (-0.6, 33.6)), (4.8, (0.6, 34.0))]
    for tk, (x, y) in keys:
        z.location = (x, y, 0); z.keyframe_insert("location", frame=r0 + int(tk * FPS))
    set_interp(z); follow_contacts()
    for i, (lk, x, y) in enumerate((('clerk', 2.6, 34.5), ('wounded', 3.6, 35.6))):
        def d2(c, t, lk=lk, i=i):
            p = Pose(mouth='flat', brows='raised', eyes='narrow', look=-0.8)
            if lk == 'wounded': p.rprop = 'crutch'; p.ra = (80, 90)
            else: p.lprop = 'scroll'; p.la = (140, 70)
            if t > 3.0: p.mouth = 'o'
            draw_character(c, LOOKS[lk], p)
        put(f"w{i}", 'S23', seq(f"w{i}", 'S23', d2, ppu=0.9), (x, y, 0), cam_o)
    cam_keys(cam_o, [(r0, (1.9, 27.6, 1.1), (-0.3, 31.8, 0.75)), (r1, (1.8, 29.0, 1.1), (0.2, 33.8, 0.85))], [(r0, 40), (r1, 40)])
    dof(cam_o, dist=5.6, fstop=4)
    return dict(hide='Outside')

def S24(cam_o, f0, f1, r0, r1):
    m = sima_close('S24', lambda t: Pose(eyes='cold' if t > 0.5 else 'narrow', brows='worried' if t > 0.5 else 'furrow', mouth='wavy' if t > 0.6 else 'flat',
                                         pale=kf(t, [(0.2, 0.0), (1.2, 1.0)]), sweat=int(kf(t, [(0.6, 0), (1.4, 3)])), look_y=-0.4, la=(110, 100), ra=(70, 80),
                                         squash=kf(t, [(0.4, 1.0), (0.55, 0.96), (0.7, 1.0)])))
    put("sima", 'S24', m, (0.3, -26.0, 0), cam_o, contact=False)
    open_doors()
    cam_keys(cam_o, [(r0, (1.7, -28.6, 2.32), (0.3, -26.0, 2.3)), (r1, (1.3, -27.8, 2.32), (0.3, -26.0, 2.3))], [(r0, 85), (r1, 95)])
    dof(cam_o, dist=2.6, fstop=2.0)
    return dict(hide=None)

def S25(cam_o, f0, f1, r0, r1):
    s = bpy.context.scene
    spots = [(-3.2, 12.5), (3.4, 13.5), (-5.2, 16), (5.0, 17.5), (-2.4, 20), (2.6, 21.5), (-6.5, 22), (6.4, 24), (-1.2, 26), (1.6, 27.5),
             (-4.0, 29), (4.2, 30.5), (-8.6, 18), (8.8, 20), (-12.5, 22), (12.6, 26), (-12.0, 30), (12.2, 33), (-0.4, 33), (3.0, 35)]
    for k, (x, y) in enumerate(spots):
        def d(c, t, k=k):
            p = Pose(eyes='glow', mouth='flat', brows='angry', lprop='bow', la=(180, 180), ra=(0, 0), look=0.0)
            draw_character(c, LOOKS['archer'], p)
        z = 0.0
        if abs(x) >= 10:   # rooftop archers: stand exactly on the roof surface below them (no floating)
            dg = bpy.context.evaluated_depsgraph_get(); st = Vector((x, y, 30.0))
            for _ in range(10):
                ok, loc, nrm, idx, ob, mx = s.ray_cast(dg, st, Vector((0, 0, -1)), distance=60)
                if not ok: break
                if ob.name.startswith(('C_', 'contact', 'dust', 'Cloud')) or ob.hide_render: st = loc - Vector((0, 0, 0.002)); continue
                z = loc.z; break
        put(f"arch{k}", 'S25', seq(f"arch{k % 4}", 'S25', d, ppu=0.7), (x, y, z), cam_o, seqname=f"arch{k % 4}", contact=False)
    for i in range(4):
        lp = bpy.data.lights.new(f"amb{i}", 'POINT'); lp.energy = 1500; lp.color = (1.0, 0.18, 0.08); lp.shadow_soft_size = 1.0
        lo = bpy.data.objects.new(f"amb{i}", lp); s.collection.objects.link(lo); lo.location = ((-1) ** i * 6, 18 + i * 12, 4.5)
    lm = bpy.data.materials.get("M_lantern")
    if lm: lm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 6.0
    open_doors()
    cam_keys(cam_o, [(r0, (0.3, 7.6, 1.6), (0, 30, 2.0)), (r1, (0.2, 11.5, 1.7), (0, 30, 2.3))], [(r0, 28), (r1, 30)])
    return dict(hide=None, spp=6)

def S26(cam_o, f0, f1, r0, r1):
    def d(c, t):
        pz = Pose(eyes='wide' if t < 1.0 else 'shut_tight', brows='worried', mouth='shout' if t > 0.85 else 'wavy', la=(110, 100),
                  ra=kf(t, [(0, (70, 80)), (0.35, (-80, -95))]), pale=kf(t, [(0, 0.6), (1.5, 0.2)]), sweat=2, riding=True)
        rear = kf(t, [(0.9, 0), (1.2, 0.9), (1.7, 0.6)])
        c.save(); c.scale(1.5, 1.5); draw_horse(c, 0.2 + t * 0.5, coat='#4a2e20', speed=0.4, rear=rear); c.restore()
        c.save(); c.translate(-20 - rear * 60, -435 - rear * 120); c.rotate(-rear * 14); draw_character(c, LOOKS['sima'], pz); c.restore()
    put("sima", 'S26', seq("sima", 'S26', d, box=(-700, -1700, 800, 90), ppu=0.9), (0.3, -26.0, 0), cam_o)
    solos = solo_seqs(); keys = list(solos.keys()); rnd = random.Random(33); A = coll("Army")
    for k in range(30):
        x = rnd.uniform(-8, 9); y = -32 - rnd.uniform(0, 18); key = keys[k % len(keys)]
        card(f"sol{k}", f"{SPR}/solo_{key[0]}_{int(key[1]*100)}", solos[key], (x, y, 0), cam_o, cyclic=True, start=1, coll_=A, contact=False)
    open_doors()
    cam_keys(cam_o, [(r0, (4.4, -21.4, 1.1), (0.2, -26.3, 2.4)), (r1, (4.0, -21.9, 1.1), (0.2, -26.3, 2.7))], [(r0, 52), (r1, 46)])
    return dict(hide=None)

def S27(cam_o, f0, f1, r0, r1):
    metas = strip_sprites(); A = coll("Army"); rnd = random.Random(44)
    for d in range(40, 260, 14):
        half = 20 + (d - 40) * 0.6
        for x in range(-int(half // 24) * 24 - 12, int(half // 24) * 24 + 13, 24):
            xx = x + rnd.uniform(-2, 2)
            turn = r0 + int((0.3 + (d - 40) / 220 * 1.0 + rnd.uniform(0, 0.25)) * FPS)
            fr = army_block(metas, (xx, -d, 0), 4, 1.6, 'front', 0.0, r0, r1, A, f"F{d}_{x}", rnd)
            bk = army_block(metas, (xx, -d - 4 * 1.6 + 1.6, 0), 4, 1.6, 'back', 1.4, turn, r1, A, f"B{d}_{x}", rnd, march=-1)
            for o in fr:
                o.hide_render = False; o.keyframe_insert("hide_render", frame=r0); o.hide_render = True; o.keyframe_insert("hide_render", frame=turn)
            for o in bk:
                o.hide_render = True; o.keyframe_insert("hide_render", frame=r0); o.hide_render = False; o.keyframe_insert("hide_render", frame=turn)
    dm = dust_material("M_dust_ret", (0.90, 0.58, 0.38), 0.8, r0, r1, speed=0.01)
    for i, d in enumerate((70, 130, 200)): dust_card(f"rd{i}", (rnd.uniform(-10, 10), -d, -1), 80 + d * 0.7, 5 + d * 0.02, cam_o, dm, A)
    cam_keys(cam_o, [(r0, (0.8, -7.0, 19.0), (0, -70, 0.0)), (r1, (0.6, -9.0, 22.0), (0, -110, 0.0))], [(r0, 36), (r1, 32)])
    bpy.context.scene.cycles.transparent_max_bounces = max(bpy.context.scene.cycles.transparent_max_bounces, 20)
    return dict()

def front_solos():
    out = {}
    for lk in ('sol_wei1', 'sol_wei2'):
        for ph in (0.0, 0.5):
            def d(c, i, lk=lk, ph=ph):
                w = walk_toward(i / 12.0 + ph, 1.0, lift=34, sway=4)
                p = Pose(y=w['y'], ll=w['ll'], rl=w['rl'], llift=w['llift'], rlift=w['rlift'], la=w['la'], ra=(75, 95), rprop='spear', prop_ang=25, eyes='dot', brows='worried',
                         mouth=('frown', 'wavy')[int(ph * 2)], head_tilt=-6, lean=2)
                draw_character(c, LOOKS[lk], p)
            out[(lk, ph)] = make_seq(f"fsolo_{lk}_{int(ph*100)}", 12, d, ppu=0.6)
    return out

def S28(cam_o, f0, f1, r0, r1):
    solos = front_solos(); keys = list(solos.keys()); rnd = random.Random(52); A = coll("Army"); T = (r1 - r0) / FPS
    for k in range(46):
        x = rnd.uniform(-7, 7); y = -24 - rnd.uniform(0, 14); key = keys[k % len(keys)]
        o = card(f"fs{k}", f"{SPR}/fsolo_{key[0]}_{int(key[1]*100)}", solos[key], (x, y, 0), cam_o, cyclic=True, start=1, coll_=A, contact=False)
        move_lin(o, r0, r1, dy=-1.3 * T)
    def dz(c, t):
        draw_character(c, LOOKS['zhuge'], zither_pose(t, eyes='closed', mouth='smile')); notes(c, 170, -640, t, 3)
    put("zhuge", 'S28', seq("zhuge", 'S28', dz, ppu=0.7), (0.0, -4.75, 11.36), cam_o, contact=False)
    open_doors()
    dm = dust_material("M_dust_ret2", (0.92, 0.58, 0.38), 0.7, r0, r1, speed=0.01)
    dust_card("rd0", (0, -34, -0.5), 30, 3, cam_o, dm, A)
    cam_keys(cam_o, [(r0, (1.6, -41.0, 1.7), (0, -10, 6.5)), (r1, (1.8, -44.5, 1.8), (0, -10, 7.0))], [(r0, 30), (r1, 30)])
    return dict(hide=None)

def S29(cam_o, f0, f1, r0, r1):
    def d(c, t):
        p = zither_pose(t, eyes='closed', mouth='smile', tempo=0.8, sway=0.5)
        if t > 0.45: p.eyes = 'wink'; p.mouth = 'smirk'; p.brows = 'raised'; p.look = -0.3
        draw_character(c, LOOKS['zhuge'], p); notes(c, 170, -660, t * 0.8, 4)
    put("zhuge", 'S29', seq("zhuge", 'S29', d, ppu=2.0), (0.0, -4.75, 11.36), cam_o, contact=False)
    smoke(cam_o, 'S29', r0)
    cam_keys(cam_o, [(r0, (0.5, -7.2, 12.42), (0, -4.75, 12.25)), (r1, (0.35, -6.6, 12.4), (0, -4.75, 12.28))], [(r0, 55), (r1, 62)])
    dof(cam_o, dist=2.2, fstop=2.0)
    return dict()
