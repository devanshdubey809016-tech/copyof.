import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 0.6; TAGS = ['steel', 'stainless', 'brushed', 'metal', 'elevator', 'appliance']; DESCRIPTION = 'Brushed stainless steel, fine horizontal grain'
def build(nt, P, C):
    st = noise4(C, 4.0, 12, 0.7, (0.15, 0.15, 6.0, 6.0)); base = noise4(C, 2.0, 3, 0.5)
    r = ramp(C, st.outputs['Fac'], (0.55, 0.56, 0.58), (0.78, 0.79, 0.80), (0.3, 0.7)); C['link'](r.outputs['Color'], P.inputs['Base Color'])
    P.inputs['Metallic'].default_value = 1.0; C['link'](maprange(C, st.outputs['Fac'], 0.32, 0.18, 0.3, 0.7).outputs[0], P.inputs['Roughness']); bump(C, P, st.outputs['Fac'], 0.08, 0.002)
