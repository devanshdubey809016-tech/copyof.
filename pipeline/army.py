# Army strips (rows of 2D soldiers), dust cloud cards, Wei banners.
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.getcwd())          # project folder
PIPE = _os.path.dirname(_os.path.abspath(__file__))
_sys.path.insert(0, PIPE)
import sys, math, random, os, json; from sprites import *

SPACING_U = 0.75 * 330  # units between soldiers in a row
NSOL = 32

def strip_sprites(force=False):
    metas = {}
    for view in ('front', 'back'):
        for var in (0, 1, 2, 3):
            rnd = random.Random(10 + var * 7 + (view == 'back') * 3)
            sol = []
            for i in range(NSOL):
                lk = LOOKS['sol_wei1' if rnd.random() < 0.55 else 'sol_wei2']
                banner = (i % 11 == 4 + var * 3)
                sol.append(dict(lk=lk, ph=rnd.random(), dx=rnd.uniform(-40, 40), dy=rnd.uniform(-10, 10), tilt=rnd.uniform(-6, 6), banner=banner,
                                mouth=rnd.choice(['flat', 'frown', 'tight', 'smile']), brows=rnd.choice(['angry', 'neutral', 'furrow'])))
            def draw(c, f, sol=sol, view=view):
                t = f / 12.0
                for i, sd in enumerate(sol):
                    x = (i - (NSOL - 1) / 2) * SPACING_U + sd['dx']
                    w = walk(t + sd['ph'], 1.0, 16)
                    p = Pose(x=x, y=w['y'] + sd['dy'], ll=w['ll'], rl=w['rl'], la=w['la'], facing=view,
                             mouth=sd['mouth'], brows=sd['brows'], lean=sd['tilt'] * 0.3)
                    if sd['banner']: p.rprop = 'banner_wei'; p.ra = (-70, -95)
                    else: p.rprop = 'spear'; p.ra = (60, -80); p.prop_ang = sd['tilt']
                    draw_character(c, sd['lk'], p)
            half = (NSOL / 2 + 1) * SPACING_U
            metas[f"{view}{var}"] = make_seq(f"strip_{view}{var}", 12, draw, box=(-half, -1000, half, 60), ppu=0.36, force=force)
    return metas

def dust_material(name="M_dust", color=(0.80, 0.66, 0.50), density=1.0, f0=1, f1=600, speed=0.004):
    import bpy
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    m["dust"] = [float(color[0]), float(color[1]), float(color[2]), float(density), float(f0), float(f1)]
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = '4D'; nz.inputs["Scale"].default_value = 0.08; nz.inputs["Detail"].default_value = 8; nz.inputs["Roughness"].default_value = 0.6
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    nz.inputs["W"].default_value = 0.0; nz.inputs["W"].keyframe_insert("default_value", frame=f0)
    nz.inputs["W"].default_value = (f1 - f0) * speed; nz.inputs["W"].keyframe_insert("default_value", frame=f1)
    mp.inputs["Location"].default_value = (0, 0, 0); mp.inputs["Location"].keyframe_insert("default_value", frame=f0)
    mp.inputs["Location"].default_value = ((f1 - f0) * 0.02, 0, (f1 - f0) * 0.006); mp.inputs["Location"].keyframe_insert("default_value", frame=f1)
    from shotkit import _fcurves
    for fc in _fcurves(m.node_tree.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    ramp = N.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.42; ramp.color_ramp.elements[1].position = 0.75
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    # edge fade from generated coords
    gen = tc.outputs["Generated"]
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(gen, sep.inputs["Vector"])
    def bell(sock, a, b):
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = a; mr.inputs["From Max"].default_value = b
        L.new(sock, mr.inputs["Value"]); return mr.outputs["Result"]
    ex1 = bell(sep.outputs["X"], 0.0, 0.25); ex2 = bell(sep.outputs["X"], 1.0, 0.75); ez = bell(sep.outputs["Z"], 1.0, 0.35)
    m1 = N.new("ShaderNodeMath"); m1.operation = 'MULTIPLY'; L.new(ex1, m1.inputs[0]); L.new(ex2, m1.inputs[1])
    m2 = N.new("ShaderNodeMath"); m2.operation = 'MULTIPLY'; L.new(m1.outputs[0], m2.inputs[0]); L.new(ez, m2.inputs[1])
    m3 = N.new("ShaderNodeMath"); m3.operation = 'MULTIPLY'; L.new(m2.outputs[0], m3.inputs[0]); L.new(ramp.outputs["Color"], m3.inputs[1])
    m4 = N.new("ShaderNodeMath"); m4.operation = 'MULTIPLY'; m4.inputs[1].default_value = density; m4.use_clamp = True; L.new(m3.outputs[0], m4.inputs[0])
    df = N.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (*color, 1)
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1); em.inputs["Strength"].default_value = 0.35
    ad = N.new("ShaderNodeAddShader"); L.new(df.outputs[0], ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader")
    L.new(m4.outputs[0], ms.inputs["Fac"]); L.new(tr.outputs[0], ms.inputs[1]); L.new(ad.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs["Surface"])
    return m

PUFFS = ROOT + "/chars/puffs"

def puff_material(k, color, density):
    import bpy
    key = f"M_puff{k}_{int(color[0]*100)}_{int(color[1]*100)}_{int(color[2]*100)}_{int(density*100)}"
    m = bpy.data.materials.get(key)
    if m: return m
    m = bpy.data.materials.new(key); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); tex = N.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(f"{PUFFS}/puff{k}.png", check_existing=True); tex.interpolation = 'Linear'; tex.extension = 'CLIP'
    tex.image.alpha_mode = 'STRAIGHT'
    mul = N.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs["Factor"].default_value = 1
    L.new(tex.outputs["Color"], mul.inputs["A"]); mul.inputs["B"].default_value = (*color, 1)
    df = N.new("ShaderNodeBsdfDiffuse"); L.new(mul.outputs["Result"], df.inputs["Color"])
    em = N.new("ShaderNodeEmission"); L.new(mul.outputs["Result"], em.inputs["Color"]); em.inputs["Strength"].default_value = 0.42
    ad = N.new("ShaderNodeAddShader"); L.new(df.outputs[0], ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1])
    am = N.new("ShaderNodeMath"); am.operation = 'MULTIPLY'; am.inputs[1].default_value = min(1.0, 0.75 * density); am.use_clamp = True
    L.new(tex.outputs["Alpha"], am.inputs[0])
    tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader")
    L.new(am.outputs[0], ms.inputs["Fac"]); L.new(tr.outputs[0], ms.inputs[1]); L.new(ad.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs["Surface"])
    return m

def dust_card(name, loc, w, h, cam_obj, mat, coll_=None):
    """Dust cloud = many overlapping, slowly billowing camera-facing puff sprites in 3 depth rows (not a flat wall).
    Returns an Empty (animate its scale/location like the old card)."""
    import bpy
    color, density, f0, f1 = (0.80, 0.66, 0.50), 1.0, 1, 300
    if mat is not None and "dust" in mat.keys():
        d = list(mat["dust"]); color = tuple(d[:3]); density = d[3]; f0, f1 = int(d[4]), int(d[5])
    col_ = coll_ or bpy.context.scene.collection
    root = bpy.data.objects.new(name, None); col_.objects.link(root); root.location = loc
    rnd = random.Random(sum(map(ord, name)))
    import json as _j; asp = {int(k): v for k, v in _j.load(open(f"{PUFFS}/meta.json")).items()}
    per_row = max(4, min(40, int(w / (h * 0.75))))
    n = 0
    for row, (dy, zs, ss) in enumerate(((-0.25, 1.0, 1.0), (0.0, 1.15, 1.15), (0.3, 1.3, 1.3))):
        for i in range(per_row):
            u = (i + rnd.uniform(-0.4, 0.4)) / max(1, per_row - 1) - 0.5
            edge = 1 - (2 * abs(u)) ** 3            # lower towards the ends
            k = rnd.randrange(6)
            sz = h * rnd.uniform(0.9, 1.5) * ss * (0.55 + 0.45 * edge); hz = sz / asp[k]
            me = bpy.data.meshes.new(f"{name}_pm{n}")
            me.from_pydata([(-sz / 2, 0, -hz * 0.12), (sz / 2, 0, -hz * 0.12), (sz / 2, 0, hz * 0.88), (-sz / 2, 0, hz * 0.88)], [], [(0, 1, 2, 3)])
            me.uv_layers.new(name="UV")
            for k_, (a_, b_) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): me.uv_layers[0].data[k_].uv = (a_, b_)
            shade = rnd.uniform(0.88, 1.06)
            me.materials.append(puff_material(k, tuple(min(1, c_ * shade) for c_ in color), density))
            o = bpy.data.objects.new(f"{name}_p{n}", me); col_.objects.link(o); o.parent = root
            o.location = (u * w, dy * h * (1 if w > 4 * h else 0.3), h * rnd.uniform(-0.05, 0.12) * zs)
            o.visible_shadow = False
            try: o.visible_diffuse = False
            except Exception: pass
            if cam_obj:
                c = o.constraints.new('LOCKED_TRACK'); c.target = cam_obj; c.track_axis = 'TRACK_NEGATIVE_Y'; c.lock_axis = 'LOCK_Z'
            # billow: slow growth, rise and drift (linear, no flicker)
            s0 = rnd.uniform(0.80, 0.95); s1 = s0 * rnd.uniform(1.12, 1.30)
            o.scale = (s0,) * 3; o.keyframe_insert("scale", frame=f0)
            o.scale = (s1,) * 3; o.keyframe_insert("scale", frame=f1)
            x0, y0, z0 = o.location
            o.keyframe_insert("location", frame=f0)
            o.location = (x0 + rnd.uniform(-0.08, 0.08) * h, y0, z0 + rnd.uniform(0.04, 0.14) * h); o.keyframe_insert("location", frame=f1)
            from shotkit import _fcurves
            for fc in _fcurves(o.animation_data.action):
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
            n += 1
    sc = bpy.context.scene; sc.cycles.transparent_max_bounces = max(sc.cycles.transparent_max_bounces, 64)
    return root

def army_block(metas, center, rows, row_gap, view, speed, f0, f1, coll_, name="blk", rnd=None, rot_extra=0.0, hide_from=None, march=None):
    """Rows of strips centred at `center`, marching along +y (front view, rot 180) or -y (back view)."""
    import bpy
    from shotkit import card_material, UNITS_PER_M
    rnd = rnd or random.Random(1)
    objs = []
    for r in range(rows):
        var = rnd.randint(0, 3); key = f"{view}{var}"; meta = metas[key]
        matname = f"M_strip_{key}"
        m = bpy.data.materials.get(matname)
        if m is None:
            m = card_material(matname, f"{SPR}/strip_{key}/0001.png", 12, True, emit=0.72 * 2 ** (-bpy.context.scene.view_settings.exposure), diffuse=0.45, start=1, offset=0)
        w_m = meta['w'] / meta['ppu'] / UNITS_PER_M; h_m = meta['h'] / meta['ppu'] / UNITS_PER_M
        ox = meta['ox'] / meta['ppu'] / UNITS_PER_M; oy = meta['oy'] / meta['ppu'] / UNITS_PER_M
        me = bpy.data.meshes.get(f"strip_me_{key}")
        if me is None:
            me = bpy.data.meshes.new(f"strip_me_{key}")
            me.from_pydata([(-ox, 0, oy - h_m), (w_m - ox, 0, oy - h_m), (w_m - ox, 0, oy), (-ox, 0, oy)], [], [(0, 1, 2, 3)])
            me.uv_layers.new(name="UV"); uv = me.uv_layers[0].data
            for i, (u, v) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv[i].uv = (u, v)
        if not me.materials: me.materials.append(m)
        o = bpy.data.objects.new(f"{name}_{r}", me); coll_.objects.link(o)
        o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m
        dirn = march if march is not None else (1 if view == 'front' else -1)
        y0 = center[1] - dirn * r * row_gap
        x0 = center[0] + rnd.uniform(-1.5, 1.5)
        o.rotation_euler.z = math.radians(180 if view == 'front' else 0) + rot_extra
        o.location = (x0, y0 + dirn * speed * 0, center[2]); o.keyframe_insert("location", frame=f0)
        o.location = (x0, y0 + dirn * speed * (f1 - f0) / 30.0, center[2]); o.keyframe_insert("location", frame=f1)
        from shotkit import _fcurves
        for fc in _fcurves(o.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        o.visible_shadow = True
        objs.append(o)
    return objs
