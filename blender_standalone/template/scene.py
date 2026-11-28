"""scene.py — builds the whole video in Blender (environment, lighting, materials, characters, animation, camera, captions)
and renders 1080x1920 (vertical Shorts) 30 fps PNG frames to ./frames/frame_####.png with Cycles on the GPU (OPTIX, falling back to CUDA).

Run:  blender -b -P scene.py            (render.sh does this, then muxes ./audio.wav with FFmpeg)
Env:  TEST=1 (quarter resolution, 16 spp) · SAMPLES=n · FRAMES=a-b · BUILD_ONLY=1 (save scene.blend, no render)

This file is the TEMPLATE DEMO (a short study-room scene). For each video it is replaced by the story's own scene.py,
which uses the same vidkit building blocks and the data files produced with the voiceover (data/*.json, audio.wav)."""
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

# ------------------------------------------------------------------ environment: a warm study with a real window opening
wood = K.mat_procedural('oak_floor', 'wood', (0.42, 0.26, 0.14), (0.25, 0.14, 0.07), rough=0.45, scale=1.5, bump=0.08)
plaster = K.mat_procedural('plaster', 'plaster', (0.78, 0.72, 0.62), (0.68, 0.62, 0.53), rough=0.9, scale=1.0, bump=0.04)
ceiling = K.mat_procedural('ceiling', 'plaster', (0.9, 0.88, 0.84), None, rough=0.95, scale=1.0, bump=0.02)
skirt = K.mat_basic('skirting', (0.92, 0.9, 0.86), 0.4)
K.room(6.0, 5.0, 2.9, wood, plaster, ceiling, window=dict(wall='+Y', x=1.2, z=0.9, w=1.4, h=1.4), skirting=skirt, open_side='-Y')

desk_w = K.mat_procedural('walnut', 'wood', (0.33, 0.19, 0.1), (0.2, 0.1, 0.05), rough=0.35, scale=3, bump=0.03)
metal = K.mat_procedural('steel', 'metal_brushed', (0.6, 0.6, 0.62), None, rough=0.3, metal=1.0, bump=0.01)
K.box('desk_top', (1.6, 0.8, 0.05), (1.3, 1.6, 0.75), desk_w, bevel=0.01)
for dx in (-0.72, 0.72):
    for dy in (-0.33, 0.33):
        K.cylinder('desk_leg', 0.025, 0.025, 0.73, (1.3 + dx, 1.6 + dy, 0.365), metal, seg=16)
paper = K.mat_procedural('paper', 'paper', (0.95, 0.93, 0.86), None, rough=0.9, bump=0.01)
K.box('book', (0.22, 0.3, 0.04), (1.0, 1.55, 0.795), K.mat_basic('book_cover', (0.5, 0.12, 0.1), 0.6), bevel=0.004)
K.box('page', (0.2, 0.28, 0.005), (1.45, 1.5, 0.778), paper)
lamp_shade = K.cylinder('lamp_shade', 0.14, 0.08, 0.16, (1.9, 1.75, 1.2), K.mat_basic('shade', (0.85, 0.75, 0.5), 0.6), seg=32, cap=False)
K.cylinder('lamp_pole', 0.012, 0.012, 0.4, (1.9, 1.75, 0.97), metal, seg=12)
K.light('lamp_bulb', 'POINT', (1.9, 1.75, 1.17), 25, (1.0, 0.8, 0.55), size=0.04)
for i, c in enumerate([(0.2, 0.3, 0.5), (0.55, 0.4, 0.15), (0.2, 0.45, 0.25), (0.6, 0.15, 0.15)]):     # shelf + books
    K.box(f'shelf_book{i}', (0.05, 0.22, 0.3 - 0.02 * i), (-2.88 + 0.0, -0.6 + i * 0.07, 1.36 - 0.01 * i), K.mat_basic(f'bk{i}', c, 0.6), bevel=0.003).rotation_euler = (0, 0, math.pi / 2)
K.box('shelf', (0.25, 1.2, 0.03), (-2.85, -0.4, 1.2), desk_w, bevel=0.005)

# ------------------------------------------------------------------ lighting: sun through the window + sky fill + practical lamp
K.world((0.55, 0.68, 0.9), 0.35)
sun = K.light('sun', 'SUN', (0, 0, 10), 4.5, (1.0, 0.92, 0.8), rot=(math.radians(55), 0, math.radians(200)), shadow_soft=1.5)
win_fill = K.light('window_fill', 'AREA', (1.2, 2.4, 1.6), 120, (0.85, 0.9, 1.0), size=1.4)
K.aim(win_fill, (1.2, 0, 1.2))
key = K.light('key_bounce', 'AREA', (-1.5, -2.0, 2.4), 60, (1.0, 0.95, 0.9), size=2.0)
K.aim(key, (0, 0.5, 1.2))

# ------------------------------------------------------------------ character
ava = K.Character('ava', dict(height=1.66, skin=(0.78, 0.56, 0.42), hair=dict(style='bun', color=(0.1, 0.06, 0.04)),
                              top=dict(kind='shirt', color=(0.2, 0.42, 0.55)), pants=(0.15, 0.15, 0.2), shoes=(0.12, 0.08, 0.06),
                              accessories=[dict(type='glasses')]), loc=(-2.0, -1.2, 0), yaw=math.radians(-60))
ava.pose(0, {})
t_arrive = ava.walk([(-2.0, -1.2), (-0.6, -0.2), (0.4, 0.4)], t0=0.3)
ava.turn(t_arrive, t_arrive + 0.4, 0)                  # face the camera (-Y)
ava.act(t_arrive + 0.4, 'idle')
ava.act(t_arrive + 0.8, 'wave_R', hold=0.6)
ava.act(t_arrive + 1.8, 'present_R', hold=0.8)
ava.act(min(DURATION - 0.2, t_arrive + 3.0), 'idle')
ava.auto_blink(0, DURATION)
levels = K.load_json('data/mouth.json', [])
if levels:
    ava.talk(levels, 0, DURATION)

# ------------------------------------------------------------------ camera: two shots with a cut
cam = K.Camera()
cam.shot(0.0, 2.6, [(0.0, (0.2, -3.6, 1.55), (-1.0, 0.0, 1.0)), (2.6, (0.5, -3.3, 1.5), (-0.2, 0.3, 1.05))], lens=30)
cam.shot(2.6, DURATION, [(2.6, (0.9, -1.4, 1.5), (0.4, 0.4, 1.45)), (DURATION, (0.8, -1.2, 1.5), (0.4, 0.4, 1.45))], lens=45)
cam.finalize()

# ------------------------------------------------------------------ captions (post step by default: captions.ass + render.sh; BLENDER_CAPTIONS=1 burns them in Blender)
caps = K.load_json('data/captions.json') or [dict(t0=0.4, t1=2.5, words=[dict(w='Meet', t0=0.4), dict(w='Ava,', t0=0.75), dict(w='our', t0=1.2), dict(w='guide.', t0=1.5)]),
                                             dict(t0=2.7, t1=DURATION - 0.2, words=[dict(w='Rendered', t0=2.7), dict(w='in', t0=3.2), dict(w='Blender', t0=3.4), dict(w='Cycles.', t0=3.9)])]
if os.environ.get('BLENDER_CAPTIONS') == '1':           # default: clean frames; captions are burnt in post from captions.ass (render.sh)
    K.captions(cam, caps, y=0.64, font=os.path.join(ROOT, 'fonts', 'Poppins-Bold.ttf'))

# ------------------------------------------------------------------ render
if os.environ.get('BUILD_ONLY') == '1':
    import bpy
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'scene.blend'))
    K.log('saved scene.blend (BUILD_ONLY)')
else:
    K.render_frames(sc)
