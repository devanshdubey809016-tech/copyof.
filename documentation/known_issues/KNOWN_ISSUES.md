# Known issues and limits (engine v1)

| Issue | Impact | Workaround / plan |
|---|---|---|
| Run gait is generic (no sprint start crouch, no stops from a run) | | ease runs in/out over ≥ 0.5 s; QA `overspeed` flags > 4.2 m/s |
| `realtime` lights get no shadows from static geometry | can leak through walls | use mask/baked lights for anything that must be shadowed; realtime only for local flashes |
| Max 3 shadow-masked lights per lighting state | | extra lights as `baked` (no real-time direct on DYNAMIC objects) |
| Sitting is basic (pelvis to seat, feet forward); no lying down, climbing, crawling | | extend rig when a story needs it; validate on a style board |
| Character lighting is a tint from the key light's visibility, not full shading | intentional 2D look | per-shot `grade.characterExposure` / `characterAmbient` |
| One lightmap atlas per environment package | texel density drops on very large sets | split large worlds into several env packages / raise sizes |
| Glass: screen-space refraction, no caustics or true lens distortion | hero glass close-ups weaker than Cycles | Blender specialist pass if the story needs it |
| Box-projected reflections are approximate in recesses (faint sheen inside cabinets) | minor | AO + lightmap-normalised occlusion reduce it; add a probe inside large recesses |
| Rendering speed on CPU: ~2 s/frame at 720×1280 | a 60 s video ≈ 1 h of rendering | GPU machine (`--gpu`) when available |
| Captions: simple ASS burn-in only (`assemble.py --captions`) | | style per project if captions are wanted |
| Characters overlap as whole layers (far → near per frame) | interpenetrating characters can sort wrongly | keep characters ≥ 0.4 m apart |
| Vertical 9:16 frames fit few people side by side | | stagger characters in depth; wild walls in tight rooms |

- Gait from a standstill under strong acceleration dips the pelvis (trailing foot left far behind; no heel-off in the leg-reach
  limit). Workaround: `preroll` so the character is already walking at frame 0, or gentler acceleration. Check with pose_pops.py.
- lobby1990 (video_001) still has same-facing coplanar overlaps (ceiling T-bar crossings, entrance mullions vs wall) — not visible in the
  delivered shots; fix before reusing that environment for new angles.
- Quadrupeds (animal2d.js): walk/trot only (lateral gait at all speeds — no gallop, no lying/sitting); no collider contacts for animals;
  character-vs-character overlap (farmer hand at the cow's rump) relies on staging. Animal patches/spots are not supported (they
  would overhang the silhouette); use solid coats + muzzle/face colours.
- `char:ID:joint` targets resolve to the target's start position (+1.5 m) when that character is created later in the shot's list:
  order characters so targets come first, or use coordinates.
