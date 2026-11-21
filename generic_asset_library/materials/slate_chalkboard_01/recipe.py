import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 1.5; TAGS = ['chalkboard', 'blackboard', 'slate', 'school', 'classroom', 'lab', 'vintage']; DESCRIPTION = 'Dark green-black slate chalkboard with faint erased-chalk haze'
def build(nt, P, C):
    haze = noise4(C, 1.2, 3, 0.45, (1.0, 0.5, 1.0, 0.5)); grain = noise4(C, 160.0, 2, 0.5)
    m = C['nodes'].new('ShaderNodeMath'); m.operation = 'MULTIPLY_ADD'; m.inputs[1].default_value = 0.15; C['link'](grain.outputs['Fac'], m.inputs[0]); C['link'](haze.outputs['Fac'], m.inputs[2])
    r = ramp(C, m.outputs[0], (0.045, 0.06, 0.052), (0.085, 0.10, 0.092), (0.35, 0.9)); C['link'](r.outputs['Color'], P.inputs['Base Color'])
    P.inputs['Roughness'].default_value = 0.85; bump(C, P, grain.outputs['Fac'], 0.1, 0.001)
