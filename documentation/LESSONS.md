# Lessons (defects that reached the user, cause, fix) — read when a step goes wrong

| Defect | Cause | Fix (in the pipeline now) |
|---|---|---|
| Walls, ground, mountains, long shots flicker (Empty Fort v1) | Cycles has no mipmaps; 1k textures minified 5-20x + 4-spp OIDN crawl as the camera moves; full-res army sprites boil | `texmat()` 3-level LOD, smooth `mountain_mat()`, `army_lod()`, filter 1.7, `deflicker.py`, shimmer gate |
| Gate leaves vanished when opened | hinge at the wall face + 96 deg swing put the leaf inside the wall | swing 84 deg into the passage; `qa_scene inside` |
| Black bands at the bottom of the tunnel walls | plinth boolean cut exactly as wide as the tunnel -> coplanar faces, shading points inside the other mesh | cut the plinth wider (6.7 m) than the tunnel; no coplanar walls |
| Flags floating off their poles | `transform_apply` in Blender 5 also applies location, so pole origins sit at the world origin; flag offset was relative to it; wave modifier moved the hoist edge | build the flag in world coordinates, parent with `matrix_parent_inverse`, vertex-group pin at the hoist |
| Banners hidden in one shot, back on the wall in the next | no continuity bookkeeping | `data/continuity.json` + automatic hiding after the hide shot; `qa_scene continuity` |
| "Everyone has their eyes closed" | `calm`/`closed`/`narrow` eyes drawn as arcs and lines for most of the film | open-eye variants, automatic blinks, eye log + `qa_scene eyes` |
| Character walking backwards on the stairs, waving in circles | front-facing card moved sideways while `look` pointed the other way; looping fan | climb toward the camera with `walk_toward()`, key every tread; `qa_scene walk_dir` |
| Dust looked like a wall | one huge noise-textured plane | `dust_card()` = billowing puff sprites in 3 depth rows |
| Black blocks inside dust clouds | transparent bounce limit (12-24) exceeded by overlapping alpha cards | crop puff sprites tightly, transparent bounces >= 64 |
| Music needed a credit (Incompetech CC-BY) | library choice | FreePD public-domain cues (check ID3 tags) + synthesised SFX; `data/audio_licences.json`; `qa_final licences` |
| Renders died during a pause | background processes are killed a few minutes after the reply ends | keep the turn alive while rendering; `queue.sh` skips finished shots on resume |
| Magenta army strips | image-sequence `frame_offset` + cyclic in Cycles | no offsets; 4 strip variants for variety |
| Sprite change not visible | `make_seq` caches by frame count | delete `chars/<seq>` after changing a drawing |
| Camera rolled 360 deg between keys | Euler conversion without a compatible reference | `cam_keys()` uses `to_euler('XYZ', prev)` |
| Sky arc / grey sky | camera clip_end 3000 m; mist haze mixed into the sky | clip_end 40 km; MapRange keeps mist off the sky |
| VO 3 dB quieter than delivered (v1) | `ffmpeg -ac 2` upmixes mono with a -3 dB pan law | `mix.py load_vo()` duplicates the exact samples into both channels; overs are taken out of the bed only; `qa_final vo_intact` checks mix - bed - vo == 0 |
| Rider seen from behind on a side-view horse | only a side-view horse drawing | `draw_horse_rear()` for back views |
| Rooftop extras floating / sunk | fixed z guesses | ray-cast each card onto the surface below at build time; `qa_scene grounded` |
| Changed drawing not in the render | `make_seq` cache keyed on frame count | delete `chars/<sid>_<name>` whenever a draw function changes |


## video_005 The Bridge (Stamford Bridge 1066)
- Deep crowds of strip cards render BLACK past ~8 overlapping alpha layers: set `scene.cycles.transparent_max_bounces = 64` (now in shots.py run()). Check far crowd rows in the first test clip.
- `render_frames` skips existing PNGs: to re-render a shot delete `renders/SID/` as well as `renders/SID.done`.
- Plank decks with gaps: put cards on a plank centre (`plank_y()`), else qa_scene "grounded" fails through the cracks.
- Sun glint on water: rotate the sun for that shot (`turn_sun(180)`) instead of fighting roughness.
- Giant/hero scale only reads when the camera is level with both him and the others (side view); a camera behind the crowd makes them as big as he is.
- Props lying on a narrow deck: the card always faces the camera, so keep the drawing's full width inside the deck width.
- Light through deck cracks needs a high sun (elev ~70) for the stripes to land under the bridge.
- QA ran on the wrong frames: shot .blend files were saved before `render_frames` set the frame range, so qa_scene sampled
  frames 5/125/246. Fix: `run()` sets `scene.frame_start/end = r0/r1` before saving (video_006 on).
- Characters partly cut by the frame edge went unnoticed -> new qa_scene "framing" check (opaque sprite bbox projected through
  the camera) + RULES "Framing".
- Shots built behind a crowd or a big card hid the action (S02/S12/S26): look at the preview for the ACTION, not just the set;
  move the camera to the side or above so every actor of the beat is visible.
- Characters too small in wide shots (S06/S07/S20): a beat about a person needs them >= 1/3 of the frame height.
- Mail shirts/flat boxes read as blank boards under metallic shading: give hero props a pattern + rough material.
- A golden-hour ending on a pale HDRI looks grey: pick a saturated sunset sky (or tint the sky) and check the grade.
- Background (re)queue: a waiter whose own command line matches its `pgrep` pattern waits forever -> wait on the PID.

## video_006 Grape Bricks (Prohibition)
- Image-sequence textures (calendar pages, sprite cards): Blender CLAMPS (or wraps, if cyclic) the sequence frame to
  [1, duration] FIRST and adds `frame_offset` AFTER, so any offset that depends on the scene frame lands outside the files ->
  magenta. Pick a page with `frame_offset = page - duration` (scene frames > duration); de-phase looping crowd cards with
  `card(start=r0 - k, cyclic=True)`, never with `offset`.
- A box built as a solid block swallowed the jar "inside" the cupboard: furniture you look into must be a shell (panels).
- `boxmesh_uv` front/back UVs used `% 1.0001` and collapsed to a line -> printed label blank. Map u/v straight from the
  face extents (sign by face normal).
- Store lamps behind the actors cast their shadow toward the camera: a dark blob in front of the feet reads as "floating".
  Put interior key lights on the camera side of where people stand.
- Sprites are cached by frame count, so edited draw functions were silently ignored: `seq()` now keys each sequence on the draw
  code + chars.py + looks.py (md5 in `chars/<seq>/key.txt`) and redraws when it changes.
- Hand props on two characters side by side: the props sit beside each head (ra -> screen right, la -> screen left), so to make
  two props meet (brick + magnifier) put the agents ~0.6 m apart with the one on the right slightly behind.
- Camera placed outside the store wall (y < wall) rendered a black frame / a pillar: check camera keys against room bounds.
- A ground-level queue reads far better than an aerial strip layout: individual cards along the boardwalk, camera looking
  down the line toward the shop sign.
- Hook frame 1: agents must be big (>= 1/4-1/3 of height) with the surprising object already mid-air near the lens; a low
  camera (z ~0.6 m) makes the 6 m wall tower. The loop shot ends with the same object filling the lens.
- Cast/count: one idea per shot, all key actors un-overlapped; the action prop must not hide behind another card (check the
  preview for the PROP, not just the people).
- FreePD: `tools/fetch_freepd.py` refuses tracks without public-domain tags (many Kevin MacLeod mirrors are CC-BY) — use
  the ones it accepts (Bryan Teoh's are tagged "dedicated to the Public Domain").
