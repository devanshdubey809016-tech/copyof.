# Pipeline — script + voiceover in, MP4 out

Reference implementation: `projects/video_004` (The Empty Fort). Engine modules: `pipeline/`. QA tools: `qa/`.
All commands run from the project folder with `VIDEO_ROOT=$PWD` (set by `tools/new_project.sh`). Per-video scripts
(`world.py`, `shots.py`, `shots_b.py`, `mix.py`, `post.py`, `captions.py`, `queue.sh`) are copied from `projects/video_004/scripts`
and edited for the story; the engine modules they import live in `pipeline/`.

## Time budget (CPU sandbox, 2 cores) for a 60-65 s video
| Step | Time |
|---|---|
| Setup, VO analysis, shot plan, world + asset build | 1-2 h |
| Characters (sprites) + all 25-30 shot scripts, previews | 2-3 h |
| Test clips (hardest shots) + shimmer gate + look check | 0.5-1 h |
| Full render, 720x1280, 4 spp, ~15-22 s/frame, ~2,200 frames incl. handles | 9-12 h |
| Deflicker, music/SFX mix, captions, assembly, final QA | 0.5-1 h |
Background processes die a few minutes after a reply ends: keep the turn alive while rendering (sleep ~590 s per tool call,
check `renders/queue.log`, QA each finished shot).

## Steps
1. **Analyse the VO** (never edit it): `faster-whisper small.en` word timings -> `data/asr.json`; store `audio/vo.sha256`.
   Total frames = round(duration x 30).
2. **Shot plan** (`scripts/shots.py: SHOTS`): one setup every 2.5-6.6 s, transitions on sentence starts, 'dis' (8-frame dissolve)
   or 'cut'. Every line gets the image it names. Write `data/continuity.json` (shot order, attached objects, state changes).
3. **World** (`scripts/world.py` -> `world.blend`): new sets for the story from the `3d` connector (search_assets -> get_asset ->
   curl the bundle; CC0 first; record licences), Poly Haven textures through `texmat()` (3-level LOD; run
   `python3 ../../pipeline/lodtex.py --textures assets/tex` once), mountains with `mountain_mat()`, props, practicals, dressing in layers.
   Doors/gates: hinge so the open leaf lies inside the opening (not in the wall). Flags: parented to the pole, pinned at the hoist.
4. **Characters** (every crown, beard, hat, armor, weapon etc. is drawn in 2D here — no 3D-library search for any character part): `LOOKS` model sheet in `pipeline/chars.py`; per shot a draw function `d(c, t)` -> `seq()` writes the PNG
   sequence + meta (eyes / poses for QA). Eyes open; walking per STYLE.md. Delete `chars/<seq>` when a drawing changes.
5. **Shots** (`scripts/shots.py`, `shots_b.py`): `put()` cards, `cam_keys()` eased camera (compatible Euler), `dof()`, light
   state, `dust_card()` puffs, `army_block()` strips. `python3 scripts/shots.py SID preview` = 3 half-res stills; LOOK at them.
6. **Test gate** before the long render: `SPP=4 N=16 python3 scripts/shots.py SID test` on the 3-4 hardest shots
   (long views, walls, dust, crowds) -> `pipeline/deflicker.py` -> `qa/shimmer.py` (QA.md thresholds) + stills.
7. **Render**: `nohup scripts/queue.sh S01 S02 ...` (skips shots with a `.done`; saves `renders/SID.blend` and PNGs named by global
   frame; 4 spp, OIDN, filter 1.7, motion blur only on flights). After each shot: `qa/qa_shot.py SID`,
   `qa/qa_scene.py $VIDEO_ROOT SID`, look at `qa/sheet_SID.jpg`. Fix and re-queue failures.
8. **Post**: `scripts/deflicker_all.sh` (every shot -> `renders_df/`); `scripts/mix.py` (VO + bed + SFX, licences in
   `data/audio_licences.json`); `scripts/captions.py`; `scripts/post.py out/video.mp4` (dissolves, grade, upscale to 1080x1920
   Lanczos, captions, x264 CRF 15 master) then a CRF 18 delivery encode.
9. **Final QA**: `qa/qa_final.py $VIDEO_ROOT out/video.mp4` must PASS, then LOOK at `qa/final/stills_*.jpg` (every shot).
10. **Deliver** the MP4 with a short note (what changed / what still differs from the references). Update `STATUS.md`.
