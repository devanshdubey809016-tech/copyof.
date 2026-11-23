# 0007 — Outdoor war stories: armour/weapon kit for 3D characters, fire, animated lights, terrain ground (video_008, 2026-11-23)

**Context.** The first ancient-army story (an army burns its boats) needs armoured soldiers with spears, torches, swords and banners,
burning boats and campfires at dusk, and characters walking on sloped terrain (river bank, ridge). The engine had only modern costumes,
2D-era hand props, no flames, static light intensities and a constant `ground_height`.

**Decision.**
- `character3d.js`: `lamellar` armour shell (a second lathe over the garment with a canvas-drawn plate/lacing texture, emissive map so the
  ambient fill is textured), `cape` (open cylinder panel hinged at the shoulders, swings back with speed), `pauldrons`, `sash`; hair `topknot`;
  headwear `warhelm` (dome + rim on the dome edge, neck/cheek guards, plume), `headband`, `guan`. New 3D hand props: `spear`, `torch`
  (animated additive flame cones), `sword`, `banner` (waving flag), `mallet`, `sack`, `bowl`. Long poles take `tilt`/`side` (world-referenced:
  degrees from vertical toward the body's forward/right) so they never follow a hanging hand's arbitrary roll; `angle` keeps the old
  hand-relative behaviour. The hand frame is now robust when the hand points along the chest axis.
- `rig.js` gestures: `sword_up`, `cheer`, `whisper`, `two_fingers`, `spear_ready`, `carry_high`.
- `effects.js` `fire`: additive flame-tongue point sprites (narrow top, wide base, noise break-up), hot→mid→cool colour over life, ignition
  ramp (`t0`, `grow`), die-out (`t1`, `fade`), flicker; sources `at`+`radius` | `line` | `box`.
- `shot.js` `light_anim`: per-shot intensity keys + flicker for any env light (fire mask lights keep their baked shadows; GI stays constant).
- `shot.js` `ground_grid`: a Blender-space heightfield (`x0, y0, dx, nx, ny, h`) evaluated bilinearly for feet/pelvis; projects generate it
  from the same Python terrain function that builds the terrain mesh (`projects/video_008/environments/_shared/terrain.py`).
- `sfx_synth.py`: `fire`, `crackle`, `clang`, `drum`, `roar`, `river`.

**Consequences.** Characters remain rigid-segment (the cape does not cloth-simulate; legs can graze it when running). Fire is particles only
(no heat haze, no reflection of flames in water beyond the probe). Terrain grids are embedded per shot (keep them local to the action,
0.25 m spacing).
