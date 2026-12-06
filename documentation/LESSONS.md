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

