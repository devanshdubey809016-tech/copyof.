# video_006 — The Captain Who Flooded His Own Ship
Branch `video_006` (kept separate from the video_003–005 branches). Follow documentation/PRODUCTION_GUIDE.md.

## Stage checklist
- [x] 1 intake: script + voiceover (45.71 s), `analyze_vo.py`, analysis/timing_sheet.md
- [x] 2 story & visual plan: storyboard/visual_plan.md
- [x] 3 shot plan: storyboard/make_shots.py → shots.json (18 shots, 46.3 s) + shot_breakdown.md
- [x] 4 style boards: captain, mate, sailor1–4 (reports/style_board_*.jpg)
- [x] 5 environments: deck (storm/night/morning, final), hold (final), sea (storm/dawn, draft — open water, only the harbour is lightmapped)
- [x] 6 major assets: freighter (_shared/freighter.py, 4 liveries), valve manifold, bottle, cork, dart, harbour + lighthouse
- [x] 7 all shots rendered (renders/, 1389 frames)
- [x] 8 assembly + QA: final/final.mp4 1080×1920, 46.27 s; qa_video: no problems
- [x] 9 docs: decision 0006 (ocean/sky/splash), lessons, known issues, SHOT_FORMAT, ENVIRONMENT_PIPELINE

## Measured (software rendering: SwiftShader, 2 cores, often sharing the CPU with bakes)
- Shot renders (final pass): 6404 s ≈ 1.78 h for 1389 frames (sea 1.9–3.3 s/frame, deck/hold 3–10 s/frame per QA table).
- Bakes (all logged stages incl. draft iterations): deck 134.5 min, hold 44.0 min, sea 13.2 min.
- Audio: −15.4 LUFS integrated, −1.3 dBTP after the new oversampled limiter (the supplied VO peaks at +3.5 dBTP).

## Engine changes made here (tested on _engine_test/o01)
ocean.js (`ocean`, `sky`), `splash` effect, utilities/ocean.py (wave twin, ship riding keys, exact height), officer cap + sou'wester
headwear (visor hidden from behind), storm/water SFX kinds (wind rain wave thunder gush creak squeak cheer splash horn),
`envkit.world_state`, `bake_env --vv-cell`, rain near-lens fade, assemble true-peak limiting.

## QA notes / known limitations
- Temporal-outlier warnings are intended (lightning flashes s01/s03, water burst s02).
- s02: sailors' shins overlap the floor grating by 2.4 cm (feet on a 6 cm grating) — not visible.
- Deck bake runtime package ≈140 MB (3 states) — above the 50 MB guideline; committed as plain files (largest 16 MB).
- Spray is particles (no fluid sim); capsized hulls float keel-up with a fixed scripted lift.

## Next action
- Done. If re-rendering: bakes are cached; `python3 projects/video_006/storyboard/make_shots.py`, then render_shot / assemble / qa_video.
