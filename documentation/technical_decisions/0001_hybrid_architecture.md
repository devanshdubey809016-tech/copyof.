# 0001 — Hybrid architecture (Blender bakes + Three.js frames + 2D characters)

Status: adopted (from the benchmarks in `reference/benchmarks/`).

Evidence (2 CPU cores, no GPU, SwiftShader; Victorian office, 120 frames 720×1280 → 1080×1920):
- Blender Cycles full render: 3,936 s; original Three.js 256–359 s; refined Three.js 296 s; **hybrid 290.6 s total, 2.18 s/frame**,
  one-time Blender preparation 2,483 s (41.4 min) per environment, PSS 1,007 MB.
- Hybrid visual result: GI bounce, leak-free soft shadows, stable AO, GI reflections (box-projected), readable glass + liquid,
  2D character with depth-correct occlusion and proxy shadows; flicker index 4.03 (Blender 4.75).
- Rejected: full-frame Blender rendering (≈ 20× slower), per-frame volumetrics in Blender (38 s per quarter-res frame),
  screen-space AO (noisy, replaced by baked AO), run-time probe capture (replaced by Blender panorama).

Consequences: bake once per environment (and lighting state), render every shot in Three.js; Blender per-frame passes only for
hero effects with demonstrated benefit.
