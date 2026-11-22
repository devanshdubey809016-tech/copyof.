import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 1.0; TAGS = ['wood', 'weathered', 'grey', 'fence', 'post', 'rail', 'barn', 'rural', 'outdoor', 'gate']; DESCRIPTION = 'Sun-bleached silver-grey weathered wood: open grain, checks along the grain (grain runs along V)'
def build(nt, P, C):
    N, L = C['nodes'], C['link']
    grain = noise4(C, 3.0, 10, 0.65, (0.35, 9.0, 0.35, 9.0)); checks = noise4(C, 12.0, 3, 0.5, (0.25, 6.0, 0.25, 6.0)); tone = noise4(C, 1.5, 3, 0.5)
    c = ramp(C, grain.outputs['Fac'], (0.30, 0.27, 0.23), (0.62, 0.58, 0.52), (0.3, 0.72))
    t = ramp(C, tone.outputs['Fac'], (0.85, 0.80, 0.72), (1.1, 1.08, 1.05))
    m = N.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'; m.inputs['Factor'].default_value = 1.0; L(c.outputs['Color'], m.inputs[6]); L(t.outputs['Color'], m.inputs[7])
    ck = maprange(C, checks.outputs['Fac'], 1.0, 0.0, 0.62, 0.7)
    m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; m2.inputs[7].default_value = (0.08, 0.07, 0.06, 1); L(ck.outputs[0], m2.inputs['Factor']); L(m.outputs[2], m2.inputs[6])
    L(m2.outputs[2], P.inputs['Base Color']); P.inputs['Roughness'].default_value = 0.85
    h = N.new('ShaderNodeMath'); h.operation = 'SUBTRACT'; L(grain.outputs['Fac'], h.inputs[0]); L(ck.outputs[0], h.inputs[1])
    bump(C, P, h.outputs[0], 0.5, 0.004)
