# Performance report — video_003

All values measured on this machine. Renderer: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver) → **software rendering (SwiftShader, CPU)**

## Environment preparation (Blender, one-time per environment)

| environment | quality | total s | stages (s) |
|---|---|---|---|
| farm | final | 2470.5 | prepare 1.66, bake:sun__sh 474.4, bake:sun__unsh 268.08, bake:ao 466.71, export 69.8, pano:farm 182.09, visvol 381.17, bake:indirect 427.4, bake:direct 199.15 |
| road | final | 314.1 | prepare 1.1, bake:sun__sh 46.62, bake:sun__unsh 19.28, bake:ao 53.22, export 21.4, pano:road.001 4.63, visvol 53.16, pano:roadprobe 38.85, bake:indirect 58.84, bake:direct 17.04 |
| stadium | final | 2204.1 | prepare 5.7, bake:sun__sh 397.74, bake:sun__unsh 228.39, bake:ao 280.5, export 77.18, pano:field 136.96, visvol 474.63, bake:indirect 418.19, bake:direct 184.76 |

## Shot rendering (Three.js, 720×1280)

| shot | env | frames | avg / median / min / max s per frame | shot wall s (incl. init) |
|---|---|---|---|---|
| s01 | road | 126 | 7.593 / 7.215 / 4.746 / 12.832 | 986.6 |
| s02 | stadium | 90 | 9.041 / 8.773 / 7.602 / 16.526 | 840.9 |
| s03 | stadium | 97 | 6.534 / 6.715 / 4.163 / 8.77 | 656.9 |
| s04 | road | 105 | 7.905 / 7.796 / 6.532 / 10.606 | 860.6 |
| s05 | farm | 92 | 8.3 / 8.116 / 5.864 / 11.487 | 794.0 |
| s06 | road | 90 | 6.949 / 6.852 / 5.122 / 9.305 | 648.7 |
| s07 | farm | 105 | 8.741 / 6.676 / 3.216 / 20.348 | 944.4 |
| s08 | road | 94 | 5.299 / 5.289 / 3.86 / 6.834 | 517.1 |
| s09 | road | 86 | 7.394 / 7.46 / 3.981 / 12.69 | 657.7 |
| s10 | road | 52 | 8.686 / 8.579 / 6.976 / 10.863 | 472.9 |
| s11 | road | 56 | 8.729 / 8.838 / 5.169 / 13.225 | 507.7 |
| s12 | road | 48 | 9.077 / 8.92 / 6.496 / 12.363 | 456.0 |
| s13 | stadium | 40 | 4.418 / 3.889 / 3.366 / 7.178 | 194.3 |
| s14 | stadium | 63 | 6.972 / 6.928 / 5.946 / 8.542 | 458.8 |
| s15 | stadium | 101 | 7.55 / 7.462 / 6.489 / 8.899 | 786.9 |
| s16 | road | 36 | 8.596 / 8.576 / 6.815 / 10.167 | 328.2 |
| s17 | road | 145 | 7.055 / 6.559 / 4.268 / 12.091 | 1055.8 |

**Totals**: 1426 frames · render 11167.5 s (avg 7.547 s/frame) · environment bakes 4988.7 s · assembly sequence 1.28 s · upscale+encode 51.744 s

Notes: renders and bakes partly ran concurrently on the 2 CPU cores, which inflates per-frame times of the overlapping shots.
Encode stage resources: {'stage': 'upscale_encode', 'exit': 0, 'wall_s': 51.744, 'cpu_seconds': 97.57, 'avg_cpu_util_pct': 94.3, 'peak_rss_mb': 388.6, 'peak_pss_mb': 384.2, 'peak_system_delta_mb': 341.7, 'cores': 2}
