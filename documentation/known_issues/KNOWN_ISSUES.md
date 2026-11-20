# Known issues and limits (engine v1)

| Issue | Impact | Workaround / plan |
|---|---|---|
| No run cycle (walk only; QA `overspeed` counts frames > 1.75 m/s) | fast moves look like lunges | author walking speeds ≤ 1.6 m/s; implement a run gait when a story needs it |
| `realtime` lights get no shadows from static geometry | can leak through walls | use mask/baked lights for anything that must be shadowed; realtime only for local flashes |
| Max 3 shadow-masked lights per lighting state | | extra lights as `baked` (no real-time direct on DYNAMIC objects) |
| Sitting is basic (pelvis to seat, feet forward); no lying down, climbing, crawling | | extend rig when a story needs it; validate on a style board |
| Character lighting is a tint from the key light's visibility, not full shading | intentional 2D look | per-shot `grade.characterExposure` / `characterAmbient` |
| One lightmap atlas per environment package | texel density drops on very large sets | split large worlds into several env packages / raise sizes |
| Glass: screen-space refraction, no caustics or true lens distortion | hero glass close-ups weaker than Cycles | Blender specialist pass if the story needs it |
| Box-projected reflections are approximate in recesses (faint sheen inside cabinets) | minor | AO + lightmap-normalised occlusion reduce it; add a probe inside large recesses |
| Rendering speed on CPU: ~2 s/frame at 720×1280 | a 60 s video ≈ 1 h of rendering | GPU machine (`--gpu`) when available |
| Captions: simple ASS burn-in only (`assemble.py --captions`) | | style per project if captions are wanted |
