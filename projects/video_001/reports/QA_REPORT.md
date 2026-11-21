# video_001 QA report

**Automated** (`reports/qa/QA_SUMMARY.md`):
- 1514/1514 frames decoded, 1080×1920, H.264 yuv420p, 30 fps.
- Video 50.467 s, audio 50.467 s (VO 50.103 s plus a 0.36 s hold with fade-out).
- Loudness −16.0 LUFS.
- Body and collider penetrations: 0 in every shot, after fixes.
- No primitive overflow and no console errors.

**Warnings, each reviewed and justified:**
- **Temporal outliers:**
  - s04 f69–70 is the camera whip from the calendar to the lobby.
  - s07 f49–51 is the doors slamming, with an intended camera impulse.
  - s08 f31–66 is the crane past high-contrast buttons.
  - Adjacent frames were inspected: the motion is continuous, with no pops.
- **Black frame 1513:** the end of the 12-frame fade-out.
- **s05 "stance foot moved":** the seated wheelchair user's feet travel with the moving footrest, as intended.
- **Audio true peak +0.2 dBTP:** this is a property of the supplied voiceover. Per the directive, the narration is not altered. A −0.5 dB limiter can be applied on request.

**Visual review** (contact sheet, per-shot first/mid/last frames, adjacent frames around every warning, macro crops). Defects found and fixed before delivery:
- **Presses missed the button by 15–18 cm.** Fixed with fingertip IK.
- **Wheelchair wheels faced the camera.** Fixed by correcting the Euler order between Blender and three.js.
- **Hands drawn behind the face** (shush gesture). Fixed.
- **Arms visible through the body from behind.** Fixed with true-depth sorting.
- **Characters drawn in the wrong order.** Fixed with per-frame far-to-near sorting.
- **Cramped cab framings with giant foreground heads.** Fixed by staggering the characters in depth and using wild walls.
- **Commuter in the 1990 cab inside the handrail (2.5 cm).** Restaged.
- **Firefighter's head into the panel when reaching the low key switch.** Fixed with a crouch instead of a deep bend.
- **Stale probe frames from draft bakes.** Removed and re-rendered.
- **Mirrored N/C tag.** Fixed.
- **Over-exposed lobby.** Fixed by rebalancing the light power and setting a per-environment exposure.
- **DOOR CLOSE ring lit without a press in s08.** Fixed.
- **Floor display reached 12 too late.** Re-timed to land on "anyway".


## Revision 1 (v2, 2026-11-21) — after user review
Measured on final/video_001_door_close_button_v2.mp4 (software rendering, SwiftShader): decode OK, 1514 frames, no problems.
- Wheelchair (s05, s06): upright, rider seated on the seat with feet on the footplate and hands on the push rims (frames 0/45/90/125 reviewed).
- Flicker: s15 mean frame-to-frame luma change 2.5 → 1.1 (max 2.1); corridor-entrance strip and door-jamb stripes gone (full-res adjacent
  frames reviewed in s11, s15, s16). Remaining temporal outliers are camera moves: s04 dolly, s07 impulse, s08 crane over brushed steel,
  s16 whip pan (adjacent frames inspected; no z-fighting).
- s11 firefighter: body-core speed change ≤ 1.9 cm/frame (was 8 cm pop at the arrival snap); pelvis 0.77–0.95 m; helmet reads cleanly.
- Tower environment: coplanar_check — no visible same-facing overlaps (remaining hits are bottom faces resting on floors and hidden ends).
- Unchanged: voiceover true peak +0.2 dBTP (voiceover not altered).
