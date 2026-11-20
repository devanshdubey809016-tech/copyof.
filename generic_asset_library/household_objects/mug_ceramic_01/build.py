import envkit as K, bpy
col = bpy.data.collections.new('mug_ceramic_01'); bpy.context.scene.collection.children.link(col)
glaze = K.mat_pbr('mug_glaze', color=(0.86, 0.84, 0.78), rough=0.18)
body = K.lathe('mug_body', [(0.0, 0.0), (0.04, 0.0), (0.043, 0.004), (0.045, 0.095), (0.041, 0.095), (0.038, 0.01), (0.0, 0.01)], mat=glaze, thickness=0.0)
import bmesh, math
bm = bmesh.new(); bmesh.ops.create_circle(bm, segments=16, radius=0.026)
h = K.from_bmesh('mug_handle', bm, glaze, loc=(0.058, 0, 0.05), rot=(90, 0, 0))
md = h.modifiers.new('sk', 'SKIN'); h.modifiers.new('sub', 'SUBSURF')
for v in h.data.skin_vertices[0].data: v.radius = (0.006, 0.006)
for o in (body, h):
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
