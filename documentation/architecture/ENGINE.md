# Engine architecture (v1)

```
build_env.py (envkit) ─► env.blend ─► bake_env.py ─► bake/env.glb + scene_meta.json
                                                   └► bake/<state>/ lightmap.f16 · mask.u8 (RGB lights, A AO) · pano_<probe>.f16 · visvol.u8
characters/<id>.json ─┐
storyboard/shots.json ┼► render.html + render_main.js (headless Chrome) ─► renders/<shot>/NNNNN.png + frames.jsonl + init.json
analysis/ (VO) ───────┘        engine.js: stage, materials, environment loader
                               shot.js: camera, DYNAMIC objects, attachments, characters, effects
                               character2d.js + rig.js + sdf2d.js: 2D characters
renders/* ─► assemble.py (transitions, Lanczos upscale, H.264, AAC VO) ─► final/*.mp4 ─► qa_video.py ─► reports/qa/
```

## Conventions
- Authoring space = Blender Z-up metres. Three.js space = Y-up: `(x, y, z)_blender → (x, z, -y)_three`. glTF export does the
  same conversion; `scene_meta.json` is already Y-up; shot files stay in Blender coordinates.
- Render layers: 0 scene · 1 refractive glass fronts · 2 air (dust, shafts, smoke) · 3 liquids · 4 glass back walls (grab only)
  · 5 characters · 7 shadow proxies (shadow maps only; must be enabled on the main camera — r170 selects casters by it).
- Frame pipeline: shadow maps once per frame → (if glass on screen) scissored grab passes → main pass into a 4× MSAA
  half-float target → AgX + sRGB output pass (+ vignette). Characters are drawn in the main pass with depth test.
- Material modes: `lm` (STATIC receivers: lightmap ×π, per-light mask, Blender AO specular occlusion, lightmap-normalised
  reflection occlusion, box projection), `vv` (DYNAMIC: per-light mask from the 3D visibility volume, probe IBL), glass /
  liquid (layered grab), emissive (unlit). Static meshes do not cast real-time shadows (their shadows are baked); DYNAMIC
  objects and character proxies do.
- Light conversion: Blender W → three cd = W / 4π (point/spot), sun W/m² → directional intensity; validated ratio 1.003.
- Determinism: no randomness without seeds; every frame is a pure function of (shot, frame), so shots render in any order
  and resume safely.

## Performance (CPU, 2 cores, SwiftShader; measured on the engine test room)
Init 5–7 s per shot (shader compile ~4.5–5.5 s) · 1.7–2.3 s per 720×1280 frame · upscale+encode 150 frames ≈ 7 s.
GPU machines: run `render_shot.py --gpu`; expect large speed-ups (not measured here).
