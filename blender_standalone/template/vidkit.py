"""vidkit — reusable Blender/Cycles building blocks for a standalone video repo (no Three.js).

Imported by scene.py (same folder). Runs inside `blender -b -P scene.py` (Blender 5.2 LTS, also works on 4.2+).
Output format: vertical Shorts, 1080x1920 (9:16), 30 fps.
Contents: GPU setup (OPTIX -> CUDA -> CPU fallback), render settings, procedural materials, mesh helpers,
room/environment helpers, stylised 3D characters (empty-hierarchy rig, walk cycle, poses, blink, lip flap),
single-camera shot system with hard cuts, burnt-in word-timed captions, and the frame render loop (resumable).

Axes: Z up, characters face -Y at yaw 0, metres. Times are seconds; frames are 1-based at FPS (default 30)."""
import bpy, bmesh, math, os, json, wave, struct
from mathutils import Vector, Matrix, Euler

FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))


def log(*a):
    print('[vidkit]', *a, flush=True)


def f_of(t):
    """seconds -> 1-based frame"""
    return int(round(t * FPS)) + 1


# ============================================================ scene / GPU / render settings
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    return sc


def setup_gpu(scene):
    """Prefer OPTIX, fall back to CUDA, then CPU. Prints which device is used. Returns the backend name."""
    prefs = bpy.context.preferences.addons['cycles'].preferences
    used = None
    for backend in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = backend
        except (TypeError, ValueError):
            log(f'{backend}: not supported by this Blender build')
            continue
        if hasattr(prefs, 'refresh_devices'):
            prefs.refresh_devices()
        else:
            prefs.get_devices()
        devs = [d for d in prefs.devices if d.type == backend]
        if not devs:
            log(f'{backend}: no device available on this host/driver')
            continue
        for d in prefs.devices:
            d.use = (d.type == backend)
        used = backend
        names = ', '.join(d.name for d in devs)
        print('=' * 72 + f'\n  GPU RENDERING: Cycles {backend} on: {names}\n' + '=' * 72, flush=True)
        break
    cy = scene.cycles
    if used:
        cy.device = 'GPU'
    else:
        prefs.compute_device_type = 'NONE'
        cy.device = 'CPU'
        print('=' * 72 + '\n  WARNING: no OPTIX/CUDA GPU found - rendering on CPU (slow)\n' + '=' * 72, flush=True)
    cy.use_denoising = True
    try:
        cy.denoiser = 'OPTIX' if used == 'OPTIX' else 'OPENIMAGEDENOISE'
    except TypeError:
        cy.denoiser = 'OPENIMAGEDENOISE'
    for k, v in (('denoising_input_passes', 'RGB_ALBEDO_NORMAL'), ('denoising_prefilter', 'ACCURATE'), ('denoising_quality', 'HIGH')):
        try:
            setattr(cy, k, v)                                   # albedo + normal guides keep texture detail through the denoiser
        except (AttributeError, TypeError):
            pass
    if hasattr(cy, 'denoising_use_gpu'):
        cy.denoising_use_gpu = bool(used)
    log('denoiser:', cy.denoiser)
    return used or 'CPU'


def setup_render(scene, duration, width=1080, height=1920, samples=None, out_dir=None):
    """Cycles, 1080x1920 (vertical Shorts), 30 fps, PNG frames to ./frames/frame_####.png. Env overrides: SAMPLES, TEST=1 (quarter res, 16 spp),
    FRAMES=a-b (render only that range, for tests), RES_PCT=n (resolution %), STEP=n (every n-th frame)."""
    test = os.environ.get('TEST') == '1'
    r = scene.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y = width, height
    r.resolution_percentage = int(os.environ.get('RES_PCT', 25 if test else 100))
    r.fps = FPS
    scene.frame_start = 1
    scene.frame_end = int(round(duration * FPS))
    if os.environ.get('FRAMES'):
        a, b = os.environ['FRAMES'].split('-')
        scene.frame_start, scene.frame_end = int(a), int(b)
    scene.frame_step = int(os.environ.get('STEP', 1))          # STEP=3: every 3rd frame (animatic checks)
    cy = scene.cycles
    cy.samples = int(os.environ.get('SAMPLES', 16 if test else (samples or 256)))
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.01                                # realism standard: clean shadows, glossy and volumes
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 12, 6, 6, 12
    cy.volume_bounces = 2
    cy.transparent_max_bounces = 16
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.blur_glossy = 0.5
    cy.sample_clamp_indirect = 10.0
    if hasattr(cy, 'use_light_tree'):
        cy.use_light_tree = True                                # many practical lights stay noise-free
    r.use_motion_blur = os.environ.get('MBLUR', '1') == '1'      # real shutter (180°); off for probes with MBLUR=0
    r.motion_blur_shutter = 0.5
    r.use_persistent_data = True          # keeps BVH/textures between frames: big speed-up for animations
    r.film_transparent = False
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
        scene.view_settings.exposure = 0.0                      # key per shot with key_exposure() — never brighten the world to 'see' things
    except TypeError:
        scene.view_settings.view_transform = 'Filmic'
    out_dir = out_dir or os.path.join(os.getcwd(), 'frames')
    os.makedirs(out_dir, exist_ok=True)
    r.filepath = os.path.join(out_dir, 'frame_####')
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    r.image_settings.compression = 15
    r.use_file_extension = True
    r.use_overwrite = False                # resumable: an interrupted render continues where it stopped
    r.use_placeholder = True
    log(f'render {r.resolution_x * r.resolution_percentage // 100}x{r.resolution_y * r.resolution_percentage // 100} '
        f'{FPS} fps frames {scene.frame_start}-{scene.frame_end} spp {cy.samples} -> {r.filepath}')


def render_frames(scene):
    import time
    t0 = time.time()
    bpy.ops.render.render(animation=True, write_still=False)
    n = scene.frame_end - scene.frame_start + 1
    log(f'rendered {n} frames in {time.time() - t0:.1f} s ({(time.time() - t0) / max(n, 1):.2f} s/frame incl. skipped)')


# ============================================================ mesh helpers
def _obj(name, me, mat=None, smooth=True, parent=None, coll=None):
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(o)
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def _bm_to(name, bm, mat=None, smooth=True, **kw):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return _obj(name, me, mat, smooth, **kw)


def box(name, size, loc=(0, 0, 0), mat=None, rot=(0, 0, 0), bevel=0.0, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0:
        bevel = min(bevel, 0.4 * min(size))                    # a bevel >= half the thickness collapses faces (degenerate geometry)
        bmesh.ops.bevel(bm, geom=bm.verts[:] + bm.edges[:], offset=bevel, segments=3, affect='EDGES', profile=0.5, clamp_overlap=True)
    o = _bm_to(name, bm, mat, smooth=bevel > 0, parent=parent)
    o.location, o.rotation_euler = loc, rot
    if bevel > 0:
        o.data.set_sharp_from_angle(angle=math.radians(40)) if hasattr(o.data, 'set_sharp_from_angle') else None
    return o


def sphere(name, r, loc=(0, 0, 0), mat=None, scale=(1, 1, 1), seg=32, rings=16, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    o = _bm_to(name, bm, mat, parent=parent)
    o.location, o.scale = loc, scale
    return o


def cylinder(name, r1, r2, depth, loc=(0, 0, 0), mat=None, rot=(0, 0, 0), seg=32, cap=True, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=depth)
    o = _bm_to(name, bm, mat, parent=parent)
    o.location, o.rotation_euler = loc, rot
    return o


def capsule_between(name, a, b, r, mat=None, parent=None, seg=20):
    """Rounded limb from point a to point b (world rest coordinates)."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=12, radius=r)
    for v in bm.verts:                     # stretch the sphere's equator into a capsule
        if v.co.z > 1e-6:
            v.co.z += L / 2
        elif v.co.z < -1e-6:
            v.co.z -= L / 2
    o = _bm_to(name, bm, mat)
    o.location = (a + b) / 2
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference((b - a).normalized()).to_euler()
    if parent:
        parent_keep(o, parent)
    return o


def _gauss(dx, dy, dz, sx, sy, sz):
    return math.exp(-((dx / sx) ** 2 + (dy / sy) ** 2 + (dz / sz) ** 2))


def _head_mesh(name, R, mat):
    """Single smooth stylised head: egg-shaped skull, tapering jaw, soft chin, gentle cheeks, brow ridge and eye sockets, all as smooth
    deformations of one sphere (+ subdivision), so the face reads as one surface. Faces -Y."""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=R)
    for v in bm.verts:
        x, y, z = v.co
        zn = z / R
        if zn < 0:                                             # jaw: narrower toward the chin, slightly forward
            k = (-zn) ** 1.6
            x *= 1 - 0.28 * k; y *= 1 - 0.12 * k
        y *= 0.97; z *= 1.08
        if y < 0:                                              # front-only soft features
            f = -y / R
            y -= f * R * (0.06 * _gauss(x, 0, z + 0.78 * R, 0.28 * R, 1, 0.22 * R)           # chin
                          + 0.035 * (_gauss(x - 0.42 * R, 0, z + 0.22 * R, 0.22 * R, 1, 0.2 * R) + _gauss(x + 0.42 * R, 0, z + 0.22 * R, 0.22 * R, 1, 0.2 * R))   # cheeks
                          + 0.03 * _gauss(x, 0, z - 0.32 * R, 0.55 * R, 1, 0.08 * R)        # brow ridge
                          - 0.03 * (_gauss(x - 0.33 * R, 0, z - 0.05 * R, 0.16 * R, 1, 0.13 * R) + _gauss(x + 0.33 * R, 0, z - 0.05 * R, 0.16 * R, 1, 0.13 * R)))  # sockets
        v.co = Vector((x, y, z))
    o = _bm_to(name, bm, mat)
    o.modifiers.new('smooth', 'SUBSURF').levels = 1
    return o


def _nose_mesh(name, R, mat):
    """Smooth stylised nose: one teardrop (narrow bridge, rounded tip), blended into the face."""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        t = (1 - z) / 2                                        # 0 at the top (bridge) .. 1 at the bottom (tip)
        w = 0.045 + 0.05 * t ** 1.5; d = 0.05 + 0.07 * t ** 1.3
        v.co = Vector((x * w * R, y * d * R - 0.02 * R * t, z * 0.17 * R))
    o = _bm_to(name, bm, mat)
    o.modifiers.new('smooth', 'SUBSURF').levels = 1
    return o


def tapered_between(name, a, b, r1, r2, mat=None, parent=None, seg=20):
    """Tapered rounded limb from a (radius r1) to b (radius r2), world rest coordinates; parented keeping the transform."""
    a, b = Vector(a), Vector(b)
    L = max((b - a).length, 1e-5)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=12, radius=1.0)
    for v in bm.verts:
        if v.co.z >= 0:
            v.co = Vector((v.co.x * r2, v.co.y * r2, v.co.z * r2 + L / 2))
        else:
            v.co = Vector((v.co.x * r1, v.co.y * r1, v.co.z * r1 - L / 2))
    o = _bm_to(name, bm, mat)
    o.location = (a + b) / 2
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference((b - a).normalized()).to_euler()
    if parent:
        parent_keep(o, parent)
    return o


def parent_keep(child, parent):
    bpy.context.view_layer.update()
    mw = child.matrix_world.copy()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    child.matrix_world = mw


def empty(name, loc=(0, 0, 0), parent=None, size=0.05):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    bpy.context.scene.collection.objects.link(e)
    e.location = loc
    if parent:
        e.parent = parent
    return e


# ============================================================ materials (procedural, Principled BSDF)
def _set(bsdf, name, val):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = val


def mat_basic(name, color, rough=0.5, metal=0.0, sss=0.0, sheen=0.0, emit=None, emit_strength=0.0, spec=0.5, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    _set(b, 'Base Color', (*color, 1))
    _set(b, 'Roughness', rough)
    _set(b, 'Metallic', metal)
    _set(b, 'Subsurface Weight', sss)
    _set(b, 'Subsurface Radius', (0.9, 0.45, 0.3))
    _set(b, 'Subsurface Scale', 0.02)
    _set(b, 'Sheen Weight', sheen)
    _set(b, 'Specular IOR Level', spec)
    _set(b, 'Coat Weight', coat)
    if emit:
        _set(b, 'Emission Color', (*emit, 1))
        _set(b, 'Emission Strength', emit_strength)
    m.diffuse_color = (*color, 1)
    return m


def mat_procedural(name, kind, c1, c2=None, rough=0.55, scale=4.0, bump=0.15, metal=0.0, sheen=0.0):
    """kind: wood | plaster | fabric | metal_brushed | tile | concrete | paper | leather."""
    m = mat_basic(name, c1, rough, metal, sheen=sheen)
    nt = m.node_tree
    N, Lk = nt.nodes, nt.links
    b = N.get('Principled BSDF')
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    Lk.new(tc.outputs['Object'], mp.inputs['Vector'])
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].color = (*(c2 or [c * 0.7 for c in c1]), 1)
    bmp = N.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = bump
    if kind == 'wood':
        mp.inputs['Scale'].default_value = (scale * 0.25, scale * 4, scale * 0.25)
        w = N.new('ShaderNodeTexWave'); w.wave_type = 'RINGS'
        w.inputs['Scale'].default_value = 2.0; w.inputs['Distortion'].default_value = 6.0; w.inputs['Detail'].default_value = 3
        Lk.new(mp.outputs['Vector'], w.inputs['Vector']); src = w.outputs['Fac']
    elif kind in ('plaster', 'concrete', 'paper'):
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 6.0 if kind != 'paper' else 30.0
        n.inputs['Detail'].default_value = 8; n.inputs['Roughness'].default_value = 0.6
        Lk.new(mp.outputs['Vector'], n.inputs['Vector']); src = n.outputs['Fac']
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.7
    elif kind == 'fabric':
        w1 = N.new('ShaderNodeTexWave'); w1.inputs['Scale'].default_value = 120; w1.wave_profile = 'SIN'
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3
        Lk.new(mp.outputs['Vector'], w1.inputs['Vector']); Lk.new(mp.outputs['Vector'], n.inputs['Vector'])
        mix = N.new('ShaderNodeMath'); mix.operation = 'MULTIPLY_ADD'
        Lk.new(n.outputs['Fac'], mix.inputs[0]); mix.inputs[1].default_value = 0.6; Lk.new(w1.outputs['Fac'], mix.inputs[2])
        src = mix.outputs[0]
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.3, 1.2
    elif kind == 'metal_brushed':
        mp.inputs['Scale'].default_value = (scale * 60, scale * 0.5, scale * 0.5)
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 4; n.inputs['Detail'].default_value = 10
        Lk.new(mp.outputs['Vector'], n.inputs['Vector']); src = n.outputs['Fac']
    elif kind == 'tile':
        br = N.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1.0
        br.inputs['Mortar Size'].default_value = 0.01; br.inputs['Brick Width'].default_value = 1.0; br.inputs['Row Height'].default_value = 1.0
        br.inputs['Color1'].default_value = (*c1, 1); br.inputs['Color2'].default_value = (*[c * 0.92 for c in c1], 1)
        br.inputs['Mortar'].default_value = (*(c2 or [0.3, 0.3, 0.3]), 1)
        Lk.new(mp.outputs['Vector'], br.inputs['Vector'])
        Lk.new(br.outputs['Color'], b.inputs['Base Color']); Lk.new(br.outputs['Fac'], bmp.inputs['Height'])
        Lk.new(bmp.outputs['Normal'], b.inputs['Normal'])
        return m
    else:  # leather / default
        n = N.new('ShaderNodeTexVoronoi'); n.inputs['Scale'].default_value = 40
        Lk.new(mp.outputs['Vector'], n.inputs['Vector']); src = n.outputs['Distance']
    Lk.new(src, ramp.inputs['Fac'])
    Lk.new(ramp.outputs['Color'], b.inputs['Base Color'])
    Lk.new(src, bmp.inputs['Height'])
    Lk.new(bmp.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_glass(name, tint=(0.9, 0.95, 1.0), rough=0.02):
    m = mat_basic(name, tint, rough)
    b = m.node_tree.nodes.get('Principled BSDF')
    _set(b, 'Transmission Weight', 1.0)
    _set(b, 'IOR', 1.45)
    return m


def mat_emit(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*color, 1)
    e.inputs['Strength'].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(e.outputs[0], o.inputs['Surface'])
    return m


# ============================================================ world / lights / environment helpers
def world(color=(0.55, 0.65, 0.8), strength=0.6):
    w = bpy.data.worlds.new('World')
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (*color, 1)
    bg.inputs['Strength'].default_value = strength
    return w


def light(name, kind, loc, energy, color=(1, 1, 1), rot=(0, 0, 0), size=0.5, spot=45, shadow_soft=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    if kind == 'AREA':
        ld.size = size
    if kind == 'SPOT':
        ld.spot_size = math.radians(spot); ld.spot_blend = 0.4
    if kind in ('POINT', 'SPOT'):
        ld.shadow_soft_size = size
    if kind == 'SUN':
        ld.angle = math.radians(shadow_soft or 2.0)
    o = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    if hasattr(o, 'visible_camera'):
        o.visible_camera = False             # a lamp is never seen as a glowing card; practicals show their own emissive bulb mesh
        o.visible_transmission = False       # ...not through window glass either (it washed the whole window white)
    return o


def aim(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def room(w, d, h, floor_mat, wall_mat, ceil_mat=None, window=None, skirting=None, open_side='-Y', thick=0.12):
    """Box room centred on x=0, y=0, floor at z=0. open_side: which wall to omit for the camera ('-Y' or None).
    window: dict(wall='+Y'|'+X'|'-X', x|y=centre, z=sill, w=, h=) cuts a real opening (boolean) with glass."""
    parts = []
    parts.append(box('floor', (w, d, thick), (0, 0, -thick / 2), floor_mat))
    if ceil_mat:
        parts.append(box('ceiling', (w, d, thick), (0, 0, h + thick / 2), ceil_mat))
    walls = {'+Y': ((w + 2 * thick, thick, h), (0, d / 2 + thick / 2, h / 2)), '-Y': ((w + 2 * thick, thick, h), (0, -d / 2 - thick / 2, h / 2)),
             '+X': ((thick, d, h), (w / 2 + thick / 2, 0, h / 2)), '-X': ((thick, d, h), (-w / 2 - thick / 2, 0, h / 2))}
    for k, (sz, loc) in walls.items():
        if k == open_side:
            continue
        o = box('wall' + k, sz, loc, wall_mat)
        parts.append(o)
        if window and window['wall'] == k:
            cut = box('win_cut', (window['w'], thick * 3, window['h']) if k[1] == 'Y' else (thick * 3, window['w'], window['h']),
                      (window.get('x', 0), loc[1], window['z'] + window['h'] / 2) if k[1] == 'Y' else (loc[0], window.get('y', 0), window['z'] + window['h'] / 2))
            mod = o.modifiers.new('win', 'BOOLEAN'); mod.object = cut; mod.operation = 'DIFFERENCE'
            cut.hide_render = cut.hide_viewport = True
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier='win')
            bpy.data.objects.remove(cut)
            frame_m = mat_basic('win_frame', (0.9, 0.9, 0.88), 0.4)
            fw, fd = 0.05, 0.06                                    # members inside the opening, flush with each other, panes between them
            ww, wh = window['w'], window['h']
            cx = window.get('x', 0) if k[1] == 'Y' else window.get('y', 0)
            cz = window['z'] + wh / 2
            def at(u, z):                                          # u along the wall, z up -> world
                return (cx + u, loc[1], z) if k[1] == 'Y' else (loc[0], cx + u, z)
            def sz(a_, b_, c_):
                return (a_, b_, c_) if k[1] == 'Y' else (b_, a_, c_)
            for dz in (-1, 1):
                parts.append(box('win_fr_h', sz(ww, fd, fw), at(0, cz + dz * (wh / 2 - fw / 2)), frame_m))
            for du in (-1, 1):
                parts.append(box('win_fr_v', sz(fw, fd, wh - 2 * fw), at(du * (ww / 2 - fw / 2), cz), frame_m))
            parts.append(box('win_fr_m', sz(fw * 0.6, fd, wh - 2 * fw), at(0, cz), frame_m))
            pane_w = (ww - 2 * fw - fw * 0.6) / 2
            gm = mat_glass('glass')
            for du in (-1, 1):
                g = box('win_glass', sz(pane_w, 0.008, wh - 2 * fw), at(du * (fw * 0.3 + pane_w / 2), cz), gm)
                g.visible_shadow = False         # window glass must not block sun/sky/area light (refractive caustics are off in Cycles)
                parts.append(g)
    if skirting:
        for k in ('+Y', '+X', '-X'):
            if k == open_side:
                continue
            sz, loc = walls[k]
            parts.append(box('skirt' + k, (sz[0] if k[1] == 'Y' else 0.02, 0.02 if k[1] == 'Y' else sz[1], 0.1),
                             (loc[0] - (0.06 if k == '+X' else -0.06 if k == '-X' else 0), loc[1] - (0.06 if k == '+Y' else 0), 0.05), skirting))
    return parts


# ============================================================ characters (stylised, fully 3D-shaded)
SKIN = (0.93, 0.74, 0.62)


class Character:
    """Stylised 3D character built from smooth meshes on an empty hierarchy (rest pose: standing, arms down, facing -Y).

    design keys: height (1.72), skin, hair {style: short|long|bun|bald|curly, color}, top {color, kind: shirt|coat|sweater|labcoat|uniform, length},
    pants color, shoes color, eyes (iris colour), headwear {type: none|cap|hardhat|fedora|helmet, color}, accessories [glasses, tie(color), badge(color)],
    head (1.0 = default size, stylised big head), build (1.0 = width)."""

    def __init__(self, name, design, loc=(0, 0, 0), yaw=0.0):
        self.name, self.d = name, design
        s = design.get('height', 1.72) / 1.72
        self.s = s
        W = design.get('build', 1.0)
        HS = design.get('head', 1.0)
        skin = mat_pbr(name + '_skin', tuple(design.get('skin', SKIN)), 0.5, bump=0.003, bump_scale=60, rough_var=0.08)   # smooth skin: no visible bump
        _set(skin.node_tree.nodes.get('Principled BSDF'), 'Subsurface Weight', 0.2); _set(skin.node_tree.nodes.get('Principled BSDF'), 'Subsurface Scale', 0.015)
        topc = design.get('top', {}).get('color', (0.25, 0.35, 0.55))
        top = mat_procedural(name + '_top', 'fabric', tuple(topc), tuple(c * 0.75 for c in topc), rough=0.8, scale=6, bump=0.05, sheen=0.3)
        pants = mat_procedural(name + '_pants', 'fabric', tuple(design.get('pants', (0.18, 0.18, 0.22))), None, rough=0.85, scale=6, bump=0.05, sheen=0.2)
        shoe_m = mat_pbr(name + '_shoe', tuple(design.get('shoes', (0.08, 0.06, 0.05))), 0.3, bump=0.05)
        _set(shoe_m.node_tree.nodes.get('Principled BSDF'), 'Coat Weight', 0.5)
        hairc = tuple(design.get('hair', {}).get('color', (0.12, 0.08, 0.05)))
        hair = mat_basic(name + '_hair', hairc, 0.55, sheen=0.4)
        white = mat_basic(name + '_eyew', (0.95, 0.95, 0.94), 0.15)
        iris = mat_basic(name + '_iris', tuple(design.get('eyes', (0.25, 0.14, 0.07))), 0.1, coat=1.0)
        mouthm = mat_basic(name + '_mouth', (0.35, 0.08, 0.08), 0.4)
        self.mats = dict(skin=skin, top=top, pants=pants, shoe=shoe_m, hair=hair)
        J = lambda x, y, z: Vector((x * s, y * s, z * s))
        # --- joint hierarchy (empties, world-aligned at rest)
        self.root = empty(name + '_root', (0, 0, 0))
        self.hips = empty(name + '_hips', J(0, 0, 0.95), self.root)
        self.chest = empty(name + '_chest', J(0, 0, 1.08), self.hips); self.chest.location = J(0, 0, 0.13)
        self.head = empty(name + '_head', J(0, 0, 0.4), self.chest)
        jt = {}
        for sd, sx in (('L', 1), ('R', -1)):
            sh = empty(f'{name}_sh{sd}', J(sx * 0.19 * W, 0, 0.27), self.chest)
            el = empty(f'{name}_el{sd}', J(0.01 * sx, 0, -0.27), sh)
            wr = empty(f'{name}_wr{sd}', J(0, 0, -0.25), el)
            hp = empty(f'{name}_hip{sd}', J(sx * 0.095 * W, 0, -0.03), self.hips)
            kn = empty(f'{name}_kn{sd}', J(0, 0, -0.43), hp)
            an = empty(f'{name}_an{sd}', J(0, 0, -0.42), kn)
            jt[sd] = dict(sh=sh, el=el, wr=wr, hip=hp, kn=kn, an=an)
        self.j = jt
        bpy.context.view_layer.update()
        P = lambda e: e.matrix_world.translation.copy()
        # ================= body v2 (2026-11-28): sculpted garment torso, tapered limbs, real hands, shaped shoes, detailed face
        # Rules: no part of one limb may sit inside another body part except at its own joint; arms hang clear of the torso
        # (rest abduction 6 deg); everything here is checked by integrity_report() (self pairs: forearm/hand vs torso/pelvis/thighs).
        kind = design.get('top', {}).get('kind', 'shirt')
        sleeve = design.get('top', {}).get('sleeves', 'long')
        acc = {a['type']: a for a in design.get('accessories', [])}
        YS = 0.66                                                     # front-back flattening of the torso
        cz = P(self.chest).z
        def tor_r(z):                                                 # garment half-width at height z (rest, metres)
            prof = [(0.90, 0.138), (0.97, 0.13), (1.08, 0.142), (1.20, 0.156), (1.29, 0.168), (1.35, 0.162), (1.40, 0.12), (1.445, 0.062)]
            if kind in ('coat', 'labcoat'):
                prof = [(0.48, 0.205), (0.70, 0.178), (0.90, 0.152)] + prof[1:]
            zz = z / s
            for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
                if z0 <= zz <= z1:
                    return (r0 + (r1 - r0) * (zz - z0) / (z1 - z0)) * s * W
            return prof[0][1] * s * W if zz < prof[0][0] else prof[-1][1] * s * W
        hem = (0.48 if kind in ('coat', 'labcoat') else 0.90) * s
        top_z = 1.445 * s
        zs = [hem + (top_z - hem) * i / 24 for i in range(25)]
        tor = lathe(f'{name}_torso', [(0.0, hem)] + [(tor_r(z), z) for z in zs] + [(0.0, top_z + 0.004 * s)], top, seg=40)
        tor.scale.y = YS; tor.data.materials.clear(); tor.data.materials.append(top)
        tor.modifiers.new('smooth', 'SUBSURF').levels = 1
        parent_keep(tor, self.chest)
        fy = lambda z, extra=0.0: -(tor_r(z) * YS) - extra             # front surface y of the garment at height z
        # pelvis / seat of the trousers + belt
        pel = sphere(f'{name}_pelvis', 0.15 * s * W, P(self.hips) + Vector((0, 0.005 * s, -0.035 * s)), pants, (1.0, 0.68, 0.72)); parent_keep(pel, self.hips)
        if kind not in ('coat', 'labcoat'):
            beltm = mat_pbr(name + '_belt', tuple(design.get('belt', (0.08, 0.05, 0.03))), 0.4, bump=0.1, bump_scale=60)
            bz = 0.935 * s
            belt = cylinder(f'{name}_belt', tor_r(bz) + 0.006 * s, tor_r(bz) + 0.006 * s, 0.035 * s, (0, 0, bz), beltm, seg=40); belt.scale.y = YS * 1.04
            parent_keep(belt, self.hips)
            buckle = box(f'{name}_buckle', (0.045 * s, 0.008 * s, 0.032 * s), (0, fy(bz, 0.008 * s), bz), mat_pbr(name + '_brassb', (0.75, 0.6, 0.3), 0.25, metal=1.0), bevel=0.003 * s)
            parent_keep(buckle, self.hips)
        # shirt details: placket, buttons on the real surface, folded collar, pocket
        if kind in ('shirt', 'labcoat', 'coat', 'uniform'):
            btnm = mat_basic(name + '_btn', (0.85, 0.83, 0.78) if kind == 'shirt' else (0.08, 0.08, 0.08), 0.3, coat=0.5)
            for i in range(5):
                z = 1.38 * s - i * 0.095 * s
                if z < hem + 0.03 * s:
                    break
                parent_keep(sphere(f'{name}_btn{i}', 0.009 * s, (0, fy(z, 0.002 * s), z), btnm, (1, 0.45, 1), seg=12, rings=6), self.chest)
            parent_keep(box(f'{name}_placket', (0.028 * s, 0.003 * s, (1.4 * s - max(hem, 0.95 * s))), (0, fy(1.15 * s, 0.0005 * s), (1.4 * s + max(hem, 0.95 * s)) / 2), top), self.chest)
            for sx in (-1, 1):                                        # collar points
                c = box(f'{name}_collar{sx}', (0.065 * s, 0.006 * s, 0.045 * s), (sx * 0.035 * s, fy(1.42 * s, 0.004 * s), 1.425 * s), top, bevel=0.002 * s)
                c.rotation_euler = (math.radians(-25), 0, math.radians(sx * 28)); parent_keep(c, self.chest)
            band = lathe(f'{name}_collarband', [(0.064 * s * W, 1.425 * s), (0.06 * s * W, 1.47 * s)], top, seg=32, thick=0.005 * s); band.scale.y = 0.85
            parent_keep(band, self.chest)
            if kind == 'shirt':
                pk = box(f'{name}_pocket', (0.075 * s, 0.003 * s, 0.085 * s), (0.075 * s, fy(1.27 * s, 0.0015 * s) + 0.004 * s, 1.27 * s), top, bevel=0.002 * s)
                pk.rotation_euler = (0, 0, 0.12); parent_keep(pk, self.chest)
        if 'tie' in acc:
            tm = mat_pbr(name + '_tiem', tuple(acc['tie'].get('color', (0.6, 0.1, 0.1))), 0.45, bump=0.05, bump_scale=80)
            parent_keep(sphere(f'{name}_tieknot', 0.02 * s, (0, fy(1.42 * s, 0.012 * s), 1.42 * s), tm, (1, 0.6, 1.1)), self.chest)
            t = lathe(f'{name}_tie', [(0.0, -0.33 * s), (0.04 * s, -0.3 * s), (0.028 * s, 0.0), (0.0, 0.0)], tm, seg=4)
            t.scale = (1, 0.12, 1); t.location = (0, fy(1.25 * s, 0.006 * s), 1.405 * s); t.rotation_euler = (math.radians(-8), 0, math.radians(45))
            t.rotation_mode = 'YXZ'; t.rotation_euler = (math.radians(-6), math.radians(0), 0)
            parent_keep(t, self.chest)
        if 'badge' in acc:
            bd = cylinder(f'{name}_badge', 0.02 * s, 0.02 * s, 0.005 * s, (-0.08 * s, fy(1.27 * s, 0.003 * s), 1.27 * s), mat_pbr(name + '_bdg', tuple(acc['badge'].get('color', (0.85, 0.7, 0.2))), 0.25, metal=1.0), rot=(math.pi / 2, 0, 0))
            parent_keep(bd, self.chest)
        # --- arms: deltoid cap, tapered sleeves, cuffs, wrists, hands with fingers
        for sd, sx in (('L', 1), ('R', -1)):
            j = jt[sd]
            sh, el, wr = P(j['sh']), P(j['el']), P(j['wr'])
            ua_m = top if sleeve != 'none' else skin; fa_m = top if sleeve == 'long' else skin
            parent_keep(sphere(f'{name}_deltoid{sd}', 0.056 * s * W, sh + Vector((sx * 0.0 * s, 0, -0.008 * s)), ua_m, (0.95, 0.9, 1.0)), j['sh'])
            tapered_between(f'{name}_uarm{sd}', sh, el, 0.054 * s * W, 0.045 * s * W, ua_m, j['sh'])
            cuff_z = wr + Vector((0, 0, 0.035 * s))
            tapered_between(f'{name}_farm{sd}', el, cuff_z if sleeve == 'long' else wr, 0.044 * s * W, 0.035 * s * W, fa_m, j['el'])
            if sleeve == 'long':
                cf = cylinder(f'{name}_cuff{sd}', 0.039 * s * W, 0.039 * s * W, 0.04 * s, cuff_z, top, seg=24); parent_keep(cf, j['el'])
                tapered_between(f'{name}_wrist{sd}', cuff_z, wr + Vector((0, 0, -0.01 * s)), 0.027 * s, 0.026 * s, skin, j['wr'])
            # hand (rest: hanging, palm toward the body, fingers down, thumb forward)
            hz = wr.z - 0.055 * s
            palm = box(f'{name}_palm{sd}', (0.03 * s, 0.078 * s, 0.085 * s), (wr.x + sx * 0.002 * s, wr.y, hz), skin, bevel=0.013 * s); parent_keep(palm, j['wr'])
            for k in range(4):                                         # fingers: two segments with a natural curl toward the palm
                fy0 = wr.y + (-0.027 + k * 0.018) * s
                ln = (0.042, 0.048, 0.046, 0.036)[k] * s
                a0 = Vector((wr.x, fy0, hz - 0.04 * s)); a1 = a0 + Vector((-sx * 0.006 * s, 0, -ln * 0.6)); a2 = a1 + Vector((-sx * 0.012 * s, 0, -ln * 0.45))
                tapered_between(f'{name}_fing{sd}{k}a', a0, a1, 0.0095 * s, 0.0088 * s, skin, j['wr'])
                tapered_between(f'{name}_fing{sd}{k}b', a1, a2, 0.0088 * s, 0.0075 * s, skin, j['wr'])
            t0 = Vector((wr.x - sx * 0.008 * s, wr.y - 0.035 * s, wr.z - 0.03 * s)); t1 = t0 + Vector((-sx * 0.006 * s, -0.022 * s, -0.035 * s))
            tapered_between(f'{name}_thumb{sd}', t0, t1, 0.012 * s, 0.009 * s, skin, j['wr'])
        # --- legs: tapered trousers with a break at the shoe, knees, shaped shoes with sole and heel
        solem = mat_pbr(name + '_sole', (0.05, 0.04, 0.035), 0.6, bump=0.1)
        for sd, sx in (('L', 1), ('R', -1)):
            j = jt[sd]
            hp_, kn, an = P(j['hip']), P(j['kn']), P(j['an'])
            tapered_between(f'{name}_thigh{sd}', hp_ + Vector((0, 0, 0.02 * s)), kn, 0.072 * s * W, 0.056 * s * W, pants, j['hip'])
            tapered_between(f'{name}_shin{sd}', kn, an + Vector((0, 0, 0.05 * s)), 0.054 * s * W, 0.046 * s * W, pants, j['kn'])
            parent_keep(cylinder(f'{name}_hem{sd}', 0.05 * s * W, 0.054 * s * W, 0.05 * s, an + Vector((0, 0, 0.055 * s)), pants, seg=24), j['an'])
            shoe = box(f'{name}_shoe{sd}', (0.092 * s, 0.25 * s, 0.07 * s), an + Vector((0, -0.055 * s, -0.025 * s)), shoe_m, bevel=0.03 * s); parent_keep(shoe, j['an'])
            toe = sphere(f'{name}_toe{sd}', 0.047 * s, an + Vector((0, -0.16 * s, -0.04 * s)), shoe_m, (0.98, 1.1, 0.68)); parent_keep(toe, j['an'])
            sole = box(f'{name}_sole{sd}', (0.098 * s, 0.27 * s, 0.014 * s), an + Vector((0, -0.06 * s, -0.063 * s)), solem, bevel=0.006 * s); parent_keep(sole, j['an'])
            heel = box(f'{name}_heel{sd}', (0.08 * s, 0.07 * s, 0.022 * s), an + Vector((0, 0.035 * s, -0.06 * s)), solem, bevel=0.004 * s); parent_keep(heel, j['an'])
        # --- neck + head: skull, jaw, cheeks, nose, ears, eyes with lids and catch-lights, brows, lips
        hp = P(self.head)
        tapered_between(f'{name}_neck', hp + Vector((0, 0.008 * s, -0.12 * s)), hp + Vector((0, 0.004 * s, 0.02 * s)), 0.05 * s, 0.047 * s, skin, self.head)
        R = 0.13 * s * HS
        self.R = R
        hc = hp + Vector((0, 0, R * 0.95))
        # one smooth sculpted head mesh (no separate balls for cheeks/chin/jaw/nostrils: those read as bumps/pimples)
        hd = _head_mesh(f'{name}_skull', R, skin); hd.location = hc; parent_keep(hd, self.head)
        for sx in (-1, 1):
            ear = sphere(f'{name}_ear{sx}', R * 0.22, hc + Vector((sx * R * 0.86, R * 0.06, -R * 0.08)), skin, (0.32, 0.7, 1.0))
            ear.rotation_euler = (0, 0, sx * -0.3); parent_keep(ear, self.head)
        nose = _nose_mesh(f'{name}_nose', R, skin); nose.location = hc + Vector((0, -R * 0.93, -R * 0.12)); parent_keep(nose, self.head)
        pupil = mat_basic(name + '_pupil', (0.01, 0.01, 0.01), 0.05, coat=1.0)
        lid = mat_basic(name + '_lid', tuple(c * 0.92 for c in design.get('skin', SKIN)), 0.5, sss=0.1)
        self.eyes = []
        for sx in (-1, 1):
            ec = hc + Vector((sx * R * 0.33, -R * 0.78, R * 0.05))
            eg = empty(f'{name}_eye{sx}', ec, self.head); eg.location = (self.head.matrix_world.inverted() @ ec)
            er = R * 0.2
            parent_keep(sphere(f'{name}_eyew{sx}', er, ec, white, (1, 0.85, 1), seg=24, rings=12), eg)
            parent_keep(sphere(f'{name}_iris{sx}', er * 0.6, ec + Vector((0, -er * 0.7, 0)), iris, (1, 0.35, 1), seg=24, rings=12), eg)     # sits ON the eyeball (no z-fight ring)
            parent_keep(sphere(f'{name}_pupil{sx}', er * 0.28, ec + Vector((0, -er * 0.86, 0)), pupil, (1, 0.25, 1), seg=16, rings=8), eg)
            ul = sphere(f'{name}_lid{sx}', er * 1.08, ec, lid, (1.03, 0.9, 1.0), seg=24, rings=12)     # upper lid: skin shell over the top third
            bm = bmesh.new(); bm.from_mesh(ul.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < er * 0.35], context='VERTS'); bm.to_mesh(ul.data); bm.free()
            ul.modifiers.new('t', 'SOLIDIFY').thickness = 0.002 * s
            parent_keep(ul, eg)
            self.eyes.append(eg)
            b0 = ec + Vector((sx * R * 0.02 - sx * R * 0.14, -R * 0.12, R * 0.27)); b1 = ec + Vector((sx * R * 0.1, -R * 0.13, R * 0.31)); b2 = ec + Vector((sx * R * 0.24, -R * 0.06, R * 0.24))
            tapered_between(f'{name}_brow{sx}a', b0, b1, R * 0.04, R * 0.035, hair, self.head)
            tapered_between(f'{name}_brow{sx}b', b1, b2, R * 0.035, R * 0.022, hair, self.head)
        mc = hc + Vector((0, -R * 0.86, -R * 0.5))
        self.mouth = empty(f'{name}_mouthE', mc, self.head); self.mouth.location = self.head.matrix_world.inverted() @ mc
        parent_keep(sphere(f'{name}_mouth', R * 0.2, mc + Vector((0, R * 0.02, 0)), mouthm, (1.0, 0.4, 0.16)), self.mouth)
        lipm = mat_basic(name + '_lips', tuple(c * f for c, f in zip(design.get('skin', SKIN), (0.85, 0.62, 0.62))), 0.35, sss=0.2)
        tapered_between(f'{name}_lipU', mc + Vector((-R * 0.17, -R * 0.0, R * 0.03)), mc + Vector((R * 0.17, -R * 0.0, R * 0.03)), R * 0.024, R * 0.024, lipm, self.mouth)
        tapered_between(f'{name}_lipL', mc + Vector((-R * 0.14, -R * 0.0, -R * 0.035)), mc + Vector((R * 0.14, -R * 0.0, -R * 0.035)), R * 0.03, R * 0.03, lipm, self.mouth)
        # --- hair / headwear
        hstyle = design.get('hair', {}).get('style', 'short')
        if hstyle != 'bald':
            cap = sphere(f'{name}_hair', R * 1.07, hc + Vector((0, R * 0.04, R * 0.07)), hair, (0.93, 1.0, 1.06), seg=48, rings=24)
            bm = bmesh.new(); bm.from_mesh(cap.data)
            cut = -0.4 if hstyle in ('long', 'bun') else -0.15
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.z < R * 1.07 * cut and v.co.y < R * 0.35) or v.co.z < -R * 0.62], context='VERTS')
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -R * 0.5 and v.co.z < R * 0.5], context='VERTS')     # hairline
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if abs(v.co.x) > R * 0.8 and v.co.z < R * 0.25 and v.co.y < R * 0.25], context='VERTS')  # clear the ears
            bm.to_mesh(cap.data); bm.free()
            tx = bpy.data.textures.new(name + '_hairnoise', 'CLOUDS'); tx.noise_scale = 0.03
            dsp = cap.modifiers.new('volume', 'DISPLACE'); dsp.texture = tx; dsp.strength = 0.012 * s; dsp.mid_level = 0.3
            cap.modifiers.new('thick', 'SOLIDIFY').thickness = 0.014 * s
            cap.modifiers.new('smooth', 'SUBSURF').levels = 1
            parent_keep(cap, self.head)
            if hstyle == 'bun':
                parent_keep(sphere(f'{name}_bun', R * 0.36, hc + Vector((0, R * 0.72, R * 0.48)), hair), self.head)
            if hstyle == 'long':
                parent_keep(sphere(f'{name}_hairback', R * 0.95, hc + Vector((0, R * 0.5, -R * 0.75)), hair, (1.0, 0.5, 1.25)), self.head)
            if hstyle == 'curly':
                for i in range(16):
                    a = i / 16 * math.tau
                    parent_keep(sphere(f'{name}_curl{i}', R * 0.3, hc + Vector((math.cos(a) * R * 0.8, math.sin(a) * R * 0.72 + R * 0.12, R * 0.58 + 0.02 * s * (i % 2))), hair), self.head)
        hw = design.get('headwear', {}).get('type', 'none')
        if hw != 'none':
            hwc = mat_pbr(name + '_hw', tuple(design['headwear'].get('color', (0.85, 0.65, 0.1))), 0.3 if hw in ('hardhat', 'helmet') else 0.7, bump=0.05)
            dome = sphere(f'{name}_hwdome', R * 1.14, hc + Vector((0, R * 0.03, R * 0.22)), hwc, (0.96, 1.05, 0.88))
            bm = bmesh.new(); bm.from_mesh(dome.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context='VERTS'); bm.to_mesh(dome.data); bm.free()
            dome.modifiers.new('t', 'SOLIDIFY').thickness = 0.006 * s
            parent_keep(dome, self.head)
            if hw in ('hardhat', 'helmet', 'fedora'):
                parent_keep(cylinder(f'{name}_brim', R * 1.42, R * 1.42, 0.012 * s, hc + Vector((0, -R * 0.05, R * 0.22)), hwc, seg=48), self.head)
            if hw == 'cap':
                parent_keep(cylinder(f'{name}_visor', R * 0.7, R * 0.7, 0.01 * s, hc + Vector((0, -R * 0.95, R * 0.28)), hwc, seg=24), self.head)
        if 'glasses' in acc:
            gm = mat_pbr(name + '_glasses', (0.05, 0.05, 0.05), 0.25, metal=0.5)
            for sx in (-1, 1):
                ec = hc + Vector((sx * R * 0.34, -R * 1.02, R * 0.06))
                bpy.ops.mesh.primitive_torus_add(major_radius=R * 0.21, minor_radius=R * 0.022, location=ec, rotation=(math.pi / 2, 0, 0))
                t = bpy.context.active_object; t.name = f'{name}_glass{sx}'; t.data.materials.append(gm); parent_keep(t, self.head)
                tapered_between(f'{name}_temple{sx}', ec + Vector((sx * R * 0.21, 0, 0)), hc + Vector((sx * R * 0.9, -R * 0.1, R * 0.02)), R * 0.018, R * 0.018, gm, self.head)
            tapered_between(f'{name}_bridge', hc + Vector((-R * 0.13, -R * 1.04, R * 0.08)), hc + Vector((R * 0.13, -R * 1.04, R * 0.08)), R * 0.02, R * 0.02, gm, self.head)
        # --- place in the world
        self.root.location = loc
        self.root.rotation_euler = (0, 0, yaw)
        self.rest = {o.name: (o.location.copy(), o.rotation_euler.copy()) for o in self.joints()}
        self.held = []

    def joints(self):
        out = [self.hips, self.chest, self.head]
        for sd in 'LR':
            out += list(self.j[sd].values())
        return out

    # -------- keyframing helpers (all angles in degrees, positive X = lean back / swing backward; see module doc)
    def key(self, obj, frame, rot=None, loc=None, interp=None):
        if rot is not None:
            obj.rotation_euler = Euler([math.radians(a) for a in rot])
            obj.keyframe_insert('rotation_euler', frame=frame)
        if loc is not None:
            obj.location = loc
            obj.keyframe_insert('location', frame=frame)
        if interp and obj.animation_data and obj.animation_data.action:
            _set_interp(obj, frame, interp)

    def pose(self, t, p):
        """Key a full-body pose at time t. p: dict of joint -> (x,y,z) degrees. Signs: hips/chest/head +X = lean/nod FORWARD;
        shoulders/hips(leg) -X = swing forward; elbows -X = bend; knees +X = bend. Joints: hips chest head shL elL wrL shR elR wrR hipL knL anL hipR knR anR.
        Missing joints are keyed at rest (relaxed arms: slight bend)."""
        fr = f_of(t)
        base = dict(shL=(0, -6, 0), shR=(0, 6, 0), elL=(-8, 0, 0), elR=(-8, 0, 0))
        base.update(p)
        for k in ['hips', 'chest', 'head']:
            self.key(getattr(self, k), fr, rot=base.get(k, (0, 0, 0)))
        for sd in 'LR':
            for jn in ('sh', 'el', 'wr', 'hip', 'kn', 'an'):
                self.key(self.j[sd][jn], fr, rot=base.get(jn + sd, (0, 0, 0)))

    POSES = {
        'idle': {},
        'point_fwd_R': dict(shR=(-80, 8, 0), elR=(-10, 0, 0), chest=(0, 0, 5), head=(0, 0, 0)),
        'wave_R': dict(shR=(-20, 150, 0), elR=(0, -30, 0)),
        'think': dict(shR=(-55, 10, -20), elR=(-120, 0, 0), shL=(-30, -8, 20), elL=(-90, 0, 0), head=(8, 8, 0)),
        'shrug': dict(shL=(-10, -35, 0), shR=(-10, 35, 0), elL=(-80, 0, 0), elR=(-80, 0, 0), head=(0, 8, 0), chest=(-3, 0, 0)),
        'surprised': dict(shL=(-30, -40, 0), shR=(-30, 40, 0), elL=(-70, 0, 0), elR=(-70, 0, 0), chest=(-5, 0, 0), head=(-6, 0, 0)),
        'arms_crossed': dict(shL=(-45, 12, 0), shR=(-45, -12, 0), elL=(-95, 0, -60), elR=(-95, 0, 60)),
        'reach_fwd': dict(shL=(-70, -5, 0), shR=(-70, 5, 0), elL=(-15, 0, 0), elR=(-15, 0, 0), chest=(12, 0, 0), hips=(5, 0, 0)),
        'sit': dict(hipL=(-90, 0, 0), hipR=(-90, 0, 0), knL=(90, 0, 0), knR=(90, 0, 0), elL=(-60, 0, 0), elR=(-60, 0, 0)),
        'present_R': dict(shR=(-50, 40, 0), elR=(-55, 0, 0), chest=(0, 0, 8)),     # forearm up: the hand stays above desk height
        'look_down': dict(head=(25, 0, 0), chest=(8, 0, 0)),
    }

    def act(self, t, name, extra=None, hold=None):
        p = dict(self.POSES[name])
        if extra:
            p.update(extra)
        self.pose(t, p)
        if hold:
            self.pose(t + hold, p)

    def walk(self, path, t0, speed=1.25, step=0.62):
        """Walk along path [(x,y), ...] starting at t0. Keys root location/heading + leg/arm cycle. Returns arrival time.
        Pose keys before t0 and after arrival are left to act()/pose()."""
        pts = [Vector((x, y, 0)) for x, y in path]
        segs = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
        total = sum((b - a).length for a, b in segs)
        T = total / speed
        nsteps = max(2, int(round(total / step)))
        half = T / nsteps
        def at(dist):
            for a, b in segs:
                L = (b - a).length
                if dist <= L + 1e-9:
                    return a + (b - a) * (dist / max(L, 1e-9)), b - a
                dist -= L
            a, b = segs[-1]
            return b, b - a
        prev_yaw = None
        for i in range(nsteps * 2 + 1):           # quarter-steps
            t = t0 + i * half / 2
            p, d = at(min(total, speed * (t - t0)))
            yaw = math.atan2(d.x, -d.y)
            if prev_yaw is not None:
                while yaw - prev_yaw > math.pi: yaw -= math.tau
                while yaw - prev_yaw < -math.pi: yaw += math.tau
            prev_yaw = yaw
            fr = f_of(t)
            self.root.location = p
            self.root.keyframe_insert('location', frame=fr)
            self.root.rotation_euler = (0, 0, yaw)
            self.root.keyframe_insert('rotation_euler', frame=fr)
            ph = i % 4                            # 0 contact L fwd, 1 passing, 2 contact R fwd, 3 passing
            sw = 24
            if i == 0 or i == nsteps * 2:
                self.pose(t, {})
                continue
            if ph == 0:
                p_ = dict(hipL=(-sw, 0, 0), knL=(5, 0, 0), hipR=(sw * 0.8, 0, 0), knR=(15, 0, 0), anR=(-10, 0, 0), shL=(18, -4, 0), shR=(-18, 4, 0), elR=(-25, 0, 0), elL=(-12, 0, 0))
            elif ph == 2:
                p_ = dict(hipR=(-sw, 0, 0), knR=(5, 0, 0), hipL=(sw * 0.8, 0, 0), knL=(15, 0, 0), anL=(-10, 0, 0), shR=(18, 4, 0), shL=(-18, -4, 0), elL=(-25, 0, 0), elR=(-12, 0, 0))
            else:
                lift = 'L' if ph == 3 else 'R'
                p_ = {f'hip{lift}': (-15, 0, 0), f'kn{lift}': (45, 0, 0), f'an{lift}': (-15, 0, 0), 'shL': (0, -4, 0), 'shR': (0, 4, 0), 'elL': (-15, 0, 0), 'elR': (-15, 0, 0)}
            p_['chest'] = (4, 0, (4 if ph == 0 else -4 if ph == 2 else 0))       # slight forward lean while walking
            self.pose(t, p_)
            # pelvis bob
            self.hips.location = self.rest[self.hips.name][0] + Vector((0, 0, (-0.025 if ph in (0, 2) else 0.012) * self.s))
            self.hips.keyframe_insert('location', frame=fr)
        self.hips.location = self.rest[self.hips.name][0]
        self.hips.keyframe_insert('location', frame=f_of(t0 + T + 0.2))
        return t0 + T

    def place(self, t, pos, yaw_deg):
        self.root.location = (pos[0], pos[1], 0)
        self.root.rotation_euler = (0, 0, math.radians(yaw_deg))
        self.root.keyframe_insert('location', frame=f_of(t))
        self.root.keyframe_insert('rotation_euler', frame=f_of(t))

    def turn(self, t0, t1, yaw_deg):
        cur = self.root.rotation_euler.z
        self.root.keyframe_insert('rotation_euler', frame=f_of(t0))
        y = math.radians(yaw_deg)
        while y - cur > math.pi: y -= math.tau
        while y - cur < -math.pi: y += math.tau
        self.root.rotation_euler = (0, 0, y)
        self.root.keyframe_insert('rotation_euler', frame=f_of(t1))

    def blink(self, times):
        for t in times:
            for e in self.eyes:
                for dt, sz in ((0, 1.0), (0.05, 0.1), (0.1, 0.1), (0.17, 1.0)):
                    e.scale = (1, 1, sz)
                    e.keyframe_insert('scale', frame=f_of(t + dt))

    def auto_blink(self, t0, t1, every=3.3):
        t, ts = t0 + 0.8, []
        while t < t1:
            ts.append(t); t += every * (0.8 + 0.4 * ((len(ts) * 7919) % 10) / 10)
        self.blink(ts)

    def talk(self, levels, t0=0.0, t1=1e9):
        """Lip flap from per-frame voice levels (0..1, frame index 0 = t 0). Keys every 2nd frame between t0 and t1."""
        f0, f1 = f_of(t0), min(f_of(t1), len(levels))
        for f in range(f0, f1 + 1, 2):
            v = levels[f - 1] if f - 1 < len(levels) else 0
            self.mouth.scale = (1.0 - 0.15 * v, 1, 0.35 + 2.4 * v)
            self.mouth.keyframe_insert('scale', frame=f)
        self.mouth.scale = (1, 1, 1)
        self.mouth.keyframe_insert('scale', frame=f1 + 2)

    def look(self, t, yaw=0, pitch=0, hold=None):
        cur = self.head.rotation_euler.copy()
        self.key(self.head, f_of(t), rot=(pitch, 0, yaw))
        if hold:
            self.key(self.head, f_of(t + hold), rot=(pitch, 0, yaw))

    def hold_prop(self, obj, side='R', offset=(0, -0.03, -0.09)):
        """Parent a prop to a hand (wrist empty); offset in metres in the rest frame."""
        wr = self.j[side]['wr']
        bpy.context.view_layer.update()
        obj.parent = wr
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.location = Vector(offset) * self.s
        return obj


def _set_interp(obj, frame, interp):
    for fc in all_fcurves(obj):
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) == frame:
                kp.interpolation = interp


def all_fcurves(obj):
    """fcurves of an object's action (Blender 4.4+ layered actions and older)."""
    ad = obj.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, 'fcurves') and len(act.fcurves):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, 'layers', []):
        for strip in layer.strips:
            for cb in getattr(strip, 'channelbags', []):
                out += list(cb.fcurves)
    return out


def set_interpolation(obj, interp='CONSTANT', frames=None):
    for fc in all_fcurves(obj):
        for kp in fc.keyframe_points:
            if frames is None or int(round(kp.co.x)) in frames:
                kp.interpolation = interp


# ============================================================ camera with shots (one camera object, hard cuts)
class Camera:
    def __init__(self, lens=35):
        cd = bpy.data.cameras.new('Cam')
        cd.lens = lens
        cd.sensor_width = 36
        cd.sensor_fit = 'AUTO'                 # 36 mm spans the LONGER image side (the height in 9:16)
        cd.clip_start, cd.clip_end = 0.03, 3000
        self.obj = bpy.data.objects.new('Cam', cd)
        bpy.context.scene.collection.objects.link(self.obj)
        bpy.context.scene.camera = self.obj
        self.target = empty('CamTarget', (0, 0, 1))
        c = self.obj.constraints.new('TRACK_TO'); c.target = self.target; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
        self.cuts = []
        self.shots = []

    def shot(self, t0, t1, keys, lens=35, dof=None):
        """keys: [(t, (cam x,y,z), (target x,y,z)), ...] inside [t0, t1]; the first key is placed at t0 and the last at t1.
        Hard cut at t0 (constant step). dof: focus distance object/None, f-stop default 2.8 when given."""
        keys = sorted(keys)
        f0 = f_of(t0)
        cd = self.obj.data
        for i, (t, pos, tgt) in enumerate(keys):
            fr = f0 if i == 0 else min(f_of(t), f_of(t1) - 1)      # the next shot owns the cut frame
            self.obj.location = pos; self.obj.keyframe_insert('location', frame=fr)
            self.target.location = tgt; self.target.keyframe_insert('location', frame=fr)
        if len(keys) == 1:
            self.obj.keyframe_insert('location', frame=f_of(t1) - 1); self.target.keyframe_insert('location', frame=f_of(t1) - 1)
        cd.lens = lens; cd.keyframe_insert('lens', frame=f0)
        if dof:
            cd.dof.use_dof = True
            cd.dof.focus_object = dof.get('object')
            cd.dof.aperture_fstop = dof.get('fstop', 2.8)
        self.cuts.append(f0)
        self.shots.append((t0, t1, lens))

    def finalize(self):
        """Ease inside shots, step at cuts (the frame before a cut holds, the cut frame jumps)."""
        for o in (self.obj, self.target, self.obj.data):
            for fc in all_fcurves(o):
                for kp in fc.keyframe_points:
                    kp.interpolation = 'BEZIER'
                    kp.easing = 'AUTO'
                    if (int(round(kp.co.x)) + 1) in self.cuts and int(round(kp.co.x)) + 1 != 1:
                        kp.interpolation = 'CONSTANT'
        for fc in all_fcurves(self.obj.data):
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'


# ============================================================ captions (burnt in: camera-parented text, word-timed highlight)
def captions(cam, phrases, y=0.78, size=0.027, color=(1, 1, 1), accent=(1.0, 0.79, 0.29), font=None, wrap=0.84, dist=0.12):
    """phrases: [{'t0','t1','words':[{'w','t0','t1'}...], 'y': optional 0..1 from top}] -> text objects parented to the camera.
    One text object per spoken word state (current word coloured in accent), with a dark outline copy behind. Never lit, never casts shadow."""
    sc = bpy.context.scene
    W, H = sc.render.resolution_x, sc.render.resolution_y
    lens = cam.obj.data.lens
    if H >= W:                                               # sensor fit AUTO: 36 mm covers the longer side
        vis_h = dist * 36 / lens; vis_w = vis_h * W / H
    else:
        vis_w = dist * 36 / lens; vis_h = vis_w * H / W
    m_txt = mat_emit('cap_txt', color, 4.0)
    m_acc = mat_emit('cap_acc', accent, 4.0)
    m_out = mat_emit('cap_out', (0.0, 0.0, 0.0), 1.0)
    fnt = bpy.data.fonts.load(font) if font and os.path.exists(font) else None
    root = empty('CaptionRoot', (0, 0, 0))
    root.parent = cam.obj
    for (t0, t1, ln) in cam.shots:                       # keep caption size constant when the lens changes per shot
        root.scale = (lens / ln, lens / ln, 1.0)      # xy only: uniform scale about the eye would not change the on-screen size
        root.keyframe_insert('scale', frame=f_of(t0))
    set_interpolation(root, 'CONSTANT')
    n = 0
    for ph in phrases:
        text = ' '.join(w['w'] for w in ph['words'])
        yy = ph.get('y', y)
        for wi, w in enumerate(ph['words']):
            a = ph['t0'] if wi == 0 else w['t0']
            b = ph['words'][wi + 1]['t0'] if wi + 1 < len(ph['words']) else ph['t1']
            start = len(' '.join(x['w'] for x in ph['words'][:wi])) + (1 if wi else 0)
            for layer, mats in (('t', (m_txt, m_acc)), ('o', (m_out, m_out))):
                cu = bpy.data.curves.new(f'cap{n}{layer}', 'FONT')
                cu.body = text
                if fnt:
                    cu.font = fnt
                cu.align_x, cu.align_y = 'CENTER', 'CENTER'
                cu.size = size * vis_h * 1.9                 # Blender font size is the em box; ~1.9 gives a cap+x height of about `size` of the frame
                cu.space_line = 0.88
                if wrap:                                     # wrap long phrases onto 2 lines inside the safe width of a vertical frame
                    cu.text_boxes[0].width = wrap * vis_w
                    cu.text_boxes[0].x = -wrap * vis_w / 2
                cu.extrude = 0.0
                if layer == 'o':
                    cu.offset = size * vis_h * 0.13         # outline thickness
                cu.materials.append(mats[0]); cu.materials.append(mats[1])
                for k in range(start, start + len(w['w'])):
                    cu.body_format[k].material_index = 1
                o = bpy.data.objects.new(f'cap{n}{layer}', cu)
                sc.collection.objects.link(o)
                o.parent = root
                k = 1.02 if layer == 'o' else 1.0                # outline sits 2 % deeper; scale it by the same 2 % so it projects exactly under the fill
                o.location = (0, (0.5 - yy) * vis_h * k, -dist * k)
                o.scale = (k, k, k)
                for attr in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter'):
                    if hasattr(o, attr):
                        setattr(o, attr, False)
                fa, fb = f_of(a), f_of(b) - 1
                o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
                if fa > 1:
                    o.keyframe_insert('hide_render', frame=fa - 1)
                o.hide_render = False; o.keyframe_insert('hide_render', frame=fa)
                o.keyframe_insert('hide_render', frame=max(fa, fb))
                o.hide_render = True; o.keyframe_insert('hide_render', frame=max(fa, fb) + 1)
                _step_visibility(o)
            n += 1
    log(f'captions: {n} word states')
    return root


def load_json(rel, default=None):
    p = os.path.join(HERE, rel)
    return json.load(open(p)) if os.path.exists(p) else default


def wav_duration(path):
    with wave.open(path) as w:
        return w.getnframes() / w.getframerate()


# ============================================================ extra helpers (added for vertical Shorts productions)
def _step_visibility(o):
    """CONSTANT interpolation on the hide_render curve only (location/rotation/scale keys keep their easing)."""
    for fc in all_fcurves(o):
        if fc.data_path == 'hide_render':
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'


def hide_between(objs, t0, t1, total=None):
    """Objects render only inside [t0, t1) (seconds); constant steps."""
    show_ranges(objs, [(t0, t1)])


def show_ranges(objs, ranges):
    """Objects render only inside the listed (t0, t1) ranges."""
    for o in objs:
        o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
        for t0, t1 in ranges:
            fa, fb = f_of(t0), f_of(t1)
            if fa > 1:
                o.hide_render = True; o.keyframe_insert('hide_render', frame=fa - 1)
            o.hide_render = False; o.keyframe_insert('hide_render', frame=fa); o.keyframe_insert('hide_render', frame=max(fa, fb - 1))
            o.hide_render = True; o.keyframe_insert('hide_render', frame=max(fa, fb - 1) + 1)
        _step_visibility(o)


def join(objs, name):
    """Join mesh objects into one (keeps materials). Returns the joined object."""
    bpy.context.view_layer.update()
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    return o


def instance(src, loc, rot=(0, 0, 0), scale=1.0, name=None):
    """Linked duplicate (shares mesh data, so Cycles instances it)."""
    o = src.copy()
    o.name = name or src.name + '_i'
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    o.scale = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
    o.hide_render = o.hide_viewport = False                  # prototypes are hidden with keep_out(); instances must not inherit that
    return o


def keep_out(src):
    """Hide a prototype used only for instancing."""
    src.hide_render = True
    src.hide_viewport = True
    src.location = (0, 0, -500)


def key_value(owner, path, keys, interp='LINEAR'):
    """keys: [(t, value), ...] on any animatable property (e.g. a light's energy, a socket's default_value)."""
    for t, v in keys:
        setattr(owner, path, v)
        owner.keyframe_insert(path, frame=f_of(t))
    fcs = []
    idd = owner.id_data
    ad = idd.animation_data
    if ad and ad.action:
        for fc in all_fcurves(idd):
            fcs.append(fc)
    for fc in fcs:
        for kp in fc.keyframe_points:
            if interp:
                kp.interpolation = interp


def mat_volume(name, color=(0.5, 0.5, 0.5), density=1.0, noise_scale=2.0, contrast=2.0, emit=None, emit_strength=0.0, aniso=0.2, coords='Object'):
    """Principled Volume whose density is broken up by noise (smoke, dust, clouds). Returns (material, density-multiplier node input)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N):
        N.remove(n)
    out = N.new('ShaderNodeOutputMaterial')
    pv = N.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (*color, 1)
    pv.inputs['Anisotropy'].default_value = aniso
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = noise_scale; nz.inputs['Detail'].default_value = 6; nz.inputs['Roughness'].default_value = 0.6
    L.new(tc.outputs[coords], nz.inputs['Vector'])
    # spherical falloff from the object centre so mesh edges never show
    gr = N.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
    L.new(tc.outputs['Object'], gr.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 0.55
    L.new(gr.outputs['Fac'], mr.inputs['Value'])
    sub = N.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = 0.42
    L.new(nz.outputs['Fac'], sub.inputs[0])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = contrast
    L.new(sub.outputs[0], mul.inputs[0])
    add = N.new('ShaderNodeMath'); add.operation = 'ADD'; add.use_clamp = True
    L.new(mul.outputs[0], add.inputs[0]); L.new(mr.outputs['Result'], add.inputs[1]); add.inputs[1].default_value = 0
    shape = N.new('ShaderNodeMath'); shape.operation = 'MULTIPLY'; shape.use_clamp = True
    L.new(mr.outputs['Result'], shape.inputs[0]); L.new(add.outputs[0], shape.inputs[1])
    dens = N.new('ShaderNodeMath'); dens.operation = 'MULTIPLY'; dens.inputs[1].default_value = density
    L.new(shape.outputs[0], dens.inputs[0])
    L.new(dens.outputs[0], pv.inputs['Density'])
    if emit:
        pv.inputs['Emission Color'].default_value = (*emit, 1)
        pv.inputs['Emission Strength'].default_value = emit_strength
    L.new(pv.outputs[0], out.inputs['Volume'])
    m.diffuse_color = (*color, 1)
    return m, dens.inputs[1]


def world_gradient(horizon=(0.75, 0.82, 0.9), zenith=(0.25, 0.45, 0.8), ground=(0.3, 0.28, 0.25), strength=1.0):
    """Sky from the view direction (version-safe, no Sky Texture). Returns dict of keyable RGB/strength sockets."""
    w = bpy.data.worlds.new('World'); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes; L = nt.links
    for n in list(N):
        N.remove(n)
    out = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground')
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Generated'], sep.inputs[0])
    rgb = {}
    for k, c in (('horizon', horizon), ('zenith', zenith), ('ground', ground)):
        n = N.new('ShaderNodeRGB'); n.outputs[0].default_value = (*c, 1); rgb[k] = n.outputs[0]
    up = N.new('ShaderNodeMapRange'); up.inputs['From Min'].default_value = 0.0; up.inputs['From Max'].default_value = 0.55
    L.new(sep.outputs['Z'], up.inputs['Value'])
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 0.7; L.new(up.outputs['Result'], pw.inputs[0])
    m1 = N.new('ShaderNodeMix'); m1.data_type = 'RGBA'
    L.new(pw.outputs[0], m1.inputs['Factor']); L.new(rgb['horizon'], m1.inputs[6]); L.new(rgb['zenith'], m1.inputs[7])
    dn = N.new('ShaderNodeMapRange'); dn.inputs['From Min'].default_value = 0.0; dn.inputs['From Max'].default_value = -0.08
    L.new(sep.outputs['Z'], dn.inputs['Value'])
    m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'
    L.new(dn.outputs['Result'], m2.inputs['Factor']); L.new(m1.outputs[2], m2.inputs[6]); L.new(rgb['ground'], m2.inputs[7])
    L.new(m2.outputs[2], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    L.new(bg.outputs[0], out.inputs['Surface'])
    rgb['strength'] = bg.inputs['Strength']
    return rgb


def key_socket(sock, keys, interp='CONSTANT'):
    """keys: [(t, value)] on a node socket default_value (world / material colours, strengths)."""
    for t, v in keys:
        sock.default_value = v
        sock.keyframe_insert('default_value', frame=f_of(t))
    idd = sock.id_data
    for fc in all_fcurves(idd):
        if sock.path_from_id() in fc.data_path:
            for kp in fc.keyframe_points:
                kp.interpolation = interp


def flash_card(cam, dist=0.15):
    """Full-frame white card parented to the camera (in front of the scene, behind the captions) for white-outs / fades.
    Returns the mix-factor socket: 0 = invisible, 1 = solid white."""
    vis = dist * 36 / cam.obj.data.lens * 3
    m = bpy.data.materials.new('flash_card'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N):
        N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); tr = N.new('ShaderNodeBsdfTransparent'); em = N.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (1.0, 0.98, 0.95, 1); em.inputs['Strength'].default_value = 2.6
    mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.0
    L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs['Surface'])
    o = box('flash_card', (vis, vis, 0.0005), (0, 0, -dist), m)
    o.parent = cam.obj
    for attr in ('visible_shadow', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter'):
        if hasattr(o, attr):
            setattr(o, attr, False)
    return mx.inputs[0]


def char_objects(ch):
    """Every renderable object of a Character (for hide/show)."""
    return [o for o in bpy.data.objects if o.name.startswith(ch.name + '_') and o.type != 'EMPTY']


def overlap_report(char_objs, scene_objs, frames):
    """Pre-render gate: which character parts intersect which props at the given frames (BVH overlap of world-space meshes).
    Returns [(frame, char_part, prop)]. Typical use: every seated/contact keyframe vs the furniture and floor of that set.
    A pelvis or foot touching its seat/floor is expected; torso, thighs, shins or arms inside furniture are defects."""
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; hits = []
    def bvh(o, dg):
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        vs = [o.matrix_world @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
        ev.to_mesh_clear()
        return BVHTree.FromPolygons(vs, ps) if ps else None
    for f in frames:
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        cs = [(o, bvh(o, dg)) for o in char_objs if o.type == 'MESH' and not o.hide_render]
        ps = [(o, bvh(o, dg)) for o in scene_objs if o.type == 'MESH' and not o.hide_render]
        for co, cb in cs:
            for po, pb in ps:
                if cb and pb and cb.overlap(pb):
                    hits.append((f, co.name, po.name))
    return hits



# ============================================================ realism standard (2026-11-28): physically lit, deep, reflective
def physical_sky(sun_elev=35.0, sun_rot=60.0, strength=0.12, altitude=0.0, air=1.0, aerosol=1.0, ozone=1.0, sun_angle=0.53, sun_strength=None):
    """Physically based daylight: Multiple-Scattering sky (disc off) + a SUN lamp exactly on the sky's sun direction, real angular size
    (0.53 deg = crisp shadows). Elevation/rotation in degrees (rotation 0 = sun in +Y, 90 = +X). Low sun = long warm shadows. Returns (world sky node, sun object) for keying."""
    w = bpy.data.worlds.new('PhysicalSky'); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; N = nt.nodes; L = nt.links
    for n in list(N):
        N.remove(n)
    out = N.new('ShaderNodeOutputWorld'); bg = N.new('ShaderNodeBackground'); sky = N.new('ShaderNodeTexSky')
    for t in ('MULTIPLE_SCATTERING', 'NISHITA', 'HOSEK_WILKIE'):
        try:
            sky.sky_type = t; break
        except TypeError:
            continue
    sky.sun_disc = False
    sky.sun_elevation = math.radians(sun_elev); sky.sun_rotation = math.radians(sun_rot)
    for k, v in (('altitude', altitude), ('air_density', air), ('aerosol_density', aerosol), ('dust_density', aerosol), ('ozone_density', ozone)):
        if hasattr(sky, k):
            setattr(sky, k, v)
    L.new(sky.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    L.new(bg.outputs[0], out.inputs['Surface'])
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); bpy.context.scene.collection.objects.link(sun)
    sun.data.angle = math.radians(sun_angle)
    # sun lamp exactly on the sky's sun: lamp +Z points at the sun, light travels along -Z
    e, rr = math.radians(sun_elev), math.radians(sun_rot)
    to_sun = Vector((math.sin(rr) * math.cos(e), math.cos(rr) * math.cos(e), math.sin(e)))   # measured: rotation 0 = sun toward +Y, 90 = +X
    sun.rotation_euler = to_sun.to_track_quat('Z', 'Y').to_euler()
    sun.data.energy = sun_strength if sun_strength is not None else 9.0   # direct sun clearly dominates the sky fill: real contrast, readable shadows
    warm = max(0.0, 1 - sun_elev / 25.0)                      # low sun -> warmer light
    sun.data.color = (1.0, 0.95 - 0.25 * warm, 0.88 - 0.45 * warm)
    return sky, sun


def key_exposure(t, ev):
    """Exposure in stops at time t (e.g. drop to -2 for a nuclear flash so the flash itself is the only white)."""
    sc = bpy.context.scene
    sc.view_settings.exposure = ev; sc.view_settings.keyframe_insert('exposure', frame=f_of(t))


def dof(cam_obj, focus_obj=None, fstop=2.8, distance=None):
    """Real depth of field: focus on the subject (object or distance in m). f/1.8-2.8 close-ups, f/4-8 wides."""
    d = cam_obj.data.dof; d.use_dof = True; d.aperture_fstop = fstop
    if focus_obj is not None:
        d.focus_object = focus_obj
    elif distance is not None:
        d.focus_distance = distance


def atmosphere(center, size, density=0.004, color=(0.85, 0.88, 0.95), aniso=0.6):
    """Local aerial perspective / light shafts: a box volume around the camera's view of one set only (never scene-wide, never the whole world).
    Density 0.002-0.01 per metre; anisotropy 0.5-0.7 gives god rays toward the sun. Use with physical_sky + a sun."""
    m = bpy.data.materials.new('atmos'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes
    for n in list(N):
        N.remove(n)
    out = N.new('ShaderNodeOutputMaterial'); v = N.new('ShaderNodeVolumePrincipled')
    v.inputs['Color'].default_value = (*color, 1); v.inputs['Density'].default_value = density; v.inputs['Anisotropy'].default_value = aniso
    nt.links.new(v.outputs[0], out.inputs['Volume'])
    return box('atmosphere', size, center, m)


def mat_pbr(name, color, rough=0.5, metal=0.0, bump_scale=8.0, bump=0.15, rough_var=0.25, spec=0.5):
    """Realistic surface: roughness that varies across the surface (no plastic-uniform shine), micro-bump, energy-conserving.
    Every visible material needs roughness variation + bump; floors/wet/varnish/metal/glass need real reflections."""
    m = mat_basic(name, color, rough, metal, spec=spec)
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N.get('Principled BSDF')
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = bump_scale; nz.inputs['Detail'].default_value = 8
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = max(0.02, rough - rough_var / 2); mr.inputs['To Max'].default_value = min(1.0, rough + rough_var / 2)
    L.new(nz.outputs['Fac'], mr.inputs['Value']); L.new(mr.outputs['Result'], b.inputs['Roughness'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.002
    L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


# ============================================================ DETAIL KIT (benchmark-level set dressing; see "Detail standard" in STANDALONE_BLENDER_REPOS.md)
# Reference: reference/benchmarks/blender_pure (Victorian office, pure Cycles): 257 objects, 11 image textures, glass with liquid, practical
# lamps, rain behind the glass, dust in a light beam, patterned wallpaper/rug, readable paper. Every set should reach that density.
import numpy as np

_RNG = np.random.default_rng(11)


def _vnoise(h, w, cell, rng=None, octaves=4):
    """Fractal value noise in 0..1 (numpy only: Blender's Python has no scipy/PIL)."""
    rng = rng or _RNG
    out = np.zeros((h, w), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = max(2, int(cell / 2 ** o))
        gh, gw = h // c + 2, w // c + 2
        g = rng.random((gh, gw)).astype(np.float32)
        y = np.arange(h) / c; x = np.arange(w) / c
        y0 = y.astype(int); x0 = x.astype(int); fy = (y - y0)[:, None]; fx = (x - x0)[None, :]
        fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
        a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; cc = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
        out += amp * (a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + cc * (1 - fx) * fy + d * fx * fy); tot += amp; amp *= 0.5
    return out / tot


def image_from_array(name, arr, data=False):
    """HxWx3/4 float array (0..1, row 0 = top) -> Blender image. data=True for roughness/height maps (Non-Color)."""
    arr = np.clip(np.asarray(arr, np.float32), 0, 1)
    if arr.ndim == 2:
        arr = np.repeat(arr[..., None], 3, 2)
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    rgba = np.ones((h, w, 4), np.float32); rgba[..., :arr.shape[2]] = arr
    img.pixels.foreach_set(rgba[::-1].ravel())
    if data:
        img.colorspace_settings.name = 'Non-Color'
    try:
        img.pack()
    except Exception:
        pass
    return img


def _c(rgb):
    return np.array(rgb, np.float32)[None, None, :]


def tex_planks(name, base=(0.42, 0.25, 0.13), n=6, size=1024, seam=0.006, rng=None):
    """Wood planks (texture spans one 'tile'; set scale in mat_tex so a plank is ~12-20 cm wide). Returns (color, height)."""
    rng = rng or np.random.default_rng(3)
    h = w = size; col = np.zeros((h, w, 3), np.float32); hgt = np.ones((h, w), np.float32)
    pw = w // n
    nz = _vnoise(h, w, 64, rng)
    for i in range(n):
        x0 = i * pw; off = rng.integers(0, h)
        k = 0.8 + 0.4 * rng.random(); hue = np.array(base) * k * np.array([1, 0.95 + 0.1 * rng.random(), 0.9 + 0.2 * rng.random()])
        xs = np.arange(pw)[None, :]; ys = (np.arange(h)[:, None] + off) % h
        grain = 0.5 + 0.5 * np.sin((xs * 0.9 + 18 * nz[:, x0:x0 + pw] + ys * 0.02) * (0.35 + 0.2 * rng.random()))
        rings = 0.85 + 0.15 * grain ** 3
        col[:, x0:x0 + pw] = hue[None, None, :] * rings[..., None] * (0.9 + 0.2 * nz[:, x0:x0 + pw, None])
        for cut in rng.integers(0, h, 2):                      # plank end joints
            col[max(0, cut - 2):cut + 2, x0:x0 + pw] *= 0.45; hgt[max(0, cut - 2):cut + 2, x0:x0 + pw] = 0.2
        s = max(1, int(seam * w)); col[:, x0:x0 + s] *= 0.4; hgt[:, x0:x0 + s] = 0.0
    return image_from_array(name, col), image_from_array(name + '_h', hgt * (0.9 + 0.1 * nz), data=True)


def tex_wallpaper(name, base=(0.12, 0.2, 0.16), ink=(0.45, 0.42, 0.24), size=1024, motifs=4):
    """Damask-style wallpaper: diamond lattice, medallions, fine stripes, slight ageing."""
    h = w = size; y, x = np.mgrid[0:h, 0:w].astype(np.float32) / size * motifs
    fx, fy = x % 1 - 0.5, y % 1 - 0.5
    lattice = np.clip(1 - np.abs(np.abs(fx) + np.abs(fy) - 0.48) * 40, 0, 1)
    r = np.sqrt(fx ** 2 + (fy * 0.75) ** 2)
    medal = np.clip(1 - np.abs(r - 0.16) * 60, 0, 1) + np.clip(1 - r * 14, 0, 1) * (0.5 + 0.5 * np.cos(np.arctan2(fy, fx) * 6) > 0.5)
    stripe = 0.5 + 0.5 * np.cos(x * math.pi * 2 * 6)
    m = np.clip(lattice * 0.8 + medal, 0, 1)
    age = _vnoise(h, w, 128)
    col = _c(base) * (0.92 + 0.08 * stripe[..., None]) * (1 - m[..., None]) + _c(ink) * m[..., None]
    col *= (0.85 + 0.25 * age[..., None])
    return image_from_array(name, col)


def tex_rug(name, field=(0.45, 0.08, 0.07), border=(0.12, 0.1, 0.2), accent=(0.75, 0.6, 0.3), size=1024):
    h = w = size; y, x = np.mgrid[0:h, 0:w].astype(np.float32) / size
    d = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    col = np.where((d < 0.1)[..., None], _c(border), _c(field))
    col = np.where(((np.abs(d - 0.1) < 0.008) | (np.abs(d - 0.035) < 0.005))[..., None], _c(accent), col)
    cx, cy = np.abs(x - 0.5), np.abs(y - 0.5)
    med = (np.abs(cx + cy - 0.22) < 0.012) | (np.abs(cx + cy - 0.12) < 0.01)
    rep = ((np.abs(((x * 8) % 1) - 0.5) + np.abs(((y * 8) % 1) - 0.5)) < 0.12) & (d > 0.13) & (cx + cy > 0.26)
    col = np.where((med | rep)[..., None], _c(accent) * 0.9, col)
    col = np.where(((cx + cy) < 0.1)[..., None], _c(border), col)
    wear = _vnoise(h, w, 90); fib = _RNG.random((h, w)).astype(np.float32)
    col *= (0.8 + 0.25 * wear[..., None]) * (0.92 + 0.08 * fib[..., None])
    return image_from_array(name, col)


def tex_paper(name, size=(768, 1024), lines=34, headline=True, tint=(0.93, 0.9, 0.8), ink=(0.12, 0.11, 0.1), cols=2, rng=None):
    """Printed / typed page: paper grain + ink lines of word-like blocks (reads as text at normal viewing distance)."""
    rng = rng or np.random.default_rng(5)
    w, h = size; col = np.ones((h, w, 3), np.float32) * _c(tint)
    col *= 0.93 + 0.07 * _vnoise(h, w, 40, rng)[..., None]
    top = 0.08
    if headline:
        y0, y1 = int(h * 0.06), int(h * 0.13); x = int(w * 0.08)
        while x < w * 0.9:
            ww = int(w * (0.05 + 0.1 * rng.random())); col[y0:y1, x:x + ww] = _c(ink); x += ww + int(w * 0.025)
        top = 0.18
    lh = (0.92 - top) / lines
    for c in range(cols):
        xa, xb = w * (0.08 + c * 0.86 / cols), w * (0.08 + (c + 1) * 0.86 / cols - 0.03)
        for i in range(lines):
            y = int(h * (top + i * lh)); th = max(2, int(h * lh * 0.42)); x = xa
            end = xb if rng.random() > 0.12 else xa + (xb - xa) * rng.random()
            while x < end:
                ww = (xb - xa) * (0.04 + 0.14 * rng.random())
                col[y:y + th, int(x):int(min(x + ww, end))] = _c(ink) * (0.9 + 0.2 * rng.random()); x += ww + (xb - xa) * 0.02
    return image_from_array(name, col)


def tex_skyline(name, size=(1024, 1024), night=True, rng=None):
    """Backdrop seen through windows: graded sky + layered building silhouettes with lit windows (night) or haze (day)."""
    rng = rng or np.random.default_rng(9)
    w, h = size; t = np.linspace(0, 1, h)[:, None, None]
    sky = (_c((0.02, 0.04, 0.12)) * (1 - t) + _c((0.12, 0.16, 0.3)) * t) if night else (_c((0.35, 0.55, 0.85)) * (1 - t) + _c((0.85, 0.85, 0.82)) * t)
    col = np.repeat(np.repeat(sky, h, 0)[:, :1], w, 1).copy() if False else np.broadcast_to(sky, (h, w, 3)).copy()
    for layer, (dark, hmin, hmax) in enumerate(((0.07, 0.35, 0.6), (0.04, 0.5, 0.8))):
        x = 0
        while x < w:
            bw = int(w * (0.05 + 0.1 * rng.random())); top = int(h * (hmin + (hmax - hmin) * rng.random()))
            bc = _c((dark, dark * 1.1, dark * 1.5)) if night else _c((0.45 - layer * 0.1,) * 3) * _c((0.95, 0.97, 1.0))
            col[top:, x:x + bw] = bc
            if night:
                for wy in range(top + 8, h - 6, 14):
                    for wx in range(x + 5, x + bw - 6, 11):
                        if rng.random() < 0.28:
                            col[wy:wy + 6, wx:wx + 5] = _c((1.0, 0.78, 0.4)) * (0.6 + 0.4 * rng.random())
            x += bw + int(w * 0.005)
    return image_from_array(name, col)


def mat_tex(name, img, rough=0.5, bump=0.1, scale=1.0, height=None, metal=0.0, coords='Object', rough_var=0.2, sheen=0.0, coat=0.0, emit=0.0, center=False):
    """Image-textured PBR (box projection on object coords, so no UVs are needed). scale = texture repeats per metre.
    scale may be a number or (sx, sy, sz). center=True maps one whole image centred on the object (rugs, pages, paintings: scale = 1/size).
    height: optional Non-Color image for bump; otherwise the colour's luminance drives a light bump. emit>0 makes it self-lit (backdrops, screens)."""
    m = mat_basic(name, (0.5, 0.5, 0.5), rough, metal, sheen=sheen, coat=coat)
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N.get('Principled BSDF')
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = tuple(scale) if isinstance(scale, (tuple, list)) else (scale, scale, scale)
    if center:
        mp.inputs['Location'].default_value = (0.5, 0.5, 0.5)
    L.new(tc.outputs[coords], mp.inputs['Vector'])
    def it(image):
        n = N.new('ShaderNodeTexImage'); n.image = image; n.projection = 'BOX'; n.projection_blend = 0.15; n.interpolation = 'Cubic'
        L.new(mp.outputs['Vector'], n.inputs['Vector']); return n
    ci = it(img); L.new(ci.outputs['Color'], b.inputs['Base Color'])
    if emit > 0:
        L.new(ci.outputs['Color'], b.inputs['Emission Color']); _set(b, 'Emission Strength', emit)
    src = it(height).outputs['Color'] if height is not None else ci.outputs['Color']
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.003
    L.new(src, bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6; L.new(tc.outputs['Object'], nz.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = max(0.02, rough - rough_var / 2); mr.inputs['To Max'].default_value = min(1, rough + rough_var / 2)
    L.new(nz.outputs['Fac'], mr.inputs['Value']); L.new(mr.outputs['Result'], b.inputs['Roughness'])
    return m


def lathe(name, profile, mat=None, seg=48, loc=(0, 0, 0), thick=0.0, parent=None):
    """Turned object from a (radius, z) profile (bottom -> top). thick > 0 adds a solidify shell (glass, cups, shades)."""
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in profile]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, angle=math.tau, steps=seg, axis=(0, 0, 1), cent=(0, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    out = sum(f.normal.dot(Vector((f.calc_center_median().x, f.calc_center_median().y, 0))) * f.calc_area() for f in bm.faces)
    if out < 0:                                                # outward normals, so solidify shells grow inward and never
        bmesh.ops.reverse_faces(bm, faces=bm.faces)            # through the surface the object stands on
    o = _bm_to(name, bm, mat, parent=parent)
    o.location = loc
    if thick:
        s = o.modifiers.new('shell', 'SOLIDIFY'); s.thickness = thick; s.offset = -1
    return o


def mat_liquid(name, color=(0.75, 0.38, 0.08), density=1.0):
    m = mat_basic(name, color, 0.03)
    b = m.node_tree.nodes.get('Principled BSDF'); _set(b, 'Transmission Weight', 1.0); _set(b, 'IOR', 1.36)
    return m


# ----------------------------------------------------------- generic furniture / props (parametric; dress them per story with new materials)
def desk(loc, w=1.6, d=0.8, h=0.76, wood=None, brass=None, yaw=0.0, name='desk'):
    """Pedestal desk: bevelled top, two drawer pedestals with inset fronts and brass knobs, modesty panel. Returns the top object."""
    wood = wood or mat_pbr(name + '_wood', (0.25, 0.13, 0.07), 0.35)
    brass = brass or mat_pbr(name + '_brass', (0.8, 0.6, 0.3), 0.25, metal=1.0)
    root = empty(name + '_root', loc); root.rotation_euler = (0, 0, yaw)
    top = box(name + '_top', (w, d, 0.045), (0, 0, h - 0.0225), wood, bevel=0.008, parent=root)
    pw = w * 0.3
    for sx in (-1, 1):
        px = sx * (w / 2 - pw / 2 - 0.02)
        ph = h - 0.045 - 0.05                                       # pedestal from plinth top (0.05) to the underside of the top
        box(name + '_ped', (pw, d - 0.06, ph), (px, 0.0, 0.05 + ph / 2), wood, bevel=0.006, parent=root)
        box(name + '_plinth', (pw + 0.02, d - 0.04, 0.05), (px, 0.0, 0.025), wood, bevel=0.004, parent=root)
        nd = 3
        for i in range(nd):
            zh = (h - 0.16) / nd; z = 0.08 + zh * (i + 0.5); fy = -(d - 0.06) / 2           # drawer front sits ON the pedestal face
            box(name + '_drawer', (pw - 0.04, 0.02, zh - 0.025), (px, fy - 0.01, z), wood, bevel=0.004, parent=root)
            sphere(name + '_knob', 0.014, (px, fy - 0.02 - 0.0105, z), brass, (1, 0.8, 1), seg=16, rings=8, parent=root)
    mh = h * 0.55; box(name + '_modesty', (w - 2 * pw - 0.04 + 0.002, 0.02, mh), (0, (d - 0.06) / 2 - 0.02, h - 0.045 - mh / 2), wood, parent=root)
    return top


def bookshelf(loc, w=1.0, h=2.0, d=0.32, shelves=5, wood=None, yaw=0.0, fill=0.92, name='shelf', rng=None):
    """Open bookcase filled with books of varied size/colour, some leaning, occasional horizontal stacks; gilt bands on spines."""
    rng = rng or np.random.default_rng(len(name) * 7 + 1)
    wood = wood or mat_pbr(name + '_wood', (0.22, 0.12, 0.06), 0.4)
    root = empty(name + '_root', loc); root.rotation_euler = (0, 0, yaw)
    t = 0.025
    for sx in (-1, 1):
        box(name + '_side', (t, d, h), (sx * (w / 2 - t / 2), 0, h / 2), wood, bevel=0.003, parent=root)
    box(name + '_back', (w, 0.01, h), (0, d / 2 - 0.005, h / 2), wood, parent=root)
    box(name + '_crown', (w + 0.06, d + 0.04, 0.05), (0, -0.01, h + 0.025), wood, bevel=0.006, parent=root)
    pal = [(0.35, 0.06, 0.05), (0.08, 0.15, 0.3), (0.1, 0.25, 0.12), (0.45, 0.32, 0.12), (0.2, 0.12, 0.08), (0.5, 0.45, 0.35), (0.12, 0.1, 0.1), (0.3, 0.2, 0.35)]
    mats = [mat_pbr(f'{name}_bk{i}', c, 0.55, bump=0.05) for i, c in enumerate(pal)]
    gilt = mat_pbr(name + '_gilt', (0.75, 0.58, 0.25), 0.3, metal=1.0)
    sh_h = (h - 0.08) / shelves; nbooks = 0
    for s in range(shelves + 1):
        z = 0.04 + s * sh_h
        box(name + '_board', (w - 2 * t, d - 0.01, 0.02), (0, -0.005, z), wood, bevel=0.002, parent=root)
        if s == shelves:
            break
        x = -w / 2 + t + 0.01
        while x < w / 2 - t - 0.05:
            if rng.random() > fill:
                x += 0.05 + 0.08 * rng.random(); continue
            if rng.random() < 0.08:                                 # small horizontal stack
                zz = z + 0.01
                for k in range(int(2 + 3 * rng.random())):
                    bh = 0.03 + 0.02 * rng.random()
                    if zz + bh > z + sh_h - 0.02:
                        break
                    box(name + '_stack', (0.16 + 0.04 * rng.random(), 0.2, bh), (x + 0.1, -0.02, zz + bh / 2), mats[rng.integers(len(mats))], bevel=0.003, parent=root)
                    zz += bh
                x += 0.24; nbooks += 1; continue
            bw = 0.02 + 0.035 * rng.random(); bh = min(sh_h - 0.04, 0.17 + 0.12 * rng.random()); bd = d * (0.6 + 0.3 * rng.random())
            m = mats[rng.integers(len(mats))]
            lean = math.radians(8 + 10 * rng.random()) if rng.random() < 0.06 else 0.0
            cx = x + bw / 2 + (math.sin(lean) * bh / 2 if lean else 0); cz = z + 0.01 + (bh / 2 * math.cos(lean) + bw / 2 * math.sin(lean) if lean else bh / 2)
            b = box(name + '_book', (bw, bd, bh), (cx, -d / 2 + bd / 2 + 0.01, cz), m, bevel=0.0025, parent=root)
            b.rotation_euler = (0, lean, 0)
            if rng.random() < 0.5:
                for gz in (0.25, 0.8):
                    if not lean:
                        box(name + '_band', (bw * 0.98, 0.002, 0.006), (x + bw / 2, -d / 2 + 0.01 - 0.001, z + 0.01 + bh * gz), gilt, parent=root)
            x += bw + 0.002 + (math.sin(lean) * bh if lean else 0); nbooks += 1
    log(f'bookshelf {name}: {nbooks} books')
    return root


def banker_lamp(loc, shade=(0.05, 0.35, 0.15), brass=None, watts=18, color=(1.0, 0.78, 0.5), name='lamp'):
    """Desk lamp with a translucent coloured shade (light glows through it), brass stem, bulb emitter + point light."""
    brass = brass or mat_pbr(name + '_brass', (0.8, 0.6, 0.3), 0.25, metal=1.0)
    root = empty(name + '_root', loc)
    lathe(name + '_base', [(0.0, 0.0), (0.09, 0.0), (0.09, 0.012), (0.06, 0.03), (0.02, 0.04), (0.0, 0.04)], brass, parent=root)
    cylinder(name + '_stem', 0.009, 0.009, 0.37, (0, 0.0, 0.04 + 0.185), brass, seg=12, parent=root)            # base top -> shade apex
    sphere(name + '_finial', 0.016, (0, 0, 0.405), brass, seg=12, rings=8, parent=root)
    sm = mat_basic(name + '_shade', shade, 0.15, coat=1.0)
    b = sm.node_tree.nodes.get('Principled BSDF'); _set(b, 'Transmission Weight', 0.55); _set(b, 'Subsurface Weight', 0.3)
    sh = lathe(name + '_shade', [(0.14, 0.0), (0.12, 0.03), (0.07, 0.09), (0.0, 0.1)], sm, loc=(0, 0, 0.3), thick=0.003, parent=root)
    sh.scale = (1.0, 0.6, 1.0)
    bulb = sphere(name + '_bulb', 0.022, (0, 0, 0.3), mat_emit(name + '_bulbm', color, 18), seg=16, rings=8, parent=root)
    lt = light(name + '_light', 'POINT', (0, 0, 0), watts, color, size=0.02); lt.parent = root; lt.location = (0, 0, 0.29)
    return root


def decanter_set(loc, liquid=(0.7, 0.32, 0.06), name='decanter', glasses=2, rng=None):
    """Cut-glass decanter with a liquid fill and stopper, plus tumblers (some with liquid). Real refraction (thick glass shells)."""
    rng = rng or np.random.default_rng(4)
    g = mat_glass(name + '_glass'); lq = mat_liquid(name + '_liq', liquid)
    root = empty(name + '_root', loc)
    lathe(name + '_body', [(0.0, 0.0), (0.075, 0.0), (0.085, 0.03), (0.085, 0.13), (0.05, 0.19), (0.022, 0.22), (0.022, 0.26), (0.03, 0.265)], g, thick=0.004, parent=root)
    lathe(name + '_fill', [(0.0, 0.004), (0.072, 0.004), (0.08, 0.03), (0.08, 0.1), (0.0, 0.1)], lq, parent=root)
    sphere(name + '_stopper', 0.032, (0, 0, 0.29), g, (1, 1, 1.1), parent=root)
    for i in range(glasses):
        a = 0.8 + i * 1.3; p = (0.16 * math.cos(a), 0.16 * math.sin(a) - 0.05, 0)
        lathe(name + f'_tumbler{i}', [(0.0, 0.0), (0.035, 0.0), (0.038, 0.012), (0.04, 0.085)], g, loc=p, thick=0.003, parent=root)
        if i == 0:
            lathe(name + f'_dram{i}', [(0.0, 0.013), (0.034, 0.013), (0.035, 0.035), (0.0, 0.035)], lq, loc=p, parent=root)
    return root


def papers(loc, n=5, spread=(0.35, 0.25), yaw=0.0, name='papers', rng=None, headline_first=True):
    """Loose sheets with printed text, slightly rotated and stacked."""
    rng = rng or np.random.default_rng(8)
    root = empty(name + '_root', loc); root.rotation_euler = (0, 0, yaw)
    for i in range(n):
        img = tex_paper(f'{name}_tex{i}', headline=(i == 0 and headline_first), rng=np.random.default_rng(int(rng.integers(1e6))), cols=1 + (i == 0))
        m = mat_tex(f'{name}_m{i}', img, rough=0.85, bump=0.02, scale=(1 / 0.21, 1 / 0.297, 1), center=True)
        s = box(f'{name}_sheet{i}', (0.21, 0.297, 0.0008), ((rng.random() - 0.5) * spread[0], (rng.random() - 0.5) * spread[1], 0.0006 + i * 0.0012), m, parent=root)
        s.rotation_euler = (0, 0, (rng.random() - 0.5) * 0.6)
    return root


def picture(loc, w, h, img=None, frame_mat=None, yaw=0.0, name='picture', depth=0.04):
    """Framed picture on a wall (+Y wall at yaw 0: picture faces -Y). img: Blender image (e.g. tex_skyline(day) as a painting)."""
    frame_mat = frame_mat or mat_pbr(name + '_frame', (0.55, 0.4, 0.15), 0.3, metal=0.8)
    root = empty(name + '_root', loc); root.rotation_euler = (0, 0, yaw)
    fw = 0.05
    for sx in (-1, 1):
        box(name + '_fv', (fw, depth, h + 2 * fw), (sx * (w / 2 + fw / 2), 0, 0), frame_mat, bevel=0.008, parent=root)
        box(name + '_fh', (w + 2 * fw, depth, fw), (0, 0, sx * (h / 2 + fw / 2)), frame_mat, bevel=0.008, parent=root)
    canvas = mat_tex(name + '_canvas', img or tex_skyline(name + '_img', night=False), rough=0.6, bump=0.05, scale=(1 / w, 1, 1 / h), center=True)
    box(name + '_canvas', (w, 0.01, h), (0, 0.01, 0), canvas, parent=root)
    return root


def rug(loc, w, d, img=None, yaw=0.0, name='rug'):
    m = mat_tex(name + '_m', img or tex_rug(name + '_tex'), rough=0.95, bump=0.3, scale=(1 / w, 1 / d, 1), sheen=0.6, center=True)
    r = box(name, (w, d, 0.012), (loc[0], loc[1], 0.006), m, bevel=0.003); r.rotation_euler = (0, 0, yaw)
    return r


def curtain(loc, w, h, color=(0.4, 0.08, 0.08), folds=7, depth=0.06, yaw=0.0, name='curtain'):
    """Hanging fabric with real folds (displaced grid), velvet-like sheen. Hangs from loc (top centre), faces -Y at yaw 0."""
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=folds * 8, y_segments=24, size=0.5)
    for v in bm.verts:
        u, t = v.co.x + 0.5, v.co.y + 0.5                             # 0..1 across, 0..1 bottom->top
        v.co = Vector(((u - 0.5) * w, depth * math.sin(u * folds * math.tau) * (0.6 + 0.4 * (1 - t)) + 0.01 * math.sin(u * 37), (t - 1) * h))
    o = _bm_to(name, bm, mat_pbr(name + '_m', color, 0.7, bump=0.05, bump_scale=60))
    b = o.data.materials[0].node_tree.nodes.get('Principled BSDF'); _set(b, 'Sheen Weight', 0.8)
    o.location = loc; o.rotation_euler = (0, 0, yaw)
    s = o.modifiers.new('thick', 'SOLIDIFY'); s.thickness = 0.006
    return o


def backdrop(loc, w, h, img, strength=1.0, yaw=0.0, name='backdrop'):
    """Self-lit plate seen through a window (sky/city). Kept out of shadows so it never darkens the room."""
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True                # pure emission: never lit by scene lamps (stays a night/day plate)
    nt = m.node_tree; N = nt.nodes
    for n in list(N):
        N.remove(n)
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / w, 1, 1 / h)
    mp.inputs['Location'].default_value = (0.5, 0, 0.5)
    ti = N.new('ShaderNodeTexImage'); ti.image = img; ti.extension = 'EXTEND'
    sep = N.new('ShaderNodeSeparateXYZ'); comb = N.new('ShaderNodeCombineXYZ')
    em = N.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = strength; out = N.new('ShaderNodeOutputMaterial')
    L = nt.links; L.new(tc.outputs['Object'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], sep.inputs[0])
    L.new(sep.outputs['X'], comb.inputs['X']); L.new(sep.outputs['Z'], comb.inputs['Y']); L.new(comb.outputs[0], ti.inputs['Vector'])
    L.new(ti.outputs['Color'], em.inputs['Color']); L.new(em.outputs[0], out.inputs['Surface'])
    o = box(name, (w, 0.01, h), loc, m); o.rotation_euler = (0, 0, yaw)
    for attr in ('visible_shadow',):
        setattr(o, attr, False)
    return o


def _cyclic(obj):
    for fc in all_fcurves(obj):
        if not any(m.type == 'CYCLES' for m in fc.modifiers):
            fc.modifiers.new('CYCLES')
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'


def rain(area_center, area_size, n=160, speed=7.0, length=0.12, name='rain', rng=None):
    """Falling streaks in a box (put it outside a window, behind the glass). Looping keyframes -> any video length."""
    rng = rng or np.random.default_rng(12)
    m = mat_basic(name + '_m', (0.8, 0.85, 0.95), 0.05); b = m.node_tree.nodes.get('Principled BSDF')
    _set(b, 'Transmission Weight', 0.6); _set(b, 'Emission Color', (0.6, 0.7, 0.9, 1)); _set(b, 'Emission Strength', 0.4)
    src = cylinder(name + '_src', 0.0012, 0.0012, length, (0, 0, -100), m, seg=6)
    cx, cy, cz = area_center; sx, sy, sz = area_size
    period = sz / speed
    for i in range(n):
        o = bpy.data.objects.new(f'{name}{i}', src.data); bpy.context.scene.collection.objects.link(o)
        x, y = cx + (rng.random() - 0.5) * sx, cy + (rng.random() - 0.5) * sy
        ph = rng.random() * period
        o.location = (x, y, cz + sz / 2 + ph * speed); o.keyframe_insert('location', index=2, frame=1)
        o.location = (x, y, cz + sz / 2 + ph * speed - speed * period); o.keyframe_insert('location', index=2, frame=1 + period * FPS)
        o.rotation_euler = (0.05, 0, 0)
        _cyclic(o)
        for attr in ('visible_shadow',):
            setattr(o, attr, False)
    src.hide_render = src.hide_viewport = True
    return n


def dust(center, size, n=140, drift=0.08, duration=10.0, name='dust', rng=None):
    """Motes floating in a light beam (lit by the beam: give the beam a spot/area light + a local atmosphere volume)."""
    rng = rng or np.random.default_rng(13)
    m = mat_basic(name + '_m', (0.9, 0.85, 0.75), 0.6, sss=0.3)
    src = sphere(name + '_src', 0.0018, (0, 0, -100), m, seg=6, rings=4)
    for i in range(n):
        o = bpy.data.objects.new(f'{name}{i}', src.data); bpy.context.scene.collection.objects.link(o)
        p = Vector([center[k] + (rng.random() - 0.5) * size[k] for k in range(3)])
        o.location = p; o.keyframe_insert('location', frame=1)
        o.location = p + Vector(((rng.random() - 0.5) * drift * duration, (rng.random() - 0.5) * drift * duration, (rng.random() - 0.7) * drift * duration))
        o.keyframe_insert('location', frame=f_of(duration))
        for fc in all_fcurves(o):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
        o.visible_shadow = False
    src.hide_render = src.hide_viewport = True
    return n


def light_shaft(origin, target, energy=600, color=(0.75, 0.85, 1.0), spot=28, size=0.3, density=0.012, name='shaft', vol_box=None):
    """A visible beam (moonlight/sun/streetlamp through a window): spot light + a local volume box enclosing the beam path only.
    vol_box=(center, size) limits the haze to the room interior (keep it off the window glass and the camera's foreground)."""
    lt = light(name, 'SPOT', origin, energy, color, size=size, spot=spot)
    aim(lt, target)
    o, t = Vector(origin), Vector(target)
    c, sz = vol_box if vol_box else ((o + t) / 2, (abs(t.x - o.x) + 1.2, abs(t.y - o.y) + 1.2, abs(t.z - o.z) + 1.0))
    vol = atmosphere(tuple(c), tuple(sz), density=density, color=(0.9, 0.92, 1.0), aniso=0.55)
    vol.name = name + '_vol'
    return lt, vol


def wainscot(wall_y, x0, x1, height=1.0, panel_w=0.6, wood=None, face=-1, name='wainscot'):
    """Panelled lower wall (dado) on a wall at y=wall_y facing `face` (-1: faces -Y): skirting, raised panels, chair rail."""
    wood = wood or mat_pbr(name + '_wood', (0.2, 0.11, 0.06), 0.35)
    root = empty(name + '_root', ((x0 + x1) / 2, wall_y, 0))         # one assembly: parts touch face to face, never embedded
    L = x1 - x0; f = face
    box(name + '_base', (L, 0.02, height), (0, f * 0.01, height / 2), wood, parent=root)                       # y: 0 .. 0.02
    box(name + '_skirt', (L, 0.02, 0.14), (0, f * 0.03, 0.07), wood, bevel=0.005, parent=root)                 # 0.02 .. 0.04
    box(name + '_rail', (L, 0.03, 0.05), (0, f * 0.035, height - 0.025), wood, bevel=0.008, parent=root)       # 0.02 .. 0.05
    n = max(1, int(L / panel_w))
    pw = L / n
    for i in range(n):
        cx = -L / 2 + pw * (i + 0.5)
        box(name + '_panel', (pw - 0.12, 0.012, height - 0.36), (cx, f * 0.026, (height + 0.09) / 2), wood, bevel=0.004, parent=root)
    return n


def detail_report():
    """Counts for the detail gate (compare with the benchmark: 257 objects, 11 textures)."""
    sc = bpy.context.scene
    objs = [o for o in sc.objects if o.type == 'MESH' and not o.hide_render]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o.data)
    imgs = [i for i in bpy.data.images if i.users]
    lights = [o for o in sc.objects if o.type == 'LIGHT']
    log(f'DETAIL: {len(objs)} render meshes, ~{tris} tris (before modifiers), {len(imgs)} image textures, {len(bpy.data.materials)} materials, {len(lights)} lights')
    return dict(meshes=len(objs), tris=tris, images=len(imgs), materials=len(bpy.data.materials), lights=len(lights))


# ============================================================ INTEGRITY GATE (user rule 2026-11-28): nothing inside anything, nothing broken
# Checks: (1) static props/furniture/architecture interpenetrating each other, (2) characters inside props, walls, floor or each other at
# sampled frames, plus a character's forearms/hands inside its own torso/pelvis/thighs, (3) objects below the floor, (4) props floating with no
# contact, (5) broken meshes (NaN or degenerate faces, inverted closed meshes). Penetration is measured as a depth (vertices of A inside the
# closed volume of B), so surfaces that merely touch (a book on a desk, a foot on the floor) are not reported.
def _world_mesh(o, dg):
    ev = o.evaluated_get(dg); me = ev.to_mesh()
    mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
    bad = sum(1 for p in me.polygons if p.area < 1e-12) + sum(1 for v in me.vertices if any(c != c for c in v.co))
    ev.to_mesh_clear()
    return vs, ps, bad


def _aabb(vs, pad=0.0):
    xs = [v.x for v in vs]; ys = [v.y for v in vs]; zs = [v.z for v in vs]
    return (min(xs) - pad, min(ys) - pad, min(zs) - pad, max(xs) + pad, max(ys) + pad, max(zs) + pad)


def _ab_hit(a, b):
    return a[0] <= b[3] and b[0] <= a[3] and a[1] <= b[4] and b[1] <= a[4] and a[2] <= b[5] and b[2] <= a[5]


def _inside(bvh, p, aabb):
    """Ray-parity point-in-volume test (+X ray, counts crossings)."""
    if not (aabb[0] < p.x < aabb[3] and aabb[1] < p.y < aabb[4] and aabb[2] < p.z < aabb[5]):
        return False
    d = Vector((1.0, 0.0013, 0.0007)).normalized(); o = p.copy(); n = 0
    for _ in range(64):
        hit = bvh.ray_cast(o, d)
        if hit[0] is None:
            break
        n += 1; o = hit[0] + d * 1e-5
    return n % 2 == 1


def _depth(A, B, max_pts=600):
    """Max distance (m) that vertices of A sit inside the closed volume of B."""
    vs = A['vs']; step = max(1, len(vs) // max_pts); d = 0.0
    for v in vs[::step]:
        if _inside(B['bvh'], v, B['bb']):
            hit = B['bvh'].find_nearest(v)
            if hit[0] is not None:
                d = max(d, (hit[0] - v).length)
    return d


def _near(A, B, tol, max_pts=300):
    step = max(1, len(A['vs']) // max_pts)
    for v in A['vs'][::step]:
        h = B['bvh'].find_nearest(v)
        if h[0] is not None and (h[0] - v).length < tol:
            return True
    return False


def _rests_on(A, B, tol, n=7):
    """Points on A's underside (grid) cast down: any hits B within tol -> A rests on B."""
    x0, y0, z0, x1, y1, z1 = A['bb']
    for i in range(n):
        for j in range(n):
            p = Vector((x0 + (x1 - x0) * (i + 0.5) / n, y0 + (y1 - y0) * (j + 0.5) / n, z0 + 0.02))
            ha = A['bvh'].ray_cast(p, Vector((0, 0, -1)), 0.03)
            if ha[0] is None:
                continue
            hb = B['bvh'].ray_cast(ha[0] + Vector((0, 0, 0.002)), Vector((0, 0, -1)), tol + 0.002)
            if hb[0] is not None:
                return True
    return False


def _closed(o):
    me = o.data
    if any(m.type in ('SOLIDIFY', 'SUBSURF', 'DISPLACE', 'BOOLEAN') for m in o.modifiers):
        return True
    from collections import Counter
    c = Counter()
    for p in me.polygons:
        for k in p.edge_keys:
            c[k] += 1
    return len(c) > 0 and all(v == 2 for v in c.values())


def _group(o):
    r = o
    while r.parent is not None:
        r = r.parent
    return r.name


def integrity_report(characters=(), frames=None, tol=0.004, floor_tol=0.012, ignore=(), float_ok=(), log_max=40):
    """Run before pushing (and after any staging change). Returns a list of problems (empty = pass) and prints them.
    characters: vidkit.Character objects. frames: frames to test characters at (default every 5th frame of the scene range).
    ignore: name prefixes excluded entirely (e.g. backdrop plates). float_ok: name prefixes allowed to hang free (pendants on a cable, birds...).
    Same-assembly parts (sharing a top-level parent, e.g. a desk's drawers and pedestal) are not tested against each other."""
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene
    frames = list(frames) if frames is not None else list(range(sc.frame_start, sc.frame_end + 1, 5))
    cnames = {c.name for c in characters}
    def is_char(o):
        return any(o.name.startswith(n + '_') for n in cnames)
    def skip(o):
        if o.type != 'MESH' or o.hide_render or not o.data.polygons:
            return True
        if o.data.users > 8:                                                  # particle-like instances (rain, dust)
            return True
        if any(o.name.startswith(p) for p in ignore):
            return True
        for m in o.data.materials:                                            # volumes (haze boxes) are not solids
            if m and m.use_nodes and any(n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].is_linked for n in m.node_tree.nodes):
                return True
        return False
    probs = []
    def build(objs, dg):
        out = {}
        for o in objs:
            vs, ps, bad = _world_mesh(o, dg)
            if not ps:
                continue
            out[o.name] = dict(o=o, vs=vs, bb=_aabb(vs), bvh=BVHTree.FromPolygons(vs, ps), bad=bad, closed=_closed(o), group=_group(o))
        return out
    sc.frame_set(frames[0] if frames else sc.frame_start)
    dg = bpy.context.evaluated_depsgraph_get()
    statics = build([o for o in sc.objects if not skip(o) and not is_char(o)], dg)
    S = list(statics.values())
    floor_z = 0.0
    # (5) broken meshes
    for A in S:
        if A['bad']:
            probs.append(f"BROKEN {A['o'].name}: {A['bad']} degenerate/NaN faces")
    # (1) static interpenetration
    for i, A in enumerate(S):
        for B in S[i + 1:]:
            if A['group'] == B['group'] or not _ab_hit(A['bb'], B['bb']) or not A['bvh'].overlap(B['bvh']):
                continue
            d = max(_depth(A, B) if B['closed'] else 0.0, _depth(B, A) if A['closed'] else 0.0)
            soft = any(x['o'].name.startswith(p) for x in (A, B) for p in ('rug', 'carpet', 'cushion', 'mattress', 'bed_', 'grass'))
            if d > (floor_tol if soft else tol):
                probs.append(f"INSIDE {A['o'].name} <-> {B['o'].name}: {d * 1000:.0f} mm")
    # (3) below floor, (4) floating
    for A in S:
        n = A['o'].name
        if A['bb'][2] < floor_z - tol and not n.startswith(('floor', 'wall', 'backdrop')):
            probs.append(f"BELOW FLOOR {n}: bottom at {A['bb'][2] * 1000:.0f} mm")
    for A in S:
        n = A['o'].name
        if n.startswith(('floor', 'wall', 'ceiling', 'backdrop')) or any(n.startswith(p) for p in float_ok):
            continue
        if A['bb'][2] <= floor_z + tol:
            continue
        touching = False
        Abb = _aabb(A['vs'], tol)
        for B in S:
            if B is A or not _ab_hit(Abb, B['bb']):
                continue
            if A['bvh'].overlap(B['bvh']) or _near(A, B, tol) or _near(B, A, tol) or _rests_on(A, B, tol):
                touching = True; break
        if not touching:
            probs.append(f"FLOATING {n}: no contact with anything (bottom {A['bb'][2]:.3f} m)")
    # (2) characters across frames
    for f in frames:
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        stat = build([d['o'] for d in S], dg) if any(o.animation_data for o in (d['o'] for d in S)) else statics
        for c in characters:
            parts = build([o for o in sc.objects if o.name.startswith(c.name + '_') and not skip(o)], dg)
            for pn, A in parts.items():
                for B in stat.values():
                    if not _ab_hit(A['bb'], B['bb']) or not A['bvh'].overlap(B['bvh']):
                        continue
                    d = _depth(A, B) if B['closed'] else 0.0
                    lim = floor_tol if B['o'].name.startswith('floor') or B['o'].name.startswith('rug') else tol
                    if d > lim:
                        probs.append(f"f{f} INSIDE {pn} -> {B['o'].name}: {d * 1000:.0f} mm")
            torso = [parts[k] for k in parts if any(k.startswith(f'{c.name}_{t}') for t in ('torso', 'pelvis', 'thigh'))]
            for pn, A in parts.items():
                if not any(pn.startswith(f'{c.name}_{t}') for t in ('farm', 'palm', 'fing', 'thumb', 'wrist', 'cuff')):
                    continue
                for B in torso:
                    if _ab_hit(A['bb'], B['bb']) and A['bvh'].overlap(B['bvh']):
                        d = _depth(A, B)
                        if d > tol:
                            probs.append(f"f{f} SELF {pn} -> {B['o'].name}: {d * 1000:.0f} mm")
            for c2 in characters:
                if c2.name <= c.name:
                    continue
                other = build([o for o in sc.objects if o.name.startswith(c2.name + '_') and not skip(o)], dg)
                for pn, A in parts.items():
                    for qn, B in other.items():
                        if _ab_hit(A['bb'], B['bb']) and A['bvh'].overlap(B['bvh']) and max(_depth(A, B), _depth(B, A)) > tol:
                            probs.append(f"f{f} CHARS {pn} <-> {qn}")
    sc.frame_set(sc.frame_start)
    seen = []
    for p in probs:                                                          # collapse repeats across frames
        k = p.split(' ', 1)[1] if p.startswith('f') else p
        if k not in [s.split(' ', 1)[1] if s.startswith('f') else s for s in seen]:
            seen.append(p)
    log(f'INTEGRITY: {len(probs)} problems ({len(seen)} distinct) over {len(frames)} character frames')
    for p in seen[:log_max]:
        log('  ' + p)
    return seen


# ============================================================ MOOD LOOKS (user rule 2026-11-28): every scene's look follows its mood
# A fight must look tense, a happy scene clean and warm, a sad one muted — not one flat look for the whole video. mood_look() keys a
# compositor grade (lift/gamma/gain tint, saturation, contrast, exposure, vignette, chromatic aberration, bloom) and motion-blur shutter
# per story segment (camera shake removed 2026-11-29 by user rule), blended at the boundaries (hard switch on 'cut'/'impact'). Use the SAME segments as the score
# (score.json for tools/make_score.py) so picture and music change together.
MOOD_LOOKS = {
    #            gain (highlights)    gamma (mids)        lift (shadows)       sat   contrast expo  vign  ca      bloom shake_m freq rot_deg shutter
    'calm':     ((1.04, 1.00, 0.95), (1.01, 1.00, 0.99), (1.00, 1.00, 1.01), 1.00, 0,       0.00, 0.20, 0.0,    0.25, 0.0, 0.0, 0.0, 0.5),
    'cheerful': ((1.07, 1.03, 0.94), (1.03, 1.02, 0.99), (1.00, 1.00, 1.00), 1.15, 4,       0.15, 0.10, 0.0,    0.30, 0.0, 0.0, 0.0,  0.5),
    'serious':  ((0.98, 1.00, 1.03), (0.99, 1.00, 1.01), (0.99, 1.00, 1.02), 0.85, 7,      -0.08, 0.30, 0.0,    0.10, 0.0, 0.0, 0.0, 0.5),
    'tension':  ((0.95, 1.02, 1.03), (0.97, 1.01, 1.00), (0.97, 1.01, 1.04), 0.72, 8,      -0.12, 0.40, 0.004,  0.05, 0.0, 0.0, 0.0, 0.6),
    'intense':  ((1.08, 1.00, 0.91), (1.02, 1.00, 0.98), (0.95, 1.00, 1.07), 0.90, 12,      0.00, 0.40, 0.008,  0.15, 0.0, 0.0, 0.0,  0.8),
    'fight':    ((1.10, 0.99, 0.88), (1.02, 0.99, 0.97), (0.94, 1.00, 1.08), 0.82, 15,     -0.05, 0.45, 0.012,  0.20, 0.0, 0.0, 0.0,  1.0),
    'sad':      ((0.95, 0.98, 1.06), (0.98, 0.99, 1.02), (0.99, 1.00, 1.03), 0.55, -4,     -0.10, 0.30, 0.0,    0.15, 0.0, 0.0, 0.0, 0.5),
    'mystery':  ((0.92, 1.00, 1.08), (0.97, 1.00, 1.03), (0.98, 1.00, 1.05), 0.80, 6,      -0.15, 0.45, 0.002,  0.10, 0.0, 0.0, 0.0, 0.5),
    'epic':     ((1.10, 1.03, 0.90), (1.03, 1.01, 0.98), (0.98, 1.00, 1.03), 1.10, 10,      0.05, 0.25, 0.0,    0.40, 0.0, 0.0, 0.0, 0.6),
    'horror':   ((0.92, 1.02, 0.95), (0.96, 1.01, 0.97), (0.96, 1.01, 0.98), 0.40, 14,     -0.25, 0.55, 0.006,  0.05, 0.0, 0.0, 0.0,  0.6),
    'wonder':   ((1.02, 1.00, 1.06), (1.01, 1.00, 1.02), (1.00, 1.00, 1.02), 1.10, 0,       0.10, 0.15, 0.0,    0.50, 0.0, 0.0, 0.0, 0.5),
    'dream':    ((1.08, 1.02, 0.92), (1.03, 1.01, 0.97), (1.02, 1.00, 0.98), 0.60, -6,      0.10, 0.40, 0.002,  0.60, 0.0, 0.0, 0.0, 0.5),
}
MOOD_ALIASES = dict(happy='cheerful', joy='cheerful', peaceful='calm', neutral='calm', suspense='tension', tense='tension', action='intense',
                    chase='intense', battle='fight', war='fight', danger='tension', grief='sad', melancholy='sad', dark='horror', dread='horror',
                    triumph='epic', heroic='epic', awe='wonder', curious='mystery', investigation='mystery', flashback='dream', memory='dream')


def _inp(node, name, typ=None):
    for i in node.inputs:
        if i.name == name and (typ is None or i.type == typ):
            return i
    raise KeyError(name)


def _comp_tree(sc):
    if getattr(sc, 'compositing_node_group', None) is not None:
        return sc.compositing_node_group
    ng = bpy.data.node_groups.new('MoodGrade', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    sc.compositing_node_group = ng
    sc.render.use_compositing = True
    return ng


def mood_look(cam, segments, blend=0.5):
    """segments: [{'t0','t1','mood', 'in': 'crossfade'|'cut'|'impact'|..., 'strength': 0..1.5}] (same list as the score).
    Builds the grade/vignette/aberration/bloom compositor once and keys every parameter per segment; adds a shake rig on the camera."""
    sc = bpy.context.scene
    W, H = sc.render.resolution_x * sc.render.resolution_percentage / 100, sc.render.resolution_y * sc.render.resolution_percentage / 100
    ng = _comp_tree(sc); N = ng.nodes; L = ng.links
    for n in list(N):
        N.remove(n)
    rl = N.new('CompositorNodeRLayers')
    cb = N.new('CompositorNodeColorBalance')
    ex = N.new('CompositorNodeExposure')
    hs = N.new('CompositorNodeHueSat')
    bc = N.new('CompositorNodeBrightContrast')
    ld = N.new('CompositorNodeLensdist'); _inp(ld, 'Fit').default_value = True
    gl = N.new('CompositorNodeGlare'); _inp(gl, 'Type').default_value = 'Bloom'; _inp(gl, 'Threshold').default_value = 0.9
    el = N.new('CompositorNodeEllipseMask'); _inp(el, 'Size').default_value = (0.95, 0.95 * W / H if H > W else 0.95)
    bl = N.new('CompositorNodeBlur'); _inp(bl, 'Size').default_value = (int(W * 0.22), int(H * 0.22))
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    out = N.new('NodeGroupOutput')
    L.new(rl.outputs['Image'], cb.inputs['Image']); L.new(cb.outputs[0], ex.inputs['Image']); L.new(ex.outputs[0], hs.inputs['Image'])
    L.new(hs.outputs[0], bc.inputs['Image']); L.new(bc.outputs[0], ld.inputs['Image']); L.new(ld.outputs[0], gl.inputs['Image'])
    L.new(el.outputs['Mask'], bl.inputs['Image'])
    L.new(gl.outputs[0], _inp(mx, 'A', 'RGBA')); L.new(bl.outputs[0], _inp(mx, 'B', 'RGBA'))
    for o in mx.outputs:                                          # the RGBA result socket
        if o.type == 'RGBA' and o.enabled:
            L.new(o, out.inputs[0]); break
    sock = dict(gain=_inp(cb, 'Gain', 'RGBA'), gamma=_inp(cb, 'Gamma', 'RGBA'), lift=_inp(cb, 'Lift', 'RGBA'), sat=_inp(hs, 'Saturation'),
                con=_inp(bc, 'Contrast'), expo=_inp(ex, 'Exposure'), vig=_inp(mx, 'Factor', 'VALUE'), ca=_inp(ld, 'Dispersion'), bloom=_inp(gl, 'Strength'))
    # camera shake rig: camera and its target get parents whose per-frame offsets carry the shake (shots stay untouched)
    rig_c = bpy.data.objects.get('CamShake') or empty('CamShake', (0, 0, 0))
    rig_t = bpy.data.objects.get('TgtShake') or empty('TgtShake', (0, 0, 0))
    cam.obj.parent = rig_c; cam.obj.matrix_parent_inverse = Matrix.Identity(4)
    cam.target.parent = rig_t; cam.target.matrix_parent_inverse = Matrix.Identity(4)
    rng = np.random.default_rng(21)
    def key_look(t, look, s=1.0):
        fr = f_of(t)
        g, gm, lf, sat, con, expo, vig, ca, bloom = look[:9]
        mixc = lambda c: tuple(1 + (x - 1) * s for x in c) + (1.0,)
        vals = dict(gain=mixc(g), gamma=mixc(gm), lift=mixc(lf), sat=1 + (sat - 1) * s, con=con * s, expo=expo * s, vig=vig * s, ca=ca * s, bloom=bloom * s)
        for k, sck in sock.items():
            sck.default_value = vals[k]
            sck.keyframe_insert('default_value', frame=fr)
        sc.render.motion_blur_shutter = look[12]
        sc.render.keyframe_insert('motion_blur_shutter', frame=fr)
    segs = sorted(segments, key=lambda x: x['t0'])
    dur = (sc.frame_end - sc.frame_start + 1) / FPS
    for i, sg in enumerate(segs):
        look = MOOD_LOOKS[MOOD_ALIASES.get(sg['mood'], sg['mood'])]
        hard = sg.get('in') in ('cut', 'impact')
        nxt_hard = i + 1 < len(segs) and segs[i + 1].get('in') in ('cut', 'impact')
        a = sg['t0'] + (0.0 if hard or i == 0 else blend / 2)
        b = sg['t1'] - (1 / FPS if nxt_hard else blend / 2)
        st = sg.get('strength', 1.0)
        key_look(a, look, st); key_look(max(a, b), look, st)
        # shake: smooth noise, amplitude ramps in/out
        amp, freq, rot = 0.0, 0.0, 0.0       # NO camera shake, ever (user rule 2026-11-29); intensity comes from grade, cutting and staging
        if amp > 0:
            ph = rng.random((6,)) * 6.28
            f0, f1 = f_of(sg['t0']), f_of(min(sg['t1'], dur))
            for f in range(f0, f1 + 1, 1 if freq > 2 else 2):
                t = (f - 1) / FPS; e = min(1.0, (t - sg['t0']) / 0.25, (sg['t1'] - t) / 0.25)
                e = max(e, 0.0)
                n3 = [math.sin(2 * math.pi * freq * t * (1 + 0.37 * k) + ph[k]) + 0.5 * math.sin(2 * math.pi * freq * 2.3 * t + ph[k + 3]) for k in range(3)]
                rig_c.location = Vector(n3) * amp * e * 0.6; rig_c.keyframe_insert('location', frame=f)
                rig_t.location = Vector((n3[1], n3[2], n3[0])) * amp * e * (1 + rot); rig_t.keyframe_insert('location', frame=f)
        else:
            for f in (f_of(sg['t0']), f_of(min(sg['t1'], dur))):
                rig_c.location = (0, 0, 0); rig_c.keyframe_insert('location', frame=f)
                rig_t.location = (0, 0, 0); rig_t.keyframe_insert('location', frame=f)
    # hard switches stay hard
    hard_frames = {f_of(sg['t0']) - 1 for sg in segs if sg.get('in') in ('cut', 'impact')}
    if ng.animation_data and ng.animation_data.action:
        set_interpolation(ng, 'BEZIER')
        for fc in all_fcurves(ng):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in hard_frames:
                    kp.interpolation = 'CONSTANT'
    log('mood looks: ' + ', '.join(f"{s_['mood']}@{s_['t0']:.1f}s" for s_ in segs))
    return ng
