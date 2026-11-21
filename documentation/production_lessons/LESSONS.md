# Production lessons (append; newest last)

## From the benchmarks (2026-11)
- Validate bake units with a real-time light vs the baked result on diffuse-only surfaces (ratio 1.003 achieved).
- Bake padding must be smaller than half the island gap, or tiny islands get neighbours' light.
- Shadow-mask bakes need a white diffuse override: metals have no diffuse response (mask = 0 → black brass).
- Single-sided surfaces bake one side only: give them thickness.
- Glossy surfaces in recesses reflect the open room: use baked AO + lightmap-normalised reflection occlusion.
- three r170 picks shadow casters using the main camera's layers: enable the proxy layer on every pass.
- Original keyframes clipped through props; a contact audit on the real rig code finds these before rendering.

## Engine v1 build (2026-11-20)
- glTF flips v: write baked textures top-down for TEXCOORD_1.
- Sky light leaks into per-light masks unless the world is switched off for mask passes.
- AgX tone mapping greys flat character colours: invert it for display-referred design colours.
- Painter order for arms must use true depth, or arms in front of a character show through from behind.
- A style board catches rig and drawing defects in one minute (split legs on fast starts, blocky hats): always make one.
- Hand-held objects: grab at the side facing the character (`obj:NAME:grip:CHAR`), keep containers upright when attached.
- Dust near the lens becomes large blobs: fade particles within ~1 m of the camera.
- Contact pushes must iterate: IK may not reach the pushed target.

## video_001 (elevator door-close button, 2026-11-21)
- Blender XYZ Euler ≠ three.js 'XYZ' order: object keys must use three's 'ZYX' (found when wheelchair wheels faced the camera).
- Joined objects keep the first part's origin: set origins explicitly (pivots for swinging plugs, seat origins for chairs).
- Panel buttons: finger presses need fingertip IK, not hand-centre targets (missed by 15–18 cm otherwise).
- Actions that run to the cut must not ease out before it (t1 beyond the shot end).
- In a tiny cab + 9:16 frame, characters must be staggered in depth; use wild walls (near plane + hide) for wider views.
- Macro shots: place the character beside/behind the camera so only the arm enters frame (the body otherwise fills the lens).
- Light, polished materials + many baked lights over-expose: balance light power per area, then set per-environment exposure
  (character colours are display-referred, so exposure does not change them).
- Metallic recipes bake black albedo: bake albedo with metallic 0 and store the scalar metallic in meta.json.
- Mirrored text on a decal means you are looking at its back face (glTF materials are double-sided).
- Probe frames are kept by the resumable renderer: delete probe frames (or whole shot folders) after any bake / staging change.
- Hide lights a shot cannot see (`lights_off`): fewer light loops per pixel cut SwiftShader time noticeably on interior shots.
- Run two render chains when no bake is running: SwiftShader used ~1 core per Chrome instance here.
- QA body audits catch real clipping (handrails, low panels); fix staging (position, crouch) rather than hiding it.
