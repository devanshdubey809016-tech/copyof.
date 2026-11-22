import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 4.0; TAGS = ['ground', 'grass', 'dry', 'savanna', 'africa', 'pasture', 'outdoor', 'field']; DESCRIPTION = 'Dry savanna ground: straw-coloured short grass in patches over reddish sand'
def build(nt, P, C):
    N, L = C['nodes'], C['link']
    patch = noise4(C, 1.6, 6, 0.6); blades = noise4(C, 60.0, 3, 0.7, (1.0, 4.0, 1.0, 4.0)); fine = noise4(C, 200.0, 2, 0.5)
    sand = ramp(C, fine.outputs['Fac'], (0.48, 0.28, 0.15), (0.62, 0.38, 0.21), (0.3, 0.7))
    straw = ramp(C, blades.outputs['Fac'], (0.50, 0.40, 0.20), (0.80, 0.68, 0.40), (0.25, 0.8))
    mk = maprange(C, patch.outputs['Fac'], 0.0, 1.0, 0.42, 0.58)
    m = N.new('ShaderNodeMix'); m.data_type = 'RGBA'; L(mk.outputs[0], m.inputs['Factor']); L(sand.outputs['Color'], m.inputs[6]); L(straw.outputs['Color'], m.inputs[7])
    L(m.outputs[2], P.inputs['Base Color']); P.inputs['Roughness'].default_value = 0.92
    h = N.new('ShaderNodeMath'); h.operation = 'MULTIPLY'; L(blades.outputs['Fac'], h.inputs[0]); L(mk.outputs[0], h.inputs[1])
    bump(C, P, h.outputs[0], 0.5, 0.004)
