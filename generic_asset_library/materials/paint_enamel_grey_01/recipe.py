import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 0.8; TAGS = ['paint', 'enamel', 'steel', 'grey', 'cabinet', 'machine', '1940s', 'industrial', 'vintage']; DESCRIPTION = 'Grey-green baked enamel on steel (1940s machine cabinets), faint orange peel and wear'
def build(nt, P, C):
    peel = noise4(C, 90.0, 3, 0.5); mott = noise4(C, 3.0, 6, 0.55)
    r = ramp(C, mott.outputs['Fac'], (0.205, 0.225, 0.215), (0.265, 0.285, 0.272), (0.3, 0.75)); C['link'](r.outputs['Color'], P.inputs['Base Color'])
    C['link'](maprange(C, mott.outputs['Fac'], 0.30, 0.46, 0.3, 0.75).outputs[0], P.inputs['Roughness']); bump(C, P, peel.outputs['Fac'], 0.12, 0.0015)
