#!/bin/sh
# usage: probe_all.sh "s03 s04 ..."  -> renders the middle frame of each shot into reports/probe/<id>/
cd "$(dirname "$0")/../../.."
P=projects/video_011
for s in $1; do
  f=$(python3 -c "import json;S={x['id']:x for x in json.load(open('$P/storyboard/shots.json'))['shots']};x=S['$s'];print(int((x['end']-x['start'])*30*0.55))")
  rm -rf $P/reports/probe/$s; ~/work/venv313/bin/python production_engine/rendering/render_shot.py $P $s --frames $f --out $P/reports/probe/$s > /dev/null 2>&1
done
