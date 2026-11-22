# video_002 — The First Computer Bug
Engine commit f6f1412. Follow documentation/PRODUCTION_GUIDE.md. Update this file at the end of every work session.

## Stage checklist
- [ ] 1 intake: script + voiceover in place, `analyze_vo.py` run, analysis/timing_sheet.md reviewed
- [ ] 2 story & visual plan: storyboard/visual_plan.md (worlds, characters, major assets, look per sequence)
- [ ] 3 shot plan: storyboard/shots.json + storyboard/shot_breakdown.md (timestamps from the VO)
- [ ] 4 character style boards validated (characters/*.json + reports/style_board_*.jpg)
- [ ] 5 environments built + baked (environments/<env>/build_env.py, bake/), previews validated
- [ ] 6 major assets
- [ ] 7 shots rendered (renders/<shot>/), per-shot review done
- [ ] 8 assembly + QA (final/, reports/qa/) + visual review
- [ ] 9 reports: performance, QA, limitations, lessons; generic assets promoted to the library

## Decisions / notes
-

## Next action
- Run intake.


## Delivered 2026-11-21 — final/video_002_first_computer_bug.mp4 (git-ignored)
Environments: lab (Harvard Computation Lab 1947, Mark II panels A–K, desk + logbook, chalkboard), relay (Panel F macro, relay #70 + moth),
museum (vitrine with the logbook page). Characters: frank, ruth, walter, press, visitor. 15 shots, 1290 frames, captions burnt in.
QA: no problems; warnings = VO true peak +0.1 dBTP (VO unaltered), fade-to-black frame 1178 (intended), ruth seated thighs 1.5 cm into the
chair seat (not visible). Known: s13 rendered before the logbook moth was turned head-up (moth ~10 px there, not noticeable).
Rendering: software (SwiftShader), 13 818 s render + 6 844 s bakes on 2 CPU cores.

## Audio (2026-11-22)
- Music-only MP3 delivered to the user for their editor: audio/video_002_music.mp3 (43.0 s), cue sheet audio/music_cue.json. No SFX by the user's request; video not re-assembled.
