# Video production ecosystem — instructions for Claude

This repository is a production system for voiceover-driven animated videos: **fully 3D-shaded characters inside detailed 3D
environments**. Current delivery (since 2026-11-28): a standalone **Blender + Cycles-only** repo per video, rendered on the user's own GPU (see Delivery rule
below). The older Three.js pipeline (`production_engine/`, videos 001/002) is kept as legacy. The user supplies a script + voiceover; we deliver the video.

0. **New chat/session? Run `bash tools/setup_env.sh` first** (installs only what is missing: bpy, faster-whisper, numpy/scipy, etc.; Three.js only for legacy). Do not reinstall piece by piece.
1. Binding requirements: `documentation/MASTER_DIRECTIVE.md` (read once per session; key rules below).
2. Procedure: `documentation/PRODUCTION_GUIDE.md` — read it, then only the specific docs a step needs.
3. Resume point for a video: `projects/video_NNN/STATUS.md` (update it at the end of every session).

Key rules (from the directive):
- Quality first; save tokens by not rediscovering things, never by lowering visual quality, story clarity or QA.
- Every video gets **completely new major environments and story-specific major assets**. Only small generic objects from
  `generic_asset_library/` may be reused, and only when they fit (scale, era, style, materials). Never edit a master asset.
- Characters: **fully 3D-shaded and detailed** (user decisions 2026-11-22 / 2026-11-28): stylised, expressive, consistent, natural skin tones,
  lit by the scene — `vidkit.Character` body v2 (sculpted torso, real hands and fingers, shoes, lids, lips, garment details); probe close-ups of
  face/hands/costume before use; costumes fit the story. See "Character standard" in `documentation/STANDALONE_BLENDER_REPOS.md`.
  (Legacy Three.js pipeline: `character3d.js`, `"character_style"` in shots.json; `"2d"` only for videos 001/002.)
- The voiceover is the timing authority; **never alter it** (user rule, reaffirmed 2026-11-28: no pause cuts, EQ or effects on the voice; only add
  background music + SFX).
- Never overwrite `reference/benchmarks/` or another project. Engine changes: test on `projects/_engine_test`, record them in
  `documentation/` (decision / lesson / known issue), then commit.
- Report measured numbers only; state whether rendering was CPU (this workspace has no GPU) or GPU (the user's machine).
- A finished render is not a finished video: do the visual review (and `qa_video.py` on any MP4 the user sends back).
- **Detail standard** (user rule 2026-11-28): every set at least as dense and detailed as the pure-Cycles benchmark
  (`reference/benchmarks/blender_pure/`): textured surfaces, layered dressing, visible practicals, glass/liquid/metal, life outside windows and in
  the air. Built with the vidkit detail kit; see "Detail standard" in `documentation/STANDALONE_BLENDER_REPOS.md`.
- **Integrity gate** (user rule 2026-11-28): nothing inside anything (characters, props, walls, floors, each other), nothing floating, no broken
  meshes. `CHECK=1 BUILD_ONLY=1 python3 scene.py` must report 0 problems before any push. See "Integrity gate" in the STANDALONE doc.
- **No camera shake** (user rule 2026-11-29): no shake rigs, handheld wobble or jitter in any video; intensity comes from grade, cutting
  and staging. Rendered videos with shake: stabilise per shot without re-render (see "Post-production" in the STANDALONE doc).
- **Characters/objects on hold** (user 2026-11-29, after the Musashi render): the procedural `vidkit.Character` style and its objects are rejected
  ("a lot of issues with objects"). Agree a new approach with the user before the next video. Review: "Musashi render review" in the STANDALONE doc.
- **No captions in the video** (user rule 2026-11-28, replaces the old burnt-in caption rule): Blender renders and render.sh deliver a clean video.
  Captions only on request, as a separate post step (`tools/burn_captions.py`).
- **Realism standard** (user rule 2026-11-28): physically motivated light (physical sky + real sun, window/practical light in interiors),
  readable shadows, depth (DOF, local atmosphere), PBR materials with real reflections, realistic lit volumes, no flat cartoon brightness.
  See "Realism standard" in `documentation/STANDALONE_BLENDER_REPOS.md`.
- Every video has **background music AND sound effects** (user rule 2026-11-22) and, since 2026-11-28, **the music, ambience and the picture
  change with every scene's mood** (calm, cheerful, serious, tension, intense, fight, sad, mystery, epic, horror, wonder): one `data/moods.json`
  drives the mood score + ambience (`tools/make_standalone_audio.py --score`) AND the per-scene grade/vignette/aberration/bloom/shake
  (`K.mood_look` in scene.py). One flat track or one flat look for a whole video is a failure. See "Mood standard" in the STANDALONE doc.
  SFX: a json list on the visible action times (`production_engine/audio/sfx_synth.py --list`). VO stays unaltered.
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
