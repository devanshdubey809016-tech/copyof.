"""Investigation: can Blender supply a physically based volumetric moon beam as a per-frame compositing pass?
Renders ONE frame (80) of the static office with a homogeneous scattering volume filling the room, Volume Direct pass only,
at quarter area (360x640), and measures the cost. Not part of the production pipeline unless the cost is justified.
Usage: python3 test_volume_beam.py ASSET_DIR OUT_DIR"""
import sys, os, json, time
import numpy as np, bpy, OpenEXR
A, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); T0 = time.time()
bpy.ops.wm.open_mainfile(filepath=os.path.join(A, 'hybrid_bake.blend'))
sc = bpy.context.scene; cy = sc.cycles; cy.device = 'CPU'
sc.camera = bpy.data.objects['Cam']; sc.frame_set(81)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1.6)); vol = bpy.context.active_object; vol.scale = (5.9, 4.9, 3.15)
m = bpy.data.materials.new('vol'); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
pv = nt.nodes.new('ShaderNodeVolumePrincipled'); pv.inputs['Density'].default_value = 0.035; pv.inputs['Anisotropy'].default_value = 0.35
nt.links.new(pv.outputs[0], nt.nodes['Material Output'].inputs['Volume']); vol.data.materials.append(m)
for n, o in ((o.name, o) for o in sc.objects if o.type == 'LIGHT'):
    if n != 'moon': o.data.energy = 0.0          # beam = moonlight scattering only
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 360, 640, 100
cy.samples = 32; cy.use_denoising = True; vl = sc.view_layers[0]; vl.cycles.use_pass_volume_direct = True
sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'; sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
sc.render.filepath = os.path.join(OUT, 'vol_f080.exr')
t = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t
rec = dict(frame=80, res=[360, 640], samples=32, render_s=round(dt, 2), total_s=round(time.time() - T0, 2), extrapolated_120_frames_s=round(dt * 120, 1))
json.dump(rec, open(os.path.join(OUT, 'volume_test.json'), 'w'), indent=1); print(json.dumps(rec))
