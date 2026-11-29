# video_003 — Musashi vs Kojiro (Ganryujima 1612) — STATUS
**Delivered 2026-11-30**: `renders/musashi_ganryujima.mp4` (1080x1920, 30 fps, 61.2 s, 1836 frames; AAC 192k; VO unaltered + mood score + SFX).
Rendered on CPU in this workspace (Chrome + llvmpipe, glTF hybrid engine v2, 2 motion-blur sub-frames): first pass 5.3 h + re-renders 2.1 h = ~7.5 h.
Flicker (tools/flicker_check.py, whole video): pop 0.21 % average (previous Musashi video: 0.38 %, worst 4.18 %).

## Rebuild
set: `set/build_set.py OUT` (bake ~15 min) · characters: `characters/prep_chars.py all OUT` -> `mesh_audit.py --fix` -> `cloth_fix.py` (ronin family)
· performance: `characters/animate.py -- CHARDIR SETDIR OUTDIR` · shots: `storyboard/make_shots.py tracks.json` · audio: `tools/make_standalone_audio.py`
· frames: `render_all.sh` (resumable). Build outputs live in `build/` (symlink to /home/claude/work/musashi3, not in git).

## Fixes made during review (all in code)
scabbard-tip scrap (debris_check: 0 stray verts), double-sided armour shells (shin hole), clothing poke-through (hidden layers removed,
kimono tucked, haori takes kimono weights, single-sided thick shells), real sword draw (S11), boat-follow cameras (S02/S08),
motion-blur sub-frames clamped to the shot + teleport cuts on the frame grid (ghost first frames), "doesn't flinch" still (S18),
black-frame guard in render_shot.py (lost GL context after OOM wrote black frames into S14).

## Known minor
small dark crease on the hakama at the knee in the deepest lunge (~0.5 s, S19/S20); fast action shots measure 0.5-0.7 % pop (motion).
