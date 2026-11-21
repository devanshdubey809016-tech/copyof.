#!/bin/sh
# Render shots to completion (resumable chunks). Usage: render_queue.sh LOGNAME s01 s02 ...
cd "$(dirname "$0")/../../.." ; LOG=/tmp/rq_$1.log; shift
for s in "$@"; do
  for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
    out=$(python3 production_engine/rendering/render_shot.py projects/video_003 $s --budget 560 2>&1 | grep '"shot"' | tail -1)
    echo "$(date +%H:%M:%S) $out" >> $LOG
    echo "$out" | grep -q '"missing": 0' && break
  done
done
echo "$(date +%H:%M:%S) DONE" >> $LOG
