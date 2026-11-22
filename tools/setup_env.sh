#!/usr/bin/env bash
# One-command environment setup for a NEW chat/session. Idempotent: installs only what is missing.
# Usage: bash tools/setup_env.sh        (run from the repo root; takes ~1-3 min on a fresh workspace, seconds if already set up)
set -u
cd "$(dirname "$0")/.."
ok(){ echo "[ok]   $1"; }; inst(){ echo "[inst] $1"; }
# 1. Three.js (npm ci only if missing)
if [ -d production_engine/threejs/node_modules/three ] || [ -d node_modules/three ]; then ok "three.js"; else inst "three.js"; (cd production_engine/threejs && npm ci --silent); fi
# 2. Python packages (import-name:pip-name)
need=""
for p in bpy:bpy==5.3.* faster_whisper:faster-whisper playwright:playwright psutil:psutil cv2:opencv-python-headless PIL:pillow OpenEXR:OpenEXR numpy:numpy scipy:scipy; do
  mod="${p%%:*}"; pkg="${p#*:}"
  python3 -c "import $mod" 2>/dev/null && ok "py:$mod" || { need="$need $pkg"; }
done
[ -n "$need" ] && { inst "pip:$need"; pip install -q --break-system-packages $need; }
# 3. Browser, ffmpeg, font
if [ -x /usr/bin/google-chrome ]; then ok "chrome"; else inst "chromium"; python3 -m playwright install chromium; fi
command -v ffmpeg >/dev/null && ok "ffmpeg" || echo "[WARN] ffmpeg missing: install it (apt-get install -y ffmpeg) or use imageio-ffmpeg"
fc-list | grep -qi montserrat && ok "font Montserrat (captions)" || echo "[WARN] Montserrat font missing: captions fall back to default font"
echo "Setup check done."
