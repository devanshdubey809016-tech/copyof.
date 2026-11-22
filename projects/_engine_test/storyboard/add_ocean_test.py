"""Adds/refreshes test shot o01 (ocean + sky + rain + splash + a hull riding the waves) in _engine_test/storyboard/shots.json."""
import json, os, sys
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
sys.path.insert(0, REPO + '/production_engine/utilities'); import ocean as O
P = REPO + '/projects/_engine_test/storyboard/shots.json'; plan = json.load(open(P))
W = O.preset('storm', scale=0.8, seed_dir=200)
keys = O.ride_keys(W, 0, 4, 30, pos=(40, 10), heading=100, length=30, beam=6, response=1.4, damping=0.4, step=2)
shot = {"id": "o01", "start": 0, "end": 4, "env": "sea_test", "state": "default", "caption": {"y": 0.2},
  "camera": {"keys": [{"t": 0, "pos": [-2, -2, 3.8], "target": [40, 10, 1.5], "fov": 50}, {"t": 1.9, "pos": [-2, -1, 3.9], "target": [40, 12, 1.2], "fov": 46}, {"t": 2.0, "pos": [0, 0, 16], "target": [80, 30, 0], "fov": 50}, {"t": 4, "pos": [0, 0, 16.2], "target": [80, 32, 0], "fov": 50}], "far": 3000, "near": 0.1, "shake": 0.3},
  "objects": [{"name": "hull", "keys": keys}],
  "effects": [{"type": "sky", "zenith": [0.03, 0.035, 0.045], "horizon": [0.2, 0.22, 0.24], "cloud": [0.22, 0.23, 0.25], "cloud_dark": [0.035, 0.04, 0.05], "cover": 0.8,
               "wall": {"dir": 25, "width": 50, "height": 0.35}, "flash": [[1.5, 0.25, 3.0, 20, 18]]},
              {"type": "ocean", "level": 0, "center": [0, 0], "waves": W, "fog": {"color": [0.2, 0.22, 0.24], "density": 0.004}, "foam_amount": 0.9, "env_intensity": 0.55},
              {"type": "rain", "box": [-8, 8, -8, 8, 0, 9], "count": 900, "speed": 9, "wind": 2.5, "opacity": 0.3},
              {"type": "splash", "at": [12, 4, 0.5], "t0": 0.8, "spread": 0.4, "count": 160, "dir": 180, "elev": 60, "cone": 50, "speed": 7, "life": 1.8, "size": 0.9, "color": [0.8, 0.83, 0.85], "opacity": 0.6}],
  "grade": {"exposure": 1.0, "vignette": 0.3, "flash": [[1.5, 0.25, 0.8]]}}
plan['shots'] = [s for s in plan['shots'] if s['id'] != 'o01'] + [shot]
json.dump(plan, open(P, 'w'), indent=1); print('o01 written', len(keys), 'hull keys')
