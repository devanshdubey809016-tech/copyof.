"""video_011 / storefront: corner convenience store at night, seen from the street. Sidewalk + curb (lightmapped), road + far block (no lightmap),
glazed shop front with doors, awning + lit sign, speaker pair over the door (DYNAMIC spk_l / spk_r, hidden until installed), step ladder (DYNAMIC),
graffiti wall + graffiti decal (DYNAMIC, grows as it is sprayed), bench, bike rack, bin, parked car, police car with flashing bar (DYNAMIC),
sound-wave rings (DYNAMIC), two street lamps. Interior visible through the glass is a simple lit stage (the real interior is env `shopfloor`)."""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender'))
import envkit as K
import bpy
from mathutils import Vector, Euler

TEX = os.path.join(HERE, '../_shared/tex')
K.new_scene(world_color=(0.012, 0.016, 0.045), world_strength=1.0)
P = K.mat_pbr
brick = P('sf_brick', color=(0.42, 0.20, 0.15), rough=0.9); brick2 = P('sf_brick2', color=(0.30, 0.25, 0.22), rough=0.9)
conc = P('sf_conc', color=(0.40, 0.40, 0.40), rough=0.9); curb = P('sf_curb', color=(0.52, 0.52, 0.50), rough=0.85)
asph = P('sf_asph', color=(0.10, 0.10, 0.11), rough=0.9); white = P('sf_white', color=(0.82, 0.82, 0.78), rough=0.7)
frame = P('sf_frame', color=(0.07, 0.07, 0.08), rough=0.4, metal=0.5); glass = K.mat_glass('sf_glass', color=(0.85, 0.95, 1.0), rough=0.05, style='thin')
awn = P('sf_awning', color=(0.05, 0.32, 0.22), rough=0.8); metal = P('sf_metal', color=(0.35, 0.36, 0.38), rough=0.4, metal=0.8)
paint_g = P('sf_pole', color=(0.12, 0.2, 0.16), rough=0.5, metal=0.4); dark = P('sf_dark', color=(0.03, 0.03, 0.035), rough=0.6)
wood = P('sf_wood', color=(0.38, 0.24, 0.13), rough=0.7); rubber = P('sf_rubber', color=(0.02, 0.02, 0.02), rough=0.9)
lampE = K.mat_emit('sf_lamp', color=(1.0, 0.74, 0.40), strength=8.0); winE = K.mat_emit('sf_win', color=(1.0, 0.86, 0.55), strength=3.0)
cool = K.mat_emit('sf_cool', color=(0.80, 0.92, 1.0), strength=6.0)
signM = K.mat_image('sf_sign', os.path.join(TEX, 'sign.png'), emissive=2.6); openM = K.mat_image('sf_open', os.path.join(TEX, 'open.png'), emissive=2.0)
grafM = K.mat_image('sf_graf', os.path.join(TEX, 'graffiti.png'), rough=0.8, alpha='mask')
def NL(o): o['no_lightmap'] = True; return o

# ---------------------------------------------------------------- ground: sidewalk y -4.5..0 (top z 0), curb, road (far, no lightmap)
K.box('walk', (46, 4.5, 0.3), loc=(0, -2.25, -0.15), mat=conc, bevel=0)
for k in range(15):   # sidewalk expansion joints
    K.box(f'joint{k}', (0.03, 4.5, 0.004), loc=(-21 + 3 * k, -2.25, 0.002), mat=dark, bevel=0, collide=False)
K.box('curb', (46, 0.22, 0.17), loc=(0, -4.61, -0.065), mat=curb, bevel=0.01)
NL(K.box('road', (200, 15, 0.3), loc=(0, -12.1, -0.31), mat=asph, bevel=0))
for k in range(12): NL(K.box(f'lane{k}', (2.2, 0.14, 0.01), loc=(-24 + 4.5 * k, -12.1, -0.158), mat=white, bevel=0, collide=False))
NL(K.box('walk_far', (200, 4.5, 0.3), loc=(0, -21.6, -0.15), mat=conc, bevel=0))
# ---------------------------------------------------------------- store building x -8..8, y 0..12
K.box('st_floor', (16, 12, 0.2), loc=(0, 6, -0.1), mat=P('sf_infloor', color=(0.75, 0.74, 0.70), rough=0.4), bevel=0)
K.box('st_roof', (16.4, 12.4, 0.3), loc=(0, 6, 4.5), mat=conc, bevel=0)
K.box('st_back', (16, 0.3, 4.4), loc=(0, 12.15, 2.2), mat=brick2, bevel=0)
for sx in (-1, 1): K.box(f'st_side{sx}', (0.3, 12, 4.4), loc=(sx * 8.15, 6, 2.2), mat=brick, bevel=0)
K.box('st_bulk_l', (6.6, 0.3, 0.95), loc=(-4.7, 0.15, 0.475), mat=brick, bevel=0); K.box('st_bulk_r', (6.6, 0.3, 0.95), loc=(4.7, 0.15, 0.475), mat=brick, bevel=0)
K.box('st_fascia', (16, 0.3, 1.25), loc=(0, 0.15, 3.775), mat=brick, bevel=0)
K.box('st_pier_l', (0.5, 0.35, 3.2), loc=(-7.75, 0.17, 1.6), mat=brick, bevel=0); K.box('st_pier_r', (0.5, 0.35, 3.2), loc=(7.75, 0.17, 1.6), mat=brick, bevel=0)
K.box('st_headL', (6.5, 0.12, 0.12), loc=(-4.7, 0.05, 3.15), mat=frame, bevel=0, collide=False); K.box('st_headR', (6.5, 0.12, 0.12), loc=(4.7, 0.05, 3.15), mat=frame, bevel=0, collide=False)
for sx, x0 in ((-1, -7.5), (1, 1.2)):      # glass panes with mullions
    K.box(f'pane{sx}', (6.3, 0.04, 2.2), loc=(x0 + 3.15, 0.06, 2.05), mat=glass, bevel=0, collide=False)
    for k in range(3): K.box(f'mull{sx}{k}', (0.07, 0.09, 2.14), loc=(x0 + 1.05 + 2.1 * k, 0.06, 2.05), mat=frame, bevel=0, collide=False)
for sx in (-1, 1):                              # sliding doors (DYNAMIC) + jambs
    K.box(f'jamb{sx}', (0.1, 0.12, 2.35), loc=(sx * 1.2, 0.06, 1.95), mat=frame, bevel=0, collide=False)
    d = K.box(f'door{sx}', (1.05, 0.05, 2.15), loc=(sx * 0.58, 0.02, 1.2), mat=glass, bevel=0, collide=False); K.make_dynamic(d)
    K.box(f'doorframe{sx}', (1.05, 0.07, 0.07), loc=(sx * 0.58, 0.02, 2.27), mat=frame, bevel=0, collide=False)
K.decal('open_sign', openM, (0.5, 0.25), loc=(-0.85, -0.01, 1.6))
K.decal('sign', signM, (7.4, 1.05), loc=(0, -0.28, 3.85))
K.box('sign_box', (7.8, 0.3, 1.3), loc=(0, -0.12, 3.85), mat=dark, bevel=0.02, collide=False)
K.box('awning', (9.0, 1.6, 0.14), loc=(0, -0.8, 3.12), rot=(-4, 0, 0), mat=awn, bevel=0.01)
K.box('awning_lip', (9.0, 0.06, 0.28), loc=(0, -1.63, 3.0), mat=awn, bevel=0.005, collide=False)
for sx in (-1, 1): K.cylinder(f'awn_post{sx}', 0.035, 3.1, loc=(sx * 4.4, -1.55, 1.55), mat=frame, verts=8, bevel=0, collide=False)
# interior stage seen through the glass: shelves, fridge wall, ceiling panels, till
shelfm = P('sf_shelf', color=(0.7, 0.72, 0.74), rough=0.5, metal=0.2)
for r in range(3):
    y = 3.2 + 3.0 * r
    for sx in (-1, 1):
        K.box(f'ish{r}{sx}', (4.6, 0.7, 1.7), loc=(sx * 3.6, y, 0.85), mat=shelfm, bevel=0.01, collide=False)
        for lv in range(4): K.box(f'iprod{r}{sx}{lv}', (4.5, 0.6, 0.22), loc=(sx * 3.6, y, 0.3 + 0.38 * lv), mat=P(f'sf_prod{(r + lv + (sx > 0)) % 6}', color=[(0.86, 0.25, 0.2), (0.95, 0.75, 0.2), (0.25, 0.55, 0.85), (0.3, 0.7, 0.45), (0.8, 0.35, 0.65), (0.9, 0.9, 0.88)][(r + lv + (sx > 0)) % 6], rough=0.5), bevel=0, collide=False)
K.box('ifridge', (14.5, 0.8, 2.2), loc=(0, 11.5, 1.1), mat=cool, bevel=0, collide=False)
K.box('icounter', (4.0, 1.0, 1.05), loc=(5.2, 1.9, 0.52), mat=wood, bevel=0.01, collide=False)
for k in range(4): K.box(f'ipanel{k}', (3.0, 2.2, 0.06), loc=(-5.5 + 3.7 * k, 4.0 + 3.0 * (k % 2), 4.3), mat=cool, bevel=0, collide=False)
# ---------------------------------------------------------------- neighbours + graffiti wall (left), far block opposite (no lightmap)
K.box('nb_l', (12.2, 12, 5.6), loc=(-14.3, 6, 2.8), mat=brick2, bevel=0); K.box('nb_r', (12.2, 12, 5.0), loc=(14.3, 6, 2.5), mat=brick, bevel=0)
K.box('nb_l_dark', (12.2, 0.1, 2.0), loc=(-14.3, -0.03, 1.0), mat=P('sf_wallbase', color=(0.18, 0.17, 0.17), rough=0.9), bevel=0, collide=False)
g = K.decal('graffiti', grafM, (5.6, 2.8), loc=(-14.2, -0.08, 1.7)); K.make_dynamic(g)
for k in range(5):
    NL(K.box(f'far{k}', (16 + 3 * k, 10, 9 + 2 * (k % 3)), loc=(-48 + 24 * k, -32, 4.5 + (k % 3)), mat=P(f'sf_far{k}', color=(0.10 + 0.01 * k, 0.09, 0.11), rough=0.9), bevel=0, collide=False))
    for w in range(6): NL(K.box(f'farwin{k}{w}', (1.4, 0.05, 1.0), loc=(-52 + 24 * k + 2.6 * w, -26.9, 3.0 + 2.2 * ((w + k) % 3)), mat=winE if (w + k) % 2 else dark, bevel=0, collide=False))
# ---------------------------------------------------------------- street furniture
for sx, x in ((-1, -10.5), (1, 10.5)):
    K.cylinder(f'pole{sx}', 0.07, 6.2, loc=(x, -4.1, 3.1), mat=paint_g, verts=10, bevel=0, collide=False)
    K.box(f'arm{sx}', (1.5, 0.1, 0.1), loc=(x - sx * 0.7, -4.1, 6.15), mat=paint_g, bevel=0, collide=False)
    K.box(f'head{sx}', (0.7, 0.3, 0.12), loc=(x - sx * 1.35, -4.1, 6.08), mat=lampE, bevel=0.01, collide=False)
K.box('bench_seat', (1.8, 0.5, 0.07), loc=(6.0, -0.95, 0.46), mat=wood, bevel=0.01, collide=False); K.box('bench_back', (1.8, 0.07, 0.5), loc=(6.0, -0.35, 0.78), mat=wood, bevel=0.01, collide=False)
for sx in (-1, 1): K.box(f'bench_leg{sx}', (0.06, 0.45, 0.45), loc=(6.0 + sx * 0.8, -0.95, 0.22), mat=metal, bevel=0, collide=False)
for k in range(4):
    K.box(f'rack_a{k}', (0.05, 0.05, 0.85), loc=(-6.4 + 0.42 * k, -1.5, 0.42), mat=metal, bevel=0, collide=False); K.box(f'rack_b{k}', (0.06, 0.4, 0.05), loc=(-6.4 + 0.42 * k, -1.35, 0.84), mat=metal, bevel=0, collide=False)
K.cylinder('bin', 0.3, 0.9, loc=(3.4, -0.6, 0.45), mat=P('sf_bin', color=(0.10, 0.28, 0.18), rough=0.5), verts=20, bevel=0.01, collide=False); K.cylinder('bin_lid', 0.32, 0.06, loc=(3.4, -0.6, 0.93), mat=dark, verts=20, bevel=0, collide=False)
K.box('news_box', (0.5, 0.45, 0.9), loc=(-3.4, -0.5, 0.45), mat=P('sf_news', color=(0.75, 0.15, 0.12), rough=0.4), bevel=0.02, collide=False)
def car(nm, x, y, body, yaw=0, coll=False):
    c = math.cos(math.radians(yaw)); s = math.sin(math.radians(yaw))
    def at(dx, dy, z): return (x + dx * c - dy * s, y + dx * s + dy * c, z)
    NL(K.box(f'{nm}_body', (4.5, 1.85, 0.75), loc=at(0, 0, 0.62), rot=(0, 0, yaw), mat=body, bevel=0.1, collide=coll))
    NL(K.box(f'{nm}_cabin', (2.3, 1.6, 0.62), loc=at(-0.2, 0, 1.28), rot=(0, 0, yaw), mat=body, bevel=0.15, collide=False))
    NL(K.box(f'{nm}_glass', (2.35, 1.62, 0.5), loc=at(-0.2, 0, 1.3), rot=(0, 0, yaw), mat=P(f'{nm}_gl', color=(0.05, 0.07, 0.1), rough=0.1), bevel=0.12, collide=False))
    for ax in (-1.4, 1.4):
        for ay in (-0.92, 0.92): NL(K.cylinder(f'{nm}_w{ax}{ay}', 0.34, 0.24, loc=at(ax, ay, 0.34), rot=(90, 0, yaw), mat=rubber, verts=16, bevel=0.02, collide=False))
    for ay in (-0.7, 0.7): NL(K.box(f'{nm}_hl{ay}', (0.06, 0.3, 0.14), loc=at(2.26, ay, 0.7), rot=(0, 0, yaw), mat=cool, bevel=0, collide=False))
    return at
car('car1', -6.0, -7.6, P('sf_car1', color=(0.18, 0.28, 0.55), rough=0.3, metal=0.4))
at = car('pol', 8.5, -8.0, P('sf_pol', color=(0.9, 0.9, 0.92), rough=0.3, metal=0.3), yaw=180)
NL(K.box('pol_stripe', (4.52, 1.87, 0.18), loc=at(0, 0, 0.62), rot=(0, 0, 180), mat=P('sf_polstripe', color=(0.05, 0.08, 0.2), rough=0.4), bevel=0.05, collide=False))
for nm, col, dx in (('pol_red', (1.0, 0.1, 0.08), -0.3), ('pol_blue', (0.1, 0.25, 1.0), 0.3)):     # light bar halves (DYNAMIC: scale-keyed flashes)
    o = K.box(nm, (0.18, 0.5, 0.14), loc=at(-0.2, dx, 1.7), rot=(0, 0, 180), mat=K.mat_emit(f'sf_{nm}', color=col, strength=14.0), bevel=0, collide=False); K.make_dynamic(o)
# ---------------------------------------------------------------- speakers over the door (DYNAMIC), ladder (DYNAMIC), sound rings (DYNAMIC)
spm = P('sf_spk', color=(0.10, 0.10, 0.11), rough=0.5, metal=0.2); conem = P('sf_cone', color=(0.75, 0.75, 0.72), rough=0.35, metal=0.3)
for nm, x in (('spk_l', -1.5), ('spk_r', 1.5)):
    parts = [K.box(f'{nm}_body', (0.42, 0.34, 0.62), loc=(x, -1.38, 2.78), mat=spm, bevel=0.03, collide=False),
             K.cylinder(f'{nm}_cone', 0.17, 0.05, loc=(x, -1.58, 2.78), rot=(90, 0, 0), mat=conem, verts=24, bevel=0, collide=False, r2=0.17),
             K.cylinder(f'{nm}_tweet', 0.07, 0.05, loc=(x, -1.575, 2.98), rot=(90, 0, 0), mat=conem, verts=16, bevel=0, collide=False),
             K.box(f'{nm}_brk', (0.1, 0.4, 0.08), loc=(x, -1.2, 3.08), mat=metal, bevel=0, collide=False)]
    j = K.join(parts, nm); K.make_dynamic(j)
lp = []
lp += [K.box('lad_rail_l', (0.06, 0.08, 2.3), loc=(-0.28, -0.1, 0), rot=(12, 0, 0), mat=metal, bevel=0, collide=False), K.box('lad_rail_r', (0.06, 0.08, 2.3), loc=(0.28, -0.1, 0), rot=(12, 0, 0), mat=metal, bevel=0, collide=False)]
lp += [K.box(f'lad_step{k}', (0.56, 0.22, 0.04), loc=(0, -0.05 - 0.045 * k, -0.9 + 0.38 * k), mat=metal, bevel=0, collide=False) for k in range(6)]
lp += [K.box('lad_back_l', (0.05, 0.06, 2.3), loc=(-0.28, 0.65, 0), rot=(-12, 0, 0), mat=metal, bevel=0, collide=False), K.box('lad_back_r', (0.05, 0.06, 2.3), loc=(0.28, 0.65, 0), rot=(-12, 0, 0), mat=metal, bevel=0, collide=False)]
lad = K.join(lp, 'ladder'); lad.location = (0.0, -1.6, 1.18); K.make_dynamic(lad)
ringM = K.mat_emit('sf_ring', color=(0.55, 0.8, 1.0), strength=5.0)
for k in range(4):
    r = K.lathe(f'wave{k}', [(0.30, 0.0), (0.33, 0.01), (0.36, 0.0), (0.33, -0.01)], loc=(0, -2.5 - 0.3 * k, 2.8), rot=(90, 0, 0), mat=ringM, steps=40, collide=False, close_bottom=False)
    K.make_dynamic(r)
sp = K.cylinder('spraycan', 0.035, 0.16, loc=(-30, -30, 1.0), mat=P('sf_can', color=(0.9, 0.2, 0.3), rough=0.3, metal=0.5), verts=12, bevel=0, collide=False); K.make_dynamic(sp)
# ---------------------------------------------------------------- lights (3 shadow-masked) + baked fills + probe
K.light('lamp_l', 'SPOT', loc=(-11.8, -4.1, 6.0), target=(-8.0, -2.0, 0.0), power=1800, color=(1.0, 0.72, 0.42), radius=0.2, spot_deg=95, blend=0.5, mode='mask')
K.light('lamp_r', 'SPOT', loc=(11.8, -4.1, 6.0), target=(8.0, -2.0, 0.0), power=1800, color=(1.0, 0.72, 0.42), radius=0.2, spot_deg=95, blend=0.5, mode='mask')
K.light('door_spill', 'SPOT', loc=(0, -1.0, 3.0), target=(0, -3.0, 0.0), power=900, color=(1.0, 0.9, 0.7), radius=0.3, spot_deg=110, blend=0.6, mode='mask')
K.light('win_spill', 'AREA', loc=(0, -0.25, 1.9), rot=(-90, 0, 0), power=700, color=(0.9, 0.95, 1.0), size=9.0, mode='baked')
K.light('shop_fill', 'AREA', loc=(0, 6.0, 4.2), rot=(180, 0, 0), power=900, color=(0.88, 0.94, 1.0), size=9.0, mode='baked')
K.light('sky_fill', 'AREA', loc=(0, -8.0, 14.0), rot=(180, 0, 0), power=300, color=(0.35, 0.45, 0.85), size=30.0, mode='baked')
K.probe('street', (0, -3.0, 1.6), (-22, -20, -0.3), (22, 13, 8))
json.dump([-22, 22, -20, 13, -0.3, 8], open(os.path.join(HERE, 'vv_box.json'), 'w'))
K.save(__file__)
