# Technical investigation: Three.js r170 / WebGL 2 / headless Chrome / SwiftShader

Scope: find the actual root cause of each visual defect in the original Three.js benchmark before changing anything.
Every finding below was reproduced with a probe render (`probe/`, logged in `probe/*/probe.jsonl`).
Probe renders use the same scene, frames and resolution as the benchmark. For per-light comparisons, Blender was re-rendered with one light at a time from a copy of its script (`probe/blender/`); the original Blender pipeline was not modified.

## 1. Environment actually available (measured, `probe/orig/capabilities.json`)

| Item | Value |
|---|---|
| Context | WebGL 2.0 (OpenGL ES 3.0 Chromium), GLSL ES 3.00, ANGLE → SwiftShader (CPU) |
| CPU threads | 2 (`navigator.hardwareConcurrency` = 2) |
| MSAA | `MAX_SAMPLES` = 4 (canvas and render targets) |
| Float render targets | `EXT_color_buffer_float`, `EXT_color_buffer_half_float`, `EXT_float_blend`, `OES_texture_float_linear` all present: RGBA16F/32F render targets and linear-filtered float textures (including 3D) work |
| Texture limits | 8192² 2D, 16384 cube, 32 fragment texture units, 4096 fragment uniform vectors |
| Depth | 24-bit default framebuffer; depth textures supported |

**Conclusion:** the software renderer supports everything needed for linear-HDR compositing, screen-space passes, 3D lookup textures and float probes. Its cost model is the limit, not its feature set (section 12).

## 2–4. Transparency, multiple transmissive objects, refraction, transparent objects behind glass

How r170 renders `MeshPhysicalMaterial.transmission`:
1. Opaque objects are rendered into an internal transmission render target, which gets mipmaps.
2. For transmissive objects with `side = DoubleSide`, their back faces are added.
3. Each transmissive surface samples that target.

| Defect | Root cause |
|---|---|
| Decanter and tumblers almost invisible | The glass is white, rough 0.02, and `thickness` 0.01 m, so it shows almost no refraction offset and no absorption. What remains visible is only ~4 % Fresnel reflection of a dark room. |
| Whiskey invisible | The whiskey is also a transmissive object. Transmissive objects are **not** in the transmission target, so the decanter samples a background without whiskey. The decanter's front surface also writes depth first (`transparent:false`), so the whiskey behind it fails the depth test. |
| Transparent objects behind glass invisible | The transmission target contains opaque objects only, so transparent rain behind the window glass never appears in it. The original therefore had to draw rain opaque. |
| Rain faint once made transparent | The renderer tone-maps each object in its own shader (AgX + sRGB), then blends. Alpha blending therefore happens in display space, not in linear light as in Cycles. Sub-pixel streaks lose most of their contrast: window-region linear mean 0.0498 against Blender's 0.0722. |

**Conclusion:** the physical-transmission path cannot represent glass that contains liquid, glass in front of glass, or transparent particles behind glass. This is architectural in r170, not a material-tuning problem.

## 5–7. Shadow maps: precision, bias, thin geometry, filtering

| Defect | Root cause (evidence) |
|---|---|
| Green shade renders white | The lathe shade's normals point **inward**: 75 % of normals face the axis (geometry check). With `FrontSide`, Three.js culls the shade's outer surface and shows the far inner wall lit by the bulb, so the shade appears white. Cycles shades both sides. |
| Light leaks through the shade | The shadow pass draws a `FrontSide` material with `BackSide`. Seen from the light inside the shade, the inner surface is front-facing, so it is culled: **the shade cast no shadow at all**. The upper-left wall was 2–4× brighter than Blender (0.0114 against 0.0056 linear). |
| Leak persists after enabling double-sided shadows | (a) The shared generator's `lathe(cap=True)` closes the shade's **bottom opening with a disk 2 cm below the light**, but the shadow camera's near plane was 5 cm, so the cap was clipped out of the shadow map. (b) With near = 5 mm, a shadow-atlas dump (`probe/shadow_atlas.png`) showed the cap present in the down face but **missing from all four side faces**. Every cap triangle shares the fan-centre vertex directly below the light, which lies exactly on each side face's camera plane (clip-space w = 0). SwiftShader drops these triangles. A 0.7 mm light offset restores them (`probe/shadow_atlas_eps.png`), and the lamp-only contribution falls to Blender's level (desk 0.0014, Blender 0.0176). |
| The Blender reference's desk lamp is effectively off | Because of the sealed shade, Blender's lamp-only render is nearly black (`probe/BL0`). The bright papers in the Blender reference are lit by the moon (`probe/BL1`). The original Three.js leaked the lamp everywhere, which explains the "excessive lamp hotspot". This is a defect in the shared scene asset, not in either renderer. |
| Light leaking around the shoes | `normalBias` = 0.02 m offsets each receiver's lookup 2 cm along its normal, about half the shoe height (3.6 cm), so shadows detach from the contact point. 0.004 m keeps contact without acne at the fitted depth range. |
| Depth range | The spot and point shadow cameras used far = 500 m (default) with near = 0.05 m. The room is 6 × 5 × 3.2 m, so far was refitted to 9 m. |
| Hard shadows | `PCFSoftShadowMap` ignores `shadow.radius` and uses a fixed small bilinear kernel. `PCFShadowMap` honours the radius (17-tap kernel), giving controllable penumbrae at the same resolution. |

## 8. Light falloff and units (per-light Blender vs Three.js, `probe/BL*` vs `probe/L*`)

- **Units:** both engines use inverse-square falloff with W/(4π) → cd. The fill light matches Blender to within 2 % (desk 0.0346 vs 0.0353; upper wall 0.0052 vs 0.0053), so the unit conversion is correct.
- **Spot blend:** the definitions differ. Cycles applies smoothstep from cos(half) over (1 − cos(half)) · blend; Three.js uses an inner cone of angle · (1 − penumbra). For 32° with blend 0.25, the Blender-equivalent penumbra is 0.134, not 0.25. This is now converted.
- **World light:** Blender's world-only pass is ≈ 0 inside the closed room, because walls and ceiling occlude the world. The original `AmbientLight` added unoccluded world light everywhere, lifting all shadows.
- **Environment diffuse:** the original static cube capture also contributed IBL *diffuse* uniformly, a second unoccluded ambient term.
- **Night window:** Blender's emissive night backdrop lights the room slightly (desk 0.0157 in the emission-only pass). Three.js emissive meshes do not emit light. This is small and not compensated.
- **Bounce light:** Blender's moon-only pass (with GI) is brighter than Three.js direct-only by roughly 25 % on the desk and 35–45 % on the floor pool. The remainder is bounce light. Three.js had none, because the uniform ambient described above is not bounce light.

## 9–11. Framebuffers, shader compilation, post-processing

- **Float targets:** RGBA16F render targets with 4× MSAA work, so the scene can be rendered to a linear-HDR target and tone-mapped once (AgX + sRGB) in a fullscreen output pass. All blending then happens in linear light, as in Cycles.
- **Shader patching:** `onBeforeCompile` receives shaders with **unexpanded** `#include`s, so edits to code inside chunks (e.g. `lights_fragment_begin`) silently do nothing unless the chunk is expanded first. The first probe-volume attempt had no effect for this reason. Measured: probe intensity 0 and 4× gave identical images.
- **Compilation:** about 4.2–4.8 s for all programs, plus about 7 s for environment and probe captures, all counted in initialisation.
- **Screen-space passes:** depth prepass, SSAO and a 4×4 depth-aware blur cost 0.12–0.16 s per frame at half resolution.

## 12. Performance characteristics of the software renderer

| Observation | Measurement |
|---|---|
| Main lit pass, 720×1280 4× MSAA, 21k triangles, 2 shadowed lights | ≈ 1.2–1.4 s |
| Shadow maps (1024² point cube = 6 faces, plus 2048² spot) | ≈ 0.2–0.4 s; rendered **once** per frame now |
| Dynamic indexing into a 108-entry uniform array per fragment (first probe-volume version) | Main pass 1.35 → 2.5 s |
| Same data as three 3×2×2 float 3D textures (hardware trilinear) | No measurable cost |
| Stage-timing syncs (`readPixels` 1 px) | Negligible. Reading from a half-float target with UNSIGNED_BYTE is invalid and returns immediately, so it is not a sync. The first grab timings (~20 ms) were wrong for that reason; the real figure is 0.4–0.7 s, including shadow maps. |
| Run-to-run timing noise on single preview frames | ±15–30 %. Only full 120-frame runs are used for reported numbers. |

## Decisions taken from the investigation

1. **Glass:** replace the transmission pass with a scissored HDR grab of the background behind the glassware.
   - Whiskey refracts that grab with Cycles-style tint, Beer–Lambert absorption, Fresnel and a moonlight transmission term.
   - Back walls are drawn into a second grab layer.
   - Glass fronts composite the grab in linear light: thin-wall Fresnel plus a path-length rim. Solid stopper and lens use stronger offsets.
2. **Linear HDR scene target:** add a single AgX output pass (rain transparent again, blended in linear).
3. **Shade:** draw and shadow both sides; lamp shadow near = 5 mm; 0.7 mm SwiftShader w=0 guard.
4. **Shadows:** PCF with radius 2.5; normalBias 0.004 m; far fitted to 9 m.
5. **Indirect light:** remove the unoccluded ambient and the uniform environment diffuse.
   - Add a 3×2×2 SH irradiance volume captured from the lit room, iterated for 2 bounces and stored as L1 SH in 3D textures.
   - Apply half-resolution SSAO to indirect light only.
   - The environment map stays for specular.
6. **Spot blend:** convert to Cycles' definition.
7. **Fake beam:** the open cone is drawn double-sided, as Cycles shades both faces.
