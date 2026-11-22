# 0006 — Open water: shader ocean + sky + spray instead of baked water (video_006, 2026-11-22)

**Context.** The first sea story (a freighter in a hurricane) needs moving water in almost every shot: open ocean, waves over a deck, a hold
filling up, floating objects. Static Blender geometry can not move; per-frame Cycles water is far too slow on CPU.

**Decision.** Water and sky are Three.js effects (`ocean.js`): a Gerstner-wave MeshStandardMaterial patch (vertex displacement, analytic
normals + Jacobian foam, nearest baked probe for reflections, scene fog), a procedural sky dome at infinity, and soft-point `splash`
particles. Ships and floating props stay DYNAMIC Blender objects; `utilities/ocean.py` evaluates the same waves on the CPU and writes
object keys (heave from a hull-footprint average, pitch/roll from bow-stern / port-starboard heights, low-pass for hull inertia).
Shots on a moving ship keep the baked deck static and move sea + sky with `motion` instead (no stale lightmaps).

**Consequences.** No refraction/underwater view, no wave-object interaction (spray is authored with `splash`), heights sampled at the
undisplaced point (good for moderate steepness). Open scenes must not bake a visibility volume over kilometres (see LESSONS).
