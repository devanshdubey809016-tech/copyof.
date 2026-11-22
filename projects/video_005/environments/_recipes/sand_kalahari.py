import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 3.0; TAGS = ['sand', 'ground', 'desert', 'kalahari', 'africa', 'savanna', 'outdoor', 'red', 'yard']; DESCRIPTION = 'Red-orange Kalahari sand with wind ripples, darker grit and small pebbles'
def build(nt, P, C):
    N, L = C['nodes'], C['link']
    big = noise4(C, 2.2, 5, 0.55); rip = noise4(C, 9.0, 2, 0.4, (1.0, 6.0, 1.0, 6.0)); grit = noise4(C, 120.0, 2, 0.6)
    vor = N.new('ShaderNodeTexVoronoi'); vor.voronoi_dimensions = '4D'; vor.inputs['Scale'].default_value = 38.0; L(C['vec'], vor.inputs['Vector']); L(C['w'], vor.inputs['W'])
    peb = maprange(C, vor.outputs['Distance'], 1.0, 0.0, 0.0, 0.09)
    c0 = ramp(C, big.outputs['Fac'], (0.50, 0.25, 0.12), (0.72, 0.42, 0.22), (0.3, 0.75))
    g = ramp(C, grit.outputs['Fac'], (0.80, 0.80, 0.80), (1.12, 1.10, 1.08), (0.35, 0.7))
    m1 = N.new('ShaderNodeMix'); m1.data_type = 'RGBA'; m1.blend_type = 'MULTIPLY'; m1.inputs['Factor'].default_value = 1.0; L(c0.outputs['Color'], m1.inputs[6]); L(g.outputs['Color'], m1.inputs[7])
    m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.inputs[7].default_value = (0.36, 0.28, 0.22, 1); L(peb.outputs[0], m2.inputs['Factor']); L(m1.outputs[2], m2.inputs[6])
    L(m2.outputs[2], P.inputs['Base Color']); P.inputs['Roughness'].default_value = 0.95
    h = N.new('ShaderNodeMath'); h.operation = 'MULTIPLY_ADD'; h.inputs[1].default_value = 0.5; L(rip.outputs['Fac'], h.inputs[0]); L(peb.outputs[0], h.inputs[2])
    bump(C, P, h.outputs[0], 0.35, 0.004)
