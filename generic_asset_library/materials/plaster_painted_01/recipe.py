TILE_M = 1.5
TAGS = ['plaster', 'wall', 'painted', 'interior']
DESCRIPTION = 'Painted lime plaster, subtle trowel variation (neutral warm white; tint via a variant recipe)'
def build(nt, P, C):
    N, L = C['nodes'], C['link']
    n1 = N.new('ShaderNodeTexNoise'); n1.noise_dimensions = '4D'; n1.inputs['Scale'].default_value = 3.0; n1.inputs['Detail'].default_value = 8; n1.inputs['Roughness'].default_value = 0.55
    L(C['vec'], n1.inputs['Vector']); L(C['w'], n1.inputs['W'])
    n2 = N.new('ShaderNodeTexNoise'); n2.noise_dimensions = '4D'; n2.inputs['Scale'].default_value = 40.0; n2.inputs['Detail'].default_value = 4
    L(C['vec'], n2.inputs['Vector']); L(C['w'], n2.inputs['W'])
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.70, 0.66, 0.59, 1); ramp.color_ramp.elements[1].color = (0.80, 0.77, 0.70, 1)
    L(n1.outputs['Fac'], ramp.inputs['Fac']); L(ramp.outputs['Color'], P.inputs['Base Color'])
    mix = N.new('ShaderNodeMath'); mix.operation = 'MULTIPLY_ADD'; mix.inputs[1].default_value = 0.25; L(n2.outputs['Fac'], mix.inputs[0]); L(n1.outputs['Fac'], mix.inputs[2])
    b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.25; b.inputs['Distance'].default_value = 0.01; L(mix.outputs[0], b.inputs['Height']); L(b.outputs['Normal'], P.inputs['Normal'])
    r = N.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = 0.78; r.inputs['To Max'].default_value = 0.92; L(n2.outputs['Fac'], r.inputs['Value']); L(r.outputs[0], P.inputs['Roughness'])
