# 0002 — Production engine v1 (generalising the benchmark)

Status: adopted 2026-11-20, verified on `projects/_engine_test` (see its `reports/ENGINE_VERIFICATION.md`).

| Decision | Why |
|---|---|
| Environments are authored as bpy scripts with `envkit`, exported as **glTF** with the lightmap atlas as TEXCOORD_1 | any Blender modelling is usable; no custom geometry format or per-triangle UV matching (the benchmark needed index validation); materials, normal maps and texture transforms travel natively |
| Baked rows written top-down | GLTFLoader keeps glTF's v' = 1 − v; found on the first render (lightmap mirrored) |
| Mask lights ≤ 3 per state (RGB), AO in alpha; per-light selectors follow three's light ordering (shadow casters first) | one texture fetch, any mix of point/spot/sun lights |
| Sky/world light excluded from mask passes | otherwise sky light contaminates shadowed/unshadowed ratios (found in testing) |
| DYNAMIC objects hidden in bakes; lit by a baked **visibility volume** + probe IBL | moving objects must not leave baked shadows, and must still be shadowed by static geometry (no real-time static casters) |
| Thin glass gets a transparent+glossy surface for bakes | Cycles blocks direct light through refractive glass |
| Open surfaces need `thickness` | one lightmap texel would serve both faces (benchmark lamp-shade lesson) |
| Character colours are display-referred (AgX inverse) | flat 2D colours otherwise turn grey/desaturated under the cinematic tone mapper |
| Hair, beards and headwear use a sphere-cap SDF primitive | exact 3D hairline/brim regions on the projected head, correct in every view |
| Footsteps planned by arc length; step length grows with speed | time-predicted plants split the legs during acceleration (found on the first style board) |
| Contact correction iterates (3 passes) | IK may not reach a pushed target; residual penetration was caught by the QA audit |
| Everything resumable / cached (bake stages by content hash, renders by frame) | 10-minute tool-call limit; no repeated work |
