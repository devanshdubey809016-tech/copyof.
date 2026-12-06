# Video production

Vertical (1080x1920) voiceover shorts in one locked style: **2D cut-out characters inside detailed, physically lit 3D worlds**
(Blender 5 Cycles), with word-timed pop captions, a credit-free score and dense SFX.

| Folder | What |
|---|---|
| `CLAUDE.md` | entry point for Claude (what to read, in which order) |
| `documentation/` | `RULES.md` (binding user rules), `PIPELINE.md` (procedure + time budget), `STYLE.md` (look/sound spec), `QA.md` (gates), `LESSONS.md` (defects and fixes) |
| `pipeline/` | engine: 2D character system (Skia), sprite sequences, Blender helpers, cards/cameras/lights, army strips + LOD, dust puffs, texture LOD, deflicker, post/assembly, captions, synthesised SFX |
| `qa/` | `qa_shot.py`, `qa_scene.py`, `shimmer.py`, `qa_final.py` |
| `projects/video_004/` | The Empty Fort — reference implementation (world, shots, mix, data, STATUS) |
| `projects/video_001..003`, `generic_asset_library/` | legacy (old 3D-character pipelines), history only |
| `tools/` | `setup_env.sh`, `new_project.sh`, `fetch_freepd.py` |

Rendering: CPU sandbox at 720x1280, upscaled to 1080x1920 (Lanczos); ~15-22 s per frame, ~10-12 h for a 65 s video.
