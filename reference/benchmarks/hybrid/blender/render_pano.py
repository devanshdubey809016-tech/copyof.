"""Stage B3: Cycles equirectangular reflection capture (full GI, open lamp, glowing bulb, glass) of the static office.
Used in Three.js as a PMREM environment with box projection (parallax-corrected to the room box).
Camera looks along data +X with +Z up, so the image centre is data +X and image-right is data -Y, matching three.js equirectUv.
Usage: python3 render_pano.py ASSET_DIR"""
import sys, os, json, time, math
import numpy as np, bpy, OpenEXR
A = sys.argv[1]; T0 = time.time()
bpy.ops.wm.open_mainfile(filepath=os.path.join(A, 'hybrid_bake.blend'))
sc = bpy.context.scene; cy = sc.cycles; cy.device = 'CPU'
bpy.data.objects['lamp_bulb'].hide_render = False
PROBE = (0.0, 0.3, 1.35)                                    # data coords: open air in front of the desk
cd = bpy.data.cameras.new('Pano'); cd.type = 'PANO'
try: cd.panorama_type = 'EQUIRECTANGULAR'
except Exception: cd.cycles.panorama_type = 'EQUIRECTANGULAR'
cam = bpy.data.objects.new('Pano', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = PROBE; cam.rotation_euler = (math.radians(90), 0, math.radians(-90))
W, H = 1024, 512
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
cy.samples = 128; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.01; cy.use_denoising = True
sc.render.use_compositing = False
sc.render.image_settings.media_type = 'IMAGE'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '32'
sc.view_settings.view_transform = 'Standard'
out = os.path.join(A, 'pano.exr'); sc.render.filepath = out
t = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t
ch = OpenEXR.File(out).parts[0].channels
a = ch['RGBA'].pixels[..., :3] if 'RGBA' in ch else (ch['RGB'].pixels if 'RGB' in ch else np.stack([ch[c].pixels for c in 'RGB'], -1))
a = np.flipud(np.nan_to_num(a.astype(np.float32)))         # row 0 = bottom (v = 0 = straight down)
np.concatenate([a, np.ones((H, W, 1), np.float32)], -1).astype(np.float16).tofile(os.path.join(A, 'pano_rgba.f16.bin'))
meta = dict(w=W, h=H, probe_data=PROBE, probe_world=[PROBE[0], PROBE[2], -PROBE[1]], samples=128, render_s=round(dt, 2), total_s=round(time.time() - T0, 2))
json.dump(meta, open(os.path.join(A, 'pano_meta.json'), 'w'), indent=1); print(json.dumps(meta))
