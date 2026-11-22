# Performance report — video_004

All values measured on this machine. Renderer: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver) → **software rendering (SwiftShader, CPU)**

## Environment preparation (Blender, one-time per environment)

| environment | quality | total s | stages (s) |
|---|---|---|---|
| creek | final | 2202.2 | prepare 2.31, bake:sun__sh 377.72, bake:sun__unsh 190.51, bake:ao 346.68, export 70.63, pano:creek 864.95, visvol 5.4, bake:indirect 218.13, bake:direct 125.86 |
| deck | final | 1601.2 | prepare 2.48, bake:sun__sh 338.59, bake:sun__unsh 273.6, bake:ao 326.54, export 18.05, pano:deck 134.92, pano:street.001 12.82, visvol 13.01, pano:street_probe 157.88, bake:indirect 202.95, bake:direct 120.33 |
| office | final | 2768.8 | prepare 3.42, bake:sun__sh 359.2, bake:sun__unsh 246.81, bake:ao 426.76, export 36.13, pano:room 599.17, pano:table 646.97, visvol 4.83, bake:indirect 211.56, bake:direct 233.91 |
| river | final | 2076.0 | prepare 3.54, bake:indirect 179.92, bake:direct 84.01, bake:sun_gold__sh 119.98, bake:sun_gold__unsh 186.42, bake:ao 264.01, export 76.59, pano:river 693.94, visvol 46.11, bake:sun__sh 259.55, bake:sun__unsh 161.94 |

## Shot rendering (Three.js, 720×1280)

| shot | env | frames | avg / median / min / max s per frame | shot wall s (incl. init) |
|---|---|---|---|---|
| s01 | river | 135 | 8.509 / 8.406 / 5.593 / 13.364 | 1185.2 |
| s02 | deck | 81 | 9.701 / 11.343 / 3.477 / 16.341 | 815.3 |
| s03 | deck | 77 | 11.795 / 12.677 / 4.189 / 17.418 | 935.2 |
| s04 | office | 103 | 4.98 / 5.321 / 2.815 / 9.312 | 539.2 |
| s05 | office | 83 | 14.663 / 14.526 / 10.765 / 21.347 | 1258.2 |
| s06 | office | 84 | 7.714 / 6.913 / 5.504 / 12.478 | 671.3 |
| s07 | river | 98 | 10.282 / 10.584 / 6.496 / 15.812 | 1043.5 |
| s08 | deck | 105 | 7.137 / 7.263 / 5.175 / 9.895 | 773.5 |
| s09 | river | 69 | 5.042 / 4.952 / 2.246 / 8.065 | 367.9 |
| s10 | deck | 49 | 8.327 / 8.097 / 7.364 / 11.05 | 431.8 |
| s11 | deck | 53 | 6.796 / 6.962 / 4.164 / 11.088 | 377.1 |
| s12 | deck | 92 | 10.118 / 9.978 / 8.864 / 12.787 | 960.5 |
| s13 | creek | 135 | 10.434 / 10.41 / 7.525 / 15.673 | 1436.8 |
| s14 | deck | 78 | 5.41 / 5.476 / 3.787 / 6.859 | 437.9 |
| s15 | river | 56 | 8.344 / 7.573 / 5.207 / 13.609 | 493.2 |
| s16 | deck | 86 | 6.763 / 6.646 / 5.582 / 8.652 | 603.4 |
| s17 | deck | 68 | 12.816 / 13.407 / 9.291 / 18.989 | 898.7 |
| s18 | river | 77 | 6.177 / 6.062 / 4.545 / 8.86 | 500.5 |

**Totals**: 1529 frames · render 13729.2 s (avg 8.667 s/frame) · environment bakes 8648.2 s · assembly sequence 2.79 s · upscale+encode 88.876 s

Notes: renders and bakes partly ran concurrently on the 2 CPU cores, which inflates per-frame times of the overlapping shots.
Encode stage resources: {'stage': 'upscale_encode', 'exit': 0, 'wall_s': 88.876, 'cpu_seconds': 163.3, 'avg_cpu_util_pct': 91.9, 'peak_rss_mb': 398.7, 'peak_pss_mb': 394.2, 'peak_system_delta_mb': 339.8, 'cores': 2}
