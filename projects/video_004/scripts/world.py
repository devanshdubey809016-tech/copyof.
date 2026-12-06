# Builds the persistent world for video_004 "Empty Fort" and saves world.blend.
# Layout (metres, Z up): city wall along X, outer face y=-7, inner face y=+7, top z=11.
# Outside plain: y < -7 (army approaches along -y). Inside city: y > 7. Gate tunnel at x=0.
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

def mountain_mat():
    """Stylised desert mountains: sand on gentle slopes, darker rock on steep ones, broad variation only (no
    fine texture that would crawl at 500+ m)."""
    m = bpy.data.materials.new("M_mountain"); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sep.inputs["Vector"])
    sl = N.new("ShaderNodeMapRange"); sl.inputs["From Min"].default_value = 0.985; sl.inputs["From Max"].default_value = 0.86; L.new(sep.outputs["Z"], sl.inputs["Value"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.0035; nz.inputs["Detail"].default_value = 2.0; L.new(geo.outputs["Position"], nz.inputs["Vector"])
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 0.02; nz2.inputs["Detail"].default_value = 1.0; L.new(geo.outputs["Position"], nz2.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = 'RGBA'; L.new(sl.outputs["Result"], mx.inputs["Factor"])
    mx.inputs["A"].default_value = (0.56, 0.36, 0.19, 1); mx.inputs["B"].default_value = (0.26, 0.17, 0.11, 1)
    v1 = N.new("ShaderNodeMapRange"); v1.inputs["To Min"].default_value = 0.72; v1.inputs["To Max"].default_value = 1.15; L.new(nz.outputs["Fac"], v1.inputs["Value"])
    v2 = N.new("ShaderNodeMapRange"); v2.inputs["To Min"].default_value = 0.93; v2.inputs["To Max"].default_value = 1.05; L.new(nz2.outputs["Fac"], v2.inputs["Value"])
    mul = N.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs["Factor"].default_value = 1
    L.new(mx.outputs["Result"], mul.inputs["A"]); L.new(v1.outputs["Result"], mul.inputs["B"])
    mul2 = N.new("ShaderNodeMix"); mul2.data_type = 'RGBA'; mul2.blend_type = 'MULTIPLY'; mul2.inputs["Factor"].default_value = 1
    L.new(mul.outputs["Result"], mul2.inputs["A"]); L.new(v2.outputs["Result"], mul2.inputs["B"])
    L.new(mul2.outputs["Result"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.95
    return m

def mats():
    M = {}
    M['brick'] = texmat("M_brick", "castle_brick_02_white", 3.4, tint=(0.74, 0.70, 0.66), bump=1.2)
    M['brick_dark'] = texmat("M_brick_dark", "castle_brick_02_white", 3.4, tint=(0.50, 0.47, 0.45), bump=1.2)
    M['stone'] = texmat("M_stone", "aerial_rocks_02", 3.0, tint=(0.85, 0.80, 0.72), bump=1.0)
    M['ground'] = texmat("M_ground", "dry_ground_rocks", 4.5, tint=(0.95, 0.84, 0.70), bump=0.9, macro=0.4)
    M['road'] = texmat("M_road", "dry_ground_rocks", 2.0, tint=(0.70, 0.56, 0.42), bump=0.6, macro=0.25)
    M['street'] = texmat("M_street", "dry_ground_rocks", 2.5, tint=(0.84, 0.74, 0.62), bump=0.8, macro=0.25)
    M['tile'] = texmat("M_tile", "grey_roof_tiles_02", 1.4, tint=(0.62, 0.64, 0.68), bump=1.0, sat=0.3)
    M['plaster'] = texmat("M_plaster", "painted_plaster_wall", 2.0, tint=(0.98, 0.95, 0.88), bump=0.6)
    M['redwood'] = texmat("M_redwood", "weathered_brown_planks", 1.2, tint=(1.0, 0.42, 0.32), bump=0.5, coord='object', sat=1.3)
    M['redwood_w'] = texmat("M_redwood_w", "weathered_brown_planks", 1.2, tint=(1.0, 0.42, 0.32), bump=0.5, sat=1.3)
    M['timber'] = texmat("M_timber", "wood_planks", 1.5, tint=(0.55, 0.40, 0.30), bump=0.5)
    M['wood'] = texmat("M_wood", "wood_planks", 1.2, tint=(0.95, 0.80, 0.62), bump=0.5)
    M['paper'] = flat("M_paper", (0.93, 0.88, 0.74), 0.8)
    M['gold'] = flat("M_gold", (0.85, 0.62, 0.25), 0.3, metal=1.0, noise=0.1)
    M['bronze'] = flat("M_bronze", (0.55, 0.38, 0.20), 0.35, metal=1.0, noise=0.2)
    M['iron'] = flat("M_iron", (0.25, 0.25, 0.27), 0.5, metal=0.8)
    M['leaf'] = flat("M_leaf", (0.20, 0.32, 0.16), 0.7, noise=0.25, nscale=8)
    M['clay'] = flat("M_clay", (0.50, 0.38, 0.27), 0.8, noise=0.15)
    M['hide'] = flat("M_hide", (0.86, 0.76, 0.58), 0.6, noise=0.12, nscale=6)
    M['drumred'] = flat("M_drumred", (0.55, 0.08, 0.06), 0.35, noise=0.06)
    M['mountain'] = mountain_mat()
    M['black'] = flat("M_dark", (0.03, 0.025, 0.025), 0.9, noise=0)
    return M

REMAP_TOWER = {'tile': 'tile', 'timber': 'redwood_w', 'plaster': 'plaster', 'paper': 'paper', 'wood': 'redwood_w', 'iron': 'iron', 'stone': 'stone', 'clay': 'clay', 'leaf': 'leaf'}
REMAP_HOUSE = {'tile': 'tile', 'timber': 'timber', 'plaster': 'plaster', 'paper': 'paper', 'wood': 'wood', 'iron': 'iron', 'stone': 'stone', 'clay': 'clay', 'leaf': 'leaf'}

def remap(objs, M, table):
    for o in objs:
        if o.type != 'MESH': continue
        for i, slot in enumerate(o.material_slots):
            if slot.material is None: continue
            key = slot.material.name.split('.')[0]
            if key in table: o.material_slots[i].material = M[table[key]]

def place(fname, loc, rot=0, scale=1.0, M=None, table=REMAP_HOUSE, c=None, name=None):
    root, objs = import_glb(GL + fname + ".glb", loc=loc, rot=(0, 0, math.radians(rot)), scale=scale, c=c, name=name)
    if M: remap(objs, M, table)
    return root

def bool_cut(target, cutter):
    md = target.modifiers.new("cut", "BOOLEAN"); md.object = cutter; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'
    cutter.hide_render = True; cutter.hide_viewport = True

GATE_W = 2.67     # leaf width; fixed posts fill 2.67..3.0, so an opened leaf (90 deg) lies flat inside the passage

def door_leaf(name, side, M, c):
    """Rectangular gate leaf 2.67 x 6 m (the arch above is a fixed tympanum, so opened leaves fit under the vault).
    side=-1 -> hinge at x=+2.67, side=+1 -> hinge at x=-2.67. Local u: 0..W from the hinge."""
    W_ = GATE_W
    pts = [(0, 0), (W_, 0), (W_, 6.0), (0, 6.0)]
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((side * u, 0, z)) for u, z in pts]
    f = bm.faces.new(vs if side > 0 else list(reversed(vs)))
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); ext = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0.30, 0), verts=ext); bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); c.objects.link(o); o.data.materials.append(M['redwood'])
    for p in o.data.polygons: p.use_smooth = False
    stud = bpy.data.meshes.get("stud_me")
    if stud is None:
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.07); stud = bpy.data.meshes.new("stud_me"); bm.to_mesh(stud); bm.free()
        stud.materials.append(M['gold'])
    for iz in range(7):
        z = 0.6 + iz * 0.8
        for iu in range(4):
            u = 0.35 + iu * 0.66
            s_ = bpy.data.objects.new("stud", stud); c.objects.link(s_); s_.parent = o; s_.location = (side * u, -0.02, z)
    for z in (1.2, 4.8):
        b = box("band", (W_, 0.06, 0.16), (side * W_ / 2, -0.03, z), M['iron'], c); b.parent = o
    ring = box("ring", (0.08, 0.08, 0.5), (side * (W_ - 0.4), -0.08, 3.2), M['gold'], c); ring.parent = o
    o.location = (side * -W_, -6.6, 0)    # hinge
    return o

def gate_fixed_parts(M, c):
    """Posts beside the leaves and the arched tympanum board above them (fixed)."""
    for sx in (-1, 1): box("GatePost", (3.0 - GATE_W - 0.01, 0.30, 6.0), (sx * (GATE_W + (3.0 - GATE_W) / 2), -6.77, 3.0), M["redwood"], c)   # in front of the leaf plane: the hinge edge never overlaps it
    bm = bmesh.new(); ring = []
    for k in range(25):
        a = math.pi * k / 24; ring.append(bm.verts.new((2.995 * math.cos(a), 0, 6.0 + 2.995 * math.sin(a))))
    f = bm.faces.new(ring)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); ext = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0.3, 0), verts=ext); bm.normal_update()
    me = bpy.data.meshes.new("GateTympanum"); bm.to_mesh(me); bm.free(); me.materials.append(M['redwood'])
    o = bpy.data.objects.new("GateTympanum", me); c.objects.link(o); o.location = (0, -6.6, 0)
    beam = box("GateLintel", (6.0, 0.4, 0.3), (0, -6.45, 6.17), M["timber"], c)
    for k in range(5):
        a = math.pi * (k + 0.5) / 5
        st = bpy.data.objects.new("tstud", bpy.data.meshes["stud_me"]); c.objects.link(st); st.location = (2.0 * math.cos(a), -6.62, 6.0 + 2.0 * math.sin(a))

def build(save=True):
    s = reset()
    M = mats()
    Cw = coll("World"); Cin = coll("Inside"); Cout = coll("Outside"); Cprops = coll("Props")
    # ---------------- ground
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -400, 0)); g = bpy.context.active_object; g.name = "GroundOut"
    g.scale = (1600, 800, 1); bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=60); bpy.ops.object.mode_set(mode='OBJECT')
    tx = bpy.data.textures.new("hills", 'CLOUDS'); tx.noise_scale = 1.6
    for v in g.data.vertices:   # gentle undulation far away, flat near the wall
        d = max(0.0, (-v.co.y - 120) / 300.0)
        v.co.z = d * d * 6.0 * (math.sin(v.co.x * 0.013) + math.cos(v.co.y * 0.017 + 1.3)) - 0.02 * (v.co.y > -8)
    g.data.materials.append(M['ground']); Cw.objects.link(g); bpy.context.scene.collection.objects.unlink(g)
    road = box("Road", (9, 700, 0.04), (0, -357, 0.005), M['road'], Cw)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 100, 0)); gi = bpy.context.active_object; gi.name = "GroundIn"
    gi.scale = (400, 186, 1); bpy.ops.object.transform_apply(scale=True); gi.location.z = 0.01
    gi.data.materials.append(M['street']); Cin.objects.link(gi); bpy.context.scene.collection.objects.unlink(gi)
    # ---------------- city wall with gate tunnel
    wall = box("Wall", (260, 14, 11), (0, 0, 5.5), M['brick'], Cw)
    cut1 = box("cut1", (6.0, 40, 6.0), (0, 0, 3.0)); bpy.ops.mesh.primitive_cylinder_add(radius=3.0, depth=40, location=(0, 0, 6.0), rotation=(math.radians(90), 0, 0), vertices=48)
    cut2 = bpy.context.active_object
    bool_cut(wall, cut1); bool_cut(wall, cut2)
    # tunnel lining (darker brick barrel) for depth
    pav = texmat("M_paving", "castle_brick_02_white", 1.6, tint=(0.55, 0.50, 0.46), bump=1.0)
    box("TunnelFloor", (6.4, 16.0, 0.08), (0, 0, 0.02), pav, Cw)
    plinth = box("Plinth", (260.4, 14.4, 1.6), (0, 0, 0.8), M['brick_dark'], Cw)
    c3 = box("cut3", (6.7, 40, 6.0), (0, 0, 3.0)); bool_cut(plinth, c3)   # wider than the tunnel: no coplanar faces (they rendered black)
    # string course + crenellations (outer), low parapet (inner)
    box("Course", (260.6, 14.6, 0.35), (0, 0, 10.9), M['brick_dark'], Cw)
    me = bpy.data.meshes.new("merlon"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bm.to_mesh(me); bm.free()
    me.materials.append(M['brick'])
    for i in range(-50, 51):
        x = i * 2.6
        if abs(x) < 8.5: continue   # leave the terrace in front of the gate tower open (railing there)
        o = bpy.data.objects.new("merlon", me); Cw.objects.link(o); o.location = (x, -6.55, 11.0 + 0.8); o.scale = (1.5, 0.8, 1.6)
    inner = box("InnerParapet", (260, 0.6, 1.0), (0, 6.7, 11.5), M['brick'], Cw)
    walk = box("Walkway", (259.8, 13.0, 0.08), (0, 0, 11.04), M['street'], Cw)
    # ---------------- gate doors (outer face), opened by shots
    for side in (-1, 1):
        d = door_leaf(f"Door{'L' if side < 0 else 'R'}", side, M, Cw)
    gate_fixed_parts(M, Cw)
    # arch frame (stone voussoir ring)
    bpy.ops.mesh.primitive_torus_add(major_radius=3.35, minor_radius=0.38, location=(0, -7.05, 6.0), rotation=(math.radians(90), 0, 0), major_segments=48, minor_segments=8)
    arc = bpy.context.active_object; arc.scale = (1, 1, 1); arc.data.materials.append(M['stone'])
    bm = bmesh.new(); bm.from_mesh(arc.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.05 and False], context='VERTS')
    bm.to_mesh(arc.data); bm.free()
    cutb = box("cutb", (12, 4, 6.0), (0, -7.05, 3.0)); bool_cut(arc, cutb)
    for o in (arc,):
        for uc in list(o.users_collection): uc.objects.unlink(o)
        Cw.objects.link(o)
    for sx in (-1, 1): box("Jamb", (0.7, 0.7, 6.0), (sx * 3.35, -7.05, 3.0), M['stone'], Cw)
    # name plaque above the gate
    plq = box("Plaque", (4.2, 0.25, 1.4), (0, -7.15, 9.8), M['redwood'], Cw, bevel=0.05)
    bpy.ops.object.text_add(location=(0, -7.3, 9.82), rotation=(math.radians(90), 0, 0)); t = bpy.context.active_object
    t.data.body = "西城"; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = 1.0; t.data.extrude = 0.02
    fnt = None
    for p in ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", "/usr/share/fonts/truetype/arphic/uming.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
        if os.path.exists(p): fnt = bpy.data.fonts.load(p); break
    if fnt: t.data.font = fnt
    t.data.materials.append(M['gold']); t.name = "PlaqueText"
    for uc in list(t.users_collection): uc.objects.unlink(t)
    Cw.objects.link(t)
    # ---------------- gate tower on top
    place("feudal-japan-castle-town-corner-turret-02dc2796", (0, 1.8, 11.0), 0, 1.95, M, REMAP_TOWER, Cw, "GateTower")
    rail_y = -6.45
    for i in range(15):
        x = -7.0 + i * 1.0
        box("RailPost", (0.14, 0.14, 0.7), (x, rail_y, 11.38), M['redwood_w'], Cw)
    box("RailTop", (14.2, 0.16, 0.10), (0, rail_y, 11.75), M['redwood_w'], Cw)
    box("RailMid", (14.2, 0.08, 0.06), (0, rail_y, 11.42), M['redwood_w'], Cw)
    box("Dais", (4.2, 2.6, 0.3), (0, -4.9, 11.2), M['redwood_w'], Cw, bevel=0.03)
    for sx in (-1, 1): box("TerraceEnd", (1.5, 0.8, 1.6), (sx * 7.9, -6.55, 11.8), M['brick'], Cw)
    # terrace mat + Zhuge's table, zither, incense
    box("Mat", (3.4, 2.2, 0.03), (0, -4.9, 11.37), flat("M_mat", (0.62, 0.50, 0.30), 0.9, noise=0.15, nscale=20), Cprops)
    tab = box("ZitherTable", (2.0, 0.55, 0.06), (0, -5.55, 11.78), M['redwood_w'], Cprops, bevel=0.02)
    for sx in (-1, 1):
        for sy in (-1, 1): box("TableLeg", (0.07, 0.07, 0.38), (sx * 0.9, -5.55 + sy * 0.2, 11.58), M['redwood_w'], Cprops)
    zq = box("Zither", (1.65, 0.30, 0.07), (0, -5.55, 11.85), flat("M_qin", (0.10, 0.06, 0.05), 0.25, noise=0.1, nscale=30), Cprops, bevel=0.03)
    for k in range(7):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0045, depth=1.55, location=(0, -5.67 + k * 0.04, 11.892), rotation=(0, math.radians(90), 0), vertices=6)
        st = bpy.context.active_object; st.data.materials.append(flat("M_string", (0.95, 0.88, 0.70), 0.3, noise=0)); st.name = "String"
        for uc in list(st.users_collection): uc.objects.unlink(st)
        Cprops.objects.link(st)
    for k in range(13):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012, location=(-0.7 + k * 0.1, -5.72, 11.895), segments=8, ring_count=4)
        hui = bpy.context.active_object; hui.data.materials.append(flat("M_hui", (0.95, 0.95, 0.92), 0.2, noise=0))
        for uc in list(hui.users_collection): uc.objects.unlink(hui)
        Cprops.objects.link(hui)
    # incense burner (bronze tripod censer)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=(1.55, -5.7, 11.75), segments=20, ring_count=10); cen = bpy.context.active_object; cen.scale = (1, 1, 0.75)
    cen.data.materials.append(M['bronze']); cen.name = "Censer"
    for k in range(3):
        a = k * 2.094; box("CenserLeg", (0.03, 0.03, 0.3), (1.55 + 0.11 * math.cos(a), -5.7 + 0.11 * math.sin(a), 11.55), M['bronze'], Cprops)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.135, depth=0.03, location=(1.55, -5.7, 11.86)); lid = bpy.context.active_object; lid.data.materials.append(M['bronze'])
    for o in (cen, lid):
        for uc in list(o.users_collection): uc.objects.unlink(o)
        Cprops.objects.link(o)
    box("CenserStand", (0.5, 0.5, 0.1), (1.55, -5.7, 11.42), M['redwood_w'], Cprops)
    # ---------------- inner stair ramp up the inner face (x 14..38)
    for i in range(44):
        z = (i + 1) * 0.25; x = 14 + i * 0.55
        box("Step", (0.56, 3.4, z), (x, 8.8, z / 2), M['brick'], Cin)
    box("StairWall", (24.5, 0.4, 0.9), (26.1, 10.6, 0), M['brick'], Cin)
    # ---------------- war drums on the wall top (left of tower) + banners
    for k, x in enumerate((-12.0, -15.5)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.85, depth=1.2, location=(x, -3.5, 12.6), rotation=(math.radians(90), 0, 0), vertices=40)
        dr = bpy.context.active_object; dr.name = f"Drum{k}"; dr.data.materials.append(M['drumred'])
        for sy in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.86, depth=0.04, location=(x, -3.5 + sy * 0.6, 12.6), rotation=(math.radians(90), 0, 0), vertices=40)
            hd = bpy.context.active_object; hd.data.materials.append(M['hide'])
            for uc in list(hd.users_collection): uc.objects.unlink(hd)
            Cprops.objects.link(hd); hd.parent = None
        for uc in list(dr.users_collection): uc.objects.unlink(dr)
        Cprops.objects.link(dr)
        box("DrumStand", (1.6, 1.6, 0.12), (x, -3.5, 11.75), M['timber'], Cprops)
        for sx in (-1, 1): box("DrumLegs", (0.12, 0.12, 0.7), (x + sx * 0.7, -3.5, 11.4), M['timber'], Cprops)
    # wall-top banners (hidden later)
    flagmat = flat("M_flag", (0.55, 0.045, 0.03), 0.8, noise=0.10, nscale=4)
    for i, x in enumerate([-60, -45, -30, -18, 18, 30, 45, 60]):
        pole = box(f"BannerPole{i}", (0.12, 0.12, 6.0), (x, -5.6, 14.0), M['timber'], Cw)
        fin = box(f"BannerFinial{i}", (0.2, 0.2, 0.2), (x, -5.6, 17.1), M['gold'], Cw); fin.parent = pole
        # flag cloth: hoisted on the pole (inner edge touches the pole), ripples along its length, pinned at the pole
        fw, fh, x0, ztop = 2.2, 1.5, x + 0.06, 16.85
        me = bpy.data.meshes.new(f"flag_me{i}"); nu, nv = 22, 10
        verts = [(x0 + fw * u / nu, -5.6, ztop - fh * v / nv) for v in range(nv + 1) for u in range(nu + 1)]
        faces = [(v * (nu + 1) + u, v * (nu + 1) + u + 1, (v + 1) * (nu + 1) + u + 1, (v + 1) * (nu + 1) + u) for v in range(nv) for u in range(nu)]
        me.from_pydata(verts, [], faces); me.materials.append(flagmat)
        fl = bpy.data.objects.new(f"BannerFlag{i}", me); Cw.objects.link(fl)
        vg = fl.vertex_groups.new(name="free")
        for k, co in enumerate(verts): vg.add([k], min(1.0, ((co[0] - x0) / fw) ** 1.3), 'REPLACE')
        wv = fl.modifiers.new("wave", "WAVE"); wv.use_normal = True; wv.use_normal_x = False; wv.use_normal_y = True; wv.use_normal_z = False
        wv.use_x = True; wv.use_y = False; wv.start_position_object = None; wv.vertex_group = "free"
        wv.height = 0.22; wv.width = 0.9; wv.narrowness = 1.2; wv.speed = -0.06; wv.time_offset = -i * 7; wv.use_cyclic = True
        sb = fl.modifiers.new("sol", "SOLIDIFY"); sb.thickness = 0.015
        fl.parent = pole; fl.matrix_parent_inverse = pole.matrix_world.inverted()
    # ---------------- inside street
    random.seed(4)
    houses = ["korean-hanok-village-and-street-hanok-main-house-58d31dd2", "korean-hanok-village-and-street-hanok-side-wing-13e49593", "korean-hanok-village-and-street-village-gate-house-94dd896b"]
    y = 24
    while y < 150:
        for sx in (-1, 1):
            h = random.choice(houses)
            place(h, (sx * (13 + random.uniform(0, 1.5)), y + random.uniform(-1, 1), 0), -90 * sx, 1.0, M, REMAP_HOUSE, Cin)
        y += 13
    for i in range(6):
        sx = -1 if i % 2 == 0 else 1
        place("korean-hanok-village-and-street-market-stall-with-awni-064ed223", (sx * 7.0, 26 + i * 11, 0), -90 * sx, 1.15, M, REMAP_HOUSE, Cin)
    for i in range(10):
        sx = random.choice((-1, 1))
        place("korean-hanok-village-and-street-pine-tree-3a5a94a4", (sx * random.uniform(20, 30), random.uniform(15, 140), 0), random.uniform(0, 360), random.uniform(1.4, 2.2), M, REMAP_HOUSE, Cin)
    # ---------------- outside: stele with the date, mountains, scattered rocks/shrubs
    sm = texmat("M_stele", "castle_brick_02_white", 6.0, tint=(0.52, 0.50, 0.48), bump=0.3)
    sm2 = flat("M_stele2", (0.36, 0.35, 0.34), 0.7, noise=0.18, nscale=6)
    st = box("Stele", (2.3, 0.5, 3.4), (7.5, -40, 0.5 + 1.7), sm2, Cout, bevel=0.08)
    box("SteleBase", (3.0, 1.2, 0.5), (7.5, -40, 0.25), sm2, Cout, bevel=0.06)
    capm = box("SteleCap", (2.7, 0.75, 0.38), (7.5, -40, 4.08), M['tile'], Cout, bevel=0.1)
    for k, (txt, z, sz) in enumerate((("CHINA", 3.05, 0.5), ("228 AD", 1.85, 0.74))):
        bpy.ops.object.text_add(location=(7.5, -40.26, z), rotation=(math.radians(90), 0, 0)); tt = bpy.context.active_object
        tt.data.body = txt; tt.data.align_x = 'CENTER'; tt.data.align_y = 'CENTER'; tt.data.size = sz; tt.data.extrude = 0.01
        f2 = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
        if os.path.exists(f2): tt.data.font = bpy.data.fonts.load(f2, check_existing=True)
        tt.data.materials.append(flat("M_redpaint", (0.75, 0.08, 0.04), 0.6, noise=0.08)); tt.name = f"SteleText{k}"
        for uc in list(tt.users_collection): uc.objects.unlink(tt)
        Cout.objects.link(tt)
    from mathutils import noise as mnoise
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=220, y_subdivisions=220, size=5200, location=(0, 0, 0)); ft = bpy.context.active_object; ft.name = "FarTerrain"
    for v in ft.data.vertices:
        r = math.hypot(v.co.x * 0.8, v.co.y)
        m = max(0.0, min(1.0, (r - 650) / 700.0))
        n = mnoise.fractal(Vector((v.co.x / 900, v.co.y / 900, 0.3)), 0.55, 2.1, 6)
        ridge = 1 - abs(mnoise.noise(Vector((v.co.x / 520, v.co.y / 520, 2.0))))
        v.co.z = m * m * (260 * (0.55 + 0.6 * n) + 220 * ridge ** 3) - 2.0
    ft.data.materials.append(M['mountain'])
    for p in ft.data.polygons: p.use_smooth = True
    for uc in list(ft.users_collection): uc.objects.unlink(ft)
    Cout.objects.link(ft)
    rockme = bpy.data.meshes.new("rock"); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
    for v in bm.verts: v.co *= random.uniform(0.7, 1.2)
    bm.to_mesh(rockme); bm.free(); rockme.materials.append(M['stone'])
    shrubme = bpy.data.meshes.new("shrub"); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.6)
    for v in bm.verts: v.co *= random.uniform(0.75, 1.25)
    bm.to_mesh(shrubme); bm.free(); shrubme.materials.append(flat("M_shrub", (0.32, 0.30, 0.14), 0.9, noise=0.3, nscale=10))
    for i in range(500):
        x = random.uniform(-160, 160); y = random.uniform(-420, -12)
        if abs(x) < 7: continue
        o = bpy.data.objects.new("rock" if i % 3 else "shrub", rockme if i % 3 else shrubme); Cout.objects.link(o)
        sc = random.uniform(0.3, 1.4) * (1 if i % 3 else 0.8); o.location = (x, y, sc * 0.15); o.scale = (sc, sc * random.uniform(0.7, 1.3), sc * 0.6); o.rotation_euler.z = random.uniform(0, 6)
    # ---------------- street dressing
    props = [("feudal-japan-castle-town-spear-rack-069f77ef", 1.0), ("feudal-japan-castle-town-fire-bucket-rack-21ed66c0", 1.0),
             ("feudal-japan-castle-town-barricade-trestle-300baf1c", 1.0), ("korean-hanok-village-and-street-clay-roof-tile-stack-f7d92f3d", 1.0),
             ("korean-hanok-village-and-street-persimmon-drying-rack-e6c7ede2", 1.0), ("feudal-japan-castle-town-market-stall-counter-4bd0f198", 1.0)]
    random.seed(11)
    for i in range(22):
        f, sc = props[i % len(props)]; sx = -1 if (i * 7) % 2 else 1
        place(f, (sx * random.uniform(8.5, 10.5), 14 + i * 5.5 + random.uniform(-1, 1), 0), -90 * sx + random.uniform(-15, 15), sc, M, REMAP_HOUSE, Cin)
    for i in range(4):
        place("korean-hanok-village-and-street-persimmon-tree-ec7be2f6", ((-1) ** i * random.uniform(9, 11), 30 + i * 22, 0), random.uniform(0, 360), 1.6, M, REMAP_HOUSE, Cin)
    place("korean-hanok-village-and-street-well-head-2795f6c1", (-5.0, 58, 0), 0, 1.0, M, REMAP_HOUSE, Cin)
    def gltf(path, loc, rot=0, sc=1.0, c=Cin):
        before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
        for o in [o for o in bpy.data.objects if o not in before]:
            for uc in list(o.users_collection): uc.objects.unlink(o)
            c.objects.link(o)
            if o.parent is None: o.location = Vector(loc) + o.location; o.rotation_euler.z += math.radians(rot); o.scale = (sc, sc, sc)
    PH = ROOT + "/assets/ph/"
    barrel = PH + "Barrel_01/polyhaven-Barrel_01/Barrel_01_1k.gltf"; crate = PH + "wooden_crate_02/polyhaven-wooden_crate_02/wooden_crate_02_1k.gltf"
    wine = PH + "wine_barrel_01/polyhaven-wine_barrel_01/wine_barrel_01_1k.gltf"
    for i in range(14):
        sx = 1 if i % 2 else -1; y = 12 + i * 7 + random.uniform(0, 3)
        gltf((barrel, crate, wine)[i % 3], (sx * random.uniform(9.0, 10.5), y, 0), random.uniform(0, 360), random.uniform(0.9, 1.15))
        if i % 3 == 1: gltf(crate, (sx * random.uniform(9.0, 10.5), y + 1.1, 0), random.uniform(0, 360), 0.8)
    # outside the gate too: a few barrels/crates and a trestle by the road (life at the wall foot)
    for i, (x, y) in enumerate(((-9, -12), (-10.5, -13.5), (9.5, -11), (11, -12.5), (-14, -10))):
        gltf((barrel, crate, wine)[i % 3], (x, y, 0), random.uniform(0, 360), 1.0, Cout)
    # red paper lanterns along the street
    lmat = flat("M_lantern", (0.85, 0.12, 0.06), 0.6, emit=(1.0, 0.35, 0.12), emit_str=0.0, noise=0.05)
    for i in range(10):
        sx = 1 if i % 2 else -1; y = 16 + i * 10
        box("LanternPost", (0.12, 0.12, 3.6), (sx * 8.2, y, 1.8), M['timber'], Cin)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.32, location=(sx * 8.2 - sx * 0.5, y, 3.1), segments=16, ring_count=10); lo = bpy.context.active_object
        lo.scale = (1, 1, 1.25); lo.data.materials.append(lmat); lo.name = "Lantern"
        for uc in list(lo.users_collection): uc.objects.unlink(lo)
        Cin.objects.link(lo)
        box("LanternArm", (0.6, 0.06, 0.06), (sx * 8.2 - sx * 0.3, y, 3.55), M['timber'], Cin)
    # ---------------- cloud layer (camera-visible only; casts nothing, lights nothing)
    cm = bpy.data.materials.new("M_clouds"); cm.use_nodes = True; N = cm.node_tree.nodes; L = cm.node_tree.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.6, 1.0)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.0011; nz.inputs["Detail"].default_value = 9; nz.inputs["Roughness"].default_value = 0.62
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 0.0035; nz2.inputs["Detail"].default_value = 6
    L.new(mp.outputs["Vector"], nz.inputs["Vector"]); L.new(mp.outputs["Vector"], nz2.inputs["Vector"])
    mx = N.new("ShaderNodeMath"); mx.operation = 'MULTIPLY_ADD'; mx.inputs[1].default_value = 0.75
    L.new(nz.outputs["Fac"], mx.inputs[0]); L.new(nz2.outputs["Fac"], mx.inputs[2])
    mx2 = N.new("ShaderNodeMath"); mx2.operation = 'MULTIPLY'; mx2.inputs[1].default_value = 0.0; L.new(nz2.outputs["Fac"], mx2.inputs[0])
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.80; rp.color_ramp.elements[1].position = 0.95
    L.new(mx.outputs[0], rp.inputs["Fac"])
    sh = N.new("ShaderNodeValToRGB"); sh.color_ramp.elements[0].position = 0.80; sh.color_ramp.elements[0].color = (0.80, 0.82, 0.88, 1)
    sh.color_ramp.elements[1].position = 1.0; sh.color_ramp.elements[1].color = (1.0, 0.98, 0.95, 1); L.new(mx.outputs[0], sh.inputs["Fac"])
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0; L.new(sh.outputs["Color"], em.inputs["Color"])
    em["base"] = 1.0; em.name = "CloudEmit"
    tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader")
    L.new(rp.outputs["Color"], ms.inputs["Fac"]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -400, 900)); cp = bpy.context.active_object; cp.name = "CloudLayer"
    cp.scale = (9000, 9000, 1); bpy.ops.object.transform_apply(scale=True); cp.data.materials.append(cm)
    cp.visible_shadow = False; cp.visible_diffuse = False; cp.visible_glossy = False; cp.visible_transmission = False; cp.visible_volume_scatter = False
    for uc in list(cp.users_collection): uc.objects.unlink(cp)
    Cw.objects.link(cp)
    # ---------------- render defaults
    cycles(12, 0.04)
    s.view_layers[0].use_pass_mist = True
    s.world = None
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=ROOT + "/world.blend", compress=False)
    return s

if __name__ == "__main__":
    import os
    build()
    print("WORLD SAVED")
