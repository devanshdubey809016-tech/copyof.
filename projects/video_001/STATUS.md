# video_001 — The Door Close Button Lies
Engine: production engine v1 + video_001 extensions (run gait, press IK, seated travel, wild walls, decals). VO 50.10 s.

## Stage checklist
- [x] 1 intake: analysis/timing_sheet.md (8 sentences, match 100 %)
- [x] 2 visual plan: storyboard/visual_plan.md
- [x] 3 shot plan: storyboard/make_shots.py → shots.json + shot_breakdown.md (20 shots, 1514 frames)
- [x] 4 style boards: reports/style_board_*.jpg (10 characters)
- [x] 5 environments: tower, panel, lobby1990 (draft validated; final bakes running)
- [x] 6 story assets: elevator panel module, wheelchair, doors, display digits, connector, signage textures
- [x] 7 shots rendered (final bakes)
- [x] 8 assembly + QA + visual review → final/video_001_door_close_button.mp4 (git-ignored; delivered to the user)
- [x] 9 reports: reports/QA_REPORT.md, PERFORMANCE.md, LIMITATIONS.md; lessons in documentation/production_lessons/LESSONS.md

## Revision 1 (user review, 2026-11-21) — delivered final/video_001_door_close_button_v2.mp4
- Wheelchair tipped over in s05/s06: keys ignored the joined asset's rest rotation → composed (make_shots `WC_REST`, `wc_pt`). s05, s06 re-rendered.
- Corridor/door-jamb z-fighting (s11 background, s15, s16): tower build_env trimmed (corridor ends at the wall's far face, jamb/head/door-head
  insets, kick plates instead of a floor-covering block — the granite floor is now visible). Tower re-baked (final), all 11 tower shots re-rendered.
- Firefighter s11: crouch popped up mid-press, 126° heading snap on arrival, initial-frame spin, helmet seam/horn in back views → held crouch,
  `turn_in`, `preroll`, initial-heading fix in rig.js, helmet redesign (character2d.js). New tools: coplanar_check.py, pose_pops.py.

## Next action
Delivered v2. Apply user feedback if any (re-render only affected shots: renders are not in git — regenerate with render_shot.py).

## Audio (2026-11-22)
- Music-only MP3 delivered to the user for their editor: audio/video_001_music.mp3 (50.47 s), cue sheet audio/music_cue.json. No SFX by the user's request; video not re-assembled.
