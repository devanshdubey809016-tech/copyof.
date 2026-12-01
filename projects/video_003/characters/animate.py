"""video_003 performance: library characters (prepared by prep_chars.py) + Quaternius UAL clips retargeted on ONE global timeline,
props (katana draw, scabbard throw, carved oar, knife, headband cut), boat path; export actors.glb for the glTF hybrid renderer.

  python3 animate.py CHARDIR SETDIR OUTDIR [--preview f1,f2,...]
Frames are 0-based at 30 fps: frame = seconds * 30 (the voiceover is the timing authority)."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'set'))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'production_engine', 'animation'))
import rig_tools as R
import maps
import terrain as TR
import contact_solver as CS
from mathutils.bvhtree import BVHTree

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


# composite clips for seated performances in the boat (Sitting_Idle_Loop slouches back ~35 deg against a chair back that is not there)
LOWER = {'pelvis', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'foot_l', 'foot_r', 'ball_l', 'ball_r'}


def composite(lower, upper):
    A_, B_ = CLIPS[lower], CLIPS[upper]; n = B_['frames']
    return dict(rot={b: ([A_['rot'][b][i % A_['frames']] for i in range(n)] if b in LOWER else B_['rot'][b]) for b in A_['rot']},
                pelvis=[A_['pelvis'][i % A_['frames']] for i in range(n)], frames=n, f0=B_['f0'])


CLIPS['Row_Sit'] = composite('Sitting_Idle_Loop', 'Idle_Loop')            # seated, upright upper body (torso edited per stroke)
CLIPS['Carve_Sit'] = composite('Sitting_Idle_Loop', 'Fixing_Kneeling')     # seated on a thwart, hands working on the lap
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

# ------------------------------------------------------------------ boat interior, MEASURED (v1 guessed anchors put the boatman inside the
# stern thwart and Musashi 7 cm under the boards). Model space of the grab3d rowboat: bow at -Y, stern (transom) at +Y.
assert BOW == -1, 'the measured interior below assumes the bow at -Y'
_hm = hull.matrix_local.copy()
HBVH = BVHTree.FromPolygons([_hm @ v.co for v in hull.data.vertices], [tuple(p.vertices) for p in hull.data.polygons])
GX = np.arange(-0.72, 0.7201, 0.02); GY = np.arange(-1.84, 1.8401, 0.02)


def _cast_map(z0):
    M = np.full((len(GX), len(GY)), np.nan)
    for i, x in enumerate(GX):
        for j, y in enumerate(GY):
            h = HBVH.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)), 2.0)
            if h[0] is not None and h[1].z > 0.3: M[i, j] = h[0].z            # upward-facing surfaces only
    return M


FLOOR = _cast_map(0.37)                                   # boards / bilge below the thwarts (thwart undersides start at 0.384)
TOPS = _cast_map(1.3)                                     # topmost surface (thwart tops where there is a thwart)
FLOOR_OK = np.isfinite(FLOOR) & (FLOOR < 0.30)
from scipy import ndimage as _ndi
_d, _ix = _ndi.distance_transform_edt(~FLOOR_OK, return_indices=True)           # fill small holes (ribs, board gaps) from the nearest board
_fill = (_d > 0) & (_d <= 6) & np.isfinite(TOPS)
FLOOR = np.where(_fill, FLOOR[_ix[0], _ix[1]], FLOOR); FLOOR_OK = FLOOR_OK | _fill


def floor_at(xl, yl):
    """Boat-local floor height under (xl, yl); NaN outside the open interior."""
    i = np.clip(np.round((np.asarray(xl) + 0.72) / 0.02).astype(int), 0, len(GX) - 1)
    j = np.clip(np.round((np.asarray(yl) + 1.84) / 0.02).astype(int), 0, len(GY) - 1)
    return np.where(FLOOR_OK[i, j], FLOOR[i, j], np.nan)


def floor_ik(x, y):
    v = float(floor_at(x, y)); return v if np.isfinite(v) else float(np.nanmedian(FLOOR[FLOOR_OK]))


_th = [(GY[j], TOPS[len(GX) // 2, j]) for j in range(len(GY)) if np.isfinite(TOPS[len(GX) // 2, j]) and 0.40 < TOPS[len(GX) // 2, j] < 0.47 and -0.3 < GY[j] < 0.5]
THWART_Y = float(np.mean([y for y, _ in _th])); THWART_TOP = float(np.max([z for _, z in _th])); THWART_HALF = (max(y for y, _ in _th) - min(y for y, _ in _th)) / 2 + 0.01
print('MEASURED middle thwart y', round(THWART_Y, 3), 'top', round(THWART_TOP, 3), 'half depth', round(THWART_HALF, 3),
      'floor amidships', round(float(floor_at(0.0, -0.4)), 3))
_tb = [(GY[j], TOPS[len(GX) // 2, j]) for j in range(len(GY)) if np.isfinite(TOPS[len(GX) // 2, j]) and 0.44 < TOPS[len(GX) // 2, j] < 0.52 and -1.2 < GY[j] < -0.6]
BOW_THWART_Y = float(np.mean([y for y, _ in _tb])); BOW_THWART_TOP = float(np.max([z for _, z in _tb])); BOW_THWART_HALF = (max(y for y, _ in _tb) - min(y for y, _ in _tb)) / 2 + 0.01
print('MEASURED bow thwart y', round(BOW_THWART_Y, 3), 'top', round(BOW_THWART_TOP, 3), 'half depth', round(BOW_THWART_HALF, 3))
LOCKS = {1: oar_p.matrix_local.translation.copy(), -1: oar_s.matrix_local.translation.copy()}     # oarlock pivots (model oars sit in them)
print('oarlocks', {k: tuple(round(c, 3) for c in v) for k, v in LOCKS.items()})
HULL_FIELD = CS.MeshField(hull)
WATER_LOCAL = DRAFT                                       # sea level in boat space while afloat

# Musashi sits on the bow thwart facing the boatman's back, carving on his lap (the one-knee kneel of v1 needs ~1 m of floor; the
# bow bay is 0.7 m and narrows); he stands up in front of it before stepping out. The boatman sits on the middle thwart facing the
# stern and rows with both oars in their locks. Exact x/y/z are solved below (seat + support + overlap tests).
MUS_SEAT = dict(x=0.0, y=BOW_THWART_Y, z=BOW_THWART_TOP - 0.25, dh=0.0)
MUS_STAND_Y = BOW_THWART_Y + BOW_THWART_HALF + 0.30
BM_SEAT = dict(x=0.0, y=THWART_Y, z=THWART_TOP + 0.08)


def in_boat(local, t, face_bow=True):
    m = boat_matrix(t); p = m @ local
    _, rot, _ = m.decompose(); yaw = rot.to_euler('ZXY').z
    hd = yaw + (math.pi if BOW > 0 else 0) + (0 if face_bow else math.pi)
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
row_oar = {1: norm_prop([oar_p], 'ROW_OAR_R')}          # the boatman's pair (port/starboard copies of the model oar)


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
row_oar[-1] = copy_obj(row_oar[1], 'ROW_OAR_L'); row_oar[-1].data = row_oar[1].data
saya_hand = copy_obj(saya_hip, 'KOJ_SAYA_HAND'); saya_fly = copy_obj(saya_hip, 'KOJ_SAYA_FLY')
saya_fly.parent = None
band = [o for o in M_['objs'] if o.name.endswith('MUS_HEADBAND')][0]
halves = [o for o in M_['objs'] if 'BAND_HALF' in o.name]
bok_hand = attach(bokken, M_, 'hand.r', grip_matrix(M_, 'r', along=0.16, tilt=0.0))
knife_hand = attach(knife, M_, 'hand.r', grip_matrix(M_, 'r', along=0.05, tilt=0.0))
oar_boat = attach(oar_spare, M_, 'hand.l', grip_matrix(M_, 'l', along=0.6))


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


MUS_LIFT = {}                                             # solved per-frame floor support while standing in the boat (boat-local z)
T_RISE0, T_RISE1 = 25.0, 26.0


def mus_boat(t):
    w = 0.0                                                          # seated on the bow thwart whenever he is in the boat
    zs = float(np.interp(t * FPS, MUS_LIFT['f'], MUS_LIFT['z'])) if MUS_LIFT else float(floor_at(0.0, MUS_STAND_Y))
    local = Vector((MUS_SEAT['x'], MUS_SEAT['y'] + (MUS_STAND_Y - MUS_SEAT['y']) * w, MUS_SEAT['z'] + (zs - MUS_SEAT['z']) * w))
    x, y, z, h = in_boat(local, t, face_bow=False)
    return x, y, z, h + MUS_SEAT['dh']


def mus_fn(t):
    if t < T_OUT:
        return mus_boat(t)
    if t < T_BACK_IN_BOAT:
        P = [(T_OUT, 1.30, -10.35, heading_to((1.30, -10.35), M1)), (32.35, M1[0], M1[1], h_MK, 'lin'), (53.6, M1[0], M1[1], h_MK),
             (54.1, M1[0], M1[1], h_judges), (55.3, M1[0], M1[1], h_judges), (55.9, M1[0], M1[1] - 0.1, heading_to(M1, (2.4, -10.6))),
             (57.53, 1.35, -10.0, heading_to(M1, (2.4, -10.6)), 'lin')]
        x, y, h = path(P, t); return x, y, ground(x, y), h
    return mus_boat(t)


def bm_fn(t):
    return in_boat(Vector((BM_SEAT['x'], BM_SEAT['y'], BM_SEAT['z'])), t, face_bow=False)     # faces the stern (rowing)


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
    return None


def build(ch, segs, step=1, extra=None, edit=None):
    _ex = extra
    extra = (lambda f: (_ex(f) or {})) if _ex else None
    tl = R.Timeline(CLIPS)
    for s in segs:
        clip, t0, t1 = s[:3]; kw = s[3] if len(s) > 3 else {}
        tl.add(clip, F(t0), F(t1), **kw)
    if edit: tl = R.EditedTimeline(tl, edit)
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
MUS_SEGS = [('Row_Sit', 0, T_OUT, dict(loop=True, start=12)), ('Walk_Loop', T_OUT, 32.35, dict(loop=True, speed=0.75, blend=1)),
           ('Idle_Talking_Loop', 32.35, 37.2, dict(loop=True, blend=10)), ('Sword_Idle', 37.2, 50.9, dict(loop=True, speed=0.5, blend=20)),
           # the blow is staged on top of the guard stance (arms solved onto a designed overhead chop, torso leans into it); the library
           # strike clip crouches to 0.85 m shoulder height, from where no blow can come down onto a helmet
           ('Idle_Loop', 50.9, 54.0, dict(loop=True, blend=22)),   # follow-through cut short: the deep lunge tore the hakama (edge-stretch gate) ('Idle_Loop', 54.0, 55.4, dict(loop=True, start=20, blend=8)), ('Idle_Loop', 55.4, 55.9, dict(loop=True, blend=6)),
           ('Walk_Loop', 55.9, T_BACK_IN_BOAT, dict(loop=True, speed=0.8, blend=6)), ('Row_Sit', T_BACK_IN_BOAT, 61.4, dict(loop=True, start=30, blend=1))]
build(M_, MUS_SEGS, extra=mus_extra)
# ------------------------------------------------------------------ the boatman rows: seated on the middle thwart, both oars in their locks
# v1 had him standing inside the stern thwart miming Push_Loop beside an unattached scull. Now: Sitting_Idle_Loop + spine lean synced to
# the stroke, legs and arms solved (analytic 2-bone IK applied to the SOURCE pose, so split ARP limb segments follow) so the feet rest on
# the boards and both fists hold the oar handles on a real rowing path; the oars are then driven by the fists through the oarlocks.
ROW_T = 2.3; TH_C, TH_F = math.radians(30), math.radians(-16); HZ_DRIVE, HZ_REC = 0.24, 0.19; R_IN = 0.52
TH_REST, HZ_REST = math.radians(22), 0.25


def row_state(t):
    """(theta, hand height above the lock, blade-in weight, spine lean from vertical) of the stroke; at rest with blades up
    while the boat is grounded."""
    ph = ((t + 0.3) % ROW_T) / ROW_T
    if ph < 0.40:
        u = ph / 0.40; th = TH_C + (TH_F - TH_C) * u * u * (3 - 2 * u)
    else:
        u = (ph - 0.40) / 0.60; th = TH_F + (TH_C - TH_F) * u * u * (3 - 2 * u)
    sh = (ph + 0.07) % 1.0; b = ss(0.0, 0.07, sh) * (1 - ss(0.43, 0.51, sh))
    hz = HZ_REC + (HZ_DRIVE - HZ_REC) * b
    w = min(1.0, max(0.0, (1 - ss(23.7, 24.4, t)) + ss(57.6, 58.4, t)))
    th = TH_REST + (th - TH_REST) * w; hz = HZ_REST + (hz - HZ_REST) * w; b *= w
    lean = math.radians(-10 + 38 * (th - TH_F) / (TH_C - TH_F))
    return th, hz, b, lean


def handle_local(t, s):
    th, hz, _, _ = row_state(t); L = LOCKS[s]
    return Vector((L.x - s * R_IN * math.cos(th), L.y + R_IN * math.sin(th), L.z + hz))


LEAN_T = (('spine_01.x', 1 / 3), ('spine_02.x', 2 / 3), ('spine_03.x', 1.0), ('shoulder.l', 1.0), ('shoulder.r', 1.0), ('neck.x', 0.55), ('head.x', 0.3))


def lean_edit(f, S, P):
    """Rower torso = the TARGET rest pose (upright, square shoulders) pitched with the stroke; source-space edit, clip torso unused."""
    lean = row_state(f / FPS)[3]
    for t, k in LEAN_T:
        S[rtB.map[t]] = R.src_for_target(rtB, t, Matrix.Rotation(lean * k, 3, 'X') @ rtB.Tr[t])


SEG_SIT = [('Row_Sit', 0, 61.4, dict(loop=True, start=9))]


def skinned_of(ch):
    return [o for o in ch['objs'] if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]


_DOM = {}
def eval_verts(ch, f, bones=None, only=None):
    """World vertices of the character's skinned meshes at frame f (optionally only meshes whose name contains one of `only`, and
    only vertices whose dominant bone is in `bones`)."""
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in skinned_of(ch):
        if only and not any(k in o.name for k in only): continue
        if bones is not None and o.name not in _DOM:
            gn = {g.index: g.name for g in o.vertex_groups}
            _DOM[o.name] = np.array([gn[max(v.groups, key=lambda g: g.weight).group] if len(v.groups) else '' for v in o.data.vertices])
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        X = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', X); X = X.reshape(-1, 3); M = np.array(ev.matrix_world)
        ev.to_mesh_clear(); X = X @ M[:3, :3].T + M[:3, 3]
        if bones is not None and len(X) == len(_DOM[o.name]): X = X[np.isin(_DOM[o.name], bones)]
        out.append(X)
    return np.concatenate(out)


def to_boat(X, t):
    Mi = np.array(boat_matrix(t).inverted()); return X @ Mi[:3, :3].T + Mi[:3, 3]


def show_meshes(ch, on):
    for o in ch['objs']:
        if o.type == 'MESH': o.hide_viewport = not on


rtB = retarget_for(BM)
build(BM, SEG_SIT, edit=lean_edit)
rigB = BM['rig']; PB = rigB.pose.bones; BD = rigB.data.bones
# seat: sit bones on the thwart. Hip joints 2 cm forward of the thwart centre; height from the skin under the hips (+ cloth)
show_meshes(BM, True)
for it in range(2):
    dzs, dys = [], []
    for f in range(0, NF + 1, 45):
        sc.frame_set(f); M = rigB.matrix_world
        hj = to_boat(np.array([list(M @ PB['thigh_twist.l'].head), list(M @ PB['thigh_twist.r'].head)]), f / FPS).mean(0)
        Xl = to_boat(eval_verts(BM, f, only=('_body',)), f / FPS)
        m = (np.hypot(Xl[:, 0] - hj[0], Xl[:, 1] - hj[1]) < 0.15) & (Xl[:, 2] < hj[2])
        dzs.append(THWART_TOP + 0.02 - Xl[m, 2].min()); dys.append(THWART_Y + 0.02 - hj[1])
    dz = min(dzs); dy = float(np.mean(dys))
    BM_SEAT['z'] += dz; BM_SEAT['y'] += dy
    print('ROWER SEAT iter', it, 'dz', round(dz, 3), 'dy', round(dy, 3), '->', {k: round(float(v), 3) for k, v in BM_SEAT.items()})
    BM['mover'].animation_data_clear(); mover_keys(BM, bm_fn)

FING = [f'{fg}_0{k}' for fg in ('index', 'middle', 'ring', 'pinky', 'thumb') for k in (1, 2, 3)]
grip_src = {'r': CLIPS['Sword_Idle'], 'l': mirror_clip(CLIPS['Sword_Idle'])}
REL = {}
for c in ('l', 'r'):
    Sg = grip_src[c]['rot']; Hm = Sg[f'hand_{c}'][0]
    REL[c] = {f'{n}_{c}': Hm.inverted() @ Sg[f'{n}_{c}'][0] for n in FING if f'{n}_{c}' in Sg}
sc.frame_set(0)
ARM = {}
for c in ('l', 'r'):
    hw = rigB.matrix_world @ BD[f'hand.{c}'].matrix_local
    g = grip_matrix(BM, c, along=0.0).translation
    xl = to_boat(np.array([list(rigB.matrix_world @ PB[f'hand.{c}'].head)]), 0.0)[0]
    ARM[c] = dict(side=1 if xl[0] > 0 else -1, g=hw.inverted() @ g,
                  ax=(BD[f'hand.{c}'].matrix_local.to_3x3().inverted() @ (BD[f'index1.{c}'].head_local - BD[f'pinky1.{c}'].head_local)).normalized(),
                  a=(BD[f'forearm_stretch.{c}'].head_local - BD[f'c_arm_twist_offset.{c}'].head_local).length,
                  b=(BD[f'hand.{c}'].head_local - BD[f'forearm_stretch.{c}'].head_local).length,
                  la=(BD[f'leg_stretch.{c}'].head_local - BD[f'thigh_twist.{c}'].head_local).length,
                  lb=(BD[f'foot.{c}'].head_local - BD[f'leg_stretch.{c}'].head_local).length)
print('ROWER hands -> locks', {c: ARM[c]['side'] for c in ARM}, 'arm', round(ARM['l']['a'], 3), round(ARM['l']['b'], 3))
if ARM['l']['side'] == ARM['r']['side']: ARM['r']['side'] = -ARM['l']['side']


def frame3(u, v):
    x = u.normalized(); z = x.cross(v).normalized(); y = z.cross(x); return Matrix((x, y, z)).transposed()


IKS = {}; IK_ERR = []
for f in range(0, NF + 1):
    t = f / FPS; sc.frame_set(f)
    Rm = rigB.matrix_world.to_3x3().normalized(); Rmi = Rm.inverted(); B = boat_matrix(t); B3 = B.to_3x3().normalized()
    face = B3 @ Vector((0, 1, 0)); up = Vector((0, 0, 1)); ed = {}
    for c, A_ in ARM.items():
        s_ = A_['side']; Sh = rigB.matrix_world @ PB[f'c_arm_twist_offset.{c}'].head
        Hd = B @ handle_local(t, s_); Lk = B @ LOCKS[s_]; o = (Lk - Hd).normalized()
        Wu0 = Rm @ PB[f'arm_stretch.{c}'].matrix.to_3x3(); Wf0 = Rm @ PB[f'forearm_stretch.{c}'].matrix.to_3x3(); Wh0 = Rm @ PB[f'hand.{c}'].matrix.to_3x3()
        pole = (B3 @ Vector((s_, 0, 0))) * 0.7 - up * 0.6 - face * 0.4
        sg = 1 if (Wh0 @ A_['ax']).dot(o) >= 0 else -1
        Rh = Wh0; Wr = Hd - Rh @ A_['g']
        for _ in range(4):
            E, We = R.two_bone(Sh, Wr, A_['a'], A_['b'], pole)
            fdir = (We - E).normalized(); fd = (fdir - o * fdir.dot(o)).normalized()
            Rh = frame3(fd, o * sg) @ frame3(Vector((0, 1, 0)), A_['ax']).transposed()
            Wr = Hd - Rh @ A_['g']
        E, We = R.two_bone(Sh, Wr, A_['a'], A_['b'], pole); fdir = (We - E).normalized()
        Wu = R.min_rot(Wu0.col[1].normalized(), (E - Sh).normalized()) @ Wu0
        Wf = R.min_rot(Wf0.col[1].normalized(), fdir) @ Wf0
        IK_ERR.append(((We + Rh @ A_['g']) - Hd).length)
        Shand = R.src_for_target(rtB, f'hand.{c}', Rmi @ Rh)
        ed[f'upperarm_{c}'] = R.src_for_target(rtB, f'arm_stretch.{c}', Rmi @ Wu)
        ed[f'lowerarm_{c}'] = R.src_for_target(rtB, f'forearm_stretch.{c}', Rmi @ Wf)
        ed[f'hand_{c}'] = Shand
        for n, Rel in REL[c].items(): ed[n] = Shand @ Rel
        # legs: ankles on the boards, knees up (the thwart is low), feet keep the clip's flat sole
        Hj = rigB.matrix_world @ PB[f'thigh_twist.{c}'].head
        hl = to_boat(np.array([list(Hj)]), t)[0]
        al = Vector((hl[0] * 1.15, THWART_Y + 0.62, floor_ik(hl[0] * 1.15, THWART_Y + 0.62) + BD[f'foot.{c}'].head_local.z + 0.008))
        K_, Ae = R.two_bone(Hj, B @ al, A_['la'], A_['lb'], face + up * 0.8)
        Wt0 = Rm @ PB[f'thigh_twist.{c}'].matrix.to_3x3(); Wc0 = Rm @ PB[f'leg_stretch.{c}'].matrix.to_3x3()
        ed[f'thigh_{c}'] = R.src_for_target(rtB, f'thigh_twist.{c}', Rmi @ (R.min_rot(Wt0.col[1].normalized(), (K_ - Hj).normalized()) @ Wt0))
        ed[f'calf_{c}'] = R.src_for_target(rtB, f'leg_stretch.{c}', Rmi @ (R.min_rot(Wc0.col[1].normalized(), (Ae - K_).normalized()) @ Wc0))
    IKS[f] = ed
    if f in (0, 40, 400, 900):
        _sl = to_boat(np.array([list(rigB.matrix_world @ PB[f'c_arm_twist_offset.{c}'].head) for c in ('l', 'r')] + [list(rigB.matrix_world @ PB['head.x'].head), list(rigB.matrix_world @ PB['root.x'].head)]), t)
        print('ROWER DBG f', f, 'shoulders/head/hip local', np.round(_sl, 3).tolist(), 'handles', [tuple(round(v, 3) for v in handle_local(t, s_)) for s_ in (-1, 1)], 'lean', round(math.degrees(row_state(t)[3]), 1))
if os.environ.get('STOP') == 'seat0': pass
print('ROWER IK reach error mean', round(float(np.mean(IK_ERR)), 4), 'max', round(float(np.max(IK_ERR)), 4))
build(BM, SEG_SIT, edit=lambda f, S, P: (lean_edit(f, S, P), S.update(IKS.get(f, {}))))
# measured: fist grip point vs the handle target
_e = []
for f in range(0, NF + 1, 10):
    sc.frame_set(f)
    for c, A_ in ARM.items():
        G = rigB.matrix_world @ PB[f'hand.{c}'].matrix @ A_['g']; _e.append((G - boat_matrix(f / FPS) @ handle_local(f / FPS, A_['side'])).length)
print('ROWER grip vs handle path after bake: mean', round(float(np.mean(_e)), 4), 'max', round(float(np.max(_e)), 4))
# ------------------------------------------------------------------ the oars follow the boatman's fists through their oarlocks
# (handle grip in the fist, shaft through the lock pivot; blade squared in the drive, feathered on the recovery)
OAR_G = 0.09
ov = np.array([list(v.co) for v in row_oar[1].data.vertices]); Lo = ov[:, 2].max(); tip = ov[ov[:, 2] > 0.85 * Lo][:, :2]
w_ = np.linalg.eigh(np.cov((tip - tip.mean(0)).T))[1][:, -1]; W_LOC = Vector((w_[0], w_[1], 0)).normalized()   # blade width axis
for c, A_ in ARM.items():
    o = row_oar[A_['side']]; o.parent = None; o.matrix_parent_inverse = Matrix.Identity(4); o.rotation_mode = 'QUATERNION'; o.scale = (1, 1, 1)
    for f in range(0, NF + 1):
        t = f / FPS; sc.frame_set(f)
        G = rigB.matrix_world @ PB[f'hand.{c}'].matrix @ A_['g']; Lk = boat_matrix(t) @ LOCKS[A_['side']]
        d = (Lk - G).normalized(); q = Vector((0, 0, 1)).rotation_difference(d)
        up = Vector((0, 0, 1)); sq = (up - d * up.dot(d)).normalized(); fe = d.cross(up).normalized()
        b = row_state(t)[2]; wd = (sq * b + fe * (1 - b)).normalized()
        w0 = q @ W_LOC; ang = math.atan2(d.dot(w0.cross(wd)), w0.dot(wd))
        q = Quaternion(d, ang) @ q
        o.location = G - q @ Vector((0, 0, OAR_G)); o.rotation_quaternion = q
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)

show_meshes(BM, False)
if os.environ.get('STOP') == 'rower':
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'rower_dbg.blend')); print('STOP rower'); sys.exit(0)
build(CHARS['JUDGE_A'], [('Sitting_Idle_Loop', 0, 61.4, dict(loop=True))], step=3)
build(CHARS['JUDGE_B'], [('Sitting_Idle_Loop', 0, 61.4, dict(loop=True, start=17))], step=3)
build(CHARS['ATTEND_A'], [('Idle_Loop', 0, 61.4, dict(loop=True, start=5))], step=3)
build(CHARS['ATTEND_B'], [('Idle_FoldArms_Loop', 0, 61.4, dict(loop=True, start=20))], step=3)

def ground_lift(ch, frames, only=None):
    show_meshes(ch, True); L = []
    for f in frames:
        X = eval_verts(ch, f, only=only); h = np.asarray(TR.height(X[:, 0], X[:, 1])); L.append(0.004 - float((X[:, 2] - h).min()))
    show_meshes(ch, False); L = np.array(L)
    k = np.exp(-0.5 * (np.arange(-4, 5) / 0.5) ** 2); k /= k.sum()
    return np.maximum(np.convolve(np.r_[L[:4][::-1], L, L[-4:][::-1]], k, 'valid'), L)


# ------------------------------------------------------------------ the judges on their stools, the attendants on the sand
# (v2 contact gate: shoes 14 cm / 6 cm under the sand - the movers had been put at ground height under a chair-sitting clip)
def land_legs(rig, rt, f, fwd, foot_dy=0.40):
    Rm = rig.matrix_world.to_3x3().normalized(); Rmi = Rm.inverted(); P_ = rig.pose.bones; D_ = rig.data.bones; up = Vector((0, 0, 1)); ed = {}
    for c in ('l', 'r'):
        Hj = rig.matrix_world @ P_[f'thigh_twist.{c}'].head; a_ = Hj + fwd * foot_dy
        a_.z = ground(a_.x, a_.y) + D_[f'foot.{c}'].head_local.z + 0.008
        la = (D_[f'leg_stretch.{c}'].head_local - D_[f'thigh_twist.{c}'].head_local).length; lb = (D_[f'foot.{c}'].head_local - D_[f'leg_stretch.{c}'].head_local).length
        K_, Ae = R.two_bone(Hj, a_, la, lb, fwd + up * 0.8)
        Wt0 = Rm @ P_[f'thigh_twist.{c}'].matrix.to_3x3(); Wc0 = Rm @ P_[f'leg_stretch.{c}'].matrix.to_3x3()
        ed[f'thigh_{c}'] = R.src_for_target(rt, f'thigh_twist.{c}', Rmi @ (R.min_rot(Wt0.col[1].normalized(), (K_ - Hj).normalized()) @ Wt0))
        ed[f'calf_{c}'] = R.src_for_target(rt, f'leg_stretch.{c}', Rmi @ (R.min_rot(Wc0.col[1].normalized(), (Ae - K_).normalized()) @ Wc0))
    return ed


JUDGE_SEGS = {'JUDGE_A': [('Sitting_Idle_Loop', 0, 61.4, dict(loop=True))], 'JUDGE_B': [('Sitting_Idle_Loop', 0, 61.4, dict(loop=True, start=17))]}
for name, st in (('JUDGE_A', stools[0]), ('JUDGE_B', stools[1])):
    ch = CHARS[name]; rig = ch['rig']; P_ = rig.pose.bones; hh = heading_to(st, (0.9, -6.5)); top = ground(st[0], st[1]) + 0.4575
    off = Vector((0.0, 0.0, 0.0)); show_meshes(ch, True)
    for it in range(2):
        dzs, dxy = [], []
        for f in range(0, NF + 1, 90):
            sc.frame_set(f); M = rig.matrix_world
            hj = (M @ P_['thigh_twist.l'].head + M @ P_['thigh_twist.r'].head) / 2
            X = eval_verts(ch, f, only=('_body',)); m = (np.hypot(X[:, 0] - hj.x, X[:, 1] - hj.y) < 0.15) & (X[:, 2] < hj.z)
            dzs.append(top + 0.02 - X[m, 2].min()); dxy.append((st[0] - hj.x, st[1] - hj.y))
        off += Vector((float(np.mean([d[0] for d in dxy])), float(np.mean([d[1] for d in dxy])), min(dzs)))
        ch['mover'].animation_data_clear()
        mover_keys(ch, (lambda p=st, hh=hh, o=off.copy(): (lambda t: (p[0] + o.x, p[1] + o.y, ground(p[0], p[1]) + o.z, hh)))(), step=30)
    fwd = Vector((math.sin(hh), -math.cos(hh), 0)); rtJ = retarget_for(ch); JE = {}
    for f in range(0, NF + 1, 3):
        sc.frame_set(f); JE[f] = land_legs(rig, rtJ, f, fwd)
    build(ch, JUDGE_SEGS[name], step=3, edit=lambda f, S, P, JE=JE: S.update(JE.get(f, {})))
    X = eval_verts(ch, 300, only=('_shoes',)); print('JUDGE', name, 'seat offset', [round(v, 3) for v in off], 'shoes vs sand', round(float((X[:, 2] - np.asarray(TR.height(X[:, 0], X[:, 1]))).min()), 3))
    show_meshes(ch, False)
for name, p in (('ATTEND_A', (CAMP[0] - 4.2, CAMP[1] - 2.9)), ('ATTEND_B', (CAMP[0] + 4.3, CAMP[1] - 2.7))):
    ch = CHARS[name]; fr = list(range(0, NF + 1, 30)); show_meshes(ch, True)
    lf = ground_lift(ch, fr, only=('_body', '_shoes', '_socks'))
    show_meshes(ch, False)
    if lf is not None:
        hh = heading_to(p, (0.9, -6.5)); ch['mover'].animation_data_clear()
        mover_keys(ch, (lambda p=p, hh=hh, fr=fr, lf=lf: (lambda t: (p[0], p[1], ground(p[0], p[1]) + float(np.interp(t * FPS, fr, lf)), hh)))(), step=30)
        print('ATTENDANT', name, 'ground lift', round(float(lf.min()), 3), round(float(lf.max()), 3))

# ------------------------------------------------------------------ Musashi in the boat: position by exact overlap test, height by support
def tri_bvhs(objs):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in objs:
        ev = o.evaluated_get(dg); M = ev.matrix_world
        if M.to_scale().length < 0.01: continue
        me = ev.to_mesh(); out.append(BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])); ev.to_mesh_clear()
    return out


def overlaps(A, Bs):
    return sum(len(a.overlap(b)) for a in A for b in Bs)


IN_BOAT_SPANS = [(0.0, T_OUT), (T_BACK_IN_BOAT, T_END)]


def solve_lift(frames, gap=0.012):
    """Per frame, the boat-local mover height that puts Musashi's lowest skin points `gap` above the boards."""
    zs = []
    for f in frames:
        t = f / FPS; Xl = to_boat(eval_verts(M_, f, only=('_body', '_shoes', '_socks')), t)     # skin + footwear rest on the boards
        fl = floor_at(Xl[:, 0], Xl[:, 1]); m = np.isfinite(fl) & (Xl[:, 2] < 0.40)
        z0 = float(np.interp(f, MUS_LIFT['f'], MUS_LIFT['z'])) if MUS_LIFT else float(floor_at(MUS_SEAT['x'], MUS_SEAT['y']))
        zs.append(z0 + (gap - float((Xl[m, 2] - fl[m]).min())) if m.any() else z0)
    return zs


def seated_legs(rig, rt, f, foot_dy=0.44):
    """Source edits (thigh, calf) that put both ankles on the boards foot_dy ahead (+Y boat-local = facing the stern) of the hips."""
    t = f / FPS; Rm = rig.matrix_world.to_3x3().normalized(); Rmi = Rm.inverted(); B = boat_matrix(t); B3 = B.to_3x3().normalized()
    face = B3 @ Vector((0, 1, 0)); up = Vector((0, 0, 1)); P_ = rig.pose.bones; D_ = rig.data.bones; ed = {}
    for c in ('l', 'r'):
        Hj = rig.matrix_world @ P_[f'thigh_twist.{c}'].head; hl = to_boat(np.array([list(Hj)]), t)[0]
        ax_ = hl[0] * 1.15; ay = hl[1] + foot_dy
        al = Vector((ax_, ay, floor_ik(ax_, ay) + D_[f'foot.{c}'].head_local.z + 0.008))
        la = (D_[f'leg_stretch.{c}'].head_local - D_[f'thigh_twist.{c}'].head_local).length; lb = (D_[f'foot.{c}'].head_local - D_[f'leg_stretch.{c}'].head_local).length
        K_, Ae = R.two_bone(Hj, B @ al, la, lb, face + up * 0.8)
        Wt0 = Rm @ P_[f'thigh_twist.{c}'].matrix.to_3x3(); Wc0 = Rm @ P_[f'leg_stretch.{c}'].matrix.to_3x3()
        ed[f'thigh_{c}'] = R.src_for_target(rt, f'thigh_twist.{c}', Rmi @ (R.min_rot(Wt0.col[1].normalized(), (K_ - Hj).normalized()) @ Wt0))
        ed[f'calf_{c}'] = R.src_for_target(rt, f'leg_stretch.{c}', Rmi @ (R.min_rot(Wc0.col[1].normalized(), (Ae - K_).normalized()) @ Wc0))
        if DBG_LEGS and f in (45, 390):
            kn = rig.matrix_world @ P_[f'leg_stretch.{c}'].head
            print('LEGDBG', f, c, 'hip', np.round(hl, 2).tolist(), 'ankle tgt', [round(v, 2) for v in al], 'knee ik', np.round(to_boat(np.array([list(K_)]), t)[0], 2).tolist(),
                  'knee pass0', np.round(to_boat(np.array([list(kn)]), t)[0], 2).tolist())
    return ed


DBG_LEGS = True


def mus_seated_w(t):
    return 1.0 if (t < T_OUT or t >= T_BACK_IN_BOAT) else 0.0


rtM = retarget_for(M_); rigM = M_['rig']; PM = rigM.pose.bones
show_meshes(M_, True); show_meshes(BM, True); hull.hide_viewport = False
SEATED = [f for f in range(0, NF + 1) if mus_seated_w(f / FPS) > 0]
# seat on the bow thwart: hip joints 2 cm toward the stern of its centre, skin under the hips 12 mm above the wood (cloth)
for it in range(2):
    dzs, dys = [], []
    for f in [f for f in SEATED if mus_seated_w(f / FPS) >= 1][::45]:
        sc.frame_set(f); M = rigM.matrix_world
        hj = to_boat(np.array([list(M @ PM['thigh_twist.l'].head), list(M @ PM['thigh_twist.r'].head)]), f / FPS).mean(0)
        Xl = to_boat(eval_verts(M_, f, only=('_body',)), f / FPS)
        m = (np.hypot(Xl[:, 0] - hj[0], Xl[:, 1] - hj[1]) < 0.15) & (Xl[:, 2] < hj[2])
        dzs.append(BOW_THWART_TOP + 0.02 - Xl[m, 2].min()); dys.append(BOW_THWART_Y + 0.02 - hj[1])
    MUS_SEAT['z'] += min(dzs); MUS_SEAT['y'] += float(np.mean(dys))
    print('MUSASHI SEAT iter', it, 'dz', round(min(dzs), 3), 'dy', round(float(np.mean(dys)), 3), '->', {k: round(float(v), 3) for k, v in MUS_SEAT.items()})
    M_['mover'].animation_data_clear(); mover_keys(M_, mus_fn)
MEDITS = {}
for f in SEATED:
    sc.frame_set(f); MEDITS[f] = (mus_seated_w(f / FPS), seated_legs(rigM, rtM, f))


def mus_edit(f, S, P):
    if f not in MEDITS: return
    w, ed = MEDITS[f]
    for b, Mx in ed.items():
        S[b] = Mx if w >= 1 else S[b].to_quaternion().slerp(Mx.to_quaternion(), w).to_matrix()


build(M_, MUS_SEGS, extra=mus_extra, edit=mus_edit)

# ------------------------------------------------------------------ Musashi carving on the bow thwart: DESIGNED contact
# The spare oar rests across his knees (out over the starboard gunwale), his left fist holds it near the handle, his right fist strokes
# the fish knife along the shaft away from his body; after T_STAND-0.3 the carved bokken lies across his lap under both hands.
# Torso: upright rest pose leaned over the work, head down; arms: source-space 2-bone IK onto the designed grips.
T_CARVE1 = T_STAND - 0.3; CARVE_T = 1.5
GRIP_SRC = {'r': CLIPS['Sword_Idle'], 'l': mirror_clip(CLIPS['Sword_Idle'])}


def arm_data(ch):
    rig = ch['rig']; Bd = rig.data.bones; out = {}
    for c in ('l', 'r'):
        hw = rig.matrix_world @ Bd[f'hand.{c}'].matrix_local; g = grip_matrix(ch, c, along=0.0).translation
        Sg = GRIP_SRC[c]['rot']; Hm = Sg[f'hand_{c}'][0]
        out[c] = dict(g=hw.inverted() @ g, ax=(Bd[f'hand.{c}'].matrix_local.to_3x3().inverted() @ (Bd[f'index1.{c}'].head_local - Bd[f'pinky1.{c}'].head_local)).normalized(),
                      a=(Bd[f'forearm_stretch.{c}'].head_local - Bd[f'c_arm_twist_offset.{c}'].head_local).length,
                      b=(Bd[f'hand.{c}'].head_local - Bd[f'forearm_stretch.{c}'].head_local).length,
                      rel={f'{n}_{c}': Hm.inverted() @ Sg[f'{n}_{c}'][0] for n in FING if f'{n}_{c}' in Sg})
    return out


def arm_ik(rig, rt, c, A_, Hd, o, pole):
    """Source edits putting the fist's grip point on Hd with the knuckle axis along +-o (current frame must be evaluated)."""
    P_ = rig.pose.bones; Rm = rig.matrix_world.to_3x3().normalized(); Rmi = Rm.inverted()
    Sh = rig.matrix_world @ P_[f'c_arm_twist_offset.{c}'].head
    Wu0 = Rm @ P_[f'arm_stretch.{c}'].matrix.to_3x3(); Wf0 = Rm @ P_[f'forearm_stretch.{c}'].matrix.to_3x3(); Wh0 = Rm @ P_[f'hand.{c}'].matrix.to_3x3()
    sg = 1 if (Wh0 @ A_['ax']).dot(o) >= 0 else -1; Rh = Wh0; Wr = Hd - Rh @ A_['g']
    for _ in range(4):
        E, We = R.two_bone(Sh, Wr, A_['a'], A_['b'], pole); fdir = (We - E).normalized(); fd = (fdir - o * fdir.dot(o)).normalized()
        Rh = frame3(fd, o * sg) @ frame3(Vector((0, 1, 0)), A_['ax']).transposed(); Wr = Hd - Rh @ A_['g']
    E, We = R.two_bone(Sh, Wr, A_['a'], A_['b'], pole); fdir = (We - E).normalized()
    Shand = R.src_for_target(rt, f'hand.{c}', Rmi @ Rh)
    ed = {f'upperarm_{c}': R.src_for_target(rt, f'arm_stretch.{c}', Rmi @ (R.min_rot(Wu0.col[1].normalized(), (E - Sh).normalized()) @ Wu0)),
          f'lowerarm_{c}': R.src_for_target(rt, f'forearm_stretch.{c}', Rmi @ (R.min_rot(Wf0.col[1].normalized(), fdir) @ Wf0)), f'hand_{c}': Shand}
    for n, Rel in A_['rel'].items(): ed[n] = Shand @ Rel
    return ed, ((We + Rh @ A_['g']) - Hd).length


def carve_u(t):
    return (t % CARVE_T) / CARVE_T


def mus_torso(t):
    """(torso lean, extra head pitch) from vertical while seated."""
    if t < T_CARVE1:
        u = carve_u(t); return math.radians(24 + 5 * math.sin(2 * math.pi * u)), math.radians(22)
    if t < T_OUT: return math.radians(10), math.radians(8)
    return math.radians(5), math.radians(4)


def mus_torso_edit(f, S, P):
    t = f / FPS
    wc = ss(50.15, 50.45, t) * (1 - ss(50.85, 51.3, t))      # leaning into the chop
    if wc > 0:
        for b, k in (('spine_01', 1 / 3), ('spine_02', 2 / 3), ('spine_03', 1.0)):
            if b in S: S[b] = Matrix.Rotation(math.radians(16) * wc * k, 3, 'X') @ S[b]
    w = ss(54.1, 54.55, t) * (1 - ss(54.95, 55.4, t))        # the bow to the judges: a real bow (UAL 'Yes' is a thumbs-up gesture)
    if w > 0:
        for b, k in (('spine_01', 1 / 3), ('spine_02', 2 / 3), ('spine_03', 1.0), ('neck_01', 1.15), ('Head', 1.3)):
            if b in S: S[b] = Matrix.Rotation(math.radians(32) * w * k, 3, 'X') @ S[b]
    if mus_seated_w(t) <= 0: return
    lean, hd = mus_torso(t)
    for tb, k in LEAN_T:
        S[rtM.map[tb]] = R.src_for_target(rtM, tb, Matrix.Rotation(lean * k + (hd if tb == 'head.x' else 0), 3, 'X') @ rtM.Tr[tb])


build(M_, MUS_SEGS, extra=mus_extra, edit=lambda f, S, P: (mus_edit(f, S, P), mus_torso_edit(f, S, P)))
AM = arm_data(M_)
LAP_D = Vector((1.0, 0.12, 0.10)).normalized()           # boat-local: across his lap, rising out over the starboard gunwale
R_OAR = 0.032
LAP = {}
for f in [f for f in range(0, F(T_OUT) + 1, 3)]:
    t = f / FPS; sc.frame_set(f)
    kn = to_boat(np.array([list(rigM.matrix_world @ PM[f'leg_stretch.{c}'].head) for c in ('l', 'r')]), t).mean(0)
    Xl = to_boat(eval_verts(M_, f), t)
    cy = kn[1] - 0.05
    m = (np.abs(Xl[:, 0]) < 0.30) & (np.abs(Xl[:, 1] - (cy + Xl[:, 0] * LAP_D.y / LAP_D.x)) < R_OAR + 0.035) & (Xl[:, 2] < kn[2] + 0.14)   # thighs/knees, not the leaning torso
    LAP[f] = (cy, (float(Xl[m, 2].max()) if m.any() else kn[2] + 0.08) + R_OAR + 0.006)
_lf = sorted(LAP); _ly = np.array([LAP[f][0] for f in _lf]); _lz = np.array([LAP[f][1] for f in _lf])
k_ = np.exp(-0.5 * (np.arange(-4, 5) / 2.0) ** 2); k_ /= k_.sum()
_lz = np.maximum(np.convolve(np.r_[_lz[:4][::-1], _lz, _lz[-4:][::-1]], k_, 'valid'), _lz)   # smooth, never lower than the knees
_ly = np.convolve(np.r_[_ly[:4][::-1], _ly, _ly[-4:][::-1]], k_, 'valid')


def lap_axis(t):
    """Boat-local point of the resting prop's axis at x = 0 (on his knees), and its direction."""
    f = t * FPS; return Vector((0.0, float(np.interp(f, _lf, _ly)), float(np.interp(f, _lf, _lz)))), LAP_D


def oar_world(t):
    """World matrix of the spare oar (handle end = local origin, +Z to the blade): its s = 0.52 sits on his knees."""
    C, D = lap_axis(t); B = boat_matrix(t); Dw = (B.to_3x3() @ D).normalized(); O = B @ (C - D * 0.52)
    q = Vector((0, 0, 1)).rotation_difference(Dw); w0 = q @ W_SPARE; wd = Dw.cross(Vector((0, 0, 1))).normalized()   # blade flat
    q = Quaternion(Dw, math.atan2(Dw.dot(w0.cross(wd)), w0.dot(wd))) @ q
    return Matrix.Translation(O) @ q.to_matrix().to_4x4()


_sv = np.array([list(v.co) for v in oar_spare.data.vertices]); _tp = _sv[_sv[:, 2] > 0.85 * _sv[:, 2].max()][:, :2]
_w = np.linalg.eigh(np.cov((_tp - _tp.mean(0)).T))[1][:, -1]; W_SPARE = Vector((_w[0], _w[1], 0)).normalized()


def knife_world(t):
    """Fish knife stroke along the shaft away from his body (contact phase 55 %), lifted 4 cm on the return."""
    C, D = lap_axis(t); B = boat_matrix(t); u = carve_u(t)
    if u < 0.55: v = u / 0.55; s_ = 0.60 + 0.20 * (v * v * (3 - 2 * v)); lift = 0.0
    else: v = (u - 0.55) / 0.45; s_ = 0.80 - 0.20 * (v * v * (3 - 2 * v)); lift = 0.04 * math.sin(math.pi * v)
    P_ = C + D * (s_ - 0.52)                                                  # point on the oar axis under the blade
    dk = (D * math.cos(math.radians(18)) - Vector((0, 0, 1)) * math.sin(math.radians(18))).normalized()
    tip_contact = P_ + Vector((0, 0, R_OAR + 0.004 + lift))
    G = tip_contact - dk * 0.13                                               # the fist 13 cm behind the biting edge
    Dw = (B.to_3x3() @ dk).normalized(); q = Vector((0, 0, 1)).rotation_difference(Dw)
    Gw = B @ G
    return Matrix.Translation(Gw - q @ Vector((0, 0, 0.06))) @ q.to_matrix().to_4x4(), Gw, Dw


def bokken_world(t):
    C, D = lap_axis(t); B = boat_matrix(t); Dw = (B.to_3x3() @ D).normalized()
    q = Vector((0, 0, 1)).rotation_difference(Dw); return Matrix.Translation(B @ (C - D * 0.42)) @ q.to_matrix().to_4x4()


AEDITS = {}; _err = []
for f in range(0, NF + 1):
    t = f / FPS
    if mus_seated_w(t) <= 0: continue
    sc.frame_set(f); B = boat_matrix(t); B3 = B.to_3x3().normalized(); ed = {}
    face = B3 @ Vector((0, 1, 0)); up = Vector((0, 0, 1))
    if t < T_CARVE1:
        Om = oar_world(t); Dw = Om.to_3x3() @ Vector((0, 0, 1))
        HL = Om @ Vector((0, 0, 0.20)) + up * (R_OAR * 0.5); _, GK, DK = knife_world(t)
        targets = {'l': (HL, Dw), 'r': (GK, DK)}
    elif t < T_OUT:
        Bm = bokken_world(t); Dw = Bm.to_3x3() @ Vector((0, 0, 1))
        targets = {'l': (Bm @ Vector((0, 0, 0.15)) + up * 0.012, Dw), 'r': (Bm @ Vector((0, 0, 0.62)) + up * 0.012, Dw)}
    else:                                                                   # back in the boat: fists resting on the knees
        targets = {c: (rigM.matrix_world @ PM[f'leg_stretch.{c}'].head + up * 0.075 + face * 0.03, B3 @ Vector((1, 0, 0))) for c in ('l', 'r')}
    for c, (Hd, o) in targets.items():
        side = -1 if c == 'l' else 1
        e_, err = arm_ik(rigM, rtM, c, AM[c], Hd, o, (B3 @ Vector((side, 0, 0))) * 0.8 - up * 0.5 - face * 0.3)
        ed.update(e_); _err.append(err)
    AEDITS[f] = ed
print('MUSASHI carve IK reach error mean', round(float(np.mean(_err)), 4), 'max', round(float(np.max(_err)), 4))
CARRY_SPANS = [(T_OUT, 37.2), (51.0, T_BACK_IN_BOAT)]        # walking / talking / bowing: bokken carried at his side, tip forward-down


def carry_w(t):
    return max([ss(a - 0.4, a + 0.4, t) * (1 - ss(b - 0.4, b + 0.4, t)) for a, b in CARRY_SPANS] + [0.0])


def carry_dir(Rm):
    fw = Rm @ Vector((0, -1, 0)); fw.z = 0; fw.normalize(); rt_ = Vector((fw.y, -fw.x, 0))
    return (Vector((0, 0, -0.50)) + fw * 0.45 + rt_ * 0.75).normalized(), fw, rt_


# the hanging hand sits inside the wide hakama: no bokken angle can clear it -> right fist at the belt, in front of the hip
for f in range(F(T_OUT) - 12, F(T_BACK_IN_BOAT)):
    w = carry_w(f / FPS)
    if w <= 0: continue
    sc.frame_set(f); Rm = rigM.matrix_world.to_3x3().normalized(); d, fw, rt_ = carry_dir(Rm); up = Vector((0, 0, 1))
    pel = rigM.matrix_world @ PM['root.x'].head
    Hd = pel + fw * 0.26 + rt_ * 0.24 - up * 0.06
    e_, err = arm_ik(rigM, rtM, 'r', AM['r'], Hd, d, -fw * 0.6 + rt_ * 0.5 - up * 0.3)
    AEDITS[f] = {k: (v, w) for k, v in e_.items()}


def _apply_aedits(f, S):
    for b, v in AEDITS.get(f, {}).items():
        if isinstance(v, tuple):
            Mx, w = v; S[b] = Mx if w >= 1 else S[b].to_quaternion().slerp(Mx.to_quaternion(), w).to_matrix()
        else: S[b] = v


build(M_, MUS_SEGS, extra=mus_extra, edit=lambda f, S, P: (mus_edit(f, S, P), mus_torso_edit(f, S, P), _apply_aedits(f, S)))
for f in (45, 390):
    sc.frame_set(f)
    for c in ('l', 'r'): print('LEGDBG after', f, c, 'knee', np.round(to_boat(np.array([list(rigM.matrix_world @ PM[f'leg_stretch.{c}'].head)]), f / FPS)[0], 2).tolist())
n = 0; brk = {}
for f in [F(t) for t in (1.5, 5.0, 9.0, 13.0, 17.5, 21.5, 24.0, 25.5, 27.5, 29.5, 58.6, 60.8)]:
    sc.frame_set(f); HB = tri_bvhs([hull]); BB = tri_bvhs(skinned_of(BM))
    for o in skinned_of(M_):
        mb = tri_bvhs([o]); k1, k2 = overlaps(mb, HB), overlaps(mb, BB); n += k1 + k2
        if k1 or k2: brk[(o.name.split('__')[-1], f)] = (k1, k2)
print('MUSASHI IN BOAT overlaps (hull, boatman) at 12 sample frames:', n, dict(list(brk.items())[:12]))
show_meshes(M_, False); show_meshes(BM, False)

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

# ------------------------------------------------------------------ hand props: contact-aware grip orientation
# v1 kept ONE rigid grip per prop (from one reference pose); other clips then drove the bokken/katana/knife/oar through the body for
# seconds. Now, per frame, the prop turns about its grip point by the smallest rotation that keeps it out of the holder's body (skin
# capsules measured from the real meshes incl. armour/clothes), the other boat occupant, the hull and the ground. Keys are bone-relative,
# so later mover shifts (choreography fits) carry the solution along. Exact triangle overlap is re-checked by the contact gate.
def unscaled(m):
    l, r, _ = m.decompose(); return Matrix.LocRotScale(l, r, Vector((1, 1, 1)))


RADII = {n: CS.skin_capsules(CHARS[n]['rig'], [o for o in skinned_of(CHARS[n]) if o.name.endswith('_body')]) for n in ('KOJIRO', 'MUSASHI', 'BOATMAN')}
for n, r_ in RADII.items(): print('CAPSULES', n, len(r_), 'bones; torso/hips radius', {b: round(v, 3) for b, v in r_.items() if any(k in b for k in ('pine', 'Hips', 'root'))})


def hand_set(ch):
    if ch['kind'] == 'kojiro': return [b.name for b in ch['rig'].data.bones if 'Hand' in b.name]
    return [b.name for b in ch['rig'].data.bones if b.name.startswith('hand.') or (b.name.endswith(('.l', '.r')) and any(k in b.name for k in ('pinky', 'ring', 'middle', 'index', 'thumb')))]


def body(name, hands_free=True):
    ch = CHARS[name]; return CS.BodyObstacle(ch['rig'], RADII[name], exclude=hand_set(ch) if hands_free else ())


def skin(name, side='r'):
    ch = CHARS[name]
    fa = {b.name for b in ch['rig'].data.bones if ('forearm' in b.name.lower() and b.name.endswith('.' + side)) or b.name == ('RightForeArm' if side == 'r' else 'LeftForeArm')}
    return CS.SkinObstacle(skinned_of(ch), exclude=set(hand_set(ch)) | fa)


HULL_OBS = CS.FieldObstacle(HULL_FIELD, lambda f: hull.matrix_world.copy())
GROUND_OBS = CS.GroundObstacle(TR.height, clearance=0.005)
PROP_SOL = {}


def solve_and_key(prop, ch, bone, along, spans, obstacles, max_dev=110.0, B0=None, label='', skip=0.09, dev_weight=None, carry=None, blade_only=False):
    """Solve the held prop for every frame in spans and write bone-relative keys. B0: rigid bone-relative basis (preferred grip)."""
    if B0 is None: B0 = unscaled(prop.matrix_basis.copy())
    prof = CS.prop_profile(prop, along, skip=skip, blade_only=blade_only)
    frames = [f for f in range(0, NF + 1) if any(F(a) <= f < F(b) for a, b in spans)]
    cache = {}
    def pref(f):
        if f not in cache:
            m = unscaled(tail_world(ch, bone, f)) @ B0
            if carry:                                   # (direction, weight): a natural carry instead of the clip's fighting grip
                d, w = carry(f)
                if w > 0:
                    G = m @ Vector((0, 0, along)); q0 = m.to_quaternion(); q1 = Vector((0, 0, 1)).rotation_difference(d) 
                    if q0.dot(q1) < 0: q1 = -q1
                    q = q0.slerp(q1, w); m = Matrix.Translation(G - q @ Vector((0, 0, along))) @ q.to_matrix().to_4x4()
            cache[f] = m
        return cache[f]
    sol = CS.solve_prop(frames, lambda f: sc.frame_set(f), lambda f: np.array(pref(f) @ Vector((0, 0, along))),
                        lambda f: np.array(pref(f).to_3x3()), prof, along, obstacles, max_dev=max_dev,
                        breaks=[F(t) for t in TELEPORTS], log=lambda m: print('PROP', label, m), dev_weight=dev_weight)
    res = CS.residual_pen(sol, lambda f: sc.frame_set(f), prof, along, obstacles)
    bad = [f for f, p in res.items() if p > 0.004]
    print('PROP', label, 'residual capsule penetration > 4 mm on', len(bad), 'frames; worst', round(max(res.values()), 4), 'm')
    prop.rotation_mode = 'QUATERNION'
    for f, (Rw, G, _) in sorted(sol.items()):
        Rw = Matrix(Rw.tolist()); Mw = Matrix.Translation(Vector(G) - Rw @ Vector((0, 0, along))) @ Rw.to_4x4()
        Bm = unscaled(tail_world(ch, bone, f)).inverted() @ Mw; l, q, _ = Bm.decompose()
        prop.location = l; prop.rotation_quaternion = q
        prop.keyframe_insert('location', frame=f); prop.keyframe_insert('rotation_quaternion', frame=f)
    PROP_SOL[prop.name] = dict(B0=B0, along=along)
    return sol


hull.hide_viewport = False
for ch in (K, M_, BM): show_meshes(ch, True)                # SkinObstacle evaluates the posed garments
IN_BOAT_OBS = [body('MUSASHI'), skin('MUSASHI'), body('BOATMAN', False), skin('BOATMAN'), HULL_OBS]
def bokken_carry(f):
    sc.frame_set(f); return carry_dir(rigM.matrix_world.to_3x3().normalized())[0], carry_w(f / FPS)


solve_and_key(bok_hand, M_, 'hand.r', 0.15, [(T_OUT, T_BACK_IN_BOAT)], [body('MUSASHI'), skin('MUSASHI'), GROUND_OBS, HULL_OBS], label='MUS_BOKKEN', carry=bokken_carry,
              dev_weight=lambda f: 1 + 15 * ss(45.6, 46.2, f / FPS) * (1 - ss(51.0, 51.6, f / FPS)))   # the authored raise + strike stays authored


def key_world(prop, ch, bone, frames, Mw_fn):
    """Bone-parented prop that must sit at a designed WORLD placement (keys are bone-relative)."""
    prop.rotation_mode = 'QUATERNION'
    for f in frames:
        Mw = Mw_fn(f); Bm = unscaled(tail_world(ch, bone, f)).inverted() @ Mw; l, q, _ = Bm.decompose()
        prop.location = l; prop.rotation_quaternion = q
        prop.keyframe_insert('location', frame=f); prop.keyframe_insert('rotation_quaternion', frame=f)


def knife_follow(f):
    sc.frame_set(f); G = rigM.matrix_world @ PM['hand.r'].matrix @ AM['r']['g']; _, _, Dw = knife_world(f / FPS)
    q = Vector((0, 0, 1)).rotation_difference(Dw); return Matrix.Translation(G - q @ Vector((0, 0, 0.06))) @ q.to_matrix().to_4x4()


key_world(oar_boat, M_, 'hand.l', range(0, F(T_CARVE1) + 1), lambda f: oar_world(f / FPS))
key_world(knife_hand, M_, 'hand.r', range(0, F(T_CARVE1) + 1), knife_follow)
key_world(bok_hand, M_, 'hand.r', range(F(T_CARVE1) - 1, F(T_OUT)), lambda f: bokken_world(f / FPS))
if os.environ.get('STOP') == 'props':
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'seat_dbg.blend')); print('STOP props'); sys.exit(0)
solve_and_key(kat_hand, K, 'RightHand', 0.20, [(T_DRAW, T_END)], [body('KOJIRO'), skin('KOJIRO'), GROUND_OBS], label='KOJ_KATANA', skip=0.16, blade_only=True,
              dev_weight=lambda f: 1 + 15 * ss(40.65, 40.8, f / FPS) * (1 - ss(41.6, 41.9, f / FPS)))   # the authored slash
for ch in (K, M_, BM): show_meshes(ch, False)

# ------------------------------------------------------------------ ground contact on land (v2 gate: feet floated 13 cm in the raised-oar
# stance, sank up to 21-25 cm elsewhere): per frame, the lowest skin/footwear point rests 4 mm on the sand (smoothed, never sinking)
_kf = list(range(0, NF + 1, 1)); _kl = ground_lift(K, _kf)
_koj0 = koj_fn
def koj_fn(t, _f=_koj0):
    x, y, z, h = _f(t); return x, y, z + float(np.interp(t * FPS, _kf, _kl)), h
K['mover'].animation_data_clear(); mover_keys(K, koj_fn)
_mf = list(range(F(T_OUT), F(T_BACK_IN_BOAT), 1)); _ml = ground_lift(M_, _mf, only=('_body', '_shoes', '_socks'))
_mus0 = mus_fn
def mus_fn(t, _f=_mus0):
    x, y, z, h = _f(t)
    if T_OUT <= t < T_BACK_IN_BOAT: z += float(np.interp(t * FPS, _mf, _ml))
    return x, y, z, h
M_['mover'].animation_data_clear(); mover_keys(M_, mus_fn)
print('GROUND CONTACT lift range: Kojiro', round(float(_kl.min()), 3), round(float(_kl.max()), 3), 'Musashi', round(float(_ml.min()), 3), round(float(_ml.max()), 3))

# ------------------------------------------------------------------ choreography fit: the blade must skim Musashi's brow, the oar must land on Kojiro's helmet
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

# Musashi's blow is DESIGNED (2026-11-30): the library swing is a diagonal upswing that never read as landing. Musashi squares up at
# striking distance (from 45.97 s, a cut); the overhead chop itself is staged further below (arms solved onto a designed oar path).
T_HIT = 50.5; STRIKE_D = 1.30
_kp = Vector(koj_fn(T_HIT)[:2]); _mp = Vector(mus_fn(T_HIT)[:2]); _u = (_mp - _kp).normalized(); _mp1 = _kp + _u * STRIKE_D
dx2, dy2 = (_mp1 - _mp).x, (_mp1 - _mp).y; dh2 = heading_to(_mp1, _kp) - mus_fn(T_HIT)[3]
dh2 = (dh2 + math.pi) % (2 * math.pi) - math.pi
best2 = ('designed', round(dx2, 3), round(dy2, 3), round(math.degrees(dh2), 1), F(T_HIT))
print('STRIKE PLACEMENT', best2)
_mus_fn0 = mus_fn
def mus_fn(t, _f=_mus_fn0, dx2=dx2, dy2=dy2, dh2=dh2):
    x, y, z, h = _f(t); lift = z - ground(x, y)                  # keep the solved ground contact
    if 45.97 <= t < 53.6:
        x += dx2; y += dy2; z = ground(x, y) + lift; h += dh2
    elif 53.6 <= t < T_BACK_IN_BOAT:
        w = 1 - ss(53.6, 55.9, t); x += dx2 * w; y += dy2 * w; z = ground(x, y) + lift; h += dh2 * (1 - ss(53.6, 54.1, t))
    return x, y, z, h
M_['mover'].animation_data_clear(); mover_keys(M_, mus_fn)
build(K, koj_segs(T_HIT))
json.dump(dict(T_CUT=T_CUT, T_HIT=T_HIT, slash=best, strike=best2), open(os.path.join(OUT, 'beats.json'), 'w'))
# the strike fit moved/turned Musashi: his feet are over different sand now -> support again (additive)
_ml2 = ground_lift(M_, _mf, only=('_body', '_shoes', '_socks'))
_mus1 = mus_fn
def mus_fn(t, _f=_mus1):
    x, y, z, h = _f(t)
    if T_OUT <= t < T_BACK_IN_BOAT: z += float(np.interp(t * FPS, _mf, _ml2))
    return x, y, z, h
M_['mover'].animation_data_clear(); mover_keys(M_, mus_fn)
print('GROUND CONTACT after the strike fit: Musashi extra lift', round(float(_ml2.min()), 3), round(float(_ml2.max()), 3))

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
_kl = _kl + ground_lift(K, _kf)                            # Kojiro's clips after 41.6 s were re-timed: support again (additive)
K['mover'].animation_data_clear(); mover_keys(K, koj_fn)

# ------------------------------------------------------------------ the blow: overhead chop onto the helmet crest (designed contact)
T_C0, T_C1, T_C3, T_C4 = 49.85, 50.15, T_HIT + 0.30, 51.05; GR_R, GR_L, TIP = 0.22, 0.035, 1.30   # left fist at the butt end (it touched his head)


def crest(f):
    sc.frame_set(f); pb = K['rig'].pose.bones['Head']; m = K['rig'].matrix_world @ pb.matrix
    return m.translation + (m.to_3x3() @ Vector((0, 1, 0))).normalized() * 0.24


def mus_frame(f):
    sc.frame_set(f); M = rigM.matrix_world; S = (M @ PM['c_arm_twist_offset.l'].head + M @ PM['c_arm_twist_offset.r'].head) / 2
    d_carry, fw, rt_ = carry_dir(M.to_3x3().normalized()); pel = M @ PM['root.x'].head
    return S, fw, rt_, d_carry, pel + fw * 0.26 + rt_ * 0.24 - Vector((0, 0, 0.06))


def qdir(d):
    return Vector((0, 0, 1)).rotation_difference(d)


up = Vector((0, 0, 1)); Hc_hit = crest(F(T_HIT)); S_hit = mus_frame(F(T_HIT))[0]
u = Vector((Hc_hit.x - S_hit.x, Hc_hit.y - S_hit.y, 0)).normalized()
sc.frame_set(F(T_C0)); m0 = unscaled(bok_hand.matrix_world); d0 = (m0.to_3x3() @ Vector((0, 0, 1))).normalized(); R0 = m0 @ Vector((0, 0, GR_R))
SEG = {}
for f in range(F(T_C0), F(T_C4) + 1):
    t = f / FPS; S, fw, rt_, dc, Rc = mus_frame(f)
    R1 = S + up * 0.42 + u * 0.16; d1 = (-u * 0.40 + up * 0.92).normalized()
    Hc = crest(f); zh = Hc.z + 0.08; L_ = TIP - GR_R; hz = Hc.z - zh; hor = math.sqrt(max(L_ * L_ - hz * hz, 0.04))   # hands above the crest: the oar comes DOWN onto it
    R2 = Vector((Hc.x, Hc.y, zh)) - u * hor; d2 = (Hc - R2).normalized()
    Rm1 = S + u * 0.38 + up * 0.20; dm1 = (up + u * 0.25).normalized()       # raise: up IN FRONT of the face first, then back
    Rm2 = S + u * 0.42 + rt_ * 0.15 - up * 0.10; dm2 = (rt_ * 0.8 + u * 0.25 - up * 0.5).normalized()  # recover: tip out to his side, away from Kojiro
    if t < T_C1:
        tm = (T_C0 + T_C1) / 2
        if t < tm: w = ss(T_C0, tm, t); Rg = R0.lerp(Rm1, w); q = qdir(d0).slerp(qdir(dm1), w)
        else: w = ss(tm, T_C1, t); Rg = Rm1.lerp(R1, w); q = qdir(dm1).slerp(qdir(d1), w)
    elif t < T_HIT:
        w = ((t - T_C1) / (T_HIT - T_C1)) ** 2                       # accelerating chop
        Rg = R1.lerp(R2, w); q = qdir(d1).slerp(qdir(d2), w)
    elif t < T_C3:
        Rg = R2; q = qdir(d2)                                          # resting on the crest as he reels (R2 follows the helmet)
    else:
        tm = (T_C3 + T_C4) / 2
        if t < tm: w = ss(T_C3, tm, t); Rg = R2.lerp(Rm2, w); q = qdir(d2).slerp(qdir(dm2), w)
        else: w = ss(tm, T_C4, t); Rg = Rm2.lerp(Rc, w); q = qdir(dm2).slerp(qdir(dc), w)
    d = (q @ Vector((0, 0, 1))).normalized(); SEG[f] = (Rg, d, 1.0 if t < T_C3 else 1 - ss(T_C3, T_C3 + 0.25, t))
_cerr = []
for f, (Rg, d, wl) in SEG.items():
    sc.frame_set(f); S, fw, rt_, dc, Rc = mus_frame(f); win = ss(T_C0, T_C0 + 0.1, f / FPS)
    e_r, er = arm_ik(rigM, rtM, 'r', AM['r'], Rg, d, -up * 0.6 + rt_ * 0.4 - u * 0.2)
    ed = {k: (v, win) for k, v in e_r.items()}; _cerr.append(er)
    if wl > 0:
        e_l, el = arm_ik(rigM, rtM, 'l', AM['l'], Rg - d * (GR_R - GR_L), d, -up * 0.6 - rt_ * 0.4 - u * 0.2)
        ed.update({k: (v, win * wl) for k, v in e_l.items()}); _cerr.append(el)
    AEDITS[f] = ed
print('STRIKE IK reach error mean', round(float(np.mean(_cerr)), 4), 'max', round(float(np.max(_cerr)), 4))
build(M_, MUS_SEGS, extra=mus_extra, edit=lambda f, S, P: (mus_edit(f, S, P), mus_torso_edit(f, S, P), _apply_aedits(f, S)))


def bokken_follow(f):
    sc.frame_set(f); G = rigM.matrix_world @ PM['hand.r'].matrix @ AM['r']['g']; d = SEG[f][1]
    q = qdir(d); return Matrix.Translation(G - q @ Vector((0, 0, GR_R))) @ q.to_matrix().to_4x4()


key_world(bok_hand, M_, 'hand.r', range(F(T_C0), F(T_C4) + 1), bokken_follow)
sc.frame_set(F(T_HIT))
_m = unscaled(bok_hand.matrix_world); _tipw = _m @ Vector((0, 0, max(v.co.z for v in bok_hand.data.vertices)))
print('STRIKE tip vs helmet crest at the blow', round((_tipw - crest(F(T_HIT))).length, 3), 'm')

# the blow lands and the bokken must not follow through Kojiro's head: re-solve it from the impact on, with Kojiro as an obstacle
for ch in (K, M_): show_meshes(ch, True)
solve_and_key(bok_hand, M_, 'hand.r', 0.15, [(T_C4 + 0.04, T_BACK_IN_BOAT)],
              [body('MUSASHI'), skin('MUSASHI'), GROUND_OBS, HULL_OBS, CS.TimedObstacle(body('KOJIRO', False), F(T_HIT + 0.04), NF + 1),
               CS.TimedObstacle(skin('KOJIRO'), F(T_HIT + 0.04), NF + 1)], B0=PROP_SOL['MUS_BOKKEN']['B0'], label='MUS_BOKKEN (after the blow)', carry=bokken_carry,
              dev_weight=lambda f: 1 + 15 * (1 - ss(T_HIT, T_HIT + 0.1, f / FPS)))
for ch in (K, M_): show_meshes(ch, False)

# Kojiro was re-baked (draw offsets, strike timing): re-solve the held katana from its rigid grip, then build the drawn blade on it
T_SWAP = T_UP + 0.1
kat_hand.animation_data_clear(); vis_keys(kat_hand, [(T_SWAP, 99)])
kat_hand.rotation_mode = 'QUATERNION'; _B0 = PROP_SOL['KOJ_KATANA']['B0']; kat_hand.location = _B0.translation; kat_hand.rotation_quaternion = _B0.to_quaternion()
show_meshes(K, True)
solve_and_key(kat_hand, K, 'RightHand', 0.20, [(T_DRAW, T_HIT + 0.13)], [body('KOJIRO'), skin('KOJIRO'), GROUND_OBS], B0=_B0, label='KOJ_KATANA (final)', skip=0.16, blade_only=True,
              dev_weight=lambda f: 1 + 15 * ss(40.65, 40.8, f / FPS) * (1 - ss(41.6, 41.9, f / FPS)))

# drawn blade: starts along the scabbard axis at the grab, swings up into the fighting grip while the hand rises
kat_draw = kat_hand.copy(); kat_draw.name = 'KOJ_KATANA_DRAW'; sc.collection.objects.link(kat_draw)
kat_draw.parent = None; kat_draw.animation_data_clear(); kat_draw.rotation_mode = 'QUATERNION'
saya_hip.hide_viewport = False; hilt_hip.hide_viewport = False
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
# after the blade has left the scabbard mouth, keep the swing-up out of his own body (scripted path = preferred, max 45 deg off)
_drawW = {}
for f in range(F(T_DRAW + 0.08), F(T_SWAP) + 2):
    sc.frame_set(f); _drawW[f] = unscaled(kat_draw.matrix_world)
_prof = CS.prop_profile(kat_draw, 0.20, skip=0.16, blade_only=True)
_sol = CS.solve_prop(sorted(_drawW), lambda f: sc.frame_set(f), lambda f: np.array(_drawW[f] @ Vector((0, 0, 0.20))), lambda f: np.array(_drawW[f].to_3x3()),
                     _prof, 0.20, [body('KOJIRO'), skin('KOJIRO')], max_dev=45.0, log=lambda m: print('PROP KOJ_KATANA_DRAW', m))
for f, (Rw, G, _) in _sol.items():
    Rw = Matrix(Rw.tolist()); kat_draw.rotation_quaternion = Rw.to_quaternion(); kat_draw.location = Vector(G) - Rw @ Vector((0, 0, 0.20))
    kat_draw.keyframe_insert('location', frame=f); kat_draw.keyframe_insert('rotation_quaternion', frame=f)

# ------------------------------------------------------------------ Kojiro's sword falls from his hand when he is struck
# (held through the collapse it was driven into the sand and his own body: no orientation can avoid both while he lies on it)
T_DROP = T_HIT + 0.03
kat_drop = kat_hand.copy(); kat_drop.name = 'KOJ_KATANA_DROP'; sc.collection.objects.link(kat_drop)
kat_drop.animation_data_clear(); kat_drop.parent = None; kat_drop.rotation_mode = 'QUATERNION'; kat_drop.scale = (1, 1, 1)
sc.frame_set(F(T_DROP)); m0 = unscaled(kat_hand.matrix_world); l0, q0d, _ = m0.decompose()
kx, ky = koj_fn(T_DROP)[:2]; away = Vector((l0.x - kx, l0.y - ky, 0)); away = away.normalized() if away.length > 1e-3 else Vector((1, 0, 0))
ax0 = q0d @ Vector((0, 0, 1)); axh = Vector((ax0.x, ax0.y, 0)).normalized() if Vector((ax0.x, ax0.y, 0)).length > 1e-3 else away.cross(Vector((0, 0, 1)))
kv = np.array([list(v.co) for v in kat_hand.data.vertices]); mid = kv[(kv[:, 2] > 0.5) & (kv[:, 2] < 0.9)]
wl = np.linalg.eigh(np.cov((mid[:, :2] - mid[:, :2].mean(0)).T))[1][:, -1]; W_KAT = Vector((wl[0], wl[1], 0)).normalized()
q1 = Vector((0, 0, 1)).rotation_difference(axh); w1 = q1 @ W_KAT; wd = axh.cross(Vector((0, 0, 1))).normalized()
q1 = Quaternion(axh, math.atan2(axh.dot(w1.cross(wd)), w1.dot(wd))) @ q1          # lying on its flat
p1 = Vector((l0.x, l0.y, 0)) + away * 0.60
Wv = np.array([list(q1 @ Vector(v)) for v in kv]) + np.array([p1.x, p1.y, 0])
lift = float(np.max(np.asarray(TR.height(Wv[:, 0], Wv[:, 1])) - Wv[:, 2])) + 0.004; p1.z = lift
if q0d.dot(q1) < 0: q1 = -q1
for f in range(F(T_DROP) - 1, NF + 1):
    u = min(1.0, max(0.0, (f / FPS - T_DROP) / 0.45))
    kat_drop.location = l0.lerp(p1, u * u) + away * 0.25 * math.sin(math.pi * min(u * 1.6, 1.0)); kat_drop.rotation_quaternion = q0d.slerp(q1, min(1.0, u * 1.3))
    kat_drop.keyframe_insert('location', frame=f); kat_drop.keyframe_insert('rotation_quaternion', frame=f)
vis_keys(kat_drop, [(T_DROP, 99)])
kat_hand.scale = (1, 1, 1)
_vk = kat_hand.animation_data.action
for fc in list(R._fcurves(_vk)):
    if fc.data_path == 'scale':
        for k in list(fc.keyframe_points)[::-1]: fc.keyframe_points.remove(k)
vis_keys(kat_hand, [(T_SWAP, T_DROP)])
print('KATANA DROP at', round(T_DROP, 2), 's, rests at', [round(v, 2) for v in p1])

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

def grip_set(ch, side):
    fa = [b.name for b in ch['rig'].data.bones if ('forearm' in b.name.lower() and b.name.endswith('.' + side)) or b.name == ('RightForeArm' if side == 'r' else 'LeftForeArm')]
    return hand_set(ch) + fa


# contact-gate configuration (read by production_engine/quality_control/contact_check.py)
CONTACTS = dict(
    fps=FPS,
    props={'KOJ_KATANA': dict(holder='KOJIRO', grip=grip_set(K, 'r') + grip_set(K, 'l')), 'KOJ_KATANA_DRAW': dict(holder='KOJIRO', grip=grip_set(K, 'r')),
           'KOJ_SAYA_HAND': dict(holder='KOJIRO', grip=hand_set(K)), 'KOJ_KATANA_DROP': dict(holder='KOJIRO', grip=grip_set(K, 'r')), 'KOJ_SAYA_FLY': dict(holder=None, grip=[]),
           'MUS_BOKKEN': dict(holder='MUSASHI', grip=grip_set(M_, 'r') + grip_set(M_, 'l')),   # two-handed: both sleeves at the handle 'MUS_KNIFE': dict(holder='MUSASHI', grip=grip_set(M_, 'r')),
           'MUS_OAR': dict(holder='MUSASHI', grip=grip_set(M_, 'l')),
           'ROW_OAR_R': dict(holder='BOATMAN', grip=hand_set(BM)), 'ROW_OAR_L': dict(holder='BOATMAN', grip=hand_set(BM))},
    supports={'BOAT_hull': dict(feet=['foot', 'toes', 'Foot', 'ToeBase'],
                                allow_props={'ROW_OAR_R': list(LOCKS[1]), 'ROW_OAR_L': list(LOCKS[-1])}, lock_radius=0.09,
                                graze=0.008, drape={'_pant': 0.20, '_belt': 0.015}, lock_by_support_face=True)},
    character_pairs=[['MUSASHI', 'BOATMAN'], ['KOJIRO', 'MUSASHI']],
    prop_pairs=[['MUS_KNIFE', 'MUS_OAR']],
    events=[dict(a='MUS_BOKKEN', b='KOJIRO', t0=round(T_HIT - 0.05, 3), t1=round(T_HIT + 0.35, 3), why='the blow lands on the helmet crest and rests on it while he reels'),
            dict(a='KOJ_KATANA_DROP', b='KOJIRO', t0=round(T_DROP, 3), t1=round(T_DROP + 0.1, 3), why='the sword leaves his hand'),
            dict(a='KOJ_KATANA', b='MUSASHI', t0=round(T_CUT - 0.1, 3), t1=round(T_CUT + 0.1, 3), why='the cut skims the headband'),
            dict(a='KOJ_KATANA_DRAW', b='KOJIRO', t0=round(T_DRAW, 3), t1=round(T_DRAW + 0.40, 3), why='the blade leaves the scabbard mouth through the left fist that holds the saya'),
            dict(a='MUS_KNIFE', b='MUS_OAR', t0=0.0, t1=T_STAND, why='carving: the knife works on the oar (gate reports depth only)')],
    teleports=TELEPORTS,
    terrain_drape={'_pant': 0.15, '_leg_strap': 0.05},
    ground_contact={'KOJIRO': [[0.0, 50.4]], 'MUSASHI': [[T_OUT + 0.1, T_BACK_IN_BOAT - 0.1]]},
    terrain_props=['MUS_BOKKEN', 'KOJ_KATANA', 'KOJ_KATANA_DRAW', 'KOJ_KATANA_DROP', 'ROW_OAR_R', 'ROW_OAR_L'],
    in_water_ok=['ROW_OAR_R', 'ROW_OAR_L'])
json.dump(CONTACTS, open(os.path.join(OUT, 'contacts.json'), 'w'), indent=1)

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
