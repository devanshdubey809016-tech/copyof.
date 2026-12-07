#!/bin/bash
# deflicker every finished shot into renders_df/ (skips shots already done and newer than the render)
cd "${VIDEO_ROOT:-$(dirname "$0")/..}"
for d in renders/S??; do s=$(basename $d); [ -f renders/$s.done ] || continue
  if [ -d renders_df/$s ] && [ renders_df/$s -nt renders/$s.done ]; then continue; fi
  rm -rf renders_df/$s; python3 ${PIPELINE:-../../pipeline}/deflicker.py renders/$s renders_df/$s --sigma 14 --radius 2 > /dev/null && echo "df $s"
done
