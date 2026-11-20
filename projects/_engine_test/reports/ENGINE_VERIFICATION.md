# Engine v1 verification (not a video)

Purpose: run every engine path once on a small test room before real production. Machine: 2 CPU cores, no GPU; Three.js r170
in headless Chrome with **SwiftShader (software rendering)**; Blender 5.3 Cycles CPU. All numbers measured.

| Path | Result |
|---|---|
| envkit build (walls with boolean window, thin glass, table, lamp with shell, glass + liquid, emissive panel, DYNAMIC cup + door, sun + lamp mask lights, probe) | ✓ |
| bake_env draft: prepare 4.0 s · indirect 12.1 s · direct 5.4 s · sun mask 13.5 + 6.6 s · lamp mask 13.9 + 6.9 s · AO 13.5 s · export 8.0 s · pano 13.2 s · visvol 0.1 s | ✓ ≈ 1.6 min total; cached re-runs free |
| glTF + lightmap/mask transfer, per-light masks (point + sun), visibility volume on DYNAMIC objects, box-projected Blender reflections, glass + liquid | ✓ after fixing v-flip and sky contamination (see decision 0002) |
| 2D character: walk (footstep planning), turn, look, reach with side grip, pick-up attach (upright), hold, gesture, expressions, blinks, proxy shadows, contact AO, display-accurate colours | ✓ |
| Contact audit | 0 penetrations, 0 foot slide after the iterative contact fix (QA first caught 2.1 cm hand-in-table at f61) |
| Voiceover intake (faster-whisper small.en, script alignment 100 %, pauses, EBU R128) on a synthetic test voice | ✓ 5.4 s |
| Render: shot t01 75 (+8 tail) frames avg 1.70 s; t02 75 frames avg 2.20 s; init 5–7 s per shot | ✓ resumable, budgeted |
| Assembly: dissolve (8 frames), fade in/out, Lanczos 1080×1920, H.264 CRF 18, AAC; 150/150 frames | ✓ upscale+encode 6.4 s |
| Automated QA: decode, A/V match, loudness, flicker, black/frozen frames, audits, contact sheet, per-shot frames | ✓ (warning: test TTS peak −0.4 dBTP) |
| Style board tool (studio env): turnaround, 6 expressions, walk + 5 poses in ≈ 1 min | ✓ found and fixed: split-leg fast walk, blocky hard hat, profile torso width |
| Library tool: seamless material bake (plaster, 2×2 tiling check), asset build + preview + manifest (mug) | ✓ |

Images: `reports/qa/contact_sheet.jpg`, `reports/qa/shot_*_first_mid_last.jpg`, `reports/style_board_test_b.jpg`.
Video: `final/engine_test.mp4` (git-ignored; regenerate with the commands in the production guide).
