# Automated QA — REVIEW
Video: final/engine_test.mp4 · 150/150 frames · 1080x1920 · video 5.000s / audio 5.0s · {'integrated_lufs': -15.1, 'true_peak': -0.4}
Temporal: flicker 2.142 (p95 6.917), outliers 0, black 0, frozen runs 0

| shot | frames | render avg / med / min / max s | penetrations | foot slide m | contact fix |
|---|---|---|---|---|---|
| t01 | 75 | 1.696 / 1.689 / 1.526 / 2.113 | {'test_a': 0} | {'test_a': 0.0} | {'test_a': {'handFramesPushed': 14, 'maxPush': 0.1203668754956692, 'prepMs': 70.20000000018626}} |
| t02 | 75 | 2.199 / 2.179 / 2.022 / 2.451 | {'test_a': 0} | {'test_a': 0.0} | {'test_a': {'handFramesPushed': 23, 'maxPush': 0.08194478476513917, 'prepMs': 30}} |

**Problems**: none

**Warnings**: audio true peak -0.4 dBTP (> -0.5): risk of clipping after platform transcode

Renderer: ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver) (software, CPU)
