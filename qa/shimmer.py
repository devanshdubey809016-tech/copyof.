#!/usr/bin/env python3
"""Shimmer / flicker of the static world (not animation).
  python3 tools/shimmer.py FRAMES_DIR_or_MP4 [--every K] [--map out.jpg]
Frame t+1 is warped back onto t with dense optical flow (DIS). Only pixels whose forward/backward flow agree
(<0.6 px) and whose residual is small enough to be the same surface (<40/255) are used, so moving characters,
occlusions and cuts drop out. What remains is how much the SAME surface changes brightness between frames:
texture aliasing, denoiser crawl, noise.  shimmer = % of those pixels changing by more than 6/255.
"""
import sys, os, glob, subprocess
import numpy as np, cv2

W, H = 360, 640
TH = float(os.environ.get("TH", 6))


def frames(src):
    if os.path.isdir(src):
        for p in sorted(glob.glob(os.path.join(src, '*.png'))):
            yield cv2.resize(cv2.imread(p, cv2.IMREAD_GRAYSCALE), (W, H), interpolation=cv2.INTER_AREA)
    else:
        pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-nostdin', '-i', src, '-vf', f'scale={W}:{H}:flags=area', '-f', 'rawvideo',
                               '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE)
        while True:
            b = pr.stdout.read(W * H)
            if len(b) < W * H: break
            yield np.frombuffer(b, np.uint8).reshape(H, W).copy()


GX, GY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
DIS = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)


def pair(a, b):
    fw = DIS.calc(a, b, None); bw = DIS.calc(b, a, None)
    mx, my = GX + fw[..., 0], GY + fw[..., 1]
    bwx = cv2.remap(bw[..., 0], mx, my, cv2.INTER_LINEAR); bwy = cv2.remap(bw[..., 1], mx, my, cv2.INTER_LINEAR)
    ok = (np.hypot(fw[..., 0] + bwx, fw[..., 1] + bwy) < 0.6) & (mx > 2) & (mx < W - 3) & (my > 2) & (my < H - 3)
    wb = cv2.remap(b.astype(np.float32), mx, my, cv2.INTER_LINEAR)
    r = np.abs(wb - a.astype(np.float32))
    ok &= r < 40
    return r, ok


def check(src, every=1, mp=None):
    F = list(frames(src))
    vals = []; acc = np.zeros((H, W), np.float32); cnt = np.zeros((H, W), np.float32)
    for i in range(0, len(F) - 1, every):
        a, b = F[i], F[i + 1]
        if abs(float(a.mean()) - float(b.mean())) > 6: continue          # cut / fade
        r, ok = pair(a, b)
        if ok.mean() < 0.25: continue
        v = (r[ok] > TH).mean() * 100; vals.append(v)
        acc += np.where(ok, r, 0); cnt += ok
    s = float(np.mean(vals)) if vals else 0.0
    verdict = 'CLEAN' if s < 3 else ('CHECK' if s < 8 else 'SHIMMER')
    print(f'{os.path.basename(src.rstrip("/")):24s} pairs={len(vals):5d} shimmer={s:5.2f}%  p90={np.percentile(vals, 90) if vals else 0:5.2f}%  {verdict}')
    if mp:
        m = np.clip(acc / np.maximum(cnt, 1) * 12, 0, 255).astype(np.uint8)
        cv2.imwrite(mp, np.hstack([cv2.cvtColor(F[len(F) // 2], cv2.COLOR_GRAY2BGR), cv2.applyColorMap(m, cv2.COLORMAP_INFERNO)]))
    return s


if __name__ == '__main__':
    a = sys.argv[1:]; every = 1; mp = None
    if '--every' in a: i = a.index('--every'); every = int(a[i + 1]); del a[i:i + 2]
    if '--map' in a: i = a.index('--map'); mp = a[i + 1]; del a[i:i + 2]
    for s in a: check(s, every, mp)
