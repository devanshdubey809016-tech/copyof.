#!/usr/bin/env bash
# Start a new video from the video_004 template.  Usage: bash tools/new_project.sh video_005 /path/to/vo.wav
# Copies the per-video scripts (world, shots, mix, post, captions, queue) to edit for the new story, stores the VO + its hash.
set -eu
cd "$(dirname "$0")/.."
NAME=$1; VO=$2; P=projects/$NAME
[ -e "$P" ] && { echo "$P exists"; exit 1; }
mkdir -p $P/scripts $P/data $P/audio $P/assets $P/chars $P/renders $P/qa $P/out
cp projects/video_004/scripts/*.py projects/video_004/scripts/*.sh $P/scripts/
cp "$VO" $P/audio/vo.wav; sha256sum $P/audio/vo.wav | cut -d' ' -f1 > $P/audio/vo.sha256
cat > $P/STATUS.md <<S
# $NAME — status
- [ ] VO analysed (data/asr.json)   - [ ] shot plan + continuity.json   - [ ] world.blend   - [ ] sprites + shots previewed
- [ ] test gate (shimmer)           - [ ] full render                    - [ ] mix + captions - [ ] final QA + stills looked at
S
echo "export VIDEO_ROOT=$PWD/$P   # then: python3 \$VIDEO_ROOT/scripts/asr.py"
echo "Edit scripts/world.py, shots.py, shots_b.py, mix.py (cue sheet), captions.py (SCRIPT), post.py (TYPES/GRADE) for the new story."
