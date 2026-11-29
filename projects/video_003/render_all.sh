#!/bin/bash
# Full render of video_003 with the glTF hybrid engine (CPU here: Chrome + llvmpipe; no GPU in this workspace).
# Resumable: each shot renders PNG frames, is encoded to renders/shots/<id>.mp4 (720x1280, crf 14) and its PNGs are deleted.
# Then: concat -> Lanczos upscale to 1080x1920 -> mux with audio.wav (VO unaltered + mood score + SFX).
#   bash render_all.sh [SHOT ...]      (no args = all shots in storyboard/shots.json)
set -e
cd "$(dirname "$0")"
P=/home/claude/video-production
SHOTS=${@:-$(python3 -c "import json;print(' '.join(s['id'] for s in json.load(open('storyboard/shots.json'))['shots'] if s['id'].startswith('S')))")}
mkdir -p renders/shots
for s in $SHOTS; do
  out=renders/shots/$s.mp4
  [ -s "$out" ] && { echo "skip $s"; continue; }
  t0=$(date +%s)
  until python3 $P/production_engine/rendering/render_shot.py . $s --page render_gltf.html --out renders/frames/$s >> renders/$s.log 2>&1 \
        && python3 -c "import json,sys;d=[json.loads(l) for l in open('renders/$s.log') if l.startswith('{\"shot\"')];sys.exit(0 if d and d[-1]['missing']==0 else 1)"; do
    echo "retry $s (resumes from the frames already on disk)"; sleep 3
  done
  ffmpeg -v error -y -framerate 30 -i renders/frames/$s/%05d.png -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p renders/shots/$s.tmp.mp4
  mv renders/shots/$s.tmp.mp4 $out && rm -rf renders/frames/$s
  echo "$s $(( $(date +%s) - t0 )) s"
done
ls renders/shots/S*.mp4 | sort | sed "s#^#file '$PWD/#;s#\$#'#" > renders/concat.txt
ffmpeg -v error -y -f concat -safe 0 -i renders/concat.txt -c copy renders/video_720.mp4
ffmpeg -v error -y -i renders/video_720.mp4 -vf scale=1080:1920:flags=lanczos -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p renders/video_1080.mp4
ffmpeg -v error -y -i renders/video_1080.mp4 -i build/audio/audio.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest renders/musashi_ganryujima.mp4
echo DONE
