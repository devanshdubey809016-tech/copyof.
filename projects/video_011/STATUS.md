# video_011 — Mozart Outside the Convenience Store (working title)
Branch `video_011` (created from `main`; kept separate from the other video branches). Follow documentation/PRODUCTION_GUIDE.md.
Project folder was created by hand (not `tools/new_project.py`): the tool numbers from the highest project in the *current branch* (would give video_003 and collide with branch video_003). See documentation/troubleshooting/TROUBLESHOOTING.md (video_011 section).

## Stage checklist
- [x] 1 intake: script/script.txt + voiceover/classic_music_voiceover.wav (48.50 s, 1455 frames @30). Timing: `production_engine/audio/analyze_vo_offline.py` (faster-whisper model download is blocked here) -> analysis/timing_sheet.md; sentence gaps hand-checked against the audio envelope.
- [ ] 2 story & visual plan: storyboard/visual_plan.md
- [ ] 3 shot plan: storyboard/shots.json + shot_breakdown.md
- [ ] 4 character style boards (3D)
- [ ] 5 environments built + baked (new, story-specific)
- [ ] 6 major assets
- [ ] 7 shots rendered
- [ ] 8 assembly + QA
- [ ] 9 reports / lessons

## Facts about the voiceover
- 8 sentences; real quiet gaps (s): 10.40-10.47, 12.87-12.97, 15.81-16.01, 20.88-21.09, 24.41-24.59, 37.20-37.38, 43.29-43.38.
- Audio peaks at full scale (59 clipped samples, -16.4 LUFS, +3.7 dBTP). Not altered (directive: never edit the narration); the final mix limiter handles output.

## Next action
- Visual plan + shot plan from analysis/timing_sheet.md.
