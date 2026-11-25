"""video_011 / station: small underground transit platform for the 'discovered by transit stations' beat. Platform floor y 0..6 (x -9..9), track pit at y<0,
tiled back wall at y=6.2, pillars, yellow safety line, bench, DYNAMIC speaker horn on a pillar, wall clock, ceiling light strips. Camera looks mostly toward +Y / across the pit."""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender'))
import envkit as K
import bpy
TEX = os.path.join(HERE, '../_shared/tex')
K.new_scene(world_color=(0.01, 0.012, 0.016), world_strength=1.0)
P = K.mat_pbr
tile = K.mat_image('st_tile', os.path.join(TEX, 'tile.png'), rough=0.3, tile=1.0); floor = P('st_floor', color=(0.45, 0.46, 0.45), rough=0.35); dark = P('st_dark', color=(0.03, 0.03, 0.035), rough=0.6)
yellow = P('st_yellow', color=(0.9, 0.75, 0.1), rough=0.5); metal = P('st_metal', color=(0.55, 0.57, 0.6), rough=0.4, metal=0.8); pit = P('st_pit', color=(0.08, 0.08, 0.09), rough=0.9)
band = P('st_band', color=(0.10, 0.35, 0.45), rough=0.5); wood = P('st_wood', color=(0.40, 0.26, 0.14), rough=0.7); ceilm = P('st_ceil', color=(0.62, 0.64, 0.62), rough=0.9)
stripE = K.mat_emit('st_strip', color=(0.88, 1.0, 0.95), strength=8.0); spkE = K.mat_emit('st_spkE', color=(1.0, 0.85, 0.6), strength=1.2)
K.box('platform', (18, 6.2, 0.4), loc=(0, 3.1, -0.2), mat=floor, bevel=0); K.box('edge_line', (18, 0.4, 0.01), loc=(0, 0.45, 0.005), mat=yellow, bevel=0, collide=False)
K.box('pit', (30, 6, 0.3), loc=(0, -3.5, -1.2), mat=pit, bevel=0, collide=False); K.box('pit_wall', (30, 0.3, 1.4), loc=(0, -6.6, -0.5), mat=tile, bevel=0, collide=False)
for sy in (-2.9, -4.1): K.box(f'rail{sy}', (30, 0.08, 0.1), loc=(0, sy, -1.0), mat=metal, bevel=0, collide=False)
K.box('wall_back', (18.6, 0.3, 3.6), loc=(0, 6.35, 1.6), mat=tile, bevel=0); K.box('wall_band', (18.6, 0.05, 0.3), loc=(0, 6.18, 1.5), mat=band, bevel=0, collide=False)
K.box('wall_l', (0.3, 6.6, 3.6), loc=(-9.15, 3.1, 1.6), mat=tile, bevel=0); K.box('wall_r', (0.3, 6.6, 3.6), loc=(9.15, 3.1, 1.6), mat=tile, bevel=0)
K.box('ceiling', (18.6, 13.0, 0.3), loc=(0, 0, 3.45), mat=ceilm, bevel=0)
for k, x in enumerate((-6.0, -2.0, 2.0, 6.0)):
    K.box(f'pillar{k}', (0.7, 0.7, 3.3), loc=(x, 2.4, 1.65), mat=tile, bevel=0.01)
    K.box(f'pillar_band{k}', (0.74, 0.74, 0.25), loc=(x, 2.4, 1.2), mat=band, bevel=0.005, collide=False)
for k, x in enumerate((-7.0, -3.5, 0.0, 3.5, 7.0)):
    K.box(f'strip{k}', (0.35, 8.0, 0.06), loc=(x, 1.5, 3.28), mat=stripE, bevel=0, collide=False)
K.box('bench_seat', (2.2, 0.55, 0.08), loc=(4.0, 4.8, 0.5), mat=wood, bevel=0.01, collide=False); K.box('bench_back', (2.2, 0.07, 0.5), loc=(4.0, 5.1, 0.78), mat=wood, bevel=0.01, collide=False)
for sx in (-0.9, 0.9): K.box(f'bench_leg{sx}', (0.06, 0.5, 0.5), loc=(4.0 + sx, 4.8, 0.25), mat=metal, bevel=0, collide=False)
K.decal('clock_face', K.mat_image('st_clock', os.path.join(TEX, 'clockface.png'), rough=0.4), (0.8, 0.8), loc=(-3.0, 6.17, 2.7), rot=(90, 0, 180))
sp = K.box('st_speaker', (0.5, 0.34, 0.5), loc=(2.0, 1.95, 2.55), mat=dark, bevel=0.03, collide=False)
cone = K.cylinder('st_speaker_cone', 0.17, 0.05, loc=(2.0, 1.76, 2.55), rot=(90, 0, 0), mat=spkE, verts=20, bevel=0, collide=False); cone.parent = sp; cone.matrix_parent_inverse = sp.matrix_world.inverted()
K.make_dynamic(sp)
K.light('station_key', 'SPOT', loc=(0, 1.0, 3.2), target=(0, 2.5, 0.0), power=600, color=(0.9, 1.0, 0.95), radius=0.4, spot_deg=140, blend=0.7, mode='mask')
for k, x in enumerate((-4.5, 0.0, 4.5)): K.light(f'st_fill{k}', 'AREA', loc=(x, 1.5, 3.2), rot=(180, 0, 0), power=520, color=(0.9, 1.0, 0.95), size=4.0, mode='baked')
K.probe('station', (0, 2.0, 1.6), (-9, -6.5, -1.4), (9, 6.2, 3.4))
json.dump([-9.5, 9.5, -7, 6.5, -1.5, 3.6], open(os.path.join(HERE, 'vv_box.json'), 'w'))
K.save(__file__)
