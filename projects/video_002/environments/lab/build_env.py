"""video_002 / lab: Harvard Computation Laboratory, September 1947, ~3:45 pm. A long room with the Mark II relay panels
(A..K) along the back wall, an operators' desk with the logbook, a control console with a paper-tape reader, chalkboard,
tall west windows with low afternoon sun. Blender Z-up metres: room x -6..6, y -4.5..4.5, ceiling 4.0.
Panel F (index 5) centre x = -0.45. Desk top z = 0.76 at (-2.6, -1.4); logbook open on it."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender'))
sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import bmesh, bpy
from assets import moth, tweezers
TEX = os.path.join(HERE, '../_shared/tex')

K.new_scene(world_color=(0.62, 0.70, 0.82), world_strength=0.8)
oak = K.mat_pbr('oak_floor', lib='wood_oak_strip_01', tile=1.2)
plaster = K.mat_pbr('plaster', lib='plaster_painted_01', tile=1.5)
enamel = K.mat_pbr('enamel', lib='paint_enamel_grey_01', tile=0.8)
slate = K.mat_pbr('slate', lib='slate_chalkboard_01', tile=1.5)
walnut = K.mat_pbr('desk_wood', lib='wood_walnut_01', tile=1.0)
green_paint = K.mat_pbr('wainscot_paint', color=(0.20, 0.29, 0.22), rough=0.45)
cream_trim = K.mat_pbr('trim_paint', color=(0.78, 0.74, 0.64), rough=0.5)
ceiling = K.mat_pbr('ceiling_paint', color=(0.80, 0.78, 0.72), rough=0.9)
rack_back = K.mat_pbr('rack_back', color=(0.10, 0.11, 0.11), rough=0.7)
bakelite = K.mat_pbr('bakelite', color=(0.05, 0.035, 0.025), rough=0.35)
copper = K.mat_pbr('coil_copper', color=(0.72, 0.36, 0.17), rough=0.3, metal=1.0)
steel = K.mat_pbr('relay_steel', color=(0.62, 0.63, 0.64), rough=0.3, metal=1.0)
silver = K.mat_pbr('contact_silver', color=(0.85, 0.85, 0.86), rough=0.2, metal=1.0)
cloth = K.mat_pbr('wire_cloth', color=(0.07, 0.065, 0.06), rough=0.8)
wire_red = K.mat_pbr('wire_red', color=(0.42, 0.08, 0.06), rough=0.7)
wire_yel = K.mat_pbr('wire_yellow', color=(0.55, 0.45, 0.15), rough=0.7)
brass = K.mat_pbr('brass', color=(0.78, 0.58, 0.28), rough=0.3, metal=1.0)
black = K.mat_pbr('black_paint', color=(0.03, 0.03, 0.03), rough=0.5)
iron = K.mat_pbr('cast_iron', color=(0.30, 0.30, 0.29), rough=0.6)
pane = K.mat_glass('window_glass', rough=0.01, style='thin')
bulb = K.mat_emit('pendant_bulb', color=(1.0, 0.82, 0.55), strength=12.0)
lamp_amber = K.mat_emit('lamp_amber', color=(1.0, 0.62, 0.22), strength=6.0)
lamp_green = K.mat_emit('lamp_green', color=(0.45, 1.0, 0.45), strength=5.0)
lamp_red = K.mat_emit('lamp_red', color=(1.0, 0.12, 0.06), strength=9.0)
sky_out = K.mat_emit('sky_outside', color=(0.70, 0.80, 0.95), strength=1.6)
brick = K.mat_pbr('brick_far', color=(0.42, 0.22, 0.15), rough=0.9)
page_l = K.mat_image('log_left', os.path.join(TEX, 'log_left.png'), rough=0.8)
page_r = K.mat_image('log_right', os.path.join(TEX, 'log_right.png'), rough=0.8)
cover = K.mat_image('log_cover', os.path.join(TEX, 'log_cover.png'), rough=0.7, tile=0.3)
paper_white = K.mat_pbr('paper_white', color=(0.86, 0.84, 0.78), rough=0.85)

# ---------------------------------------------------------------- shell
K.box('floor', (12.0, 9.0, 0.1), loc=(0, 0, -0.05), mat=oak, collide=False, bevel=0)
K.box('ceiling', (12.0, 9.0, 0.1), loc=(0, 0, 4.05), mat=ceiling, collide=False, bevel=0)
for i, x in enumerate((-4.0, -1.33, 1.33, 4.0)):        # ceiling beams
    K.box(f'beam_{i}', (0.28, 9.0, 0.32), loc=(x, 0, 3.84), mat=ceiling, collide=False, bevel=0.01)
# west (right, +x) wall with three tall windows
ww = K.box('wall_west', (0.25, 9.0, 4.0), loc=(6.125, 0, 2.0), mat=plaster, collide=False, bevel=0)
WIN_Y = (-2.8, 0.0, 2.8)
for j, y in enumerate(WIN_Y):
    K.cut(ww, K.box(f'cut_win_{j}', (0.8, 1.5, 2.4), loc=(6.125, y, 2.2), bevel=0))
    K.box(f'win_glass_{j}', (0.01, 1.5, 2.4), loc=(6.2, y, 2.2), mat=pane, collide=False, bevel=0)
    for dy in (-0.5, 0.0, 0.5):
        if dy: K.box(f'win_mullion_{j}_{dy}', (0.05, 0.04, 2.4), loc=(6.2, y + dy, 2.2), mat=cream_trim, collide=False, bevel=0.003)
    for dz in (-0.4, 0.4):
        K.box(f'win_bar_{j}_{dz}', (0.046, 1.5, 0.04), loc=(6.2, y, 2.2 + dz), mat=cream_trim, collide=False, bevel=0.003)
    K.box(f'win_sill_{j}', (0.32, 1.7, 0.05), loc=(5.93, y, 0.97), mat=cream_trim, collide=False, bevel=0.006)
    # cast-iron radiator under each window
    for k in range(12):
        K.cylinder(f'rad_{j}_{k}', 0.035, 0.62, loc=(5.82, y - 0.55 + k * 0.1, 0.42), mat=iron, verts=10, bevel=0, collide=False)
    K.box(f'rad_base_{j}', (0.1, 1.2, 0.04), loc=(5.82, y, 0.12), mat=iron, collide=False, bevel=0.005)
for sx, name in ((-1, 'east'),):
    K.box(f'wall_{name}', (0.25, 9.0, 4.0), loc=(-6.125, 0, 2.0), mat=plaster, collide=False, bevel=0)
K.box('wall_north', (12.5, 0.25, 4.0), loc=(0, 4.625, 2.0), mat=plaster, collide=False, bevel=0)
K.box('wall_south', (12.5, 0.25, 4.0), loc=(0, -4.625, 2.0), mat=plaster, collide=False, bevel=0)
# green wainscot (1.2 m) with cream chair rail on east and south walls
K.box('wainscot_east', (0.02, 9.0, 1.2), loc=(-5.99, 0, 0.6), mat=green_paint, collide=False, bevel=0)
K.box('rail_east', (0.04, 9.0, 0.06), loc=(-5.98, 0, 1.2), mat=cream_trim, collide=False, bevel=0.006)
K.box('wainscot_south', (11.96, 0.02, 1.2), loc=(0, -4.49, 0.6), mat=green_paint, collide=False, bevel=0)
K.box('rail_south', (11.96, 0.04, 0.06), loc=(0, -4.48, 1.2), mat=cream_trim, collide=False, bevel=0.006)
# outside: sky card + brick building opposite
K.box('sky_card', (0.1, 40, 20), loc=(30, 0, 6), mat=sky_out, collide=False, bevel=0)['no_lightmap'] = True
K.box('bldg_opposite', (6, 26, 14), loc=(18, 2, 5), mat=brick, collide=False, bevel=0)['no_lightmap'] = True
K.box('street', (30, 40, 0.2), loc=(18, 0, -2.0), mat=K.mat_pbr('street', color=(0.35, 0.34, 0.32), rough=0.9), collide=False, bevel=0)['no_lightmap'] = True


# ---------------------------------------------------------------- Mark II relay panels A..K along the north wall
def relay_rack(i, x0):
    """One 0.9 m panel: enamel frame, dark back plate, 7 rows x 9 relays (bakelite base, copper coil, steel armature,
    silver contact springs), side cable bundles, header label. Relays of a panel are joined into one mesh."""
    W, H, D, y0 = 0.9, 2.3, 0.62, 3.95
    letter = 'ABCDEFGHIJK'[i]
    parts = []
    # frame: two posts, top header, bottom plinth (no shared faces: posts end under the header)
    for sx in (-1, 1):
        K.box(f'rack_{letter}_post_{sx}', (0.06, D, 2.03), loc=(x0 + sx * (W / 2 - 0.03), y0 - D / 2, 0.12 + 2.03 / 2), mat=enamel, bevel=0.006)   # ends under the header
    K.box(f'rack_{letter}_header', (W, D, 0.18), loc=(x0, y0 - D / 2, H + 0.02 - 0.09 + 0.01), mat=enamel, bevel=0.008)
    K.box(f'rack_{letter}_plinth', (W, D - 0.04, 0.12), loc=(x0, y0 - D / 2 + 0.02, 0.06), mat=black, bevel=0.004)
    K.box(f'rack_{letter}_back', (W - 0.12, 0.02, H - 0.2), loc=(x0, y0 - 0.05, 0.12 + (H - 0.2) / 2), mat=rack_back, bevel=0, collide=False)
    K.decal(f'rack_{letter}_label', K.mat_image(f'label_{letter}', os.path.join(TEX, f'tag_{letter}.png'), rough=0.4), (0.12, 0.072), loc=(x0, y0 - D - 0.0012, 2.24), rot=(90, 0, 0))
    rows, cols = 7, 9; yf = y0 - 0.07
    for r in range(rows):
        z = 0.32 + r * 0.27
        parts.append(K.box(f'rail_{letter}_{r}', (W - 0.14, 0.03, 0.025), loc=(x0, yf - 0.015, z - 0.085), mat=steel, bevel=0, collide=False))
        for c in range(cols):
            x = x0 - (W - 0.2) / 2 + c * (W - 0.2) / (cols - 1)
            parts.append(K.box(f'rb_{letter}_{r}_{c}', (0.07, 0.05, 0.10), loc=(x, yf - 0.055, z), mat=bakelite, bevel=0.004, collide=False))
            parts.append(K.cylinder(f'rc_{letter}_{r}_{c}', 0.019, 0.075, loc=(x, yf - 0.105, z + 0.01), rot=(90, 0, 0), mat=copper, verts=10, bevel=0, collide=False))
            parts.append(K.box(f'ra_{letter}_{r}_{c}', (0.05, 0.004, 0.05), loc=(x, yf - 0.147, z + 0.035), mat=steel, bevel=0, collide=False))
            for k in range(3):
                parts.append(K.box(f'rs_{letter}_{r}_{c}_{k}', (0.004, 0.06, 0.003), loc=(x - 0.015 + k * 0.015, yf - 0.12, z + 0.065 + k * 0.004), mat=silver, bevel=0, collide=False))
    K.join(parts, f'relays_{letter}')
    for sx in (-1, 1):   # cable bundles down each side
        for k, m in enumerate((cloth, cloth, wire_red, cloth, wire_yel)):
            K.cylinder(f'bundle_{letter}_{sx}_{k}', 0.008, H - 0.4, loc=(x0 + sx * (W / 2 - 0.085 - k * 0.012), yf - 0.03, 0.2 + (H - 0.4) / 2), mat=m, verts=8, bevel=0, collide=False)


X0 = -5.4 + 0.45
PANEL_X = {('ABCDEFGHIJK')[i]: X0 + i * 0.9 for i in range(11)}
for i in range(11):
    relay_rack(i, X0 + i * 0.9)
K.box('rack_cornice', (9.9 + 0.04, 0.66, 0.06), loc=(X0 + 4.5, 3.95 - 0.33, 2.36), mat=enamel, bevel=0.006, collide=False)
K.box('mark2_plate_back', (0.9, 0.02, 0.24), loc=(PANEL_X['F'], 3.30, 2.51), mat=brass, bevel=0.004, collide=False)
K.decal('mark2_plate', K.mat_image('plate_mark2', os.path.join(TEX, 'plate_mark2.png'), rough=0.35, metal=0.6), (0.86, 0.215), loc=(PANEL_X['F'], 3.2888, 2.51), rot=(90, 0, 0))

# ---------------------------------------------------------------- control console + paper-tape reader (front of panels E..G)
cx, cy = 1.6, 1.2
K.box('console_body', (1.6, 0.7, 0.75), loc=(cx, cy, 0.375), mat=enamel, bevel=0.01)
bm = bmesh.new()      # sloped switch face
v = [bm.verts.new(p) for p in ((-0.8, -0.35, 0), (0.8, -0.35, 0), (0.8, 0.35, 0.28), (-0.8, 0.35, 0.28), (-0.8, 0.35, 0), (0.8, 0.35, 0))]
bm.faces.new((v[0], v[1], v[2], v[3])); bm.faces.new((v[3], v[2], v[5], v[4])); bm.faces.new((v[0], v[3], v[4])); bm.faces.new((v[1], v[5], v[2])); bm.faces.new((v[0], v[4], v[5], v[1]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
K.from_bmesh('console_slope', bm, enamel, loc=(cx, cy, 0.75), bevel=0.006)
ang = math.degrees(math.atan2(0.28, 0.7))
def on_slope(u, w, h=0.0):   # u along x, w 0..1 up the slope -> world point slightly above the face
    return (cx + u, cy - 0.35 + 0.7 * w - math.sin(math.radians(ang)) * h, 0.75 + 0.28 * w + math.cos(math.radians(ang)) * h)
for r in range(3):
    for c in range(14):
        u = -0.65 + c * 0.1; w = 0.2 + r * 0.25
        K.cylinder(f'sw_base_{r}_{c}', 0.012, 0.01, loc=on_slope(u, w, 0.005), rot=(-ang, 0, 0), mat=steel, verts=12, bevel=0, collide=False)
        K.cylinder(f'sw_lever_{r}_{c}', 0.004, 0.035, loc=on_slope(u, w, 0.025), rot=(-ang + (25 if (r * 7 + c) % 3 else -25), 0, 0), mat=silver, verts=6, bevel=0, collide=False)
for c in range(12):     # indicator lamps along the top edge (amber / green); state lamps are keyed in shots (DYNAMIC glow caps)
    u = -0.6 + c * 0.11
    K.cylinder(f'lamp_bezel_{c}', 0.016, 0.012, loc=on_slope(u, 0.93, 0.004), rot=(-ang, 0, 0), mat=brass, verts=16, bevel=0, collide=False)
    K.cylinder(f'lamp_lens_{c}', 0.011, 0.006, loc=on_slope(u, 0.93, 0.012), rot=(-ang, 0, 0), mat=lamp_green if c % 4 else lamp_amber, verts=16, bevel=0, collide=False)
ALARM = on_slope(0.68, 0.93, 0.014)
K.cylinder('alarm_bezel', 0.026, 0.014, loc=on_slope(0.68, 0.93, 0.005), rot=(-ang, 0, 0), mat=brass, verts=20, bevel=0, collide=False)
K.cylinder('alarm_lens_off', 0.019, 0.006, loc=on_slope(0.68, 0.93, 0.013), rot=(-ang, 0, 0), mat=K.mat_pbr('red_glass_off', color=(0.25, 0.03, 0.02), rough=0.2), verts=20, bevel=0, collide=False)
K.make_dynamic(K.cylinder('alarm_glow', 0.0195, 0.006, loc=on_slope(0.68, 0.93, 0.016), rot=(-ang, 0, 0), mat=lamp_red, verts=20, bevel=0, collide=False))
# paper-tape reader on the console's left end + the tape loop (the tape strip is DYNAMIC: it slides while running)
RX = cx - 1.15
K.box('reader_stand', (0.46, 0.42, 0.9), loc=(RX, cy + 0.1, 0.45), mat=enamel, bevel=0.008)
K.box('reader_body', (0.36, 0.26, 0.2), loc=(RX, cy + 0.14, 1.0), mat=enamel, bevel=0.01)
for k in range(2):
    K.cylinder(f'reader_reel_{k}', 0.07, 0.03, loc=(RX - 0.12 + k * 0.24, cy + 0.14, 1.17), rot=(90, 0, 0), mat=steel, verts=24, bevel=0.002)
tape_m = K.mat_image('paper_tape', os.path.join(TEX, 'paper_tape.png'), rough=0.85, tile=0.4)
K.make_dynamic(K.box('tape_strip', (0.8, 0.025, 0.002), loc=(RX, cy - 0.01, 1.102), mat=tape_m, bevel=0, collide=False))

# ---------------------------------------------------------------- operators' desk with the logbook (front-left)
DX, DY, DZ = -2.6, -1.4, 0.76
K.box('desk_top', (1.5, 0.8, 0.04), loc=(DX, DY, DZ - 0.02), mat=walnut, bevel=0.006)
for sx in (-1, 1):
    K.box(f'desk_pedestal_{sx}', (0.42, 0.72, 0.70), loc=(DX + sx * 0.52, DY, 0.37), mat=walnut, bevel=0.006)
    for k in range(3):
        K.box(f'desk_drawer_{sx}_{k}', (0.38, 0.01, 0.2), loc=(DX + sx * 0.52, DY - 0.365, 0.15 + k * 0.22), mat=walnut, bevel=0.004, collide=False)
        K.cylinder(f'desk_pull_{sx}_{k}', 0.008, 0.06, loc=(DX + sx * 0.52, DY - 0.378, 0.2 + k * 0.22), rot=(0, 90, 0), mat=brass, verts=8, bevel=0, collide=False)
K.box('desk_modesty', (0.62, 0.02, 0.5), loc=(DX, DY + 0.33, 0.47), mat=walnut, bevel=0.003, collide=False)
# logbook: open, slightly fanned pages on a cloth cover
LB = (DX + 0.05, DY - 0.05, DZ)
K.box('log_cover', (0.44, 0.30, 0.008), loc=(LB[0], LB[1], DZ + 0.004), mat=cover, bevel=0.002)
K.box('log_block_l', (0.205, 0.284, 0.012), loc=(LB[0] - 0.108, LB[1], DZ + 0.014), mat=paper_white, bevel=0.002, collide=False)
K.box('log_block_r', (0.205, 0.284, 0.012), loc=(LB[0] + 0.108, LB[1], DZ + 0.014), mat=paper_white, bevel=0.002, collide=False)
# the writer sits on the +Y side facing -Y: pages are upright for them (image top toward -Y), right-hand page at -X
K.decal('log_page_l', page_l, (0.2, 0.286), loc=(LB[0] + 0.108, LB[1], DZ + 0.0208), rot=(0, 0, 180))
K.decal('log_page_r', page_r, (0.2, 0.286), loc=(LB[0] - 0.108, LB[1], DZ + 0.0208), rot=(0, 0, 180))
# story items on the right-hand page (DYNAMIC, keyed in shots): taped moth, tape, the note written word by word.
# Page centre PC; texture px -> metres 0.2 / 1400; page is rotated 180 deg (image top toward -Y, image +u toward -X).
PC = (LB[0] - 0.108, LB[1]); PZ = DZ + 0.0208; KPX = 0.2 / 1400
def page_xy(u_px, v_px): return (PC[0] - (u_px / 1400 - 0.5) * 0.2, PC[1] - (0.5 - v_px / 2000) * 0.286)
mx, my = page_xy(1090, 420)
moth('moth_lab', (mx, my, PZ + 0.0004), spread=1.0, scale=300 * KPX / 0.042)
bpy.data.objects['moth_lab'].rotation_euler = (0, 0, math.radians(180))
K.make_dynamic(K.decal('tape_lab', K.mat_image('tape', os.path.join(TEX, 'tape.png'), rough=0.3, alpha='blend'), (360 * KPX, 110 * KPX), loc=(mx, my, PZ + 0.0035), rot=(0, 0, 180)))
x_px = 230; WORD_Y = 230 + 4 * 58 * 2 - 70
for i, w in enumerate(['First', 'actual', 'case', 'of', 'bug', 'being', 'found']):
    fn = os.path.join(TEX, f'word_{i}_{w}.png'); im = bpy.data.images.load(fn); wpx, hpx = im.size
    cx_, cy_ = page_xy(x_px + wpx / 2, WORD_Y - 20 + hpx / 2)
    K.make_dynamic(K.decal(f'word_{i}', K.mat_image(f'word_mat_{i}', fn, rough=0.8, alpha='mask'), (wpx * KPX, hpx * KPX), loc=(cx_, cy_, PZ + 0.0006), rot=(0, 0, 180)))
    x_px += wpx - 4
tweezers('tweezers_lab', (DX + 0.4, DY - 0.25, DZ + 0.004))
bpy.data.objects['tweezers_lab'].rotation_euler = (0, 0, math.radians(30))
# props on the desk: pencil cup, pencils, gooseneck lamp, papers, ceramic mug (library), magnifier stays a 2D hand prop
K.lathe('pencil_cup', [(0, 0), (0.035, 0), (0.037, 0.1), (0.033, 0.1), (0.031, 0.005), (0, 0.005)], loc=(DX + 0.55, DY + 0.22, DZ), mat=K.mat_pbr('tin', color=(0.5, 0.5, 0.48), rough=0.4, metal=1.0), steps=24)
for k, (dx, dy, tilt) in enumerate(((0.008, 0.0, 8), (-0.01, 0.006, -6), (0.0, -0.01, 3))):
    K.cylinder(f'pencil_{k}', 0.0035, 0.17, loc=(DX + 0.55 + dx, DY + 0.22 + dy, DZ + 0.12), rot=(tilt, tilt * 0.6, 0), mat=K.mat_pbr('pencil_yellow', color=(0.80, 0.60, 0.10), rough=0.5), verts=6, bevel=0, collide=False)
K.import_asset('mug_ceramic_01', name='desk_mug', loc=(DX - 0.5, DY + 0.18, DZ))
for k in range(4):
    K.box(f'desk_paper_{k}', (0.21, 0.28, 0.0015), loc=(DX - 0.45 + k * 0.012, DY - 0.08 - k * 0.01, DZ + 0.0008 + k * 0.0016), rot=(0, 0, 4 + k * 7), mat=paper_white, bevel=0, collide=False)
K.lathe('lamp_base', [(0, 0), (0.08, 0), (0.08, 0.02), (0.02, 0.04), (0, 0.04)], loc=(DX + 0.55, DY - 0.1, DZ), mat=K.mat_pbr('lamp_green_enamel', color=(0.12, 0.25, 0.16), rough=0.35), steps=24)
K.cylinder('lamp_neck', 0.008, 0.42, loc=(DX + 0.55, DY - 0.02, DZ + 0.24), rot=(-25, 0, 0), mat=brass, verts=8, bevel=0, collide=False)
K.lathe('lamp_shade', [(0.0, 0.0), (0.03, 0.0), (0.09, -0.1), (0.088, -0.102), (0.028, -0.004), (0.0, -0.004)], loc=(DX + 0.55, DY + 0.07, DZ + 0.47), rot=(-40, 0, 0), mat=K.mat_pbr('lamp_green_enamel', color=(0.12, 0.25, 0.16), rough=0.35), steps=24, thickness=0.002)
K.lathe('lamp_bulb', [(0, 0), (0.025, -0.02), (0, -0.05)], loc=(DX + 0.55, DY + 0.08, DZ + 0.46), rot=(-40, 0, 0), mat=bulb, steps=12)
# wooden chair behind the desk
CH = (DX, DY + 0.72)
K.box('chair_seat', (0.44, 0.42, 0.04), loc=(CH[0], CH[1], 0.46), mat=walnut, bevel=0.01)
for sx in (-1, 1):
    for sy in (-1, 1):
        K.cylinder(f'chair_leg_{sx}_{sy}', 0.017, 0.44, loc=(CH[0] + sx * 0.18, CH[1] + sy * 0.17, 0.22), mat=walnut, verts=10, bevel=0)
    K.cylinder(f'chair_back_post_{sx}', 0.017, 0.48, loc=(CH[0] + sx * 0.18, CH[1] + 0.19, 0.72), mat=walnut, verts=10, bevel=0)
K.box('chair_back', (0.40, 0.025, 0.16), loc=(CH[0], CH[1] + 0.19, 0.86), mat=walnut, bevel=0.008)

# ---------------------------------------------------------------- east wall: chalkboard, clock, bookshelf + side table (1878 letters)
K.box('chalkboard', (0.04, 3.0, 1.25), loc=(-5.97, -0.4, 1.9), mat=slate, bevel=0.004)
for dz in (-0.645, 0.645):
    K.box(f'chalk_frame_h_{dz}', (0.06, 3.1, 0.05), loc=(-5.96, -0.4, 1.9 + dz), mat=walnut, bevel=0.006, collide=False)
for dy in (-1.525, 1.525):
    K.box(f'chalk_frame_v_{dy}', (0.06, 0.05, 1.24), loc=(-5.96, -0.4 + dy, 1.9), mat=walnut, bevel=0.006, collide=False)
K.box('chalk_tray', (0.09, 3.0, 0.025), loc=(-5.92, -0.4, 1.24), mat=walnut, bevel=0.004, collide=False)
K.decal('chalk_writing', K.mat_image('chalk_writing', os.path.join(TEX, 'chalk.png'), rough=0.85, alpha='mask'), (2.8, 1.4), loc=(-5.948, -0.4, 1.9), rot=(90, 0, 90))
K.cylinder('clock_case', 0.2, 0.05, loc=(-5.975, 2.6, 2.85), rot=(0, 90, 0), mat=walnut, verts=40, bevel=0.01, collide=False)
K.decal('clock_face', K.mat_image('clock_face', os.path.join(TEX, 'clock_345.png'), rough=0.3), (0.36, 0.36), loc=(-5.948, 2.6, 2.85), rot=(90, 0, 90))
SHX, SHY = -5.75, -3.3
K.box('shelf_side_a', (0.4, 0.025, 2.0), loc=(SHX, SHY - 0.5, 1.0), mat=walnut, bevel=0.004)
K.box('shelf_side_b', (0.4, 0.025, 2.0), loc=(SHX, SHY + 0.5, 1.0), mat=walnut, bevel=0.004)
rr = random = __import__('random').Random(47)
for k in range(5):
    z = 0.1 + k * 0.45
    K.box(f'shelf_{k}', (0.38, 0.975, 0.025), loc=(SHX, SHY, z), mat=walnut, bevel=0.003, collide=False)
    if k < 4:
        y = SHY - 0.46
        while y < SHY + 0.43:
            w = rr.uniform(0.025, 0.06); h = rr.uniform(0.24, 0.36); col = rr.choice([(0.30, 0.08, 0.06), (0.10, 0.16, 0.24), (0.14, 0.22, 0.12), (0.36, 0.28, 0.16), (0.08, 0.08, 0.08)])
            K.box(f'book_{k}_{y:.3f}', (rr.uniform(0.2, 0.26), w, h), loc=(SHX + 0.03, y + w / 2, z + 0.0125 + h / 2), mat=K.mat_pbr(f'bookcloth_{col}', color=col, rough=0.7), bevel=0.003, collide=False)
            y += w + 0.004
ST = (-5.1, -2.2, 0.72)     # side table with the old letter book open (s12b close-up)
K.box('side_table_top', (0.6, 0.5, 0.03), loc=(ST[0], ST[1], ST[2] - 0.015), mat=walnut, bevel=0.005)
for sx in (-1, 1):
    for sy in (-1, 1):
        K.box(f'side_table_leg_{sx}_{sy}', (0.04, 0.04, ST[2] - 0.03), loc=(ST[0] + sx * 0.26, ST[1] + sy * 0.21, (ST[2] - 0.03) / 2), mat=walnut, bevel=0.004)
K.box('letters_cover', (0.34, 0.25, 0.006), loc=(ST[0], ST[1], ST[2] + 0.003), mat=K.mat_pbr('red_cloth', color=(0.32, 0.10, 0.07), rough=0.7), bevel=0.002)
K.box('letters_block', (0.32, 0.235, 0.012), loc=(ST[0], ST[1], ST[2] + 0.012), mat=K.mat_pbr('old_paper', color=(0.75, 0.66, 0.48), rough=0.85), bevel=0.002, collide=False)
K.decal('letter_page', K.mat_image('letter_1878', os.path.join(TEX, 'letter_1878.png'), rough=0.85), (0.15, 0.2), loc=(ST[0] + 0.08, ST[1], ST[2] + 0.0185), rot=(0, 0, 0))

# filing cabinet + coat rack near the south wall
K.box('filing_cab', (0.48, 0.65, 1.32), loc=(4.6, -4.12, 0.66), mat=enamel, bevel=0.008)
for k in range(4):
    K.box(f'filing_drawer_{k}', (0.44, 0.01, 0.29), loc=(4.6, -3.79, 0.18 + k * 0.32), mat=enamel, bevel=0.004, collide=False)
    K.box(f'filing_handle_{k}', (0.12, 0.02, 0.02), loc=(4.6, -3.775, 0.27 + k * 0.32), mat=steel, bevel=0.003, collide=False)
K.cylinder('coat_rack_pole', 0.02, 1.8, loc=(3.7, -4.1, 0.9), mat=walnut, verts=12)
K.cylinder('coat_rack_base', 0.2, 0.03, loc=(3.7, -4.1, 0.015), mat=walnut, verts=24)
K.lathe('hat_on_rack', [(0, 0), (0.17, 0), (0.17, 0.008), (0.1, 0.01), (0.095, 0.11), (0, 0.12)], loc=(3.7, -4.1, 1.8), mat=K.mat_pbr('felt_grey', color=(0.22, 0.21, 0.2), rough=0.9), steps=32)

# cables from console to panels on the floor
for k, (a, b) in enumerate((((cx - 0.4, cy + 0.36), (-0.45, 3.3)), ((cx, cy + 0.36), (0.45, 3.3)), ((cx + 0.4, cy + 0.36), (1.35, 3.3)))):
    L = math.hypot(b[0] - a[0], b[1] - a[1]); ang2 = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    K.cylinder(f'floor_cable_{k}', 0.022, L, loc=((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.022), rot=(0, 90, ang2), mat=cloth, verts=10, bevel=0, collide=False)

# pendant lamps (enamel dish shades) - baked light
dish = K.mat_pbr('dish_enamel', color=(0.80, 0.80, 0.76), rough=0.3)
for k, (x, y) in enumerate(((-3.6, -1.6), (-0.6, -1.4), (2.4, -1.4), (-3.6, 1.6), (-0.6, 1.8), (2.4, 1.8))):
    K.cylinder(f'pend_rod_{k}', 0.008, 0.75, loc=(x, y, 3.62), mat=black, verts=8, bevel=0, collide=False)
    K.lathe(f'pend_dish_{k}', [(0.0, 0.0), (0.05, 0.0), (0.24, -0.14), (0.238, -0.145), (0.048, -0.006), (0.0, -0.006)], loc=(x, y, 3.25), mat=dish, steps=32, thickness=0.003)
    K.lathe(f'pend_bulb_{k}', [(0, 0), (0.045, -0.04), (0, -0.09)], loc=(x, y, 3.23), mat=bulb, steps=16)
    K.light(f'pend_light_{k}', 'AREA', loc=(x, y, 3.08), power=55, color=(1.0, 0.82, 0.58), size=0.3, mode='baked')

# lights: low afternoon sun through the west windows (key, shadows), desk lamp (mask spot), soft fill (baked)
K.light('sun', 'SUN', rot=(62, 0, 98), power=4.5, color=(1.0, 0.82, 0.60), radius=0.8, mode='mask')
K.light('desk_lamp', 'SPOT', loc=(DX + 0.55, DY + 0.1, DZ + 0.43), target=(DX + 0.1, DY - 0.15, DZ), power=40, color=(1.0, 0.78, 0.5), radius=0.04, spot_deg=95, blend=0.5, mode='mask')
K.light('room_key', 'SPOT', loc=(0.5, -2.5, 3.6), target=(-0.5, 1.5, 0.8), power=420, color=(1.0, 0.88, 0.72), radius=0.3, spot_deg=110, blend=0.7, mode='mask')
K.light('window_fill', 'AREA', loc=(5.6, 0, 2.4), rot=(0, -90, 0), power=160, color=(0.82, 0.88, 1.0), size=4.0, mode='baked')
K.probe('room', loc=(0.5, 0.0, 1.6), box_min=(-6.0, -4.5, 0), box_max=(6.0, 4.5, 4.0))
K.probe('panels', loc=(-0.45, 2.4, 1.3), box_min=(-6.0, 1.0, 0), box_max=(6.0, 4.5, 4.0))
K.probe('desk', loc=(DX, DY, 1.1), box_min=(-6.0, -4.5, 0), box_max=(0.0, 0.0, 4.0))
# small, many-part detail is lit by the visibility volume + probes instead of the lightmap: thousands of tiny UV islands would
# starve the atlas (first pack: 0.8 % coverage). Large surfaces keep the baked GI.
SMALL = ('relays_', 'bundle_', 'sw_', 'lamp_bezel_', 'pencil', 'book_', 'rad_', 'desk_pull_', 'pend_rod_', 'filing_handle_', 'desk_mug', 'chair_leg_',
         'chair_back_post_', 'reader_reel_', 'alarm_', 'win_mullion_', 'win_bar_', 'desk_drawer_', 'lamp_', 'shelf_', 'shelf_side')
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith(SMALL):
        o['no_lightmap'] = True
K.save(__file__)
