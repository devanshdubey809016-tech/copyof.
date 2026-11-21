import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 1.2; TAGS = ['stone', 'terrazzo', 'floor', 'polished', 'lobby', 'modern']; DESCRIPTION = 'Polished light-grey terrazzo stone with fine aggregate chips'
def build(nt, P, C):
    N, L = C['nodes'], C['link']
    v = N.new('ShaderNodeTexVoronoi'); v.voronoi_dimensions = '4D'; v.inputs['Scale'].default_value = 60.0; v.inputs['Randomness'].default_value = 1.0; L(C['vec'], v.inputs['Vector']); L(C['w'], v.inputs['W'])
    chips = ramp(C, v.outputs['Distance'], (0.0, 0.0, 0.0), (1, 1, 1), (0.12, 0.16))
    base = noise4(C, 3.0, 5, 0.5); bc = ramp(C, base.outputs['Fac'], (0.70, 0.70, 0.69), (0.80, 0.80, 0.78))
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(chips.outputs['Color'], mx.inputs['Factor']); mx.inputs[7].default_value = (0.36, 0.37, 0.38, 1); L(bc.outputs['Color'], mx.inputs[7]); mx.inputs[6].default_value = (0.42, 0.41, 0.40, 1)
    v2 = N.new('ShaderNodeTexVoronoi'); v2.voronoi_dimensions = '4D'; v2.inputs['Scale'].default_value = 60.0; L(C['vec'], v2.inputs['Vector']); L(C['w'], v2.inputs['W'])
    L(mx.outputs[2], P.inputs['Base Color']); P.inputs['Roughness'].default_value = 0.16; bump(C, P, chips.outputs['Color'], 0.03, 0.002)
