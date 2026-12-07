#!/bin/bash
# sequential full renders; usage: queue.sh S02 S03 ...
cd "${VIDEO_ROOT:-$(dirname "$0")/..}"
for s in "$@"; do
  if [ -f renders/$s.done ]; then continue; fi
  echo "START $s $(date +%T)" >> renders/queue.log
  python3 scripts/shots.py $s full > renders/$s.log 2>&1 && touch renders/$s.done
  echo "END $s $(date +%T) $(grep DONE renders/$s.log)" >> renders/queue.log
done
