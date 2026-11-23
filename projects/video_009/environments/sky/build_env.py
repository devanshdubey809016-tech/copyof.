"""video_009 / sky: bomber formation over the open sea (water + sky are engine effects). DYNAMIC: hero (riddled survivor), w1 (the
plane hit in the engine), w2, w3 (wingmen) - gear up, spinning prop discs; origins parked far below until keyed. STATIC: a dark sea
underlay at -8 m (captured by the reflection probe so undersides reflect water, hidden under the ocean surface in renders) and a small
rocky islet far away (lightmapped anchor). State: day (hazy high sun)."""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bomber as B
import bpy
from mathutils import Euler

TEX = os.path.join(HERE, '../_shared/tex')
K.new_scene(world_color=(0.55, 0.66, 0.80), world_strength=1.3)
sea = K.box('sea_under', (20000, 20000, 1.0), loc=(0, 0, -8.5), mat=K.mat_pbr('sea_dark', color=(0.03, 0.07, 0.09), rough=0.2), bevel=0, collide=False); sea['no_lightmap'] = True
rock = K.mat_pbr('islet_rock', color=(0.42, 0.40, 0.37), rough=0.9)
K.cylinder('islet', 60, 18, loc=(2600, 5200, 3), mat=rock, verts=24, r2=22, bevel=0.5, collide=False)
K.cylinder('islet2', 30, 10, loc=(2700, 5150, 2), mat=rock, verts=18, r2=8, bevel=0.3, collide=False)
meta = {}
for k, (nm, holes, hc) in enumerate((('hero', 'survivor', 1.2), ('w1', 'survivor', 0.5), ('w2', 'survivor', 0.7), ('w3', 'survivor', 0.6))):
    r = B.build(K, nm, TEX, holes=holes, props='disc', gear=False, coll='DYNAMIC', seed=61 + k, hole_count=hc)
    park = (-3000.0 - 80 * k, -3000.0, -200.0)
    r['body'].location = park
    for p, h in zip(r['props'], r['hubs']):
        p.location = (park[0] + h[0], park[1] + h[1], park[2] + h[2])
    meta[nm] = dict(hubs=r['hubs'], park=list(park))
K.light('sun', 'SUN', rot=(0, 0, 0), power=3.2, color=(1.0, 0.95, 0.86), radius=1.0)
bpy.data.objects['sun'].rotation_euler = Euler((math.radians(35), 0, math.radians(150)), 'XYZ')
K.probe('air', (0.0, 0.0, 160.0), (-30000, -30000, -10), (30000, 30000, 3000))
json.dump(meta, open(os.path.join(HERE, 'sky_meta.json'), 'w'), indent=1)
json.dump([-60, 60, -60, 60, -10, 10], open(os.path.join(HERE, 'vv_box.json'), 'w'))     # open air: no occluders near the action (tiny volume, all lit)
K.save(__file__)
