# Style spec — 2D cut-out characters in a lit 3D world

Measured from the 9 reference videos (the "Style Bible" doc) and proven in `projects/video_004`. Numbers are targets.

## House numbers
| What | Target |
|---|---|
| Format | 1080x1920, 30 fps, H.264 (CRF 18, ~20 Mbps), AAC 320k |
| Length | VO length; picture ends <= 0.4 s after the last word; no intro/outro/logo/fade |
| Setups | one every 2.5-6.6 s (8-21 per minute); 0-6 hard cuts, the rest 6-10-frame dissolves while both shots move |
| Transitions | land on sentence starts (54% within 0.5 s) |
| Camera | never rests: slow drift (2-4 px/frame at 720 w) under every line, eased "flights" (peak ~40 px/f) between framings, push-in 2:1 over pull-out; no shake |
| Grade | mean luma ~100 (63-119), luma SD 45-55, saturation 100-130, story-specific warm/cool, vignette 20-40 luma points |
| Captions | 1-2 words, white Poppins ExtraBold, black outline, pop 82->108->100%, centre at 70% height, never on a face/key object (move to 0.62/0.76 per shot) |
| Loudness | VO untouched; bed 17-22 dB under the voice; references master at -14 LUFS (we stay at the VO's own level unless the user allows a limiter) |

## Characters (pipeline/chars.py, sprites.py)
- Flat Skia drawings on camera-facing cards (LOCKED_TRACK, Z locked): big white round head (~1/3 of height), ink #35252C at
  ~2.5% of head width, bean torso with the costume drawn on, line limbs with round caps, separate hat/hair layer, soft cel band.
- Identity from headwear, hair, facial hair, costume colour. Model sheet in `LOOKS` (chars.py).
- **Eyes open by default** (`dot`, `calm` = open under a soft lid, `narrow` = open half-lid, `wide`). Legacy `closed` /
  `shut_tight` are mapped to open variants. Automatic 3-frame blinks every ~3.2 s in every sequence longer than 24 frames.
  `wink` closes one eye on purpose. QA reads the per-frame eye log written into each sequence's meta.json.
- Acting at full 30 fps: expression swaps on the word (every 6-10 frames in a beat), 3-6-frame pose changes, sweat/steam overlays.
  Never frozen while the narrator talks about them.
- **Walking:** toward/away from camera -> `walk_toward()` (alternating foot lifts, small sway, bob); sideways -> `walk()` with
  `look` set to the screen direction of travel. Stairs: key the card on every tread (`S16` in video_004).
- Integration: cards cast silhouette shadows, card shader = emission 0.72*2^-exposure + 45% diffuse (scene tint), contact blob
  under the feet, cards inside DOF and depth order. No edge-on cards: cameras never orbit > ~60 deg around a card.

## World (Blender 5.x Cycles, CPU)
- New sets per story, dressed in layers (foreground / mid / background), built from the `3d` connector (CC0 first) +
  Poly Haven textures. Text lives in the world (signs, plaques, steles), never as overlays.
- Light tells the story: 2-4 lighting states per video (`LIGHT` dict in shotkit.py: day, dust, golden, sunset, inside, ambush),
  physical sky + sun, warm practicals into cool ambient, mist pass for aerial perspective (kept off the sky).
- Dust/smoke: `dust_card()` = billowing puff sprites in 3 depth rows that grow, rise and drift (never a flat noise plane).
- Crowds/armies: soldier strip sprites (rows of 32), with LOD (`army_lod`): full res < 25 m, 1/4-res animated 25-110 m, static
  1/8-res beyond.
- Story objects keep their state across shots (continuity table in `data/continuity.json`): opened gates stay open and visible,
  lowered banners stay down, flags are parented to their poles and pinned at the hoist.

## Image stability (anti-flicker kit) — mandatory
Cycles has no texture mipmapping and low-sample OIDN crawls on moving cameras. Always:
1. `texmat()` 3-level texture LOD: 1k -> 256 -> 64 px maps blended by camera distance (2.5-9 x tile, 9-36 x tile); normal
   strength fades with distance. Generate the levels with `pipeline/lodtex.py --textures assets/tex`.
2. Distant terrain/mountains: broad slope/height colour only, no fine texture or bump.
3. Army/crowd sprites: LOD as above. Character cards: Cubic magnification only (they stay close).
4. Fixed seed (no animated seed), pixel filter 1.7, 4-6 spp + OIDN (albedo+normal), transparent bounces >= 64 where dust is used.
5. Post: `pipeline/deflicker.py` motion-compensated temporal blend (sigma 14, radius 2) on every shot before assembly.
6. Gate: `qa/shimmer.py` (QA.md).

## Edit, post, captions
- Per-shot PNG renders -> deflicker -> `scripts/post.py`: 8-frame dissolves centred on the boundary, per-shot grade overrides
  (flashback sepia, cold shock, red imagination), global finish (bloom, soft shoulder, sat 1.16, contrast 1.08, vignette).
- Captions: `scripts/captions.py` aligns the user's script to faster-whisper word times -> ASS -> burnt in by ffmpeg/libass.

## Sound (credit-free only)
- One score per video that changes texture at the story beats (setup -> gamble -> tension -> payoff), crossfaded 1 s.
  Sources: FreePD public-domain dedications (check the ID3 album/comment says Public Domain / FreePD; reject "Royalty Free",
  CC-BY, unknown), or synthesised (`pipeline/synthfx.py`).
- SFX on every visible action (~every 1-2 s): CC0 packs (100-CC0-SFX, 100-CC0-wood-metal, 52 CC0 drums) + synthesised whooshes,
  taiko/war drums, hooves, wind, rumble, crowd, horn, sting. Under the voice, never masking a key word.
- Gentle ducking (bed -2.5 dB under speech, +0.5 dB in gaps). VO never processed.
