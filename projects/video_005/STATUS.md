# video_005 — Eyes on the Cows
Engine: branch video_005 on top of 38fdd7d (music + SFX). Follow documentation/PRODUCTION_GUIDE.md.

## Stage checklist
- [x] 1 intake: script + voiceover (47.80 s), analyze_vo.py, analysis/timing_sheet.md
- [x] 2 visual plan: storyboard/visual_plan.md
- [x] 3 shot plan: storyboard/make_shots.py -> shots.json (15 shots, 1434 frames), shot_breakdown.md
- [x] 4 style boards: farmer, neighbour, rifleman, villager_w/m, cow_hero, lion_m, lioness (reports/style_board_*.jpg)
- [x] 5 environments: homestead (day), bush (dusk) — final bakes
- [x] 6 major assets: painted rump eyes (animal2d), paint bucket, electric fence + energiser + sign, tally board, lookout platform, rondavels
- [x] 7 shots rendered (SwiftShader, software CPU, 2 cores): final pass 1435 frames, 119 min summed wall (two chains in parallel, partly
      sharing the CPU with bakes); re-renders after review: s03 (bucket pickup timing), s05 (laugh motion), s06 (OTS framing), s09, s11, s15
- [x] 7b music (audio/music_cue.json -> music.mp3, -28.0 LUFS) + 48 SFX (per-shot `sfx`)
- [x] 8 assembled final/final.mp4 (1080x1920, captions burnt in); qa_video: problems none
- [x] 9 docs: CHARACTER_SYSTEM (quadrupeds), LESSONS, KNOWN_ISSUES; 5 library materials added

## Decisions / notes
- New engine capability: 2D toon quadrupeds (production_engine/characters/animal2d.js), ellipse cel-shading mode sm 3 in sdf2d, props
  brush + rifle, style_board quadruped layout; tested on the studio style-board scenes (tools/style_board.py).
- New SFX kinds: brush rustle moo growl clank zap hoof (sfx_synth.py).
- QA warnings accepted: audio true peak -0.0 dBTP comes from the supplied voiceover (its own peak is 0.0 dBFS; VO gain unchanged by rule);
  lion stance-foot slide 3.3 cm during the s09 turn on the spot; frame 217 outlier = walking, fine.
- Known limits: animals walk/trot only; cows read spidery at long distance (s12).

## Next action
- Delivered. Wait for user feedback.
