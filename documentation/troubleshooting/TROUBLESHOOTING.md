# Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Lightmap looks scrambled / mirrored | rows not flipped for glTF v, or stale export | re-run `--stage export` |
| Bright or dark blotches at object edges | bake padding bleeding between islands | raise `margin` in the quality preset (gap ≥ 2× bake margin), re-run prepare + bakes |
| Light through walls on lightmapped surfaces | mask light missing from the state / wall without thickness / gaps in geometry | check `bake_meta.json → mask_channels`; close geometry |
| Shadowed areas lit on moving objects | object not in DYNAMIC, or visvol missing/stale | `make_dynamic`, re-run `--stage visvol` |
| No character shadows | proxy layer disabled on the main camera | keep `LAYERS.PROXY` enabled in `stage.render` |
| `INIT ERROR` in render_shot | JS exception; message printed | fix the shot/design JSON or code; check browser console lines in `init.json` |
| Whisper `metadata_errors` error | PyAV / faster-whisper version mismatch | analyze_vo passes a numpy array (already handled) |
| `OIDN library not found` | bpy wheel layout | `oidn.py` searches parent folders of `bpy.__file__` |
| Bake call times out | > 10 min in one call | run passes separately: `--stage bake:indirect`, `bake:ao`, ... (cached) |
| Render call times out | long shot | `--budget 560`, re-run until `missing: 0` |
| Character colours look grey | `displayColours` off, or exposure mismatch | `ch.canvas.exposure` follows `grade.exposure` |
| Feet split / pelvis drops while walking | path too fast | keep walking speeds ≤ 1.6 m/s (QA `overspeed`) |

## video_011 session: sandbox setup problems and fixes (2026-11-24)
| Problem | Root cause | Fix |
|---|---|---|
| `tools/setup_env.sh`: `No matching distribution found for bpy==5.3.*` (and the whole pip batch aborts, so faster-whisper / OpenEXR are not installed either) | bpy 5.3 wheels exist only for CPython 3.13; the sandbox python3 is 3.12 | `pip install uv; uv python install 3.13; uv venv --python 3.13 ~/work/venv313; uv pip install --python ~/work/venv313/bin/python "bpy==5.3.*" numpy scipy pillow opencv-python-headless OpenEXR psutil playwright`; run Blender-side scripts with that python |
| `analyze_vo.py`: `LocalEntryNotFoundError ... Name or service not known` | Whisper weights come from huggingface.co, which the sandbox network blocks (only PyPI/npm/GitHub allowed) | Offline route: `production_engine/audio/analyze_vo_offline.py PROJECT --asr-json asr.json`. ASR = sherpa-onnx streaming zipformer from GitHub releases (`k2-fsa/sherpa-onnx` tag `asr-models`, `sherpa-onnx-streaming-zipformer-en-2023-06-26.tar.bz2`), token timestamps; boundaries snapped to energy minima, sentence boundaries snapped to real quiet gaps (hand-check). Token times jitter +-0.2 s, which is why the snap pass exists |
| `python3 -m playwright install chromium` prints nothing / no browser in `~/.cache` | download host blocked; a Chromium is preinstalled elsewhere | use `/opt/pw-browsers/chromium-*/chrome-linux64/chrome` (`PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`) |
| `tools/new_project.py` would create `video_003` on a branch that only has 001/002 | numbering is per-branch (max existing + 1) | create the project folder by hand with the standard layout (done for video_011); consider an `--id` option |
| `tools/style_board.py` / `render_shot.py`: "Executable doesn't exist ... playwright install" | the pip playwright expects a different Chromium build than the one preinstalled in `/opt/pw-browsers`; `render_shot.py` only avoids the bundled browser when `/usr/bin/google-chrome` exists | `ln -sf /opt/pw-browsers/chromium-*/chrome-linux64/chrome /usr/bin/google-chrome`; run engine python with the 3.13 venv (`~/work/venv313/bin/python`). Verified: owner style board rendered in 123 s on 1 core / 3 GB (software, SwiftShader) |
| Sandbox is 1 CPU core, 3 GB RAM, no GPU | environment | budget: ~5 s per 720x1280 frame incl. page start-up for a style-board frame; plan chunked renders (`--budget 560`) |
| `mkdir -p dir/{a,b,c}` created ONE folder literally named `{a,b,c}` and later `cat > b/build_env.py` failed with "Directory nonexistent" | the tool shell is `/bin/sh`, which has no brace expansion | list folders explicitly (`mkdir -p a b c`) or run `bash -c`; check `ls` before writing files |
| Any single tool call over 300 s is killed (even if `timeout 560` is given) and its output is lost | per-command limit of the sandbox tool | run long jobs with `nohup ... > log &`, then poll with `sleep <=240; tail log`. `bake_env.py` is resumable, so a kill only costs the running pass |
| A killed + resumed bake leaves duplicate raw files with different light-name case (`raw_lamp_L__sh.npy` and `raw_lamp_l__sh.npy`) | the second run lower-cases the light name | harmless (raw files are git-ignored); `--force` for a clean bake |
