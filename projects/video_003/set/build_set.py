"""Build the Ganryujima set from library assets (Poly Haven / BlenderKit, see ../ASSETS.md), bake the static sun-shadow + AO mask
with Cycles, export env.glb (static, GPU-instanced) + heightmap for the water shader.

  python3 build_set.py OUTDIR [--bake-res 4096] [--no-bake] [--preview]
"""
import bpy, bmesh, sys, os, math, json, random
import numpy as np
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T

A = '/home/claude/assets/v3/'
args = sys.argv[1:]
OUT = os.path.abspath(args[0]); os.makedirs(OUT, exist_ok=True)
BAKE_RES = int(args[args.index('--bake-res') + 1]) if '--bake-res' in args else 4096
SUN_DIR = Vector((0.42, -0.906, math.tan(math.radians(42.9)))).normalized()   # towards the sun (sea side, behind Musashi)
rnd = random.Random(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def coll(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); return c


def import_gltf(path, into):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        into.objects.link(o)
    return new


def join_meshes(objs, name):
    ms = [o for o in objs if o.type == 'MESH']
    for o in objs:
        if o.type != 'MESH': bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms:
        o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    o = ms[0]; o.name = name
    o.select_set(True); bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.parent = None
    return o


def decimate(o, target):
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)      # triangles
    if n > target:
        m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = target / n
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='dec')
    return o


def base_to_origin(o):
    """Move the mesh so its footprint centre sits at the origin and its lowest point at z=0."""
    vs = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', vs); vs = vs.reshape(-1, 3)
    off = np.array([(vs[:, 0].min() + vs[:, 0].max()) / 2, (vs[:, 1].min() + vs[:, 1].max()) / 2, vs[:, 2].min()])
    vs -= off; o.data.vertices.foreach_set('co', vs.ravel()); o.data.update()
    return o


def img_mat(name, folder, stem, tint=None, rough=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    def tex(suffix, nonc=True):
        p = [f for f in os.listdir(folder) if f.startswith(stem + '_' + suffix)]
        if not p: return None
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(os.path.join(folder, p[0]))
        if nonc: n.image.colorspace_settings.name = 'Non-Color'
        return n
    d = tex('diff', False)
    if d:
        if tint:
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1
            nt.links.new(d.outputs[0], mix.inputs[6]); mix.inputs[7].default_value = (*tint, 1); nt.links.new(mix.outputs[2], bs.inputs['Base Color'])
        else:
            nt.links.new(d.outputs[0], bs.inputs['Base Color'])
    arm = tex('arm')
    if arm:
        sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(arm.outputs[0], sep.inputs[0])
        nt.links.new(sep.outputs[1], bs.inputs['Roughness']); nt.links.new(sep.outputs[2], bs.inputs['Metallic'])
    if rough is not None and not arm: bs.inputs['Roughness'].default_value = rough
    nm = tex('nor_gl')
    if nm:
        nn = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nm.outputs[0], nn.inputs[1]); nt.links.new(nn.outputs[0], bs.inputs['Normal'])
    return m


C_TER = coll('terrain'); C_VEG = coll('vegetation'); C_ROCK = coll('rocks'); C_CAMP = coll('camp'); C_FAR = coll('far'); C_SRC = coll('sources')
C_SRC.hide_render = True

# ---------------------------------------------------------------- terrain
STEP = 0.75
xs = np.arange(T.X0, T.X1 + 1e-6, STEP); ys = np.arange(T.Y0, T.Y1 + 1e-6, STEP)
nx, ny = len(xs), len(ys)
GX, GY = np.meshgrid(xs, ys)
GZ = T.height(GX, GY)
me = bpy.data.meshes.new('TERRAIN')
verts = np.stack([GX.ravel(), GY.ravel(), GZ.ravel()], 1)
ii = np.arange(nx * ny).reshape(ny, nx)
quads = np.stack([ii[:-1, :-1].ravel(), ii[:-1, 1:].ravel(), ii[1:, 1:].ravel(), ii[1:, :-1].ravel()], 1)
me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.ravel().astype(np.float32))
me.loops.add(quads.size); me.loops.foreach_set('vertex_index', quads.ravel().astype(np.int32))
me.polygons.add(len(quads)); me.polygons.foreach_set('loop_start', (np.arange(len(quads)) * 4).astype(np.int32))
me.update(); me.validate()
uv = me.uv_layers.new(name='UVMap')
lv = quads.ravel()
uvs = np.stack([(verts[lv, 0] - T.X0) / (T.X1 - T.X0), (verts[lv, 1] - T.Y0) / (T.Y1 - T.Y0)], 1)
uv.data.foreach_set('uv', uvs.ravel().astype(np.float32))
for p in me.polygons: p.use_smooth = True
ter = bpy.data.objects.new('TERRAIN', me); C_TER.objects.link(ter)
sand = img_mat('sand', A + 'sand_dry/polyhaven-coast_sand_01', 'coast_sand_01')
me.materials.append(sand)
print('terrain verts', len(verts), 'tris', 2 * len(quads))

# heightmap for the water shader (16-bit PNG, metres = (v/65535)*12 - 6)
hm_res = 512
hx = np.linspace(T.X0, T.X1, hm_res); hy = np.linspace(T.Y0, T.Y1, hm_res)
HX, HY = np.meshgrid(hx, hy)
H = np.clip((T.height(HX, HY) + 6) / 12, 0, 1)
from PIL import Image as _PI
_PI.fromarray((np.flipud(H) * 255).round().astype(np.uint8), 'L').convert('RGB').save(OUT + '/heightmap.png')   # row 0 = top = max y


def ground(x, y):
    return float(T.height(x, y))


GROUPS = {}


def place(src, name, x, y, rotz=0.0, s=1.0, tilt=(0, 0), sink=0.0, collection=None):
    key = (src.data.name, (collection or C_VEG).name)
    if key not in GROUPS:
        e = bpy.data.objects.new('INST_' + src.name.replace('src_', ''), None); (collection or C_VEG).objects.link(e); GROUPS[key] = e
    o = bpy.data.objects.new(name, src.data)   # linked duplicate under one empty -> EXT_mesh_gpu_instancing in glTF
    o.parent = GROUPS[key]
    o.location = (x, y, ground(x, y) - sink); o.rotation_euler = (tilt[0], tilt[1], rotz); o.scale = (s, s, s)
    (collection or C_VEG).objects.link(o)
    return o


# ---------------------------------------------------------------- library sources
pine = join_meshes(import_gltf(A + 'medpine/blenderkit-53200f63-d316-4196-9ed8-38b980078aae/mediterranean-pine_gltf_godot.glb', C_SRC), 'src_pine')
decimate(pine, 45000); base_to_origin(pine)
bgtree = join_meshes(import_gltf(A + 'pine_sj/blenderkit-5f8c2c63-5a50-49a6-b80c-d98130f6dc9f/sj-high-quality-pine-tree_gltf_godot.glb', C_SRC), 'src_bgtree')
decimate(bgtree, 30000); base_to_origin(bgtree)
boulder = join_meshes(import_gltf(A + 'boulder01/polyhaven-boulder_01/boulder_01_1k.gltf', C_SRC), 'src_boulder')
decimate(boulder, 7000); base_to_origin(boulder)
pebble = boulder.copy(); pebble.data = boulder.data.copy(); pebble.name = 'src_pebble'; C_SRC.objects.link(pebble); decimate(pebble, 400)
grass_all = join_meshes(import_gltf(A + 'grassmed/polyhaven-grass_medium_02/grass_medium_02_1k.gltf', C_SRC), 'src_grass_all')
# grass_medium_02 holds five clumps in a row: split them by x clusters of loose parts
bm = bmesh.new(); bm.from_mesh(grass_all.data); bm.verts.ensure_lookup_table()
parts = []; seen = set()
for v in bm.verts:
    if v.index in seen: continue
    stack = [v]; comp = []
    while stack:
        a = stack.pop()
        if a.index in seen: continue
        seen.add(a.index); comp.append(a.index); stack.extend(e.other_vert(a) for e in a.link_edges)
    parts.append(comp)
cx = sorted(((sum(bm.verts[i].co.x for i in c) / len(c), c) for c in parts), key=lambda t: t[0])
clusters = [[cx[0]]]
for t in cx[1:]:
    (clusters[-1].append(t) if t[0] - clusters[-1][-1][0] < 0.12 else clusters.append([t]))
bm.free()
grasses = []
for ci, cl in enumerate(clusters):
    keep = set(i for _, c in cl for i in c)
    m2 = grass_all.data.copy(); o2 = bpy.data.objects.new(f'src_grass_{ci}', m2); C_SRC.objects.link(o2)
    bm2 = bmesh.new(); bm2.from_mesh(m2); bm2.verts.ensure_lookup_table()
    bmesh.ops.delete(bm2, geom=[v for v in bm2.verts if v.index not in keep], context='VERTS'); bm2.to_mesh(m2); bm2.free()
    base_to_origin(o2)
    if len(m2.polygons) > 200: grasses.append(o2)
grass = grasses[-1]
print('grass clumps', [(g.name, len(g.data.polygons), round(g.dimensions.z, 2)) for g in grasses])
trunk = join_meshes(import_gltf(A + 'trunk/polyhaven-dead_tree_trunk_02/dead_tree_trunk_02_1k.gltf', C_SRC), 'src_driftwood')
decimate(trunk, 8000); base_to_origin(trunk)
for o in (pine, bgtree, boulder, grass, trunk):
    d = o.dimensions; print('SRC', o.name, len(o.data.polygons), tuple(round(v, 2) for v in d))

# ---------------------------------------------------------------- pines: dune forest + leaning coastal pines
pine_h = pine.dimensions.z
n = 0; tries = 0; spots = []
while n < 52 and tries < 6000:
    tries += 1
    x = rnd.uniform(-62, 62); y = rnd.uniform(8, 92)
    d = float(T.inland(x, y))
    if d < 19 or (-24 < x < -2 and 10 < y < 30): continue          # keep the judges' clearing open
    if any((x - a) ** 2 + (y - b) ** 2 < 36 for a, b in spots): continue
    spots.append((x, y)); n += 1
    if d > 30 and rnd.random() < 0.45:
        place(bgtree, f'tree_{n}', x, y, rnd.uniform(0, 6.28), rnd.uniform(0.9, 1.25) * 10.0 / bgtree.dimensions.z, (0, 0), 0.15)
    else:
        place(pine, f'pine_{n}', x, y, rnd.uniform(0, 6.28), rnd.uniform(0.85, 1.3) * 8.0 / pine_h, (0, 0), 0.3)
for i, (x, y, lean) in enumerate([(14, 13, 0.22), (21, 16.5, 0.17), (-31, 17, -0.2), (36, 21, 0.12), (-45, 24, -0.14)]):
    place(pine, f'pine_coast_{i}', x, y, math.atan2(-y, -x) + rnd.uniform(-0.5, 0.5), 7.5 / pine_h * rnd.uniform(0.9, 1.15), (0.0, 0.0), 0.3)

# ---------------------------------------------------------------- rocks along the shore (ends of the beach) + a few foreground stones
bd = boulder.dimensions
for i in range(26):
    side = -1 if i % 2 else 1
    x = side * rnd.uniform(24, 70); y0 = T.shore_y(x); y = y0 + rnd.uniform(-6, 4)
    s = rnd.uniform(0.6, 2.6) * 2.0 / max(bd.x, bd.y)
    place(boulder, f'rock_{i}', x, y, rnd.uniform(0, 6.28), s, (rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2)), 0.35 * s * bd.z, C_ROCK)
for i, (x, y, s) in enumerate([(-9.5, -2.5, 0.55), (11, -1.0, 0.7), (-15, 4.0, 0.9), (16, 6.0, 1.0), (7.5, 9.0, 0.5)]):
    place(boulder, f'stone_{i}', x, y, rnd.uniform(0, 6.28), s * 1.2 / max(bd.x, bd.y), (0, 0), 0.25 * s, C_ROCK)

# ---------------------------------------------------------------- grass on the dunes + sparse clumps on the upper beach
gd = grass.dimensions
k = 0
for i in range(3000):
    if k >= 420: break
    x = rnd.uniform(-60, 60); y = rnd.uniform(4, 60); d = float(T.inland(x, y))
    if d < 10 or (d < 15 and rnd.random() < 0.6): continue
    if -24 < x < -2 and 12 < y < 28 and rnd.random() < 0.8: continue
    k += 1
    g = grasses[rnd.randrange(len(grasses))]
    place(g, f'grass_{k}', x, y, rnd.uniform(0, 6.28), rnd.uniform(1.8, 3.4), (0, 0), 0.02)
# pebbles along the wrack line and the upper beach (foreground detail)
for i in range(90):
    x = rnd.uniform(-34, 34); y = T.shore_y(x) + rnd.uniform(1.5, 12)
    place(pebble, f'pebble_{i}', x, y, rnd.uniform(0, 6.28), rnd.uniform(0.06, 0.22) / max(bd.x, bd.y), (rnd.uniform(-1, 1), rnd.uniform(-1, 1)), 0.03, C_ROCK)

# driftwood on the wrack line
td = trunk.dimensions
for i, (x, y, r) in enumerate([(-6.5, 3.2, 0.4), (9, 4.5, 2.2), (-22, 2.5, 1.2), (27, 5.5, 2.9)]):
    o = place(trunk, f'driftwood_{i}', x, y, r, 2.6 / max(td.x, td.y, td.z), (1.5708 if td.z > max(td.x, td.y) else 0, 0), 0.08, C_ROCK)

# ---------------------------------------------------------------- judges' camp: maku curtains on poles, banners, stools
def cloth_mat(name, rgb):
    m = img_mat(name, A + 'linen/polyhaven-rough_linen', 'rough_linen')
    bs = m.node_tree.nodes['Principled BSDF']
    for l in list(bs.inputs['Base Color'].links): m.node_tree.links.remove(l)
    bs.inputs['Base Color'].default_value = (*rgb, 1); bs.inputs['Roughness'].default_value = 0.85
    for l in list(bs.inputs['Roughness'].links): m.node_tree.links.remove(l)
    for l in list(bs.inputs['Metallic'].links): m.node_tree.links.remove(l)
    bs.inputs['Metallic'].default_value = 0.0
    return m
linen = cloth_mat('maku_linen', (0.78, 0.75, 0.68))
linen_dark = cloth_mat('maku_indigo', (0.035, 0.04, 0.09))
wood = img_mat('pole_wood', A + 'planks/polyhaven-weathered_planks', 'weathered_planks', tint=(0.75, 0.65, 0.55))
CAMP = Vector((-13.0, 19.0, 0)); CAMP.z = ground(CAMP.x, CAMP.y)


def curtain(name, a, b, height=1.9, z0=0.25, mat=linen, sag=0.06, push=0.0, host=None):
    """A hanging cloth panel between two poles: vertical folds + slight sag, two-sided."""
    bm = bmesh.new(); L = (b - a).length; nu = max(8, int(L * 6)); nv = 10
    dirv = (b - a).normalized(); nrm = Vector((-dirv.y, dirv.x, 0))
    grid = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            u = i / nu; v = j / nv
            p = a.lerp(b, u)
            vv, sg = v, sag
            if host:                                    # follow the host cloth exactly (same folds and sag at this height)
                vv = (z0 + height * v - host[1]) / host[0]; sg = host[2]
            fold = 0.07 * math.sin(u * L * 5.2) * (0.35 + 0.65 * (1 - vv)) + 0.03 * math.sin(u * L * 13 + 1.7)
            z = z0 + height * v - sg * math.sin(u * math.pi) * vv
            row.append(bm.verts.new((p.x + nrm.x * (fold + push), p.y + nrm.y * (fold + push), ground(p.x, p.y) + z)))
        grid.append(row)
    uvl = bm.loops.layers.uv.new('UVMap')
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            for lp, (di, dj) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                lp[uvl].uv = ((i + di) / nu * L / 1.2, (j + dj) / nv * height / 1.2)
            f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.data.materials.append(mat); C_CAMP.objects.link(o)
    return o


def pole(name, p, h=2.4, r=0.045):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r, depth=h, location=(p.x, p.y, ground(p.x, p.y) + h / 2 - 0.1))
    o = bpy.context.active_object; o.name = name; o.data.materials.append(wood)
    for c in list(o.users_collection): c.objects.unlink(o)
    C_CAMP.objects.link(o); return o


# U-shaped enclosure opening towards the sea (open side faces -y)
W, D = 7.0, 4.5
corners = [CAMP + Vector((-W / 2, -D / 2, 0)), CAMP + Vector((-W / 2, D / 2, 0)), CAMP + Vector((W / 2, D / 2, 0)), CAMP + Vector((W / 2, -D / 2, 0))]
for k2, (a, b) in enumerate(zip(corners[:-1], corners[1:])):
    curtain(f'maku_{k2}', a, b)
    for side, push in (('o', 0.012), ('i', -0.012)):        # indigo band on BOTH faces, offset off the white cloth (no z-fighting)
        curtain(f'maku_band_{k2}_{side}', a, b, height=0.32, z0=1.05, mat=linen_dark, push=push, host=(1.9, 0.25, 0.06))
    nseg = max(1, int((b - a).length / 2.4))
    for s in range(nseg + 1):
        pole(f'pole_{k2}_{s}', a.lerp(b, s / nseg))
# nobori banners either side of the opening
for k2, p in enumerate([corners[0] + Vector((-0.8, -0.6, 0)), corners[3] + Vector((0.8, -0.6, 0))]):
    pole(f'nobori_pole_{k2}', p, h=4.6, r=0.035)
    q = p + Vector((0.05, 0.0, 0)); a = q + Vector((0, 0.02, 0)); b = q + Vector((0.0, 0.62, 0))
    curtain(f'nobori_{k2}', a, b, height=2.9, z0=1.4, mat=linen, sag=0.0)
# stools (shogi): plank seat on two crossed legs
for k2, p in enumerate([CAMP + Vector((-1.4, 1.0, 0)), CAMP + Vector((1.4, 1.0, 0))]):
    z = ground(p.x, p.y)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(p.x, p.y, z + 0.44)); o = bpy.context.active_object
    o.scale = (0.45, 0.32, 0.035); o.name = f'stool_seat_{k2}'; o.data.materials.append(wood)
    for c in list(o.users_collection): c.objects.unlink(o)
    C_CAMP.objects.link(o)
    for sgn in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(p.x, p.y, z + 0.21)); l = bpy.context.active_object
        l.scale = (0.035, 0.035, 0.5); l.rotation_euler = (sgn * 0.6, 0, 0); l.name = f'stool_leg_{k2}_{sgn}'; l.data.materials.append(wood)
        for c in list(l.users_collection): c.objects.unlink(l)
        C_CAMP.objects.link(l)
json.dump({'camp': list(CAMP), 'stools': [list(CAMP + Vector((-1.4, 1.0, 0))), list(CAMP + Vector((1.4, 1.0, 0)))]}, open(OUT + '/set_points.json', 'w'))

# ---------------------------------------------------------------- distant landforms across the strait (hazy hills)
far_mat = bpy.data.materials.new('far_hills'); far_mat.use_nodes = True
bsf = far_mat.node_tree.nodes['Principled BSDF']; bsf.inputs['Base Color'].default_value = (0.10, 0.16, 0.09, 1); bsf.inputs['Roughness'].default_value = 0.95
for k2, (cx, cy, rx, ry, hmax) in enumerate([(-520, 900, 700, 260, 140), (480, 1300, 900, 300, 230), (1300, 300, 300, 600, 90), (-1400, 200, 260, 700, 120)]):
    n2 = 64; gx = np.linspace(-1, 1, n2); GXX, GYY = np.meshgrid(gx, gx)
    r = np.sqrt(GXX ** 2 + GYY ** 2)
    hh = hmax * np.clip(1 - r, 0, 1) ** 1.4 * (0.75 + 0.25 * T._noise(GXX * 40, GYY * 40, 20 + k2)) - 6
    vv = np.stack([cx + GXX.ravel() * rx, cy + GYY.ravel() * ry, hh.ravel()], 1)
    ii2 = np.arange(n2 * n2).reshape(n2, n2)
    qd = np.stack([ii2[:-1, :-1].ravel(), ii2[:-1, 1:].ravel(), ii2[1:, 1:].ravel(), ii2[1:, :-1].ravel()], 1)
    m2 = bpy.data.meshes.new(f'FAR_{k2}'); m2.from_pydata(vv.tolist(), [], qd.tolist()); m2.update()
    for p in m2.polygons: p.use_smooth = True
    o = bpy.data.objects.new(f'FAR_{k2}', m2); o.data.materials.append(far_mat); C_FAR.objects.link(o)

# ---------------------------------------------------------------- sun for the bake + preview
sun = bpy.data.objects.new('SUN', bpy.data.lights.new('SUN', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 4.0; sun.data.angle = math.radians(1.2)
sun.rotation_euler = (-SUN_DIR).to_track_quat('-Z', 'Y').to_euler()
world = bpy.data.worlds.new('W'); sc.world = world; world.use_nodes = True
env = world.node_tree.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(A + 'sky4k.hdr')
mapn = world.node_tree.nodes.new('ShaderNodeMapping'); tc = world.node_tree.nodes.new('ShaderNodeTexCoord')
world.node_tree.links.new(tc.outputs['Generated'], mapn.inputs[0]); world.node_tree.links.new(mapn.outputs[0], env.inputs[0])
world.node_tree.links.new(env.outputs[0], world.node_tree.nodes['Background'].inputs[0])
world.node_tree.nodes['Background'].inputs[1].default_value = 0.0      # world off for the shadow bake
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'

for o in list(C_SRC.objects):
    bpy.data.objects.remove(o)        # instances keep the mesh data alive

# ---------------------------------------------------------------- Cycles bake: R = sun visibility (soft shadow), G = ambient occlusion
if '--no-bake' not in args:
    import time
    bimg = bpy.data.images.new('terrain_mask', BAKE_RES, BAKE_RES, float_buffer=False)
    nt = sand.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bimg; nt.nodes.active = tn
    bpy.ops.object.select_all(action='DESELECT'); ter.select_set(True); bpy.context.view_layer.objects.active = ter
    sc.render.bake.margin = 4
    t0 = time.time()
    sc.cycles.samples = 12
    sc.render.bake.use_pass_direct = True; sc.render.bake.use_pass_indirect = False; sc.render.bake.use_pass_color = False
    bpy.ops.object.bake(type='DIFFUSE')            # direct-only diffuse light from the sun = N.L * visibility (world is black)
    sh = np.array(bimg.pixels[:], np.float32).reshape(BAKE_RES, BAKE_RES, 4)[..., 0].copy()
    print('bake direct', round(time.time() - t0, 1), 's')
    t0 = time.time(); sc.cycles.samples = 16; sc.world.light_settings.distance = 2.5
    bpy.ops.object.bake(type='AO')
    ao = np.array(bimg.pixels[:], np.float32).reshape(BAKE_RES, BAKE_RES, 4)[..., 0].copy()
    print('bake ao', round(time.time() - t0, 1), 's')
    # convert direct light to visibility by dividing by the unshadowed N.L of the height field
    u = (np.arange(BAKE_RES) + 0.5) / BAKE_RES
    np.save(OUT + '/bake_direct.npy', sh); np.save(OUT + '/bake_ao.npy', ao)
    BX, BY = np.meshgrid(T.X0 + u * (T.X1 - T.X0), T.Y0 + u * (T.Y1 - T.Y0))
    e = 0.2; hx = (T.height(BX + e, BY) - T.height(BX - e, BY)) / (2 * e); hy = (T.height(BX, BY + e) - T.height(BX, BY - e)) / (2 * e)
    nrm = np.stack([-hx, -hy, np.ones_like(hx)], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    ndl = np.clip(nrm @ np.array(SUN_DIR), 0.05, 1)
    k_irr = sh.max() / max(1e-6, ndl.max())
    vis = np.clip(sh / (ndl * k_irr), 0, 1)
    out = np.zeros((BAKE_RES, BAKE_RES, 4), np.float32); out[..., 0] = vis; out[..., 1] = ao; out[..., 2] = 0; out[..., 3] = 1
    bimg.pixels.foreach_set(out.ravel()); bimg.filepath_raw = OUT + '/terrain_mask.png'; bimg.file_format = 'PNG'; bimg.save()
    nt.nodes.remove(tn)

world.node_tree.nodes['Background'].inputs[1].default_value = 1.0
json.dump({'sun_dir_blender': list(SUN_DIR), 'terrain_extent': [T.X0, T.X1, T.Y0, T.Y1], 'heightmap_range': [-6, 6]}, open(OUT + '/set_meta.json', 'w'))
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/set.blend')

bpy.ops.export_scene.gltf(filepath=OUT + '/env.glb', export_format='GLB', export_gpu_instances=True, export_lights=False, export_cameras=False,
                          export_apply=True, export_image_format='JPEG', export_jpeg_quality=88, use_visible=False)
print('EXPORT', OUT + '/env.glb', os.path.getsize(OUT + '/env.glb') // 1024, 'KB')
