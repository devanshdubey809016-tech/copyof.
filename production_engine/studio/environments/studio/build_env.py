"""Neutral studio for character style boards (engine utility, never used in a video)."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..', 'blender'))
import envkit as K
import bmesh
K.new_scene(world_color=(0.6, 0.62, 0.66), world_strength=0.35)
m = K.mat_pbr('cyc', color=(0.55, 0.56, 0.58), rough=0.8)
bm = bmesh.new(); W, D, R, H = 10.0, 6.0, 1.2, 5.0          # cyclorama: floor + cove + back wall
prof = [(-D / 2, 0.0), (2.0 - R, 0.0)] + [(2.0 - R + R * math.sin(a), R - R * math.cos(a)) for a in [i * math.pi / 2 / 8 for i in range(1, 9)]] + [(2.0, H)]
rows = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-W / 2, W / 2)]
for i in range(len(prof) - 1):
    bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
K.from_bmesh('cyclorama', bm, m, collide=False, smooth=True)
K.light('key', 'SPOT', loc=(-2.5, -3.5, 4.0), target=(0, 0, 1.0), power=900, radius=0.4, spot_deg=50, blend=0.4, mode='mask')
K.light('fill', 'AREA', loc=(3, -3, 2.5), rot=(60, 0, 45), power=250, size=2.5, mode='baked')
K.probe('studio', loc=(0, -1.5, 1.4), box_min=(-5, -3, 0), box_max=(5, 2, 5))
K.save(__file__)
