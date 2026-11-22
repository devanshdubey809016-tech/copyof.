"""video_006 / deck: the freighter MV CORAL MERIDIAN at deck level (bow +X, port +Y, main deck z = 0). Staging area = open deck
between the house front (x = -42) and hatch 1 (x = -36), full beam. Hull modelled down to z = -8.5 (the ocean effect covers the rest).
Harbour backdrop `port_*` far ahead to starboard (hidden in storm/night shots with shot `hide`).
States: storm (overcast, soft high key), night (deck floodlights, black sky), morning (low warm sun ahead-starboard)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../../production_engine/blender')); sys.path.insert(0, os.path.join(HERE, '../_shared'))
import envkit as K
import freighter as F

K.new_scene(world_color=(0.20, 0.22, 0.25), world_strength=1.0)
K.world_state('storm', (0.20, 0.22, 0.25), 1.0)
K.world_state('night', (0.012, 0.016, 0.026), 1.0)
K.world_state('morning', (0.55, 0.65, 0.80), 0.9)
F.build(K, 'hero', 'meridian', detail='deck', z_cut=-8.5)

# deck clutter in the staging area: hose box, fire hydrant, a coil of rope on the hatch-1 coaming side, deck lockers
red = K.mat_pbr('fire_red', color=(0.62, 0.08, 0.05), rough=0.5)
K.box('hose_box', (0.5, 0.9, 1.1), loc=(-41.6, -6.4, 0.55), mat=red, bevel=0.02)
K.cylinder('hydrant', 0.09, 0.8, loc=(-41.6, -5.5, 0.4), mat=red)
K.box('locker_p', (1.2, 0.7, 1.0), loc=(-41.3, 6.8, 0.5), mat=K.mat_pbr('locker', color=(0.62, 0.64, 0.62), rough=0.5), bevel=0.02)
rope = K.mat_pbr('rope', color=(0.55, 0.45, 0.28), rough=0.9)
K.lathe('rope_coil', [(0.18, 0.0), (0.42, 0.0), (0.46, 0.06), (0.42, 0.14), (0.18, 0.14), (0.16, 0.07), (0.18, 0.0)], loc=(-37.2, 6.6, 0.0), mat=rope, close_bottom=False)
# deck floodlights (fixtures; lit in the night state) on the house front and the crane pedestals
lamp = K.mat_emit('floodlamp', color=(1.0, 0.92, 0.75), strength=40.0, states=['night'])
for i, (loc, tgt) in enumerate((((-41.7, 4.5, 8.0), (-30, 2, 0)), ((-41.7, -4.5, 8.0), (-30, -2, 0)), ((-22.0, 0.0, 7.4), (-10, 0, 0)))):
    K.box(f'flood_fix_{i}', (0.35, 0.6, 0.4), loc=loc, mat=K.mat_pbr('fixture', color=(0.2, 0.2, 0.2), rough=0.5), collide=False, bevel=0.02)
    K.box(f'flood_lens_{i}', (0.04, 0.5, 0.3), loc=(loc[0] + 0.19, loc[1], loc[2]), mat=lamp, collide=False, bevel=0)
# mast navigation lights (night)
nav = K.mat_emit('navwhite', color=(1.0, 0.95, 0.85), strength=60.0, states=['night'])
K.cylinder('mastlight', 0.12, 0.3, loc=(52.0, 0, 13.6), mat=nav, collide=False)

# harbour backdrop ahead to starboard (morning): breakwater, lighthouse, quay cranes, low hills; far scenery = no lightmap
P = []
rock = K.mat_pbr('port_rock', color=(0.42, 0.40, 0.37), rough=0.9)
P.append(K.box('port_breakwater', (420, 14, 5), loc=(520, -230, 0.5), rot=(0, 0, 28), mat=rock, collide=False, bevel=0))
P.append(K.cylinder('port_lighthouse', 3.2, 26, loc=(330, -128, 13), mat=K.mat_pbr('port_lh', color=(0.85, 0.84, 0.80), rough=0.5), collide=False, r2=2.4))
P.append(K.cylinder('port_lh_band', 3.05, 4, loc=(330, -128, 18), mat=K.mat_pbr('port_lhred', color=(0.65, 0.1, 0.08), rough=0.5), collide=False, r2=2.75))
P.append(K.cylinder('port_lh_lamp', 2.0, 3, loc=(330, -128, 27.5), mat=K.mat_pbr('port_lhlamp', color=(0.2, 0.2, 0.18), rough=0.3), collide=False))
P.append(K.box('port_quay', (600, 60, 4), loc=(900, -420, 1.0), rot=(0, 0, 28), mat=K.mat_pbr('port_concrete', color=(0.55, 0.54, 0.50), rough=0.85), collide=False, bevel=0))
for i in range(4):
    x, y = 820 + i * 70, -470 + i * 37
    P.append(K.box(f'port_crane_leg_{i}', (4, 18, 40), loc=(x, y, 22), rot=(0, 0, 28), mat=K.mat_pbr('port_cranec', color=(0.75, 0.45, 0.15), rough=0.5), collide=False, bevel=0))
    P.append(K.box(f'port_crane_boom_{i}', (6, 70, 4), loc=(x - 8, y + 20, 44), rot=(0, 0, 28), mat=K.mat_pbr('port_cranec', color=(0.75, 0.45, 0.15), rough=0.5), collide=False, bevel=0))
for i in range(6):
    P.append(K.box(f'port_shed_{i}', (60, 30, 12 + 3 * (i % 3)), loc=(760 + i * 75, -520 + i * 40, 6), rot=(0, 0, 28), mat=K.mat_pbr(f'port_shedc{i % 3}', color=[(0.6, 0.62, 0.65), (0.55, 0.35, 0.25), (0.7, 0.68, 0.6)][i % 3], rough=0.7), collide=False, bevel=0))
hill = K.mat_pbr('port_hill', color=(0.22, 0.30, 0.20), rough=0.95)
for i in range(7):
    P.append(K.cylinder(f'port_hill_{i}', 260 + 50 * (i % 3), 60 + 25 * (i % 2), loc=(1300 + i * 180, -700 + i * 160 - 300, -10), mat=hill, collide=False, verts=24, r2=60, bevel=0))
for o in P:
    o['no_lightmap'] = True

# lights: one mask key per state (+ floods at night)
K.light('sun_storm', 'SUN', rot=(18, 10, 40), power=0.9, color=(0.86, 0.9, 1.0), radius=22, states=['storm'])
K.light('sun_morning', 'SUN', rot=(76, 0, 52), power=3.2, color=(1.0, 0.80, 0.58), radius=1.5, states=['morning'])
K.light('flood_a', 'SPOT', loc=(-41.4, 4.5, 8.0), target=(-31, 1.0, 0), power=9000, color=(1.0, 0.9, 0.72), radius=0.25, spot_deg=95, blend=0.6, states=['night'])
K.light('flood_b', 'SPOT', loc=(-41.4, -4.5, 8.0), target=(-31, -1.0, 0), power=9000, color=(1.0, 0.9, 0.72), radius=0.25, spot_deg=95, blend=0.6, states=['night'])
K.light('flood_c', 'SPOT', loc=(-21.6, 0.0, 7.4), target=(-6, 0, 0), power=9000, color=(1.0, 0.9, 0.72), radius=0.25, spot_deg=100, blend=0.6, states=['night'])
K.probe('probe_deck', (-36, 0, 3.0), (-60, -12, -9), (60, 12, 18))
K.save(__file__)
