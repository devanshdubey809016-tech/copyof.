# Three.js visual-quality refinement benchmark: report

All work is in `/home/claude/bench/threejs_refinement/`. The original benchmark, its videos, frames, logs and shared scene assets were not modified. The original Three.js re-run below used the untouched original code, with output redirected into this directory.

## Result in one paragraph

The refined Three.js renderer rendered all 120 frames and produced a valid 4.000 s, 30 fps, 1080×1920 H.264 video. Changes against the original Three.js:
- **Glass:** the decanter, whiskey and tumblers are now clearly visible glass with amber liquid.
- **Lamp shade:** green instead of white.
- **Leaks and lighting:** the lamp and shoe light leaks are gone, and lighting now matches Blender's per-region luminance about twice as closely (median error 19 % against 39 %).
- **Rain:** transparent again, blended in linear light.
- **Speed:** under identical machine conditions it is **16 % faster** than the original (296.4 s against 352.4 s), because the new glass path is cheaper than the physical-transmission pass it replaces.
- **Machine conditions:** the original's published 256.5 s was measured on a faster day. Today the same unmodified original took 352.4 s (pixel-identical output), and Blender ran 1.53× slower than published on a same-day sample.

Blender is still ahead on true refraction through solid glass, caustics, soft area-light shadows and full multi-bounce GI.

## Comparison table

| Metric | Original Three.js | Refined Three.js | Original Blender |
|---|---|---|---|
| Total execution time | 256.5 s published · **352.4 s re-run today** (same code, pixel-identical output) | **296.4 s** (render 285.2 + upscale 7.65 + encode 3.58) | 3,936.2 s published (today's 11-frame sample: 1.53× slower than published) |
| Average frame time (render) | 1.93 s published · 2.69 s today | **2.21 s** (median 2.16, fastest 1.91 s f27, slowest 2.75 s f94) | 32.3 s published · 50.4 s today (frames 42–52) |
| Peak RAM | 1,351 MB summed RSS (published) · today: RSS 1,343 / **PSS 868** / system Δ 668 MB | Summed RSS 1,363 MB · **PSS 875 MB** (shared pages counted once) · system-wide used Δ 682 MB (≈ 1.10 GB total used) | 615 MB |
| Glass quality | Decanter and tumblers nearly invisible, no whiskey, rain had to be opaque | Visible walls with Fresnel rims and highlights; amber whiskey with liquid surface and refraction; stopper and lens refract | Physically refracting solid glass, golden glow, caustics: best |
| Lighting quality | Lamp leaked through the shade (light everywhere, hotspot); unoccluded ambient lifted walls 2–4×. Median region error 39 % | Moon-driven like Blender; 2-bounce SH probe volume; no uniform ambient. Median region error **19 %**, about 15 % darker overall | Path-traced reference |
| Shadow quality | No shade shadow (leak); shoe shadows detached; hard PCFSoft | Shade occludes; contact at shoes; PCF penumbra; SSAO on indirect only | Soft area-light shadows with contact hardening: best |
| Material quality | Green shade rendered white; metals OK | Shade green; whiskey; metals reflect the room probe | Reference |
| Character appearance | 2D toon, 3 bands, black outlines | **Unchanged** (same shader and outlines; identical in crops) | Same design |
| Temporal stability (flicker index) | 5.02, no outlier frames | **3.67**, no outlier frames; glassware 1.58 (Blender 1.85) | 4.75, no outlier frames |

The flicker index is the mean |f_t − (f_{t−1} + f_{t+1})/2| of luma at 360×640; smooth motion cancels out. Regional values are in `logs/summary_refined.json`.

## Performance detail (refined, full run)

| Stage | Measurement |
|---|---|
| Initialisation (browser, scene, textures) | 12.80 s in total |
| Reflection capture + 12-probe irradiance volume, 2 bounces | 7.70 s (included in init) |
| Shader compilation + warm-up frame | 4.24 s (included in init) |
| Frame rendering, average per frame | 2.205 s. Depth prepass + SSAO 0.142 s · grab passes incl. shadow maps 0.625 s · main HDR pass + AgX output 1.438 s |
| Post-processing | In-frame (SSAO, output tone map); no separate denoise stage |
| Readback + PNG encode / transfer + write | 3.68 s / 3.55 s in total |
| Upscaling (Lanczos, identical command) | 7.65 s |
| Encoding (libx264 medium, CRF 18, yuv420p, identical command) | 3.58 s |
| **Total execution** | **296.4 s** |
| Whole pipeline per frame | 2.47 s (original: 2.14 s published, 2.94 s today) |
| CPU utilisation (2 cores) | Render 91.3 % · upscale 91.5 % · encode 86.7 % |
| Failed / missing frames | 0 / 0. Every PNG was validated before encoding (`logs/refined_frame_validation.json`) |

**Memory method.** The original report summed the RSS of all Chrome processes, which counts shared pages several times. This run also records PSS (proportional set size: shared pages divided between the processes using them) and system-wide used RAM against a pre-stage baseline (`logs/*.monitor.json`).

**Machine conditions.** Run-to-run noise on this shared 2-core machine is large: ±15–30 % between identical single-frame previews, and a 10-frame ablation once measured a feature-removed build as slower. Only full runs are used for headline numbers, and every cross-version comparison above was measured on the same day.

## Improvements and what they cost

| # | Change | Root cause addressed | Visual result | Cost (measured) |
|---|---|---|---|---|
| 1 | Scissored HDR "grab" of the background behind the glassware. Whiskey refracts it with Cycles-style tint (colour²), Beer–Lambert absorption, Fresnel and a moon transmission term. Back walls go into a second grab layer. Glass fronts composite the grab in linear light (thin-wall Fresnel + rim path length). Stopper and lens are solid refractors. | The transmission target holds opaque objects only, so liquid inside glass, and glass behind glass, cannot appear (investigation §2–4) | Decanter, whiskey and tumblers visible and readable | The grab stage replaces the transmission pass. Old transmission path in a 10-frame ablation: 3.6 s/frame against 2.1 s. Net **saving** |
| 2 | Linear-HDR 4× MSAA scene target + one AgX/sRGB output pass | Per-object tone mapping blended transparent objects in display space | Rain transparent and visible through glass; beam blends like Cycles | Within noise (one fullscreen pass + MSAA resolve) |
| 3 | Shade drawn and shadowed on both sides; lamp shadow near plane 5 mm; 0.7 mm guard against SwiftShader's w = 0 triangle drop | Inward normals were culled in colour and shadow passes; the cap was clipped by the near plane; SwiftShader dropped cap triangles in 4 cube faces | Shade green; lamp leak gone (matches Blender) | None |
| 4 | PCF (radius 2.5), normalBias 0.02 → 0.004, shadow far 500 → 9 m, shadow maps rendered once per frame | Peter-panning at the shoes; PCFSoft ignores radius; wasted depth range | Contact at shoes, softer edges | None; shadow maps were already per-frame |
| 5 | Remove unoccluded `AmbientLight` and uniform env-diffuse. Add a 3×2×2 SH irradiance volume (2 bounces, L1 in 3D textures) and half-resolution SSAO on indirect light only. The environment map is now specular only. | A closed room occludes the world (Blender world-only pass ≈ 0); the old ambient lifted every shadow | Walls within 2–30 % of Blender (were +100–400 %) | Init +4–5 s. SSAO 0.14 s/frame (6 % of render). Probe lookup ≈ 0 (the uniform-array version cost +1.1 s/frame and was rejected) |
| 6 | Spot penumbra converted to Cycles' blend definition (0.25 → 0.134) | Different smoothstep definitions | Moon pool edge matches | None |
| 7 | Fake beam cone drawn double-sided | Cycles shades both faces of the open cone | Window and beam brightness closer to Blender (0.050 → 0.063; Blender 0.072) | Small; within noise |

Rejected after testing:
- **Single SH probe:** lifted the far walls 60 % above Blender.
- **Strong whiskey backlight term:** made the liquid look milky.
- **Path-only Beer–Lambert absorption:** made the shallow tumbler pour look pale; the Cycles-style tint matched Blender.
- **Uniform-array probe volume:** too slow in SwiftShader.

## Acceptance criteria

| # | Criterion | Status |
|---|---|---|
| 1 | All 120 frames render | **Met.** 120/120 valid PNGs, 0 failed |
| 2 | Exactly 4 s at 30 fps | **Met.** ffprobe: 4.000000 s, 30/1, 120 frames |
| 3 | 1080×1920 | **Met.** H.264 High, yuv420p, CRF 18, medium, Lanczos upscale |
| 4 | Scene complexity preserved | **Met.** Same scene file: 257 objects, 21,042 triangles, 11 textures, 360 rain + 220 dust particles, same camera and animation. Nothing removed |
| 5 | Character design consistent | **Met.** Toon shader, 3 bands and outlines unchanged; crops identical in style |
| 6 | Decanter glass clearly visible and convincing | **Met, with a gap.** Visible walls, rims, highlights, stopper refraction. Less lens distortion and no warm glass body compared with Cycles |
| 7 | Whiskey visible inside the decanter | **Met** |
| 8 | Drinking glasses recognisable as glass | **Met.** Rims, reflections, amber pour in tumbler 0 |
| 9 | Green lamp shade keeps its colour | **Met** |
| 10 | Lamp lighting looks natural | **Met against the reference.** The shared asset seals the shade (see `remaining_limitations.md`), so in both engines the lamp does not light the desk |
| 11 | Shadows and contact shadows improved | **Met.** Penumbrae still narrower than Cycles |
| 12 | Light leakage reduced or eliminated | **Met.** Lamp and shoe leaks eliminated |
| 13 | Rain and dust consistent | **Met.** Rain transparent through glass; dust specks slightly dimmer than Blender |
| 14 | No significant new temporal defects | **Met.** Flicker index lower than both references; no outlier frames; refraction lookups clamped to the per-frame valid region |
| 15 | Performance measured accurately | **Met.** Stage-level timings, PSS and system-wide memory, same-day baselines for both engines |
| 16 | Final encoded video inspected | **Met.** All 120 frames decoded; PSNR 41.5–43.0 dB against the source; decoded frames reviewed (`out/compare/encoded_refined_frame_*.jpg`) |

## Is Three.js suitable as the primary production renderer?

**Yes, for this style, with caveats.**
- **Where it is ready:** it delivers the illustrated toon-character look identically to Blender. Lighting and atmosphere are now within the range a viewer reads as the same scene. It renders a 4-second shot in about 5 minutes on 2 CPU cores (about 1.2 min per second of video), and an estimated ≈ 20× faster than Cycles under the same-day conditions (13.3× against Blender's faster published run).
- **Where Cycles is still clearly better:**
  - hero glass and liquid close-ups (true refraction, caustics);
  - soft area-light shadows;
  - full GI.
- **Practical recommendation:** use Three.js as the primary renderer for character-driven shots. Reserve Cycles for the few hero close-ups where glass, liquid or caustics are the subject, or bake lightmaps for static sets.
- **GPU and stability:** on a machine with a GPU, Three.js frame times would drop by one to two orders of magnitude, while Cycles gains less relatively. The per-object shader patches depend on Three.js r170 chunk names, so pin the version.

## Files

| Deliverable | Path |
|---|---|
| Refined video | `threejs_refined_1080p.mp4` |
| This report | `benchmark_refined_report.md` |
| Technical investigation | `technical_investigation.md` |
| Visual QA report | `visual_qa_report.md` |
| Remaining limitations | `remaining_limitations.md` |
| Original vs refined Three.js frames | `out/compare/orig_vs_refined_frame_{000,040,080,119}.jpg` |
| Blender vs refined frames | `out/compare/blender_vs_refined_frame_*.jpg`; 3-way: `out/compare/three_way_frame_*.jpg` |
| Detail crops (same timestamps and windows, 3-way) | `out/compare/detail_crops_3way_A.jpg`, `out/compare/detail_crops_3way_B.jpg` |
| Contact sheet (120 frames) | `out/compare/contact_sheet_refined.jpg` |
| Performance logs | `logs/` (`*.monitor.json` with RSS/PSS/system samples; `summary_refined.json`; `stages_*.json`; `frames_refined/three_refined_frames.jsonl` per-frame stage timings; `ablation_timing.txt`; `blender_sameday_calibration.json`; `region_luminance_final.txt`) |
| Updated rendering scripts | `src/main.js` (all refinements behind flags; `?cfg=orig` reproduces the original), `src/run_refined.py`, `src/run_refined_all.py`, `src/analyze_refined.py`, `src/index.html` |
| Original re-run (same day) | `out/threejs_original_rerun_1080p.mp4`, `frames_orig_rerun/` |
| Investigation probes | `probe/` (per-light Blender/Three renders, shadow-atlas dumps, A/B frames) |
