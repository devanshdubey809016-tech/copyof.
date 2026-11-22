import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 1.0; TAGS = ['thatch', 'straw', 'roof', 'grass', 'hut', 'africa', 'rural', 'traditional']; DESCRIPTION = 'Grass thatch roofing: layered straw strands (strands run along V), sun-bleached'
def build(nt, P, C):
    N, L = C['nodes'], C['link']
    strands = noise4(C, 7.0, 4, 0.6, (14.0, 0.6, 14.0, 0.6)); layers = N.new('ShaderNodeTexWave'); layers.wave_type = 'BANDS'; layers.bands_direction = 'Y'
    layers.inputs['Scale'].default_value = 8.0; layers.inputs['Distortion'].default_value = 1.5; L(C['uv'], layers.inputs['Vector'])
    c = ramp(C, strands.outputs['Fac'], (0.36, 0.28, 0.15), (0.78, 0.66, 0.42), (0.3, 0.75))
    sh = maprange(C, layers.outputs['Fac'], 0.65, 1.0)
    m = N.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'; L(sh.outputs[0], m.inputs['Factor']); L(c.outputs['Color'], m.inputs[6]); m.inputs[7].default_value = (0.55, 0.5, 0.45, 1)
    L(m.outputs[2], P.inputs['Base Color']); P.inputs['Roughness'].default_value = 0.9
    h = N.new('ShaderNodeMath'); h.operation = 'ADD'; L(strands.outputs['Fac'], h.inputs[0]); L(layers.outputs['Fac'], h.inputs[1])
    bump(C, P, h.outputs[0], 0.8, 0.01)
