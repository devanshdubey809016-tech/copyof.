
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.getcwd())          # project folder
PIPE = _os.path.dirname(_os.path.abspath(__file__))
_sys.path.insert(0, PIPE)
import cv2, numpy as np, glob, os
def down(im, f):
    h, w = im.shape[:2]; a = im[..., 3:4].astype(np.float32) / 255.0
    pm = np.dstack([im[..., :3].astype(np.float32) * a, a * 255])
    s = cv2.resize(pm, (max(1, w // f), max(1, h // f)), interpolation=cv2.INTER_AREA)
    al = s[..., 3:4] / 255.0
    rgb = np.where(al > 1e-3, s[..., :3] / np.maximum(al, 1e-3), 0)
    return np.dstack([np.clip(rgb, 0, 255), s[..., 3:4]]).astype(np.uint8)
def make_lods(d):
    q = d + '_q'; os.makedirs(q, exist_ok=True)
    for f in sorted(glob.glob(d + '/*.png')):
        cv2.imwrite(q + '/' + os.path.basename(f), down(cv2.imread(f, cv2.IMREAD_UNCHANGED), 4))
    cv2.imwrite(d + '_far.png', down(cv2.imread(d + '/0001.png', cv2.IMREAD_UNCHANGED), 8))
def texture_lods(root):
    """*_1k.jpg -> *_m2.jpg (256 px) and *_m4.jpg (64 px), used by texmat()'s distance LOD."""
    n = 0
    for p in glob.glob(os.path.join(root, '**', '*_1k.jpg'), recursive=True):
        im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
        for lv, sz in (('m2', 256), ('m4', 64)):
            q = p.replace('_1k.jpg', f'_{lv}.jpg')
            if not os.path.exists(q): cv2.imwrite(q, cv2.resize(im, (sz, sz), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 95]); n += 1
    return n

if __name__ == '__main__':
    import sys
    a = sys.argv[1:]
    if a and a[0] == '--textures': print('texture LODs written:', texture_lods(a[1]))
    else:
        for d in a: make_lods(d)   # sprite strip dirs -> *_q (1/4 res sequence) + *_far.png (1/8 still)
