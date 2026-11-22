# 0003 — 2D toon quadrupeds and outdoor-scale environments (video_004)

**Context.** video_004 needed an elephant (the story's protagonist) and a horse, and a 520-ft-span bridge over the Mississippi.
**Decision.** (1) Animals are 2D toon characters drawn with the existing SDF primitives (`characters/quadruped2d.js`, dispatched from
`shot.js` when a design has `kind: quadruped`), not 3D models — keeps the 2D-characters-in-3D-worlds identity. (2) Large sets use
`visvol_box` (bake_env) and per-shot `sun_shadow` (shot.js); sky domes live in DYNAMIC. (3) Headwear `tophat`, `bowler`; facial hair
`fullbeard` + `beardColor` for 19th-century costumes.
**Verified.** Style boards (reports/style_board_elephant.jpg, _horse.jpg, humans), probe frames of every shot, QA of the delivered video.
Engine test room unaffected (new code paths are opt-in by design fields / shot fields).
