# video_009 — Survivorship Bias: The Missing Bullet Holes
Branch `video_009` (kept separate from the other video branches). Follow documentation/PRODUCTION_GUIDE.md.

## Stage checklist
- [x] 1 intake: script + voiceover (46.02 s), analyze_vo, analysis/timing_sheet.md
- [x] 2 story & visual plan: storyboard/visual_plan.md
- [x] 3 shot plan: storyboard/make_shots.py -> shots.json (18 shots, 1398 frames) + shot_breakdown.md (DEBUG=1 adds hangar overview views)
- [x] 4 style boards (3D): mathematician, chief, mechanic, welder, general_a/b/c (reports/style_board_*.jpg)
- [x] 5 environments: hangar (medium bake), airfield (overcast + sunset, medium), sky (draft: nothing lightmapped is visible)
- [x] 6 major assets: bomber (_shared/bomber.py: holes ray-cast, prop blades / discs), armour plates, chalkboard diagram + circles, props
- [x] 7 renders: 1398/1398 frames, SwiftShader (software, CPU, 2 cores), measured per-frame avg 1.9-17.5 s (qa report)
- [x] 8 assembly + QA: final/final.mp4 1080x1920, 46.6 s, -15.8 LUFS, true peak -1.1 dBTP, music + 38 SFX, captions; qa_video: no problems
- [x] 9 docs: LESSONS (video_009), decision 0007, SHOT_FORMAT additions

## Known / accepted
- qa warning s05: mathematician 'penetrates' wall_front — the collider is the box of a wall with a boolean door cut; he walks through the open door (visual check OK).
- temporal outliers in s07 (fast pan to the engine) and effect-heavy sky shots: intended motion.
- s09 laugh reads mostly through pose/clap (3D 'laugh' face is subtle at medium distance) — candidate for a stronger 3D laugh expression.

## Engine changes (this branch)
Ported from video_006 (ocean/sky/splash, sfx kinds, world_state, --vv-cell, limiter). New: `trail` effect, `light_keys`, `ground_boxes`,
`vv_box.json`, `medium` bake preset, 3D `officer` cap, `torch` prop, 3D hand-finger fix + knee/elbow joints, sfx drone/flak/boom/weld/chalk/laugh.
See documentation/technical_decisions/0007_trail_lightkeys_dynamic_hero.md.
