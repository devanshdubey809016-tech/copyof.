"""scene.py — builds the whole video in Blender (environment, lighting, materials, characters, animation, camera)
and renders 1080x1920 (vertical Shorts) 30 fps PNG frames to ./frames/frame_####.png with Cycles on the GPU (OPTIX, falling back to CUDA).

Run:  blender -b -P scene.py            (render.sh does this, then muxes ./audio.wav with FFmpeg)
Env:  TEST=1 (quarter resolution, 16 spp) · SAMPLES=n · FRAMES=a-b · RES_PCT=n · STEP=n · MBLUR=0 · BUILD_ONLY=1 (save scene.blend, no render)

TEMPLATE DEMO at the detail level of the pure-Cycles benchmark (reference/benchmarks/blender_pure): a lawyer's office at blue hour with rain,
a streetlamp beam with dust, practical lamps, glass with liquid, patterned wallpaper, panelled dado, filled bookcase, rug, printed papers.
For each video this file is replaced by the story's own scene.py built with the same vidkit kit (new story-specific sets and assets)."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vidkit as K

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

# ------------------------------------------------------------------ timing (the voiceover / audio.wav is the authority)
DURATION = K.wav_duration('audio.wav') if os.path.exists('audio.wav') else 6.0
sc = K.reset_scene()
K.setup_render(sc, DURATION)
backend = K.setup_gpu(sc)

# ------------------------------------------------------------------ surfaces (generated textures + PBR)
floor_c, floor_h = K.tex_planks('floor', base=(0.36, 0.2, 0.1))
floor = K.mat_tex('floor_m', floor_c, rough=0.32, bump=0.15, scale=0.9, height=floor_h, coat=0.4)          # varnished: real reflections
paper_wall = K.mat_tex('wallpaper_m', K.tex_wallpaper('wallpaper'), rough=0.75, bump=0.04, scale=1.1)
ceiling = K.mat_pbr('ceiling', (0.62, 0.6, 0.56), 0.9, bump=0.03)
oak = K.mat_pbr('oak', (0.24, 0.12, 0.06), 0.3, bump=0.06, bump_scale=30)
brass = K.mat_pbr('brass', (0.8, 0.6, 0.28), 0.22, metal=1.0, bump=0.02)
leather = K.mat_pbr('leather', (0.18, 0.06, 0.04), 0.45, bump=0.25, bump_scale=120)

# ------------------------------------------------------------------ room: 5 x 4.4 x 3.1 m, window in the back wall, camera side open
W, D, H = 5.0, 4.4, 3.1
WIN = dict(wall='+Y', x=0.6, z=0.95, w=1.5, h=1.65)
K.room(W, D, H, floor, paper_wall, ceiling, window=WIN, open_side='-Y')
K.wainscot(D / 2 - 0.001, -W / 2, WIN['x'] - WIN['w'] / 2 - 0.08, height=0.95, wood=oak, name='dado_l')
K.wainscot(D / 2 - 0.001, WIN['x'] + WIN['w'] / 2 + 0.08, W / 2, height=0.95, wood=oak, name='dado_r')
K.box('sill', (WIN['w'] + 0.12, 0.12, 0.04), (WIN['x'], D / 2 - 0.06, WIN['z'] - 0.02), oak, bevel=0.006)   # on the wall face, top flush with the opening
K.box('crown', (W, 0.08, 0.12), (0, D / 2 - 0.04, H - 0.06), oak, bevel=0.01)
ROD_Z, ROD_Y = WIN['z'] + WIN['h'] + 0.32, D / 2 - 0.16
K.cylinder('curtain_rod', 0.015, 0.015, WIN['w'] + 1.2, (WIN['x'], ROD_Y, ROD_Z), brass, rot=(0, math.pi / 2, 0), seg=16)
for sx in (-1, 1):                                                   # wall brackets hold the rod; rings hold the curtains
    K.box(f'rod_bracket{sx}', (0.02, 0.16 - 0.015, 0.02), (WIN['x'] + sx * (WIN['w'] / 2 + 0.5), (D / 2 + ROD_Y + 0.015) / 2, ROD_Z), brass)
    K.curtain((WIN['x'] + sx * (WIN['w'] / 2 + 0.22), ROD_Y, ROD_Z - 0.0285), 0.55, ROD_Z - 0.0285 - 0.6, color=(0.32, 0.05, 0.05), depth=0.06, name=f'curtain{sx}')
    for k in range(6):
        bpy_ring = K.cylinder(f'curtain_ring{sx}{k}', 0.022, 0.022, 0.008, (WIN['x'] + sx * (WIN['w'] / 2 + 0.22) - 0.25 + k * 0.1, ROD_Y, ROD_Z - 0.007), brass, rot=(0, math.pi / 2, 0), seg=16, cap=False)        # ring hangs on the rod

# outside: night skyline + rain between the glass and the city
K.backdrop((WIN['x'], D / 2 + 3.5, 1.6), 7.0, 6.0, K.tex_skyline('city', night=True), strength=0.9)
K.rain((WIN['x'], D / 2 + 0.6, 1.7), (2.2, 0.8, 2.4), n=180)

# ------------------------------------------------------------------ furniture and props (dense, layered)
K.desk((0.5, 1.15, 0), w=1.7, d=0.85, wood=oak, brass=brass)
K.box('blotter', (0.62, 0.42, 0.006), (0.5, 1.05, 0.763), leather, bevel=0.003)
K.papers((0.42, 1.02, 0.767), n=4, name='papers')
K.banker_lamp((1.12, 1.3, 0.76), watts=60, name='lamp')
K.decanter_set((-0.12, 1.32, 0.76), name='decanter')
z = 0.76
for i, (c, hh) in enumerate([((0.35, 0.06, 0.05), 0.05), ((0.08, 0.15, 0.3), 0.04), ((0.45, 0.32, 0.12), 0.035)]):
    b = K.box(f'deskbook{i}', (0.24 - 0.02 * i, 0.17, hh), (1.05, 0.88, z + hh / 2), K.mat_pbr(f'db{i}', c, 0.55), bevel=0.004)
    b.rotation_euler = (0, 0, 0.1 * (i - 1)); z += hh
K.cylinder('inkwell', 0.03, 0.025, 0.05, (0.85, 1.2, 0.785), K.mat_glass('ink_glass', (0.2, 0.25, 0.3)), seg=24)
K.cylinder('pen', 0.004, 0.004, 0.14, (0.6, 0.95, 0.77), K.mat_pbr('pen', (0.05, 0.05, 0.06), 0.2), rot=(math.pi / 2, 0, 0.6), seg=10)
chair = K.empty('chair_root', (-0.9, 1.55, 0)); chair.rotation_euler = (0, 0, math.radians(35))     # clear of the wall and curtains
K.box('chair_seat', (0.5, 0.48, 0.09), (0, 0, 0.48), leather, bevel=0.03, parent=chair)
K.box('chair_back', (0.5, 0.08, 0.6), (0, 0.2, 0.525 + 0.3), leather, bevel=0.03, parent=chair)      # stands on the seat
for sx in (-1, 1):
    for sy in (-1, 1):
        K.cylinder('chair_leg', 0.02, 0.016, 0.44, (sx * 0.21, sy * 0.19, 0.22), oak, seg=12, parent=chair)
K.bookshelf((-W / 2 + 0.2, 0.3, 0), w=1.2, h=2.3, shelves=6, wood=oak, yaw=math.radians(90), name='bookcase')
K.picture((-1.2, D / 2 - 0.02, 1.85), 0.8, 0.6, yaw=0.0, name='painting')
K.rug((0.4, 0.6, 0), 3.0, 2.2, name='rug')
K.lathe('sconce_shade', [(0.07, 0.0), (0.06, 0.05), (0.03, 0.12), (0.0, 0.12)], K.mat_basic('sconce_glass', (0.95, 0.85, 0.7), 0.3), loc=(-W / 2 + 0.15, 1.6, 1.9), thick=0.003)
K.box('sconce_arm', (0.15, 0.02, 0.02), (-W / 2 + 0.075, 1.6, 1.9 + 0.12 + 0.01), brass)                 # wall -> shade top
K.light('sconce', 'POINT', (-W / 2 + 0.15, 1.6, 1.95), 45, (1.0, 0.72, 0.42), size=0.04)

# ceiling pendant (practical, warm): brass rod + glass bowl with an emissive bulb; its area light is the motivated key on the character
K.cylinder('pendant_rod', 0.008, 0.008, 0.62, (0.2, 0.9, H - 0.31), brass, seg=10)                  # ceiling -> bowl rim
K.lathe('pendant_bowl', [(0.0, 0.0), (0.16, 0.03), (0.2, 0.09), (0.21, 0.1)], K.mat_basic('pendant_glass', (0.95, 0.9, 0.8), 0.35, sss=0.4), loc=(0.2, 0.9, H - 0.72), thick=0.004)
K.sphere('pendant_bulb', 0.03, (0.2, 0.9, H - 0.66), K.mat_emit('pendant_bulbm', (1.0, 0.8, 0.55), 8), seg=12, rings=8)
pend = K.light('pendant', 'AREA', (0.2, 0.9, H - 0.74), 28, (1.0, 0.78, 0.55), size=0.35)

# ------------------------------------------------------------------ light: blue-hour window, streetlamp beam with dust, warm practicals
K.world((0.03, 0.05, 0.1), 0.4)
win = K.light('window_light', 'AREA', (WIN['x'], D / 2 + 0.25, WIN['z'] + WIN['h'] / 2), 160, (0.55, 0.68, 1.0), size=1.5)
win.rotation_euler = (math.radians(90), 0, 0)                     # just outside the glass, facing -Y into the room (glass casts no shadow)
K.light_shaft((WIN['x'] + 1.6, D / 2 + 2.5, 3.6), (0.0, 0.4, 0.0), energy=4000, color=(0.75, 0.85, 1.0), spot=18, density=0.014, name='streetlamp',
              vol_box=((0.4, 1.2, 1.1), (2.4, 1.8, 2.2)))
K.dust((0.3, 1.2, 1.2), (1.2, 1.6, 1.6), n=160, duration=DURATION)

# ------------------------------------------------------------------ character (stands behind the desk, reads, looks up)
ellis = K.Character('ellis', dict(height=1.78, skin=(0.82, 0.62, 0.5), hair=dict(style='short', color=(0.18, 0.12, 0.08)),
                                  top=dict(kind='shirt', color=(0.68, 0.66, 0.6)), pants=(0.12, 0.12, 0.15), shoes=(0.08, 0.05, 0.04),
                                  accessories=[dict(type='tie', color=(0.35, 0.05, 0.05))]), loc=(0.45, 1.85, 0), yaw=0.0)
ellis.act(0.0, 'look_down', hold=2.0)
ellis.act(2.6, 'idle')
ellis.act(3.4, 'present_R', hold=1.4)
ellis.act(min(DURATION - 0.1, 5.4), 'idle')
ellis.auto_blink(0, DURATION)
levels = K.load_json('data/mouth.json', [])
if levels:
    ellis.talk(levels, 0, DURATION)

# ------------------------------------------------------------------ camera: slow push-in, portrait, real depth of field
cam = K.Camera()
cam.shot(0.0, DURATION, [(0.0, (-0.55, -1.8, 1.62), (0.4, 1.4, 1.05)), (DURATION, (-0.35, -1.25, 1.58), (0.4, 1.4, 1.1))], lens=28)
cam.finalize()
K.dof(cam.obj, focus_obj=ellis.head, fstop=2.8)
# mood per story segment (the same list drives the score: data/moods.json -> tools/make_score.py). Picture and music change together.
SEGMENTS = K.load_json('data/moods.json') or [dict(t0=0.0, t1=1.5, mood='calm'), dict(t0=1.5, t1=3.0, mood='tension'),
                                              dict(t0=3.0, t1=4.5, mood='fight', **{'in': 'impact'}), dict(t0=4.5, t1=DURATION, mood='cheerful')]
K.mood_look(cam, SEGMENTS)
K.key_exposure(0.0, 0.8)                                          # night interior: exposed like a film camera, not brightened lights

K.detail_report()
if os.environ.get('CHECK') == '1':                                   # integrity gate: nothing inside anything, nothing floating or broken
    probs = K.integrity_report([ellis], ignore=('backdrop',), float_ok=('pendant_bowl', 'pendant_bulb'))
    if os.environ.get('BUILD_ONLY') != '1' and probs:
        raise SystemExit('integrity gate failed: fix the problems above before rendering')

# ------------------------------------------------------------------ render (clean frames: no captions — user rule)
if os.environ.get('BUILD_ONLY') == '1':
    import bpy
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'scene.blend'))
    K.log('saved scene.blend (BUILD_ONLY)')
else:
    K.render_frames(sc)
