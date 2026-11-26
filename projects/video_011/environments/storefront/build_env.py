"""video_011 / storefront: CORNER STOP 24 seen from the street at night. Street is at -Y, building interior at +Y (same layout as shopfloor: glass front at y=0, x -6..6).
Sidewalk y -4.5..0, curb, road, 2 street lamps, awning + lit sign, DYNAMIC speakers (above door), DYNAMIC ladder / police car / graffiti, bench, bin, bike rack, parked car, side wall (x=6.3) for graffiti."""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender'))
import envkit as K
import bpy
TEX = os.path.join(HERE, '../_shared/tex')
K.new_scene(world_color=(0.02, 0.03, 0.085), world_strength=0.7)
P = K.mat_pbr
conc = P('sf_conc', color=(0.34, 0.34, 0.35), rough=0.9); curb = P('sf_curb', color=(0.50, 0.50, 0.50), rough=0.9); asph = P('sf_asph', color=(0.09, 0.09, 0.10), rough=0.85)
brick = P('sf_brick', color=(0.42, 0.20, 0.15), rough=0.9); wallc = P('sf_wall', color=(0.80, 0.78, 0.72), rough=0.85); frame = P('sf_frame', color=(0.07, 0.07, 0.08), rough=0.4, metal=0.5)
glass = K.mat_glass('sf_glass', color=(0.85, 0.95, 1.0), rough=0.05, style='thin'); dark = P('sf_dark', color=(0.03, 0.03, 0.035), rough=0.6)
green = P('sf_green', color=(0.05, 0.38, 0.26), rough=0.8); metal = P('sf_metal', color=(0.55, 0.57, 0.6), rough=0.4, metal=0.8); wood = P('sf_wood', color=(0.40, 0.26, 0.14), rough=0.7)
shelf = P('sf_shelf', color=(0.72, 0.74, 0.76), rough=0.45, metal=0.25); floor = P('sf_floor', color=(0.62, 0.62, 0.58), rough=0.35); ceil = P('sf_ceil', color=(0.85, 0.85, 0.84), rough=0.9)
panelE = K.mat_emit('sf_panel', color=(0.92, 0.97, 1.0), strength=7.0); fridgeE = K.mat_emit('sf_fridge', color=(0.75, 0.92, 1.0), strength=4.0)
lampE = K.mat_emit('sf_lamp', color=(1.0, 0.74, 0.40), strength=9.0); winE = K.mat_emit('sf_win', color=(1.0, 0.86, 0.55), strength=3.0)
spkE = K.mat_emit('sf_spk', color=(1.0, 0.78, 0.45), strength=2.6); spkB = P('sf_spkbody', color=(0.20, 0.20, 0.23), rough=0.45, metal=0.3)
def NL(o): o['no_lightmap'] = True; return o
PRODC = [(0.86, 0.25, 0.2), (0.95, 0.75, 0.2), (0.25, 0.55, 0.85), (0.3, 0.7, 0.45), (0.8, 0.35, 0.65), (0.9, 0.9, 0.88), (0.95, 0.5, 0.15)]
# ground
K.box('sidewalk', (40, 4.5, 0.3), loc=(0, -2.25, -0.15), mat=conc, bevel=0)
K.box('curb', (40, 0.3, 0.3), loc=(0, -4.65, -0.08), mat=curb, bevel=0.01)
K.box('road', (40, 15, 0.3), loc=(0, -12.3, -0.3), mat=asph, bevel=0)
NL(K.box('road_far', (200, 40, 0.3), loc=(0, -38, -0.3), mat=asph, bevel=0))
K.box('alley', (6.5, 12, 0.3), loc=(9.6, 5.8, -0.15), mat=conc, bevel=0)
K.box('sidewalk_e', (8, 4.5, 0.3), loc=(10.5, -2.25, -0.15), mat=conc, bevel=0)
for k in range(9): K.box(f'dash{k}', (2.4, 0.18, 0.01), loc=(-18 + 4.6 * k, -12.0, 0.005), mat=P('sf_dash', color=(0.8, 0.75, 0.3), rough=0.8), bevel=0, collide=False)
# building shell (interior simplified to match shopfloor through the glass)
K.box('floor', (12, 10, 0.2), loc=(0, 5, -0.1), mat=floor, bevel=0); K.box('ceiling', (12.4, 10.4, 0.2), loc=(0, 5, 3.3), mat=ceil, bevel=0)
K.box('wall_back', (12.4, 0.3, 4.2), loc=(0, 10.2, 2.1), mat=wallc, bevel=0)
K.box('wall_l', (0.3, 10.4, 4.2), loc=(-6.25, 5, 2.1), mat=wallc, bevel=0); K.box('wall_r', (0.3, 10.4, 4.2), loc=(6.25, 5, 2.1), mat=brick, bevel=0)
K.box('roof', (12.8, 10.8, 0.25), loc=(0, 5, 4.2), mat=dark, bevel=0); K.box('parapet', (12.8, 0.2, 0.7), loc=(0, -0.2, 4.45), mat=wallc, bevel=0)
K.box('front_bulk', (12.5, 0.3, 0.9), loc=(0, -0.1, 0.45), mat=wallc, bevel=0); K.box('front_head', (12.5, 0.3, 1.3), loc=(0, -0.1, 3.0), mat=wallc, bevel=0)
K.box('front_glass', (11.96, 0.04, 2.1), loc=(0, -0.06, 1.95), mat=glass, bevel=0, collide=False)
for k in range(5): K.box(f'fmull{k}', (0.08, 0.1, 2.0), loc=(-5.0 + 2.5 * k, -0.2, 1.95), mat=frame, bevel=0, collide=False)
for sx in (-1, 1): K.box(f'sdoor{sx}', (0.95, 0.04, 2.1), loc=(sx * 0.5, -0.2, 1.1), mat=glass, bevel=0, collide=False)
K.box('door_head', (2.2, 0.12, 0.08), loc=(0, -0.2, 2.98), mat=frame, bevel=0, collide=False)
# awning + lit sign
K.box('awning', (12.6, 1.5, 0.1), loc=(0, -1.0, 3.05), mat=green, bevel=0.01); K.box('awning_edge', (12.6, 0.08, 0.3), loc=(0, -1.75, 2.95), mat=green, bevel=0)
K.box('sign_back', (6.6, 0.16, 1.32), loc=(0, -0.38, 3.9), mat=dark, bevel=0.01)
K.decal('sign', K.mat_image('sf_signm', os.path.join(TEX, 'sign.png'), emissive=2.6), (6.4, 1.28), loc=(0, -0.47, 3.9), rot=(90, 0, 0))
K.decal('open_sign', K.mat_image('sf_open', os.path.join(TEX, 'open.png'), emissive=2.0), (0.8, 0.4), loc=(-1.9, -0.32, 1.3), rot=(90, 0, 0))
# DYNAMIC speakers over the door (box + cone face + rim glow), pivot at their centre
for nm, x in (('speaker_L', -1.7), ('speaker_R', 1.7)):
    sp = K.box(nm, (0.46, 0.34, 0.62), loc=(x, -0.5, 2.72), mat=spkB, bevel=0.03, collide=False)
    cone = K.cylinder(nm + '_cone', 0.17, 0.05, loc=(x, -0.7, 2.62), rot=(90, 0, 0), mat=spkE, verts=20, bevel=0, collide=False); cone.parent = sp; cone.matrix_parent_inverse = sp.matrix_world.inverted()
    tw = K.cylinder(nm + '_tweet', 0.07, 0.05, loc=(x, -0.7, 2.86), rot=(90, 0, 0), mat=metal, verts=14, bevel=0, collide=False); tw.parent = sp; tw.matrix_parent_inverse = sp.matrix_world.inverted()
    K.make_dynamic(sp)
# shelves / fridge / counter visible through the glass
for r, y in enumerate((3.4, 5.8, 8.2)):
    for si, x0 in enumerate((-4.4, -0.5)):
        K.box(f'gon{r}{si}', (3.4, 0.7, 1.7), loc=(x0 + 0.2, y, 0.85), mat=shelf, bevel=0.01)
        for lv in range(4):
            K.box(f'gp{r}{si}{lv}', (3.3, 0.74, 0.24), loc=(x0 + 0.2, y, 0.3 + 0.36 * lv), mat=P(f'sf_pr{(r * 3 + si * 2 + lv) % 7}', color=PRODC[(r * 3 + si * 2 + lv) % 7], rough=0.5), bevel=0, collide=False)
K.box('fridge', (11.6, 0.9, 2.3), loc=(0, 9.55, 1.15), mat=frame, bevel=0.01); K.box('fridge_glow', (11.4, 0.05, 2.1), loc=(0, 9.08, 1.15), mat=fridgeE, bevel=0, collide=False)
K.box('counter', (3.6, 1.0, 1.05), loc=(3.9, 1.9, 0.525), mat=wood, bevel=0.01); K.box('counter_top', (3.7, 1.1, 0.06), loc=(3.9, 1.9, 1.08), mat=dark, bevel=0.005)
for r, y in enumerate((2.6, 5.0, 7.4)):
    for c, x in enumerate((-3.0, 3.0)): K.box(f'cpanel{r}{c}', (1.2, 2.2, 0.05), loc=(x, y, 3.17), mat=panelE, bevel=0, collide=False)
# street furniture
for sx, x in ((-1, -9.5), (1, 9.5)):
    K.cylinder(f'pole{sx}', 0.08, 6.2, loc=(x, -4.6, 3.1), mat=dark, verts=10, bevel=0, collide=False)
    K.box(f'arm{sx}', (1.4, 0.08, 0.08), loc=(x - sx * 0.7, -4.6, 6.1), mat=dark, bevel=0, collide=False)
    K.box(f'head{sx}', (0.8, 0.34, 0.12), loc=(x - sx * 1.3, -4.6, 6.05), mat=lampE, bevel=0.01, collide=False)
K.box('bench_seat', (1.8, 0.5, 0.08), loc=(3.2, -3.3, 0.5), mat=wood, bevel=0.01, collide=False); K.box('bench_back', (1.8, 0.07, 0.5), loc=(3.2, -3.55, 0.78), mat=wood, bevel=0.01, collide=False)
for sx in (-0.75, 0.75): K.box(f'bench_leg{sx}', (0.06, 0.45, 0.5), loc=(3.2 + sx, -3.3, 0.25), mat=metal, bevel=0, collide=False)
K.cylinder('bin', 0.3, 0.9, loc=(5.8, -3.9, 0.45), mat=P('sf_bin', color=(0.12, 0.25, 0.14), rough=0.5), verts=16, bevel=0.01, collide=False)
for k in range(4): K.box(f'rack{k}', (0.05, 0.05, 0.7), loc=(-5.6 + 0.3 * k, -0.7, 0.35), mat=metal, bevel=0, collide=False)
K.box('rack_bar', (1.0, 0.05, 0.05), loc=(-5.15, -0.7, 0.7), mat=metal, bevel=0, collide=False)
K.box('news_box', (0.5, 0.45, 0.9), loc=(5.4, -1.2, 0.45), mat=P('sf_news', color=(0.15, 0.3, 0.7), rough=0.4), bevel=0.02, collide=False)
def car(prefix, loc, yaw, col, dyn=False, bar=False):
    body = K.box(prefix + '_body', (4.4, 1.8, 0.7), loc=(0, 0, 0.62), mat=P(prefix + '_paint', color=col, rough=0.3, metal=0.3), bevel=0.06, collide=not dyn)
    parts = [body]
    cab = K.box(prefix + '_cab', (2.2, 1.6, 0.6), loc=(-0.2, 0, 1.22), mat=P(prefix + '_cabp', color=col, rough=0.3, metal=0.3), bevel=0.08, collide=False); parts.append(cab)
    gl = K.box(prefix + '_glass', (2.22, 1.62, 0.4), loc=(-0.2, 0, 1.24), mat=P(prefix + '_gl', color=(0.05, 0.07, 0.1), rough=0.1), bevel=0.06, collide=False); parts.append(gl)
    for sx in (-1.45, 1.45):
        for sy in (-0.85, 0.85): parts.append(K.cylinder(f'{prefix}_w{sx}{sy}', 0.34, 0.25, loc=(sx, sy, 0.34), rot=(90, 0, 0), mat=dark, verts=16, bevel=0, collide=False))
    parts.append(K.box(prefix + '_hl', (0.05, 1.3, 0.14), loc=(2.2, 0, 0.7), mat=K.mat_emit(prefix + '_hlE', color=(1, 0.95, 0.8), strength=6.0), bevel=0, collide=False))
    parts.append(K.box(prefix + '_tl', (0.05, 1.3, 0.12), loc=(-2.2, 0, 0.74), mat=K.mat_emit(prefix + '_tlE', color=(1, 0.1, 0.05), strength=4.0), bevel=0, collide=False))
    if bar:
        parts.append(K.box(prefix + '_barR', (0.3, 0.5, 0.14), loc=(-0.2, 0.4, 1.58), mat=K.mat_emit(prefix + '_bR', color=(1, 0.1, 0.1), strength=12.0), bevel=0, collide=False))
        parts.append(K.box(prefix + '_barB', (0.3, 0.5, 0.14), loc=(-0.2, -0.4, 1.58), mat=K.mat_emit(prefix + '_bB', color=(0.15, 0.3, 1.0), strength=12.0), bevel=0, collide=False))
    root = bpy.data.objects.new(prefix, None); K.coll('DYNAMIC' if dyn else 'STATIC').objects.link(root)
    for o in parts: o.parent = root
    root.location = loc; root.rotation_euler = (0, 0, math.radians(yaw))
    if dyn: K.make_dynamic(root)
    return root
car('car1', (-9.5, -8.2, 0), 0, (0.55, 0.12, 0.12))
car('police', (-30.0, -8.2, 0), 0, (0.92, 0.92, 0.95), dyn=True, bar=True)
# DYNAMIC ladder leaning on the wall by the door
lad = bpy.data.objects.new('ladder', None); K.coll('DYNAMIC').objects.link(lad)
for sx in (-0.33, 0.33):
    r = K.box(f'ladder_rail{sx}', (0.06, 0.05, 3.0), loc=(sx, -0.72, 1.45), rot=(-18, 0, 0), mat=P('sf_ladder', color=(0.85, 0.62, 0.15), rough=0.5), bevel=0, collide=False); r.parent = lad
for k in range(8):
    z = 0.35 + 0.34 * k; r = K.box(f'ladder_run{k}', (0.66, 0.04, 0.04), loc=(0, -0.72 + (z - 1.45) * 0.3249, z), mat=P('sf_ladder', color=(0.85, 0.62, 0.15), rough=0.5), bevel=0, collide=False); r.parent = lad
lad.location = (0, 0, 0); K.make_dynamic(lad)
# graffiti on the side wall (DYNAMIC so shots can reveal it)
g = K.decal('graffiti', K.mat_image('sf_graf', os.path.join(TEX, 'graffiti.png'), alpha=True), (4.0, 2.0), loc=(6.42, 4.5, 1.5), rot=(90, 0, 90)); K.make_dynamic(g)
# far block across the street + distant windows
for k in range(5):
    NL(K.box(f'far{k}', (16 + 3 * k, 10, 9 + 2 * (k % 3)), loc=(-48 + 26 * k, -40, 4.5), mat=P(f'sf_far{k}', color=(0.10, 0.09, 0.11), rough=0.9), bevel=0, collide=False))
    for w in range(5): NL(K.box(f'farwin{k}{w}', (1.4, 0.05, 1.0), loc=(-52 + 26 * k + 2.8 * w, -34.9, 3.0 + 2.2 * ((w + k) % 3)), mat=winE if (w + k) % 2 else dark, bevel=0, collide=False))
# lights: 2 street lamps + door spill (masked), baked interior fills + cool night sky fill
K.light('lamp_L', 'SPOT', loc=(-8.2, -4.6, 6.0), target=(-3.0, -2.5, 0.0), power=3800, color=(1.0, 0.72, 0.42), radius=0.2, spot_deg=100, blend=0.5, mode='mask')
K.light('lamp_R', 'SPOT', loc=(8.2, -4.6, 6.0), target=(3.0, -2.5, 0.0), power=3800, color=(1.0, 0.72, 0.42), radius=0.2, spot_deg=100, blend=0.5, mode='mask')
K.light('door_spill', 'SPOT', loc=(0, -0.9, 2.9), target=(0, -3.2, 0.0), power=900, color=(1.0, 0.92, 0.78), radius=0.2, spot_deg=120, blend=0.6, mode='mask')
for k, y in enumerate((2.6, 5.0, 7.4)): K.light(f'ceil_fill{k}', 'AREA', loc=(0, y, 3.1), rot=(180, 0, 0), power=520, color=(0.92, 0.97, 1.0), size=5.5, mode='baked')
K.light('fridge_fill', 'AREA', loc=(0, 9.0, 1.2), rot=(90, 0, 0), power=160, color=(0.75, 0.92, 1.0), size=6.0, mode='baked')
K.light('alley_fill', 'AREA', loc=(12.5, 4.5, 2.6), rot=(90, 0, -90), power=420, color=(1.0, 0.85, 0.65), size=5.0, mode='baked')
K.light('sky_fill', 'AREA', loc=(0, -6.0, 12.0), rot=(180, 0, 0), power=160, color=(0.30, 0.40, 0.85), size=40.0, mode='baked')
K.probe('street', (0, -5.0, 1.6), (-18, -16, -0.1), (18, 10.5, 7.0))
json.dump([-30, 20, -20, 10.5, -0.3, 8.0], open(os.path.join(HERE, 'vv_box.json'), 'w'))
K.save(__file__)
