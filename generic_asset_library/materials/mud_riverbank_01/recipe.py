import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 2.0; TAGS = ['mud', 'riverbank', 'sand', 'ground', 'terrain', 'pebbles', 'outdoor']; DESCRIPTION = 'Damp riverbank mud and silt with scattered pebbles'
def build(nt, P, C):
    N, L = C['nodes'], C['link']
    a = noise4(C, 3.0, 8, 0.6); b = noise4(C, 14.0, 3, 0.5)
    v = N.new('ShaderNodeTexVoronoi'); v.voronoi_dimensions = '4D'; v.inputs['Scale'].default_value = 26.0; v.feature = 'F1'; L(C['vec'], v.inputs['Vector']); L(C['w'], v.inputs['W'])
    peb = maprange(C, v.outputs['Distance'], 1.0, 0.0, 0.08, 0.16)
    c = ramp(C, a.outputs['Fac'], (0.20, 0.16, 0.11), (0.38, 0.31, 0.22), (0.35, 0.7))
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(peb.outputs[0], mx.inputs['Factor']); L(c.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (0.46, 0.43, 0.38, 1)
    L(mx.outputs[2], P.inputs['Base Color'])
    L(maprange(C, a.outputs['Fac'], 0.78, 0.97, 0.3, 0.7).outputs[0], P.inputs['Roughness'])
    h = N.new('ShaderNodeMath'); h.operation = 'MULTIPLY_ADD'; h.inputs[1].default_value = 0.3; L(b.outputs['Fac'], h.inputs[0]); L(peb.outputs[0], h.inputs[2])
    bump(C, P, h.outputs[0], 0.5, 0.01)
