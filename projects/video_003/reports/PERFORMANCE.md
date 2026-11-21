# Performance report — video_003

All values measured on this machine. Renderer: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver) → **software rendering (SwiftShader, CPU)**

## Environment preparation (Blender, one-time per environment)

| environment | quality | total s | stages (s) |
|---|---|---|---|
| farm | final | 1364.5 | prepare 1.24, bake:sun__sh 257.49, bake:sun__unsh 137.6, bake:ao 271.49, export 39.77, pano:farm 127.72, visvol 226.54, bake:indirect 193.17, bake:direct 109.43 |
| road | final | 911.1 | prepare 0.6, bake:sun__sh 160.16, bake:sun__unsh 54.33, bake:ao 191.98, export 63.25, pano:road.001 4.63, visvol 102.55, pano:roadprobe 152.16, bake:indirect 144.03, bake:direct 37.45 |
| stadium | final | 1017.6 | prepare 1.53, bake:sun__sh 135.71, bake:sun__unsh 94.85, bake:ao 144.39, export 16.86, pano:field 44.09, visvol 315.55, bake:indirect 211.93, bake:direct 52.69 |

## Shot rendering (Three.js, 720×1280)

| shot | env | frames | avg / median / min / max s per frame | shot wall s (incl. init) |
|---|---|---|---|---|
| s01 | road | 126 | 9.425 / 9.34 / 5.44 / 14.758 | 1221.6 |
| s02 | stadium | 90 | 9.652 / 9.669 / 6.688 / 11.359 | 893.7 |
| s03 | stadium | 97 | 8.654 / 7.873 / 5.155 / 15.421 | 862.8 |
| s04 | road | 105 | 10.363 / 10.288 / 8.217 / 13.736 | 1128.5 |
| s05 | farm | 92 | 10.719 / 10.704 / 7.981 / 13.584 | 1022.0 |
| s06 | road | 90 | 8.037 / 8.51 / 5.258 / 11.386 | 745.4 |
| s07 | farm | 105 | 12.218 / 9.399 / 5.633 / 27.663 | 1315.0 |
| s08 | road | 94 | 4.252 / 4.312 / 2.042 / 5.708 | 415.9 |
| s09 | road | 86 | 10.19 / 10.558 / 5.46 / 19.235 | 902.4 |
| s10 | road | 52 | 11.153 / 11.285 / 8.813 / 14.621 | 606.0 |
| s11 | road | 56 | 11.088 / 11.626 / 6.154 / 15.874 | 641.5 |
| s12 | road | 48 | 11.546 / 11.756 / 8.787 / 13.934 | 580.1 |
| s13 | stadium | 40 | 6.607 / 6.701 / 5.328 / 7.483 | 281.8 |
| s14 | stadium | 63 | 8.107 / 8.166 / 4.949 / 9.451 | 541.7 |
| s15 | stadium | 101 | 14.007 / 13.608 / 9.796 / 20.535 | 1455.5 |
| s16 | road | 36 | 9.135 / 8.368 / 7.287 / 15.374 | 353.2 |
| s17 | road | 145 | 8.538 / 7.798 / 5.648 / 15.92 | 1273.6 |

**Totals**: 1426 frames · render 14240.7 s (avg 9.652 s/frame) · environment bakes 3293.2 s · assembly sequence 1.31 s · upscale+encode 50.807 s

Notes: renders and bakes partly ran concurrently on the 2 CPU cores, which inflates per-frame times of the overlapping shots.
Encode stage resources: {'stage': 'upscale_encode', 'exit': 0, 'wall_s': 50.807, 'cpu_seconds': 96.18, 'avg_cpu_util_pct': 94.7, 'peak_rss_mb': 387.9, 'peak_pss_mb': 383.3, 'peak_system_delta_mb': 338.5, 'cores': 2}
