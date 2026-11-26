#!/bin/sh
# usage: render_all.sh [ids...]  (default: all shots). Resumable: render_shot.py skips frames that already exist in renders/<id>/.
cd "$(dirname "$0")/../../.."
P=projects/video_011
IDS="$*"; [ -z "$IDS" ] && IDS=$(python3 -c "import json;print(' '.join(x['id'] for x in json.load(open('$P/storyboard/shots.json'))['shots']))")
for s in $IDS; do echo "== $s $(date +%T)"; ~/work/venv313/bin/python production_engine/rendering/render_shot.py $P $s 2>&1 | grep -E '^\{"shot"|Traceback|Error' ; done
echo ALLDONE $(date +%T)
