# video_011 — Mozart Outside the Convenience Store (working title)
Branch `video_011` (created from `main`; kept separate from the other video branches). Follow documentation/PRODUCTION_GUIDE.md.
Project folder was created by hand (not `tools/new_project.py`): the tool numbers from the highest project in the *current branch* (would give video_003 and collide with branch video_003). See documentation/troubleshooting/TROUBLESHOOTING.md (video_011 section).

## Stage checklist
- [x] 1 intake: script/script.txt + voiceover/classic_music_voiceover.wav (48.50 s, 1455 frames @30). Timing: `production_engine/audio/analyze_vo_offline.py` (faster-whisper model download is blocked here) -> analysis/timing_sheet.md; sentence gaps hand-checked against the audio envelope.
- [x] 2 story & visual plan: storyboard/visual_plan.md (4 new envs: storefront, shopfloor, station, mind)
- [ ] 3 shot plan: storyboard/shots.json + shot_breakdown.md
- [x] 4 character style boards (3D): 9 designs in characters/make_characters.py; owner full board + `characters/mini_board.py` sheets (reports/mini_board_1/2.jpg) checked OK
- [~] 5 environments: shopfloor built + draft-baked (done); storefront, station, mind still to build
- [ ] 6 major assets
- [ ] 7 shots rendered
- [ ] 8 assembly + QA
- [ ] 9 reports / lessons

## Facts about the voiceover
- 8 sentences; real quiet gaps (s): 10.40-10.47, 12.87-12.97, 15.81-16.01, 20.88-21.09, 24.41-24.59, 37.20-37.38, 43.29-43.38.
- Audio peaks at full scale (59 clipped samples, -16.4 LUFS, +3.7 dBTP). Not altered (directive: never edit the narration); the final mix limiter handles output.

## Environment notes
- Machine: 1 core, 3 GB, no GPU. Engine python: ~/work/venv313 (bpy 5.3 needs CPython 3.13). /usr/bin/google-chrome symlinked to the preinstalled Chromium. These do not persist between sessions: redo from TROUBLESHOOTING.md (video_011 section).
- main's envkit has no `world_state`, `vv_box`, `medium` bake preset, `trail`, `light_keys` (those live on branch video_006/008/009); this branch uses main's engine only.

## Next action
1. Style boards for manager, teen_a..d, shopper_old, shopper_old2, commuter.
2. storyboard/make_shots.py + shot_breakdown.md from the timing sheet.
3. Build + bake envs (storefront first), probe frames, render, music + SFX, assemble, QA.

## Note on files that appeared in the tree (mini_board.py, shopfloor/, tex/prod*, sales_*)
User confirmed no other session was running; they were reviewed, found consistent with visual_plan.md and the main-branch engine, and KEPT. shopfloor bake had stopped mid-way and was resumed (`bake_env.py ... --quality draft`, ~3 min).
