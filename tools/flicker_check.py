#!/usr/bin/env python3
"""Temporal flicker check (motion-compensated) on rendered frames (PNG folder) or an MP4.
  python3 tools/flicker_check.py FRAMES_DIR_or_MP4 [...] [--map out.jpg]
For every frame t the neighbours t-1 and t+1 are warped onto t with dense optical flow (OpenCV DIS), so camera and character motion
are explained away. A pixel 'pops' when it is brighter (or darker) than BOTH motion-compensated neighbours by more than 12/255:
that is flicker - shadow crawl, z-fighting, sparkling foliage/specular, per-frame noise, popping geometry - not motion.
  pop   = mean % of popping pixels per frame (fade frames skipped)
  pump  = max frame-to-frame change of mean luma outside fades (exposure/grade pumping)
Guide (360x640 analysis of a 30 fps clip): pop < 0.15 % = clean, 0.15-0.5 % = check the map, > 0.5 % = visible flicker."""
import sys, os, glob, subprocess
import numpy as np
import cv2

W, H = 360, 640


def frames(src):
    if os.path.isdir(src):
        for p in sorted(glob.glob(os.path.join(src, '*.png'))):
            yield cv2.resize(cv2.imread(p, cv2.IMREAD_GRAYSCALE), (W, H), interpolation=cv2.INTER_AREA)
    else:
        pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-vf', f'scale={W}:{H}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE)
        while True:
            b = pr.stdout.read(W * H)
            if len(b) < W * H: break
            yield np.frombuffer(b, np.uint8).reshape(H, W).copy()


def warp(img, flow):
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    return cv2.remap(img, gx + flow[..., 0], gy + flow[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def check(src, mapout=None):
    F = list(frames(src)); dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    m = np.array([f.mean() for f in F]); dm = np.abs(np.diff(m))
    pops = []; acc = np.zeros((H, W), np.float32); pump = 0.0
    for t in range(1, len(F) - 1):
        if dm[t - 1] > 2 or dm[t] > 2:                     # fade or cut: not flicker
            continue
        pump = max(pump, dm[t - 1])
        a = warp(F[t - 1], dis.calc(F[t], F[t - 1], None)).astype(np.int16)
        b = warp(F[t + 1], dis.calc(F[t], F[t + 1], None)).astype(np.int16)
        c = F[t].astype(np.int16)
        pop = ((c - a > 12) & (c - b > 12)) | ((a - c > 12) & (b - c > 12))
        pops.append(pop.mean() * 100); acc += pop
    pm = float(np.mean(pops)) if pops else 0.0
    verdict = 'OK' if pm < 0.15 and pump < 1.0 else ('CHECK' if pm < 0.5 else 'FLICKER')
    print(f'{os.path.basename(src.rstrip("/")):22s} frames={len(F):5d}  pop={pm:5.2f}%  worst={max(pops) if pops else 0:5.2f}%  pump={pump:4.2f}  {verdict}')
    if mapout:
        hm = (acc / max(acc.max(), 1) * 255).astype(np.uint8)
        cv2.imwrite(mapout, np.hstack([cv2.cvtColor(F[len(F) // 2], cv2.COLOR_GRAY2BGR), cv2.applyColorMap(hm, cv2.COLORMAP_INFERNO)]))
    return pm


if __name__ == '__main__':
    args = sys.argv[1:]; mp = None
    if '--map' in args:
        i = args.index('--map'); mp = args[i + 1]; del args[i:i + 2]
    for k, s in enumerate(args):
        check(s, (mp.replace('.jpg', f'_{k}.jpg') if mp and len(args) > 1 else mp))
