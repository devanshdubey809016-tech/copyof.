# Per-shot helpers: lighting states, compositor look, 2D character cards, camera moves.
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.getcwd())          # project folder
PIPE = _os.path.dirname(_os.path.abspath(__file__))
_sys.path.insert(0, PIPE)
import bpy, math, os, glob, random
from mathutils import Vector, Euler
from kit import *

UNITS_PER_M = 330.0

def open_world():
    bpy.ops.wm.open_mainfile(filepath=ROOT + "/world.blend")
    s = bpy.context.scene; s.render.resolution_x = 720; s.render.resolution_y = 1280; s.render.fps = 30
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGB'; s.render.image_settings.color_depth = '8'
    return s

# ------------------------------------------------------------------ light states
LIGHT = {
    #          sun_elev, sun_azim(deg, compass of light direction), sun energy, sun colour,       sky str, haze(aerosol), haze colour,          mist start/depth, exposure
    'day':     dict(elev=42, az=-40, E=4.2, col=(1.0, 0.90, 0.76), sky=0.28, aer=1.6, haze=(0.80, 0.74, 0.66), mist=(120, 1400), exp=-1.05, hazemax=0.45),
    'dust':    dict(elev=36, az=-35, E=4.0, col=(1.0, 0.84, 0.64), sky=0.26, aer=3.5, haze=(0.84, 0.70, 0.52), mist=(80, 1100), exp=-1.0, hazemax=0.6),
    'golden':  dict(elev=14, az=-70, E=4.2, col=(1.0, 0.66, 0.38), sky=0.22, aer=2.5, haze=(0.92, 0.66, 0.42), mist=(100, 1300), exp=-0.75, hazemax=0.5),
    'sunset':  dict(elev=12, az=100, E=4.4, col=(1.0, 0.50, 0.24), sky=0.26, aer=3.0, haze=(0.94, 0.56, 0.36), mist=(80, 1100), exp=-0.45, hazemax=0.5),
    'inside':  dict(elev=34, az=25, E=4.2, col=(1.0, 0.86, 0.68), sky=0.26, aer=1.8, haze=(0.86, 0.76, 0.64), mist=(60, 500), exp=-1.0, hazemax=0.35),
    'ambush':  dict(elev=8, az=20, E=0.35, col=(0.55, 0.65, 1.0), sky=0.03, aer=2.0, haze=(0.22, 0.05, 0.05), mist=(14, 160), exp=0.9, hazemax=0.6),
}

def set_light(state, sun_az_override=None):
    p = LIGHT[state]
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.name.startswith("Sun")]: bpy.data.objects.remove(o)
    w, sk = sky_world(p['sky'], max(p['elev'], 0.5), 0)
    try: sk.aerosol_density = p['aer']
    except Exception:
        try: sk.dust_density = p['aer']
        except Exception: pass
    az = sun_az_override if sun_az_override is not None else p['az']
    try: sk.sun_rotation = math.radians(az + 90)
    except Exception: pass
    if p['E'] > 0:
        sun(p['E'], rot=(math.radians(90 - p['elev']), 0, math.radians(az)), color=p['col'], angle=1.2)
    cm = bpy.data.materials.get("M_clouds")
    if cm:
        e = cm.node_tree.nodes.get("CloudEmit")
        cols = {'golden': (1.0, 0.78, 0.6), 'sunset': (1.0, 0.62, 0.45), 'ambush': (0.35, 0.12, 0.12)}
        st = {'day': 0.55, 'dust': 0.5, 'golden': 0.5, 'sunset': 0.45, 'inside': 0.55, 'ambush': 0.05}
        if e:
            e.inputs["Strength"].default_value = st.get(state, 0.5) * 2 ** (-p['exp']) * 1.25
            if state in cols: e.inputs["Color"].default_value = (*cols[state], 1) if not e.inputs["Color"].is_linked else e.inputs["Color"].default_value
    w.mist_settings.start = p['mist'][0]; w.mist_settings.depth = p['mist'][1]; w.mist_settings.falloff = 'QUADRATIC'
    s = bpy.context.scene; s.view_settings.exposure = p['exp']
    s.view_settings.view_transform = 'AgX'
    for lk in ('AgX - Punchy', 'AgX - Medium High Contrast'):
        try: s.view_settings.look = lk; break
        except Exception: pass
    return p

# ------------------------------------------------------------------ compositor
def comp(state, grade=None, vignette=0.35, bloom=0.35, haze_scale=1.0):
    """grade: dict(lift, gamma, gain) RGB multipliers; haze from mist pass."""
    p = LIGHT[state]; s = bpy.context.scene
    ng = bpy.data.node_groups.get("Comp")
    if ng: bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    s.compositing_node_group = ng; N = ng.nodes; L = ng.links
    rl = N.new("CompositorNodeRLayers"); out = N.new("NodeGroupOutput")
    # haze: mix(image, hazecol, mist*hazemax)
    lt_ = N.new("ShaderNodeMapRange"); lt_.inputs["From Min"].default_value = 0.999; lt_.inputs["From Max"].default_value = 0.80
    lt_.inputs["To Min"].default_value = 0.0; lt_.inputs["To Max"].default_value = 1.0; lt_.clamp = True; L.new(rl.outputs["Mist"], lt_.inputs["Value"])
    m0 = N.new("ShaderNodeMath"); m0.operation = 'MULTIPLY'; L.new(rl.outputs["Mist"], m0.inputs[0]); L.new(lt_.outputs["Result"], m0.inputs[1])
    mm = N.new("ShaderNodeMath"); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = p['hazemax'] * haze_scale
    L.new(m0.outputs[0], mm.inputs[0])
    hz = N.new("ShaderNodeMix"); hz.data_type = 'RGBA'; hz.blend_type = 'MIX'
    L.new(mm.outputs[0], hz.inputs["Factor"]); L.new(rl.outputs["Image"], hz.inputs["A"]); hz.inputs["B"].default_value = (*p['haze'], 1)
    img = hz.outputs["Result"]
    # bloom
    if bloom > 0:
        gl = N.new("CompositorNodeGlare")
        try:
            gl.inputs["Type"].default_value = 'Bloom'
        except Exception:
            try: gl.glare_type = 'BLOOM'
            except Exception: pass
        try:
            gl.inputs["Threshold"].default_value = 0.85; gl.inputs["Strength"].default_value = bloom; gl.inputs["Size"].default_value = 0.6
        except Exception: pass
        L.new(img, gl.inputs["Image"]); img = gl.outputs[0]
    # grade
    if grade:
        cb = N.new("CompositorNodeColorBalance")
        def setv(name, v):
            for i in cb.inputs:
                if i.name == name and i.type in ('RGBA', 'VECTOR'):
                    try: i.default_value = (*v, 1)
                    except Exception: i.default_value = v
                    return
        for k in ('lift', 'gamma', 'gain'):
            if k in grade: setv(k.capitalize(), grade[k])
        L.new(img, cb.inputs["Image"]); img = cb.outputs[0]
    # vignette
    if vignette > 0:
        em = N.new("CompositorNodeEllipseMask")
        try:
            em.inputs["Size"].default_value = (0.95, 0.80)
        except Exception: pass
        bl = N.new("CompositorNodeBlur");
        try: bl.inputs["Size"].default_value = (260, 260)
        except Exception: pass
        L.new(em.outputs[0], bl.inputs["Image"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 1 - vignette; mr.inputs["To Max"].default_value = 1.0
        L.new(bl.outputs[0], mr.inputs["Value"])
        mul = N.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs["Factor"].default_value = 1.0
        cc = N.new("CompositorNodeCombineColor") if 'CompositorNodeCombineColor' in dir(bpy.types) else None
        L.new(img, mul.inputs["A"])
        # map range output is a float; feed into B (implicit float->colour conversion)
        L.new(mr.outputs["Result"], mul.inputs["B"]); img = mul.outputs["Result"]
    L.new(img, out.inputs[0])

# ------------------------------------------------------------------ 2D character cards
def card_material(name, first_png, nframes=1, cyclic=False, emit=0.55, diffuse=0.75, start=1, offset=0):
    img = bpy.data.images.load(first_png, check_existing=False); img.name = name
    if nframes > 1: img.source = 'SEQUENCE'
    img.alpha_mode = 'STRAIGHT'
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial")
    t = N.new("ShaderNodeTexImage"); t.image = img; t.interpolation = 'Cubic'; t.extension = 'CLIP'
    if nframes > 1:
        t.image_user.frame_duration = nframes; t.image_user.frame_start = start; t.image_user.frame_offset = offset
        t.image_user.use_auto_refresh = True; t.image_user.use_cyclic = cyclic
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = emit
    df = N.new("ShaderNodeBsdfDiffuse")
    mx = N.new("ShaderNodeMixRGB") if hasattr(bpy.types, "ShaderNodeMixRGB") else None
    L.new(t.outputs["Color"], em.inputs["Color"])
    sc = N.new("ShaderNodeMix"); sc.data_type = 'RGBA'; sc.blend_type = 'MULTIPLY'; sc.inputs["Factor"].default_value = 1.0
    L.new(t.outputs["Color"], sc.inputs["A"]); sc.inputs["B"].default_value = (diffuse, diffuse, diffuse, 1)
    L.new(sc.outputs["Result"], df.inputs["Color"])
    add = N.new("ShaderNodeAddShader"); L.new(em.outputs[0], add.inputs[0]); L.new(df.outputs[0], add.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent")
    mixs = N.new("ShaderNodeMixShader"); L.new(t.outputs["Alpha"], mixs.inputs["Fac"]); L.new(tr.outputs[0], mixs.inputs[1]); L.new(add.outputs[0], mixs.inputs[2])
    L.new(mixs.outputs[0], out.inputs["Surface"])
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m

def card(name, seq_dir, meta, loc, cam_obj=None, scale=1.0, nframes=None, cyclic=False, start=1, offset=0, coll_=None,
         emit=None, diffuse=0.45, face_cam=True, rot_z=None, shadow=True, contact=True):
    """meta: dict from sprites (w,h px, ox,oy px origin, ppu px per unit). Card origin = character feet."""
    files = sorted(glob.glob(seq_dir + "/*.png")); n = nframes or len(files)
    if emit is None: emit = 0.72 * 2 ** (-bpy.context.scene.view_settings.exposure)
    m = card_material(name, files[0], len(files), cyclic, emit, diffuse, start, offset)
    w_m = meta['w'] / meta['ppu'] / UNITS_PER_M * scale; h_m = meta['h'] / meta['ppu'] / UNITS_PER_M * scale
    ox_m = meta["ox"] / meta["ppu"] / UNITS_PER_M * scale; oy_m = meta["oy"] / meta["ppu"] / UNITS_PER_M * scale
    me = bpy.data.meshes.new(name)
    x0 = -ox_m; x1 = w_m - ox_m; zt = oy_m; zb = oy_m - h_m
    me.from_pydata([(x0, 0, zb), (x1, 0, zb), (x1, 0, zt), (x0, 0, zt)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UV")
    uv = me.uv_layers[0].data
    for i, (u, v) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv[i].uv = (u, v)
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); (coll_ or bpy.context.scene.collection).objects.link(o); o.location = loc
    if face_cam and cam_obj is not None:
        c = o.constraints.new('LOCKED_TRACK'); c.target = cam_obj; c.track_axis = 'TRACK_NEGATIVE_Y'; c.lock_axis = 'LOCK_Z'
    elif rot_z is not None: o.rotation_euler.z = math.radians(rot_z)
    o.visible_shadow = shadow
    if contact: contact_shadow(o, 0.45 * scale, coll_)
    return o

_blob = None
def contact_shadow(parent, radius, coll_=None):
    global _blob
    m = bpy.data.materials.get("M_contact")
    if m is None:
        m = bpy.data.materials.new("M_contact"); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
        for n in list(N): N.remove(n)
        out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = 'SPHERICAL'
        mp = N.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (0, 0, 0)
        L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], gr.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 1.0
        mr.inputs["To Min"].default_value = 0.0; mr.inputs["To Max"].default_value = 0.55
        pw = N.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = 1.6
        L.new(gr.outputs["Fac"], pw.inputs[0]); L.new(pw.outputs[0], mr.inputs["Value"])
        tr = N.new("ShaderNodeBsdfTransparent"); bk = N.new("ShaderNodeBsdfDiffuse"); bk.inputs["Color"].default_value = (0.02, 0.015, 0.01, 1)
        ms = N.new("ShaderNodeMixShader"); L.new(mr.outputs[0], ms.inputs["Fac"]); L.new(tr.outputs[0], ms.inputs[1]); L.new(bk.outputs[0], ms.inputs[2])
        L.new(ms.outputs[0], out.inputs["Surface"])
    me = bpy.data.meshes.get("contact_me")
    if me is None:
        me = bpy.data.meshes.new("contact_me"); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m)
    b = bpy.data.objects.new("contact", me); (coll_ or bpy.context.scene.collection).objects.link(b)
    b.location = parent.location + Vector((0, 0, 0.03)); b.scale = (radius, radius * 0.6, 1); b.visible_shadow = False
    b["follow"] = parent.name
    return b

def follow_contacts():
    """Keep contact blobs under their cards for animated cards (call after keyframing card locations)."""
    for b in [o for o in bpy.data.objects if o.name.startswith("contact") and "follow" in o]:
        p = bpy.data.objects.get(b["follow"])
        if p and p.animation_data:
            c = b.constraints.new('COPY_LOCATION'); c.target = p; c.use_z = False

# ------------------------------------------------------------------ camera keys
def cam_keys(cam_obj, keys, lens_keys=None, interp='BEZIER'):
    """keys: list of (frame, loc, target[, roll])"""
    prev = None
    for k in keys:
        f, loc, tgt = k[0], k[1], k[2]; roll = k[3] if len(k) > 3 else 0
        q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y')
        if roll:
            q = q @ Euler((0, 0, math.radians(roll))).to_quaternion()
        e = q.to_euler('XYZ', prev) if prev is not None else q.to_euler('XYZ')
        prev = e
        cam_obj.location = loc; cam_obj.rotation_euler = e
        cam_obj.keyframe_insert("location", frame=f); cam_obj.keyframe_insert("rotation_euler", frame=f)
    if lens_keys:
        for f, lens in lens_keys:
            cam_obj.data.lens = lens; cam_obj.data.keyframe_insert("lens", frame=f)
    set_interp(cam_obj, interp)
    if cam_obj.data.animation_data: set_interp(cam_obj.data, interp)

def set_interp(idb, interp='BEZIER'):
    ad = idb.animation_data
    if not ad or not ad.action: return
    for fc in _fcurves(ad.action):
        for kp in fc.keyframe_points:
            kp.interpolation = interp; kp.handle_left_type = 'AUTO_CLAMPED'; kp.handle_right_type = 'AUTO_CLAMPED'
        fc.update()

def _fcurves(action):
    try:
        return list(action.fcurves)
    except Exception:
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags: out += list(cb.fcurves)
        return out

def fix_euler(cam_obj):
    """Avoid 360-degree flips between keys."""
    ad = cam_obj.animation_data
    if not ad or not ad.action: return
    for fc in _fcurves(ad.action):
        if fc.data_path != "rotation_euler": continue
        prev = None
        for kp in fc.keyframe_points:
            if prev is not None:
                while kp.co[1] - prev > math.pi: kp.co[1] -= 2 * math.pi
                while kp.co[1] - prev < -math.pi: kp.co[1] += 2 * math.pi
            prev = kp.co[1]
        fc.update()

def dof(cam_obj, focus_obj=None, dist=None, fstop=2.8):
    cam_obj.data.dof.use_dof = True; cam_obj.data.dof.aperture_fstop = fstop
    if focus_obj: cam_obj.data.dof.focus_object = focus_obj
    elif dist: cam_obj.data.dof.focus_distance = dist

def hide(names_prefix):
    for o in bpy.data.objects:
        if o.name.startswith(names_prefix): o.hide_render = True

def render_frames(out_dir, f0, f1, samples=4, mblur=False):
    s = bpy.context.scene; s.cycles.samples = samples
    s.render.use_motion_blur = mblur; s.render.motion_blur_shutter = 0.5
    os.makedirs(out_dir, exist_ok=True)
    s.frame_start = f0; s.frame_end = f1
    s.render.filepath = out_dir + "/"
    s.render.use_overwrite = False; s.render.use_placeholder = True
    bpy.ops.render.render(animation=True)
