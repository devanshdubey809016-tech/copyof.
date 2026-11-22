# video_007 — Why Banks Chain Their Pens
Branch `video_007` (kept separate from the other video branch in progress). Follow documentation/PRODUCTION_GUIDE.md.

## Stage checklist
- [x] 1 intake: script + voiceover, `analyze_vo.py`, analysis/timing_sheet.md
- [x] 2 story & visual plan: storyboard/visual_plan.md
- [x] 3 shot plan: storyboard/make_shots.py -> shots.json (23 shots, 1678 frames) + shot_breakdown.md; chain sim storyboard/chainsim.py
- [x] 4 style boards: harold, harold_thief (new `mask` accessory), margaret, guard, teller, manager (reports/style_board_*.jpg)
- [x] 5 environments: bank_hall, stockroom (final bakes, SwiftShader/CPU Cycles on 2 cores)
- [x] 6 major assets: chained pen + 20-segment bead chain + anchor, logo pens, cast-iron base + two-part pen, crimping pliers, vault door, calendar, ledger
- [x] 7 all shots rendered (software SwiftShader, ~3-6 s/frame on 2 cores)
- [x] 8 assembled final/final.mp4 (1080x1920, VO + music + 60 SFX + burnt-in captions); qa_video.py: no problems
- [ ] 9 final video uploaded as a release asset (final/ is git-ignored)

## Known limitations / notes
- QA warnings: audio true peak +0.1 dBTP; shallow (1-4 cm) torso/island-corner brushes while walking in s10/s12/s17.
- Bead chain is thin at wide framing (reads as a line); the 2-FT ring graphic carries the radius gag in s19.
- Re-renders: move old frame folders aside (no rm in queued shells); queue waiters must wait on a PID, not pgrep -f on text
  that also appears in the waiter's own command line (caused a deadlock this session).

## Next action
- User review; adjust shots on feedback (re-render only the affected shots, then `assemble.py`).
