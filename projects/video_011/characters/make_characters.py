"""video_011 character designs -> characters/<id>.json (3D style). Run: python3 make_characters.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
def ch(id, h, skin, hair, hs, hw, gt, gc, sl, pants, extra=None, boots=True, acc=None):
    g = dict(type=gt, color=gc, pockets=True); g.update(extra or {})
    d = dict(id=id, height=h, build=dict(shoulders=1.0, head=1.0, hips=1.0), palette=dict(skin=skin, skinShade=[round(v * 0.76, 3) for v in skin]),
             hair=dict(style=hs, color=hair), headwear=hw, garment=g, sleeves=sl, pants=pants, boots=boots, render='3d')
    if acc: d['accessories'] = acc
    return d
C = {}
C['owner'] = ch('owner', 1.70, [0.80, 0.60, 0.46], [0.55, 0.55, 0.55], 'short', dict(type='none'), 'sweater', [0.42, 0.43, 0.46], 'long', [0.20, 0.22, 0.28], dict(collar='shirt', buttons=4), acc=[dict(type='glasses', color=[0.1, 0.1, 0.1])])
C['manager'] = ch('manager', 1.78, [0.93, 0.74, 0.62], [0.25, 0.17, 0.10], 'short', dict(type='cap', color=[0.78, 0.15, 0.12]), 'vest', [0.78, 0.15, 0.12], 'short', [0.18, 0.19, 0.23], dict(collar='round'), acc=[dict(type='badge', color=[0.95, 0.95, 0.95])])
C['teen_a'] = ch('teen_a', 1.72, [0.72, 0.52, 0.40], [0.06, 0.05, 0.04], 'short', dict(type='beanie', color=[0.10, 0.10, 0.12]), 'jacket', [0.16, 0.18, 0.30], 'long', [0.12, 0.12, 0.14])
C['teen_b'] = ch('teen_b', 1.76, [0.93, 0.78, 0.66], [0.62, 0.40, 0.15], 'curly', dict(type='none'), 'jacket', [0.70, 0.18, 0.14], 'long', [0.20, 0.22, 0.30])
C['teen_c'] = ch('teen_c', 1.66, [0.55, 0.38, 0.28], [0.04, 0.03, 0.03], 'buzz', dict(type='cap', color=[0.92, 0.92, 0.92]), 'jacket', [0.20, 0.45, 0.30], 'long', [0.18, 0.18, 0.20])
C['teen_d'] = ch('teen_d', 1.68, [0.90, 0.70, 0.56], [0.10, 0.07, 0.05], 'long', dict(type='none'), 'jacket', [0.85, 0.65, 0.15], 'long', [0.14, 0.15, 0.20])
C['shopper_old'] = ch('shopper_old', 1.66, [0.88, 0.70, 0.58], [0.82, 0.82, 0.80], 'short', dict(type='cap', color=[0.35, 0.30, 0.25]), 'coat', [0.45, 0.34, 0.24], 'long', [0.22, 0.22, 0.24], dict(hem=0.62, collar='high', buttons=4))
C['shopper_old2'] = ch('shopper_old2', 1.58, [0.86, 0.66, 0.54], [0.85, 0.85, 0.88], 'bun', dict(type='none'), 'sweater', [0.55, 0.30, 0.45], 'long', [0.30, 0.28, 0.30], dict(collar='round'), acc=[dict(type='scarf', color=[0.85, 0.80, 0.60])])
C['commuter'] = ch('commuter', 1.74, [0.78, 0.58, 0.45], [0.10, 0.08, 0.07], 'short', dict(type='none'), 'coat', [0.25, 0.28, 0.35], 'long', [0.15, 0.15, 0.18], dict(hem=0.7, collar='high'))
for k, v in C.items(): json.dump(v, open(os.path.join(HERE, f'{k}.json'), 'w'), indent=1)
