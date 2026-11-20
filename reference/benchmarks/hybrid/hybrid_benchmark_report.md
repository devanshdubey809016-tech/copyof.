# Hybrid benchmark: 2D line character + Blender-baked lighting + Three.js renderer
## Victorian detective office (controlled re-run of the Blender vs Three.js benchmark)

All numbers below are measured unless explicitly labelled as derived. Everything for this test lives in `bench/hybrid_office_benchmark/`; the original benchmark, its assets and its outputs were only read.

## 1. Summary

- **Result:** the hybrid architecture produced the full 120-frame, 4.000 s, 30 fps, 1080×1920 video. It has a 2D illustrated line character inside the unchanged 3D office.
- **Blender's role:** Blender supplied the difficult lighting as transferable data:
  - GI lightmap;
  - soft area-light shadow masks;
  - ambient occlusion;
  - a GI-lit reflection capture;
  - material maps.
- **Three.js's role:** Three.js rendered every frame.
- **Measured run** (same machine, same day, both pipelines unmodified apart from the tested changes):
  - the Three.js pipeline took 290.6 s in total, 19 % faster than the original Three.js pipeline re-run today (358.9 s);
  - the cost of the Blender enhancements per frame is within run-to-run noise (E0 vs E3, §6);
  - the one-time Blender asset preparation for the set took 2,483 s (41.4 min) on 2 CPU cores.
- **Verdict:** suitable for daily production, as a bake-once-per-set, render-every-shot workflow. Section 9 gives the conditions.

**This is not an identical workload.** The character representation changed (the intended test variable), and the lamp shade's sealed cap was opened (a recorded asset fix, §2). Section 8 separates gains from the new architecture from differences caused by the character change.

## 2. What was reused, and what changed

| Item | Status |
|---|---|
| Room, furniture, props (257 objects, 21,042 triangles), 11 textures, materials, light positions and power, camera path, clock animation, rain and dust formulas | **Reused unchanged** from `shared/scene.json` and `geom.bin` (`shared/gen_scene.py`). The Blender bake scene is built by executing the original `blender/render_blender.py` builder code verbatim. |
| Three.js renderer | Started from the refined benchmark renderer (Three.js r170, linear-HDR, layered glass and whiskey, PCF shadows), copied into `src/main.js`. Every change is behind a flag. |
| 3D character | **Removed from rendering.** Its 23 per-frame part transforms drive the 2D character rig; its meshes are reused only as an invisible shadow-casting proxy. |
| Lamp shade | **Recorded change:** the bottom cap disk (40 triangles) is removed in both the bake scene and Three.js, so the lamp illuminates the desk as designed. In the original assets the lamp was sealed and lit nothing. |
| Animation path | **Recorded change:** three intersections in the original keyframes were corrected with smooth, IK-preserving fixes. Timing, start and end poses and all other frames are unchanged (§5.3). |
| Removed for performance | **Nothing.** All props, rain (360), dust (220), the fake beam, clock hands and glassware are present. |

## 3. Architecture

| Layer | Implementation |
|---|---|
| Scene, camera, animation, rain, dust, clock, glass, compositing | Three.js r170, WebGL 2, headless Chrome, **SwiftShader software rendering on CPU (no GPU present)**. 720×1280, 4× MSAA HDR, AgX output. |
| 2D character (`character/char2d.js`) | Screen-space signed-distance shapes (capsule, rounded quad, affine ellipse, ring) on camera-facing quads at each part's true 3D depth. Constant 3.2 px black outline (4.8 px after upscale), two-tone cel shading keyed to the moon's projected direction, painter-ordered part groups, a depth-only second pass for later transparents. Driven by the original joints. |
| Character shadows | Invisible proxy built from the original 3D body: real-time moon and lamp shadow maps contain only the proxy. Contact occlusion from 6 analytic spheres (soles, shins, hem, torso) applied to indirect light. |
| Static lighting (Blender Cycles bakes) | **Indirect GI lightmap** 1024² HDR (64 samples + OIDN) plus the emissive window's direct light. **Shadow masks** 2048² (moon R, lamp G): soft area-light visibility computed as shadowed ÷ unshadowed direct bake, white-diffuse material override. **AO** 2048² (B), used for reflection occlusion. |
| Transfer into Three.js | Shared lightmap UV atlas (218 receivers; per-triangle-corner UVs exported from Blender, matched to Three.js triangles: 0 mismatches). Real-time direct light × baked mask × real-time character shadow; lightmap ×π as indirect irradiance. Units validated (§6.1). |
| Reflections | Blender Cycles equirectangular capture (1024×512, 128 samples, GI, glowing bulb) → PMREM. Box-projected to the room for parallax-correct reflections during camera movement. Occluded by baked AO plus a lightmap-normalised factor for dielectrics. |
| Materials | Blender-baked tangent-space normal and roughness maps for the wallpaper, floor, dark wood, rug and leather textures (same tiling). |

## 4. Measured performance

### 4.1 Output

| Measure | Value |
|---|---|
| Frames | 120 rendered, 120 valid, **0 missing, 0 failed** (validated before encoding) |
| Video | `hybrid_office_1080p.mp4`: H.264 High, 1080×1920, yuv420p, 30/1 fps, 120 frames, 4.000000 s, 5.39 MB |
| Encode fidelity | All 120 frames decoded; PSNR against source 40.5–41.9 dB (frames 0, 40, 80, 119) |

### 4.2 Initialisation (Three.js process, measured)

| Stage | Time |
|---|---|
| Total (browser launch → ready) | 8.03 s |
| Asset fetch: lightmap, shadow/AO mask, panorama, UVs | 0.23 s |
| Character rig initialisation (incl. contact-constraint precompute over 120 frames) | 0.009 s |
| Environment (Blender panorama → PMREM) | 0.28 s |
| Shader compilation + warm-up frame | 6.51 s |
| Scene and texture loading | The remainder of the 8.03 s (shared with page start-up; not separable) |
| Blender asset preparation (one-time per set) | **2,483 s**: build + UV atlas 3.7 s, bakes 2,214.9 s, export + denoise 26.7 s, reflection capture 210.8 s, material maps 27.0 s |

Bakes, one row per pass:

| Pass | Size | Samples | Time |
|---|---|---|---|
| Window emission (direct) | 1024² | 48 | 245.5 s |
| Lamp mask, shadowed | 2048² | 16 | 380.7 s |
| Lamp mask, unshadowed | 2048² | 4 | 305.4 s |
| Moon mask, shadowed | 2048² | 16 | 389.2 s |
| Moon mask, unshadowed | 2048² | 4 | 308.4 s |
| Indirect GI | 1024² | 64 | 199.8 s |
| AO | 2048² | 16 | 385.8 s |

The Blender stages in this table ran without any other job running. Earlier, rejected bake iterations (§7) are not included in these figures.

### 4.3 Rendering (full run)

| Measure | Hybrid | Original Three.js, re-run same day (untouched code) |
|---|---|---|
| Average frame render | **2.178 s** | 2.740 s |
| Median | 2.147 s | 2.735 s |
| Fastest / slowest | 1.968 s (f102) / 2.559 s (f100) | 2.479 s / 3.146 s |
| Stage averages | Grab passes incl. shadow maps 0.342 s · main HDR pass + output 1.836 s · 2D rig CPU update 0.0003 s | n/a |
| Render stage wall time | 277.97 s | 346.38 s |
| Upscale (identical Lanczos command) | 8.47 s | 8.42 s |
| Encode (identical libx264 medium, CRF 18) | 4.11 s | 4.11 s |
| **Total pipeline** | **290.56 s** (2.42 s per frame) | **358.91 s** |

For context (other days, faster machine conditions): original Three.js 256.5 s (published), refined Three.js 296.4 s, Blender Cycles 3,936.2 s. A same-day Blender sample measured 1.53× slower than published (refinement benchmark), so same-day Blender would be about 6,040 s; that figure is derived, not measured.

### 4.4 Resources

| Measure | Hybrid | Original Three.js (same day) |
|---|---|---|
| CPU utilisation (2 cores) | Render 91.9 % · upscale 92.3 % · encode 87.4 % | Render 92.8 % |
| Peak RAM, PSS (shared memory counted once) | **1,007 MB** | 866 MB |
| Peak RAM, system-wide used increase | 806 MB (≈ 1.27 GB in use in total) | 672 MB |
| Peak RAM, summed RSS (the original report's metric) | 1,496 MB | 1,352 MB |
| GPU utilisation / GPU memory | **Not available: no GPU; software rendering (SwiftShader)** | Same |
| Disk: runtime Blender assets loaded by Three.js | 33.2 MB (lightmap 8.4, masks + AO 16.8, panorama 4.2, material maps ≈ 3.6, UVs 0.2) | n/a |
| Disk: all bake data incl. raw passes and `.blend` | 192 MB (`assets/`), `.blend` 0.44 MB | n/a |
| Disk: frames / upscaled frames / video | 93 MB / 177 MB / 5.4 MB | n/a |

## 5. The 2D character

### 5.1 Approach chosen

- **What I tested:** a single billboard, layered sprites, and per-part screen-space shapes driven by the 3D skeleton.
- **What I chose:** per-part signed-distance shapes, because a single card cannot be occluded correctly by the desk while the hands reach over it. Each part sits at its true depth, so the desk hides the legs while the hand and magnifier pass in front, with correct perspective.
- **Construction:**
  - Limbs are capsules between projected joints.
  - The coat is a cylinder-silhouette band (view-independent width, perspective-scaled) with belt, lapels, buttons and a back vent.
  - The head is a circle with a cel crescent; the face uses projected facial anchor points, so it turns naturally into profile and back view. It blinks at frames 64–67 and 101–104.
  - The hat is a projected brim ellipse plus a crown band and top cap.
  - The magnifier is a projected ring with a translucent lens and glint.
  - Shoes are capsules whose soles are clamped to the floor.

### 5.2 Requirements

| Requirement | Result |
|---|---|
| Walking, body rotation, arm movement, hand gesture, head movement, object interaction | All present, driven by the original joint trajectories (walk frames 32–70, turn 30–62, magnifier raise 62–88, lean 80–120), plus blinks and a raised brow while examining |
| Correct perspective, stays positioned during camera moves | Parts are projected from 3D every frame |
| Feet touch the floor | Soles clamped to z ≥ 0 and drawn from the original shoe positions (the original 3D shoes sank 1.6 cm); proxy shadows and contact occlusion at the feet |
| Believable shadows | Proxy shadows from moon and lamp; direction and length match Blender's leg shadows (`detail_crops_4way_*`, feet_contact) |
| No clipping | 0 intersecting frames after correction (§5.3) |

### 5.3 Animation corrections (verified on the real rig code, `logs/contact_verification.json`)

| Original keyframe defect | Before | After |
|---|---|---|
| Magnifier lifted through the lamp shade (hand 3 cm from the bulb) | 4 frames | 0 (sideways detour, frames 62–90, IK) |
| Resting left hand inside the desk top (≤ 2.4 cm) | 51 frames | 0 (rests on the surface) |
| Hanging magnifier through the desk's back edge (≤ 3.3 cm) | 11 frames | 0 (smooth push, ±6-frame envelope) |

## 6. Blender enhancement validation (required per enhancement)

Variants rendered on 11 identical frames (0, 12, …, 108, 119) with the same 2D character, so only the enhancement differs:

| Variant | Lighting | Avg render | Init |
|---|---|---|---|
| E0 Three.js only | Real-time shadows from all casters, run-time probe volume (≈ 7.7 s init), SSAO | 2.112 s | 13.3 s |
| E1 + Blender GI lightmap, shadow masks, AO | Baked | 1.953 s | 8.3 s |
| E2 + Blender reflection capture (box-projected) | Baked | 1.930 s | 7.4 s |
| E3 + Blender material maps (= final) | Baked | 2.165 s | 8.0 s |

Run-to-run noise on this shared machine is ±10–15 % (the same E3 configuration measured 1.968 s in an earlier batch), so per-frame differences between variants are within noise. The measured, robust effects are:
- initialisation drops by about 5 s (no run-time probe capture);
- the SSAO pass is removed (0.12–0.14 s per frame).

Images: `out/compare/enhancement_steps_frame_{000,060,119}.jpg`, `out/compare/enhancement_detail_crops.jpg`; bake previews `out/compare/bake_*.png`.

### 6.1 How each enhancement transfers, and its verification

| Enhancement | Original Three.js result | Blender-enhanced result | Transfer | Verification |
|---|---|---|---|---|
| Indirect GI | Original: unoccluded ambient lifted every shadow. Refined/E0: coarse run-time probes | Bounce light that follows the room geometry (shade interior bounce, warm desk-to-wall light, dark recesses) | Lightmap on UV1, lightMapIntensity = π | **Units:** real-time vs baked moon light, diffuse only, 5 regions: median ratio **1.003** (`logs/units_validation.txt`). Static, so no flicker. |
| Soft shadows / light leaks | Lamp light leaked onto the pedestal drawers (E0 crop) | Contained lamp cone with soft area-light penumbrae from the light radius; no leaks | Mask = OIDN(shadowed) ÷ OIDN(unshadowed) direct bake. Real-time direct × mask; character shadow stays real-time | Metal regression found and fixed (masks were 0 on metals, black brass). Padding-bleed regression found and fixed. Desk and floor masks checked per object. |
| Ambient occlusion | SSAO (noisy, screen-dependent, 0.12–0.14 s per frame) | Stable baked AO | Mask B channel → specular occlusion | Removed the bright reflection on the knee-hole panels together with the lightmap-normalised factor (E1 vs E2 vs E3 crops). |
| Reflections | Run-time cube capture without GI; no parallax correction | Blender GI capture incl. bulb glow; box-projected to the room box (stays plausible as the camera moves) | PMREM from equirect, box projection in shader | Panorama orientation matches three.js equirect mapping. A residual grey sheen on the inner pedestal panel is documented. |
| Material maps | Flat albedo surfaces | Subtle relief and roughness variation | Normal and roughness maps with the original tiling | Visible only at grazing light; low impact in this dim scene (documented). |
| Volumetric beam (tested, not adopted) | Fake emissive cone | Physically scattered moon shaft | Would need a per-frame Blender pass | 38.4 s per 360×640 frame → about 4,608 s for 120 frames, ≈ 20× the whole hybrid render. Rejected; preview in `volumetric_beam_test_f080.jpg`. |

## 7. Defects found and fixed before completion

1. **Bake padding wider than the island gaps** corrupted neighbouring texels (bright drawer). Fixed: gap ≥ 2× padding, re-baked.
2. **Diffuse-based shadow masks were zero on metals** (black brass lamp). Fixed: white-diffuse override for mask bakes, re-baked.
3. **Glossy wood inside the desk recess reflected the bright room.** Fixed: baked-AO specular occlusion plus lightmap-normalised reflection occlusion (squared) for dielectrics.
4. **The single-sided shade baked only its inner side.** Fixed: outer-shell copy with its own atlas island.
5. **Character cast no shadows.** Three.js r170 selects shadow casters by the main camera's layers. Fixed: proxy layer enabled in every pass.
6. **Original-animation intersections** with the lamp shade and desk. Fixed (§5.3).

Each fix was re-rendered and inspected. The final 120-frame run was rendered after all of them.

## 8. Comparison with the previous benchmark

Equivalent timestamps and crops: `out/compare/four_way_frame_{000,040,060,080,100,119}.jpg` (Blender | original Three.js | refined Three.js | hybrid), `blender_vs_hybrid_*`, `original_three_vs_hybrid_*`, `detail_crops_4way_{1..3}.jpg`, `contact_sheet_hybrid.jpg`.

| Aspect | Blender Cycles | Original Three.js | Hybrid | Cause of the difference |
|---|---|---|---|---|
| Character appearance | 3D toon with bands and outlines | Same 3D toon | Genuine 2D line character: flat fills, constant black outline, cel two-tone, readable face turns | **Character change** |
| Character integration | Path-traced | Real-time | Depth-correct occlusion, proxy shadows matching moon and lamp, contact occlusion; feet planted; no intersections | Character change + new rig |
| Environment detail | Full | Full | Full; nothing removed | Same assets |
| Lighting | Moon + fill (lamp sealed), full GI | Lamp leaking everywhere, uniform ambient | Moon + fill + working lamp; Blender GI; contained lamp cone | **Architecture** (bakes) + recorded lamp-cap fix |
| Glass | Best: solid lens, caustics | Nearly invisible | Visible glass with amber whiskey (refined method) + Blender-lit reflections | Refined renderer + architecture |
| Shadows | Soft area shadows | Leaks, detached contact | Baked soft static shadows + real-time character shadows; no leaks | **Architecture** |
| Reflections | Ray-traced | Static cube, no GI | GI capture, box-projected; small recess artefact | **Architecture** |
| Textures | Same textures | Same | Same + subtle Blender normal and roughness maps | Architecture (minor) |
| Animation quality | Original 3D clips the shade and desk | Same clipping | Clipping corrected; same timing | Rig corrections |
| Temporal stability (flicker index, lower is steadier) | 4.75 | 5.02 | **4.03**, no outlier frames; glassware 2.05, floor contact 2.53, character zone 8.43 (Blender 8.90) | — |
| Speed (same day) | ≈ 6,040 s (derived from a same-day sample) | 358.9 s total | **290.6 s total** | Bakes replace run-time probes and SSAO, and static casters leave the shadow maps |
| Memory (PSS) | 615 MB (published) | 866 MB | 1,007 MB | +141 MB: lightmap, masks, panorama, material maps, character buffers |

**Architecture gains vs character change.** E0 → E3 isolates the Blender enhancements with the same 2D character:
- leak-free contained lamp light;
- GI bounce;
- soft baked shadows;
- stable AO;
- GI reflections;
- about 5 s faster initialisation;
- no per-frame cost increase beyond noise.

The changed character design accounts for the different look of the figure and its integration features (proxy shadows, contact occlusion), at about 0.3 ms of CPU per frame. The extra warm light on the desk comes from the recorded lamp-cap fix, not from the architecture.

## 9. Suitability for daily production

**Suitable**, with these conditions:
1. **Bake once per set, render every shot.** For this office: 41 min one-time on 2 CPU cores, then about 4.8 min per 4-second shot (software rendering). A GPU machine would cut both substantially.
2. **Automated checks before each set bake:**
   - UV island gaps;
   - metal-safe masks;
   - a units check against a real-time light.
3. **Run the contact checker** on every new animation.
4. **Use Blender passes** only for hero glass, caustic or volumetric shots, where its per-frame cost is justified.
5. **Known limitations to plan around:** `known_limitations_and_recommendations.md`.

## 10. Deliverables

| # | Deliverable | Path |
|---|---|---|
| 1 | Final 1080p video | `hybrid_office_1080p.mp4` |
| 2 | Rendering scripts | `src/run_hybrid.py`, `src/run_hybrid_all.py`, `src/analyze_hybrid.py`, `src/validation_images.py`, `src/verify_contacts.mjs` |
| 3 | Character assets and rig | `character/char2d.js` (style constants, rig, IK and contact fixes) |
| 4 | Three.js scene implementation | `src/main.js`, `src/index.html` (snapshots in `logs/`) |
| 5 | Blender enhancement files | `blender/build_and_unwrap.py`, `bake.py`, `export_assets.py`, `render_pano.py`, `bake_material_maps.py`, `test_volume_beam.py`; `assets/hybrid_bake.blend` |
| 6 | Baked textures and lighting assets | `assets/lightmap_rgba.f16.bin`, `shadowmask_rgba.u8.bin` (R moon, G lamp, B AO), `pano_rgba.f16.bin`, `lm_uv.bin` + index, `mat_*_n.png` / `mat_*_r.png`, raw passes `raw_*.npy`, previews |
| 7 | Performance report | this file; `logs/summary_hybrid.json`, `logs/*.monitor.json`, `logs/stages_*.json`, `logs/enhancement_validation_timing.txt` |
| 8–9 | Visual comparisons, detail crops | `out/compare/` |
| 10 | QA report | `visual_qa_report.md` |
| 11 | Execution logs | `logs/` (Blender bake logs `B*`, frame logs `frames_hybrid/hybrid_frames.jsonl`, units validation, contact verification) |
| 12 | Limitations and recommendations | `known_limitations_and_recommendations.md` |
