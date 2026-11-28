# Video production ecosystem — instructions for Claude

This repository is a production system for voiceover-driven animated videos: **fully 3D-shaded characters inside detailed 3D
environments**. Current delivery (since 2026-11-28): a standalone **Blender + Cycles-only** repo per video, rendered on the user's own GPU (see Delivery rule
below). The older Three.js pipeline (`production_engine/`, videos 001/002) is kept as legacy. The user supplies a script + voiceover; we deliver the video.

0. **New chat/session? Run `bash tools/setup_env.sh` first** (installs only what is missing: Three.js, bpy, Playwright, OpenCV, etc.). Do not reinstall piece by piece.
1. Binding requirements: `documentation/MASTER_DIRECTIVE.md` (read once per session; key rules below).
2. Procedure: `documentation/PRODUCTION_GUIDE.md` — read it, then only the specific docs a step needs.
3. Resume point for a video: `projects/video_NNN/STATUS.md` (update it at the end of every session).

Key rules (from the directive):
- Quality first; save tokens by not rediscovering things, never by lowering visual quality, story clarity or QA.
- Every video gets **completely new major environments and story-specific major assets**. Only small generic objects from
  `generic_asset_library/` may be reused, and only when they fit (scale, era, style, materials). Never edit a master asset.
- Characters: **fully 3D-shaded** (user decision 2026-11-22; replaces the old 2D/stickman rule): set `"character_style": "3d"` in shots.json;
  stylised, expressive, consistent, natural skin tones, lit by the scene (`production_engine/characters/character3d.js`); probe a close-up of
  face/hands/costume before use. Costumes fit the story. (`"2d"` = legacy engine for videos 001/002 only.)
- The voiceover is the timing authority; **never alter it** (user rule, reaffirmed 2026-11-28: no pause cuts, EQ or effects on the voice; only add
  background music + SFX).
- Never overwrite `reference/benchmarks/` or another project. Engine changes: test on `projects/_engine_test`, record them in
  `documentation/` (decision / lesson / known issue), then commit.
- Report measured numbers only; state whether rendering was software (SwiftShader) or GPU.
- A finished render is not a finished video: run `qa_video.py` and do the visual review.
- **No captions in the video** (user rule 2026-11-28, replaces the old burnt-in caption rule): Blender renders and render.sh deliver a clean video.
  Captions only on request, as a separate post step (`tools/burn_captions.py`).
- **Realism standard** (user rule 2026-11-28): physically motivated light (physical sky + real sun, window/practical light in interiors),
  readable shadows, depth (DOF, local atmosphere), PBR materials with real reflections, realistic lit volumes, no flat cartoon brightness.
  See "Realism standard" in `documentation/STANDALONE_BLENDER_REPOS.md`.
- Every video has **background music AND sound effects** (user rule 2026-11-22). Music: write `audio/music_cue.json` from the timing sheet
  (mood per sentence), `python3 tools/make_music.py` → mp3, set `plan.music`. SFX: add `sfx` lists to shots on the visible action frames
  (`production_engine/audio/sfx_synth.py --list`). `assemble.py` mixes both under the narration and reports a MANDATORY problem if either is missing.
  For past videos the user asked for music-only MP3s (no SFX), delivered as audio files, not new videos.
- **Delivery (user standard 2026-11-28): per-video standalone Blender+Cycles repo** (no Three.js): the user sends script + voiceover +
  repo name + access token; deliver `scene.py`, `vidkit.py`, `audio.wav`, `render.sh` (exact spec) on `main`. Read
  `documentation/STANDALONE_BLENDER_REPOS.md`. Template: `blender_standalone/template/`. Per-video code goes only to the user's repo; never store the token.
- Before pushing a video repo, pass the **Pre-render gate** in `documentation/STANDALONE_BLENDER_REPOS.md` (overlap test, look check, action
  animatic, flash budget, volumes, accessories, clean video with no captions, realism standard). Defects seen in the Two Suns render:
  `documentation/production_lessons/REVIEW_TWO_SUNS.md`.
- Keep user-facing messages short: deliver the MP4, no long reports unless asked.

Layout: `production_engine/` (Layer A) · `generic_asset_library/` (Layer B) · `projects/` (Layer C, one folder per video) ·
`documentation/` · `reference/benchmarks/` (frozen) · `tools/` (project / library / style board utilities).
