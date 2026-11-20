"""Stage B5: Blender-baked material maps for the tiling textures (same textures, same tiling as the original scene).
Height = texture luminance -> Bump node -> tangent-space NORMAL bake; roughness = per-material luminance mapping -> ROUGHNESS bake.
Baked on a 1x1 m unit-UV plane so the maps tile exactly like the source texture.  Usage: python3 bake_material_maps.py ASSET_DIR"""
import sys, os, json, time
import bpy
A = sys.argv[1]; T0 = time.time(); TEX = '/home/claude/bench/shared/textures'
# name: (texture, bump strength, bump distance, roughness on dark, roughness on light)   original roughness in comments
SPEC = {'wallpaper': ('wallpaper.png', 0.30, 0.02, 0.85, 0.55),   # 0.8 (gilded motif glossier)
        'floor':     ('floor.png',     0.40, 0.02, 0.45, 0.30),   # 0.35 (grain lines rougher)
        'wood_dark': ('wood_dark.png', 0.35, 0.02, 0.38, 0.24),   # 0.3
        'rug':       ('rug.png',       0.70, 0.03, 0.95, 0.85),   # 0.9
        'leather':   ('leather.png',   0.50, 0.02, 0.60, 0.35)}   # 0.45
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 4
bpy.ops.mesh.primitive_plane_add(size=1.0); pl = bpy.context.active_object
log = {}
for name, (tex, strength, dist, r_dark, r_light) in SPEC.items():
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links.new
    p = nt.nodes['Principled BSDF']
    ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(f'{TEX}/{tex}'); ti.extension = 'REPEAT'; ti.interpolation = 'Cubic'
    bw = nt.nodes.new('ShaderNodeRGBToBW'); L(ti.outputs['Color'], bw.inputs[0])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = strength; bump.inputs['Distance'].default_value = dist
    L(bw.outputs[0], bump.inputs['Height']); L(bump.outputs['Normal'], p.inputs['Normal'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = r_dark; mr.inputs['To Max'].default_value = r_light
    L(bw.outputs[0], mr.inputs['Value']); L(mr.outputs[0], p.inputs['Roughness'])
    pl.data.materials.clear(); pl.data.materials.append(m)
    w, h = ti.image.size
    for kind in ('NORMAL', 'ROUGHNESS'):
        img = bpy.data.images.new(f'{name}_{kind}', w, h, alpha=False); img.colorspace_settings.name = 'Non-Color'
        tgt = nt.nodes.new('ShaderNodeTexImage'); tgt.image = img
        for n in nt.nodes: n.select = False
        tgt.select = True; nt.nodes.active = tgt
        pl.select_set(True); bpy.context.view_layer.objects.active = pl
        t = time.time()
        if kind == 'NORMAL': bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', margin=0)
        else: bpy.ops.object.bake(type='ROUGHNESS', margin=0)
        img.filepath_raw = os.path.join(A, f"mat_{name}_{'n' if kind == 'NORMAL' else 'r'}.png"); img.file_format = 'PNG'; img.save()
        log[f'{name}_{kind}'] = round(time.time() - t, 2)
log['total_s'] = round(time.time() - T0, 2); json.dump(log, open(os.path.join(A, 'material_maps.log.json'), 'w'), indent=1); print(json.dumps(log))
