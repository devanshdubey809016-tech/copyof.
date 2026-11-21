import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 0.5; TAGS = ['carpet', 'office', 'loop', 'grey', 'floor']; DESCRIPTION = 'Modern charcoal loop-pile office carpet'
def build(nt, P, C):
    n = noise4(C, 120.0, 2, 0.5); m = noise4(C, 8.0, 4, 0.5)
    r = ramp(C, n.outputs['Fac'], (0.035, 0.037, 0.040), (0.075, 0.078, 0.082), (0.3, 0.7)); C['link'](r.outputs['Color'], P.inputs['Base Color'])
    P.inputs['Roughness'].default_value = 0.95; bump(C, P, n.outputs['Fac'], 0.5, 0.004)
