def noise4(C, scale, detail=6, rough=0.5, stretch=(1, 1, 1, 1)):
    N, L = C['nodes'], C['link']
    n = N.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
    if stretch != (1, 1, 1, 1):
        mp = N.new('ShaderNodeVectorMath'); mp.operation = 'MULTIPLY'; mp.inputs[1].default_value = stretch[:3]; L(C['vec'], mp.inputs[0]); L(mp.outputs[0], n.inputs['Vector'])
        mw = N.new('ShaderNodeMath'); mw.operation = 'MULTIPLY'; mw.inputs[1].default_value = stretch[3]; L(C['w'], mw.inputs[0]); L(mw.outputs[0], n.inputs['W'])
    else:
        L(C['vec'], n.inputs['Vector']); L(C['w'], n.inputs['W'])
    return n
def ramp(C, src, a, b, pos=(0, 1)):
    r = C['nodes'].new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*a, 1); r.color_ramp.elements[1].color = (*b, 1)
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = pos; C['link'](src, r.inputs['Fac']); return r
def maprange(C, src, lo, hi, a=0, b=1):
    m = C['nodes'].new('ShaderNodeMapRange'); m.inputs['From Min'].default_value = a; m.inputs['From Max'].default_value = b; m.inputs['To Min'].default_value = lo; m.inputs['To Max'].default_value = hi
    C['link'](src, m.inputs['Value']); return m
def bump(C, P, src, strength, dist=0.01):
    b = C['nodes'].new('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = dist; C['link'](src, b.inputs['Height']); C['link'](b.outputs['Normal'], P.inputs['Normal'])
