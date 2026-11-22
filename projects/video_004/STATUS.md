# video_004 — The Elephant on the Bridge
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
- Numbered video_004 (video_003 is another project on its own branch). Worked on branch `video_004`.
- New engine pieces: 2D toon quadrupeds (elephant, horse), tophat/bowler/fullbeard, visvol_box, sun_shadow; SFX kinds creak/crowd/cheer/trumpet/snort/water/gate.
- Storyboard: storyboard/make_shots.py (18 shots, SFX incl. computed elephant footfalls); music: audio/music_cue.json -> audio/music.mp3.

## Next action
- Delivered. Only on user feedback: fix and re-render the affected shots (renders are resumable; bakes cached).

## Delivered 2026-11-22 — final/video_004_elephant_on_the_bridge.mp4 (git-ignored)
Environments: river (three-span steel tubular arch bridge, levee, warehouses, courthouse dome, steamboats; states default + gold), deck (west entrance,
barrier + BRIDGE CLOSED sign, carriage, test wagons, level, crowd cut-outs), office (council room, newspaper, drawings), creek (fable footbridge).
Characters: engineer, mayor, councilman, handler, cit_a–f, elephant, horse. 18 shots, 1529 frames, captions, music bed + 97 SFX.
QA: no problems. Warnings: audio true peak -0.0 dBTP (VO itself peaks +0.1, unaltered); temporal outliers = intended thrown newspaper (s05) and
camera impulses (s09 snap, s13 creak, s14 footfalls); s02 seated driver thighs 2–9 cm into the box seat (sitting pose, hidden by the body).
Rendering: software (SwiftShader), 13 729 s render + 8 648 s bakes on 2 CPU cores (renders and bakes overlapped).
