"""bake_env.py: turn an environment .blend (built with envkit) into the Three.js runtime package.

  python3 bake_env.py ENV_DIR [--state default] [--quality draft|final] [--stage STAGE] [--force]

Stages (each can run in its own process; finished stages are cached by content hash, so re-running is free):
  prepare   apply modifiers, lightmap UV atlas ('lm', 2nd UV) on STATIC receivers, export bake/env.glb + bake/scene_meta.json
  bakes     Cycles DIFFUSE bakes into the atlas: indirect GI, direct (baked lights + emissives), per mask-light
            shadowed/unshadowed (white override) -> soft shadow mask, AO           (pass subset: --stage bake:indirect,ao)
  export    OIDN + pack: lightmap.f16.bin (RGBA half), mask.u8.bin (RGB = mask lights, A = AO), previews
  pano      Cycles equirect GI reflection capture per probe -> pano_<probe>.f16.bin
  visvol    3D visibility volume per mask light (BVH ray casts) for DYNAMIC objects + character light level -> visvol.u8.bin
  all       everything above, skipping cached work

Validated method: hybrid benchmark (documentation/technical_decisions/0001_hybrid_architecture.md). Units: lightmap holds
diffuse irradiance/pi-style values (DIFFUSE bake without COLOR); Three.js lightMapIntensity = pi; light W -> cd = W / 4pi.
Coordinates: Blender Z-up in the .blend; everything written to scene_meta.json is three.js Y-up: (x, z, -y)."""
import sys, os, json, time, math, hashlib, argparse
import numpy as np

ENGINE_BAKE_VERSION = 'bake_env/1.0'
QUALITY = {
    'draft': dict(lm=512, lm_spp=32, mask=1024, sh_spp=8, unsh_spp=2, ao=1024, ao_spp=8, pano=(512, 256), pano_spp=32, vv_cell=0.25, vv_rays=6, margin=0.008),
    'medium': dict(lm=1024, lm_spp=48, mask=1024, sh_spp=8, unsh_spp=2, ao=1024, ao_spp=12, pano=(1024, 512), pano_spp=64, vv_cell=0.25, vv_rays=8, margin=0.006),   # video_009: big sets on 2 CPU cores
    'final': dict(lm=1024, lm_spp=64, mask=2048, sh_spp=16, unsh_spp=4, ao=2048, ao_spp=16, pano=(1024, 512), pano_spp=128, vv_cell=0.12, vv_rays=12, margin=0.006),
}
yup = lambda v: [float(v[0]), float(v[2]), float(-v[1])]


def sha1_file(p):
    h = hashlib.sha1()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


class Cache:
    def __init__(self, path):
        self.path = path
        self.d = json.load(open(path)) if os.path.exists(path) else {}

    def ok(self, key, h, files=()):
        return self.d.get(key) == h and all(os.path.exists(f) for f in files)

    def set(self, key, h):
        self.d[key] = h
        json.dump(self.d, open(self.path, 'w'), indent=1)


def log_perf(path, rec):
    with open(path, 'a') as f:
        f.write(json.dumps(rec) + '\n')
    print(json.dumps(rec), flush=True)


# ====================================================================== prepare
def stage_prepare(env_dir, q, force):
    import bpy, addon_utils
    out = os.path.join(env_dir, 'bake'); os.makedirs(out, exist_ok=True)
    src = os.path.join(env_dir, 'env.blend')
    h = hashlib.sha1((sha1_file(src) + ENGINE_BAKE_VERSION + json.dumps(q, sort_keys=True)).encode()).hexdigest()
    cache = Cache(os.path.join(out, 'cache.json'))
    files = [os.path.join(out, f) for f in ('env.glb', 'scene_meta.json', 'work.blend')]
    if not force and cache.ok('prepare', h, files):
        print('prepare: cached'); return h
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=src)
    sc = bpy.context.scene
    C = bpy.data.collections
    meshes = [o for c in ('STATIC', 'DYNAMIC') for o in C[c].all_objects if o.type in ('MESH', 'CURVE', 'FONT')]
    # 1. real, single-user meshes with modifiers applied (lightmap UVs must match the exported geometry exactly)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        if o.type != 'MESH':
            o2 = bpy.data.objects.new(o.name + '_m', me); o2.matrix_world = o.matrix_world
            for k in o.keys():
                o2[k] = o[k]
            for c in o.users_collection:
                c.objects.link(o2)
            bpy.data.objects.remove(o); continue
        o.modifiers.clear(); o.data = me
    meshes = [o for c in ('STATIC', 'DYNAMIC') for o in C[c].all_objects if o.type == 'MESH']
    for o in meshes:
        if 'UVMap' not in o.data.uv_layers:
            if len(o.data.uv_layers):
                o.data.uv_layers[0].name = 'UVMap'
            else:
                import envkit; envkit.box_uv(o.data)
        while len(o.data.uv_layers) > 1:
            o.data.uv_layers.remove(o.data.uv_layers[1])
    # 2. receivers: STATIC opaque PBR surfaces
    kind = lambda o: {(s.material.get('hy_kind', 'pbr') if s.material else 'pbr') for s in o.material_slots} or {'pbr'}
    recv = [o for o in C['STATIC'].all_objects if o.type == 'MESH' and not o.get('no_lightmap') and kind(o) <= {'pbr'} and len(o.data.polygons)]
    for o in recv:
        o.data.uv_layers.new(name='lm'); o.data.uv_layers.active = o.data.uv_layers['lm']
        o.data.uv_layers['UVMap'].active_render = True
    bpy.ops.object.select_all(action='DESELECT')
    for o in recv:
        o.select_set(True)
    bpy.context.view_layer.objects.active = recv[0]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin=q['margin'])            # island gap >= 2x bake margin (no padding bleed)
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in recv:
        o['lightmapped'] = True
    # coverage (texel use) for QA
    tot = 0.0
    for o in recv:
        a = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers['lm'].data.foreach_get('uv', a); a = a.reshape(-1, 2)
        for p in o.data.polygons:
            idx = list(p.loop_indices); v = a[idx]
            tot += 0.5 * abs(sum(v[i][0] * v[(i + 1) % len(v)][1] - v[(i + 1) % len(v)][0] * v[i][1] for i in range(len(v))))
    if tot < 0.2:   # atlas starved (usually thousands of tiny islands): name the worst offenders so they can be marked no_lightmap
        worst = sorted(recv, key=lambda o: -len(o.data.polygons))[:12]
        print(f'WARNING lightmap coverage {tot:.3f} < 0.2: mark small many-part objects no_lightmap. Most faces: ' + ', '.join(f'{o.name}({len(o.data.polygons)})' for o in worst), flush=True)
    # 3. thin glass must not block light in Cycles (refraction caustics are off): transparent + glossy mix for bakes/captures only
    thin = []
    for m in bpy.data.materials:
        if m.get('hy_kind') == 'glass' and m.get('hy_glass') == 'thin':
            nt = m.node_tree; outn = nt.nodes['Material Output']
            tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.02
            mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.08
            nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], outn.inputs[0])
            thin.append(m)
    for c in ('STATIC', 'DYNAMIC'):
        for o in bpy.data.collections[c].all_objects:
            o['hy_coll'] = c
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'work.blend'))   # bake / capture scene
    # 4. glTF export (STATIC + DYNAMIC; glass/liquid/emissive classes travel as material extras); plain Principled surfaces
    for m in thin:
        nt = m.node_tree; nt.links.new(nt.nodes['Principled BSDF'].outputs[0], nt.nodes['Material Output'].inputs[0])
    addon_utils.enable('io_scene_gltf2', default_set=True)
    bpy.ops.object.select_all(action='DESELECT')
    for c in ('STATIC', 'DYNAMIC'):
        for o in bpy.data.collections[c].all_objects:
            o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'env.glb'), export_format='GLB', use_selection=True, export_extras=True,
                              export_apply=False, export_lights=False, export_cameras=False, export_yup=True, export_texcoords=True,
                              export_normals=True, export_tangents=False, export_animations=False)
    # 5. scene metadata: lights, probes, colliders, bounds
    sc = bpy.context.scene
    lights = []
    for o in bpy.data.collections['LIGHTS'].all_objects:
        if o.type != 'LIGHT':
            continue
        L = o.data; M = o.matrix_world
        d = (M.to_3x3() @ __import__('mathutils').Vector((0, 0, -1))).normalized()
        rec = dict(name=o.name, type=L.type, pos=yup(M.translation), dir=yup(d), power=float(L.energy), color=[float(c) for c in L.color], shadow=L.use_shadow,
                   mode=o.get('hy_mode', 'mask'), states=list(o.get('states', [])) or None,
                   energy_by_state={k[7:]: float(o[k]) for k in o.keys() if k.startswith('energy_')})
        if L.type in ('POINT', 'SPOT'):
            rec['radius'] = L.shadow_soft_size
        if L.type == 'SPOT':
            rec['spot_angle'] = L.spot_size; rec['spot_blend'] = L.spot_blend
        if L.type == 'SUN':
            rec['angle'] = L.angle
        lights.append(rec)
    probes = []
    allb = np.array([[*(o.matrix_world @ __import__('mathutils').Vector(c))] for o in recv for c in o.bound_box])
    bmin, bmax = [float(x) for x in allb.min(0)], [float(x) for x in allb.max(0)]
    for o in bpy.data.collections['PROBES'].all_objects:
        p = o.matrix_world.translation
        b0 = [float(v) for v in o.get('box_min', bmin)]; b1 = [float(v) for v in o.get('box_max', bmax)]
        probes.append(dict(name=o.name, pos_blender=[float(v) for v in p], pos=yup(p), box_min=[b0[0], b0[2], -b1[1]], box_max=[b1[0], b1[2], -b0[1]]))
    if not probes:
        p = [(bmin[0] + bmax[0]) / 2, (bmin[1] + bmax[1]) / 2, bmin[2] + 1.4]
        probes.append(dict(name='auto', pos_blender=p, pos=yup(p), box_min=[bmin[0], bmin[2], -bmax[1]], box_max=[bmax[0], bmax[2], -bmin[1]]))
    colliders = []
    from mathutils import Vector
    for c in ('STATIC', 'DYNAMIC'):
        for o in bpy.data.collections[c].all_objects:
            if o.type != 'MESH' or not o.get('collide', False):
                continue
            bb = [Vector(v) for v in o.bound_box]; lo = Vector([min(v[i] for v in bb) for i in range(3)]); hi = Vector([max(v[i] for v in bb) for i in range(3)])
            M = o.matrix_world; ctr = M @ ((lo + hi) / 2); R = M.to_3x3()
            axes = [R.col[i].normalized() for i in range(3)]; half = [float((hi[i] - lo[i]) / 2 * R.col[i].length) for i in range(3)]
            colliders.append(dict(name=o.name, dynamic=(c == 'DYNAMIC'), center=yup(ctr), axes=[yup(a) for a in axes], half=half))
    dynamic = {o.name: dict(loc=[float(v) for v in o.matrix_world.translation], rot_deg=[math.degrees(a) for a in o.matrix_world.to_euler('XYZ')],
                            scale=[float(v) for v in o.matrix_world.to_scale()]) for o in bpy.data.collections['DYNAMIC'].all_objects if o.parent is None}
    states = sorted({s for l in lights for s in (l['states'] or [])} | {'default'})
    meta = dict(version=ENGINE_BAKE_VERSION, quality=q, receivers=[o.name for o in recv], lm_coverage=round(float(tot), 4), lights=lights, probes=probes,
                colliders=colliders, dynamic_rest_blender=dynamic, bounds_yup=dict(min=[bmin[0], bmin[2], -bmax[1]], max=[bmax[0], bmax[2], -bmin[1]]),
                bounds_blender=dict(min=list(bmin), max=list(bmax)), states=states)
    json.dump(meta, open(os.path.join(out, 'scene_meta.json'), 'w'), indent=1)
    cache.set('prepare', h)
    log_perf(os.path.join(out, 'perf.jsonl'), dict(stage='prepare', s=round(time.time() - t0, 2), receivers=len(recv), lm_coverage=round(float(tot), 4)))
    return h


# ====================================================================== state helpers
def state_lights(meta, state):
    """lights active in a state with their energy; mask lights get channels 0..2 (sorted by name)."""
    act = []
    for l in meta['lights']:
        if l['states'] and state not in l['states'] and state != 'default':
            continue
        if l['states'] and state == 'default' and 'default' not in l['states'] and len(meta['states']) > 1:
            continue
        e = l['energy_by_state'].get(state, l['power'])
        act.append(dict(l, energy=e))
    masks = sorted([l for l in act if l['mode'] == 'mask'], key=lambda l: l['name'])
    if len(masks) > 3:
        raise SystemExit(f'state {state}: {len(masks)} mask lights; max 3 (use mode="baked" or "realtime" for the rest)')
    for i, l in enumerate(masks):
        l['mask_channel'] = i
    return act


def open_work(env_dir, state, meta):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=os.path.join(env_dir, 'bake', 'work.blend'))
    sc = bpy.context.scene; sc.cycles.device = 'CPU'; sc.render.threads_mode = 'AUTO'
    act = {l['name']: l for l in state_lights(meta, state)}
    ws = sc.get('world_' + state)      # per-state sky (envkit.world_state): [r, g, b, strength]
    if ws is not None and sc.world and sc.world.node_tree:
        bg = sc.world.node_tree.nodes.get('Background'); bg.inputs[0].default_value = (ws[0], ws[1], ws[2], 1); bg.inputs[1].default_value = ws[3]
    LO = {o.name: o for o in bpy.data.collections['LIGHTS'].all_objects if o.type == 'LIGHT'}
    E0 = {n: (act[n]['energy'] if n in act else 0.0) for n in LO}
    S0 = {n: o.data.use_shadow for n, o in LO.items()}
    emis = []
    for m in bpy.data.materials:
        if m.get('hy_kind') == 'emit':
            e = m.node_tree.nodes.get('Emission'); sock = e.inputs[1] if e else m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
            on = (not m.get('states')) or state in list(m['states'])
            emis.append((sock, m['hy_strength'] if on else 0.0))
            sock.default_value = m['hy_strength'] if on else 0.0
    return sc, act, LO, E0, S0, emis


# ====================================================================== bakes
def stage_bakes(env_dir, state, q, prep_h, passes_req, force):
    import bpy
    meta = json.load(open(os.path.join(env_dir, 'bake', 'scene_meta.json')))
    out = os.path.join(env_dir, 'bake', state); os.makedirs(out, exist_ok=True)
    cache = Cache(os.path.join(out, 'cache.json'))
    act = state_lights(meta, state)
    masks = [l for l in act if l['mode'] == 'mask']
    passes = ['indirect', 'direct'] + [f"{l['name']}__{k}" for l in masks for k in ('sh', 'unsh')] + ['ao']
    if passes_req:
        passes = [p for p in passes if p in passes_req]
    todo = []
    for p in passes:
        h = hashlib.sha1(f'{prep_h}|{state}|{p}|{json.dumps(q, sort_keys=True)}'.encode()).hexdigest()
        f = os.path.join(out, f'raw_{p}.npy')
        if force or not cache.ok('bake:' + p, h, [f]):
            todo.append((p, h, f))
        else:
            print('bake', p, 'cached')
    if not todo:
        return
    sc, actd, LO, E0, S0, emis = open_work(env_dir, state, meta)
    for o in [o for o in bpy.data.collections['DYNAMIC'].objects if o is not None]:
        o.hide_render = True
    cy = sc.cycles
    recv = [bpy.data.objects[n] for n in meta['receivers']]
    ORIG = {o.name: [s.material for s in o.material_slots] for o in recv}
    WHITE = bpy.data.materials.new('BAKE_WHITE'); nt = WHITE.node_tree if WHITE.node_tree else None
    try:
        WHITE.use_nodes = True
    except Exception:
        pass
    pw = WHITE.node_tree.nodes.get('Principled BSDF')
    pw.inputs['Base Color'].default_value = (1, 1, 1, 1); pw.inputs['Roughness'].default_value = 1.0; pw.inputs['Metallic'].default_value = 0.0

    def override(on):
        for o in recv:
            for i, sl in enumerate(o.material_slots):
                sl.material = WHITE if on else ORIG[o.name][i]

    wbg = sc.world.node_tree.nodes.get('Background') if sc.world and sc.world.node_tree else None
    W0 = wbg.inputs[1].default_value if wbg else 0.0

    def lights_set(only=None, modes=('mask', 'baked'), shadows=True, emis_on=True):
        if wbg:      # world (sky) light is baked GI/direct; it must not contaminate per-light shadow masks
            wbg.inputs[1].default_value = 0.0 if only else W0
        for n, o in LO.items():
            a = actd.get(n)
            on = a is not None and (n == only if only else a['mode'] in modes)
            o.data.energy = E0[n] if on else 0.0
            o.data.use_shadow = S0[n] if shadows else False
        for e, s in emis:
            e.default_value = s if emis_on else 0.0

    def bake(name, size, spp, passf=None, btype='DIFFUSE'):
        img = bpy.data.images.new(name, size, size, float_buffer=True, alpha=False)
        mats = {s.material for o in recv for s in o.material_slots if s.material}
        for m in mats:
            nt = m.node_tree; nd = nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage'); nd.name = 'BAKE'; nd.image = img
            for n in nt.nodes:
                n.select = False
            nd.select = True; nt.nodes.active = nd
        bpy.ops.object.select_all(action='DESELECT')
        for o in recv:
            o.select_set(True)
        bpy.context.view_layer.objects.active = recv[0]
        for o in recv:
            o.data.uv_layers.active = o.data.uv_layers['lm']
        cy.samples = spp; cy.use_adaptive_sampling = False
        mg = 6 if size >= 2048 else 3
        sc.render.bake.margin = mg; sc.render.bake.margin_type = 'EXTEND'; sc.render.bake.use_clear = True
        t = time.time()
        if btype == 'AO':
            bpy.ops.object.bake(type='AO', margin=mg, use_clear=True, target='IMAGE_TEXTURES')
        else:
            bpy.ops.object.bake(type='DIFFUSE', pass_filter=passf, margin=mg, use_clear=True, target='IMAGE_TEXTURES')
        dt = time.time() - t
        a = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(a)
        return a.reshape(size, size, 4)[..., :3].copy(), dt   # row 0 = v 0 (three DataTexture flipY=false)

    for p, h, f in todo:
        rec = dict(stage='bake', state=state, pass_=p)
        if p == 'indirect':
            lights_set(); a, dt = bake(p, q['lm'], q['lm_spp'], {'INDIRECT'}); rec.update(size=q['lm'], spp=q['lm_spp'])
        elif p == 'direct':
            lights_set(modes=('baked',)); a, dt = bake(p, q['lm'], max(16, q['lm_spp'] // 2), {'DIRECT'}); rec.update(size=q['lm'])
        elif p == 'ao':
            sc.world.light_settings.distance = 0.6; a, dt = bake(p, q['ao'], q['ao_spp'], None, 'AO'); rec.update(size=q['ao'])
        else:
            light, k = p.rsplit('__', 1)
            override(True); lights_set(only=light, shadows=(k == 'sh'), emis_on=False)
            a, dt = bake(p, q['mask'], q['sh_spp'] if k == 'sh' else q['unsh_spp'], {'DIRECT'}); override(False)
            rec.update(size=q['mask'], material_override='white diffuse')
        np.save(f, a.astype(np.float16)); cache.set('bake:' + p, h)
        rec.update(s=round(dt, 2), mean=float(a.mean()), max=float(a.max()))
        log_perf(os.path.join(out, 'perf.jsonl'), rec)


# ====================================================================== export (runtime package)
def stage_export(env_dir, state, q):
    import cv2
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from oidn import denoise
    t0 = time.time()
    meta = json.load(open(os.path.join(env_dir, 'bake', 'scene_meta.json')))
    out = os.path.join(env_dir, 'bake', state); os.makedirs(os.path.join(out, 'previews'), exist_ok=True)
    ld = lambda n: np.load(os.path.join(out, f'raw_{n}.npy')).astype(np.float32)
    act = state_lights(meta, state); masks = [l for l in act if l['mode'] == 'mask']
    lm = denoise(ld('indirect'))
    if os.path.exists(os.path.join(out, 'raw_direct.npy')):
        d = ld('direct')
        if d.max() > 1e-6:
            lm = lm + denoise(d)
    LS = lm.shape[0]
    # glTF stores v' = 1 - v (GLTFLoader keeps it): rows are written top-down so a flipY=false DataTexture matches TEXCOORD_1
    np.flipud(np.concatenate([lm, np.ones((LS, LS, 1), np.float32)], -1)).astype(np.float16).tofile(os.path.join(out, 'lightmap.f16.bin'))
    SS = q['mask']
    sm = np.zeros((SS, SS, 4), np.uint8); sm[..., :3] = 255
    for l in masks:
        sh, un = denoise(ld(l['name'] + '__sh')).mean(-1), denoise(ld(l['name'] + '__unsh')).mean(-1)
        m = np.where(un > 1e-6, np.clip(sh / np.maximum(un, 1e-9), 0, 1), 0.0)       # unlit texels -> 0 (never leak)
        sm[..., l['mask_channel']] = np.round(m * 255)
    ao = denoise(ld('ao')).mean(-1)
    if ao.shape[0] != SS:
        ao = cv2.resize(ao, (SS, SS), interpolation=cv2.INTER_LINEAR)
    sm[..., 3] = np.round(np.clip(ao, 0, 1) * 255)
    np.ascontiguousarray(np.flipud(sm)).tofile(os.path.join(out, 'mask.u8.bin'))
    tm = lambda x: np.clip((x / (1 + x)) ** (1 / 2.2) * 255, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(out, 'previews', 'lightmap.png'), cv2.cvtColor(tm(np.flipud(lm) * 4), cv2.COLOR_RGB2BGR))
    cv2.imwrite(os.path.join(out, 'previews', 'mask_rgba.png'), np.hstack([np.flipud(sm[..., i]) for i in range(4)]))
    bm = dict(state=state, lm_size=LS, mask_size=SS, lm_units='DIFFUSE bake without COLOR; three lightMapIntensity = pi',
              mask_channels={str(l['mask_channel']): l['name'] for l in masks}, mask_alpha='AO 0.6 m', lights=act)
    json.dump(bm, open(os.path.join(out, 'bake_meta.json'), 'w'), indent=1)
    log_perf(os.path.join(out, 'perf.jsonl'), dict(stage='export', state=state, s=round(time.time() - t0, 2)))


# ====================================================================== reflection captures
def stage_pano(env_dir, state, q, prep_h, force):
    import bpy, OpenEXR
    meta = json.load(open(os.path.join(env_dir, 'bake', 'scene_meta.json')))
    out = os.path.join(env_dir, 'bake', state); os.makedirs(out, exist_ok=True)
    cache = Cache(os.path.join(out, 'cache.json'))
    todo = []
    for pr in meta['probes']:
        h = hashlib.sha1(f'{prep_h}|{state}|pano|{pr}|{q["pano"]}|{q["pano_spp"]}'.encode()).hexdigest()
        f = os.path.join(out, f'pano_{pr["name"]}.f16.bin')
        if force or not cache.ok('pano:' + pr['name'], h, [f]):
            todo.append((pr, h, f))
    if not todo:
        print('pano cached'); return
    sc, act, LO, E0, S0, emis = open_work(env_dir, state, meta)
    for n, o in LO.items():
        o.data.energy = E0[n]
    cy = sc.cycles
    cd = bpy.data.cameras.new('Pano'); cd.type = 'PANO'
    try:
        cd.panorama_type = 'EQUIRECTANGULAR'
    except Exception:
        cd.cycles.panorama_type = 'EQUIRECTANGULAR'
    cam = bpy.data.objects.new('Pano', cd); sc.collection.objects.link(cam); sc.camera = cam
    W, H = q['pano']
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    cy.samples = q['pano_spp']; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.01; cy.use_denoising = True
    sc.render.use_compositing = False
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
    sc.view_settings.view_transform = 'Standard'
    for pr, h, f in todo:
        cam.location = pr['pos_blender']; cam.rotation_euler = (math.radians(90), 0, math.radians(-90))   # centre = +X, right = -Y (three equirect)
        exr = os.path.join(out, f'pano_{pr["name"]}.exr'); sc.render.filepath = exr
        t = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t
        ch = OpenEXR.File(exr).parts[0].channels
        a = ch['RGBA'].pixels[..., :3] if 'RGBA' in ch else (ch['RGB'].pixels if 'RGB' in ch else np.stack([ch[c].pixels for c in 'RGB'], -1))
        a = np.flipud(np.nan_to_num(a.astype(np.float32)))
        np.concatenate([a, np.ones((H, W, 1), np.float32)], -1).astype(np.float16).tofile(f)
        cache.set('pano:' + pr['name'], h)
        log_perf(os.path.join(out, 'perf.jsonl'), dict(stage='pano', state=state, probe=pr['name'], w=W, h=H, spp=q['pano_spp'], s=round(dt, 2)))


# ====================================================================== visibility volume (dynamic objects / characters)
def stage_visvol(env_dir, state, q, prep_h, force):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    meta = json.load(open(os.path.join(env_dir, 'bake', 'scene_meta.json')))
    out = os.path.join(env_dir, 'bake', state); cache = Cache(os.path.join(out, 'cache.json'))
    _vb = os.path.join(env_dir, 'vv_box.json'); _vbs = open(_vb).read() if os.path.exists(_vb) else ''
    h = hashlib.sha1(f'{prep_h}|{state}|visvol|{q["vv_cell"]}|{q["vv_rays"]}{"|" + _vbs if _vbs else ""}'.encode()).hexdigest()
    f = os.path.join(out, 'visvol.u8.bin')
    if not force and cache.ok('visvol', h, [f]):
        print('visvol cached'); return
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=os.path.join(env_dir, 'bake', 'work.blend'))
    dg = bpy.context.evaluated_depsgraph_get()
    verts, polys = [], []
    for o in bpy.data.collections['STATIC'].all_objects:
        if o.type != 'MESH':
            continue
        ks = {(s.material.get('hy_kind', 'pbr') if s.material else 'pbr') for s in o.material_slots}
        if ks and ks <= {'glass', 'liquid'}:
            continue
        me = o.evaluated_get(dg).to_mesh(); M = o.matrix_world; b = len(verts)
        verts += [M @ v.co for v in me.vertices]; polys += [[b + i for i in p.vertices] for p in me.polygons]
        o.evaluated_get(dg).to_mesh_clear()
    bvh = BVHTree.FromPolygons(verts, polys)
    act = state_lights(meta, state); masks = [l for l in act if l['mode'] == 'mask']
    bmin = np.array(meta['bounds_blender']['min']) - 0.1; bmax = np.array(meta['bounds_blender']['max']) + 0.1
    vb = os.path.join(env_dir, 'vv_box.json')      # optional explicit volume [xmin, xmax, ymin, ymax, zmin, zmax] (Blender): large / open sets (video_009)
    if os.path.exists(vb):
        b = json.load(open(vb)); bmin = np.array([b[0], b[2], b[4]], float); bmax = np.array([b[1], b[3], b[5]], float)
    cell = q['vv_cell']; n = np.maximum(2, np.ceil((bmax - bmin) / cell).astype(int) + 1)
    R = q['vv_rays']
    gold = math.pi * (3 - math.sqrt(5))
    sphere = [Vector((math.cos(gold * i) * math.sqrt(1 - (1 - 2 * (i + .5) / R) ** 2), math.sin(gold * i) * math.sqrt(1 - (1 - 2 * (i + .5) / R) ** 2), 1 - 2 * (i + .5) / R)) for i in range(R)]
    vol = np.full((n[2], n[1], n[0], 4), 255, np.uint8)          # z, y, x (Blender axes), RGBA
    zy = lambda v: Vector((v[0], -v[2], v[1]))                   # three Y-up -> Blender
    for l in masks:
        ch = l['mask_channel']; lp = zy(l['pos']); rad = l.get('radius', 0.05)
        sun = l['type'] == 'SUN'; ld = -zy(l['dir'])
        for k in range(n[2]):
            for j in range(n[1]):
                for i in range(n[0]):
                    p = Vector((bmin[0] + i * cell, bmin[1] + j * cell, bmin[2] + k * cell)); vis = 0
                    for s in sphere:
                        if sun:
                            d = (ld + s * 0.02).normalized(); dist = 1e4
                        else:
                            tgt = lp + s * rad; d = tgt - p; dist = d.length; d.normalize()
                        hit = bvh.ray_cast(p + d * 0.02, d, dist - 0.03)
                        vis += hit[0] is None
                    vol[k, j, i, ch] = round(255 * vis / R)
    vol.tofile(f)
    vm = dict(dims_xyz_blender=[int(x) for x in n], min_blender=list(map(float, bmin)), cell=cell, rays=R,
              channels={str(l['mask_channel']): l['name'] for l in masks}, layout='uint8 [z][y][x][rgba], Blender axes')
    json.dump(vm, open(os.path.join(out, 'visvol_meta.json'), 'w'), indent=1)
    cache.set('visvol', h)
    log_perf(os.path.join(out, 'perf.jsonl'), dict(stage='visvol', state=state, dims=vm['dims_xyz_blender'], s=round(time.time() - t0, 2)))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('env_dir'); ap.add_argument('--state', default='default'); ap.add_argument('--quality', default='final', choices=list(QUALITY))
    ap.add_argument('--stage', default='all'); ap.add_argument('--force', action='store_true')
    ap.add_argument('--vv-cell', type=float, default=None, help='override the visibility-volume cell (m) for large sets without changing the prepare hash')
    a = ap.parse_args()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    q = QUALITY[a.quality]; env = os.path.abspath(a.env_dir)
    st = a.stage
    prep_h = stage_prepare(env, q, a.force and st == 'prepare')   # cheap when cached (content hash only)
    if st in ('all', 'bakes') or st.startswith('bake:'):
        stage_bakes(env, a.state, q, prep_h, st[5:].split(',') if st.startswith('bake:') else None, a.force)
    if st in ('all', 'export'):
        stage_export(env, a.state, q)
    if st in ('all', 'pano'):
        stage_pano(env, a.state, q, prep_h, a.force)
    if st in ('all', 'visvol'):
        stage_visvol(env, a.state, dict(q, vv_cell=a.vv_cell) if a.vv_cell else q, prep_h, a.force)
