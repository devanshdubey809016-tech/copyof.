# video_008 — Burn the Boats
Branch `video_008` (separate from the video_003–007 branches; started from main 87ead6f + video_006 engine pieces: ocean/sky/splash,
storm SFX, world_state, --vv-cell, true-peak limiter). Follow documentation/PRODUCTION_GUIDE.md.

## Stage checklist
- [x] 1 intake: voiceover 47.31 s (44.1 kHz mono WAV), analysis/timing_sheet.md (match 100 %)
- [x] 2 story & visual plan: storyboard/visual_plan.md
- [x] 3 shot plan: storyboard/make_shots.py → shots.json (21 shots, 47.6 s) + shot_breakdown.md
- [x] 4 style boards: general, cmdr_a, cmdr_b, soldier1–4, enemy1–2 (reports/style_board_*.jpg; first 3D-character cast)
- [x] 5 environments: river (dawn + fire, final), plain (day, final)
- [x] 6 major assets: environments/_shared/ancient.py (boats, wrecks, cauldron + shards, hearth, tent, banner, sacks, racks, palisade, gate, towers, cart)
- [x] 7 renders: 1428 frames, SwiftShader (software, 2 cores), 1.6–8.4 s/frame (fire shots slowest)
- [x] 8 assembly + QA: final/final.mp4 1080x1920, 47.6 s, -16.7 LUFS / -0.8 dBTP, 106 SFX + music; qa_video: no problems,
  32 temporal outliers = intended motion (s04 pot smash, s11 over-the-shoulder glances, s19 gate burst); captions checked
- [x] 9 reports: reports/qa/, reports/assembly.json

## Engine changes made here
character3d.js armour/period kit + 3D weapon props, rig gestures, effects `fire`, shot `light_anim` + `ground_grid`, SFX fire/crackle/clang/
drum/roar/river, style_board kit tile; library materials mud_riverbank_01, grass_dry_field_01, wood_weathered_planks_01, canvas_hemp_01.
See documentation/technical_decisions/0007_ancient_army_kit.md.

## Next action
- Delivered. Possible polish if asked: s05/s14 framing is tight; flames have no reflection in the water; cape is rigid.
- Engine regression: projects/_engine_test t01–t05 re-rendered after the engine changes (OK).
