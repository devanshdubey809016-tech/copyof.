"""Stage B2: Cycles bakes on hybrid_bake.blend (all into the shared 'lm' atlas).
Passes:
  indirect   DIFFUSE {INDIRECT}, all lights + emissive window   -> GI / bounce light incl. caustics (OIDN denoised)
  emitdirect DIFFUSE {DIRECT}, lights off, emissive window on   -> direct light from the glowing night window (Three.js emissives do not emit)
  <light>_sh / <light>_unsh  DIFFUSE {DIRECT}, single light, shadows on / off  -> soft area-light shadow mask = sh / unsh
Usage: python3 bake.py ASSET_DIR pass[,pass...]"""
import sys, os, json, time, ctypes, glob
import numpy as np, bpy
ASSETS = sys.argv[1]; PASSES = sys.argv[2].split(',')
bpy.ops.wm.open_mainfile(filepath=os.path.join(ASSETS, 'hybrid_bake.blend'))
sc = bpy.context.scene; cy = sc.cycles
cy.device = 'CPU'; sc.render.threads_mode = 'AUTO'
LIGHTS = {o.name: o for o in sc.objects if o.type == 'LIGHT'}
E0 = {n: o.data.energy for n, o in LIGHTS.items()}; S0 = {n: o.data.use_shadow for n, o in LIGHTS.items()}
night = bpy.data.materials['night'].node_tree.nodes['Emission']; NIGHT0 = night.inputs[1].default_value
bpy.data.objects['lamp_bulb'].hide_render = True       # the bulb's light is the lamp point light (no double counting)
recv = [o for o in sc.objects if o.type == 'MESH' and 'lm' in o.data.uv_layers]
mats = {s.material for o in recv for s in o.material_slots if s.material}
ORIG_MATS = {o.name: [s.material for s in o.material_slots] for o in recv}
WHITE = bpy.data.materials.new('BAKE_WHITE'); WHITE.use_nodes = True
_p = WHITE.node_tree.nodes['Principled BSDF']; _p.inputs['Base Color'].default_value = (1, 1, 1, 1); _p.inputs['Roughness'].default_value = 1.0; _p.inputs['Metallic'].default_value = 0.0
def material_override(on):
    # shadow masks must be geometric visibility, independent of the receiver's material (metals have no diffuse response)
    global mats
    for o in recv:
        for i, sl in enumerate(o.material_slots): sl.material = WHITE if on else ORIG_MATS[o.name][i]
    mats = {WHITE} if on else {m for ms in ORIG_MATS.values() for m in ms if m}

def setup(only=None, shadows=True, night_on=True):
    for n, o in LIGHTS.items():
        o.data.energy = E0[n] if (only is None or n == only) else 0.0
        o.data.use_shadow = S0[n] if shadows else False
    night.inputs[1].default_value = NIGHT0 if night_on else 0.0

def bake(name, size, samples, passf, btype='DIFFUSE'):
    img = bpy.data.images.new(name, size, size, float_buffer=True, alpha=False)
    for m in mats:
        nt = m.node_tree; nd = nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage'); nd.name = 'BAKE'; nd.image = img
        for n in nt.nodes: n.select = False
        nd.select = True; nt.nodes.active = nd
    bpy.ops.object.select_all(action='DESELECT')
    for o in recv: o.select_set(True)
    bpy.context.view_layer.objects.active = recv[0]
    cy.samples = samples; cy.use_adaptive_sampling = False
    sc.render.bake.margin = 6 if size >= 2048 else 3; sc.render.bake.margin_type = 'EXTEND'; sc.render.bake.use_clear = True
    t = time.time()
    if btype == 'AO': bpy.ops.object.bake(type='AO', margin=sc.render.bake.margin, use_clear=True, target='IMAGE_TEXTURES')
    else: bpy.ops.object.bake(type='DIFFUSE', pass_filter=passf, margin=sc.render.bake.margin, use_clear=True, target='IMAGE_TEXTURES')
    dt = time.time() - t
    a = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(a)
    return a.reshape(size, size, 4)[..., :3].copy(), dt   # row 0 = v 0 (bottom), as Three.js DataTexture with flipY=false

def oidn_denoise(c):
    LIB = '/usr/local/lib/python3.13/dist-packages/bpy/lib/'
    ctypes.CDLL(LIB + 'libtbb.so.12', mode=ctypes.RTLD_GLOBAL); oidn = ctypes.CDLL(LIB + 'libOpenImageDenoise.so.2', mode=ctypes.RTLD_GLOBAL)
    V = ctypes.c_void_p
    oidn.oidnNewDevice.restype = V; oidn.oidnNewFilter.restype = V; oidn.oidnNewFilter.argtypes = [V, ctypes.c_char_p]
    oidn.oidnCommitDevice.argtypes = [V]; oidn.oidnCommitFilter.argtypes = [V]; oidn.oidnExecuteFilter.argtypes = [V]
    oidn.oidnSetSharedFilterImage.argtypes = [V, ctypes.c_char_p, V, ctypes.c_int, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t]
    oidn.oidnSetFilterBool.argtypes = [V, ctypes.c_char_p, ctypes.c_bool]; oidn.oidnGetDeviceError.argtypes = [V, ctypes.POINTER(ctypes.c_char_p)]
    dev = oidn.oidnNewDevice(1); oidn.oidnCommitDevice(dev)
    c = np.ascontiguousarray(c, np.float32); h, w = c.shape[:2]; out = np.empty_like(c)
    f = oidn.oidnNewFilter(dev, b'RT')
    for nm, arr in ((b'color', c), (b'output', out)): oidn.oidnSetSharedFilterImage(f, nm, arr.ctypes.data, 3, w, h, 0, 12, w * 12)
    oidn.oidnSetFilterBool(f, b'hdr', True); oidn.oidnCommitFilter(f); oidn.oidnExecuteFilter(f)
    err = ctypes.c_char_p()
    if oidn.oidnGetDeviceError(dev, ctypes.byref(err)): raise RuntimeError(err.value)
    return out

LOGP = os.path.join(ASSETS, 'bake_log.jsonl'); log = open(LOGP, 'a')
for spec in PASSES:
    p, size, spp = (spec.split(':') + ['', ''])[:3]; size = int(size or 1024); spp = int(spp or 16)
    rec = dict(pass_=p, size=size, spp=spp)
    if p == 'indirect':
        setup(); a, dt = bake(p, size, spp, {'INDIRECT'}); t = time.time(); d = oidn_denoise(a); rec['denoise_s'] = round(time.time() - t, 2)
        np.save(os.path.join(ASSETS, 'raw_indirect.npy'), a.astype(np.float16)); np.save(os.path.join(ASSETS, 'den_indirect.npy'), d.astype(np.float16))
    elif p == 'ao':   # geometric ambient occlusion (0.6 m), used for specular (reflection) occlusion in Three.js
        sc.world.light_settings.distance = 0.6; a, dt = bake(p, size, spp, set(), 'AO'); np.save(os.path.join(ASSETS, 'raw_ao.npy'), a.astype(np.float16))
    elif p == 'emitdirect':
        setup(only='__none__'); a, dt = bake(p, 1024, 48, {'DIRECT'}); np.save(os.path.join(ASSETS, 'raw_emitdirect.npy'), a.astype(np.float16))
    else:
        light, kind = p.rsplit('_', 1)
        material_override(True)
        setup(only=light, shadows=(kind == 'sh'), night_on=False); a, dt = bake(p, size, spp, {'DIRECT'})
        material_override(False); rec['material_override'] = 'white diffuse'
        np.save(os.path.join(ASSETS, f'raw_{p}.npy'), a.astype(np.float16))
    rec.update(bake_s=round(dt, 2), mean=float(a.mean()), max=float(a.max())); log.write(json.dumps(rec) + '\n'); log.flush(); print(json.dumps(rec), flush=True)
