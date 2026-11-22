"""_engine_test / sea_test: minimal open-water package for testing the ocean/sky/splash effects (engine v1.1).
A small steel platform (static, lightmapped) and a floating box hull (DYNAMIC) riding the waves; overcast world, one weak sun mask light."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender'))
import envkit as K
K.new_scene(world_color=(0.22, 0.24, 0.27), world_strength=1.0)
steel = K.mat_pbr('t_steel', color=(0.35, 0.36, 0.37), rough=0.5)
red = K.mat_pbr('t_red', color=(0.45, 0.08, 0.06), rough=0.6)
K.box('platform', (6, 6, 0.4), loc=(0, 0, 2.0), mat=steel)
for x in (-2.5, 2.5):
    for y in (-2.5, 2.5):
        K.cylinder(f'leg_{x}_{y}', 0.25, 8, loc=(x, y, -2.2), mat=steel)
hull = K.box('hull', (30, 6, 5), loc=(0, 0, 0), mat=red, collide=False)
K.make_dynamic(hull); hull.location = (40, 10, 0)
K.light('sun', 'SUN', loc=(0, 0, 20), rot=(40, 0, 30), power=1.2, color=(1.0, 0.95, 0.9), radius=4)
K.probe('probe_sea', (0, 0, 5), (-60, -60, -5), (60, 60, 40))
K.save(__file__)
