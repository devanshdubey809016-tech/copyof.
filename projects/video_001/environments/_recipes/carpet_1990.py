import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 0.8; TAGS = ['carpet', '1990s', 'patterned', 'burgundy', 'hotel', 'office', 'retro']; DESCRIPTION = 'Burgundy 1990s commercial carpet with gold/teal confetti flecks'
def build(nt, P, C):
    N, L = C['nodes'], C['link']
    v = N.new('ShaderNodeTexVoronoi'); v.voronoi_dimensions = '4D'; v.inputs['Scale'].default_value = 18.0; L(C['vec'], v.inputs['Vector']); L(C['w'], v.inputs['W'])
    sel = ramp(C, v.outputs['Distance'], (1, 1, 1), (0, 0, 0), (0.16, 0.19))
    cell = ramp(C, v.outputs['Color'], (0.62, 0.42, 0.08), (0.04, 0.28, 0.30), (0.45, 0.55))
    pile = noise4(C, 140.0, 2, 0.5); base = ramp(C, pile.outputs['Fac'], (0.11, 0.012, 0.022), (0.18, 0.025, 0.04), (0.3, 0.7))
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(sel.outputs['Color'], mx.inputs['Factor']); L(base.outputs['Color'], mx.inputs[6]); L(cell.outputs['Color'], mx.inputs[7])
    L(mx.outputs[2], P.inputs['Base Color']); P.inputs['Roughness'].default_value = 0.95; bump(C, P, pile.outputs['Fac'], 0.45, 0.004)
