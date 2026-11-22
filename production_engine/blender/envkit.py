"""envkit: helpers for writing story-specific environment build scripts (bpy, Blender Z-up, metres).

A project environment script (projects/<video>/environments/<env>/build_env.py) does:
    import sys; sys.path.insert(0, '<repo>/production_engine/blender'); import envkit as K
    K.new_scene()
    wall = K.mat_pbr('plaster', lib='plaster_painted_01', tile=1.0)
    K.box('wall_N', (6, 0.15, 3), loc=(0, 3, 1.5), mat=wall, collide=False)
    K.light('sun', 'SUN', rot=(50, 0, 30), power=3.0, mode='mask')
    K.probe('main', loc=(0, 0, 1.4), box_min=(-3, -3, 0), box_max=(3, 3, 3))
    K.save(__file__)                       # -> env.blend next to the script

Conventions (read by bake_env.py and the Three.js loader):
  collections  STATIC (baked, lightmapped), DYNAMIC (animated in shots: no lightmap, probe-lit, realtime shadows),
               LIGHTS, PROBES (reflection capture empties), HELPERS (never exported)
  object props collide (bool) -> contact/clipping collider for characters; no_lightmap; hy_glass ('front'|'solid'|'thin')
  material props hy_kind: pbr | glass | liquid | emit ; states (list) for emissives that only exist in some lighting states
  light props hy_mode: mask (realtime direct x baked soft shadow mask + baked GI) | baked (fully in lightmap) | realtime (no bake)
              states (list, default all), energy_<state> overrides
"""
import bpy, bmesh, math, os, json
from mathutils import Vector, Matrix, Euler

ENGINE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(ENGINE, '..', '..'))
LIB = os.path.join(REPO, 'generic_asset_library')
COLLS = ('STATIC', 'DYNAMIC', 'LIGHTS', 'PROBES', 'HELPERS')


# ------------------------------------------------------------------ scene
def new_scene(world_color=(0.02, 0.02, 0.025), world_strength=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    for n in COLLS:
        c = bpy.data.collections.new(n)
        sc.collection.children.link(c)
    w = bpy.data.worlds.new('World')
    sc.world = w
    _nodes(w)
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value = (*world_color, 1)
    bg.inputs[1].default_value = world_strength
    out = w.node_tree.nodes.get('World Output') or w.node_tree.nodes.new('ShaderNodeOutputWorld')
    w.node_tree.links.new(bg.outputs[0], out.inputs[0])
    return sc


def coll(name):
    return bpy.data.collections[name]


def _link(ob, c):
    for u in list(ob.users_collection):
        u.objects.unlink(ob)
    coll(c).objects.link(ob)


def _nodes(idb):
    try:
        if not idb.use_nodes:
            idb.use_nodes = True
    except Exception:
        pass
    return idb.node_tree


# ------------------------------------------------------------------ materials
_IMG = {}


def _img(path, noncolor):
    key = (path, noncolor)
    if key not in _IMG:
        im = bpy.data.images.load(path, check_existing=True)
        if noncolor:
            im.colorspace_settings.name = 'Non-Color'
        _IMG[key] = im
    return _IMG[key]


def lib_material_dir(mid):
    d = os.path.join(LIB, 'materials', mid)
    if not os.path.isdir(d):
        raise FileNotFoundError(f'library material {mid} not found ({d}); create it with tools/library.py')
    return d


def mat_pbr(name, color=(0.6, 0.6, 0.6), rough=0.5, metal=0.0, lib=None, tile=1.0, normal=1.0, emission=None, emit_strength=0.0):
    """lib: generic_asset_library material id (albedo/normal/roughness[/metallic] set); tile: metres per texture repeat."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = _nodes(m)
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(p.outputs[0], out.inputs[0])
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if lib:
        d = lib_material_dir(lib)
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1)
        nt.links.new(uvn.outputs[0], mp.inputs[0])

        def tex(fn, nc):
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = _img(os.path.join(d, fn), nc); t.extension = 'REPEAT'
            nt.links.new(mp.outputs[0], t.inputs[0]); return t
        nt.links.new(tex('albedo.png', False).outputs[0], p.inputs['Base Color'])
        if os.path.exists(os.path.join(d, 'roughness.png')):
            nt.links.new(tex('roughness.png', True).outputs[0], p.inputs['Roughness'])
        if os.path.exists(os.path.join(d, 'metallic.png')):
            nt.links.new(tex('metallic.png', True).outputs[0], p.inputs['Metallic'])
        elif os.path.exists(os.path.join(d, 'meta.json')):
            mm = json.load(open(os.path.join(d, 'meta.json'))).get('metallic')
            if mm is not None:
                p.inputs['Metallic'].default_value = mm
        if os.path.exists(os.path.join(d, 'normal.png')):
            nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = normal
            nt.links.new(tex('normal.png', True).outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], p.inputs['Normal'])
        m['lib_material'] = lib
    if emission is not None:
        p.inputs['Emission Color'].default_value = (*emission, 1)
        p.inputs['Emission Strength'].default_value = emit_strength
    m['hy_kind'] = 'pbr'
    return m


def mat_image(name, path, rough=0.6, metal=0.0, emissive=0.0, tile=None, alpha=False):
    """Image-textured material (signage, calendars, labels, displays). tile=None: image spans the object's UVs once (use decal());
    emissive>0: the image glows (hy_kind 'emit'; three renders it unlit at that strength)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = _nodes(m); nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); p = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(p.outputs[0], out.inputs[0])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = _img(os.path.abspath(path), False); t.extension = 'REPEAT' if tile else 'EXTEND'
    if tile:
        uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'; mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1)
        nt.links.new(uvn.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
    p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if emissive > 0:
        p.inputs['Base Color'].default_value = (0, 0, 0, 1); nt.links.new(t.outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = emissive
        m['hy_kind'] = 'emit'; m['hy_color'] = [1.0, 1.0, 1.0]; m['hy_strength'] = emissive
        if alpha:
            m['hy_alpha'] = True
    else:
        nt.links.new(t.outputs[0], p.inputs['Base Color']); m['hy_kind'] = 'pbr'
        if alpha:   # 'mask' (cut-out: handwriting, insects, stickers) or 'blend' / True (translucent: tape, film)
            nt.links.new(t.outputs['Alpha'], p.inputs['Alpha']); m['hy_alpha'] = 'mask' if alpha == 'mask' else 'blend'
            try:
                m.surface_render_method = 'DITHERED' if alpha == 'mask' else 'BLENDED'
            except Exception:
                pass
    return m


def decal(name, mat, size, loc, rot=(90, 0, 0), coll_name='STATIC'):
    """Flat rectangle with 0..1 UVs (signs, posters, labels, display faces). rot (90,0,0) faces -Y."""
    bm = bmesh.new(); w, h = size
    vs = [bm.verts.new(v) for v in ((-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0))]
    f = bm.faces.new(vs); uv = bm.loops.layers.uv.new('UVMap')
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l[uv].uv = c
    return from_bmesh(name, bm, mat, loc, rot, coll_name, collide=False, keep_uv=True)


def mat_glass(name, color=(1, 1, 1), rough=0.02, ior=1.5, style='front'):
    """style: front (thin-walled refractive vessel), solid (thick refractive), thin (window pane, no refraction)."""
    m = mat_pbr(name, color=color, rough=rough)
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Transmission Weight'].default_value = 1.0
    p.inputs['IOR'].default_value = ior
    m['hy_kind'] = 'glass'; m['hy_glass'] = style
    return m


def mat_liquid(name, tint=(0.72, 0.2, 0.014), sigma=(0.5, 1.0, 2.0), scatter=(0.05, 0.022, 0.004), ior=1.33, density=6.0):
    """Coloured liquid: Blender gets transmission + volume absorption (for bakes / captures); Three.js uses Beer-Lambert (sigma per metre*10)."""
    m = mat_glass(name, color=tint, rough=0.04, ior=ior, style='front')
    nt = m.node_tree
    va = nt.nodes.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = (*tint, 1); va.inputs['Density'].default_value = density
    nt.links.new(va.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
    m['hy_kind'] = 'liquid'; m['hy_sigma'] = list(sigma); m['hy_tint'] = list(tint); m['hy_scatter'] = list(scatter)
    return m


def mat_emit(name, color=(1, 0.8, 0.5), strength=5.0, states=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = _nodes(m); nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], out.inputs[0])
    m['hy_kind'] = 'emit'; m['hy_color'] = list(color); m['hy_strength'] = strength
    if states:
        m['states'] = list(states)
    return m


# ------------------------------------------------------------------ geometry
def box_uv(me, scale=1.0):
    """World-scale planar UVs (1 UV unit = `scale` metres) on the dominant normal axis of each face: textures keep their
    real-world size on every object, so library materials tile consistently."""
    bm = bmesh.new(); bm.from_mesh(me)
    uv = bm.loops.layers.uv.get('UVMap') or bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            if (ax == 0 and n.x < 0) or (ax == 1 and n.y > 0):
                u = -u
            l[uv].uv = (u / scale, v / scale)
    bm.to_mesh(me); bm.free()


def from_bmesh(name, bm, mat, loc=(0, 0, 0), rot=(0, 0, 0), coll_name='STATIC', collide=True, uv_scale=1.0, smooth=False, bevel=0.0, bevel_segments=2, keep_uv=False):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if not keep_uv or 'UVMap' not in me.uv_layers:
        box_uv(me, uv_scale)
    if mat:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll(coll_name).objects.link(ob)
    ob.location = loc; ob.rotation_euler = Euler([math.radians(a) for a in rot])
    for p in me.polygons:
        p.use_smooth = smooth
    if bevel > 0:
        md = ob.modifiers.new('bevel', 'BEVEL'); md.width = bevel; md.segments = bevel_segments; md.limit_method = 'ANGLE'
        md.harden_normals = True
    ob['collide'] = bool(collide)
    return ob


def box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.004, coll_name='STATIC', collide=True, uv_scale=1.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    return from_bmesh(name, bm, mat, loc, rot, coll_name, collide, uv_scale, bevel=bevel)


def cylinder(name, r, h, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, verts=32, bevel=0.003, coll_name='STATIC', collide=True, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=h)
    ob = from_bmesh(name, bm, mat, loc, rot, coll_name, collide, bevel=bevel)
    _smooth_sides(ob)
    return ob


def lathe(name, profile, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, steps=48, coll_name='STATIC', collide=True, close_bottom=True, thickness=0.0):
    """profile: [(radius, z), ...] bottom->top; surface of revolution with smooth shading (vessels, lamp shades, columns).
    thickness > 0 adds a solidify shell: REQUIRED for open lightmapped surfaces seen from both sides (lamp shades, bowls), because
    a single-sided surface has one lightmap texel for both faces (benchmark lesson: shade inside/outside)."""
    bm = bmesh.new()
    rings = []
    for (r, z) in profile:
        ring = [bm.verts.new((r * math.cos(2 * math.pi * i / steps), r * math.sin(2 * math.pi * i / steps), z)) for i in range(steps)]
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if close_bottom and profile[0][0] > 1e-4:
        bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = from_bmesh(name, bm, mat, loc, rot, coll_name, collide, smooth=True)
    if thickness > 0:
        md = ob.modifiers.new('shell', 'SOLIDIFY'); md.thickness = thickness; md.offset = 0.0; md.use_even_offset = True
    return ob


def extrude(name, pts, height, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.0, coll_name='STATIC', collide=True):
    """Extrude a closed 2D polygon [(x, y), ...] along +Z (floors, slabs, plinths, outlines of machines)."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0)) for x, y in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, height), verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return from_bmesh(name, bm, mat, loc, rot, coll_name, collide, bevel=bevel)


def cut(ob, cutter, delete_cutter=True):
    """Boolean difference, applied immediately (window/door openings, recesses)."""
    md = ob.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cutter; md.solver = 'EXACT'
    bpy.context.view_layer.objects.active = ob
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.remove(md)
    old = ob.data; ob.data = me; bpy.data.meshes.remove(old)
    if delete_cutter:
        bpy.data.objects.remove(cutter)
    return ob


def _smooth_sides(ob):
    for p in ob.data.polygons:
        p.use_smooth = abs(p.normal.z) < 0.5


def import_asset(asset_id, name=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, coll_name='STATIC'):
    """Append a generic library asset (generic_asset_library/<cat>/<id>/asset.blend, collection named <id>)."""
    idx = json.load(open(os.path.join(LIB, 'index.json')))
    a = next(x for x in idx['assets'] if x['id'] == asset_id)
    path = os.path.join(LIB, a['path'], 'asset.blend')
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.collections = [asset_id]
    col = dst.collections[0]
    root = bpy.data.objects.new(name or asset_id, None)
    coll(coll_name).objects.link(root)
    root.location = loc; root.rotation_euler = Euler([math.radians(v) for v in rot]); root.scale = (scale,) * 3
    for o in list(col.objects):
        o2 = o.copy(); o2.data = o.data.copy() if o.data else None
        coll(coll_name).objects.link(o2)
        if o.parent is None:
            o2.parent = root
        o2.name = f'{root.name}.{o.name}'
    bpy.data.collections.remove(col)
    return root


def join(objs, name, origin=None):
    """Join meshes into one object (modifiers applied). Rotation and scale are applied, so the result has an IDENTITY rest
    rotation: shot keys can then set absolute rotations safely (video_001: a joined wheelchair kept its first tube's rotation
    and tipped over when keyed). origin: optional world point for the object origin (pivot), default = first object's origin."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join(); ob = objs[0]; ob.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if origin is not None:
        bpy.context.scene.cursor.location = origin; bpy.ops.object.origin_set(type='ORIGIN_CURSOR'); bpy.context.scene.cursor.location = (0, 0, 0)
    return ob


def make_dynamic(ob):
    """Objects animated in shots (doors, levers, props that get picked up) live in DYNAMIC."""
    _link(ob, 'DYNAMIC')
    for c in ob.children:
        make_dynamic(c)
    return ob


# ------------------------------------------------------------------ lights / probes
def light(name, kind='POINT', loc=(0, 0, 0), rot=(0, 0, 0), power=100.0, color=(1, 1, 1), radius=0.05, target=None,
          spot_deg=45.0, blend=0.3, shadow=True, mode='mask', states=None, energy_by_state=None, size=None):
    """power: Watts (POINT/SPOT/AREA) or W/m^2 (SUN). AREA lights must be mode='baked' (no realtime equivalent)."""
    assert mode in ('mask', 'baked', 'realtime')
    if kind == 'AREA':
        assert mode == 'baked', 'area lights are bake-only'
    ld = bpy.data.lights.new(name, kind)
    ld.energy = power; ld.color = color; ld.use_shadow = shadow
    if kind in ('POINT', 'SPOT'):
        ld.shadow_soft_size = radius
    if kind == 'SUN':
        ld.angle = math.radians(radius if radius > 0.2 else 0.53)
    if kind == 'SPOT':
        ld.spot_size = math.radians(spot_deg); ld.spot_blend = blend
    if kind == 'AREA':
        ld.size = size or 1.0
    ob = bpy.data.objects.new(name, ld)
    coll('LIGHTS').objects.link(ob)
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot])
    if target is not None:
        d = Vector(target) - Vector(loc)
        ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    ob['hy_mode'] = mode
    if states:
        ob['states'] = list(states)
    for s, e in (energy_by_state or {}).items():
        ob[f'energy_{s}'] = e
    return ob


def probe(name, loc, box_min=None, box_max=None):
    """Reflection capture point; box = parallax-correction volume (usually the room interior)."""
    ob = bpy.data.objects.new(name, None)
    coll('PROBES').objects.link(ob)
    ob.location = loc
    if box_min is not None:
        ob['box_min'] = list(box_min); ob['box_max'] = list(box_max)
    return ob


def visvol_box(bmin, bmax, cell=None):
    """Large outdoor environments: restrict the DYNAMIC/character visibility volume to the action area (Blender metres) and
    optionally coarsen its cell. Outside the box the volume clamps to its edge values (keep the box edges in open light)."""
    bpy.context.scene['visvol_box'] = [float(v) for v in (*bmin, *bmax)]
    if cell:
        bpy.context.scene['visvol_cell'] = float(cell)


def save(script_file=None, path=None):
    path = path or os.path.join(os.path.dirname(os.path.abspath(script_file)), 'env.blend')
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    print('saved', path)
    return path
