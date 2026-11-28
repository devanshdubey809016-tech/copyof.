"""Pipeline A stage 1+2: build the shared scene in Blender (Cycles) and render 720x1280 frames to multilayer EXR
(noisy beauty + denoising albedo/normal). Usage: python3 render_blender.py OUTDIR [f0 f1 | preview f,f,f SCALE]"""
import sys, os, json, time, math
T0 = time.time()
import numpy as np, bpy
from mathutils import Matrix, Vector

SH = '/home/claude/bench/shared'
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, 'blender_frames.jsonl'), 'a')
scene_d = json.load(open(f'{SH}/scene.json')); GB = open(f'{SH}/geom.bin', 'rb').read()
FR = scene_d['frames']

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
cy = sc.cycles
cy.device = 'CPU'; cy.samples = 16; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.01
cy.use_denoising = False                       # denoising is its own measured stage (OIDN 2.5, same library Blender ships)
sc.render.threads_mode = 'AUTO'
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 720, 1280, 100
sc.render.fps = 30
sc.render.film_transparent = False; sc.render.use_compositing = False; sc.render.use_sequencer = False
vl = sc.view_layers[0]
vl.use_pass_normal = True; vl.use_pass_diffuse_color = True; vl.use_pass_glossy_color = True; vl.use_pass_transmission_color = True  # OIDN guide passes (albedo = sum of colour passes)
sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'; sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
sc.render.image_settings.color_depth = '32'
sc.render.image_settings.exr_codec = 'ZIP'
sc.view_settings.view_transform = 'Standard'   # EXR is scene-linear anyway; tone mapping is applied in post (shared AgX)

def arr(rec, key, dt, cols):
    o, n = rec[key]; return np.frombuffer(GB, dtype=dt, count=n // np.dtype(dt).itemsize, offset=o).reshape(-1, cols)

def make_mesh(i, name):
    rec = scene_d['meshes'][i]
    P, N, U, I = arr(rec, 'pos', np.float32, 3), arr(rec, 'nrm', np.float32, 3), arr(rec, 'uv', np.float32, 2), arr(rec, 'idx', np.uint32, 3)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P)); me.vertices.foreach_set('co', P.ravel())
    me.loops.add(len(I) * 3); me.loops.foreach_set('vertex_index', I.ravel().astype(np.int32))
    me.polygons.add(len(I)); me.polygons.foreach_set('loop_start', np.arange(0, len(I) * 3, 3, dtype=np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(I), bool))
    uvl = me.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv', U[I.ravel()].ravel())
    me.update(calc_edges=True); me.validate()
    me.normals_split_custom_set_from_vertices([tuple(n) for n in N])
    return me

KEY = Vector(scene_d['key_dir']).normalized()
def build_mat(d):
    m = bpy.data.materials.new(d['name']); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    out = nt.nodes['Material Output']; L = nt.links.new
    col = (*d['color'], 1)
    def texnode():
        if not d.get('tex'): return None
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
        s = d.get('uvscale', 1.0); mp.inputs['Scale'].default_value = (s, s, 1)
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f"{SH}/textures/{d['tex']}"); t.interpolation = 'Linear'
        L(tc.outputs['UV'], mp.inputs[0]); L(mp.outputs[0], t.inputs[0]); return t
    k = d['kind']
    if k in ('pbr', 'glass'):
        p = nt.nodes.new('ShaderNodeBsdfPrincipled'); L(p.outputs[0], out.inputs[0])
        p.inputs['Base Color'].default_value = col
        p.inputs['Roughness'].default_value = d.get('rough', 0.5); p.inputs['Metallic'].default_value = d.get('metal', 0.0)
        t = texnode()
        if t:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
            L(t.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = col; L(mx.outputs[2], p.inputs['Base Color'])
        if k == 'glass':
            p.inputs['Transmission Weight'].default_value = 1.0; p.inputs['IOR'].default_value = d.get('ior', 1.5)
    elif k in ('emit', 'emit_alpha'):
        e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = col; e.inputs[1].default_value = d.get('strength', 1)
        t = texnode()
        if t: L(t.outputs['Color'], e.inputs[0])
        if k == 'emit':
            L(e.outputs[0], out.inputs[0])
        else:
            tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
            mx.inputs[0].default_value = d.get('alpha', 1); L(tr.outputs[0], mx.inputs[1]); L(e.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
    elif k == 'toon':
        # band(dot(N_world, key)) -> 3 flat tones; identical algorithm to the Three.js ShaderMaterial
        g = nt.nodes.new('ShaderNodeNewGeometry'); dp = nt.nodes.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'
        dp.inputs[1].default_value = tuple(KEY); L(g.outputs['Normal'], dp.inputs[0])
        r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'
        b0, b1, b2 = d['bands']; s0, s1 = d['steps']
        r.color_ramp.elements[0].position = 0.0; r.color_ramp.elements[0].color = (b0, b0, b0, 1)
        r.color_ramp.elements[1].position = s0; r.color_ramp.elements[1].color = (b1, b1, b1, 1)
        e3 = r.color_ramp.elements.new(s1); e3.color = (b2, b2, b2, 1)
        L(dp.outputs['Value'], r.inputs[0])
        mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1
        L(r.outputs['Color'], mu.inputs[6]); mu.inputs[7].default_value = col
        e = nt.nodes.new('ShaderNodeEmission'); L(mu.outputs[2], e.inputs[0]); L(e.outputs[0], out.inputs[0])
    elif k == 'outline':
        # inflated hull: black where back-facing, transparent where front-facing; camera rays only (= BackSide in Three.js)
        g = nt.nodes.new('ShaderNodeNewGeometry'); lp = nt.nodes.new('ShaderNodeLightPath')
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; L(lp.outputs['Is Camera Ray'], inv.inputs[1])
        mxm = nt.nodes.new('ShaderNodeMath'); mxm.operation = 'MINIMUM'
        L(g.outputs['Backfacing'], mxm.inputs[0]); L(lp.outputs['Is Camera Ray'], mxm.inputs[1])
        em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = col
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
        L(mxm.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
    return m

MATS = {n: build_mat(d) for n, d in scene_d['materials'].items()}

def mat4(lst): return Matrix([lst[0:4], lst[4:8], lst[8:12], lst[12:16]]).transposed()

anim = []
for o in scene_d['objects']:
    for key, mname in (('mesh', o['mat']), ('outline_mesh', 'outline')):
        if key not in o: continue
        me = make_mesh(o[key], o['name'] + ('_ol' if key == 'outline_mesh' else ''))
        me.materials.append(MATS[mname])
        ob = bpy.data.objects.new(me.name, me); sc.collection.objects.link(ob)
        ob.matrix_world = mat4(o['matrix'])
        if not o.get('cast_shadow', True) or key == 'outline_mesh' or mname in ('rain', 'dust', 'beam'):
            ob.visible_shadow = False
        if 'anim' in o: anim.append((ob, o['anim']))

# animated objects: keyframe full transform per frame
for ob, seq in anim:
    ob.rotation_mode = 'QUATERNION'
    for f, lst in enumerate(seq):
        loc, rot, scl = mat4(lst).decompose()
        ob.location, ob.rotation_quaternion, ob.scale = loc, rot, scl
        ob.keyframe_insert('location', frame=f + 1); ob.keyframe_insert('rotation_quaternion', frame=f + 1); ob.keyframe_insert('scale', frame=f + 1)

# lights
for l in scene_d['lights']:
    ld = bpy.data.lights.new(l['name'], 'POINT' if l['type'] == 'point' else 'SPOT')
    ld.energy = l['power']; ld.color = l['color']; ld.shadow_soft_size = l['radius']; ld.use_shadow = l['shadow']
    if l['type'] == 'spot': ld.spot_size = math.radians(l['angle']); ld.spot_blend = l['blend']
    lo = bpy.data.objects.new(l['name'], ld); sc.collection.objects.link(lo); lo.location = l['pos']
    if l['type'] == 'spot':
        lo.rotation_euler = (Vector(l['target']) - Vector(l['pos'])).to_track_quat('-Z', 'Y').to_euler()
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (*scene_d['world']['color'], 1)
w.node_tree.nodes['Background'].inputs[1].default_value = scene_d['world']['strength']

# camera (keyed per frame; Z-up look-at)
cd = bpy.data.cameras.new('Cam'); cd.sensor_fit = 'VERTICAL'; cd.angle_y = math.radians(scene_d['camera'][0]['vfov']); cd.clip_start = 0.05; cd.clip_end = 50
cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
for f, c in enumerate(scene_d['camera']):
    cam.location = c['pos']; cam.rotation_euler = (Vector(c['target']) - Vector(c['pos'])).to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert('location', frame=f + 1); cam.keyframe_insert('rotation_euler', frame=f + 1)

# particles: one mesh per system, vertices rewritten every frame (same formulas as Three.js)
def particle_system(d, mname, kind):
    rec = scene_d['meshes'][d['mesh']]
    P, I = arr(rec, 'pos', np.float32, 3), arr(rec, 'idx', np.uint32, 3)
    n = d['count']; nv = len(P)
    me = bpy.data.meshes.new(kind)
    me.vertices.add(nv * n); me.loops.add(len(I) * 3 * n); me.polygons.add(len(I) * n)
    allI = (I[None, :, :] + (np.arange(n) * nv)[:, None, None]).reshape(-1, 3)
    me.loops.foreach_set('vertex_index', allI.ravel().astype(np.int32))
    me.polygons.foreach_set('loop_start', np.arange(0, len(allI) * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.materials.append(MATS[mname]); ob = bpy.data.objects.new(kind, me); sc.collection.objects.link(ob); ob.visible_shadow = False
    p = np.array(d['p'], np.float32); b = d['box']
    lo, hi = np.array([b[0], b[2], b[4]]), np.array([b[1], b[3], b[5]])
    return dict(me=me, P=P, n=n, p=p, lo=lo, hi=hi, d=d, kind=kind)

def particle_positions(S, f):
    d, p, lo, hi = S['d'], S['p'], S['lo'], S['hi']
    if S['kind'] == 'rain':
        v = np.array(d['v'], np.float32)[:, None]
        h = hi[2] - lo[2]
        z = lo[2] + np.mod(p[:, 2:3] * h - d['speed'] * v * f, h)
        x = lo[0] + p[:, 0:1] * (hi[0] - lo[0]) - 0.25 * (z - lo[2]) * 0.05
        y = lo[1] + p[:, 1:2] * (hi[1] - lo[1])
        return np.hstack([x, y, z])
    ph = np.array(d['ph'], np.float32)
    base = lo + p * (hi - lo)
    off = 0.06 * np.sin(0.05 * f + ph)
    z = lo[2] + np.mod(base[:, 2] - lo[2] + d['speed'] * f, hi[2] - lo[2])
    out = base + off; out[:, 2] = z + off[:, 2]
    return out

SYS = [particle_system(scene_d['rain'], 'rain', 'rain'), particle_system(scene_d['dust'], 'dust', 'dust')]
def update_particles(scene, *a):
    f = scene.frame_current - 1
    for S in SYS:
        pos = particle_positions(S, f)
        V = (S['P'][None, :, :] + pos[:, None, :]).reshape(-1, 3)
        S['me'].vertices.foreach_set('co', V.ravel()); S['me'].update()
bpy.app.handlers.frame_change_pre.append(update_particles)

INIT = time.time() - T0
mode = sys.argv[2] if len(sys.argv) > 2 else 'full'
LOG.write(json.dumps(dict(stage='init', seconds=INIT, objects=len(bpy.data.objects))) + '\n'); LOG.flush()
print(f'INIT {INIT:.2f}s objects={len(bpy.data.objects)}', flush=True)

if mode == 'preview':
    frames = [int(x) for x in sys.argv[3].split(',')]; s = float(sys.argv[4])
    sc.render.resolution_percentage = int(100 * s); cy.samples = 8; cy.use_denoising = True
    sc.render.image_settings.media_type = 'IMAGE'; sc.render.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'AgX'
    for f in frames:
        sc.frame_set(f + 1); sc.render.filepath = os.path.join(OUT, f'prev_{f:03d}.png'); bpy.ops.render.render(write_still=True)
    sys.exit(0)

f0 = int(sys.argv[3]) if len(sys.argv) > 3 else 0
f1 = int(sys.argv[4]) if len(sys.argv) > 4 else FR - 1
tm = {}
def pre(s, *a): tm['r0'] = time.time()
def post(s, *a): tm['r1'] = time.time()
def written(s, *a): tm['w1'] = time.time()
bpy.app.handlers.render_pre.append(pre); bpy.app.handlers.render_post.append(post); bpy.app.handlers.render_write.append(written)
for f in range(f0, f1 + 1):
    p = os.path.join(OUT, f'{f:04d}.exr')
    if os.path.exists(p): continue
    t0 = time.time()
    sc.frame_set(f + 1)
    t1 = time.time()
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    t2 = time.time()
    rec = dict(stage='frame', frame=f, scene_update=t1 - t0, render=tm['r1'] - tm['r0'], write=t2 - tm['r1'], total=t2 - t0)
    LOG.write(json.dumps(rec) + '\n'); LOG.flush()
    print(f"F{f} render={rec['render']:.2f}s total={rec['total']:.2f}s", flush=True)
