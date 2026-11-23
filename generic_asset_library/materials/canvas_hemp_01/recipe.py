import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 1.0; TAGS = ['canvas', 'fabric', 'tent', 'cloth', 'hemp', 'sail', 'ancient']; DESCRIPTION = 'Coarse undyed hemp canvas (tents, sails, sacks), weave and grime'
def build(nt, P, C):
    N, L = C['nodes'], C['link']
    wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 90.0; wv.inputs['Distortion'].default_value = 1.0; L(C['uv'], wv.inputs['Vector'])
    wv2 = N.new('ShaderNodeTexWave'); wv2.bands_direction = 'Y'; wv2.inputs['Scale'].default_value = 90.0; wv2.inputs['Distortion'].default_value = 1.0; L(C['uv'], wv2.inputs['Vector'])
    m = N.new('ShaderNodeMath'); m.operation = 'MULTIPLY'; L(wv.outputs['Fac'], m.inputs[0]); L(wv2.outputs['Fac'], m.inputs[1])
    gr = noise4(C, 3.0, 8, 0.6)
    c = ramp(C, gr.outputs['Fac'], (0.50, 0.44, 0.34), (0.70, 0.64, 0.52), (0.3, 0.75))
    mm = N.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; L(m.outputs[0], mm.inputs['Factor']); mm.inputs['Factor'].default_value = 0.25; L(c.outputs['Color'], mm.inputs[6]); mm.inputs[7].default_value = (0.8, 0.8, 0.8, 1)
    L(mm.outputs[2], P.inputs['Base Color']); P.inputs['Roughness'].default_value = 0.92
    bump(C, P, m.outputs[0], 0.2, 0.002)
