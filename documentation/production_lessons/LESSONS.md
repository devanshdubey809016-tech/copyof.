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
