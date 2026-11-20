# Visual QA report: hybrid office (final render)

**What was inspected:**
- the actual output frames: 720×1280 PNGs, 1080×1920 upscaled frames, and frames decoded back from `hybrid_office_1080p.mp4`;
- the first, last and middle frames (0, 40, 60, 80, 100, 119);
- the contact and interaction frames (56–76, 90, 119);
- a 120-frame contact sheet, 4-way crops at identical windows, and automated temporal metrics.

## Characters

| Check | Result |
|---|---|
| Genuinely 2D? | Yes. Flat fills, constant 3.2 px (4.8 px at 1080p) black outlines, two-tone cel shading, no 3D shading or volume. The back view, profile (f55) and front (f65+) are read from projected anchors like a 2D turnaround. |
| Clean outlines | SDF anti-aliased edges, consistent width at every depth |
| Smooth animation | The original joint curves at 30 fps; corrections use sin² and ±6-frame envelopes, with no jumps. Character-zone flicker 8.43 (Blender 8.90, original Three.js 9.32), with walking, rain and dust in that region. |
| Consistent proportions | Bone lengths kept exactly by IK; head, coat and hat sizes come from the original geometry |
| Believable shadows | Proxy shadows from moon and lamp: leg shadows on the floor and torso shadow on the desk match Blender's direction and length; the magnifier's lamp shadow sweeps the desk during the lift |
| Natural integration | Desk occludes the legs; the hand and magnifier pass in front; dust and beam sort correctly against the character (depth pass) |
| Feet | Soles on the floor in every frame (clamped); contact occlusion and shadows under the shoes |

## Environment

| Check | Result |
|---|---|
| Original objects preserved | All 257 objects, rain, dust, beam and clock hands present (contact sheet, 4-way frames) |
| Textures detailed | Original textures plus Blender normal and roughness maps; newspaper text and clock numerals sharp |
| Natural lighting | Moon pool, fill, contained lamp cone with soft penumbra, GI bounce; recesses dark |
| Green lamp | Green outside, lit inside, open bottom with bulb glow, no leak through the shade |
| Glass / whiskey | Decanter and tumblers read as glass, with amber whiskey, liquid surface and Blender-lit reflections. Less lens distortion than Cycles. |
| Shadows / reflections | Leak-free soft static shadows. Metals reflect the GI capture. **Residual:** a faint grey sheen on the inner right-pedestal panel (box-projected reflection in a recess), reduced but not eliminated. |

## Animation

| Check | Result |
|---|---|
| Floating feet | None |
| Object intersections / character clipping | **0 frames** after correction, measured on the real rig (`logs/contact_verification.json`). The original keyframes had 4 shade, 51 left-hand and 11 magnifier intersection frames. |
| Sudden movement | None (contact sheet; luma frame-to-frame max 8.20 vs Blender 9.37) |
| Flickering | Flicker index 4.03 (p95 6.21) vs Blender 4.75 and original Three.js 5.02; **no outlier frames** (z > 4) |
| Missing objects | None |
| Camera consistency | The original path, unchanged |

## Encoded video

- 120 frames decoded, 4.000 s, 30 fps, 1080×1920, yuv420p.
- PSNR against the upscaled source: 41.9 / 40.9 / 41.0 / 40.5 dB at frames 0, 40, 80 and 119.

## Defects found during QA (all fixed and re-verified in the final render)

1. **No character shadows:** a layer selection bug in Three.js r170 shadow casting.
2. **Black brass lamp:** the metal masks.
3. **Bright desk-recess panels:** reflection occlusion.
4. **Bright drawer:** bake padding bleed.
5. **Hand through the lamp shade, and hand and magnifier through the desk:** in the original keyframes.

The previously rendered sequences with defects are kept in `probe/rejected_run_*` for traceability.
