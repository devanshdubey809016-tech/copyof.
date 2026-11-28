"""Pipeline A stage 3: OIDN 2.5 denoise (library shipped with Blender) using albedo+normal guides, then the shared
AgX tone curve (exact port of three.js r170 AgXToneMapping) and sRGB encode -> 8-bit PNG.  Usage: post_blender.py IN OUT"""
import sys, os, glob, json, time, ctypes
import numpy as np, OpenEXR, cv2
IN, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
LIB = '/usr/local/lib/python3.13/dist-packages/bpy/lib/'
ctypes.CDLL(LIB + 'libtbb.so.12', mode=ctypes.RTLD_GLOBAL)
oidn = ctypes.CDLL(LIB + 'libOpenImageDenoise.so.2', mode=ctypes.RTLD_GLOBAL)
V = ctypes.c_void_p
oidn.oidnNewDevice.restype = V; oidn.oidnNewFilter.restype = V; oidn.oidnNewFilter.argtypes = [V, ctypes.c_char_p]
oidn.oidnCommitDevice.argtypes = [V]; oidn.oidnCommitFilter.argtypes = [V]; oidn.oidnExecuteFilter.argtypes = [V]
oidn.oidnSetSharedFilterImage.argtypes = [V, ctypes.c_char_p, V, ctypes.c_int, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t]
oidn.oidnSetFilterBool.argtypes = [V, ctypes.c_char_p, ctypes.c_bool]
oidn.oidnGetDeviceError.argtypes = [V, ctypes.POINTER(ctypes.c_char_p)]
dev = oidn.oidnNewDevice(1); oidn.oidnCommitDevice(dev)   # 1 = CPU
FLOAT3 = 3

def denoise(color, albedo, normal):
    h, w = color.shape[:2]; out = np.empty_like(color)
    f = oidn.oidnNewFilter(dev, b'RT')
    for name, a in ((b'color', color), (b'albedo', albedo), (b'normal', normal), (b'output', out)):
        oidn.oidnSetSharedFilterImage(f, name, a.ctypes.data, FLOAT3, w, h, 0, 12, w * 12)
    oidn.oidnSetFilterBool(f, b'hdr', True); oidn.oidnCommitFilter(f); oidn.oidnExecuteFilter(f)
    err = ctypes.c_char_p(); code = oidn.oidnGetDeviceError(dev, ctypes.byref(err))
    if code: raise RuntimeError(err.value)
    return out

# three.js r170 AgX (GLSL mat3 constructors are column-major -> transpose for numpy row-major)
M_IN = np.array([[0.856627153315983, 0.137318972929847, 0.11189821299995], [0.0951212405381588, 0.761241990602591, 0.0767994186031903], [0.0482516061458583, 0.101439036467562, 0.811302368396859]]).T
M_OUT = np.array([[1.1271005818144368, -0.1413297634984383, -0.14132976349843826], [-0.11060664309660323, 1.157823702216272, -0.11060664309660294], [-0.016493938717834573, -0.016493938717834257, 1.2519364065950405]]).T
S2R = np.array([[0.6274, 0.0691, 0.0164], [0.3293, 0.9195, 0.0880], [0.0433, 0.0113, 0.8956]]).T
R2S = np.array([[1.6605, -0.1246, -0.0182], [-0.5876, 1.1329, -0.1006], [-0.0728, -0.0083, 1.1187]]).T
def agx(c):
    c = c @ S2R.T; c = c @ M_IN.T
    c = np.log2(np.maximum(c, 1e-10)); c = np.clip((c + 12.47393) / (4.026069 + 12.47393), 0, 1)
    x2 = c * c; x4 = x2 * x2
    c = 15.5 * x4 * x2 - 40.14 * x4 * c + 31.96 * x4 - 6.868 * x2 * c + 0.4298 * x2 + 0.1191 * c - 0.00232
    c = c @ M_OUT.T; c = np.maximum(c, 0) ** 2.2; c = c @ R2S.T
    return np.clip(c, 0, 1)
def srgb(c): return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)

LOG = open(os.path.join(OUT, 'post_frames.jsonl'), 'w')
for p in sorted(glob.glob(os.path.join(IN, '*.exr'))):
    t0 = time.time()
    f = OpenEXR.File(p); parts = {}
    for pt in f.parts:
        chs = pt.channels
        parts[pt.name().split('.', 1)[1]] = list(chs.values())[0].pixels if len(chs) == 1 else np.dstack([chs[k].pixels for k in sorted(chs)])
    col = np.ascontiguousarray(parts['Combined'][..., :3], np.float32)
    alb = np.clip(parts['Diffuse Color'][..., :3] + parts['Glossy Color'][..., :3] + parts['Transmission Color'][..., :3], 0, 1).astype(np.float32)
    nrm = np.ascontiguousarray(parts['Normal'][..., :3], np.float32); alb = np.ascontiguousarray(alb)
    t1 = time.time()
    den = denoise(col, alb, nrm)
    t2 = time.time()
    img = (srgb(agx(den)) * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(os.path.join(OUT, os.path.basename(p)[:-4] + '.png'), img[..., ::-1])
    t3 = time.time()
    LOG.write(json.dumps(dict(frame=os.path.basename(p), read=t1 - t0, denoise=t2 - t1, tonemap_write=t3 - t2)) + '\n'); LOG.flush()
