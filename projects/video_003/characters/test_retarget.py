"""Test: clean rig + retarget UAL clips onto a library character, render preview frames. Usage:
   python3 test_retarget.py kojiro|musashi OUTDIR"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_tools as R
from mathutils import Vector

which, out = sys.argv[-2], sys.argv[-1]
os.makedirs(out, exist_ok=True)
SIDE = {'l': 'Left', 'r': 'Right'}

if which == 'kojiro':
    bpy.ops.wm.open_mainfile(filepath='/home/claude/assets/raw/g3d_samurai/grab3d-samurai/samurai-rigged.blend')
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    keep = [b.name for b in arm.data.bones if b.use_deform]
    pmap = {b.name: (b.parent.name if b.parent and b.parent.name in keep else None) for b in arm.data.bones if b.name in keep}
    M = {'Hips': 'pelvis', 'Spine02': 'spine_01', 'Spine01': 'spine_02', 'Spine': 'spine_03', 'neck': 'neck_01', 'Head': 'Head'}
    for s, S in SIDE.items():
        M.update({f'{S}Shoulder': f'clavicle_{s}', f'{S}Arm': f'upperarm_{s}', f'{S}ForeArm': f'lowerarm_{s}', f'{S}Hand': f'hand_{s}',
                  f'{S}UpLeg': f'thigh_{s}', f'{S}Leg': f'calf_{s}', f'{S}Foot': f'foot_{s}', f'{S}ToeBase': f'ball_{s}'})
        for fg in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb'):
            for k in (1, 2, 3):
                M[f'{S}Hand{fg}{k}'] = f'{fg.lower()}_0{k}_{s}'
    hip = 'Hips'
else:
    bpy.ops.wm.open_mainfile(filepath=[os.path.join(dp, f) for dp, _, fs in os.walk('/home/claude/assets/raw/bk_samurai') for f in fs if f.endswith('2K.blend')][0])
    arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
    keep = [b.name for b in arm.data.bones if b.use_deform]
    P = {'root.x': None, 'spine_01.x': 'root.x', 'spine_02.x': 'spine_01.x', 'spine_03.x': 'spine_02.x', 'neck.x': 'spine_03.x', 'head.x': 'neck.x'}
    M = {'root.x': 'pelvis', 'spine_01.x': 'spine_01', 'spine_02.x': 'spine_02', 'spine_03.x': 'spine_03', 'neck.x': 'neck_01', 'head.x': 'Head'}
    for s in ('l', 'r'):
        P.update({f'shoulder.{s}': 'spine_03.x', f'arm_stretch.{s}': f'shoulder.{s}', f'c_arm_twist_offset.{s}': f'shoulder.{s}',
                  f'forearm_stretch.{s}': f'arm_stretch.{s}', f'forearm_twist.{s}': f'arm_stretch.{s}', f'hand.{s}': f'forearm_stretch.{s}',
                  f'thigh_stretch.{s}': 'root.x', f'thigh_twist.{s}': 'root.x', f'leg_stretch.{s}': f'thigh_stretch.{s}',
                  f'leg_twist.{s}': f'thigh_stretch.{s}', f'foot.{s}': f'leg_stretch.{s}', f'toes_01.{s}': f'foot.{s}'})
        M.update({f'shoulder.{s}': f'clavicle_{s}', f'arm_stretch.{s}': f'upperarm_{s}', f'c_arm_twist_offset.{s}': f'upperarm_{s}',
                  f'forearm_stretch.{s}': f'lowerarm_{s}', f'forearm_twist.{s}': f'lowerarm_{s}', f'hand.{s}': f'hand_{s}',
                  f'thigh_stretch.{s}': f'thigh_{s}', f'thigh_twist.{s}': f'thigh_{s}', f'leg_stretch.{s}': f'calf_{s}',
                  f'leg_twist.{s}': f'calf_{s}', f'foot.{s}': f'foot_{s}', f'toes_01.{s}': f'ball_{s}'})
        for fg in ('pinky', 'ring', 'middle', 'index'):
            P[f'c_{fg}1_base.{s}'] = f'hand.{s}'; P[f'{fg}1.{s}'] = f'c_{fg}1_base.{s}'
            P[f'c_{fg}2.{s}'] = f'{fg}1.{s}'; P[f'c_{fg}3.{s}'] = f'c_{fg}2.{s}'
            M.update({f'{fg}1.{s}': f'{fg}_01_{s}', f'c_{fg}2.{s}': f'{fg}_02_{s}', f'c_{fg}3.{s}': f'{fg}_03_{s}'})
        P[f'thumb1.{s}'] = f'hand.{s}'; P[f'c_thumb2.{s}'] = f'thumb1.{s}'; P[f'c_thumb3.{s}'] = f'c_thumb2.{s}'
        M.update({f'thumb1.{s}': f'thumb_01_{s}', f'c_thumb2.{s}': f'thumb_02_{s}', f'c_thumb3.{s}': f'thumb_03_{s}'})
    missing = [k for k in keep if k not in P]
    print('unmapped deform bones (kept at rest under root):', missing)
    for k in missing:
        P[k] = 'root.x'
    keep = [k for k in keep]
    pmap = P
    hip = 'root.x'
    # drop the katana and sheath (not skinned) for Musashi
for o in list(bpy.data.objects):
    if o.type == 'MESH' and len(o.data.polygons) == 0:
        bpy.data.objects.remove(o, do_unlink=True)

rig, skinned = R.clean_rig(arm, keep, pmap, name=which.upper())
print('skinned', [(o.name, len(o.data.polygons)) for o in skinned])
src, acts = R.load_ual()
need = set(v for v in M.values() if v) | {'pelvis'}
clips = {}
for c in ('Idle_Loop', 'Walk_Loop', 'Sword_Dash', 'Death01', 'Idle_Talking_Loop'):
    clips[c] = R.sample_clip(src, acts[c], sorted(need))
    print(c, clips[c]['frames'])
rt = R.Retarget(src, rig, M, hip_dst=hip)
T = R.Timeline(clips)
T.add('Idle_Loop', 1, 40, loop=True).add('Walk_Loop', 40, 100, loop=True).add('Sword_Dash', 100, 150).add('Death01', 150, 220).add('Idle_Talking_Loop', 220, 260, loop=True)
R.bake(rig, rt, T, 1, 260)
bpy.data.objects.remove(src, do_unlink=True)
sc = bpy.context.scene
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (1.2, -4.2, 1.3); cam.rotation_euler = (Vector((0, 0, 0.95)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 40
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.5; sun.rotation_euler = (0.9, 0.1, -0.5); sc.collection.objects.link(sun)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.6, 0.65, 0.75, 1)
bpy.ops.mesh.primitive_plane_add(size=20)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.render.resolution_x = 360; sc.render.resolution_y = 640
for f in (20, 75, 120, 135, 190, 240):
    sc.frame_set(f); sc.render.filepath = f'{out}/{which}_{f:03d}.png'; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{which}_rig.blend')
print('DONE')
