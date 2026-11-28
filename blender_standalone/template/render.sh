#!/usr/bin/env bash
# Renders the video with headless Blender (Cycles, GPU: OPTIX -> CUDA fallback) and muxes ./audio.wav into final_video.mp4.
# Usage: bash render.sh            (resumable: re-run after an interruption and finished frames are kept)
#        TEST=1 bash render.sh     (quick quarter-resolution preview)
# Tip over SSH: run inside tmux or `nohup bash render.sh > render.log 2>&1 &` so a dropped connection doesn't stop it.
set -euo pipefail
cd "$(dirname "$0")"
BLENDER="${BLENDER:-blender}"

mkdir -p frames

"$BLENDER" -b -P scene.py

N=$(ls frames/frame_*.png 2>/dev/null | wc -l)
if [ "$N" -eq 0 ]; then echo "ERROR: no frames were rendered in ./frames" >&2; exit 1; fi
if [ ! -s audio.wav ]; then echo "ERROR: audio.wav is missing" >&2; exit 1; fi
EMPTY=$(find frames -name 'frame_*.png' -size 0 | wc -l)
if [ "$EMPTY" -ne 0 ]; then echo "ERROR: $EMPTY empty placeholder frames (render interrupted?) - delete them and re-run" >&2; exit 1; fi
echo "frames: $N  audio: $(du -h audio.wav | cut -f1)"

ffmpeg -y -framerate 30 -i frames/frame_%04d.png -i audio.wav -c:v libx264 -pix_fmt yuv420p -crf 16 -c:a aac -b:a 192k -shortest final_video_clean.mp4
# captions are a post step (house style, word-timed): burnt from captions.ass in seconds; restyling never needs a Blender re-render
if [ -f captions.ass ]; then
  ffmpeg -y -i final_video_clean.mp4 -vf "ass=captions.ass:fontsdir=fonts" -c:v libx264 -pix_fmt yuv420p -crf 16 -c:a copy -movflags +faststart final_video.mp4
else
  cp final_video_clean.mp4 final_video.mp4
fi

echo "DONE: final_video.mp4"
