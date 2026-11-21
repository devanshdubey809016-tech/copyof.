"""video_002 / museum: a present-day history-of-computing gallery. Deep blue-grey walls, dark polished floor, one glass vitrine
on a pedestal holding the 1947 logbook open at the moth page under a warm spot; dim background exhibits (vacuum tubes, punch
cards, a relay panel fragment) and a gold wall title. Vitrine centre (0, 0); logbook page top at z = 1.03."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender'))
import envkit as K
import bmesh, bpy
TEX = os.path.join(HERE, '../_shared/tex')

K.new_scene(world_color=(0.05, 0.06, 0.08), world_strength=0.3)
floor_m = K.mat_pbr('floor_resin', color=(0.07, 0.075, 0.085), rough=0.18)
wall_m = K.mat_pbr('gallery_wall', color=(0.13, 0.16, 0.21), rough=0.85)
ceil_m = K.mat_pbr('gallery_ceiling', color=(0.05, 0.05, 0.06), rough=0.9)
plinth = K.mat_pbr('plinth_charcoal', color=(0.10, 0.10, 0.11), rough=0.55)
oak = K.mat_pbr('bench_oak', lib='wood_oak_strip_01', tile=1.2)
steel = K.mat_pbr('steel_dark', color=(0.32, 0.33, 0.34), rough=0.35, metal=1.0)
glass = K.mat_glass('vitrine_glass', rough=0.005, style='thin')
paper_white = K.mat_pbr('paper_edge', color=(0.82, 0.80, 0.72), rough=0.85)
cover = K.mat_image('log_cover', os.path.join(TEX, 'log_cover.png'), rough=0.7, tile=0.3)
track_m = K.mat_pbr('track_black', color=(0.02, 0.02, 0.02), rough=0.5)
spot_lens = K.mat_emit('spot_lens', color=(1.0, 0.86, 0.66), strength=14.0)
tube_glass = K.mat_glass('tube_glass', rough=0.02, style='thin')

K.box('floor', (10, 10, 0.1), loc=(0, 0, -0.05), mat=floor_m, collide=False, bevel=0)
K.box('ceiling', (10, 10, 0.1), loc=(0, 0, 3.55), mat=ceil_m, collide=False, bevel=0)
K.box('wall_back', (10, 0.2, 3.5), loc=(0, 3.1, 1.75), mat=wall_m, collide=False, bevel=0)
K.box('wall_left', (0.2, 10, 3.5), loc=(-3.6, 0, 1.75), mat=wall_m, collide=False, bevel=0)
K.box('wall_right', (0.2, 10, 3.5), loc=(3.6, 0, 1.75), mat=wall_m, collide=False, bevel=0)
K.box('wall_front', (10, 0.2, 3.5), loc=(0, -4.2, 1.75), mat=wall_m, collide=False, bevel=0)
K.decal('wall_title', K.mat_image('museum_title', os.path.join(TEX, 'museum_title.png'), rough=0.4, metal=0.3), (2.6, 0.54), loc=(0, 2.9988, 2.45))

# hero vitrine: plinth 0.6 x 0.5 x 0.95, glass case 0.56 x 0.46 x 0.34 on top, logbook open inside on a tilted cradle
K.box('plinth', (0.6, 0.5, 0.95), loc=(0, 0, 0.475), mat=plinth, bevel=0.006)
K.box('case_base', (0.6, 0.5, 0.02), loc=(0, 0, 0.96), mat=steel, bevel=0.003)
K.box('case_glass_top', (0.56, 0.46, 0.006), loc=(0, 0, 1.313), mat=glass, collide=False, bevel=0)
for sx in (-1, 1):
    K.box(f'case_glass_side_{sx}', (0.006, 0.46, 0.34), loc=(sx * 0.277, 0, 1.14), mat=glass, collide=False, bevel=0)
    K.box(f'case_glass_end_{sx}', (0.548, 0.006, 0.34), loc=(0, sx * 0.227, 1.14), mat=glass, collide=False, bevel=0)
CR = math.radians(14)       # cradle tilt toward the visitor (-Y)
bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((-0.25, -0.17, 0), (0.25, -0.17, 0), (0.25, 0.17, 0.085), (-0.25, 0.17, 0.085), (-0.25, 0.17, 0), (0.25, 0.17, 0))]
bm.faces.new((vs[0], vs[1], vs[2], vs[3])); bm.faces.new((vs[3], vs[2], vs[5], vs[4])); bm.faces.new((vs[0], vs[3], vs[4])); bm.faces.new((vs[1], vs[5], vs[2])); bm.faces.new((vs[0], vs[4], vs[5], vs[1]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
K.from_bmesh('cradle', bm, K.mat_pbr('cradle_felt', color=(0.06, 0.06, 0.07), rough=0.95), loc=(0, 0, 0.97))
def on_cradle(x, y, h):        # point on the tilted cradle face, h above it
    return (x, y, 0.97 + 0.0425 + y * math.tan(CR) * (0.085 / 0.34) / math.tan(CR) + h)
# open logbook (left page + final right page) lying on the cradle, readable from the -Y side
for nm, x, img in (('page_l', 0.108, 'log_left.png'), ('page_r', -0.108, 'log_right_final.png')):
    x = -x   # visitor stands at -Y facing +Y: their right is +X -> the right-hand page at +X
    K.box(f'mus_block_{nm}', (0.205, 0.284, 0.012), loc=(x, 0, 0), mat=paper_white, bevel=0.002, collide=False)
    K.decal(f'mus_{nm}', K.mat_image(f'mus_{nm}', os.path.join(TEX, img), rough=0.85), (0.2, 0.286), loc=(x, 0, 0.0068), rot=(0, 0, 0))
K.box('mus_cover', (0.44, 0.30, 0.008), loc=(0, 0, -0.01), mat=cover, bevel=0.002)
book = [o for o in bpy.data.objects if o.name.startswith(('mus_block_', 'mus_page', 'mus_cover'))]
ang = math.degrees(math.atan2(0.085, 0.34))
for o in book:   # tilt the book onto the cradle face
    p = o.location.copy(); o.location = (p.x, p.y * math.cos(math.radians(ang)) - p.z * math.sin(math.radians(ang)), 0.97 + 0.0425 + 0.016 + p.y * math.sin(math.radians(ang)) + p.z * math.cos(math.radians(ang)))
    o.rotation_euler.x += math.radians(ang)
K.box('plaque_base', (0.34, 0.02, 0.17), loc=(0, -0.262, 0.78), rot=(-12, 0, 0), mat=steel, bevel=0.003)
K.decal('plaque', K.mat_image('museum_plaque', os.path.join(TEX, 'museum_plaque.png'), rough=0.4), (0.32, 0.16), loc=(0, -0.2735, 0.78), rot=(78, 0, 0))

# background exhibits (dim): vacuum tubes under a bell jar, punch-card stack, relay panel fragment on the back wall
K.box('plinth_b', (0.5, 0.5, 1.0), loc=(-2.2, 1.6, 0.5), mat=plinth, bevel=0.006)
for k in range(3):
    K.lathe(f'tube_{k}', [(0, 0), (0.025, 0), (0.028, 0.04), (0.03, 0.14), (0.02, 0.17), (0, 0.175)], loc=(-2.32 + k * 0.12, 1.6, 1.0), mat=tube_glass, steps=20, collide=False)
    K.cylinder(f'tube_base_{k}', 0.03, 0.03, loc=(-2.32 + k * 0.12, 1.6, 1.015), mat=K.mat_pbr('tube_bakelite', color=(0.05, 0.04, 0.03), rough=0.4), verts=16, collide=False)
K.box('plinth_c', (0.5, 0.5, 0.9), loc=(2.3, 1.4, 0.45), mat=plinth, bevel=0.006)
for k in range(12):
    K.box(f'card_{k}', (0.187, 0.083, 0.0018), loc=(2.3, 1.4, 0.901 + k * 0.0019), rot=(0, 0, (k * 13) % 9 - 4), mat=K.mat_pbr('card_buff', color=(0.78, 0.70, 0.52), rough=0.85), bevel=0, collide=False)
K.box('fragment_frame', (1.0, 0.08, 1.2), loc=(-2.0, 2.96, 1.5), mat=K.mat_pbr('enamel_frag', color=(0.22, 0.24, 0.23), rough=0.45), bevel=0.01)
for r in range(4):
    for c in range(5):
        K.box(f'frag_relay_{r}_{c}', (0.07, 0.05, 0.1), loc=(-2.32 + c * 0.16, 2.895, 1.12 + r * 0.25), mat=K.mat_pbr('frag_bakelite', color=(0.05, 0.035, 0.025), rough=0.35), bevel=0.004, collide=False)
        K.cylinder(f'frag_coil_{r}_{c}', 0.019, 0.07, loc=(-2.32 + c * 0.16, 2.84, 1.13 + r * 0.25), rot=(90, 0, 0), mat=K.mat_pbr('frag_copper', color=(0.7, 0.35, 0.16), rough=0.3, metal=1.0), verts=12, bevel=0, collide=False)
K.box('bench', (1.6, 0.45, 0.06), loc=(1.1, -2.6, 0.45), mat=oak, bevel=0.01)
for sx in (-1, 1):
    K.box(f'bench_leg_{sx}', (0.06, 0.4, 0.42), loc=(1.1 + sx * 0.7, -2.6, 0.21), mat=steel, bevel=0.004)
# ceiling track + spot fixtures
K.box('track', (0.05, 6.0, 0.04), loc=(0, -0.6, 3.48), mat=track_m, collide=False, bevel=0.003)
for k, (x, y) in enumerate(((0, -0.9), (-2.2, 0.6), (2.3, 0.4), (-2.0, 1.9))):
    K.cylinder(f'spot_can_{k}', 0.05, 0.16, loc=(x * 0 + 0.0, y, 3.36), rot=(25, 0, 0), mat=track_m, verts=20, collide=False)
    K.cylinder(f'spot_lens_{k}', 0.04, 0.004, loc=(0.0, y + 0.03, 3.285), rot=(25, 0, 0), mat=spot_lens, verts=20, collide=False)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith(('card_', 'frag_', 'tube_')):
        o['no_lightmap'] = True
K.light('hero_spot', 'SPOT', loc=(0.0, -0.9, 3.3), target=(0, 0.02, 1.0), power=260, color=(1.0, 0.86, 0.66), radius=0.04, spot_deg=26, blend=0.35, mode='mask')
K.light('visitor_key', 'SPOT', loc=(-1.6, -2.4, 3.2), target=(0, -0.7, 1.2), power=180, color=(0.85, 0.9, 1.0), radius=0.2, spot_deg=50, blend=0.7, mode='mask')
K.light('case_glow', 'AREA', loc=(0, 0.0, 1.28), rot=(180, 0, 0), power=3, color=(1.0, 0.9, 0.75), size=0.4, mode='baked')
for k, (x, y, t) in enumerate(((-2.2, 1.6, 1.1), (2.3, 1.4, 0.95), (-2.0, 2.4, 1.5))):
    K.light(f'exhibit_spot_{k}', 'SPOT', loc=(x, y - 1.2, 3.3), target=(x, y, t), power=70, color=(1.0, 0.88, 0.7), radius=0.04, spot_deg=30, blend=0.4, mode='baked')
K.light('wall_wash', 'AREA', loc=(0, 2.2, 3.3), rot=(-35, 0, 0), power=60, color=(0.75, 0.82, 1.0), size=3.0, mode='baked')
K.probe('gallery', loc=(0, -0.8, 1.4), box_min=(-3.5, -4.1, 0), box_max=(3.5, 3.0, 3.5))
K.probe('vitrine', loc=(0, 0, 1.14), box_min=(-0.28, -0.23, 0.97), box_max=(0.28, 0.23, 1.31))
K.save(__file__)
