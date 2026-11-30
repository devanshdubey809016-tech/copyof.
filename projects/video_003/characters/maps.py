"""Bone maps (library rig -> Quaternius UAL source bones) and parent maps for clean_rig, shared by prep_chars.py and animate.py."""
SIDE = {'l': 'Left', 'r': 'Right'}


def kojiro_map():
    """grab3d 'samurai-rigged' (Mixamo-style names)."""
    M = {'Hips': 'pelvis', 'Spine02': 'spine_01', 'Spine01': 'spine_02', 'Spine': 'spine_03', 'neck': 'neck_01', 'Head': 'Head'}
    for s, S in SIDE.items():
        M.update({f'{S}Shoulder': f'clavicle_{s}', f'{S}Arm': f'upperarm_{s}', f'{S}ForeArm': f'lowerarm_{s}', f'{S}Hand': f'hand_{s}',
                  f'{S}UpLeg': f'thigh_{s}', f'{S}Leg': f'calf_{s}', f'{S}Foot': f'foot_{s}', f'{S}ToeBase': f'ball_{s}'})
        for fg in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb'):
            for k in (1, 2, 3):
                M[f'{S}Hand{fg}{k}'] = f'{fg.lower()}_0{k}_{s}'
    return M, 'Hips'


def ronin_maps(keep):
    """BlenderKit ronin (Auto-Rig Pro deform bones) -> (mapping, parent map, hip bone)."""
    P = {'root.x': None, 'spine_01.x': 'root.x', 'spine_02.x': 'spine_01.x', 'spine_03.x': 'spine_02.x', 'neck.x': 'spine_03.x', 'head.x': 'neck.x'}
    M = {'root.x': 'pelvis', 'spine_01.x': 'spine_01', 'spine_02.x': 'spine_02', 'spine_03.x': 'spine_03', 'neck.x': 'neck_01', 'head.x': 'Head'}
    for s in ('l', 'r'):
        # The ARP deform bones are positioned by constraints in the source rig (COPY_LOCATION / STRETCH_TO), not by hierarchy:
        # geometrically they form SERIES chains (each head on the previous tail). The clean rig must parent them in series, or a
        # rotation-only retarget leaves every second segment pivoting at its rest position (torn limbs / stretched clothes, found
        # 2026-11-30 by the chain-gap + edge-stretch gates).
        P.update({f'shoulder.{s}': 'spine_03.x', f'c_arm_twist_offset.{s}': f'shoulder.{s}', f'arm_stretch.{s}': f'c_arm_twist_offset.{s}',
                  f'forearm_stretch.{s}': f'arm_stretch.{s}', f'forearm_twist.{s}': f'forearm_stretch.{s}', f'hand.{s}': f'forearm_twist.{s}',
                  f'thigh_twist.{s}': 'root.x', f'thigh_stretch.{s}': f'thigh_twist.{s}', f'leg_stretch.{s}': f'thigh_stretch.{s}',
                  f'leg_twist.{s}': f'leg_stretch.{s}', f'foot.{s}': f'leg_twist.{s}', f'toes_01.{s}': f'foot.{s}'})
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
    for k in keep:
        P.setdefault(k, 'root.x')
    return M, P, 'root.x'


HANDS = {'kojiro': ('LeftHand', 'RightHand'), 'ronin': ('hand.l', 'hand.r')}
HEADS = {'kojiro': 'Head', 'ronin': 'head.x'}
HIPS = {'kojiro': 'Hips', 'ronin': 'root.x'}
SPINE = {'kojiro': ('Spine02', 'Spine01', 'Spine'), 'ronin': ('spine_01.x', 'spine_02.x', 'spine_03.x')}
