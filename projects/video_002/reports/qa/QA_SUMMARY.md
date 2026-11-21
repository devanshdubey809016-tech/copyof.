# Automated QA — REVIEW
Video: final/video_002_first_computer_bug.mp4 · 1290/1290 frames · 1080x1920 · video 43.000s / audio 43.0s · {'integrated_lufs': -16.1, 'true_peak': 0.1}
Temporal: flicker 3.926 (p95 10.114), outliers 3, black 1, frozen runs 0

| shot | frames | render avg / med / min / max s | penetrations | foot slide m | contact fix |
|---|---|---|---|---|---|
| s01 | 72 | 18.245 / 18.119 / 14.784 / 21.571 | {'frank': 0} | {'frank': 0.0} | {'frank': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 61.5}} |
| s02 | 102 | 5.745 / 5.735 / 3.805 / 8.411 | {} | {} | {} |
| s03 | 165 | 6.74 / 5.704 / 3.141 / 12.443 | {'ruth': 0, 'walter': 0, 'frank': 0} | {'ruth': 0.0, 'walter': 0.0, 'frank': 0.0} | {'ruth': {'handFramesPushed': 143, 'maxPush': 0.1682908027821753, 'prepMs': 121.6000000005588}, 'walter': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 64.5}, 'frank': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 40.799999999813735}} |
| s04 | 60 | 7.301 / 7.195 / 5.795 / 9.212 | {'ruth': 0} | {'ruth': 0.0} | {'ruth': {'handFramesPushed': 29, 'maxPush': 0.16522494663941178, 'prepMs': 65.5}} |
| s05 | 57 | 10.131 / 10.621 / 5.872 / 15.027 | {'frank': 0, 'walter': 0} | {'frank': 0.0, 'walter': 0.0} | {'frank': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 22.699999999254942}, 'walter': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 41.600000001490116}} |
| s06 | 82 | 7.065 / 6.971 / 4.749 / 9.324 | {} | {} | {} |
| s07 | 68 | 6.385 / 6.132 / 4.143 / 9.189 | {} | {} | {} |
| s08 | 87 | 11.377 / 10.428 / 7.854 / 16.901 | {} | {} | {} |
| s09 | 69 | 13.883 / 13.865 / 10.769 / 16.363 | {'ruth': 220, 'frank': 0, 'walter': 0} | {'ruth': 0, 'frank': 0.0, 'walter': 0.0} | {'ruth': {'handFramesPushed': 33, 'maxPush': 0.19567045638563477, 'prepMs': 60.20000000111759}, 'frank': {'handFramesPushed': 69, 'maxPush': 0.03530697702571446, 'prepMs': 25.40000000037253}, 'walter': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 6.799999998882413}} |
| s10 | 67 | 15.069 / 15.2 / 8.737 / 18.752 | {'ruth': 201} | {'ruth': 0} | {'ruth': {'handFramesPushed': 59, 'maxPush': 0.014459107003952937, 'prepMs': 35.40000000037253}} |
| s11 | 83 | 12.565 / 13.316 / 4.498 / 17.656 | {'ruth': 249, 'walter': 249, 'frank': 0} | {'ruth': 0, 'walter': 0.0, 'frank': 0.0} | {'ruth': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 30}, 'walter': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 49.19999999925494}, 'frank': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 14.099999999627471}} |
| s12a | 61 | 8.701 / 9.27 / 5.745 / 11.503 | {'walter': 0} | {'walter': 0.0} | {'walter': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 41.19999999925494}} |
| s12b | 124 | 12.068 / 10.705 / 4.27 / 19.105 | {} | {} | {} |
| s13 | 81 | 13.212 / 13.251 / 8.538 / 16.306 | {'ruth': 243, 'frank': 0, 'walter': 0, 'press': 0} | {'ruth': 0, 'frank': 0.0, 'walter': 0.0, 'press': 0.0} | {'ruth': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 27.799999998882413}, 'frank': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 23.699999999254942}, 'walter': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 29.799999998882413}, 'press': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 20.40000000037253}} |
| s14 | 112 | 10.771 / 9.886 / 5.983 / 16.686 | {'visitor': 0} | {'visitor': 0.0} | {'visitor': {'handFramesPushed': 0, 'maxPush': 0, 'prepMs': 58.69999999925494}} |

**Problems**: none

**Warnings**: audio true peak 0.1 dBTP (> -0.5): risk of clipping after platform transcode; 3 temporal outlier frames (inspect): [202, 203, 1164]; black frames: [1178]; s09/ruth: 220 frames with body/collider penetration, e.g. [{'frame': 0, 'part': 'thighL', 'collider': 'chair_seat', 'depth': 0.015}, {'frame': 0, 'part': 'thighR', 'collider': 'chair_seat', 'depth': 0.015}, {'frame': 0, 'part': 'torso', 'collider': 'chair_seat', 'depth': 0.062}]; s10/ruth: 201 frames with body/collider penetration, e.g. [{'frame': 0, 'part': 'thighL', 'collider': 'chair_seat', 'depth': 0.015}, {'frame': 0, 'part': 'thighR', 'collider': 'chair_seat', 'depth': 0.015}, {'frame': 0, 'part': 'torso', 'collider': 'chair_seat', 'depth': 0.062}]; s11/ruth: 249 frames with body/collider penetration, e.g. [{'frame': 0, 'part': 'thighL', 'collider': 'chair_seat', 'depth': 0.015}, {'frame': 0, 'part': 'thighR', 'collider': 'chair_seat', 'depth': 0.015}, {'frame': 0, 'part': 'torso', 'collider': 'chair_seat', 'depth': 0.062}]; s11/walter: 249 frames with body/collider penetration, e.g. [{'frame': 0, 'part': 'shinL', 'collider': 'desk_pedestal_1', 'depth': 0.13}, {'frame': 0, 'part': 'thighL', 'collider': 'desk_top', 'depth': 0.029}, {'frame': 0, 'part': 'torso', 'collider': 'desk_top', 'depth': 0.018}]; s13/ruth: 243 frames with body/collider penetration, e.g. [{'frame': 0, 'part': 'thighL', 'collider': 'chair_seat', 'depth': 0.015}, {'frame': 0, 'part': 'thighR', 'collider': 'chair_seat', 'depth': 0.015}, {'frame': 0, 'part': 'torso', 'collider': 'chair_seat', 'depth': 0.062}]

Renderer: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver) (software, CPU)
