"""Resumable render driver: python3 render_next.py [total_budget_s]  -> renders missing frames shot by shot until the budget is used (init ~17 s per shot launch)."""
import json, glob, subprocess, sys, time, os
T0 = time.time(); TOTAL = float(sys.argv[1]) if len(sys.argv) > 1 else 265
P = 'projects/video_011'; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..'))
PY = os.path.expanduser('~/work/venv313/bin/python')
# never run two renders at once (one core): wait while another render_shot.py is alive
while subprocess.run(['pgrep', '-f', 'render_shot.py'], capture_output=True).returncode == 0 and time.time() - T0 < TOTAL - 60: time.sleep(5)
for s in json.load(open(P + '/storyboard/shots.json'))['shots']:
    n = int(round((s['end'] - s['start']) * 30)); have = len(glob.glob(f"{P}/renders/{s['id']}/0*.png"))
    if have >= n: continue
    left = TOTAL - (time.time() - T0)
    if left < 40: break
    r = subprocess.run([PY, 'production_engine/rendering/render_shot.py', P, s['id'], '--budget', str(int(left - 8))], capture_output=True, text=True)
    print([l for l in r.stdout.splitlines() if l.startswith('{"shot"')][-1:])
done = sum(1 for s in json.load(open(P + '/storyboard/shots.json'))['shots'] if len(glob.glob(f"{P}/renders/{s['id']}/0*.png")) >= int(round((s['end'] - s['start']) * 30)))
print('shots complete:', done, '/ 21')
