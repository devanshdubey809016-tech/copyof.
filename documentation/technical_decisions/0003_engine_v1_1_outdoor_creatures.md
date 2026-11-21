# 0003 — Engine v1.1: outdoor sets, 2D creatures, timed / moving smoke, athletic costume parts

Status: adopted 2026-11-21 for video_003 (1904 Olympic marathon), tested on `projects/_engine_test` shots t03/t04 and in every video_003 shot.

| Change | Where | Why |
|---|---|---|
| `shot.sky` — camera-centred gradient dome (zenith / horizon / ground, sun glow, soft fbm clouds, display-sRGB colours via `toScene`) | threejs/shot.js | outdoor sets had only a flat background colour; no bake impact (Three.js only), `sun_dir` must match the env's SUN |
| `shot.sun_shadow {center, radius}` — tight directional shadow window | threejs/shot.js | the sun shadow camera covered the whole set (90 m road → blurry character shadows) |
| `shot.creatures[]` — 2D toon quadrupeds (dogs): procedural stand / trot / gallop from a path, tail wag, barking jaw, angry brow, shadow proxies, light tint like characters, far→near ordering with characters | characters/creature2d.js, shot.js | story needed a pack of dogs; characters must stay 2D (no 3D-shaded animals) |
| smoke `t0 / t1 / burst / spread / path / spreadXY / fadeIn` | threejs/effects.js | one-shot puffs (starter pistol, flash powder, exhaust) and dust trailing a moving car (particles start where the emitter was at their birth) |
| garment `singlet`, `design.shorts {color, length, width}`, `design.bib` (race number cloth) | characters/character2d.js | athletes; also knickerbockers / cut-off trousers (`length` 0.85–0.9) |

Sky dome vs. a Blender sky mesh: a mesh dome would block the world light and the SUN in Cycles bakes and enlarge the visibility
volume; the Three.js dome is free. Far scenery stays `no_lightmap` (it is excluded from the receiver bounds, so the visibility volume
stays small).
