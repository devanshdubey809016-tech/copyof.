#!/bin/sh
# usage: render_next.sh [budget_s]  -> renders missing frames of the first incomplete shot (resumable). Call repeatedly until it prints ALL_DONE.
cd "$(dirname "$0")/../../.."
P=projects/video_011; B=${1:-240}
N=$(python3 - <<'PY'
import json, glob, os
P = 'projects/video_011'
for s in json.load(open(P + '/storyboard/shots.json'))['shots']:
    n = int(round((s['end'] - s['start']) * 30)); have = len(glob.glob(f"{P}/renders/{s['id']}/0*.png"))
    if have < n: print(s['id']); break
else: print('ALL_DONE')
PY
)
echo "next: $N"
[ "$N" = ALL_DONE ] && exit 0
~/work/venv313/bin/python production_engine/rendering/render_shot.py $P $N --budget $B 2>&1 | grep -E '^\{"shot"' | tail -1
