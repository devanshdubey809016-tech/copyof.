"""video_011 / mind: abstract science stage for the brain-scan beat. Dark glossy floor, 3 cyan ring backdrops, DYNAMIC glowing brain (2 hemispheres + cerebellum) on a plinth,
DYNAMIC pattern bars / note orbs the shots can scale in. Characters stand on the floor (teen head close-ups)."""
import sys, os, math, json, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender'))
import envkit as K
import bpy, bmesh
from mathutils import Vector
K.new_scene(world_color=(0.006, 0.008, 0.022), world_strength=1.0)
P = K.mat_pbr
floor = P('mi_floor', color=(0.03, 0.04, 0.07), rough=0.12, metal=0.4); plinth = P('mi_plinth', color=(0.10, 0.11, 0.14), rough=0.3, metal=0.6); dark = P('mi_dark', color=(0.02, 0.02, 0.03), rough=0.6)
ringE = K.mat_emit('mi_ring', color=(0.15, 0.75, 1.0), strength=2.6); pinkE = K.mat_emit('mi_pink', color=(1.0, 0.30, 0.60), strength=1.1); cyanE = K.mat_emit('mi_cyan', color=(0.20, 0.80, 1.0), strength=1.1)
K.box('floor', (30, 30, 0.2), loc=(0, 0, -0.1), mat=floor, bevel=0); K.cylinder('plinth', 0.55, 0.9, loc=(0, 0, 0.45), mat=plinth, verts=40, bevel=0.01)
K.cylinder('plinth_glow', 0.58, 0.03, loc=(0, 0, 0.9), mat=ringE, verts=40, bevel=0, collide=False)
for k, (r, y) in enumerate(((2.6, 5.5), (3.6, 7.5), (4.8, 10.0))):
    K.cylinder(f'ring{k}', r, 0.05, loc=(0, y, 2.2 + 0.3 * k), rot=(90, 0, 0), mat=ringE, verts=64, bevel=0, collide=False)
    K.cylinder(f'ring_in{k}', r - 0.12, 0.08, loc=(0, y - 0.01, 2.2 + 0.3 * k), rot=(90, 0, 0), mat=dark, verts=64, bevel=0, collide=False)
def lobe(name, loc, size, mat, seed):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
    for v in bm.verts:
        p = v.co.copy(); n = 1.0 + 0.09 * math.sin(p.x * 9 + seed) * math.sin(p.y * 8) + 0.07 * math.sin(p.z * 11 + p.x * 5)
        v.co = Vector((p.x * size[0] * n, p.y * size[1] * n, p.z * size[2] * n))
    return K.from_bmesh(name, bm, mat, loc=loc, coll_name='DYNAMIC', collide=False, smooth=True)
lobe('brain_L', (-0.09, 0, 1.28), (0.13, 0.20, 0.14), pinkE, 3); lobe('brain_R', (0.09, 0, 1.28), (0.13, 0.20, 0.14), cyanE, 7); lobe('brain_cb', (0, 0.15, 1.15), (0.10, 0.07, 0.06), pinkE, 11)
rnd = random.Random(5)
for k in range(14): K.box(f'bar{k}', (0.06, 0.06, 0.5 + 0.5 * rnd.random()), loc=(-1.2 + 0.18 * k, -1.2 - 0.3 * (k % 3), 0.5), mat=cyanE, bevel=0.01, coll_name='DYNAMIC', collide=False)
for k in range(8): K.cylinder(f'orb{k}', 0.07, 0.07, loc=(-0.9 + 0.26 * k, -1.8, 1.5 + 0.2 * math.sin(k)), rot=(90, 0, 0), mat=pinkE, verts=20, bevel=0, coll_name='DYNAMIC', collide=False)
K.light('mind_key', 'SPOT', loc=(1.5, -3.0, 4.0), target=(0, 0, 1.0), power=700, color=(0.85, 0.92, 1.0), radius=0.3, spot_deg=70, blend=0.6, mode='mask')
K.light('mind_rim', 'SPOT', loc=(-2.5, 3.0, 3.5), target=(0, 0, 1.2), power=500, color=(0.4, 0.8, 1.0), radius=0.3, spot_deg=70, blend=0.6, mode='mask')
K.light('mind_fill', 'AREA', loc=(0, -2.0, 4.5), rot=(180, 0, 0), power=300, color=(0.3, 0.45, 0.9), size=8.0, mode='baked')
K.probe('mind', (0, -1.0, 1.4), (-12, -10, -0.1), (12, 14, 8))
json.dump([-14, 14, -12, 16, -0.3, 9], open(os.path.join(HERE, 'vv_box.json'), 'w'))
K.save(__file__)
