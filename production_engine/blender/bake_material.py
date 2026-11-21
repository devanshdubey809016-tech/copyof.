"""Bake a procedural Blender material recipe into a seamless PBR texture set for the generic library.

  python3 bake_material.py RECIPE.py OUT_DIR [--size 1024]

RECIPE.py defines build(nt, P, C) where nt is the node tree, P the Principled BSDF and C a dict of helper sockets:
  C['vec'] (3D vector) + C['w'] (float): 4D torus coordinates -> any 4D noise/voronoi wired to them tiles seamlessly
  C['uv']: plain 0..1 UV (use only for patterns that are already periodic, e.g. Brick/Wave with integer repeats)
Optional module constants: TILE_M (metres per repeat, default 1.0), TAGS, DESCRIPTION.
Writes albedo.png (sRGB), normal.png (tangent, OpenGL), roughness.png, [metallic.png], meta.json, preview.png."""
import sys, os, json, math, time, importlib.util, argparse
import bpy

ap = argparse.ArgumentParser(); ap.add_argument('recipe'); ap.add_argument('out'); ap.add_argument('--size', type=int, default=1024)
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
spec = importlib.util.spec_from_file_location('recipe', A.recipe); R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
os.makedirs(A.out, exist_ok=True); T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 4
bpy.ops.mesh.primitive_plane_add(size=1.0); pl = bpy.context.active_object
m = bpy.data.materials.new('M')
try:
    m.use_nodes = True
except Exception:
    pass
nt = m.node_tree; P = nt.nodes['Principled BSDF']; L = nt.links.new
# torus coordinates: (u, v) in [0,1)^2 -> (r cos 2pi u, r sin 2pi u, r cos 2pi v) + w = r sin 2pi v  (seamless 4D lookups)
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['UV'], sep.inputs[0])
rad = getattr(R, 'TORUS_R', 1.0)
def trig(src, fn):
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 2 * math.pi; L(src, mul.inputs[0])
    f = nt.nodes.new('ShaderNodeMath'); f.operation = fn; L(mul.outputs[0], f.inputs[0])
    s = nt.nodes.new('ShaderNodeMath'); s.operation = 'MULTIPLY'; s.inputs[1].default_value = rad; L(f.outputs[0], s.inputs[0]); return s.outputs[0]
cu, su, cv, sv = trig(sep.outputs[0], 'COSINE'), trig(sep.outputs[0], 'SINE'), trig(sep.outputs[1], 'COSINE'), trig(sep.outputs[1], 'SINE')
comb = nt.nodes.new('ShaderNodeCombineXYZ'); L(cu, comb.inputs[0]); L(su, comb.inputs[1]); L(cv, comb.inputs[2])
C = dict(vec=comb.outputs[0], w=sv, uv=tc.outputs['UV'], nodes=nt.nodes, link=L)
R.build(nt, P, C)
pl.data.materials.append(m)
# metals have no diffuse colour: bake albedo with metallic 0, keep the scalar metallic for the material (meta.json)
mi = P.inputs['Metallic']; metallic = None if mi.is_linked else float(mi.default_value)
if metallic is not None:
    mi.default_value = 0.0
S = A.size; out = {}
for kind, fn, cs in (('DIFFUSE', 'albedo.png', 'sRGB'), ('NORMAL', 'normal.png', 'Non-Color'), ('ROUGHNESS', 'roughness.png', 'Non-Color')) + ((('EMIT', 'metallic.png', 'Non-Color'),) if getattr(R, 'METALLIC', False) else ()):
    img = bpy.data.images.new(fn, S, S, alpha=False); img.colorspace_settings.name = cs
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img
    for n in nt.nodes:
        n.select = False
    t.select = True; nt.nodes.active = t; pl.select_set(True); bpy.context.view_layer.objects.active = pl
    t0 = time.time()
    if kind == 'DIFFUSE':
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, margin=0)
    elif kind == 'NORMAL':
        bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', margin=0)
    else:
        bpy.ops.object.bake(type=kind, margin=0)
    img.filepath_raw = os.path.join(A.out, fn); img.file_format = 'PNG'; img.save(); out[fn] = round(time.time() - t0, 2)
    nt.nodes.remove(t)
# preview: 2x2 tiling of the albedo (shows seams if any)
import numpy as np
from PIL import Image
a = Image.open(os.path.join(A.out, 'albedo.png')).convert('RGB').resize((256, 256)); pv = Image.new('RGB', (512, 512))
for i in range(4):
    pv.paste(a, ((i % 2) * 256, (i // 2) * 256))
pv.save(os.path.join(A.out, 'preview.png'))
meta = dict(metallic=metallic, tile_m=getattr(R, 'TILE_M', 1.0), size=S, tags=getattr(R, 'TAGS', []), description=getattr(R, 'DESCRIPTION', ''), recipe=os.path.basename(A.recipe),
            files=sorted(out), bake_s=out, total_s=round(time.time() - T0, 1))
json.dump(meta, open(os.path.join(A.out, 'meta.json'), 'w'), indent=1); print(json.dumps(meta))
