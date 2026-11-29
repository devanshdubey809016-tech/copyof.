"""video_003 performance: library characters (prepared by prep_chars.py) + Quaternius UAL clips retargeted on ONE global timeline,
props (katana draw, scabbard throw, carved oar, knife, headband cut), boat path; export actors.glb for the glTF hybrid renderer.

  python3 animate.py CHARDIR SETDIR OUTDIR [--preview f1,f2,...]
Frames are 0-based at 30 fps: frame = seconds * 30 (the voiceover is the timing authority)."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'set'))
import rig_tools as R
import maps
import terrain as TR

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
CH, SETD, OUT = [os.path.abspath(a) for a in args[:3]]; os.makedirs(OUT, exist_ok=True)
PREVIEW = [int(x) for x in args[args.index('--preview') + 1].split(',')] if '--preview' in args else []
FPS = 30; T_END = 61.4; NF = int(T_END * FPS)
A = '/home/claude/assets/v3/'
SP = json.load(open(os.path.join(SETD, 'set_points.json')))


def F(t): return int(round(t * FPS))
def ground(x, y): return float(TR.height(x, y))
def ss(a, b, t):
    u = min(1.0, max(0.0, (t - a) / (b - a))); return u * u * (3 - 2 * u)
def heading_to(p, q):
    d = Vector(tuple(q)[:2]) - Vector(tuple(p)[:2]); return math.atan2(d.x, -d.y)            # rest pose faces -Y


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF


def append_char(blend, prefix):
    with bpy.data.libraries.load(blend) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    for o in objs:
        sc.collection.objects.link(o)
        o.name = prefix + '__' + o.name.split('.')[0] if not o.name.startswith(prefix) else o.name
    rig = [o for o in objs if o.type == 'ARMATURE'][0]; rig.name = prefix
    rig.data.name = prefix + '_arm'
    return rig, objs


# ------------------------------------------------------------------ characters
CHARS = {}
for prefix, blend, kind in [('KOJIRO', 'kojiro', 'kojiro'), ('MUSASHI', 'musashi', 'ronin'), ('BOATMAN', 'boatman', 'ronin'),
                            ('JUDGE_A', 'judge', 'ronin'), ('JUDGE_B', 'judge', 'ronin'), ('ATTEND_A', 'judge', 'ronin'), ('ATTEND_B', 'boatman', 'ronin')]:
    rig, objs = append_char(os.path.join(CH, blend + '.blend'), prefix)
    mover = bpy.data.objects.new('MOV_' + prefix, None); sc.collection.objects.link(mover)
    rig.parent = mover
    CHARS[prefix] = dict(rig=rig, objs=objs, kind=kind, mover=mover)
    for o in objs:
        if o.type == 'MESH': o.hide_viewport = True                         # keep depsgraph light while baking

# ------------------------------------------------------------------ UAL clips (sampled at 30 fps)
src, acts = R.load_ual()
kmap, khip = maps.kojiro_map()
need = sorted(set(kmap.values()) | set(v for v in maps.ronin_maps([])[0].values() if v) | {'pelvis'})
CLIPS = {}
USE = ['Idle_Loop', 'Walk_Loop', 'Idle_FoldArms_Loop', 'Idle_No_Loop', 'Interact', 'OverhandThrow', 'Sword_Idle', 'Sword_Dash',
       'Sword_Regular_A', 'TreeChopping_Loop', 'Hit_Head', 'Death01', 'Yes', 'Fixing_Kneeling', 'Idle_Talking_Loop', 'Push_Loop',
       'Sitting_Idle_Loop', 'Idle_Lantern_Loop', 'Sword_Regular_C']
for c in USE:
    CLIPS[c] = R.sample_clip(src, acts[c], need)


def mirror_clip(c):
    S = Matrix(((-1, 0, 0), (0, 1, 0), (0, 0, 1)))
    sw = lambda b: b[:-2] + ('_r' if b.endswith('_l') else '_l') if b.endswith(('_l', '_r')) else b
    rot = {b: [S @ m @ S for m in c['rot'][sw(b)]] for b in c['rot']}
    return dict(rot=rot, pelvis=[Vector((-p.x, p.y, p.z)) for p in c['pelvis']], frames=c['frames'], f0=c['f0'])


CLIPS['OverhandThrow_L'] = mirror_clip(CLIPS['OverhandThrow'])
for c in CLIPS:
    print('clip', c, CLIPS[c]['frames'])


def retarget_for(ch):
    rig = ch['rig']
    if ch['kind'] == 'kojiro':
        return R.Retarget(src, rig, kmap, hip_dst=khip)
    M, P, hip = maps.ronin_maps([b.name for b in rig.data.bones])
    return R.Retarget(src, rig, M, hip_dst=hip)


# ------------------------------------------------------------------ boat (grab3d rowboat, CC0) re-dyed as weathered timber
def import_glb(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); return [o for o in bpy.data.objects if o not in before]


bo = import_glb(A + 'rowboat.glb')
boat_root = [o for o in bo if o.type == 'EMPTY'][0]; boat_root.name = 'BOAT'
hull = [o for o in bo if o.name.startswith('rowboat_body')][0]; hull.name = 'BOAT_hull'
oar_p = [o for o in bo if 'oar_port' in o.name][0]; oar_s = [o for o in bo if 'oar_starboard' in o.name][0]
img = [n for n in hull.active_material.node_tree.nodes if n.type == 'TEX_IMAGE' and 'basecolor' in n.image.name][0].image
px = np.array(img.pixels[:], np.float32).reshape(-1, 4); rgb = px[:, :3]
mx, mn = rgb.max(1), rgb.min(1); sat = (mx - mn) / np.maximum(mx, 1e-4)
teal = (rgb[:, 2] > rgb[:, 0] * 1.05) & (sat > 0.15)
lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
wood = np.array([0.34, 0.24, 0.15], np.float32)
rgb[teal] = wood[None, :] * (lum[teal] / max(np.median(lum[teal]), 1e-3))[:, None] * 0.9
warm = ~teal
rgb[warm] = rgb[warm] * np.array([0.78, 0.70, 0.62], np.float32)       # honey interior -> aged cedar
px[:, :3] = np.clip(rgb, 0, 1); img2 = bpy.data.images.new('boat_weathered', img.size[0], img.size[1]); img2.pixels.foreach_set(px.ravel())
img2.filepath_raw = os.path.join(OUT, 'boat_weathered.png'); img2.file_format = 'PNG'; img2.save()
[n for n in hull.active_material.node_tree.nodes if n.type == 'TEX_IMAGE' and 'basecolor' in n.image.name][0].image = img2
for o in (oar_p, oar_s):
    for m in o.data.materials:
        b = m.node_tree.nodes.get('Principled BSDF')
        c = b.inputs['Base Color'].default_value; b.inputs['Base Color'].default_value = (c[0] * 0.55, c[1] * 0.5, c[2] * 0.45, 1); b.inputs['Roughness'].default_value = 0.8
# bow direction: the narrower end of the hull
hv = np.array([v.co for v in hull.data.vertices])
wN = np.ptp(hv[hv[:, 1] > 1.5][:, 0]) if (hv[:, 1] > 1.5).any() else 9; wS = np.ptp(hv[hv[:, 1] < -1.5][:, 0]) if (hv[:, 1] < -1.5).any() else 9
BOW = 1 if wN < wS else -1                                                      # +1: bow at +Y
print('boat bow at', '+Y' if BOW > 0 else '-Y', round(wN, 2), round(wS, 2))
DRAFT = 0.17


def boat_state(t):
    """World (x, y, heading, bob) of the boat. Discontinuities only at cuts (22.63 and 57.53)."""
    # approach far out at sea (S2/S7/S8), close approach + grounding (S9..), leave (S23/S24)
    if t < 22.63:
        p0 = Vector((-34.0, -150.0)); p1 = Vector((-18.0, -98.0)); u = t / 22.63
        p = p0.lerp(p1, u)
        hd = heading_to(p0, p1)
    elif t < 57.53:
        p0 = Vector((4.2, -19.5)); p1 = Vector((2.6, -10.9)); u = ss(22.63, 24.6, t) * 0.25 + 0.75 * min(1, (t - 22.63) / 1.97) if t < 24.6 else 1.0
        u = min(1.0, (t - 22.63) / 1.97); u = 1 - (1 - u) ** 2.2                 # decelerating, scrapes at ~24.5
        p = p0.lerp(p1, u); hd = heading_to(p0, p1)
    else:
        p0 = Vector((2.6, -10.9)); p1 = Vector((9.0, -36.0)); u = (t - 57.53) / 3.9
        u = u * u * (3 - 2 * u) * 0.35 + u * 0.4
        p = p0.lerp(p1, u); hd = heading_to(p0, p1) + math.pi * (1 - ss(57.53, 59.0, t)) * 0 + math.radians(160) * (1 - ss(57.53, 60.5, t))
    return p.x, p.y, hd


def boat_matrix(t):
    x, y, hd = boat_state(t)
    grounded = 24.4 < t < 57.6
    bob = 0 if grounded else 1
    roll = 0.025 * math.sin(t * 1.3) * bob + (0.03 if grounded else 0)
    pitch = 0.018 * math.sin(t * 0.9 + 1) * bob + (-0.02 if grounded else 0)
    z = -DRAFT + 0.03 * math.sin(t * 1.1) * bob
    if grounded: z = max(ground(x, y) + 0.02, -DRAFT + 0.04)
    yaw = hd + (0 if BOW > 0 else math.pi) + math.pi                         # model bow -> travel direction
    return Matrix.Translation((x, y, z)) @ Euler((pitch, roll, yaw), 'ZXY').to_matrix().to_4x4()


boat_root.rotation_mode = 'QUATERNION'
for f in range(0, NF + 1):
    m = boat_matrix(f / FPS); loc, rot, _ = m.decompose()
    boat_root.location = loc; boat_root.rotation_quaternion = rot
    boat_root.keyframe_insert('location', frame=f); boat_root.keyframe_insert('rotation_quaternion', frame=f)

# boat-local anchor points (model space: bow at BOW*+Y)
SEAT_MUS = Vector((0.0, -0.15 * BOW, 0.10))        # kneeling on the floor boards amidships
STERN_BM = Vector((0.0, -1.38 * BOW, 0.22))        # boatman standing at the stern


def in_boat(local, t, face_bow=True):
    m = boat_matrix(t); p = m @ local
    _, rot, _ = m.decompose(); yaw = rot.to_euler('ZXY').z
    hd = yaw + (math.pi if BOW > 0 else 0)                                    # face the bow
    return p.x, p.y, p.z, hd


# ------------------------------------------------------------------ props
def norm_prop(objs, name, length=None, axis_target=None, tip_dir=None):
    """Join objs, align its longest PCA axis to +Z with the narrow (handle) end at -Z, origin at the handle end."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = objs[0]; o.name = name
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    v = np.array([x.co for x in o.data.vertices]); c = v.mean(0)
    w, U = np.linalg.eigh(np.cov((v - c).T)); ax = U[:, np.argmax(w)]
    tproj = (v - c) @ ax
    lo, hi = tproj.min(), tproj.max()
    wlo = np.ptp((v[tproj < lo + 0.15 * (hi - lo)] - c), axis=0).sum(); whi = np.ptp((v[tproj > hi - 0.15 * (hi - lo)] - c), axis=0).sum()
    if wlo > whi: ax = -ax                                                      # make +ax point to the wide end (blade)
    if tip_dir is not None and np.dot(ax, tip_dir) < 0: ax = -ax              # known tip direction of the source model
    q = Vector(ax).rotation_difference(Vector((0, 0, 1)))
    o.data.transform(Matrix.Translation(Vector(-c)))
    o.data.transform(q.to_matrix().to_4x4())
    v = np.array([x.co for x in o.data.vertices]); zmin = v[:, 2].min()
    o.data.transform(Matrix.Translation((0, 0, -zmin)))
    if length:
        s = length / (v[:, 2].max() - zmin); o.data.transform(Matrix.Scale(s, 4))
    o.matrix_world = Matrix.Identity(4)
    return o


kat = norm_prop(import_glb(A + 'katana/polyhaven-antique_katana_01/antique_katana_01_2k.gltf'), 'KOJ_KATANA', length=1.30, tip_dir=(0, 0, 1))   # 'Drying Pole': ~0.9 m blade
knife = norm_prop(import_glb(A + 'knife/polyhaven-fish_knife/fish_knife_1k.gltf'), 'MUS_KNIFE', length=0.24, tip_dir=(0, 0, 1))
oar_spare = norm_prop([oar_s], 'MUS_OAR', length=None)                    # the spare oar he carves
OAR_LEN = max(v.co.z for v in oar_spare.data.vertices)
print('oar length', round(OAR_LEN, 2))
bokken = oar_spare.copy(); bokken.data = oar_spare.data.copy(); bokken.name = 'MUS_BOKKEN'; sc.collection.objects.link(bokken)
bokken.data.transform(Matrix.Diagonal(Vector((0.62, 0.62, 1.30 / OAR_LEN, 1))))       # carved down to ~1.30 m (two inches longer than the blade)
scull = norm_prop([oar_p], 'BOAT_SCULL')
scull.data.transform(Matrix.Scale(1.35, 4))


def grip_matrix(ch, side, along=0.0, roll=0.0, tilt=0.0):
    """Rest-pose world matrix that puts a prop's handle (local origin, +Z = blade) in the closed fist of hand `side` ('l'|'r')."""
    rig = ch['rig']; kind = ch['kind']
    if kind == 'kojiro':
        S = 'Left' if side == 'l' else 'Right'; hand, idx, pky = f'{S}Hand', f'{S}HandIndex1', f'{S}HandPinky1'
    else:
        hand, idx, pky = f'hand.{side}', f'index1.{side}', f'pinky1.{side}'
    B = rig.data.bones
    hw = rig.matrix_world @ B[hand].matrix_local
    fd = (hw.to_3x3() @ Vector((0, 1, 0))).normalized()
    pi_ = rig.matrix_world @ B[idx].head_local; pp = rig.matrix_world @ B[pky].head_local
    ax = (pi_ - pp).normalized()
    n = fd.cross(ax).normalized()
    th = rig.matrix_world @ B[(f'{"Left" if side == "l" else "Right"}HandThumb1' if kind == 'kojiro' else f'thumb1.{side}')].head_local
    if (th - (pi_ + pp) / 2).dot(n) < 0: n = -n
    grip = (pi_ + pp) / 2 + fd * 0.035 + n * 0.022
    zax = (ax * math.cos(tilt) + fd * math.sin(tilt)).normalized()
    yax = n.cross(zax).normalized() if abs(n.dot(zax)) < 0.99 else fd
    xax = yax.cross(zax).normalized()
    m = Matrix((xax, yax, zax)).transposed().to_4x4()
    m = m @ Matrix.Rotation(roll, 4, 'Z')
    m.translation = grip - zax * along
    return m


def attach(prop, ch, bone, world_rest):
    """Bone-parent a prop keeping a rest-pose world placement."""
    o = prop if prop.name not in [x.name for x in sc.collection.objects] or prop.parent is None else prop
    o.matrix_world = world_rest
    rig = ch['rig']
    o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bone
    bm = rig.matrix_world @ rig.data.bones[bone].matrix_local @ Matrix.Translation((0, rig.data.bones[bone].length, 0))
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = bm.inverted() @ world_rest
    return o


def copy_obj(o, name):
    c = o.copy(); c.name = name; sc.collection.objects.link(c); return c


K, M_, BM = CHARS['KOJIRO'], CHARS['MUSASHI'], CHARS['BOATMAN']
kat_hand = attach(kat, K, 'RightHand', grip_matrix(K, 'r', along=0.17, tilt=0.0))
saya_hip = [o for o in K['objs'] if o.name.endswith('KOJ_SAYA_HIP')][0]
hilt_hip = [o for o in K['objs'] if o.name.endswith('KOJ_HILT_HIP')][0]
saya_hand = copy_obj(saya_hip, 'KOJ_SAYA_HAND'); saya_fly = copy_obj(saya_hip, 'KOJ_SAYA_FLY')
saya_fly.parent = None
band = [o for o in M_['objs'] if o.name.endswith('MUS_HEADBAND')][0]
halves = [o for o in M_['objs'] if 'BAND_HALF' in o.name]
bok_hand = attach(bokken, M_, 'hand.r', grip_matrix(M_, 'r', along=0.16, tilt=0.0))
knife_hand = attach(knife, M_, 'hand.r', grip_matrix(M_, 'r', along=0.05, tilt=0.0))
oar_boat = attach(oar_spare, M_, 'hand.l', grip_matrix(M_, 'l', along=0.6))
scull.parent = boat_root; scull.matrix_parent_inverse = Matrix.Identity(4)
SCULL_PIVOT = Vector((0.05, -1.75 * BOW, 0.62))


def vis_keys(o, spans, total=NF):
    """Visibility via scale keys (glTF has no visibility track): spans = [(t_on, t_off), ...]."""
    s0 = o.scale.copy() if o.scale.length > 0 else Vector((1, 1, 1))
    def on(t): return any(a <= t < b for a, b in spans)
    prev = None
    for f in range(0, total + 1):
        v = on(f / FPS)
        if v != prev or f in (0, total):
            o.scale = s0 if v else Vector((1e-4, 1e-4, 1e-4))
            o.keyframe_insert('scale', frame=f)
            if prev is not None and v != prev:
                o.scale = s0 if prev else Vector((1e-4, 1e-4, 1e-4)); o.keyframe_insert('scale', frame=f - 1)
            prev = v
    for fc in R._fcurves(o.animation_data.action):
        if fc.data_path == 'scale':
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'


# ------------------------------------------------------------------ key times (seconds, from the VO word timings)
T_DRAW = 27.30; T_GRAB_SAYA = 28.55; T_THROW_REL = 29.12; T_CUT = 41.05; T_STAND = 25.2; T_OUT = 30.33; T_HIT = 50.62
T_BACK_IN_BOAT = 57.53

vis_keys(hilt_hip, [(0, T_DRAW)]); vis_keys(kat_hand, [(T_DRAW, 99)])
vis_keys(saya_hip, [(0, T_GRAB_SAYA)]); vis_keys(saya_hand, [(T_GRAB_SAYA, T_THROW_REL)]); vis_keys(saya_fly, [(T_THROW_REL, 99)])
vis_keys(knife_hand, [(0, T_STAND - 0.3)]); vis_keys(oar_boat, [(0, T_STAND - 0.3)]); vis_keys(bok_hand, [(T_STAND - 0.3, T_BACK_IN_BOAT)])

# scull yaw oscillation (sculling stroke), parked while grounded
scull.rotation_mode = 'XYZ'
for f in range(0, NF + 1, 2):
    t = f / FPS; grounded = 24.4 < t < 57.6
    a = 0 if grounded else 0.38 * math.sin(2 * math.pi * t / 2.2)
    m = Matrix.Translation(SCULL_PIVOT) @ Euler((math.radians(-62 if not grounded else -20), 0, a + math.pi), 'ZXY').to_matrix().to_4x4() @ Matrix.Translation((0, 0, -1.25))
    scull.matrix_basis = m; scull.keyframe_insert('location', frame=f); scull.keyframe_insert('rotation_euler', frame=f)

# ------------------------------------------------------------------ performance timelines
TELEPORTS = [22.63, 30.33, 57.53]


def mover_keys(ch, fn, step=1, sigma=2.0):
    mv = ch['mover']; mv.rotation_mode = 'XYZ'
    prev = None; fr = list(range(0, NF + 1, step)); V = []
    for f in fr:
        x, y, z, h = fn(f / FPS)
        if prev is not None:
            while h - prev > math.pi: h -= 2 * math.pi
            while h - prev < -math.pi: h += 2 * math.pi
        prev = h; V.append((x, y, z, h))
    V = np.array(V)
    if sigma > 0 and step == 1:                       # remove velocity kinks at path keys; never smooth across a teleport (cut)
        br = [0] + [F(t) for t in TELEPORTS] + [len(fr)]
        rad = int(3 * sigma) + 1; k = np.exp(-0.5 * (np.arange(-rad, rad + 1) / sigma) ** 2); k /= k.sum()
        for a, b in zip(br[:-1], br[1:]):
            seg = V[a:b]; pad = np.concatenate([np.repeat(seg[:1], rad, 0), seg, np.repeat(seg[-1:], rad, 0)])
            V[a:b] = np.stack([np.convolve(pad[:, c], k, 'valid') for c in range(4)], 1)
    for f, (x, y, z, h) in zip(fr, V):
        mv.location = (x, y, z); mv.rotation_euler = (0, 0, h)
        mv.keyframe_insert('location', frame=f); mv.keyframe_insert('rotation_euler', frame=f)


def path(keys, t):
    """keys: [(t, x, y, heading or None)] piecewise smoothstep in position, heading eased separately."""
    if t <= keys[0][0]: k = keys[0]; return k[1], k[2], k[3]
    if t >= keys[-1][0]: k = keys[-1]; return k[1], k[2], k[3]
    for a, b in zip(keys[:-1], keys[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0]); w = u if (len(b) > 4 and b[4] == 'lin') else u * u * (3 - 2 * u)
            x = a[1] + (b[1] - a[1]) * w; y = a[2] + (b[2] - a[2]) * w
            ha, hb = a[3], b[3]
            while hb - ha > math.pi: hb -= 2 * math.pi
            while hb - ha < -math.pi: hb += 2 * math.pi
            uh = u * u * (3 - 2 * u)
            return x, y, ha + (hb - ha) * uh


K0 = (0.0, 1.0); K1 = (0.5, -3.7); K2 = (0.95, -6.55); M1 = (1.15, -8.0); CAMP = SP['camp']
H_SEA = 0.0                                          # facing -Y = the sea
h_KM = heading_to(K1, M1); h_MK = heading_to(M1, K1); h_judges = heading_to(M1, (CAMP[0], CAMP[1]))
h_K2M = heading_to(K2, M1)

KOJ_PATH = [(0, -1.7, 1.25, math.radians(90)), (2.8, 1.7, 1.25, math.radians(90), 'lin'), (3.5, 1.9, 1.2, math.radians(-90)),
            (6.5, -1.5, 1.15, math.radians(-90), 'lin'), (7.3, -1.2, 1.0, H_SEA), (24.9, -1.2, 1.0, H_SEA),
            (26.8, K1[0], K1[1], h_KM, 'lin'), (38.25, K1[0], K1[1], h_KM), (39.55, K2[0] - 0.2, K2[1] + 0.35, h_K2M, 'lin'), (40.4, K2[0], K2[1], h_K2M),
            (51.6, K2[0], K2[1], h_K2M)]


def koj_fn(t):
    x, y, h = path(KOJ_PATH, t)
    return x, y, ground(x, y), h


def mus_fn(t):
    if t < T_OUT:
        return in_boat(SEAT_MUS, t)
    if t < T_BACK_IN_BOAT:
        P = [(T_OUT, 2.0, -10.25, heading_to((2.0, -10.25), M1)), (32.35, M1[0], M1[1], h_MK, 'lin'), (53.6, M1[0], M1[1], h_MK),
             (54.1, M1[0], M1[1], h_judges), (55.3, M1[0], M1[1], h_judges), (55.9, M1[0], M1[1] - 0.1, heading_to(M1, (2.4, -10.6))),
             (57.53, 1.85, -9.9, heading_to(M1, (2.4, -10.6)), 'lin')]
        x, y, h = path(P, t); return x, y, ground(x, y), h
    return in_boat(SEAT_MUS, t)


def bm_fn(t):
    x, y, z, h = in_boat(STERN_BM, t)
    return x, y, z, h


mover_keys(K, koj_fn); mover_keys(M_, mus_fn); mover_keys(BM, bm_fn)
stools = SP['stools']
for name, p, h in [('JUDGE_A', stools[0], None), ('JUDGE_B', stools[1], None), ('ATTEND_A', (CAMP[0] - 4.2, CAMP[1] - 2.9), None), ('ATTEND_B', (CAMP[0] + 4.3, CAMP[1] - 2.7), None)]:
    hh = heading_to(p, (0.9, -6.5))
    mover_keys(CHARS[name], (lambda p=p, hh=hh: (lambda t: (p[0], p[1], ground(p[0], p[1]), hh)))(), step=30)


def ext_bow(ch, t0, t1, deg=38):
    names = maps.SPINE[ch['kind']]
    def fn(f):
        t = f / FPS; w = ss(t0, t0 + 0.45, t) * (1 - ss(t1 - 0.45, t1, t))
        a = math.radians(deg) * w / 3
        return {n: Quaternion((1, 0, 0), a) for n in names}
    return fn


def mus_extra(f):
    """Musashi: bow to the judges (54.1-55.3 s) + keep the torso upright while kneeling in the boat (whittling at lap height:
    the library haori tears when the spine folds as far as Fixing_Kneeling does)."""
    t = f / FPS; out = ext_bow(M_, 54.1, 55.3)(f)
    kneel = (1 - ss(24.6, 25.2, t)) + ss(57.4, 57.6, t)
    if kneel > 0:
        a = math.radians(-13) * kneel
        for n in maps.SPINE['ronin']:
            out[n] = out[n] @ Quaternion((1, 0, 0), a)
        out['neck.x'] = Quaternion((1, 0, 0), math.radians(14) * kneel)
    return out


def build(ch, segs, step=1, extra=None):
    _ex = extra
    extra = (lambda f: (_ex(f) or {})) if _ex else None
    tl = R.Timeline(CLIPS)
    for s in segs:
        clip, t0, t1 = s[:3]; kw = s[3] if len(s) > 3 else {}
        tl.add(clip, F(t0), F(t1), **kw)
    rt = retarget_for(ch)
    ad = ch['rig'].animation_data
    if ad and ad.action:
        old = ad.action; ad.action = None; bpy.data.actions.remove(old)
    breaks = [F(s[1]) for s in segs if len(s) > 3 and s[3].get('blend', 6) <= 1]
    R.bake(ch['rig'], rt, tl, 0, NF, extra_fn=extra, step=step, breaks=breaks)


L = dict(loop=True)
def koj_segs(t_hit=50.62):
    return [('Walk_Loop', 0, 2.8, dict(loop=True, speed=1.0)), ('Idle_Loop', 2.8, 3.6, dict(loop=True, blend=8)), ('Walk_Loop', 3.6, 6.5, dict(loop=True, blend=8)),
          ('Idle_Loop', 6.5, 7.4, dict(loop=True, blend=8)), ('Idle_FoldArms_Loop', 7.4, 23.6, dict(loop=True, blend=14)),
          ('Idle_No_Loop', 23.6, 25.0, dict(loop=True, speed=1.5, blend=8)), ('Walk_Loop', 25.0, 26.8, dict(loop=True, speed=1.25, blend=6)),
          ('Idle_Loop', 26.8, 27.6, dict(loop=True, blend=6)), ('Sword_Idle', 27.6, 28.45, dict(loop=True, blend=8)),
          ('OverhandThrow_L', 28.45, 29.6, dict(speed=1.0, blend=4)), ('Sword_Idle', 29.6, 38.2, dict(loop=True, blend=8)),
          ('Sword_Dash', 38.2, 39.5, dict(speed=1.0, blend=4)), ('Sword_Idle', 39.5, 40.7, dict(loop=True, blend=5)),
          ('Sword_Regular_A', 40.7, 41.6, dict(speed=0.55, blend=3)), ('Sword_Idle', 41.6, t_hit - 0.05, dict(loop=True, speed=0.7, blend=14)),
          ('Hit_Head', t_hit - 0.05, t_hit + 1.1, dict(speed=0.6, blend=2)), ('Death01', t_hit + 1.1, 61.4, dict(speed=0.85, blend=5))]


build(K, koj_segs())
build(M_, [('Fixing_Kneeling', 0, 25.0, dict(start=14, speed=0.9, pingpong=(14, 84))), ('Fixing_Kneeling', 25.0, 26.5, dict(start=92, speed=1.0, blend=6)),
           ('Idle_Loop', 26.5, T_OUT, dict(loop=True, blend=10)), ('Walk_Loop', T_OUT, 32.35, dict(loop=True, speed=0.75, blend=4)),
           ('Idle_Talking_Loop', 32.35, 37.2, dict(loop=True, blend=10)), ('Sword_Idle', 37.2, 45.97, dict(loop=True, speed=0.5, blend=20)),
           ('Sword_Regular_C', 45.97, 50.1, dict(start=10, speed=0.016, blend=24)), ('Sword_Regular_C', 50.1, 51.2, dict(start=10.4, speed=0.85, blend=3)),
           ('Idle_Loop', 51.2, 54.0, dict(loop=True, blend=24)), ('Yes', 54.0, 55.4, dict(speed=1.0, blend=8)), ('Idle_Loop', 55.4, 55.9, dict(loop=True, blend=6)),
           ('Walk_Loop', 55.9, T_BACK_IN_BOAT, dict(loop=True, speed=0.8, blend=6)), ('Fixing_Kneeling', T_BACK_IN_BOAT, 61.4, dict(start=20, speed=0.5, pingpong=(14, 40), blend=1))],
      extra=mus_extra)
build(BM, [('Push_Loop', 0, 24.3, dict(loop=True, speed=65 / 66)), ('Idle_Loop', 24.3, 57.4, dict(loop=True, blend=12)), ('Push_Loop', 57.4, 61.4, dict(loop=True, blend=10))], step=2)
build(CHARS['JUDGE_A'], [('Sitting_Idle_Loop', 0, 61.4, dict(loop=True))], step=3)
build(CHARS['JUDGE_B'], [('Sitting_Idle_Loop', 0, 61.4, dict(loop=True, start=17))], step=3)
build(CHARS['ATTEND_A'], [('Idle_Loop', 0, 61.4, dict(loop=True, start=5))], step=3)
build(CHARS['ATTEND_B'], [('Idle_FoldArms_Loop', 0, 61.4, dict(loop=True, start=20))], step=3)

# ------------------------------------------------------------------ data-driven grips: orient each hand prop from a reference pose of the clip
def tail_world(ch, bone, f):
    sc.frame_set(f); rig = ch['rig']; pb = rig.pose.bones[bone]
    return rig.matrix_world @ pb.matrix @ Matrix.Translation((0, rig.data.bones[bone].length, 0))


def regrip(prop, ch, bone, side, f_ref, facing_h, elev_deg, along, side_deg=0.0, roll_deg=0.0):
    """Put the prop handle in the fist (grip point from the rest-pose hand geometry) and point the blade along the character's facing
    direction raised by elev_deg (and turned by side_deg) at reference frame f_ref; bone-relative, so it follows the hand afterwards."""
    rig = ch['rig']
    g_rest = grip_matrix(ch, side, along=0.0).translation
    H_rest = rig.matrix_world @ rig.data.bones[bone].matrix_local @ Matrix.Translation((0, rig.data.bones[bone].length, 0))
    g_local = H_rest.inverted() @ g_rest
    Hw = tail_world(ch, bone, f_ref)
    g_world = Hw @ g_local
    hh = facing_h + math.radians(side_deg)
    fwd = Vector((math.sin(hh), -math.cos(hh), 0.0)); up = Vector((0, 0, 1))
    d = (fwd * math.cos(math.radians(elev_deg)) + up * math.sin(math.radians(elev_deg))).normalized()
    q = Vector((0, 0, 1)).rotation_difference(d) @ Quaternion((0, 0, 1), math.radians(roll_deg))
    Mw = Matrix.Translation(g_world - d * along) @ q.to_matrix().to_4x4()
    sc0 = prop.scale.copy()
    prop.matrix_basis = Hw.inverted() @ Mw
    prop.scale = sc0


regrip(kat_hand, K, 'RightHand', 'r', F(33.0), h_KM, 32, along=0.20)
regrip(bok_hand, M_, 'hand.r', 'r', F(39.0), h_MK, 38, along=0.15)
regrip(knife_hand, M_, 'hand.r', 'r', F(10.0), mus_fn(10.0)[3], -20, along=0.06, side_deg=-55)
regrip(oar_boat, M_, 'hand.l', 'l', F(10.0), mus_fn(10.0)[3], 6, along=0.75, side_deg=60)
Hg = tail_world(K, 'LeftHand', F(T_GRAB_SAYA)); Sg = saya_hip.matrix_world.copy()
sc.frame_set(F(T_GRAB_SAYA)); Sg = saya_hip.matrix_world.copy()
s0 = saya_hand.scale.copy(); saya_hand.parent = K['rig']; saya_hand.parent_type = 'BONE'; saya_hand.parent_bone = 'LeftHand'
saya_hand.matrix_parent_inverse = Matrix.Identity(4); saya_hand.matrix_basis = Hg.inverted() @ Sg; saya_hand.scale = s0

# ------------------------------------------------------------------ choreography fit: the blade must skim Musashi's brow, the oar must land on Kojiro's helmet
def unscaled(m):
    l, r, _ = m.decompose(); return Matrix.LocRotScale(l, r, Vector((1, 1, 1)))


def pts_blade(prop, L, f, a0=0.45):
    sc.frame_set(int(f), subframe=f - int(f)); m = unscaled(prop.matrix_world)
    return np.array([list(m @ Vector((0, 0, L * u))) for u in np.linspace(a0, 1.0, 12)])


def seg_dist(P, q):
    return np.min(np.linalg.norm(P - q[None, :], axis=1))


band.hide_viewport = False                    # hidden objects are not evaluated by the depsgraph
bv = np.array([list(v.co) for v in band.data.vertices])
def brow(f):
    sc.frame_set(int(f), subframe=f - int(f)); m = unscaled(band.matrix_world); W = np.array([list(m @ Vector(v)) for v in bv]); c = W.mean(0)
    kx, ky = koj_fn(f / FPS)[:2]; d = np.array([kx - c[0], ky - c[1], 0.0]); d /= np.linalg.norm(d) + 1e-9
    return W[np.argmax((W - c) @ d)], c


win = list(np.arange(F(40.6), F(41.5) + 0.01, 0.25))
BL = np.array([pts_blade(kat_hand, 1.30, f) for f in win]); BR = [brow(f) for f in win]
FR = np.array([b[0] for b in BR]); CT = np.array([b[1] for b in BR])
KP = np.array([koj_fn(f / FPS)[:2] + (0.0,) for f in win])
print('FITDBG KP', KP[0], 'CT', CT[0], 'FR', FR[0], 'BL0', BL[0][0], BL[0][-1], 'n', len(win))
best = None
for dh in np.radians(np.arange(-50, 51, 5)):
    c, s_ = math.cos(dh), math.sin(dh); Rz = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])
    base = np.einsum('ij,fpj->fpi', Rz, BL - KP[:, None, :]) + KP[:, None, :]
    for dx in np.arange(-1.3, 1.31, 0.1):
        for dy in np.arange(-1.3, 1.31, 0.1):
            d = np.array([dx, dy, 0.0]); Q = base + d
            kpos = np.array(K2) + d[:2]
            if np.hypot(*(kpos - np.array(M1))) < 0.9: continue
            dc = np.min(np.linalg.norm(Q - CT[:, None, :], axis=2), axis=1)
            if dc.min() < 0.12: continue
            dfr = np.min(np.linalg.norm(Q - FR[:, None, :], axis=2), axis=1)
            i = int(np.argmin(dfr)); mn = dfr[i]
            if mn < 0.09:
                cost = abs(mn - 0.05) * 10 + math.hypot(dx, dy) + abs(dh)
                if best is None or cost < best[0]: best = (cost, dx, dy, dh, win[i], mn)
print('SLASH FIT', best)
if best:
    _, dx, dy, dh, fcut, mn = best
    T_CUT = round(fcut) / FPS
    # rotate Kojiro about his own position (heading +dh) and move him by (dx, dy) from the charge onwards
    KOJ_PATH[:] = [k if k[0] < 39.5 else (k[0], k[1] + dx, k[2] + dy, k[3] + dh) + tuple(k[4:]) for k in KOJ_PATH]
    K['mover'].animation_data_clear(); mover_keys(K, koj_fn)
vis_keys(band, [(0, T_CUT)])
for h in halves: vis_keys(h, [(T_CUT, 99)])

# Musashi's blow: shift Musashi (from 45.97 s, a cut) so the oar tip lands on the top of Kojiro's helmet at the impact frame
win2 = list(np.arange(F(50.2), F(51.0) + 0.01, 0.25))
OB = np.array([pts_blade(bok_hand, 1.30, f, a0=0.7) for f in win2])
def helmet(f):
    sc.frame_set(int(f), subframe=f - int(f)); rig = K['rig']; pb = rig.pose.bones['Head']
    m = rig.matrix_world @ pb.matrix; y = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
    return np.array(list(m.translation + y * 0.24))
HM = np.array([helmet(f) for f in win2])
MP = np.array([mus_fn(f / FPS)[:2] + (0.0,) for f in win2])
kfin = np.array(koj_fn(50.5)[:2])
print('FITDBG2 OB', OB[0][0], OB[0][-1], OB[len(OB)//2][-1], 'HM', HM[0], HM[-1], 'MP', MP[0], 'kfin', kfin, 'raw min', np.min(np.linalg.norm(OB - HM[:, None, :], axis=2)))
best2 = None
for dh in np.radians(np.arange(-40, 41, 5)):
    c, s_ = math.cos(dh), math.sin(dh); Rz = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])
    base = np.einsum('ij,fpj->fpi', Rz, OB - MP[:, None, :]) + MP[:, None, :]
    for dx in np.arange(-1.2, 1.21, 0.1):
        for dy in np.arange(-1.2, 1.21, 0.1):
            d = np.array([dx, dy, 0.0]); Q = base + d
            if np.hypot(*(np.array(M1) + d[:2] - kfin)) < 0.9: continue
            dd = np.min(np.linalg.norm(Q - HM[:, None, :], axis=2), axis=1)
            hit = np.where(dd < 0.10)[0]
            if len(hit):
                i = int(hit[0]); cost = math.hypot(dx, dy) + abs(dh) * 0.8
                if best2 is None or cost < best2[0]: best2 = (cost, dx, dy, dh, win2[i], dd[i])
print('STRIKE FIT', best2)
if best2:
    _, dx2, dy2, dh2, fhit, _ = best2
    T_HIT = round(fhit) / FPS
    _mus_fn0 = mus_fn
    def mus_fn(t, _f=_mus_fn0, dx2=dx2, dy2=dy2, dh2=dh2):
        x, y, z, h = _f(t)
        if 45.97 <= t < 53.6:
            x += dx2; y += dy2; z = ground(x, y); h += dh2
        elif 53.6 <= t < T_BACK_IN_BOAT:
            w = 1 - ss(53.6, 55.9, t); x += dx2 * w; y += dy2 * w; z = ground(x, y); h += dh2 * (1 - ss(53.6, 54.1, t))
        return x, y, z, h
    M_['mover'].animation_data_clear(); mover_keys(M_, mus_fn)
    if abs(T_HIT - 50.62) > 0.04:
        build(K, koj_segs(T_HIT))
json.dump(dict(T_CUT=T_CUT, T_HIT=T_HIT, slash=best, strike=best2), open(os.path.join(OUT, 'beats.json'), 'w'))

# ------------------------------------------------------------------ the draw (S11): right hand to the hilt at the left hip, then up
# The library has no draw clip. Solve (Nelder-Mead) additive rotations of RightArm/RightForeArm that put the right hand on the hilt
# at the grab frame, then ramp them in/out on top of the baked clip (re-bake Kojiro with these offsets). Deterministic, no IK solver.
from scipy.optimize import minimize
T_GRAB0, T_GRAB1, T_UP = 27.12, 27.36, 27.8


def solve_grab():
    rig = K['rig']; f = F(T_DRAW); hilt_hip.hide_viewport = False; sc.frame_set(f); bpy.context.view_layer.update()
    arm, fore = rig.pose.bones['RightArm'], rig.pose.bones['RightForeArm']
    q_arm0, q_fore0 = arm.rotation_quaternion.copy(), fore.rotation_quaternion.copy()
    target = unscaled(hilt_hip.matrix_world).translation.copy()
    act = rig.animation_data.action; slot = getattr(rig.animation_data, 'action_slot', None)
    rig.animation_data.action = None                                       # freeze the pose so we can edit it
    def hand_at(x):
        arm.rotation_quaternion = q_arm0 @ Euler((x[0], x[1], x[2]), 'XYZ').to_quaternion()
        fore.rotation_quaternion = q_fore0 @ Euler((x[3], 0, 0), 'XYZ').to_quaternion()
        bpy.context.view_layer.update()
        return rig.matrix_world @ rig.pose.bones['RightHand'].head
    obj = lambda x: (hand_at(x) - target).length + 0.02 * float(np.sum(np.square(x)))
    best = None
    for x0 in ([0, 0, 0, 0], [0.6, 0, -0.6, -0.6], [-0.6, 0, 0.6, -0.6], [0.3, 0.5, -0.3, -1.0]):
        r = minimize(obj, np.array(x0, float), method='Nelder-Mead', options=dict(maxiter=400, xatol=1e-3, fatol=1e-4))
        if best is None or r.fun < best.fun: best = r
    d = (hand_at(best.x) - target).length
    rig.animation_data.action = act
    if slot is not None: rig.animation_data.action_slot = slot
    print('DRAW SOLVE', [round(v, 3) for v in best.x], 'hand-hilt', round(d, 3))
    return best.x


xg = solve_grab()


def koj_extra(f):
    t = f / FPS
    w = ss(26.9, T_GRAB0, t) * (1 - ss(T_GRAB1, T_UP, t))
    if w <= 0: return None
    return {'RightArm': Euler((xg[0] * w, xg[1] * w, xg[2] * w), 'XYZ').to_quaternion(), 'RightForeArm': Euler((xg[3] * w, 0, 0), 'XYZ').to_quaternion()}


build(K, koj_segs(T_HIT), extra=koj_extra)

# drawn blade: starts along the scabbard axis at the grab, swings up into the fighting grip while the hand rises
kat_draw = kat_hand.copy(); kat_draw.name = 'KOJ_KATANA_DRAW'; sc.collection.objects.link(kat_draw)
kat_draw.parent = None; kat_draw.animation_data_clear(); kat_draw.rotation_mode = 'QUATERNION'
saya_hip.hide_viewport = False; hilt_hip.hide_viewport = False
T_SWAP = T_UP + 0.1
for f in range(F(T_DRAW) - 1, F(T_SWAP) + 2):
    t = f / FPS; sc.frame_set(f)
    Mh = unscaled(kat_hand.matrix_world); grip = Mh @ Vector((0, 0, 0.20))
    rig = K['rig']; hb = rig.pose.bones['Hips']
    Rh = rig.matrix_world.to_3x3() @ hb.matrix.to_3x3() @ rig.data.bones['Hips'].matrix_local.to_3x3().inverted()
    D_rest = Vector((0.304 - 0.079, 0.304 + 0.312, 0.61 - 1.124)).normalized()      # sword axis hilt -> tip in the rest pose
    ax = (Rh @ -D_rest).normalized()                                  # blade leaving the scabbard mouth: forward-up along the axis
    q0 = Vector((0, 0, 1)).rotation_difference(ax)
    q1 = Mh.to_quaternion()
    if q0.dot(q1) < 0: q0 = -q0
    q = q0.slerp(q1, ss(T_DRAW, T_SWAP, t))
    slide = (1 - ss(T_DRAW, T_DRAW + 0.22, t)) * 0.80                 # first 0.22 s: the blade slides out of the scabbard mouth
    kat_draw.rotation_quaternion = q; kat_draw.location = grip - q @ Vector((0, 0, 0.20)) - ax * slide; kat_draw.scale = (1, 1, 1)
    kat_draw.keyframe_insert('location', frame=f); kat_draw.keyframe_insert('rotation_quaternion', frame=f)
vis_keys(kat_draw, [(T_DRAW, T_SWAP)])
kat_hand.animation_data_clear(); vis_keys(kat_hand, [(T_SWAP, 99)])

# ------------------------------------------------------------------ world-space prop flights (need the evaluated poses)
def world_of(o, f):
    sc.frame_set(f); return o.matrix_world.copy()


def fly(o, m0, t0, t1, p1, spin, land_z=None, bob_after=True):
    """Ballistic-ish flight from matrix m0 at t0 to position p1 at t1, then float/rest."""
    o.parent = None; o.rotation_mode = 'QUATERNION'
    l0, r0, s0 = m0.decompose()
    for f in range(F(t0) - 1, NF + 1):
        t = f / FPS; u = min(1.0, max(0.0, (t - t0) / (t1 - t0)))
        p = l0.lerp(Vector(p1), u); p.z += 4.0 * u * (1 - u) * (0.9 if spin else 0.25)
        q = r0 @ Quaternion(Vector(spin or (1, 0, 0)).normalized(), (spin and 9.0 or 1.2) * u)
        if t > t1 and bob_after:
            p = Vector(p1); p.z = (land_z if land_z is not None else p1[2]) + 0.015 * math.sin(t * 2.1)
            q = r0 @ Quaternion(Vector(spin or (1, 0, 0)).normalized(), (spin and 9.0 or 1.2)) @ Quaternion((0, 0, 1), 0.08 * (t - t1))
        o.location = p; o.rotation_quaternion = q; o.scale = s0 if t >= t0 else Vector((1e-4,) * 3)
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)


for o in (K['rig'], M_['rig']):
    pass
mh = world_of(saya_hand, F(T_THROW_REL))
saya_fly.animation_data_clear(); fly(saya_fly, mh, T_THROW_REL, T_THROW_REL + 0.85, (-2.6, -8.9, -0.02), (0.3, 1, 0.2), land_z=-0.03)
vis_keys(saya_fly, [(T_THROW_REL, 99)])
for h, side in zip(halves, (1, -1)):
    m0 = world_of(band, F(T_CUT))
    hb = Matrix.Translation(h.matrix_basis.translation)   # unparented, so basis = rest placement (matrix_world is stale while hidden)
    rest_head = M_['rig'].data.bones['head.x'].matrix_local          # rest in rig space (the halves were built with the rig at identity)
    sc.frame_set(F(T_CUT)); pb = M_['rig'].pose.bones['head.x']; head_now = M_['rig'].matrix_world @ pb.matrix
    m_now = unscaled(head_now @ rest_head.inverted() @ hb)
    gx, gy = m_now.translation.x + side * 0.42, m_now.translation.y + 0.5
    h.animation_data_clear(); fly(h, m_now, T_CUT, T_CUT + 2.6, (gx, gy, max(ground(gx, gy), -0.0) + 0.004), None, land_z=max(ground(gx, gy), 0.0) + 0.004)
    vis_keys(h, [(T_CUT, 99)])

for ch in CHARS.values():
    for o in ch['objs']:
        if o.type == 'MESH': o.hide_viewport = False

bpy.data.objects.remove(src, do_unlink=True)
# ------------------------------------------------------------------ previews (Cycles, quick) and export
if PREVIEW:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'actors.blend'))
    print('PREVIEW blend saved')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'actors.blend'))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'actors_tmp.glb'), export_format='GLB', export_animations=True, export_animation_mode='ACTIONS',
                          export_force_sampling=True, export_frame_range=False, export_image_format='JPEG', export_jpeg_quality=88,
                          export_lights=False, export_cameras=False, export_skins=True, export_def_bones=False, export_optimize_animation_size=True,
                          export_anim_slide_to_zero=False, export_bake_animation=False)
os.replace(os.path.join(OUT, 'actors_tmp.glb'), os.path.join(OUT, 'actors.glb'))     # atomic: a running render may be reading it
print('EXPORT', os.path.getsize(os.path.join(OUT, 'actors.glb')) // 1024, 'KB')

# ------------------------------------------------------------------ tracks for camera staging (shots.py)
trk = dict(fps=FPS, boat=[], mus=[], koj=[], bm=[])
for f in range(0, NF + 1):
    t = f / FPS; m = boat_matrix(t); l, r, _ = m.decompose()
    trk['boat'].append([round(l.x, 3), round(l.y, 3), round(l.z, 3), round(r.to_euler('ZXY').z, 4)])
    trk['mus'].append([round(v, 3) for v in mus_fn(t)]); trk['koj'].append([round(v, 3) for v in koj_fn(t)]); trk['bm'].append([round(v, 3) for v in bm_fn(t)])
json.dump(trk, open(os.path.join(OUT, 'tracks.json'), 'w'))
print('TRACKS saved')
