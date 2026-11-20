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
