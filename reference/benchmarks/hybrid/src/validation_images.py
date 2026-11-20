"""Blender-enhancement validation images: Three.js-only (E0) vs +baked lightmap/shadow masks/AO (E1) vs +Blender reflections (E2)
vs +Blender material maps (E3 = final hybrid), same frames and crops."""
import cv2, numpy as np, os, shutil
R = '/home/claude/bench/hybrid_office_benchmark'; C = f'{R}/out/compare'; os.makedirs(C, exist_ok=True)
V = [('E0 THREE.JS ONLY', 'val_E0'), ('E1 +BAKED GI/SHADOW/AO', 'val_E1'), ('E2 +BLENDER REFLECTIONS', 'val_E2'), ('E3 +MATERIAL MAPS (FINAL)', 'val_E3')]
def lab(im, t, s=0.9):
    cv2.putText(im, t, (12, 34), cv2.FONT_HERSHEY_SIMPLEX, s, (0, 0, 0), 5); cv2.putText(im, t, (12, 34), cv2.FONT_HERSHEY_SIMPLEX, s, (0, 255, 255), 2); return im
for f in (0, 60, 119):
    ims = [lab(cv2.imread(f'{R}/probe/{d}/{f:04d}.png'), t, 0.8) for t, d in V]
    cv2.imwrite(f'{C}/enhancement_steps_frame_{f:03d}.jpg', np.hstack([np.pad(i, ((0, 0), (0, 8), (0, 0))) for i in ims]), [cv2.IMWRITE_JPEG_QUALITY, 90])
CROPS = {'lamp_containment_drawers': (60, 330, 820, 390, 460), 'glass_reflections': (119, 0, 770, 300, 240), 'kneehole_reflection_occlusion': (0, 300, 880, 420, 400),
         'wood_wallpaper_material_maps': (60, 0, 820, 330, 300), 'floor_rug_contact': (60, 130, 1060, 420, 220)}
rows = []
for name, (f, x, y, w, h) in CROPS.items():
    ims = [cv2.resize(cv2.imread(f'{R}/probe/{d}/{f:04d}.png')[y:y + h, x:x + w], None, fx=1.2, fy=1.2, interpolation=cv2.INTER_LANCZOS4) for _, d in V]
    row = np.hstack([np.pad(i, ((0, 0), (0, 6), (0, 0))) for i in ims]); lab(row, f'{name} f{f}  (E0 | E1 | E2 | E3)', 0.7); rows.append(row)
wm = max(r.shape[1] for r in rows)
cv2.imwrite(f'{C}/enhancement_detail_crops.jpg', np.vstack([np.pad(r, ((0, 6), (0, wm - r.shape[1]), (0, 0))) for r in rows]), [cv2.IMWRITE_JPEG_QUALITY, 90])
for p in os.listdir(f'{R}/assets/previews'): shutil.copy(f'{R}/assets/previews/{p}', f'{C}/bake_{p}')
print('ok')
