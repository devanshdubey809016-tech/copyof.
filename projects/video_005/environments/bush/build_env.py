"""video_005 / bush: savanna pasture edge at dusk, where the herd grazes and lions stalk.

Layout (Blender metres, Z up): a short-grass CLEARING around (1, 4) (r ~ 6) where the cows graze; TALL GRASS (0.6-1.2 m) everywhere
else, densest in the stalking band y -14 .. -2 south of the clearing (lion cover); termite mound (-5.5, 7), fallen dead log
(4.5, -1.5), rocks, umbrella-thorn acacias behind the clearing, mesas on the horizon, dusk sky dome.
Sun: low dusk sun from the west (-X, a little +Y), long shadows across the clearing; cool sky fill from the dome."""
import sys, os, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import assets as A
import bmesh, bpy
from mathutils import Vector

K.new_scene(world_color=(0.35, 0.32, 0.45), world_strength=0.05)
veld = K.mat_pbr('bush_ground', lib='savanna_ground_01', tile=4.0)
grass_m = [K.mat_pbr('bgrass_gold', color=(0.72, 0.55, 0.26), rough=0.8), K.mat_pbr('bgrass_pale', color=(0.80, 0.68, 0.42), rough=0.8),
           K.mat_pbr('bgrass_olive', color=(0.46, 0.42, 0.22), rough=0.8)]
tall_m = [K.mat_pbr('tall_gold', color=(0.76, 0.58, 0.28), rough=0.8), K.mat_pbr('tall_tan', color=(0.66, 0.50, 0.27), rough=0.8)]
rock_m = K.mat_pbr('brock', color=(0.40, 0.30, 0.24), rough=0.85)
mound_m = K.mat_pbr('termite_clay', lib='mud_plaster_01', tile=1.5)
log_m = K.mat_pbr('deadwood', lib='wood_weathered_01', tile=1.0)

K.box('ground_near', (44, 40, 0.2), loc=(0, 0, -0.1), mat=veld, collide=False, bevel=0)
bm = bmesh.new(); outer = [bm.verts.new((260 * math.cos(2 * math.pi * i / 48), 260 * math.sin(2 * math.pi * i / 48), -0.04)) for i in range(48)]; bm.faces.new(outer)
far = K.from_bmesh('ground_far', bm, veld, collide=False); far['no_lightmap'] = True
A.sky_dome('sky', 'sky_dusk.png', radius=180.0, strength=0.6)
A.hills_ring('hills', (0.36, 0.26, 0.34), r0=70, r1=120, seed=8, hmax=14)

# termite mound: lumpy spire of clay
bmm = bmesh.new(); rnd = random.Random(3)
for k, (r, z0, z1) in enumerate(((1.1, 0, 1.1), (0.75, 0.9, 2.0), (0.42, 1.8, 2.8), (0.22, 2.6, 3.3))):
    A.add_tube(bmm, (-5.5 + rnd.uniform(-0.1, 0.1), 7.0, z0), (-5.5 + rnd.uniform(-0.15, 0.15), 7.0 + rnd.uniform(-0.1, 0.1), z1), r, r * 0.7, 12)
A.add_tube(bmm, (-4.6, 6.6, 0), (-4.3, 6.5, 1.3), 0.35, 0.12, 10)
K.from_bmesh('termite_mound', bmm, mound_m, collide=False, smooth=True)
# fallen log with two stubs
bml = bmesh.new(); A.add_tube(bml, (3.0, -2.2, 0.18), (6.2, -0.8, 0.26), 0.2, 0.15, 12); A.add_tube(bml, (4.6, -1.5, 0.3), (4.9, -1.9, 0.75), 0.07, 0.03, 8)
A.add_tube(bml, (5.6, -1.1, 0.3), (5.9, -0.6, 0.6), 0.06, 0.03, 8)
K.from_bmesh('dead_log', bml, log_m, collide=False, smooth=True)
A.rocks('rocks', rock_m, [(-2.5, -5.5, 0.45), (-2.0, -5.1, 0.25), (7.5, 3.0, 0.6), (-8.0, 1.0, 0.5), (2.0, 11.0, 0.7), (9.0, -6.0, 0.55)])
for k, (x, y, h, c) in enumerate(((-9.0, 13.0, 6.0, 5.2), (6.5, 15.0, 5.4, 4.6), (16.0, 6.0, 6.2, 5.0), (-17.0, 3.0, 5.6, 4.8), (-3.0, 24.0, 6.4, 5.4),
                                  (22.0, 20.0, 6.0, 5.0), (-24.0, 18.0, 5.8, 5.0), (14.0, -14.0, 5.5, 4.6))):
    A.acacia(f'bacacia_{k}', (x, y, 0), height=h, crown=c, seed=k + 21)

def clearing(x, y):
    return math.hypot((x - 1.0) / 6.5, (y - 4.0) / 6.0)
def short(x, y):
    d = clearing(x, y); return 0.55 if d < 1.0 else 0.0
CAMS = [(0.0, -10.3), (-1.6, -5.4), (2.2, -6.0), (0.95, -9.1), (0.55, -4.4), (7.0, -7.5), (0.4, -6.5)]   # shot camera spots (s07..s13)
def clear(x, y):
    v = 1.0
    for cx, cy in CAMS:
        d = math.hypot(x - cx, y - cy); v *= min(1.0, max(0.0, (d - 1.3) / 1.4))
    if abs(x - 0.97) < 0.9 and -9 < y < 3:      # s10 long-lens sight line to the hero cow
        v *= 0.12
    return v
def tall(x, y):
    d = clearing(x, y)
    if d < 1.05 or math.hypot(x + 5.5, y - 7.0) < 1.6 or (2.8 < x < 6.4 and -2.6 < y < -0.4):
        return 0.0
    v = min(1.0, (d - 1.05) * 2.0)
    if -14 < y < -1.5:
        v = min(1.0, v * 1.3)
    return v * clear(x, y)
A.grass_field('short_grass', grass_m, (-6, 8, -2.5, 10.5, short), 900, seed=4, h=(0.12, 0.28), blades=(6, 9), lean=0.4)
A.grass_field('tall_grass', tall_m, (-20, 22, -20, 20, tall), 3600, seed=5, h=(0.45, 0.95), blades=(10, 15), lean=0.3, clump=0.16)

az, el = math.radians(168), math.radians(11)
sd = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
K.light('sun', 'SUN', loc=(sd[0] * 40, sd[1] * 40, sd[2] * 40), target=(0, 0, 0), power=6.5, color=(1.0, 0.60, 0.30), radius=1.5, mode='mask')
K.probe('clearing', loc=(1.0, 0.0, 1.2), box_min=(-20, -20, 0), box_max=(20, 20, 10))
K.save(__file__)
