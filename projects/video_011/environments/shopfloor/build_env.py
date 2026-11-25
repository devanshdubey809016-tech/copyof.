"""video_011 / shopfloor: interior of the same corner store. Room x -6..6, y 0..10 (glass front at y=0, street beyond), ceiling 3.2 m.
Three shelf rows, fridge wall (back), counter + register with sales screen (DYNAMIC decals: sales_down / sales_up), wall clock with DYNAMIC hands,
back-office door, ceiling light panels, window view: sidewalk, curb, lamp glow, far block (no lightmap)."""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender'))
import envkit as K
import bpy
TEX = os.path.join(HERE, '../_shared/tex')
K.new_scene(world_color=(0.012, 0.016, 0.045), world_strength=1.0)
P = K.mat_pbr
floor = P('sh_floor', color=(0.62, 0.62, 0.58), rough=0.35); wall = P('sh_wall', color=(0.80, 0.80, 0.76), rough=0.9); ceil = P('sh_ceil', color=(0.85, 0.85, 0.84), rough=0.9)
stripe = P('sh_stripe', color=(0.05, 0.38, 0.26), rough=0.8); shelf = P('sh_shelf', color=(0.72, 0.74, 0.76), rough=0.45, metal=0.25)
wood = P('sh_counter', color=(0.45, 0.30, 0.18), rough=0.55); top = P('sh_top', color=(0.15, 0.15, 0.16), rough=0.3)
frame = P('sh_frame', color=(0.07, 0.07, 0.08), rough=0.4, metal=0.5); glass = K.mat_glass('sh_glass', color=(0.85, 0.95, 1.0), rough=0.05, style='thin')
dark = P('sh_dark', color=(0.03, 0.03, 0.035), rough=0.6); conc = P('sh_conc', color=(0.40, 0.40, 0.40), rough=0.9)
panelE = K.mat_emit('sh_panel', color=(0.92, 0.97, 1.0), strength=7.0); fridgeE = K.mat_emit('sh_fridge', color=(0.75, 0.92, 1.0), strength=4.0)
lampE = K.mat_emit('sh_lamp', color=(1.0, 0.74, 0.40), strength=8.0); winE = K.mat_emit('sh_win', color=(1.0, 0.86, 0.55), strength=3.0)
def NL(o): o['no_lightmap'] = True; return o
PRODC = [(0.86, 0.25, 0.2), (0.95, 0.75, 0.2), (0.25, 0.55, 0.85), (0.3, 0.7, 0.45), (0.8, 0.35, 0.65), (0.9, 0.9, 0.88), (0.95, 0.5, 0.15)]
# room shell
K.box('floor', (12, 10, 0.2), loc=(0, 5, -0.1), mat=floor, bevel=0)
K.box('ceiling', (12, 10, 0.2), loc=(0, 5, 3.3), mat=ceil, bevel=0)
K.box('wall_back', (12, 0.2, 3.2), loc=(0, 10.1, 1.6), mat=wall, bevel=0); K.box('wall_l', (0.2, 10, 3.2), loc=(-6.1, 5, 1.6), mat=wall, bevel=0); K.box('wall_r', (0.2, 10, 3.2), loc=(6.1, 5, 1.6), mat=wall, bevel=0)
K.box('stripe_l', (0.03, 10, 0.18), loc=(-6.0, 5, 1.2), mat=stripe, bevel=0, collide=False); K.box('stripe_r', (0.03, 10, 0.18), loc=(6.0, 5, 1.2), mat=stripe, bevel=0, collide=False)
# glass front y=0 (window wall): bulkhead, glass, mullions, sliding door frame at x -1..1
K.box('front_bulk', (12, 0.2, 0.9), loc=(0, -0.1, 0.45), mat=wall, bevel=0); K.box('front_head', (12, 0.2, 0.5), loc=(0, -0.1, 2.95), mat=wall, bevel=0)
K.box('front_glass', (11.96, 0.04, 2.1), loc=(0, -0.06, 1.95), mat=glass, bevel=0, collide=False)
for k in range(5): K.box(f'fmull{k}', (0.08, 0.1, 2.0), loc=(-5.0 + 2.5 * k, -0.06, 1.95), mat=frame, bevel=0, collide=False)
K.box('door_head', (2.2, 0.12, 0.08), loc=(0, -0.06, 2.98), mat=frame, bevel=0, collide=False)
# street seen through the glass
K.box('walk_out', (30, 4.5, 0.3), loc=(0, -2.5, -0.15), mat=conc, bevel=0)
NL(K.box('road_out', (200, 15, 0.3), loc=(0, -14.0, -0.32), mat=P('sh_asph', color=(0.10, 0.10, 0.11), rough=0.9), bevel=0))
for sx, x in ((-1, -9.5), (1, 9.5)):
    K.cylinder(f'pole{sx}', 0.07, 6.2, loc=(x, -4.6, 3.1), mat=dark, verts=10, bevel=0, collide=False)
    K.box(f'head{sx}', (0.7, 0.3, 0.12), loc=(x - sx * 1.2, -4.6, 6.08), mat=lampE, bevel=0.01, collide=False)
for k in range(5):
    NL(K.box(f'far{k}', (16 + 3 * k, 10, 9 + 2 * (k % 3)), loc=(-48 + 26 * k, -34, 4.5), mat=P(f'sh_far{k}', color=(0.10, 0.09, 0.11), rough=0.9), bevel=0, collide=False))
    for w in range(5): NL(K.box(f'farwin{k}{w}', (1.4, 0.05, 1.0), loc=(-52 + 26 * k + 2.8 * w, -28.9, 3.0 + 2.2 * ((w + k) % 3)), mat=winE if (w + k) % 2 else dark, bevel=0, collide=False))
# shelf rows along X at y = 3.2 / 5.6 / 8.0 (two-sided gondolas), aisle gaps; products as coloured strips per level
for r, y in enumerate((3.4, 5.8, 8.2)):
    for si, x0 in enumerate((-4.4, -0.5)):
        K.box(f'gon{r}{si}', (3.4, 0.7, 1.7), loc=(x0 + 0.2, y, 0.85), mat=shelf, bevel=0.01)
        for lv in range(4):
            for fz, dy in ((0, -0.31), (1, 0.31)):
                c = PRODC[(r * 3 + si * 2 + lv + fz) % 7]
                K.box(f'gp{r}{si}{lv}{fz}', (3.3, 0.1, 0.24), loc=(x0 + 0.2, y + dy, 0.3 + 0.36 * lv), mat=P(f'sh_pr{(r * 3 + si * 2 + lv + fz) % 7}', color=c, rough=0.5), bevel=0, collide=False)
K.box('fridge', (11.6, 0.9, 2.3), loc=(0, 9.55, 1.15), mat=frame, bevel=0.01); K.box('fridge_glow', (11.4, 0.05, 2.1), loc=(0, 9.08, 1.15), mat=fridgeE, bevel=0, collide=False)
for k in range(6): K.box(f'fr_div{k}', (0.05, 0.06, 2.06), loc=(-5.0 + 2.0 * k, 9.06, 1.15), mat=frame, bevel=0, collide=False)
# counter (right front): L-shaped, register, screen, shelves behind, clock
K.box('counter', (3.6, 1.0, 1.05), loc=(3.9, 1.9, 0.525), mat=wood, bevel=0.01); K.box('counter_top', (3.7, 1.1, 0.06), loc=(3.9, 1.9, 1.08), mat=top, bevel=0.005)
K.box('counter_wing', (1.0, 2.2, 1.03), loc=(5.4, 3.4, 0.515), mat=wood, bevel=0.01); K.box('counter_wing_top', (1.1, 2.3, 0.06), loc=(5.4, 3.4, 1.077), mat=top, bevel=0.005)
K.box('register', (0.5, 0.45, 0.2), loc=(3.9, 1.7, 1.22), mat=dark, bevel=0.01, collide=False); K.box('reg_stand', (0.12, 0.12, 0.28), loc=(3.9, 1.7, 1.42), mat=dark, bevel=0, collide=False)
for nm, tx in (('sales_down', 'sales_down.png'), ('sales_up', 'sales_up.png')):
    d = K.decal(nm, K.mat_image(f'sh_{nm}', os.path.join(TEX, tx), emissive=2.2), (0.46, 0.29), loc=(3.9, 1.5, 1.62), rot=(90, 0, 0)); K.make_dynamic(d)
K.box('reg_screen_back', (0.5, 0.05, 0.34), loc=(3.9, 1.74, 1.62), mat=dark, bevel=0.01, collide=False)
K.box('backshelf', (3.8, 0.4, 2.0), loc=(3.9, 0.45, 1.3), mat=shelf, bevel=0.01, collide=False)
for lv in range(5): K.box(f'bs_pr{lv}', (3.7, 0.1, 0.22), loc=(3.9, 0.64, 0.45 + 0.38 * lv), mat=P(f'sh_bs{lv}', color=PRODC[lv], rough=0.5), bevel=0, collide=False)
K.box('mat_door', (1.2, 0.8, 0.02), loc=(0, 0.7, 0.01), mat=dark, bevel=0, collide=False)
for sx in (-1, 1): K.box(f'sdoor{sx}', (0.95, 0.04, 2.1), loc=(sx * 0.5, -0.04, 1.1), mat=glass, bevel=0, collide=False)
# clock (wall_r side above counter wing): face + DYNAMIC hands (pivot at centre)
K.cylinder('clock_face', 0.3, 0.04, loc=(5.98, 3.4, 2.4), rot=(0, 90, 0), mat=P('sh_clockface', color=(0.92, 0.92, 0.9), rough=0.4), verts=32, bevel=0, collide=False)
K.cylinder('clock_rim', 0.33, 0.03, loc=(5.99, 3.4, 2.4), rot=(0, 90, 0), mat=dark, verts=32, bevel=0, collide=False)
for nm, L, w in (('clock_min', 0.24, 0.018), ('clock_hour', 0.16, 0.025)):
    h = K.box(nm, (0.012, w, L), loc=(5.95, 3.4, 2.4 + L / 2), mat=dark, bevel=0, collide=False)
    h.data.transform(__import__('mathutils').Matrix.Translation((0, 0, -L / 2))); h.location = (5.95, 3.4, 2.4); K.make_dynamic(h)
# back-office door (left wall) + exit sign + ceiling panels
K.box('office_door', (0.06, 1.0, 2.1), loc=(-5.96, 6.4, 1.05), mat=P('sh_odoor', color=(0.55, 0.52, 0.45), rough=0.6), bevel=0.005, collide=False)
K.box('exit_sign', (0.4, 0.05, 0.16), loc=(-5.96 + 0.2, 6.4, 2.35), mat=K.mat_emit('sh_exit', color=(0.2, 1.0, 0.4), strength=4.0), bevel=0, collide=False)
for r, y in enumerate((2.6, 5.0, 7.4)):
    for c, x in enumerate((-3.0, 3.0)): K.box(f'cpanel{r}{c}', (1.2, 2.2, 0.05), loc=(x, y, 3.17), mat=panelE, bevel=0, collide=False)
# lights: 3 masked (ceiling key, till lamp, street lamp through glass) + baked fills
K.light('ceil_key', 'SPOT', loc=(0, 5.0, 3.1), target=(0, 5.0, 0.0), power=700, color=(0.92, 0.97, 1.0), radius=0.4, spot_deg=140, blend=0.7, mode='mask')
K.light('till_lamp', 'SPOT', loc=(3.9, 1.2, 2.6), target=(3.9, 1.9, 0.9), power=350, color=(1.0, 0.82, 0.55), radius=0.15, spot_deg=90, blend=0.5, mode='mask')
K.light('street_lamp', 'SPOT', loc=(-7.5, -3.5, 6.0), target=(-2.0, -2.5, 0.0), power=1800, color=(1.0, 0.72, 0.42), radius=0.2, spot_deg=95, blend=0.5, mode='mask')
for k, y in enumerate((2.6, 5.0, 7.4)): K.light(f'ceil_fill{k}', 'AREA', loc=(0, y, 3.1), rot=(180, 0, 0), power=520, color=(0.92, 0.97, 1.0), size=5.5, mode='baked')
K.light('fridge_fill', 'AREA', loc=(0, 9.0, 1.2), rot=(90, 0, 0), power=160, color=(0.75, 0.92, 1.0), size=6.0, mode='baked')
K.light('out_fill', 'AREA', loc=(0, -6.0, 9.0), rot=(180, 0, 0), power=200, color=(0.35, 0.45, 0.85), size=24.0, mode='baked')
K.probe('shop', (0, 5.0, 1.5), (-6, -0.5, -0.1), (6, 10, 3.3))
json.dump([-6.2, 6.2, -6, 10.2, -0.3, 6.5], open(os.path.join(HERE, 'vv_box.json'), 'w'))
K.save(__file__)
