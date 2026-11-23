import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 3.0; TAGS = ['grass', 'dry', 'field', 'dirt', 'ground', 'terrain', 'outdoor', 'meadow']; DESCRIPTION = 'Dry trampled grass over bare earth patches (late summer field)'
def build(nt, P, C):
    N, L = C['nodes'], C['link']
    patch = noise4(C, 1.6, 6, 0.6); blades = noise4(C, 60.0, 2, 0.5, (1.0, 6.0, 1.0, 1.0)); fine = noise4(C, 18.0, 4, 0.6)
    g = ramp(C, fine.outputs['Fac'], (0.24, 0.26, 0.10), (0.52, 0.47, 0.22), (0.3, 0.75))
    d = ramp(C, fine.outputs['Fac'], (0.27, 0.21, 0.14), (0.40, 0.32, 0.22), (0.3, 0.7))
    m = maprange(C, patch.outputs['Fac'], 0.0, 1.0, 0.56, 0.64)
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(m.outputs[0], mx.inputs['Factor']); L(g.outputs['Color'], mx.inputs[6]); L(d.outputs['Color'], mx.inputs[7])
    sh = ramp(C, blades.outputs['Fac'], (0.75, 0.75, 0.75), (1.15, 1.15, 1.15), (0.3, 0.7))
    mm = N.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs['Factor'].default_value = 1.0; L(mx.outputs[2], mm.inputs[6]); L(sh.outputs['Color'], mm.inputs[7])
    L(mm.outputs[2], P.inputs['Base Color']); P.inputs['Roughness'].default_value = 0.9
    bump(C, P, blades.outputs['Fac'], 0.35, 0.01)
