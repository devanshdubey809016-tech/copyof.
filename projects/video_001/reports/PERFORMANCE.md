# Performance report — video_001

All values measured on this machine. Renderer: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver) → **software rendering (SwiftShader, CPU)**

## Environment preparation (Blender, one-time per environment)

| environment | quality | total s | stages (s) |
|---|---|---|---|
| lobby1990 | final | 2925.7 | prepare 2.29, bake:lobby_key__sh 251.27, bake:lobby_key__unsh 177.15, bake:cab_light__sh 253.54, bake:cab_light__unsh 175.98, bake:sun__sh 250.28, bake:sun__unsh 174.81, bake:ao 279.59, export 83.57, pano:lobby 426.96, pano:cab 426.5, visvol 6.16, bake:indirect 277.28, bake:direct 140.27 |
| panel | final | 1979.3 | prepare 3.37, bake:cab_light__sh 292.2, bake:cab_light__unsh 227.2, bake:work_light__sh 312.12, bake:work_light__unsh 224.75, bake:ao 347.46, export 57.83, pano:front 121.82, pano:cavity 184.95, visvol 0.65, bake:indirect 120.62, bake:direct 86.32 |
| tower | final | 2509.2 | prepare 2.68, visvol 12.28, pano:lobby 294.27, pano:cab 191.88, pano:corridor 233.96, bake:ao 227.44, bake:lobby_key__sh 208.3, bake:lobby_key__unsh 173.61, bake:cab_light__sh 208.73, bake:cab_light__unsh 171.19, bake:sun__sh 207.15, bake:sun__unsh 166.82, export 35.96, bake:indirect 266.3, bake:direct 108.67 |

## Shot rendering (Three.js, 720×1280)

| shot | env | frames | avg / median / min / max s per frame | shot wall s (incl. init) |
|---|---|---|---|---|
| s01 | tower | 71 | 9.866 / 9.958 / 7.425 / 10.946 | 721.6 |
| s02a | panel | 39 | 9.206 / 9.224 / 7.877 / 10.206 | 377.3 |
| s02b | panel | 29 | 7.605 / 7.498 / 6.653 / 8.53 | 236.6 |
| s03 | tower | 85 | 8.263 / 8.409 / 6.42 / 8.987 | 723.4 |
| s04 | lobby1990 | 108 | 5.121 / 3.588 / 2.646 / 8.942 | 568.3 |
| s05 | lobby1990 | 126 | 6.473 / 6.494 / 5.203 / 7.386 | 839.7 |
| s06 | lobby1990 | 77 | 5.297 / 5.299 / 4.878 / 5.948 | 422.1 |
| s07 | lobby1990 | 110 | 6.218 / 6.377 / 5.291 / 7.454 | 704.1 |
| s08 | panel | 76 | 4.06 / 4.007 / 3.64 / 4.774 | 322.7 |
| s09 | panel | 77 | 7.492 / 7.411 / 6.782 / 8.578 | 596.5 |
| s10 | tower | 55 | 17.239 / 17.498 / 12.935 / 18.714 | 975.3 |
| s11 | tower | 95 | 10.835 / 11.653 / 6.27 / 13.682 | 1057.0 |
| s12 | tower | 78 | 7.759 / 8.189 / 5.688 / 9.022 | 624.6 |
| s13 | tower | 123 | 3.397 / 3.585 / 1.974 / 4.113 | 434.6 |
| s14a | tower | 67 | 4.05 / 4.056 / 3.417 / 4.775 | 284.3 |
| s14b | panel | 45 | 8.631 / 8.664 / 7.7 / 9.405 | 406.3 |
| s15 | tower | 91 | 7.193 / 7.179 / 6.11 / 7.886 | 675.6 |
| s16 | tower | 64 | 10.051 / 8.026 / 5.458 / 17.761 | 670.7 |
| s17a | tower | 37 | 3.79 / 3.804 / 3.328 / 4.241 | 151.9 |
| s17b | tower | 61 | 6.436 / 6.412 / 5.86 / 7.076 | 408.2 |

**Totals**: 1514 frames · render 11200.8 s (avg 7.146 s/frame) · environment bakes 7414.2 s · assembly sequence 2.89 s · upscale+encode 63.115 s

Notes: renders and bakes partly ran concurrently on the 2 CPU cores, which inflates per-frame times of the overlapping shots.
Encode stage resources: {'stage': 'upscale_encode', 'exit': 0, 'wall_s': 63.115, 'cpu_seconds': 118.5, 'avg_cpu_util_pct': 93.9, 'peak_rss_mb': 353.1, 'peak_pss_mb': 348.7, 'peak_system_delta_mb': 299.0, 'cores': 2}
