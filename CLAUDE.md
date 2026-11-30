# Video production ecosystem — instructions for Claude

This repository is a production system for voiceover-driven animated videos: **fully 3D-shaded characters inside detailed 3D
environments**. **LOCKED pipeline (user decision 2026-11-30): the glTF hybrid v2 pipeline of video_003** — library assets, Blender authoring +
solved staging, Three.js frames rendered here, MP4 delivered by Claude. Read `documentation/PIPELINE_LOCK.md` first; reference implementation
`projects/video_003/`. Legacy: standalone Blender+Cycles repos (2026-11-28) and the procedural Three.js engine (videos 001/002). The user supplies a
script + voiceover; we deliver the video.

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
- **Assets come from the connected 3D library** (user rule 2026-11-29, replaces "characters/objects on hold"): characters, props, plants,
  materials, HDRIs and animations are taken from the `3d` connector (search_assets -> get_asset -> download the bundle with curl). Do NOT model
  characters or major objects procedurally any more (the vidkit.Character / procedural-prop videos had broken, floating, blocky objects).
  Prefer CC0 (Poly Haven, ambientCG, Quaternius, Kenney, grab3d); report licences. Animations: Quaternius Universal Animation Library 1+2
  (CC0, 86 clips, UE-mannequin skeleton) retargeted onto the library characters. See `documentation/ASSET_LIBRARY_WORKFLOW.md`.
- **Claude renders and delivers the MP4** (user rule 2026-11-29): render here at 720x1280 and upscale to 1080x1920 (Lanczos, as in the
  benchmarks); total render time must stay <= 15 h. Improved hybrid workflow: Cycles bakes the static lighting (GI, AO, soft shadows),
  Three.js renders frames with real-time sun shadows for moving characters/objects. Sets must feel full and deep (foreground, midground,
  background layers), characters move (no standing still) and act with body language; costumes fit the role.
- **QA gates are mandatory** (user rule 2026-11-30, after weapons inside bodies and a boatman stuck in the boat reached the user):
  `production_engine/quality_control/qa_gate.py PROJECT --flicker <hardest shots>` must PASS before any long render (rig chains + edge stretch,
  mesh audit, debris, exact contact: props x bodies / bodies x boat / character pairs / terrain, cameras, timeline, VO hash, flicker clips), and
  `qa_render.py VIDEO --shots .. --vo ..` must PASS before delivery (format, black/frozen frames, cut ghosts, flicker, VO sync, loudness,
  full-res stills of every shot that Claude actually looks at). Staging is solved, never guessed (`production_engine/animation/contact_solver.py`).
- **Flicker gate** (user rule 2026-11-29): before any long render, render 20-40 frames of the hardest shots and run
  `tools/flicker_check.py` (motion-compensated pop %); show the user stills + test clips and get the go-ahead. Engine causes and fixes:
  `documentation/GLTF_HYBRID_ENGINE.md` (fixed shadow frustum, no per-frame grain, no z-fighting, specular floor, de-jittered clips,
  2-sub-frame motion blur).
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
- (LEGACY, superseded by the 2026-11-30 lock) **Delivery (user standard 2026-11-28): per-video standalone Blender+Cycles repo** (no Three.js): the user sends script + voiceover +
  repo name + access token; deliver `scene.py`, `vidkit.py`, `audio.wav`, `render.sh` (exact spec) on `main`. Read
  `documentation/STANDALONE_BLENDER_REPOS.md`. Template: `blender_standalone/template/`. Per-video code goes only to the user's repo; never store the token.
- Before pushing a video repo, pass the **Pre-render gate** in `documentation/STANDALONE_BLENDER_REPOS.md` (overlap test, look check, action
  animatic, flash budget, volumes, accessories, clean video with no captions, realism standard). Defects seen in the Two Suns render:
  `documentation/production_lessons/REVIEW_TWO_SUNS.md`.
- Keep user-facing messages short: deliver the MP4, no long reports unless asked.

Layout: `production_engine/` (Layer A) · `generic_asset_library/` (Layer B) · `projects/` (Layer C, one folder per video) ·
`documentation/` · `reference/benchmarks/` (frozen) · `tools/` (project / library / style board utilities).
