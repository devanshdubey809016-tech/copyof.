# Video production — instructions for Claude

Voiceover-driven vertical shorts (1080x1920, 30 fps). **LOCKED style (user decision 2026-12-05): 2D cut-out characters
inside a detailed 3D world rendered with Blender Cycles** — the style of `projects/video_004` (The Empty Fort).
The user sends a script + voiceover; Claude delivers the finished MP4 (rendered here on CPU at 720x1280, upscaled to 1080x1920).

**Every new video = an A-to-Z copy of the reference style on a new topic** (look, characters, camera, cutting, captions, music, SFX,
grade), following `documentation/PIPELINE.md` step by step. **Characters are ALWAYS flat 2D Skia drawings on camera-facing cards
(`pipeline/chars.py`). NEVER search for, download, rig or model 3D characters** (no Mixamo/Quaternius/library characters, no
retargeting). **Everything a character wears, carries or has is part of the 2D drawing** — crown, beard, hair, hat, helmet, armor, robe, weapon, fan, scroll, bandage, jewellery. Draw it in `pipeline/chars.py` (new `hat`/`beard`/`extras` style or `draw_prop`); never search the `3d` connector for it. The `3d` connector is ONLY for the world: buildings, terrain, furniture, set props standing in the scene, textures, HDRIs.

Read, in this order, and nothing else unless a step needs it:
1. `documentation/RULES.md` — binding user rules (short).
2. `documentation/PIPELINE.md` — the procedure, commands and time budget.
3. `documentation/STYLE.md` when designing shots / characters / sound; `documentation/QA.md` before rendering and delivering.
4. Resuming a video: `projects/video_NNN/STATUS.md`.

Setup in a new session: `bash tools/setup_env.sh` (installs only what is missing).

Never commit, push or write memory unless the user says so. When told to change this repo, work on a branch and open a PR.
Keep user-facing messages short: deliver the MP4, list what changed / what differs, no step-by-step reports.
