import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 2.0; TAGS = ['mud', 'plaster', 'daub', 'wall', 'adobe', 'hut', 'africa', 'rural', 'earth']; DESCRIPTION = 'Hand-smoothed ochre mud plaster with trowel swirls and hairline cracks'
def build(nt, P, C):
    N, L = C['nodes'], C['link']
    sw = noise4(C, 3.0, 6, 0.55); fine = noise4(C, 90.0, 2, 0.5)
    vor = N.new('ShaderNodeTexVoronoi'); vor.voronoi_dimensions = '4D'; vor.feature = 'DISTANCE_TO_EDGE'; vor.inputs['Scale'].default_value = 6.0; L(C['vec'], vor.inputs['Vector']); L(C['w'], vor.inputs['W'])
    crack = maprange(C, vor.outputs['Distance'], 0.0, 1.0, 0.0, 0.025)
    c = ramp(C, sw.outputs['Fac'], (0.55, 0.33, 0.17), (0.74, 0.50, 0.29), (0.3, 0.75))
    m = N.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'; m.inputs['Factor'].default_value = 1.0; L(c.outputs['Color'], m.inputs[6]); L(ramp(C, crack.outputs[0], (0.55, 0.5, 0.48), (1, 1, 1)).outputs['Color'], m.inputs[7])
    L(m.outputs[2], P.inputs['Base Color']); P.inputs['Roughness'].default_value = 0.9
    h = N.new('ShaderNodeMath'); h.operation = 'MULTIPLY_ADD'; h.inputs[1].default_value = 0.3; L(sw.outputs['Fac'], h.inputs[0]); L(crack.outputs[0], h.inputs[2])
    bump(C, P, h.outputs[0], 0.4, 0.006)
