#!/usr/bin/env bash
# One-command environment setup for a new session. Idempotent: installs only what is missing.
# Usage: bash tools/setup_env.sh   (from the repo root)
set -u
cd "$(dirname "$0")/.."
ok(){ echo "[ok]   $1"; }; inst(){ echo "[inst] $1"; }
need=""
for p in bpy:bpy==5.2.* skia:skia-python cv2:opencv-python-headless PIL:pillow numpy:numpy scipy:scipy faster_whisper:faster-whisper; do
  mod="${p%%:*}"; pkg="${p#*:}"
  python3 -c "import $mod" 2>/dev/null && ok "py:$mod" || need="$need $pkg"
done
[ -n "$need" ] && { inst "pip:$need"; pip install -q --break-system-packages $need; }
command -v ffmpeg >/dev/null && ok "ffmpeg" || { inst "ffmpeg"; (apt-get install -y -qq ffmpeg >/dev/null 2>&1 || echo "[WARN] install ffmpeg"); }
ffmpeg -hide_banner -filters 2>/dev/null | grep -q " subtitles " && ok "ffmpeg libass (captions)" || echo "[WARN] ffmpeg without libass: captions cannot be burnt"
F=pipeline/fonts/Poppins-ExtraBold.ttf
[ -f "$F" ] && ok "font Poppins ExtraBold" || echo "[WARN] $F missing (OFL font, download from Google Fonts into pipeline/fonts/)"
echo "Setup check done."
