# Visual QA report: refined Three.js (final render)

**Method.** Actual rendered frames were inspected, not viewport screenshots: the 720×1280 PNGs, the Lanczos 1080×1920 frames, and frames decoded back from the final MP4. The comparisons use identical timestamps and crop windows against the original Three.js and the Blender reference (`out/compare/`).

## Checklist

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Full office composition | Pass. Same framing, objects and animation; mood now matches Blender's dark, moonlit room | `three_way_frame_*.jpg` |
| 2 | Decanter | Pass. Glass walls, Fresnel rims, highlights and the refracting stopper are visible. Less lens distortion than Cycles' solid glass | `detail_crops_3way_A.jpg` (decanter_whiskey) |
| 3 | Whiskey | Pass. Amber liquid with a visible surface and meniscus line, refraction of the background, moon transmission. Slightly flatter than Cycles | same |
| 4 | Drinking glasses | Pass. Rims and reflections; amber pour in tumbler 0; the empty tumbler is readable as glass | crop "tumblers" |
| 5 | Green lamp shade | Pass. Green with a glossy highlight; no washout | crop "lamp_shade" |
| 6 | Lamp illumination | Pass against the reference. The lamp is enclosed by the shared asset's capped shade in both engines, so there is no hotspot and no leak | `technical_investigation.md` §5–7 |
| 7 | Character outlines | Pass. Identical toon look, 3 bands, outline thickness | crop "character_outline" |
| 8 | Character contact shadows | Pass. Shoe shadows touch the floor; the original's leak gap is gone | crops "shoes_contact", "floor_shadows" |
| 9 | Furniture shadows | Pass. Desk and lamp shadows in place. Penumbrae narrower and the rug shadow darker than Cycles (less GI fill) | `blender_vs_refined_frame_*.jpg` |
| 10 | Metallic objects | Pass. Brass lamp base and watch reflect the room probe; they don't look plastic | crop "metal_brass_watch" |
| 11 | Fine environmental textures | Pass. Wallpaper, wood and rug unchanged in sharpness | full frames |
| 12 | Rain | Pass. Transparent, alpha-blended in linear light, visible through the window glass | crop "rain_window" |
| 13 | Dust | Pass. All 220 specks present; slightly dimmer than Cycles' wider-filtered specks | crop "dust_wall" |
| 14 | Clock markings | Pass. Numerals sharp. Cycles shows a broad window reflection on the clock glass; the single reflection probe does not | crop "clock_markings" |
| 15 | Newspaper text | Pass. Readable, same as the original | crop "newspaper_text" |
| 16 | Door lettering | **Not inspectable.** The door is off camera in every frame of both engines (projected screen x > 2500 px on a 720 px frame) | projection check in the session log |
| 17 | Camera movement | Pass. Same path; continuous | contact sheet |
| 18 | Final upscaled video | Pass. 120 frames decoded, 4.000 s, 30 fps, 1080×1920; PSNR 41.5–43.0 dB against the source frames | `encoded_refined_frame_*.jpg`, `logs/summary_refined.json` |

## Temporal QA (all 120 frames, automated + contact sheet)

| Metric | Refined | Original Three.js | Blender |
|---|---|---|---|
| Flicker index, mean / p95 | 3.67 / 5.90 | 5.02 / 7.45 | 4.75 / 7.19 |
| Outlier frames (flicker z > 4) | none | none | none |
| Glassware region flicker | 1.58 | 1.85 | 1.85 |
| Floor-contact region flicker | 2.34 | 2.38 | 2.41 |
| Desk-top luma second-difference max (popping indicator) | 2.48 | 15.27 | — |

- **Popping and colour:** no transparency popping, shader instability, shadow crawling or colour fluctuation was found. The draw order of the transparent layers (rain → pane → back walls → beam → glass → dust) is fixed by `renderOrder`, not by per-frame depth sorting.
- **Refraction sampling:** the scissored grab region changes size each frame. Refraction lookups are clamped to that frame's valid region, so no pixel can read stale data from an earlier frame.
- **Static captures:** the irradiance probes and the reflection probe are captured once at initialisation, so they cannot flicker.
- **SSAO noise:** SSAO uses a fixed 4×4 Bayer rotation removed by an exactly matching 4×4 depth-aware blur. No screen-locked pattern is visible in the sequence.

## Defects found during QA and their resolution

| Defect | Cause | Resolution | Verified in final render |
|---|---|---|---|
| Rain faint after it was made transparent | Display-space blending after per-object tone mapping | Linear-HDR target + single output pass | Yes |
| Lamp still leaked after the double-sided fix | 5 cm shadow near plane, then the SwiftShader w = 0 triangle drop | Near plane 5 mm + 0.7 mm guard | Yes (lamp-only pass ≈ Blender) |
| Probe volume had no effect | `onBeforeCompile` sees unexpanded `#include`s | Patch the expanded chunks | Yes (A/B intensity 0 vs 4 now differ) |
| Probe volume doubled the main pass | Dynamic uniform-array indexing is slow in SwiftShader | 3D float textures with hardware trilinear | Yes (2.2 s/frame) |
| Whiskey milky, then pale in the tumbler | Overstrong backlight term; path-only absorption | Cycles-style colour² tint + mild Beer–Lambert; backlight 0.12 | Yes |
| Bright edge on the window head | Static env-probe reflection at a grazing angle (Blender shows the same edge, about 1.5× dimmer) | Accepted; documented | n/a |
