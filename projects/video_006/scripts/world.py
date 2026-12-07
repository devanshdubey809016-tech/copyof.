# Builds the persistent world for video_006 "Grape Bricks" (Prohibition, 1920s) and saves world.blend.
# Layout (metres, Z up): river flows along +X (water z=0, banks at |y|~11-15), narrow plank bridge along Y at x=0
# (y -18..18, deck top Z_DECK). English bank = south (y<0), Norse bank + far hill = north (y>0). Longships downstream (+x).
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
PIPE = _os.environ.get("PIPELINE", _os.path.join(ROOT, "..", "..", "pipeline"))
_sys.path.insert(0, PIPE); _sys.path.insert(0, _os.path.join(ROOT, "scripts"))
import bpy, bmesh, math, random
from mathutils import Vector
from kit import *

GL = ROOT + "/assets/glb/"

def texmat(name, folder, scale=2.0, tint=None, bump=0.8, coord='world', rough_add=0.0, sat=1.0, macro=0.0, far_only=False):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    base = glob.glob(f"{TEX}/{folder}/**/*_diff_1k.jpg", recursive=True)[0].replace("_diff_1k.jpg", "")
    if coord == 'world':
        geo = N.new("ShaderNodeNewGeometry"); vec = geo.outputs["Position"]
    else:
        tc = N.new("ShaderNodeTexCoord"); vec = tc.outputs["Object"]
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / scale,) * 3; L.new(vec, mp.inputs["Vector"])
    # 3-level "mip": Cycles has no texture mipmapping, so far surfaces alias and crawl when the camera moves.
    # Blend the 1k map into pre-filtered 256 / 64 versions by camera distance (relative to the tile size).
    cd = N.new("ShaderNodeCameraData")
    def ramp(a, b):
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = a; mr.inputs["From Max"].default_value = b
        L.new(cd.outputs["View Distance"], mr.inputs["Value"]); return mr.outputs["Result"]
    f1 = ramp(2.5 * scale, 9.0 * scale); f2 = ramp(9.0 * scale, 36.0 * scale)
    def tex(path, col, vec_out):
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path, check_existing=True)
        if not col: t.image.colorspace_settings.name = "Non-Color"
        t.projection = 'BOX'; t.projection_blend = 0.3; L.new(vec_out, t.inputs["Vector"]); return t.outputs["Color"]
    def img(sfx, col=False, vec_out=None, levels=('_1k', '_m2', '_m4')):
        vec_out = vec_out or mp.outputs["Vector"]
        outs = [tex(base + sfx.replace('_1k', lv), col, vec_out) for lv in levels]
        if len(outs) == 1: return outs[0]
        m1 = N.new("ShaderNodeMix"); m1.data_type = 'RGBA'; L.new(f1, m1.inputs["Factor"]); L.new(outs[0], m1.inputs["A"]); L.new(outs[1], m1.inputs["B"])
        m2 = N.new("ShaderNodeMix"); m2.data_type = 'RGBA'; L.new(f2, m2.inputs["Factor"]); L.new(m1.outputs["Result"], m2.inputs["A"]); L.new(outs[2], m2.inputs["B"])
        return m2.outputs["Result"]
    out = img("_diff_1k.jpg", True, levels=(('_m4',) if far_only else ('_1k', '_m2', '_m4')))
    if macro > 0:
        mp2 = N.new("ShaderNodeMapping"); mp2.inputs["Scale"].default_value = (1 / (scale * 2.71),) * 3; mp2.inputs["Rotation"].default_value = (0, 0, 0.7)
        L.new(vec, mp2.inputs["Vector"])
        o2 = img("_diff_1k.jpg", True, mp2.outputs["Vector"], levels=('_m2',))
        nzm = N.new("ShaderNodeTexNoise"); nzm.inputs["Scale"].default_value = 0.09; nzm.inputs["Detail"].default_value = 3; L.new(vec, nzm.inputs["Vector"])
        mrm = N.new("ShaderNodeMapRange"); mrm.inputs["From Min"].default_value = 0.42; mrm.inputs["From Max"].default_value = 0.58; L.new(nzm.outputs["Fac"], mrm.inputs["Value"])
        mxm = N.new("ShaderNodeMix"); mxm.data_type = 'RGBA'; L.new(mrm.outputs["Result"], mxm.inputs["Factor"]); L.new(out, mxm.inputs["A"]); L.new(o2, mxm.inputs["B"]); out = mxm.outputs["Result"]
    if sat != 1.0:
        hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; L.new(out, hs.inputs["Color"]); out = hs.outputs["Color"]
    if tint:
        mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs["Factor"].default_value = 1
        mx.inputs["B"].default_value = (*tint, 1); L.new(out, mx.inputs["A"]); out = mx.outputs["Result"]
    if macro > 0:   # large-scale variation to hide tiling
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.035; nz.inputs["Detail"].default_value = 4
        L.new(vec, nz.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.3; mr.inputs["From Max"].default_value = 0.7
        mr.inputs["To Min"].default_value = 1 - macro; mr.inputs["To Max"].default_value = 1 + macro * 0.4
        L.new(nz.outputs["Fac"], mr.inputs["Value"])
        mv = N.new("ShaderNodeMix"); mv.data_type = 'RGBA'; mv.blend_type = 'MULTIPLY'; mv.inputs["Factor"].default_value = 1
        L.new(out, mv.inputs["A"]); L.new(mr.outputs["Result"], mv.inputs["B"]); out = mv.outputs["Result"]
    L.new(out, b.inputs["Base Color"])
    r = img("_rough_1k.jpg", levels=(('_m4',) if far_only else ('_1k', '_m2', '_m4')))
    if rough_add:
        ad = N.new("ShaderNodeMath"); ad.operation = 'ADD'; ad.inputs[1].default_value = rough_add; ad.use_clamp = True
        L.new(r, ad.inputs[0]); L.new(ad.outputs[0], b.inputs["Roughness"])
    else: L.new(r, b.inputs["Roughness"])
    n = img("_nor_gl_1k.jpg", levels=(('_m4',) if far_only else ('_1k', '_m2', '_m4'))); nm = N.new("ShaderNodeNormalMap")
    bs = N.new("ShaderNodeMapRange"); bs.inputs["To Min"].default_value = bump; bs.inputs["To Max"].default_value = bump * 0.25
    L.new(f1, bs.inputs["Value"]); L.new(bs.outputs["Result"], nm.inputs["Strength"])
    L.new(n, nm.inputs["Color"]); L.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m

def mountain_mat(name="M_mountain", flat_col=(0.56, 0.36, 0.19), steep_col=(0.26, 0.17, 0.11)):
    """Stylised desert mountains: sand on gentle slopes, darker rock on steep ones, broad variation only (no
    fine texture that would crawl at 500+ m)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sep.inputs["Vector"])
    sl = N.new("ShaderNodeMapRange"); sl.inputs["From Min"].default_value = 0.985; sl.inputs["From Max"].default_value = 0.86; L.new(sep.outputs["Z"], sl.inputs["Value"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.0035; nz.inputs["Detail"].default_value = 2.0; L.new(geo.outputs["Position"], nz.inputs["Vector"])
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 0.02; nz2.inputs["Detail"].default_value = 1.0; L.new(geo.outputs["Position"], nz2.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; L.new(sl.outputs["Result"], mx.inputs["Factor"])
    mx.inputs["A"].default_value = (*flat_col, 1); mx.inputs["B"].default_value = (*steep_col, 1)
    v1 = N.new("ShaderNodeMapRange"); v1.inputs["To Min"].default_value = 0.72; v1.inputs["To Max"].default_value = 1.15; L.new(nz.outputs["Fac"], v1.inputs["Value"])
    v2 = N.new("ShaderNodeMapRange"); v2.inputs["To Min"].default_value = 0.93; v2.inputs["To Max"].default_value = 1.05; L.new(nz2.outputs["Fac"], v2.inputs["Value"])
    mul = N.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs["Factor"].default_value = 1
    L.new(mx.outputs["Result"], mul.inputs["A"]); L.new(v1.outputs["Result"], mul.inputs["B"])
    mul2 = N.new("ShaderNodeMix"); mul2.data_type = 'RGBA'; mul2.blend_type = 'MULTIPLY'; mul2.inputs["Factor"].default_value = 1
    L.new(mul.outputs["Result"], mul2.inputs["A"]); L.new(v2.outputs["Result"], mul2.inputs["B"])
    L.new(mul2.outputs["Result"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.95
    return m


def mesh_obj(name, verts, faces, mat_list, c, mat_idx=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    for mt in mat_list: me.materials.append(mt)
    if mat_idx is not None:
        for p, i in zip(me.polygons, mat_idx): p.material_index = i
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(name, me); c.objects.link(o); return o

def gltf(path, loc, rot=0, sc=1.0, c=None, name=None, strip_anim=True):
    root, objs = import_glb(path, loc=loc, rot=(0, 0, math.radians(rot)), scale=sc, c=c, name=name)
    if strip_anim:
        for o in objs: o.animation_data_clear()
    return root, objs

def inst(src_objs, loc, rot, sc, c, name):
    """linked duplicate of an imported asset (shares meshes); transforms are taken relative to the source root"""
    root = bpy.data.objects.new(name, None); c.objects.link(root)
    top = src_objs[0]
    while top.parent: top = top.parent
    inv = top.matrix_world.inverted()
    for o in src_objs:
        if o.type != 'MESH': continue
        d = bpy.data.objects.new(name + "_m", o.data); c.objects.link(d); d.parent = root
        d.matrix_parent_inverse.identity(); d.matrix_basis = inv @ o.matrix_world
    root.location = loc; root.rotation_euler.z = math.radians(rot); root.scale = (sc,) * 3
    return root

def tint_mat(m, rgb, rough=None):
    """multiply an imported material's base colour (keeps its texture)"""
    N = m.node_tree.nodes; L = m.node_tree.links
    b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]; inp = b.inputs["Base Color"]
    mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs["Factor"].default_value = 1.0
    mx.inputs["B"].default_value = (*rgb, 1)
    if inp.is_linked:
        src = inp.links[0].from_socket; L.new(src, mx.inputs["A"])
    else: mx.inputs["A"].default_value = inp.default_value[:]
    L.new(mx.outputs["Result"], inp)
    if rough is not None and not b.inputs["Roughness"].is_linked: b.inputs["Roughness"].default_value = rough


def tint_mat(m, rgb, rough=None):
    N = m.node_tree.nodes; L = m.node_tree.links
    b = [n for n in N if n.type == 'BSDF_PRINCIPLED'][0]; inp = b.inputs["Base Color"]
    mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs["Factor"].default_value = 1.0
    mx.inputs["B"].default_value = (*rgb, 1)
    if inp.is_linked:
        src = inp.links[0].from_socket; L.new(src, mx.inputs["A"])
    else: mx.inputs["A"].default_value = inp.default_value[:]
    L.new(mx.outputs["Result"], inp)
    if rough is not None and not b.inputs["Roughness"].is_linked: b.inputs["Roughness"].default_value = rough

_box_cache = {}
def box(name, size, loc, mat=None, c=None, bevel=0.0):
    """fast box (no bpy.ops: ops slow down quadratically in a big scene). Meshes shared per (size, bevel, mat)."""
    key = (tuple(round(v, 4) for v in size), round(bevel, 4), mat.name if mat else None)
    me = _box_cache.get(key)
    if me is None:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts: v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
        if bevel > 0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES')
        uvl = bm.loops.layers.uv.new()
        for f in bm.faces:
            n = f.normal
            for l in f.loops:
                co = l.vert.co
                l[uvl].uv = (co.y, co.z) if abs(n.x) > 0.5 else ((co.x, co.z) if abs(n.y) > 0.5 else (co.x, co.y))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        if mat: me.materials.append(mat)
        _box_cache[key] = me
    o = bpy.data.objects.new(name, me); (c or bpy.context.scene.collection).objects.link(o); o.location = loc
    return o

def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
from mathutils import noise as mnoise

# ---------------- layout (metres, Z up)
YARD = Vector((0, 0, 0))        # winery yard: farmhouse north (+y), vineyards east/west, cauldron, tables, brick tower
STORE = Vector((300, 0, 0))     # grocery interior: room x 296..304, y -3.5..3.5, z 0..3.6; window+door in the front wall (y=-3.5)
STREET = Vector((600, 0, 0))    # town street: store front at y=+8 facing -y, road along x
BRICK = (0.36, 0.20, 0.14)      # a grape brick (big, readable)

def height(x, y):
    """yard terrain: flat yard, gentle rolling vineyard hills further out"""
    r = math.hypot(x, y - 6)
    n = mnoise.fractal(Vector((x / 90, y / 90, 0.3)), 0.5, 2.0, 4)
    return smoothstep(40, 200, r) * (6 + 10 * n) + smoothstep(120, 400, r) * 25 * (0.5 + 0.5 * math.sin(x / 120))

def label_mat(name, img, rough=0.75, tint=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N["Principled BSDF"]
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(img, check_existing=True); t.interpolation = 'Cubic'
    L.new(t.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    return m

def boxmesh_uv(name, size, mats_by_face, c):
    """cardboard box; faces: 0 front(-y) 1 back(+y) 2 others. UVs fill each face."""
    bm = bmesh.new(); r = bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    uvl = bm.loops.layers.uv.new()
    for f in bm.faces:
        n = f.normal
        if n.y < -0.9: f.material_index = 0
        elif n.y > 0.9: f.material_index = 1
        else: f.material_index = 2
        for l in f.loops:
            co = l.vert.co
            if abs(n.y) > 0.9: u = (co.x / size[0] + 0.5) if n.y < 0 else (0.5 - co.x / size[0]); v = co.z / size[2] + 0.5
            elif abs(n.x) > 0.9: u = co.y / size[1] + 0.5; v = co.z / size[2] + 0.5
            else: u = co.x / size[0] + 0.5; v = co.y / size[1] + 0.5
            l[uvl].uv = (u, v)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for mt in mats_by_face: me.materials.append(mt)
    o = bpy.data.objects.new(name, me); c.objects.link(o); return o

def grid_terrain(name, x0, x1, y0, y1, step, hfun, mats, mfun, c):
    xs = [x0 + i * step for i in range(int((x1 - x0) / step) + 1)]; ys = [y0 + j * step for j in range(int((y1 - y0) / step) + 1)]
    V = [(x, y, hfun(x, y)) for y in ys for x in xs]; nx = len(xs); F = []; MI = []
    for j in range(len(ys) - 1):
        for i in range(nx - 1):
            a = j * nx + i; F.append((a, a + 1, a + 1 + nx, a + nx)); MI.append(mfun((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2))
    return mesh_obj(name, V, F, mats, c, MI)

def mats():
    M = {}
    M['grass'] = texmat("M_grass", "aerial_grass_rock", 4.0, tint=(0.62, 0.78, 0.40), bump=0.8, macro=0.35, sat=1.25)
    M['soil'] = texmat("M_soil", "farm_soil", 2.5, tint=(0.95, 0.82, 0.66), bump=1.0, macro=0.25)
    M['dirt'] = texmat("M_dirt", "dirt", 2.5, tint=(0.95, 0.85, 0.72), bump=0.8, macro=0.25)
    M['road'] = texmat("M_road", "gravel_road", 3.0, tint=(0.92, 0.86, 0.76), bump=0.8, macro=0.2)
    M['floor'] = texmat("M_floor", "old_wood_floor", 2.2, tint=(0.95, 0.85, 0.74), bump=0.6)
    M['wallp'] = texmat("M_wallp", "decrepit_wallpaper", 2.2, tint=(0.95, 0.92, 0.84), bump=0.3)
    M['plank'] = texmat("M_plank", "wood_planks", 1.4, tint=(0.80, 0.62, 0.46), bump=0.5)
    M['oldplank'] = texmat("M_oldplank", "weathered_brown_planks", 1.4, tint=(0.95, 0.85, 0.72), bump=0.6)
    M['brickwall'] = texmat("M_brickwall", "red_brick_03", 2.0, tint=(0.9, 0.82, 0.76), bump=0.8)
    M['plaster'] = texmat("M_plaster", "plastered_wall", 2.5, tint=(0.95, 0.90, 0.80), bump=0.4)
    M['hills'] = mountain_mat("M_hills", (0.30, 0.34, 0.12), (0.42, 0.34, 0.18))
    M['grape'] = flat("M_grape", (0.09, 0.015, 0.12), 0.35, noise=0.25, nscale=30)
    M['paste'] = flat("M_paste", (0.085, 0.012, 0.11), 0.62, noise=0.45, nscale=14)        # the bricks
    M['juice'] = flat("M_juice", (0.25, 0.03, 0.22), 0.12, noise=0.15, nscale=6)
    M['iron'] = flat("M_iron", (0.10, 0.10, 0.11), 0.5, metal=0.8, noise=0.2, nscale=15)
    M['wire'] = flat("M_wire", (0.35, 0.35, 0.36), 0.4, metal=0.9)
    M['post'] = texmat("M_post", "weathered_brown_planks", 1.0, tint=(0.75, 0.66, 0.56), bump=0.6)
    M['card'] = flat("M_card", (0.62, 0.45, 0.24), 0.8, noise=0.15, nscale=30)
    M['box_front'] = label_mat("M_boxfront", ROOT + "/assets/labels/box_front.png")
    M['box_back'] = label_mat("M_boxback", ROOT + "/assets/labels/box_back.png")
    M['poster'] = label_mat("M_poster", ROOT + "/assets/labels/poster.png", 0.85)
    M['sign'] = label_mat("M_sign", ROOT + "/assets/labels/sign.png", 0.7)
    M['glass'] = bpy.data.materials.new("M_glass"); M['glass'].use_nodes = True
    gb = M['glass'].node_tree.nodes["Principled BSDF"]; gb.inputs["Transmission Weight"].default_value = 1.0; gb.inputs["Roughness"].default_value = 0.05
    gb.inputs["Base Color"].default_value = (0.85, 0.95, 0.92, 1); gb.inputs["IOR"].default_value = 1.45
    M['liquid'] = bpy.data.materials.new("M_liquid"); M['liquid'].use_nodes = True
    lb = M['liquid'].node_tree.nodes["Principled BSDF"]; lb.inputs["Base Color"].default_value = (0.55, 0.75, 0.85, 1); lb.inputs["Roughness"].default_value = 0.1
    lb.inputs["Transmission Weight"].default_value = 0.6
    return M

def brick(name, loc, rot, M, c):
    o = box(name, BRICK, loc, M['paste'], c, bevel=0.012); o.rotation_euler.z = rot; return o

def build(save=True):
    import time as _t; T0 = _t.time()
    def tick(m): print('T', round(_t.time() - T0, 1), m, flush=True)
    s = reset(); rnd = random.Random(6)
    M = mats()
    Cy = coll("Yard"); Cv = coll("Veg"); Cs = coll("Store"); Ct = coll("Street"); Cfar = coll("Far")
    # ===================== YARD
    grid_terrain("YardGround", -220, 220, -220, 220, 2.0, height, [M['grass'], M['dirt'], M['soil']],
                 lambda x, y: 1 if math.hypot(x, (y - 4) * 1.15) < 16 else (2 if 12 < abs(x) < 90 and -60 < y < 70 else 0), Cy)
    tick('bpy.ops.mesh.primitive_grid_ad')
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=160, size=4000, location=(0, 0, 0)); ft = bpy.context.active_object; ft.name = "FarHills"
    for v in ft.data.vertices:
        r = math.hypot(v.co.x, v.co.y); n = mnoise.fractal(Vector((v.co.x / 500, v.co.y / 500, 0.2)), 0.55, 2.0, 5)
        away = smoothstep(160, 420, min(math.hypot(v.co.x - STORE.x, v.co.y - STORE.y), math.hypot(v.co.x - STREET.x, v.co.y - STREET.y)))
        v.co.z = smoothstep(240, 900, r) * (40 + 90 * (0.5 + 0.6 * n)) * away - 1.0 - 2.0 * (1 - away)
    ft.data.materials.append(M['hills'])
    for p in ft.data.polygons: p.use_smooth = True
    for uc in list(ft.users_collection): uc.objects.unlink(ft)
    Cfar.objects.link(ft)
    tick('fh_r, fh_o = gltf(')
    fh_r, fh_o = gltf(GL + "farmhouse/grab3d-farmhouse/farmhouse.glb", (0, 24, height(0, 24)), 180, 1.25, Cy, "Farmhouse")
    # vineyard: trellis rows of grape bushes with purple clusters
    gw_r, gw_o = gltf(GL + "goatwillow.glb", (0, 0, -500), 0, 1.0, Cv, "VineSrc")
    tg_r, tg_o = gltf(GL + "tuftgrass.glb", (0, 0, -500), 0, 1.0, Cv, "TuftSrc")
    oak_r, oak_o = gltf(GL + "oak/grab3d-oak-tree/oak-tree.glb", (0, 0, -500), 0, 1.0, Cv, "OakSrc")
    for r_ in (gw_r, tg_r, oak_r):
        for ch in r_.children_recursive: ch.hide_render = True
    done = set()
    for objs, rgb in ((gw_o, (0.62, 0.80, 0.42)), (tg_o, (0.55, 0.70, 0.30)), (oak_o, (0.85, 0.92, 0.70))):
        for o in objs:
            for sl in o.material_slots:
                if sl.material and sl.material.name not in done: tint_mat(sl.material, rgb, 0.8); done.add(sl.material.name)
    tick('gbm = bmesh.new()')
    _ib = bmesh.new(); bmesh.ops.create_icosphere(_ib, subdivisions=1, radius=1.0)
    ICO_V = [tuple(v.co) for v in _ib.verts]; ICO_F = [tuple(v.index for v in f.verts) for f in _ib.faces]; _ib.free()
    GV = []; GF = []      # all grape bunches in ONE mesh, built from arrays (bmesh ops on a growing mesh are quadratic)
    def grape_at(p, r):
        b0 = len(GV); GV.extend((p[0] + x * r, p[1] + y * r, p[2] + z * r) for x, y, z in ICO_V); GF.extend(tuple(b0 + i for i in f) for f in ICO_F)
    nb = 0
    tick('for side in (-1, 1):')
    for side in (-1, 1):
        for row in range(14):
            x = side * (14 + row * 2.8)
            for k in range(28):
                y = -55 + k * 4.4 + rnd.uniform(-0.3, 0.3)
                if math.hypot(x, y - 4) < 17: continue
                z = height(x, y)
                if k % 2 == 0:
                    box("VinePost", (0.10, 0.10, 1.8), (x, y - 2.2, z + 0.9), M['post'], Cy)
                inst(gw_o, (x, y, z - 0.05), rnd.uniform(0, 360), rnd.uniform(0.30, 0.36), Cv, f"Vine{side}_{row}_{k}"); nb += 1
                for gk in range(5):     # purple bunches hanging under the leaves
                    gx = x + rnd.uniform(-0.45, 0.45); gy = y + rnd.uniform(-1.4, 1.4); gz = z + rnd.uniform(0.55, 0.95)
                    for q in range(7):
                        grape_at((gx + rnd.uniform(-0.05, 0.05), gy + rnd.uniform(-0.05, 0.05), gz - q * 0.035 + rnd.uniform(-0.02, 0.02)), 0.05 * (1.0 - q * 0.07))
            # trellis wire along the row
            box("Wire", (0.012, 4.4 * 28, 0.012), (x, -55 + 4.4 * 13.5, height(x, 0) + 1.5), M['wire'], Cy)
    gme = bpy.data.meshes.new("Grapes"); gme.from_pydata(GV, [], GF); gme.materials.append(M['grape'])
    for p in gme.polygons: p.use_smooth = True
    go = bpy.data.objects.new("Grapes", gme); Cv.objects.link(go)
    print("vines", nb)
    tick('for i in range(40):')
    for i in range(40):
        x = rnd.uniform(-200, 200); y = rnd.uniform(60, 220) * rnd.choice((1, 1, -1))
        if abs(x) < 100 and -70 < y < 80: continue
        inst(oak_o, (x, y, height(x, y) - 0.1), rnd.uniform(0, 360), rnd.uniform(1.2, 1.8), Cv, f"Oak{i}")
    for i in range(300):
        x = rnd.uniform(-30, 30); y = rnd.uniform(-25, 30)
        if math.hypot(x, (y - 4) * 1.15) < 17: continue
        inst(tg_o, (x, y, height(x, y) - 0.03), rnd.uniform(0, 360), rnd.uniform(0.6, 1.2), Cv, f"Tuft{i}")
    # cooking fire with the cauldron of boiling grape juice
    tick('ca_r, ca_o = gltf(')
    ca_r, ca_o = gltf(GL + "cauldron/cauldron.glb", (-5.5, 6.0, 0), 20, 1.7, Cy, "Cauldron")
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.46, depth=0.02, location=(-5.80, 5.86, 1.15)); jl = bpy.context.active_object; jl.name = "JuiceSurface"
    jl.data.materials.append(M['juice'])
    for uc in list(jl.users_collection): uc.objects.unlink(jl)
    Cy.objects.link(jl)
    # work tables with brick moulds and fresh bricks
    tb_src = GL + "wooden_table_02/polyhaven-wooden_table_02/wooden_table_02_1k.gltf"
    for k, (x, y, r) in enumerate(((2.5, 3.0, 0), (4.4, 3.0, 0), (-1.0, 9.0, 90))):
        gltf(tb_src, (x, y, 0), r, 1.5, Cy, f"Table{k}")
    TZ = 0.8 * 1.5
    for k in range(6):
        brick(f"TableBrick{k}", (2.0 + (k % 3) * 0.42, 2.85 + (k // 3) * 0.26, TZ + BRICK[2] / 2), 0, M, Cy)
    for k in range(4):     # boxes being packed on the second table
        boxmesh_uv(f"TableBox{k}", (0.42, 0.30, 0.30), [M['box_front'], M['box_back'], M['card']], Cy).location = (4.0 + (k % 2) * 0.5, 2.9 + (k // 2) * 0.38, TZ + 0.15)
    # THE WALL of grape bricks (hook): a mountain of bricks 12 m wide, 6 m tall, towering over the agents (running bond)
    for layer in range(42):
        off = 0 if layer % 2 == 0 else BRICK[0] / 2
        for i in range(32):
            x = -5.9 + i * (BRICK[0] + 0.01) + off
            if layer > 30 and abs(x) > 5.9 - (layer - 30) * 0.45: continue      # stepped top, like a heap
            brick(f"Wall_{layer:02d}_{i:02d}", (x, 0.0 + (0.012 if (layer * 7 + i) % 5 == 0 else 0), layer * BRICK[2] + BRICK[2] / 2), 0, M, Cy)
    # smaller stacks around the yard
    for k, (x, y) in enumerate(((3.2, -2.2), (-2.6, -2.0), (5.8, 5.6))):
        for layer in range(rnd.randint(4, 8)):
            for i in range(2): brick(f"Stack{k}_{layer}_{i}", (x + i * 0.37, y, layer * BRICK[2] + BRICK[2] / 2), 0, M, Cy)
    # fence along the south edge of the yard (the laughing neighbours stand behind it)
    for k in range(-8, 9):
        x = k * 1.6; y = -9.0
        box("FencePost", (0.10, 0.10, 1.2), (x, y, 0.6), M['post'], Cy)
    for zz in (0.45, 0.95): box("FenceRail", (27.2, 0.05, 0.12), (0, -9.0, zz), M['post'], Cy)
    # notice board with the PROHIBITION poster
    box("BoardPost", (0.12, 0.12, 2.6), (-6.4, -7.6, 1.3), M['post'], Cy); box("BoardPost", (0.12, 0.12, 2.6), (-4.6, -7.6, 1.3), M['post'], Cy)
    box("Board", (2.0, 0.06, 1.6), (-5.5, -7.62, 1.9), M['oldplank'], Cy)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(-5.5, -7.66, 1.9), rotation=(math.radians(90), 0, 0)); ps = bpy.context.active_object; ps.name = "PosterYard"
    ps.scale = (1.05, 1.4, 1); ps.data.materials.append(M['poster'])
    for uc in list(ps.users_collection): uc.objects.unlink(ps)
    Cy.objects.link(ps)
    bar_src = GL + "wooden_barrels_01/polyhaven-wooden_barrels_01/wooden_barrels_01_1k.gltf"
    gltf(bar_src, (-8.5, 9.5, 0), 30, 1.0, Cy, "Barrels")
    cr_src = GL + "wooden_crate_02/polyhaven-wooden_crate_02/wooden_crate_02_1k.gltf"
    for k, (x, y, r) in enumerate(((6.5, 8.0, 10), (7.2, 9.2, 70), (-3.5, 11.5, 0))): gltf(cr_src, (x, y, 0), r, 1.4, Cy, f"Crate{k}")
    tick('# ===================== STORE ')
    # ===================== STORE INTERIOR
    sx, sy = STORE.x, STORE.y
    W_, D_, H_ = 8.0, 7.0, 3.6
    box("StoreFloor", (W_ + 0.4, D_ + 0.4, 0.2), (sx, sy, -0.1), M['floor'], Cs)
    box("StoreCeil", (W_ + 0.4, D_ + 0.4, 0.2), (sx, sy, H_ + 0.1), M['plank'], Cs)
    box("WallBack", (W_ + 0.4, 0.2, H_), (sx, sy + D_ / 2 + 0.1, H_ / 2), M['wallp'], Cs)
    box("WallL", (0.2, D_, H_), (sx - W_ / 2 - 0.1, sy, H_ / 2), M['wallp'], Cs)
    box("WallR", (0.2, D_, H_), (sx + W_ / 2 + 0.1, sy, H_ / 2), M['wallp'], Cs)
    fy = sy - D_ / 2 - 0.1            # front wall with a big window (x -3.4..-0.4) and a door (x 1.6..2.8)
    box("WallF_a", (0.6, 0.2, H_), (sx - 3.7, fy, H_ / 2), M['wallp'], Cs)
    box("WallF_b", (2.0, 0.2, H_), (sx + 0.6, fy, H_ / 2), M['wallp'], Cs)
    box("WallF_c", (1.2, 0.2, H_), (sx + 3.4, fy, H_ / 2), M['wallp'], Cs)
    box("WallF_sill", (3.0, 0.2, 0.9), (sx - 1.9, fy, 0.45), M['wallp'], Cs)
    box("WallF_top", (3.0, 0.2, 0.7), (sx - 1.9, fy, H_ - 0.35), M['wallp'], Cs)
    box("WallF_door", (1.2, 0.2, 1.1), (sx + 2.2, fy, H_ - 0.55), M['wallp'], Cs)
    box("Door", (1.2, 0.06, 2.5), (sx + 2.2, fy - 0.02, 1.25), M['plank'], Cs)
    # shelves along the back wall, crowded with grape-brick boxes (each box its own object: they vanish in S11)
    BW, BD, BH = 0.42, 0.30, 0.30
    for lv in range(5):
        z = 0.35 + lv * 0.62
        box(f"Shelf{lv}", (W_ - 0.4, 0.55, 0.05), (sx, sy + D_ / 2 - 0.3, z), M['plank'], Cs)
        for k in range(16):
            x = sx - W_ / 2 + 0.45 + k * 0.45
            b = boxmesh_uv(f"ShelfBox_{lv}_{k:02d}", (BW, BD, BH), [M['box_front'], M['box_back'], M['card']], Cs)
            b.location = (x, sy + D_ / 2 - 0.32, z + 0.025 + BH / 2)
    for k in range(5): box(f"ShelfSide{k}", (0.05, 0.55, 3.2), (sx - W_ / 2 + 0.2 + k * (W_ - 0.4) / 4, sy + D_ / 2 - 0.3, 1.6), M['plank'], Cs)
    # counter with cash register and a stack of boxes
    box("Counter", (3.6, 0.8, 1.05), (sx + 0.4, sy + 0.6, 0.525), M['plank'], Cs)
    box("CounterTop", (3.8, 0.95, 0.06), (sx + 0.4, sy + 0.6, 1.08), M['oldplank'], Cs)
    gltf(GL + "CashRegister_01/polyhaven-CashRegister_01/CashRegister_01_1k.gltf", (sx + 1.6, sy + 0.75, 1.11), 180, 1.0, Cs, "Register")
    for k in range(3):
        b = boxmesh_uv(f"CounterBox{k}", (BW, BD, BH), [M['box_front'], M['box_back'], M['card']], Cs)
        b.location = (sx - 0.9 + (k % 2) * 0.46, sy + 0.55, 1.11 + BH / 2 + (k // 2) * BH)
    gltf(GL + "vintage_cabinet_01/polyhaven-vintage_cabinet_01/vintage_cabinet_01_1k.gltf", (sx + W_ / 2 - 0.4, sy - 1.2, 0), 90, 1.0, Cs, "Hutch")
    bpy.ops.mesh.primitive_plane_add(size=1, location=(sx - W_ / 2 + 0.01, sy + 1.8, 1.9), rotation=(math.radians(90), 0, math.radians(90))); pz = bpy.context.active_object
    pz.name = "PosterStore"; pz.scale = (0.9, 1.2, 1); pz.data.materials.append(M['poster'])
    for uc in list(pz.users_collection): uc.objects.unlink(pz)
    Cs.objects.link(pz)
    # back-room corner: kitchen table with the glass jug, and a cupboard with a hinged door (S13-S15)
    kx, ky = sx - 3.0, sy - 1.6
    gltf(tb_src, (kx, ky, 0), 0, 1.25, Cs, "KitchenTable")
    KZ = 0.8 * 1.25
    jug = glass_jug("Jug", (kx + 0.15, ky, KZ), M, Cs)
    M['liquid2'] = M['liquid'].copy(); M['liquid2'].name = "M_liquid2"
    jin = glass_jug("JarIn", (kx - 0.2, ky + 1.5, 0.97), M, Cs)
    bpy.data.objects["JarInLiquid"].data.materials[0] = M['liquid2']
    # open-front cupboard shell (front faces -y; the door closes it) — a solid box would swallow the jar
    cx_, cy_ = kx - 0.2, ky + 1.55
    box("Cupboard", (1.0, 0.03, 1.9), (cx_, cy_ + 0.26, 0.95), M['oldplank'], Cs)
    for nm_, sz_, lc_ in (("CupL", (0.03, 0.55, 1.9), (cx_ - 0.485, cy_, 0.95)), ("CupR", (0.03, 0.55, 1.9), (cx_ + 0.485, cy_, 0.95)),
                          ("CupTop", (1.0, 0.55, 0.03), (cx_, cy_, 1.885)), ("CupBot", (1.0, 0.55, 0.03), (cx_, cy_, 0.015))):
        box(nm_, sz_, lc_, M['oldplank'], Cs)
    box("CupShelf", (0.94, 0.52, 0.03), (cx_, cy_, 0.955), M['plank'], Cs)
    door = bpy.data.objects.new("CupDoorHinge", None); Cs.objects.link(door); door.location = (kx - 0.7, ky + 1.27, 0.05)
    dd = box("CupDoor", (1.0, 0.04, 1.86), (0.5, 0, 0.93), M['plank'], Cs); dd.parent = door
    # calendar on the wall above the table (pages flip in S14)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(sx - W_ / 2 + 0.012, ky + 0.55, 1.95), rotation=(math.radians(90), 0, math.radians(90))); cal = bpy.context.active_object
    cal.name = "Calendar"; cal.scale = (0.55, 0.68, 1)
    cal.parent = door; cal.location = (0.5, -0.025, 1.36); cal.rotation_euler = (math.radians(90), 0, 0)   # pinned on the cupboard door (front, faces -y)
    cm = bpy.data.materials.new("M_calendar"); cm.use_nodes = True; N = cm.node_tree.nodes; L = cm.node_tree.links
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(ROOT + "/assets/labels/calendar/0001.png"); t.image.source = 'SEQUENCE'
    t.image_user.frame_duration = 20; t.image_user.frame_start = 1; t.image_user.use_auto_refresh = True
    L.new(t.outputs["Color"], N["Principled BSDF"].inputs["Base Color"]); cal.data.materials.append(cm)
    for uc in list(cal.users_collection): uc.objects.unlink(cal)
    Cs.objects.link(cal)
    # interior light: warm ceiling lamps (sun enters through the window)
    for k, x in enumerate((-2.0, 1.5)):     # in front of where people stand (y < 0): their shadows fall behind them, never a 'floating' blob in front
        bpy.ops.object.light_add(type='AREA', location=(sx + x, sy - 1.7, H_ - 0.05)); lt = bpy.context.active_object; lt.name = f"StoreLamp{k}"
        lt.data.energy = 360; lt.data.size = 2.0; lt.data.color = (1.0, 0.82, 0.6)
        for uc in list(lt.users_collection): uc.objects.unlink(lt)
        Cs.objects.link(lt)
    # street seen through the store window: a facade row across the road
    box("WinStreet", (60, 30, 0.1), (sx, sy - 18, -0.05), M['road'], Cs)
    fb = GL + "facadebay.glb"; wf = GL + "westfront/westfront.glb"
    for k in range(5): gltf(fb, (sx - 8 + k * 3.2, sy - 14, 0), 0, 1.0, Cs, f"WinFacade{k}")
    tick('# ===================== STREET')
    # ===================== STREET
    tx, ty = STREET.x, STREET.y
    box("Road", (220, 26, 0.1), (tx, ty - 6, -0.05), M['road'], Ct)
    box("Boardwalk", (220, 3.2, 0.2), (tx, ty + 6.2, 0.1), M['oldplank'], Ct)
    box("BoardwalkS", (220, 3.2, 0.2), (tx, ty - 18.2, 0.1), M['oldplank'], Ct)
    gs_r, gs_o = gltf(GL + "genstore/genstore.glb", (tx, ty + 13.0, 0.2), 180, 1.0, Ct, "GenStore")
    bpy.ops.mesh.primitive_plane_add(size=1, location=(tx, ty + 7.6, 5.6), rotation=(math.radians(90), 0, 0)); sg = bpy.context.active_object; sg.name = "StoreSign"
    sg.scale = (6.0, 1.35, 1); sg.data.materials.append(M['sign'])
    for uc in list(sg.users_collection): uc.objects.unlink(sg)
    Ct.objects.link(sg)
    xs_ = [-34, -26, -18, 14, 22, 30, 38]
    for k, x in enumerate(xs_):
        if k % 2: gltf(wf, (tx + x, ty + 13.0, 0.2), 180, 1.0, Ct, f"WestFront{k}")
        else:
            for q in range(2): gltf(fb, (tx + x - 1.6 + q * 3.2, ty + 8.0, 0.2), 180, 1.0, Ct, f"Facade{k}_{q}")
    for k, x in enumerate(range(-44, 46, 8)):          # opposite side of the street
        if k % 2: gltf(wf, (tx + x, ty - 24.5, 0.2), 0, 1.0, Ct, f"WestFrontS{k}")
        else:
            for q in range(2): gltf(fb, (tx + x - 1.6 + q * 3.2, ty - 20.0, 0.2), 0, 1.0, Ct, f"FacadeS{k}_{q}")
    # cross street (the queue wraps around the corner at x = tx + 46)
    box("RoadX", (20, 140, 0.1), (tx + 56, ty, -0.04), M['road'], Ct)
    box("BoardwalkX", (3.2, 60, 0.2), (tx + 46.4, ty + 36, 0.1), M['oldplank'], Ct)
    for k in range(6): gltf(fb, (tx + 44.5, ty + 18 + k * 3.2, 0.2), 90, 1.0, Ct, f"FacadeX{k}")
    box("StreetGround", (600, 600, 0.1), (tx, ty, -0.2), M['dirt'], Ct)
    tick('cycles(12, 0.04)')
    cycles(12, 0.04)
    s.view_layers[0].use_pass_mist = True
    s.world = None
    if save: bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/world.blend", compress=False)
    return s

def glass_jug(name, loc, M, c):
    """one-gallon glass jug (lathe profile) with a liquid inside whose colour is animated per shot (M_liquid)"""
    prof = [(0.0, 0.0), (0.19, 0.0), (0.205, 0.02), (0.21, 0.30), (0.195, 0.38), (0.175, 0.41), (0.178, 0.44), (0.165, 0.44), (0.16, 0.41)]   # wide-mouth one-gallon glass jar (open top)
    def lathe(pr, nm, mat, scale=1.0):
        bm = bmesh.new(); rings = []; n = 32
        for (r, z) in pr:
            ring = [bm.verts.new((r * scale * math.cos(2 * math.pi * k / n), r * scale * math.sin(2 * math.pi * k / n), z)) for k in range(n)]; rings.append(ring)
        for a, b in zip(rings[:-1], rings[1:]):
            for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
        me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.materials.append(mat)
        for p in me.polygons: p.use_smooth = True
        o = bpy.data.objects.new(nm, me); c.objects.link(o); o.location = loc; return o
    j = lathe(prof, name, M['glass'])
    lq = lathe([(0.0, 0.012), (0.195, 0.012), (0.2, 0.30), (0.0, 0.30)], name + "Liquid", M['liquid'])
    return j

if __name__ == "__main__":
    import os
    build(); print("WORLD SAVED")
