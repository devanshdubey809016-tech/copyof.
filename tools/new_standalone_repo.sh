#!/usr/bin/env bash
# Create the working folder for a per-video standalone Blender repo (outside this production repo).
# Usage: bash tools/new_standalone_repo.sh OWNER/REPO      -> /home/claude/video_repos/REPO with the template copied in
# Then: write scene.py, run tools/make_standalone_audio.py into it, test-render a few frames (TEST=1 FRAMES=..),
#       and push:  git -C DIR push "https://x-access-token:${GH_TOKEN}@github.com/OWNER/REPO.git" main   (token from the user, never written to disk)
set -euo pipefail
REPO="$1"; NAME="${REPO#*/}"; DIR="/home/claude/video_repos/$NAME"
mkdir -p "$DIR"
cp -r "$(dirname "$0")/../blender_standalone/template/." "$DIR/"
rm -rf "$DIR/frames" "$DIR/final_video.mp4" "$DIR/__pycache__"
cd "$DIR" && { [ -d .git ] || git init -q -b main; }
echo "$DIR"
