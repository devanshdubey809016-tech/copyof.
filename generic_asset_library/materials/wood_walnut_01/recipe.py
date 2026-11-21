import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 1.0; TAGS = ['wood', 'walnut', 'panel', 'veneer', 'furniture']; DESCRIPTION = 'Walnut veneer, straight grain, satin finish'
def build(nt, P, C):
    g = noise4(C, 3.0, 10, 0.6, (0.12, 0.12, 9.0, 9.0)); f = noise4(C, 1.5, 4, 0.5)
    m = C['nodes'].new('ShaderNodeMath'); m.operation = 'MULTIPLY_ADD'; m.inputs[1].default_value = 0.4; C['link'](f.outputs['Fac'], m.inputs[0]); C['link'](g.outputs['Fac'], m.inputs[2])
    r = ramp(C, m.outputs[0], (0.05, 0.024, 0.011), (0.15, 0.075, 0.035), (0.35, 0.85)); C['link'](r.outputs['Color'], P.inputs['Base Color'])
    C['link'](maprange(C, g.outputs['Fac'], 0.42, 0.30, 0.3, 0.7).outputs[0], P.inputs['Roughness']); bump(C, P, g.outputs['Fac'], 0.06, 0.003)
