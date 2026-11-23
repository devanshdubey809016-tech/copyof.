import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 1.5; TAGS = ['wood', 'planks', 'weathered', 'boat', 'hull', 'ancient', 'rough', 'timber']; DESCRIPTION = 'Weathered, tarred timber planks (boats, docks, palisades): grey-brown grain, dark seams'
def build(nt, P, C):
    N, L = C['nodes'], C['link']
    b = N.new('ShaderNodeTexBrick'); b.offset = 0.37; b.offset_frequency = 1
    b.inputs['Scale'].default_value = 1.0; b.inputs['Mortar Size'].default_value = 0.006; b.inputs['Mortar Smooth'].default_value = 0.2
    b.inputs['Brick Width'].default_value = 1.6; b.inputs['Row Height'].default_value = 0.2
    b.inputs['Color1'].default_value = (0.30, 0.22, 0.15, 1); b.inputs['Color2'].default_value = (0.38, 0.30, 0.21, 1); b.inputs['Mortar'].default_value = (0.05, 0.04, 0.03, 1); L(C['uv'], b.inputs['Vector'])
    g = noise4(C, 2.0, 12, 0.65, (0.3, 9.0, 0.3, 9.0)); w = noise4(C, 4.0, 6, 0.6)
    gr = ramp(C, g.outputs['Fac'], (0.55, 0.55, 0.55), (1.2, 1.18, 1.12), (0.25, 0.8))
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0; L(b.outputs['Color'], mx.inputs[6]); L(gr.outputs['Color'], mx.inputs[7])
    L(mx.outputs[2], P.inputs['Base Color']); L(maprange(C, w.outputs['Fac'], 0.6, 0.9, 0.3, 0.7).outputs[0], P.inputs['Roughness'])
    h = N.new('ShaderNodeMath'); h.operation = 'MULTIPLY_ADD'; h.inputs[1].default_value = 0.2; L(g.outputs['Fac'], h.inputs[0]); L(b.outputs['Fac'], h.inputs[2])
    bump(C, P, h.outputs[0], 0.45, 0.004)
