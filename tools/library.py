"""Generic asset library manager (Layer B). The library holds only ordinary, reusable things (furniture, small props,
household objects, generic materials, effects presets, animation foundations). Story-defining assets stay in their project.

  python3 tools/library.py search "cup ceramic"            # find candidates (reads index.json only)
  python3 tools/library.py show ASSET_ID
  python3 tools/library.py add-material ID RECIPE.py --tags "plaster,wall" --eras "any" --desc "..."
  python3 tools/library.py add-asset ID --category props --build BUILD.py --tags ... --eras ... --desc ... [--from-project video_003]
  python3 tools/library.py validate

Asset build scripts (BUILD.py) create the asset with envkit inside a collection named ID, origin at the floor contact point,
real-world scale, materials from library materials where possible. The tool saves asset.blend, renders preview.png and writes
manifest.json (id, name, category, description, tags, eras, dims_m, materials, dependencies, compatibility, source)."""
import os, sys, json, argparse, subprocess, shutil, datetime

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
LIB = os.path.join(REPO, 'generic_asset_library'); IDX = os.path.join(LIB, 'index.json'); ENG = os.path.join(REPO, 'production_engine', 'blender')
CATS = ['furniture', 'props', 'household_objects', 'materials', 'effects', 'animations']


def load():
    return json.load(open(IDX)) if os.path.exists(IDX) else dict(version=1, assets=[])


def save(ix):
    ix['assets'].sort(key=lambda a: (a['category'], a['id'])); json.dump(ix, open(IDX, 'w'), indent=1)


def entry(ix, aid):
    return next((a for a in ix['assets'] if a['id'] == aid), None)


def cmd_search(a):
    q = a.query.lower().split(); ix = load(); hits = []
    for e in ix['assets']:
        text = ' '.join([e['id'], e.get('name', ''), e.get('description', ''), ' '.join(e.get('tags', [])), ' '.join(e.get('eras', [])), e['category']]).lower()
        sc = sum(t in text for t in q)
        if sc:
            hits.append((sc, e))
    for sc, e in sorted(hits, key=lambda x: -x[0])[:20]:
        print(f"{e['id']:28s} {e['category']:18s} eras={','.join(e.get('eras', []))} dims={e.get('dims_m')} :: {e.get('description', '')[:80]}")
    if not hits:
        print('no matches (create a new asset or a story-specific one)')


def cmd_show(a):
    print(json.dumps(entry(load(), a.id), indent=1))


def cmd_add_material(a):
    ix = load(); assert not entry(ix, a.id), 'id exists (never modify a master asset: create a new id / variant)'
    d = os.path.join(LIB, 'materials', a.id); os.makedirs(d)
    shutil.copy(a.recipe, os.path.join(d, 'recipe.py'))
    helper = os.path.join(os.path.dirname(os.path.abspath(a.recipe)), 'common.py')   # shared recipe helpers travel with the recipe
    if os.path.exists(helper):
        shutil.copy(helper, os.path.join(d, 'common.py'))
    r = subprocess.run([sys.executable, os.path.join(ENG, 'bake_material.py'), os.path.join(d, 'recipe.py'), d, '--size', str(a.size)], capture_output=True, text=True)
    if r.returncode:
        shutil.rmtree(d); print(r.stdout[-1500:], r.stderr[-1500:]); sys.exit(1)
    m = json.load(open(os.path.join(d, 'meta.json')))
    ix['assets'].append(dict(id=a.id, name=a.name or a.id, category='materials', path=f'materials/{a.id}', description=a.desc, tags=a.tags.split(',') if a.tags else m['tags'],
                             eras=a.eras.split(',') if a.eras else ['any'], tile_m=m['tile_m'], files=m['files'], preview=f'materials/{a.id}/preview.png', dependencies=[],
                             compatibility=dict(usage='envkit.mat_pbr(name, lib=ID, tile=metres)'), source=a.source, added=str(datetime.date.today())))
    save(ix); print('added', a.id)


def cmd_add_asset(a):
    ix = load(); assert not entry(ix, a.id), 'id exists (never modify a master asset: create a new id / variant)'
    assert a.category in CATS and a.category != 'materials'
    d = os.path.join(LIB, a.category, a.id); os.makedirs(d)
    shutil.copy(a.build, os.path.join(d, 'build.py'))
    code = f"""
import sys, json; sys.path.insert(0, {ENG!r}); import envkit as K, bpy, runpy
K.new_scene(); runpy.run_path({os.path.join(d, 'build.py')!r}, run_name='__main__')
col = bpy.data.collections.get({a.id!r})
assert col, 'build script must create a collection named after the asset id'
import mathutils
dg = bpy.context.evaluated_depsgraph_get()
pts = [o.matrix_world @ mathutils.Vector(c) for o in col.all_objects if o.type == 'MESH' for c in o.evaluated_get(dg).bound_box]
dims = [round(max(p[i] for p in pts) - min(p[i] for p in pts), 3) for i in range(3)]
mats = sorted({{s.material.name for o in col.all_objects if o.type == 'MESH' for s in o.material_slots if s.material}})
libm = sorted({{s.material['lib_material'] for o in col.all_objects if o.type == 'MESH' for s in o.material_slots if s.material and s.material.get('lib_material')}})
for c in list(bpy.data.collections):
    if c.name != {a.id!r} and c.name in ('STATIC','DYNAMIC','LIGHTS','PROBES','HELPERS'):
        for o in list(c.objects):
            if o.name not in col.all_objects: bpy.data.objects.remove(o)
bpy.ops.wm.save_as_mainfile(filepath={os.path.join(d, 'asset.blend')!r}, compress=True)
# preview: Cycles, neutral studio
sc = bpy.context.scene; sc.cycles.samples = 24; sc.render.resolution_x = sc.render.resolution_y = 384
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
ctr = mathutils.Vector([(max(p[i] for p in pts) + min(p[i] for p in pts)) / 2 for i in range(3)]); R = max(dims) * 1.6 + 0.05
cam.location = ctr + mathutils.Vector((R * 0.8, -R, R * 0.6)); cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
L = bpy.data.objects.new('key', bpy.data.lights.new('key', 'AREA')); L.data.energy = 300 * R * R; L.data.size = R; sc.collection.objects.link(L)
L.location = ctr + mathutils.Vector((-R, -R, R * 1.5)); L.rotation_euler = (ctr - L.location).to_track_quat('-Z', 'Y').to_euler()
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.5, 0.52, 1); sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.6
sc.render.filepath = {os.path.join(d, 'preview.png')!r}; bpy.ops.render.render(write_still=True)
print('META', json.dumps(dict(dims=dims, mats=mats, libm=libm)))
"""
    r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
    meta = next((json.loads(l[5:]) for l in r.stdout.splitlines() if l.startswith('META ')), None)
    if r.returncode or not meta:
        shutil.rmtree(d); print(r.stdout[-2000:], r.stderr[-2000:]); sys.exit(1)
    man = dict(id=a.id, name=a.name or a.id, category=a.category, path=f'{a.category}/{a.id}', description=a.desc, tags=a.tags.split(',') if a.tags else [],
               eras=a.eras.split(',') if a.eras else ['any'], dims_m=meta['dims'], materials=meta['mats'], dependencies=meta['libm'], preview=f'{a.category}/{a.id}/preview.png',
               compatibility=dict(usage=f"envkit.import_asset('{a.id}', loc=..., rot=..., coll_name='STATIC'|'DYNAMIC')", scale='real-world metres, origin at floor contact'),
               source=a.source, added=str(datetime.date.today()))
    json.dump(man, open(os.path.join(d, 'manifest.json'), 'w'), indent=1)
    ix['assets'].append(man); save(ix); print('added', a.id, meta)


def cmd_validate(a):
    ix = load(); bad = 0
    for e in ix['assets']:
        d = os.path.join(LIB, e['path'])
        need = ['albedo.png'] if e['category'] == 'materials' else ['asset.blend', 'manifest.json', 'preview.png']
        miss = [f for f in need if not os.path.exists(os.path.join(d, f))]
        for dep in e.get('dependencies', []):
            if not entry(ix, dep):
                miss.append('dependency:' + dep)
        if miss:
            bad += 1; print('BROKEN', e['id'], miss)
    print(f"{len(ix['assets'])} assets, {bad} broken")


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd', required=True)
    s = sp.add_parser('search'); s.add_argument('query'); s.set_defaults(f=cmd_search)
    s = sp.add_parser('show'); s.add_argument('id'); s.set_defaults(f=cmd_show)
    for n, f in (('add-material', cmd_add_material), ('add-asset', cmd_add_asset)):
        s = sp.add_parser(n); s.add_argument('id'); s.add_argument('--name', default=''); s.add_argument('--desc', default=''); s.add_argument('--tags', default='')
        s.add_argument('--eras', default=''); s.add_argument('--source', default='')
        if n == 'add-material':
            s.add_argument('recipe'); s.add_argument('--size', type=int, default=1024)
        else:
            s.add_argument('--category', required=True); s.add_argument('--build', required=True)
        s.set_defaults(f=f)
    s = sp.add_parser('validate'); s.set_defaults(f=cmd_validate)
    a = ap.parse_args(); a.f(a)
