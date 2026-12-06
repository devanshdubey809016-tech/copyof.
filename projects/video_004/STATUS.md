# video_004 — The Empty Fort (Zhuge Liang / Sima Yi, 228 AD) — status

VO: 65.267 s (1958 frames at 30 fps), never altered. 29 shots (`scripts/shots.py` SHOTS + `shots_b.py`).
Style: 2D cut-out characters in a Cycles 3D world (the locked style; this project is the reference implementation).

## v1 (delivered 2026-12-05 morning) — user review
Flicker (walls, dust, mountains, long shots); gate leaves vanished into the walls; most characters with closed eyes; flags not
attached and back on the wall after being hidden; dust like a wall; Zhuge walking backwards on the stairs; music needed a credit.

## v2 (2026-12-05) — fixes
- anti-flicker kit: texture LOD (`texmat`), smooth `mountain_mat`, army sprite LOD, filter 1.7, temporal deflicker, shimmer gate
- gate: rectangular 2.67 m leaves + posts + fixed arched tympanum; leaves open 90 deg flat against the passage walls
- tunnel: plinth cut wider than the passage (no coplanar black faces)
- flags built in world space, parented + pinned to their poles; all banners down in S12 and hidden from S13 on
- eyes open everywhere (+ automatic blinks); stair climb restaged toward camera with tread-by-tread keys (S16); retreating
  soldiers walk toward camera with foot lifts (S28)
- dust = billowing puff sprites; transparent bounces 64
- music: FreePD public-domain cues (Dragon Dance, Chill China Glitter, Beginning of Conflict, Chill China Love); SFX from
  CC0 packs + synthesised (war drums, hooves, wind, rumble, whooshes, crowd, horn, sting). No credits needed.

## v2 delivered 2026-12-06
`out/The_Empty_Fort_v2_1080p.mp4` (not in git): qa_final PASS (shimmer 1.45 %, VO exact + sync 0 ms, -15.0 LUFS).
Rendered on CPU, 720x1280 -> 1080x1920 Lanczos.

## Resume
`export VIDEO_ROOT=$PWD`; world: `python3 scripts/world.py`; shot: `python3 scripts/shots.py SID preview|test|full`;
queue: `scripts/queue.sh S01 ...`; post: `pipeline/deflicker.py`, `scripts/mix.py`, `scripts/captions.py`, `scripts/post.py out/x.mp4`.
Assets (not in git): `data/assets.json` (3d connector ids, Poly Haven), audio sources: `data/audio_licences.json`.
