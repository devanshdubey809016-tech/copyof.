"""Prepare the library characters for video_003 (run with bpy):  python3 prep_chars.py OUTDIR
  kojiro   grab3d 'Samurai' (CC0): clean rig, decimated, the sheathed sword split off into rigid hilt / saya props on the hip bone
  musashi  BlenderKit ronin (Royalty Free): clean rig, no hat (face visible), white hachimaki headband (rigid, head bone) + its two halves
  boatman  ronin variant: straw hat kept, cloth re-dyed ochre/brown
  judge    ronin variant: no hat, cloth re-dyed charcoal / dark indigo (formal)
Each -> OUTDIR/<name>.blend with one armature named <NAME> (identity transform) and its meshes / props."""
import bpy, bmesh, sys, os, math, colorsys
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_tools as R
import maps

OUT = os.path.abspath(sys.argv[-1]); os.makedirs(OUT, exist_ok=True)
KOJ_SRC = '/home/claude/assets/raw/g3d_samurai/grab3d-samurai/samurai-rigged.blend'
RONIN_SRC = [os.path.join(dp, f) for dp, _, fs in os.walk('/home/claude/assets/raw/bk_samurai') for f in fs if f.endswith('2K.blend')][0]
LINEN_N = '/home/claude/assets/v3/linen/polyhaven-rough_linen/rough_linen_nor_gl_1k.jpg'


def decimate_skinned(o, target_tris):
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n <= target_tris: return
    m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = target_tris / n
    o.modifiers.move(o.modifiers.find('dec'), 0)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='dec')


def rigidify(objs, rig, bone, name):
    """Join objs into one rigid prop parented to a bone (keeps its rest-pose world placement)."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = objs[0]; o.name = name
    for m in list(o.modifiers): o.modifiers.remove(m)
    o.vertex_groups.clear()
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    mw = o.matrix_world.copy()
    o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bone
    bt = rig.matrix_world @ rig.data.bones[bone].matrix_local @ Matrix.Translation((0, rig.data.bones[bone].length, 0))
    o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = bt.inverted() @ mw     # explicit: the pose is not evaluated yet
    return o


def split_by_mask(o, mask, name):
    """Move the faces whose vertices are all in mask into a new object."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    me2 = o.data.copy(); o2 = o.copy(); o2.data = me2; o2.name = name; bpy.context.scene.collection.objects.link(o2)
    keep2 = [f for f in bm.faces if all(mask[v.index] for v in f.verts)]
    bm2 = bmesh.new(); bm2.from_mesh(me2)
    bm2.faces.ensure_lookup_table()
    ids = set(f.index for f in keep2)
    bmesh.ops.delete(bm2, geom=[f for f in bm2.faces if f.index not in ids], context='FACES_ONLY'); bm2.to_mesh(me2); bm2.free()
    bmesh.ops.delete(bm, geom=keep2, context='FACES_ONLY'); bm.to_mesh(o.data); bm.free()   # keep vertex indices stable
    return o2


def recolor_image(img, fn, name):
    w, h = img.size; px = np.array(img.pixels[:], np.float32).reshape(-1, 4)
    rgb = px[:, :3]
    out = fn(rgb)
    new = bpy.data.images.new(name, w, h); p2 = px.copy(); p2[:, :3] = np.clip(out, 0, 1)
    new.pixels.foreach_set(p2.ravel()); new.filepath_raw = os.path.join(OUT, name + '.png'); new.file_format = 'PNG'; new.save()
    return new


def dye(rgb, target_rgb, keep_sat=0.25):
    """Re-dye cloth: keep luminance detail, move hue/sat to the target colour."""
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    tl = float(np.dot(target_rgb, [0.2126, 0.7152, 0.0722]))
    ml = float(np.median(lum))
    shade = (lum / max(ml, 1e-3))[:, None]
    return np.array(target_rgb, np.float32)[None, :] * shade * (1 - keep_sat) + rgb * keep_sat * (tl / max(ml, 1e-3))


def save(name):
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'): bpy.data.objects.remove(o)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, name + '.blend'))
    print('SAVED', name)


# =============================================================== Kojiro
def prep_kojiro():
    bpy.ops.wm.open_mainfile(filepath=KOJ_SRC)
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    keep = [b.name for b in arm.data.bones if b.use_deform]
    def kept_ancestor(b):
        p = b.parent
        while p is not None and p.name not in keep: p = p.parent
        return p.name if p is not None else None
    pmap = {b.name: kept_ancestor(b) for b in arm.data.bones if b.name in keep}
    roots = [n for n, p in pmap.items() if p is None]
    print('kojiro root-level deform bones', roots)
    rig, skinned = R.clean_rig(arm, keep, pmap, name='KOJIRO')
    body = [o for o in skinned if len(o.data.polygons) > 1000][0]; body.name = 'KOJIRO_body'
    # the sheathed sword: every face inside a thin capsule around the sword axis (axis refined by PCA from the orthographic
    # measurement; the saya is welded to the sash, so loose-part selection misses it)
    co = np.array([body.matrix_world @ v.co for v in body.data.vertices])
    a = np.array([0.078, -0.32, 1.11]); b = np.array([0.32, 0.32, 0.65])
    for rr in (0.12, 0.08, 0.06, 0.05):
        D = (b - a) / np.linalg.norm(b - a); t = (co - a) @ D; perp = np.linalg.norm((co - a) - t[:, None] * D, axis=1)
        P = co[(perp < rr) & (t > -0.3) & (t < np.linalg.norm(b - a) + 0.3)]; c = P.mean(0)
        w, U = np.linalg.eigh(np.cov((P - c).T)); ax = U[:, -1]; ax = ax if ax @ D > 0 else -ax
        tt = (P - c) @ ax; a = c + ax * tt.min(); b = c + ax * tt.max()
    D = (b - a) / np.linalg.norm(b - a); L = float(np.linalg.norm(b - a))
    t = (co - a) @ D; perp = np.linalg.norm((co - a) - t[:, None] * D, axis=1)
    inside = (perp < 0.042) & (t > -0.02) & (t < L + 0.07)
    # grow to whole islands that are mostly inside (end caps / kojiri tip welded as separate shells)
    bmI = bmesh.new(); bmI.from_mesh(body.data); bmI.verts.ensure_lookup_table(); seen = np.zeros(len(co), bool)
    for v in bmI.verts:
        if seen[v.index]: continue
        st = [v]; comp = []
        while st:
            x = st.pop()
            if seen[x.index]: continue
            seen[x.index] = True; comp.append(x.index); st.extend(e.other_vert(x) for e in x.link_edges)
        comp = np.array(comp)
        near = (perp[comp] < 0.07) & (t[comp] > -0.05) & (t[comp] < L + 0.1)
        if near.mean() > 0.6 and np.ptp(co[comp], axis=0).max() < 0.5: inside[comp] = True
    bmI.free()
    tsuba_t = 0.27                                                     # handle (tsuka + tsuba) | scabbard (saya)
    hilt = inside & (t < tsuba_t); saya = inside & (t >= tsuba_t)
    print('sword axis', a.round(3), b.round(3), 'len', round(L, 3), 'verts hilt', int(hilt.sum()), 'saya', int(saya.sum()))
    h_obj = split_by_mask(body, hilt, 'KOJ_HILT_tmp'); s_obj = split_by_mask(body, saya, 'KOJ_SAYA_tmp')
    decimate_skinned(body, 400000)          # no decimation: collapsing the armour lacing produced stray skinned triangles
    hilt_o = rigidify([h_obj], rig, 'Hips', 'KOJ_HILT_HIP')
    saya_o = rigidify([s_obj], rig, 'Hips', 'KOJ_SAYA_HIP')
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and len(o.data.polygons) <= 1: bpy.data.objects.remove(o)
    print('kojiro', [(o.name, len(o.data.polygons)) for o in bpy.data.objects if o.type == 'MESH'])
    save('kojiro')


# =============================================================== ronin family
def load_ronin(name):
    bpy.ops.wm.open_mainfile(filepath=RONIN_SRC)
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    keep = [b.name for b in arm.data.bones if b.use_deform]
    M, P, hip = maps.ronin_maps(keep)
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and len(o.data.polygons) == 0: bpy.data.objects.remove(o, do_unlink=True)
    rig, skinned = R.clean_rig(arm, keep, P, name=name)
    return rig, skinned


def headband(rig, skinned):
    """White cotton hachimaki: ribbon following the measured head profile at brow height, knot + tails at the back."""
    body = [o for o in skinned if o.name.startswith('body')][0]
    hair = [o for o in skinned if o.name.startswith('hair')]
    pts = np.array([body.matrix_world @ v.co for v in body.data.vertices])
    hb = rig.matrix_world @ rig.data.bones['head.x'].head_local; ht = rig.matrix_world @ rig.data.bones['head.x'].tail_local
    top = pts[:, 2].max()
    zf = top - 0.078                                     # brow band height (just above the eyebrows)
    sl = pts[np.abs(pts[:, 2] - zf) < 0.012]
    sl = sl[np.linalg.norm(sl[:, :2] - np.array([hb.x, hb.y]), axis=1) < 0.16]
    cx, cy = sl[:, 0].mean(), sl[:, 1].mean()
    ang = np.arctan2(sl[:, 1] - cy, sl[:, 0] - cx); rad = np.hypot(sl[:, 0] - cx, sl[:, 1] - cy)
    NB = 48; prof = np.zeros(NB)
    for i in range(NB):
        a0 = -math.pi + i * 2 * math.pi / NB; m = (ang >= a0) & (ang < a0 + 2 * math.pi / NB)
        prof[i] = rad[m].max() if m.any() else np.nan
    idx = np.arange(NB); ok = ~np.isnan(prof); prof = np.interp(idx, idx[ok], prof[ok], period=NB)
    prof = np.minimum(prof, np.median(prof) * 1.08)
    prof = np.convolve(np.r_[prof[-2:], prof, prof[:2]], np.ones(5) / 5, 'valid') + 0.006
    print('headband radius range', prof.min().round(3), prof.max().round(3), 'z', round(zf, 3))
    W = 0.034; TH = 0.004
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    rings = []
    for i in range(NB + 1):
        th = -math.pi + (i % NB + 0.5) * 2 * math.pi / NB; r = prof[i % NB]
        front = -math.sin(th)                           # character faces -Y: front = sin(th) < 0
        z0 = zf + 0.010 * front
        c, s = math.cos(th), math.sin(th)
        ring = []
        for (dr, dz) in ((0, -W / 2), (0, W / 2), (TH, W / 2), (TH, -W / 2)):
            ring.append(bm.verts.new((cx + c * (r + dr), cy + s * (r + dr), z0 + dz)))
        rings.append(ring)
    for i in range(NB):
        for k in range(4):
            f = bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % 4], rings[i][(k + 1) % 4]))
            f.smooth = True
            for lp, (u, v) in zip(f.loops, ((i / NB * 8, k / 4), ((i + 1) / NB * 8, k / 4), ((i + 1) / NB * 8, (k + 1) / 4), (i / NB * 8, (k + 1) / 4))):
                lp[uvl].uv = (u, v)
    # knot + two tails at the back (+Y)
    back = Vector((cx, cy + prof[NB * 3 // 4] + 0.012, zf - 0.004))
    for side, sw in ((-1, 0.25), (1, -0.15)):
        q = [bm.verts.new(back + Vector((side * 0.012, 0, 0.014))), bm.verts.new(back + Vector((side * 0.012, 0, -0.014))),
             bm.verts.new(back + Vector((side * (0.03 + sw * 0.02), 0.05, -0.13))), bm.verts.new(back + Vector((side * (0.05 + sw * 0.02), 0.045, -0.10)))]
        f = bm.faces.new(q); f.smooth = True
        for lp, uv in zip(f.loops, ((0, 0), (0, 1), (2, 1), (2, 0))): lp[uvl].uv = uv
    knot = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.016)
    for v in knot['verts']: v.co = Vector((v.co.x * 1.1, v.co.y * 0.8, v.co.z * 0.9)) + back
    me = bpy.data.meshes.new('HACHIMAKI'); bm.to_mesh(me); bm.free()
    mat = bpy.data.materials.new('hachimaki_cotton'); mat.use_nodes = True; bs = mat.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0.80, 0.78, 0.72, 1); bs.inputs['Roughness'].default_value = 0.9
    tn = mat.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(LINEN_N); tn.image.colorspace_settings.name = 'Non-Color'
    nn = mat.node_tree.nodes.new('ShaderNodeNormalMap'); mat.node_tree.links.new(tn.outputs[0], nn.inputs[1]); mat.node_tree.links.new(nn.outputs[0], bs.inputs['Normal'])
    me.materials.append(mat)
    band = bpy.data.objects.new('MUS_HEADBAND', me); bpy.context.scene.collection.objects.link(band)
    mw = band.matrix_world.copy(); band.parent = rig; band.parent_type = 'BONE'; band.parent_bone = 'head.x'
    bt = rig.matrix_world @ rig.data.bones['head.x'].matrix_local @ Matrix.Translation((0, rig.data.bones['head.x'].length, 0))
    band.matrix_parent_inverse = Matrix.Identity(4); band.matrix_basis = bt.inverted() @ mw
    # two halves for the cut (split at the front and the back of the head)
    for side, nm in ((1, 'MUS_BAND_HALF_L'), (-1, 'MUS_BAND_HALF_R')):
        h = band.copy(); h.data = me.copy(); h.name = nm; h.parent = None; h.matrix_world = Matrix.Identity(4); bpy.context.scene.collection.objects.link(h)
        bm2 = bmesh.new(); bm2.from_mesh(h.data)
        bmesh.ops.delete(bm2, geom=[v for v in bm2.verts if (v.co.x - cx) * side < -0.002], context='VERTS'); bm2.to_mesh(h.data); bm2.free()
        bpy.context.view_layer.objects.active = h; bpy.ops.object.select_all(action='DESELECT'); h.select_set(True)
        bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    return band


def prep_ronin(variant):
    name = {'musashi': 'MUSASHI', 'boatman': 'BOATMAN', 'judge': 'JUDGE'}[variant]
    rig, skinned = load_ronin(name)
    hat = [o for o in skinned if o.name.startswith('hat')]
    if variant != 'boatman':
        for o in hat: bpy.data.objects.remove(o, do_unlink=True)
        skinned = [o for o in skinned if o not in hat]
    if variant == 'musashi':
        headband(rig, skinned)
        # Musashi was 28 at Ganryujima: black hair (shaved-pate topknot) and softer skin relief than the library elder
        hm = bpy.data.materials['hair']
        himg = [n for n in hm.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image][0]
        hbs = hm.node_tree.nodes['Principled BSDF']
        for l in list(hbs.inputs['Base Color'].links): hm.node_tree.links.remove(l)
        hbs.inputs['Base Color'].default_value = (0.018, 0.015, 0.013, 1)
        if not hbs.inputs['Alpha'].links: hm.node_tree.links.new(himg.outputs['Alpha'], hbs.inputs['Alpha'])
        bmat = bpy.data.materials['BODY']
        for n in bmat.node_tree.nodes:
            if n.type == 'NORMAL_MAP': n.inputs['Strength'].default_value = 0.45
    else:
        cloth = bpy.data.materials['cloth .001']
        img = [n for n in cloth.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'Base_color' in n.image.name][0]
        tgt = {'boatman': (0.34, 0.24, 0.13), 'judge': (0.07, 0.075, 0.10)}[variant]
        img.image = recolor_image(img.image, lambda rgb: dye(rgb, tgt), f'{variant}_cloth_base')
        cloth.name = f'cloth_{variant}'
        for o in skinned:
            if o.name.startswith('body'): decimate_skinned(o, 16000)
    for o in skinned:
        o.name = f'{name}_{o.name.split("_low")[0].strip().replace(" ", "_")}'
    print(variant, [(o.name, len(o.data.polygons)) for o in bpy.data.objects if o.type == 'MESH'])
    save(variant)


which = sys.argv[-2]
for w in (['kojiro', 'musashi', 'boatman', 'judge'] if which == 'all' else [which]):
    prep_kojiro() if w == 'kojiro' else prep_ronin(w)
