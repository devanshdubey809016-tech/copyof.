# video_003 — The 1904 Olympic Marathon
Engine commit 5dd51cf. Follow documentation/PRODUCTION_GUIDE.md. Update this file at the end of every work session.

## Stage checklist
- [x] 1 intake: script + voiceover in place, `analyze_vo.py` run, analysis/timing_sheet.md reviewed
- [x] 2 story & visual plan: storyboard/visual_plan.md (worlds, characters, major assets, look per sequence)
- [x] 3 shot plan: storyboard/shots.json + storyboard/shot_breakdown.md (timestamps from the VO)
- [x] 4 character style boards validated (characters/*.json + reports/style_board_*.jpg)
- [x] 5 environments built + baked (environments/<env>/build_env.py, bake/), previews validated
- [x] 6 major assets
- [x] 7 shots rendered (renders/<shot>/), per-shot review done
- [x] 8 assembly + QA (final/, reports/qa/) + visual review
- [x] 9 reports: performance, QA, limitations, lessons; generic assets promoted to the library

## Decisions / notes
- Engine v1.1 (documentation/technical_decisions/0003): sky dome, sun shadow window, 2D dogs (creature2d.js), timed/moving smoke, singlet/shorts/bib.
- Envs: road, farm, stadium (build_env.py + _shared/{car,nature,make_textures}.py). Voiceover renamed to voiceover/marathon.wav (content unaltered).
- storyboard/make_shots.py is the source of shots.json; probe.py renders probe sheets to /tmp; render_queue.sh renders shots to completion.

## Delivered 2026-11-22 — final/video_003_1904_marathon.mp4 (git-ignored)
17 shots, 1426 frames, 3 new envs (road, farm, stadium; final bakes), 17 character designs + 3 dogs, captions burnt in.
QA: no problems (see reports/QA_REPORT.md). Software rendering (SwiftShader): 14 241 s render, 3 293 s final bakes.

## Revision 1 delivered 2026-11-22: smooth tree canopies (all envs rebaked, all shots re-rendered), cup snapped to hand in s05.

## Next action
- None (delivered). If the user asks for changes: edit storyboard/make_shots.py, re-render only the affected shots, re-assemble, re-run QA.
