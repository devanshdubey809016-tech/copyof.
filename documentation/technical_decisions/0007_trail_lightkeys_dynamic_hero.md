# 0007 — Moving-emitter trails, animated env lights, ground boxes, DYNAMIC hero vehicles (video_009, 2026-11-23)

**Context.** A WWII bomber story: smoke / fire trails behind moving aircraft, flak puffs, welding arcs that flicker, a welder standing on a
work stand while others stand on the floor, and a 31 m hero aircraft parked inside a lightmapped hangar.

**Decision.**
- `trail` effect (effects.js): soft points emitted continuously from a keyed path (`path` = [[t, x, y, z]]), with inherited velocity
  (`vel`), colour over life, additive or normal blending. One-point paths with a short t0..t1 make bursts (flak, fireballs).
- `light_keys` (shot.js): intensity multipliers + flicker for named env lights (`realtime` lights for arcs, any light for flashes).
- `ground_boxes` (shot.js): per-box ground height for characters (stands, decks) next to the shot's `ground_height`.
- Large hero vehicles stay DYNAMIC even when parked (probe + visibility volume + real-time shadows); lightmap only architecture.
- `vv_box.json` per env package limits the visibility volume; `medium` bake preset for big sets on CPU.
- Engine features of the video_006 branch (ocean, sky, splash, sfx kinds, world_state, --vv-cell, true-peak limiter) were ported unchanged.

**Consequences.** Trails are unlit sprites (no self-shadowing); fire reads best additive and below strength ~2.5. Parked DYNAMIC vehicles
get no baked contact shadow on the floor (real-time shadow maps from the mask lights instead).
