"""Layered-clothing repair for the BlenderKit ronin family (Musashi, boatman, judges):  python3 cloth_fix.py CHAR.blend [OUT.blend]
The inner kimono (shirt) poked through the haori (vest) on the back/shoulders in every pose and skin poked through the clothes when
bending, because each layer has its own skin weights. Game-style fix: delete every inner-layer face that is covered by an outer layer
in the rest pose (ray cast outward along the face normal, hit within 6 cm) - hidden geometry cannot poke through. Then smooth the
weights of the big garments (hakama, haori) so they do not tear between the legs / at the shoulders, and re-limit to 4 normalised."""
import bpy, bmesh, sys, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
SRC = a[0]; OUT = a[1] if len(a) > 1 else SRC
bpy.ops.wm.open_mainfile(filepath=SRC)
meshes = {o.name.split('_', 1)[1] if '_' in o.name else o.name: o for o in bpy.data.objects if o.type == 'MESH' and o.modifiers}


def find(key):
    if key in meshes: return meshes[key]
    for k, o in meshes.items():
        if k.startswith(key): return o
    return None


def bvh(objs):
    bm = bmesh.new()
    for o in objs:
        if o is None: continue
        t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world)
        tm = bpy.data.meshes.new('tmp'); t.to_mesh(tm); t.free(); bm.from_mesh(tm); bpy.data.meshes.remove(tm)
    tree = BVHTree.FromBMesh(bm); bm.free(); return tree


def hide_covered(inner, outers, dist=0.06, tag='', mode='all', erode=2):
    if inner is None: return 0
    tree = bvh(outers); mw = inner.matrix_world; nm = mw.to_3x3().inverted().transposed()
    bm = bmesh.new(); bm.from_mesh(inner.data); bm.faces.ensure_lookup_table()
    kill = []
    for f in bm.faces:
        c = mw @ f.calc_center_median(); n = (nm @ f.normal).normalized()
        # conservative: the centre AND every corner must be covered by the outer layer (keeps a margin of hidden-layer faces
        # at openings such as armholes, so no jagged see-through edges appear there)
        pts = [c] + [mw @ (v.co * 0.85 + f.calc_center_median() * 0.15) for v in f.verts]
        hits = [_outward_hit(tree, q, n, dist) for q in pts]
        if (all(hits) if mode == 'all' else (hits[0] and sum(hits) >= 2)):
            kill.append(f)
    ks = set(kill)
    for _ in range(erode):                                # erode the removed region (extra margin at openings)
        ks = set(f for f in ks if all(g in ks for e in f.edges for g in e.link_faces))
    kill = list(ks)
    bmesh.ops.delete(bm, geom=kill, context='FACES_ONLY'); bm.to_mesh(inner.data); bm.free(); inner.data.update()
    print(f'{tag}{inner.name}: hid {len(kill)} covered faces')
    return len(kill)


CENTER = None


def _outward_hit(tree, c, n, dist):
    """Outward = away from the body axis (vertical line through the character centre)."""
    out = Vector((c.x - CENTER.x, c.y - CENTER.y, 0.0))
    if out.length < 1e-6: return False
    out.normalize()
    d = n if n.dot(out) >= 0 else -n
    if d.dot(out) < 0.15 and abs(d.z) < 0.8: d = out           # nearly tangent normals: use the radial direction
    return tree.ray_cast(c + d * 0.002, d, dist)[0] is not None


body = find('body'); shirt = find('shirt'); vest = find('vest_strap') and find('vest')
vest = [o for k, o in meshes.items() if k.startswith('vest') and not k.startswith('vest_strap')]
vest = vest[0] if vest else None
pant = find('pant'); belt = find('belt'); knot = find('knot'); socks = find('socks'); shoes = find('shoes'); legs = find('leg_strap')
rig = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
CENTER = rig.matrix_world @ rig.data.bones['spine_02.x'].head_local
def tuck(inner, outers, dist=0.06, depth=0.012, tag=''):
    """Pull every inner-layer vertex that has an outer layer above it toward the body axis, so the margin left at openings
    stays under the outer garment instead of poking through when the cloth bends."""
    if inner is None: return 0
    tree = bvh(outers); mw = inner.matrix_world; inv = mw.inverted(); k = 0
    for v in inner.data.vertices:
        p = mw @ v.co; out = Vector((p.x - CENTER.x, p.y - CENTER.y, 0.0))
        if out.length < 1e-6: continue
        out.normalize()
        h = tree.ray_cast(p + out * 0.001, out, dist)
        if h[0] is not None:
            v.co = inv @ (p - out * min(depth, 0.5 * (h[0] - p).length + 0.004)); k += 1
    inner.data.update(); print(f'{tag}{inner.name}: tucked {k} vertices'); return k


def transfer_weights(src, dst, tag=''):
    """The haori was weighted to the spine only, so the kimono sleeve under it pushed through when the arm swung back.
    Give the haori the kimono's weights (nearest-face interpolation) so both layers move together."""
    if src is None or dst is None: return
    for g in src.vertex_groups:
        if dst.vertex_groups.get(g.name) is None: dst.vertex_groups.new(name=g.name)
    m = dst.modifiers.new('wt', 'DATA_TRANSFER'); m.object = src; m.use_vert_data = True; m.data_types_verts = {'VGROUP_WEIGHTS'}
    m.vert_mapping = 'POLYINTERP_NEAREST'; m.layers_vgroup_select_src = 'ALL'; m.layers_vgroup_select_dst = 'NAME'; m.mix_mode = 'REPLACE'; m.mix_factor = 1.0
    dst.modifiers.move(dst.modifiers.find('wt'), 0)
    with bpy.context.temp_override(object=dst, active_object=dst):
        bpy.ops.object.modifier_apply(modifier='wt')
    print(f'{tag}{dst.name}: weights transferred from {src.name}')


def rigid_to(o, bone, keep_upper=None, tag=''):
    """An obi is stiff: weight it to the pelvis only (it was weighted to the thighs and shredded into spikes at the back when seated,
    found by the edge-stretch gate 2026-11-30). keep_upper: blend the top edge into this spine bone."""
    if o is None: return
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    g0 = o.vertex_groups.new(name=bone); zs = [v.co.z for v in o.data.vertices]; z0, z1 = min(zs), max(zs)
    g1 = o.vertex_groups.new(name=keep_upper) if keep_upper else None
    for v in o.data.vertices:
        u = (v.co.z - z0) / max(z1 - z0, 1e-6) if g1 else 0.0
        g0.add([v.index], 1.0 - 0.35 * u, 'REPLACE')
        if g1: g1.add([v.index], 0.35 * u, 'REPLACE')
    print(f'{tag}{o.name}: rigid to {bone}' + (f' (+{keep_upper} at the top)' if keep_upper else ''))


rigid_to(belt, 'root.x', 'spine_01.x', 'obi -> '); rigid_to(knot, 'root.x', None, 'obi knot -> ')
transfer_weights(pant, find('pant_strap'), 'hakama ties follow the hakama -> ')
transfer_weights(vest, find('vest_strap'), 'haori ties follow the haori -> ')
transfer_weights(shirt, vest, 'haori follows kimono -> ')
n1 = hide_covered(shirt, [vest], 0.12, 'shirt under haori -> ', mode='any', erode=1)      # z-fought / poked through the haori when seated or bowing      # z-fought under the haori at the back when seated
tuck(shirt, [vest], 0.06, 0.012, 'shirt margin under haori -> ')
# skin under clothes: 'any' coverage (centre + one corner) within 10 cm - skin poked through the haori at the lower back in seated / lunge
# poses (linear-blend skinning, body and garments weighted differently); openings (neck V, hands, face) are never covered, so stay
n2 = hide_covered(body, [shirt, vest, pant, belt, knot, socks, shoes, legs], 0.10, 'skin under clothes -> ', mode='any', erode=1)
n3 = hide_covered(shirt, [pant, belt, knot], 0.12, 'shirt under hakama/obi -> ', mode='any', erode=1)   # dark kimono showed through the hakama in the bow (S22)
# garments modelled as thick shells: the inner lining pokes through the outer face when the cloth bends -> drop covered lining
# (do NOT remove 'self-covered' faces: the haori/hakama pleats overlap by design; removing them opens slits - tested 2026-11-29)

# smooth weights of the large garments (tearing between the legs and at the shoulders), then 4 influences, normalised
import numpy as np
def smooth_weights(o, factor=0.5, repeat=4, limit=4):
    me = o.data; nv = len(me.vertices); G = len(o.vertex_groups)
    W = np.zeros((nv, G), np.float32)
    for v in me.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    E = np.array([e.vertices[:] for e in me.edges], int)
    deg = np.bincount(E.ravel(), minlength=nv).astype(np.float32); deg[deg == 0] = 1
    for _ in range(repeat):
        acc = np.zeros_like(W); np.add.at(acc, E[:, 0], W[E[:, 1]]); np.add.at(acc, E[:, 1], W[E[:, 0]])
        W = (1 - factor) * W + factor * acc / deg[:, None]
    idx = np.argsort(-W, axis=1)[:, limit:]; np.put_along_axis(W, idx, 0, axis=1)
    W /= np.maximum(W.sum(1, keepdims=True), 1e-8)
    for gi, g in enumerate(o.vertex_groups):
        col = W[:, gi]; on = np.nonzero(col > 1e-4)[0]; off = np.nonzero(col <= 1e-4)[0]
        if len(off): g.remove(off.tolist())
        for vi in on: g.add([int(vi)], float(col[vi]), 'REPLACE')
    print('smoothed weights', o.name)


# strong smoothing on the haori (self-folding at the back when bending) and the hakama (tearing between the legs)
for o, fa, rp in [(vest, 0.7, 12), (pant, 0.6, 8), (shirt, 0.5, 4)]:
    if o is not None: smooth_weights(o, fa, rp)
# thick-shell garments (outer normals out, lining normals in) must render single-sided: the lining that pokes through the outer
# surface when the cloth bends then faces away from the camera and is culled (double-sided showed it as dark blotches)
for o in [vest, pant, shirt, belt, knot, legs, socks, find('pant_strap_a'), find('vest_strap')]:
    if o is None: continue
    for m in o.data.materials:
        if m: m.use_backface_culling = True
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED', OUT, n1, n2, n3)
