# Performance report — video_002

All values measured on this machine. Renderer: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver) → **software rendering (SwiftShader, CPU)**

## Environment preparation (Blender, one-time per environment)

| environment | quality | total s | stages (s) |
|---|---|---|---|
| lab | final | 2979.2 | prepare 3.31, bake:sun__sh 250.69, bake:sun__unsh 203.53, bake:desk_lamp__sh 249.16, bake:desk_lamp__unsh 202.5, bake:room_key__sh 236.3, bake:room_key__unsh 194.34, bake:ao 287.15, export 38.62, pano:room 271.37, pano:panels 269.7, pano:desk 277.47, visvol 25.36, bake:indirect 321.82, bake:direct 147.86 |
| museum | final | 2831.8 | prepare 2.47, bake:hero_spot__sh 192.34, bake:hero_spot__unsh 110.04, bake:visitor_key__sh 197.53, bake:visitor_key__unsh 108.72, bake:ao 223.22, export 101.31, pano:gallery 455.81, pano:vitrine 1080.52, visvol 7.71, bake:indirect 214.73, bake:direct 137.39 |
| relay | final | 1033.4 | prepare 1.74, bake:inspection_lamp__sh 183.75, bake:inspection_lamp__unsh 125.2, bake:ao 204.32, export 41.95, pano:panel 242.79, visvol 0.16, bake:indirect 139.31, bake:direct 94.18 |

## Shot rendering (Three.js, 720×1280)

| shot | env | frames | avg / median / min / max s per frame | shot wall s (incl. init) |
|---|---|---|---|---|
| s01 | lab | 72 | 18.245 / 18.119 / 14.784 / 21.571 | 1347.8 |
| s02 | relay | 102 | 5.747 / 5.735 / 3.805 / 8.411 | 605.3 |
| s03 | lab | 165 | 6.74 / 5.704 / 3.141 / 12.443 | 1144.7 |
| s04 | lab | 60 | 7.301 / 7.195 / 5.795 / 9.212 | 458.1 |
| s05 | lab | 57 | 10.131 / 10.621 / 5.872 / 15.027 | 608.2 |
| s06 | relay | 82 | 7.065 / 6.971 / 4.749 / 9.324 | 599.5 |
| s07 | relay | 68 | 6.385 / 6.132 / 4.143 / 9.189 | 454.4 |
| s08 | lab | 87 | 11.377 / 10.428 / 7.854 / 16.901 | 1024.5 |
| s09 | lab | 69 | 13.883 / 13.865 / 10.769 / 16.363 | 995.5 |
| s10 | lab | 67 | 15.069 / 15.2 / 8.737 / 18.752 | 1046.6 |
| s11 | lab | 83 | 12.565 / 13.316 / 4.498 / 17.656 | 1084.1 |
| s12a | lab | 61 | 8.999 / 9.359 / 5.93 / 11.503 | 570.8 |
| s12b | lab | 124 | 12.068 / 10.705 / 4.27 / 19.105 | 1534.3 |
| s13 | lab | 81 | 13.212 / 13.251 / 8.538 / 16.306 | 1112.6 |
| s14 | museum | 112 | 10.742 / 9.869 / 5.983 / 16.686 | 1231.2 |

**Totals**: 1290 frames · render 13817.6 s (avg 10.356 s/frame) · environment bakes 6844.4 s · assembly sequence 2.89 s · upscale+encode 64.461 s

Notes: renders and bakes partly ran concurrently on the 2 CPU cores, which inflates per-frame times of the overlapping shots.
Encode stage resources: {'stage': 'upscale_encode', 'exit': 0, 'wall_s': 64.461, 'cpu_seconds': 120.51, 'avg_cpu_util_pct': 93.5, 'peak_rss_mb': 394.1, 'peak_pss_mb': 389.6, 'peak_system_delta_mb': 317.8, 'cores': 2}
