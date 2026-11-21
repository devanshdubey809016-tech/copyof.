import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
TILE_M = 1.2; TAGS = ['wood', 'oak', 'floor', 'strip', 'planks', '1940s', 'vintage', 'institutional']; DESCRIPTION = 'Aged oak strip flooring (15 cm boards, staggered joints), worn satin varnish'
def build(nt, P, C):
    N, L = C['nodes'], C['link']
    b = N.new('ShaderNodeTexBrick'); b.offset = 0.5; b.offset_frequency = 2
    b.inputs['Scale'].default_value = 1.0; b.inputs['Mortar Size'].default_value = 0.0025; b.inputs['Mortar Smooth'].default_value = 0.3
    b.inputs['Brick Width'].default_value = 1.0; b.inputs['Row Height'].default_value = 0.125
    b.inputs['Color1'].default_value = (0.30, 0.17, 0.08, 1); b.inputs['Color2'].default_value = (0.42, 0.25, 0.12, 1); b.inputs['Mortar'].default_value = (0.05, 0.03, 0.015, 1)
    b.inputs['Bias'].default_value = 0.0; L(C['uv'], b.inputs['Vector'])
    g = noise4(C, 2.0, 12, 0.62, (0.25, 6.0, 0.25, 6.0)); f = noise4(C, 6.0, 4, 0.5)
    gr = ramp(C, g.outputs['Fac'], (0.62, 0.62, 0.62), (1.15, 1.15, 1.15), (0.3, 0.75))
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0; L(b.outputs['Color'], mx.inputs[6]); L(gr.outputs['Color'], mx.inputs[7])
    L(mx.outputs[2], P.inputs['Base Color'])
    rr = maprange(C, f.outputs['Fac'], 0.32, 0.55, 0.3, 0.7); L(rr.outputs[0], P.inputs['Roughness'])
    mz = N.new('ShaderNodeMath'); mz.operation = 'MULTIPLY_ADD'; mz.inputs[1].default_value = 0.15; L(g.outputs['Fac'], mz.inputs[0]); L(b.outputs['Fac'], mz.inputs[2])
    bump(C, P, mz.outputs[0], 0.25, 0.002)
