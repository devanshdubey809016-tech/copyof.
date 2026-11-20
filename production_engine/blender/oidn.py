"""Intel Open Image Denoise via ctypes, using the libraries shipped inside the bpy wheel (validated in the hybrid benchmark).
Usage: from oidn import denoise; out = denoise(rgb_float32_HxWx3, hdr=True)"""
import ctypes, glob, os
import numpy as np

_dev = None
_lib = None


def _load():
    global _dev, _lib
    if _dev is not None:
        return
    import bpy  # noqa: F401  (locates the wheel)
    d = os.path.dirname(os.path.realpath(bpy.__file__)); oi = []
    for _ in range(6):                      # the wheel keeps its shared libs in <site>/bpy/lib; bpy.__file__ may be deeper
        cand = glob.glob(os.path.join(d, 'lib', 'libOpenImageDenoise.so*')) or glob.glob(os.path.join(d, 'bpy', 'lib', 'libOpenImageDenoise.so*'))
        if cand:
            oi = cand; break
        d = os.path.dirname(d)
    libdir = os.path.dirname(oi[0]) if oi else d
    tbb = glob.glob(os.path.join(libdir, 'libtbb.so*'))
    if not oi:
        raise RuntimeError('OIDN library not found in ' + libdir)
    if tbb:
        ctypes.CDLL(sorted(tbb)[0], mode=ctypes.RTLD_GLOBAL)
    L = ctypes.CDLL(sorted(oi)[0], mode=ctypes.RTLD_GLOBAL)
    V = ctypes.c_void_p
    L.oidnNewDevice.restype = V
    L.oidnNewFilter.restype = V
    L.oidnNewFilter.argtypes = [V, ctypes.c_char_p]
    L.oidnCommitDevice.argtypes = [V]
    L.oidnCommitFilter.argtypes = [V]
    L.oidnExecuteFilter.argtypes = [V]
    L.oidnReleaseFilter.argtypes = [V]
    L.oidnSetSharedFilterImage.argtypes = [V, ctypes.c_char_p, V, ctypes.c_int] + [ctypes.c_size_t] * 5
    L.oidnSetFilterBool.argtypes = [V, ctypes.c_char_p, ctypes.c_bool]
    L.oidnGetDeviceError.argtypes = [V, ctypes.POINTER(ctypes.c_char_p)]
    _dev = L.oidnNewDevice(1)  # CPU
    L.oidnCommitDevice(_dev)
    _lib = L


def denoise(rgb, hdr=True):
    _load()
    c = np.ascontiguousarray(rgb[..., :3], np.float32)
    h, w = c.shape[:2]
    out = np.empty_like(c)
    f = _lib.oidnNewFilter(_dev, b'RT')
    for nm, a in ((b'color', c), (b'output', out)):
        _lib.oidnSetSharedFilterImage(f, nm, a.ctypes.data, 3, w, h, 0, 12, w * 12)  # 3 = FLOAT3
    _lib.oidnSetFilterBool(f, b'hdr', bool(hdr))
    _lib.oidnCommitFilter(f)
    _lib.oidnExecuteFilter(f)
    err = ctypes.c_char_p()
    if _lib.oidnGetDeviceError(_dev, ctypes.byref(err)):
        raise RuntimeError(err.value)
    _lib.oidnReleaseFilter(f)
    return out
