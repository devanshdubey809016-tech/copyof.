# Known limitations and recommended improvements: hybrid 2D character + Blender-baked Three.js office

## Deliberate deviations from the original benchmark (recorded)

1. **Lamp shade opened.**
   - **Problem:** the shared generator's `lathe(cap=True)` sealed the shade's bottom with a disk 2 cm below the light. In the original Blender reference the desk lamp therefore lit nothing.
   - **Change:** in this hybrid scene the 40 bottom-cap triangles are removed, in the Blender bake scene and in Three.js alike. The brief asks for "natural illumination, lamp glow", so the lamp now works as designed.
   - **Consequence:** the hybrid has a warm lamp pool and lamp shadows that the Blender reference does not have. Brightness comparisons against Blender include this extra light.
   - **Unchanged:** all other geometry, materials, textures, lights, camera and animation are the original data, read from `shared/scene.json` and `geom.bin`.
2. **Character replaced.** The 3D toon character is replaced by the 2D line character (the intended change). This is not an identical rendering workload: the 2D character costs about 0.3 ms of CPU and a few thousand screen pixels of fragment work. The 3D character's 23 meshes (and outline hulls) are no longer drawn, and are used only as an invisible shadow proxy.
3. **Corrections to the original animation path.**
   - **What the original keyframes do:**
     - lift the magnifying glass straight through the lamp shade (frames 73–76; the hand is 3 cm from the bulb);
     - push the resting left hand up to 2.4 cm into the desk top (51 frames);
     - drag the hanging magnifier through the desk's back edge (11 frames).
   - **How it is fixed:** smooth corrections replace those intersections, with arm lengths kept exact by 2-bone IK:
     - a sideways detour of the right hand and magnifier (sin² window, frames 62–90);
     - contact constraints, pushing up or back, with a ±6-frame envelope.
   - **Unchanged:** timing, start and end poses, and every other frame. Verified with `src/verify_contacts.mjs`: 0 intersecting frames after correction, against 51 + 11 + 4 before.
4. **Original elements kept but not part of the bake.** The fake volumetric beam (an emissive cone), rain and dust stay real-time Three.js elements, as in the original.

## Remaining visual limitations

| Area | Limitation | Recommended improvement |
|---|---|---|
| Reflections | One Blender reflection capture, box-projected to the room box. It is correct in open space and for metals. In recesses (the desk knee-hole panels) the box proxy cannot represent local occluders; AO and lightmap-normalised occlusion reduce this, but a faint grey sheen remains on the inner pedestal panel (E2/E3 vs E1 crops). | Add 2–3 local Blender reflection captures (under-desk, desk-top, window) blended by zone, or screen-space reflections for the floor and desk only. |
| Glass | The decanter, tumblers and liquid use the refined screen-space refraction approach, now with the Blender-lit reflection capture. True solid-glass lens distortion and caustics, as Cycles renders them, are not reproduced. Glass shadows come from the bake (Cycles shadow rays treat glass as opaque); the soft amber caustic from the indirect bake is very faint at 64 samples. | Render a per-shot Blender glass/caustic pass only for hero close-ups; bake caustics at more samples into a dedicated small atlas region. |
| Lightmap resolution | 1024² GI and 2048² masks over an atlas with 21.6 % coverage (margins must be at least 2× the bake padding to avoid bleed). Indirect texels are about 2.8 cm; mask texels about 1.4 cm. Small props get few texels. | Weight texel density by screen importance (desk props and floor ×3, ceiling ×0.3), or split into 2–4 atlases. |
| Dynamic objects | Clock hands are not lightmapped (they rotate) and get real-time direct light only. The character receives no baked light by design (flat 2D). | None needed for this scene. |
| Volumetrics | A Blender volumetric moon beam was tested: 38.4 s for one 360×640 frame, which extrapolates to 4,608 s for 120 frames, about 20× the whole hybrid render. Not adopted; the original fake beam is kept. | Bake a static volumetric light shaft into a 3D texture and ray-march it in Three.js (cheap, camera-correct), or render the volume pass only for slow-camera hero shots. |
| Material maps | The Blender-derived normal and roughness maps are visually subtle under this dim moonlight (E2 → E3 differences are small). | Keep (negligible cost), but source dedicated height or roughness textures for stronger relief. |
| Character | Constant-pixel outlines and flat cel shading are intentional. The character does not darken in shadow (2D style choice, as the original toon). The hat crown is a band plus a top ellipse; there is no hair or back-of-head detail when facing away. Hands are mitten circles with a thumb nub. | Add a back-view head detail and a simple scene-tint multiplier per shot if art direction wants the character to sit deeper in the lighting. |
| Platform | Software WebGL (SwiftShader, 2 CPU cores) with no GPU, so GPU utilisation and GPU memory cannot be measured. Single-frame timings vary ±10–30 % between runs on this shared machine; full-run numbers are used. | Run the same pipeline on a machine with a GPU (Three.js frame cost is expected to fall by one to two orders of magnitude; the Blender bakes also benefit from a GPU). |

## Pipeline risks found during this benchmark (and how they are now guarded)

| Risk | Guard now in place |
|---|---|
| Bake padding larger than the gap between atlas islands corrupts neighbouring texels (seen on drawer faces) | Island gap 0.006 UV, at least 2× the padding at the largest bake size |
| Diffuse-based shadow masks are zero on metals (seen as a black brass lamp) | Mask bakes use a white-diffuse material override, keeping visibility purely geometric |
| Three.js r170 selects shadow casters by the main camera's layers, not the shadow camera's (character shadows were missing) | Proxy layer enabled in every pass; proxies write no colour or depth |
| Single-sided surfaces bake only one side (the shade's outside would have shown interior lighting) | Separate outer-shell copy with its own atlas island |
| `onBeforeCompile` sees unexpanded `#include`s | Chunks are expanded before patching |
| SwiftShader drops triangles with a vertex exactly on a shadow camera's plane (from the refinement benchmark) | 0.7 mm light offset kept |

## Recommendation for daily production

- **Use the architecture.** The Three.js render per shot is fast (measured in the main report). The Blender bakes are a one-time cost per set: about 41 minutes of CPU time for this office on 2 cores, reusable for every shot in the same set if the static lights do not change.
- **Bake the set once, then iterate on shots.** Re-bake only when static lights or set geometry change.
- **Before any set bake, run these automated checks:**
  - UV island gaps;
  - metal-safe masks;
  - a units check against a real-time light (`logs/units_validation.txt`: median ratio 1.003).
- **Run the contact checker** (`verify_contacts.mjs`) on every new animation, so intersections are caught before rendering.
