# Performance report — video_001

All values measured on this machine. Renderer: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver) → **software rendering (SwiftShader, CPU)**

## Environment preparation (Blender, one-time per environment)

| environment | quality | total s | stages (s) |
|---|---|---|---|
| lobby1990 | final | 2925.7 | prepare 2.29, bake:lobby_key__sh 251.27, bake:lobby_key__unsh 177.15, bake:cab_light__sh 253.54, bake:cab_light__unsh 175.98, bake:sun__sh 250.28, bake:sun__unsh 174.81, bake:ao 279.59, export 83.57, pano:lobby 426.96, pano:cab 426.5, visvol 6.16, bake:indirect 277.28, bake:direct 140.27 |
| panel | final | 1979.3 | prepare 3.37, bake:cab_light__sh 292.2, bake:cab_light__unsh 227.2, bake:work_light__sh 312.12, bake:work_light__unsh 224.75, bake:ao 347.46, export 57.83, pano:front 121.82, pano:cavity 184.95, visvol 0.65, bake:indirect 120.62, bake:direct 86.32 |
| tower | final | 3309.9 | prepare 4.26, visvol 14.06, pano:lobby 320.65, pano:cab 203.04, pano:corridor 242.43, bake:ao 259.17, bake:lobby_key__sh 342.79, bake:lobby_key__unsh 246.95, bake:cab_light__sh 340.43, bake:cab_light__unsh 245.46, bake:sun__sh 306.9, bake:sun__unsh 187.29, export 41.67, bake:indirect 263.5, bake:direct 291.28 |

## Shot rendering (Three.js, 720×1280)

| shot | env | frames | avg / median / min / max s per frame | shot wall s (incl. init) |
|---|---|---|---|---|
| s01 | tower | 71 | 14.722 / 15.925 / 9.897 / 20.009 | 1078.8 |
| s02a | panel | 39 | 9.206 / 9.224 / 7.877 / 10.206 | 377.3 |
| s02b | panel | 29 | 7.605 / 7.498 / 6.653 / 8.53 | 236.6 |
| s03 | tower | 85 | 13.321 / 13.643 / 8.133 / 18.192 | 1162.4 |
| s04 | lobby1990 | 108 | 5.121 / 3.588 / 2.646 / 8.942 | 568.3 |
| s05 | lobby1990 | 126 | 7.296 / 7.006 / 5.366 / 11.759 | 942.9 |
| s06 | lobby1990 | 77 | 9.991 / 10.03 / 8.421 / 11.2 | 789.7 |
| s07 | lobby1990 | 110 | 6.218 / 6.377 / 5.291 / 7.454 | 704.1 |
| s08 | panel | 76 | 4.06 / 4.007 / 3.64 / 4.774 | 322.7 |
| s09 | panel | 77 | 7.492 / 7.411 / 6.782 / 8.578 | 596.5 |
| s10 | tower | 55 | 19.516 / 19.412 / 16.788 / 21.664 | 1106.7 |
| s11 | tower | 95 | 18.063 / 13.927 / 6.389 / 30.372 | 1755.4 |
| s12 | tower | 78 | 18.175 / 18.518 / 8.755 / 25.248 | 1462.2 |
| s13 | tower | 123 | 8.154 / 7.987 / 4.576 / 12.289 | 1039.2 |
| s14a | tower | 67 | 7.639 / 7.43 / 3.868 / 12.452 | 539.0 |
| s14b | panel | 45 | 8.631 / 8.664 / 7.7 / 9.405 | 406.3 |
| s15 | tower | 91 | 11.396 / 11.618 / 7.381 / 15.154 | 1069.5 |
| s16 | tower | 64 | 15.055 / 12.227 / 7.807 / 32.21 | 1007.7 |
| s17a | tower | 37 | 6.423 / 6.607 / 4.657 / 7.684 | 252.6 |
| s17b | tower | 61 | 26.968 / 27.129 / 19.547 / 39.983 | 1693.8 |

**Totals**: 1514 frames · render 17111.7 s (avg 10.939 s/frame) · environment bakes 8214.9 s · assembly sequence 3.23 s · upscale+encode 66.601 s

Notes: renders and bakes partly ran concurrently on the 2 CPU cores, which inflates per-frame times of the overlapping shots.
Encode stage resources: {'stage': 'upscale_encode', 'exit': 0, 'wall_s': 66.601, 'cpu_seconds': 124.94, 'avg_cpu_util_pct': 93.8, 'peak_rss_mb': 353.3, 'peak_pss_mb': 348.8, 'peak_system_delta_mb': 295.7, 'cores': 2}
