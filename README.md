# Hybrid animated-video production system

2D illustrated characters in cinematic 3D worlds. Blender (Cycles) prepares static lighting, soft shadow masks, AO,
reflection captures and visibility volumes; Three.js renders every frame (camera, characters, animation, real-time
character shadows, glass/liquids, particles); ffmpeg assembles with the original voiceover.

```
production_engine/   blender/ (envkit, bake_env, bake_material, oidn)  threejs/ (engine, shot player, effects, render page)
                     characters/ (2D renderer, designs, props)  animation/ (rig)  audio/ (VO analysis)
                     rendering/ (render_shot, assemble)  quality_control/ (qa_video)  utilities/ (monitor)  studio/ (style boards)
generic_asset_library/  index.json + furniture/ props/ household_objects/ materials/ effects/ animations/
projects/            video_NNN/ (one per video)   _engine_test/ (engine verification, not a video)
documentation/       PRODUCTION_GUIDE.md, MASTER_DIRECTIVE.md, architecture/, technical_decisions/, known_issues/,
                     troubleshooting/, production_lessons/
reference/benchmarks/  original, refined and hybrid benchmark code + reports (frozen)
tools/               new_project.py, library.py, style_board.py
```
Start with `documentation/PRODUCTION_GUIDE.md`. Large regenerable outputs (frames, raw bakes) are not in git — see
`documentation/architecture/STORAGE.md`.
