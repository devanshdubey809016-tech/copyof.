"""Stage B1: build the ORIGINAL Blender scene (the original builder code is executed unchanged from
bench/blender/render_blender.py), then prepare it for baking:
  - remove the 3D character (replaced by the 2D character in Three.js), rain, dust and fake beam from the bake scene
  - open the lamp shade's sealed bottom cap (documented asset fix: lathe(cap=True) closed the opening 2 cm below the light)
  - shared lightmap UV atlas ('lm') over all static opaque receivers, uniform texel density
  - save hybrid_bake.blend and export per-triangle-corner lightmap UVs for Three.js
Usage: python3 build_and_unwrap.py ASSET_DIR"""
import sys, os, json, time, math
T0 = time.time()
ASSETS = sys.argv[1]; os.makedirs(ASSETS, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
src = open('/home/claude/bench/blender/render_blender.py').read()
builder = src[:src.index('INIT = time.time() - T0')]          # original scene construction, verbatim
sys.argv = ['render_blender.py', os.path.join(HERE, 'build_log')]
g = {'__name__': 'builder'}
exec(compile(builder, 'render_blender.py[builder]', 'exec'), g)
import bpy, bmesh, numpy as np
sc = g['sc']; scene_d = g['scene_d']
T_build = time.time() - T0
bpy.app.handlers.frame_change_pre.clear()
sc.frame_set(1)

log = dict(stage='build_and_unwrap', build_s=round(T_build, 2))
# ---- remove elements that are not part of the static bake scene
removed = []
for ob in list(sc.objects):
    if ob.name.startswith('char_') or ob.name in ('rain', 'dust', 'beam'):
        removed.append(ob.name); bpy.data.objects.remove(ob, do_unlink=True)
log['removed_from_bake_scene'] = removed

# ---- lamp shade: delete the bottom cap disk (faces whose vertices all lie on the lowest ring)
sh = bpy.data.objects['lamp_shade']; me = sh.data
bm = bmesh.new(); bm.from_mesh(me)
zmin = min(v.co.z for v in bm.verts)
cap = [f for f in bm.faces if all(abs(v.co.z - zmin) < 1e-5 for v in f.verts)]
bmesh.ops.delete(bm, geom=cap, context='FACES_ONLY')
bm.to_mesh(me); bm.free(); me.update()
log['shade_cap_faces_removed'] = len(cap); log['shade_tris_after'] = len(me.polygons)
# the shade is a single surface with inward normals: Cycles bakes only its inner side. A 1 mm outward-offset copy with
# flipped normals gets its own atlas island, so the outside of the shade receives its own baked lighting.
me2 = me.copy(); me2.name = 'lamp_shade_outer'
bm = bmesh.new(); bm.from_mesh(me2); bmesh.ops.reverse_faces(bm, faces=bm.faces[:]); bm.normal_update()
for v in bm.verts: v.co += v.normal * 0.001
bm.to_mesh(me2); bm.free()
if hasattr(me2, 'free_normals_split'): pass
try: me2.normals_split_custom_set([(0, 0, 0)] * len(me2.loops))   # drop the copied inward custom normals
except Exception: pass
me2.update()
sh2 = bpy.data.objects.new('lamp_shade_outer', me2); sc.collection.objects.link(sh2); sh2.matrix_world = sh.matrix_world.copy()

# ---- lightmap receivers: static opaque PBR objects
MK = {n: d['kind'] for n, d in scene_d['materials'].items()}
recv = []
for o in scene_d['objects']:
    if o['name'].startswith('char_') or 'anim' in o or MK[o['mat']] != 'pbr': continue
    ob = bpy.data.objects.get(o['name'])
    if ob is not None: recv.append(ob)
recv.append(bpy.data.objects['lamp_shade_outer'])
log['receivers'] = len(recv)
for ob in recv:
    uv = ob.data.uv_layers.new(name='lm'); ob.data.uv_layers.active = uv
    ob.data.uv_layers['UVMap'].active_render = True          # texture lookups keep the original UVs
bpy.ops.object.select_all(action='DESELECT')
for ob in recv: ob.select_set(True)
bpy.context.view_layer.objects.active = recv[0]
t = time.time()
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(rotate=True, margin=0.006)   # gap >= 2x bake margin (no margin bleed between islands)
bpy.ops.object.mode_set(mode='OBJECT')
log['unwrap_s'] = round(time.time() - t, 2)

# ---- export per-triangle-corner lightmap UVs (polygon i == original triangle i; shade minus its cap)
buf = []; index = {}; off = 0; cover = 0.0
for ob in recv:
    d = ob.data; n = len(d.loops); a = np.empty(n * 2, np.float32); d.uv_layers['lm'].data.foreach_get('uv', a)
    pos = np.empty(n * 3, np.float32); vi = np.empty(n, np.int32); d.loops.foreach_get('vertex_index', vi)
    co = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[vi]
    index[ob.name] = dict(offset=off, corners=n, first_corner_pos=co[0].round(5).tolist(), last_corner_pos=co[-1].round(5).tolist())
    if ob.name == 'lamp_shade_outer':   # full geometry export (built directly in Three.js)
        nrm = np.empty(n * 3, np.float32); d.corner_normals.foreach_get('vector', nrm) if hasattr(d, 'corner_normals') else None
        uv0 = np.empty(n * 2, np.float32); d.uv_layers['UVMap'].data.foreach_get('uv', uv0)
        np.concatenate([co.ravel(), nrm, uv0]).astype(np.float32).tofile(os.path.join(ASSETS, 'shade_outer_geom.bin')); index[ob.name]['geom'] = 'pos3,nrm3,uv2 per corner'
    buf.append(a); off += n * 2
    uvt = a.reshape(-1, 3, 2); e1 = uvt[:, 1] - uvt[:, 0]; e2 = uvt[:, 2] - uvt[:, 0]; cover += float(np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum() / 2)
np.concatenate(buf).astype(np.float32).tofile(os.path.join(ASSETS, 'lm_uv.bin'))
json.dump(index, open(os.path.join(ASSETS, 'lm_uv_index.json'), 'w'))
log['atlas_coverage'] = round(cover, 3)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ASSETS, 'hybrid_bake.blend'), compress=True)
log['total_s'] = round(time.time() - T0, 2)
json.dump(log, open(os.path.join(ASSETS, 'build_and_unwrap.log.json'), 'w'), indent=1)
print(json.dumps(log))
