"""Stage B4: turn the raw Cycles bakes into Three.js runtime assets.
  lightmap_rgba.f16.bin   = OIDN(indirect) + OIDN(emitdirect)        (1024^2, linear HDR, irradiance-style: out = albedo * value)
  shadowmask_rgba.u8.bin  = R: moon visibility, G: lamp visibility   (2048^2, soft area-light shadows = OIDN(sh) / OIDN(unsh))
  dbg_moon_unsh_rgba.f16.bin (units validation), previews/*.png
Usage: python3 export_assets.py ASSET_DIR"""
import sys, os, json, time, ctypes
import numpy as np, cv2
A = sys.argv[1]; T0 = time.time(); os.makedirs(os.path.join(A, 'previews'), exist_ok=True)
LIB = '/usr/local/lib/python3.13/dist-packages/bpy/lib/'
ctypes.CDLL(LIB + 'libtbb.so.12', mode=ctypes.RTLD_GLOBAL); oidn = ctypes.CDLL(LIB + 'libOpenImageDenoise.so.2', mode=ctypes.RTLD_GLOBAL)
V = ctypes.c_void_p
oidn.oidnNewDevice.restype = V; oidn.oidnNewFilter.restype = V; oidn.oidnNewFilter.argtypes = [V, ctypes.c_char_p]
oidn.oidnCommitDevice.argtypes = [V]; oidn.oidnCommitFilter.argtypes = [V]; oidn.oidnExecuteFilter.argtypes = [V]
oidn.oidnSetSharedFilterImage.argtypes = [V, ctypes.c_char_p, V, ctypes.c_int, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t]
oidn.oidnSetFilterBool.argtypes = [V, ctypes.c_char_p, ctypes.c_bool]
dev = oidn.oidnNewDevice(1); oidn.oidnCommitDevice(dev)
def den(c):
    c = np.ascontiguousarray(c, np.float32); h, w = c.shape[:2]; out = np.empty_like(c); f = oidn.oidnNewFilter(dev, b'RT')
    for nm, a in ((b'color', c), (b'output', out)): oidn.oidnSetSharedFilterImage(f, nm, a.ctypes.data, 3, w, h, 0, 12, w * 12)
    oidn.oidnSetFilterBool(f, b'hdr', True); oidn.oidnCommitFilter(f); oidn.oidnExecuteFilter(f); return out
ld = lambda n: np.load(os.path.join(A, n)).astype(np.float32)
log = {}
t = time.time()
lm = ld('den_indirect.npy') + den(ld('raw_emitdirect.npy'))
log['lightmap_s'] = round(time.time() - t, 2)
LS = lm.shape[0]; rgba = np.concatenate([lm, np.ones((LS, LS, 1), np.float32)], -1).astype(np.float16); rgba.tofile(os.path.join(A, 'lightmap_rgba.f16.bin'))
def mask(light, size):
    sh, un = den(ld(f'raw_{light}_sh.npy')), den(ld(f'raw_{light}_unsh.npy'))
    ls, lu = sh.mean(-1), un.mean(-1); m = np.where(lu > 1e-6, np.clip(ls / np.maximum(lu, 1e-9), 0, 1), 0.0)   # unlit texels: 0 (never leak)
    if m.shape[0] != size: m = cv2.resize(m, (size, size), interpolation=cv2.INTER_LINEAR)
    return m, un
t = time.time()
SS = 2048
mm, moon_un = mask('moon', SS); lm_mask, _ = mask('lamp', SS)
sm = np.zeros((SS, SS, 4), np.uint8); sm[..., 0] = np.round(mm * 255); sm[..., 1] = np.round(lm_mask * 255); sm[..., 3] = 255
if os.path.exists(os.path.join(A, 'raw_ao.npy')):   # B: baked AO (denoised) for reflection occlusion
    ao = den(ld('raw_ao.npy')).mean(-1); ao = cv2.resize(ao, (SS, SS), interpolation=cv2.INTER_LINEAR) if ao.shape[0] != SS else ao; sm[..., 2] = np.round(np.clip(ao, 0, 1) * 255)
else: sm[..., 2] = 255
sm.tofile(os.path.join(A, 'shadowmask_rgba.u8.bin')); log['shadowmask_s'] = round(time.time() - t, 2)
dbg = cv2.resize(moon_un, (LS, LS), interpolation=cv2.INTER_AREA)
np.concatenate([dbg, np.ones((LS, LS, 1), np.float32)], -1).astype(np.float16).tofile(os.path.join(A, 'dbg_moon_unsh_rgba.f16.bin'))
json.dump(dict(lm_size=LS, sm_size=SS, lm_units='diffuse light without albedo (Cycles DIFFUSE bake, no COLOR); Three.js lightMapIntensity = pi',
               sm_channels={'R': 'moon', 'G': 'lamp', 'B': 'ambient occlusion 0.6 m (specular occlusion)'}), open(os.path.join(A, 'bake_meta.json'), 'w'), indent=1)
# previews (flipped so v=1 is at the top)
tm = lambda x: np.clip((x / (1 + x)) ** (1 / 2.2) * 255, 0, 255).astype(np.uint8)
cv2.imwrite(os.path.join(A, 'previews', 'lightmap_indirect.png'), cv2.cvtColor(tm(np.flipud(lm) * 4), cv2.COLOR_RGB2BGR))
cv2.imwrite(os.path.join(A, 'previews', 'lightmap_indirect_raw_vs_denoised.png'), np.hstack([cv2.cvtColor(tm(np.flipud(ld('raw_indirect.npy')) * 4), cv2.COLOR_RGB2BGR), cv2.cvtColor(tm(np.flipud(ld('den_indirect.npy')) * 4), cv2.COLOR_RGB2BGR)]))
cv2.imwrite(os.path.join(A, 'previews', 'shadowmask_moon_lamp_ao.png'), np.hstack([np.flipud(sm[..., 0]), np.flipud(sm[..., 1]), np.flipud(sm[..., 2])]))
log['total_s'] = round(time.time() - T0, 2); json.dump(log, open(os.path.join(A, 'export_assets.log.json'), 'w')); print(json.dumps(log))
