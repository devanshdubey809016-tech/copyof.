# glTF hybrid engine (v2, 2026-11-29) — library assets, Blender authoring, Three.js frames

Used from video_003 (Musashi vs Kojiro re-make). Render here on CPU (Chrome + llvmpipe, no GPU) at 720x1280, Lanczos upscale to 1080x1920.

## Pipeline
1. **Set** (`projects/<v>/set/build_set.py`): height-field terrain + library assets (Poly Haven / BlenderKit / grab3d, see ASSETS.md),
   linked duplicates under one empty per source -> `EXT_mesh_gpu_instancing`. Cycles bakes the static lighting of the ground
   (R = sun visibility, G = AO, 4096^2, ~15 min CPU) into `terrain_mask.png`; raw bakes are saved as .npy first (a crash in the
   post-processing once lost a 12-min bake). Heightmap PNG (written with PIL, never `save_render`: that applies the view transform).
2. **Characters** (`characters/prep_chars.py`): `rig_tools.clean_rig` (deform-only skeleton, same names/rest), props split off and
   bone-parented with an explicit basis (`inv(bone_tail_world) @ world`, the pose is not evaluated yet at prep time).
3. **Performance** (`characters/animate.py`): Quaternius UAL clips retargeted on ONE global timeline (frame = seconds*30), movers
   (empties) carry position/heading, hand props are oriented from a reference pose (`regrip`), choreography is fitted numerically
   (blade path vs brow, oar path vs helmet: search over offset + heading), visibility via scale keys. Tracks -> `tracks.json`
   for camera staging. Export `actors.glb` (one action per object).
4. **Shots** (`storyboard/make_shots.py` -> `shots.json`): smooth Catmull-Rom cameras (zero velocity at ends), per-shot mood look,
   DOF, shadow frustum, hide lists. No shake.
5. **Frames** (`production_engine/threejs/render_gltf.html` + `gltf_main.js`, driven by `rendering/render_shot.py --page render_gltf.html`):
   HDRI sky (sun clamped out of the IBL copy, sun = directional light with the HDRI's measured irradiance and direction),
   real-time sun shadows for everything that moves (baked visibility for the ground), analytic water (heightmap depth, shoreline
   foam, wave normals), aerial haze, MSAA x4, DOF, bloom (threshold 2.6 linear), display-referred mood grade.
6. `render_all.sh`: per-shot PNG -> MP4 (crf 14) -> concat -> Lanczos 1080x1920 -> mux audio (VO unaltered + score + SFX).

## Flicker gate (user rule 2026-11-29: "very high unacceptable screen flickering")
Before any long render: render 20-40 frames of the hardest shots and run `tools/flicker_check.py` (motion-compensated: neighbours are
warped with optical flow, a pixel 'pops' when brighter/darker than BOTH). Target pop < 0.15 % on static/slow shots, < 0.5 % in
fast action. Causes found and fixed in this engine:
| cause | fix |
|---|---|
| shadow frustum re-centred on the camera target every frame (shadow crawl) | one fixed, texel-snapped shadow centre per shot |
| per-frame film grain | grain off (`plan.grain`, default 0) |
| coplanar cloth (indigo band on the white maku) z-fighting | band offset 12 mm on both faces, following the host folds |
| specular twinkle on lacquered armour / fine normal maps | roughness floor 0.38 (actors), 0.45/0.6 (set, foliage), normalScale x0.5-0.6 |
| sparkling alpha-tested foliage | alpha-to-coverage with the MSAA target |
| jerky library clips (sparse linear keys) read as shaking hands | Gaussian de-jitter of baked tracks (sigma 1.6 frames), movers sigma 2, never across teleports |
| temporal aliasing of fine detail in motion | 2 sub-frames per frame over a 180-degree shutter (`plan.motion_blur = 2`) |
Measured (pop %): sea shot 0.00, dialogue 0.07, pacing wide 0.47 -> 0.22, aerial over pines 0.59 -> 0.11, sword fight 0.98 -> 0.50.
The previous Musashi video measured 0.38 % average with 4.18 % worst frames.

## Lessons
- A bone-parented prop must be computed from `bone.matrix_local` (rest) when the pose is not evaluated; `matrix_world =` after
  parenting silently used an identity pose (props 1 m off).
- `bmesh.ops.delete(context='FACES')` removes loose verts and shifts indices: a second mask built on the old indices selected
  random shards. Use `FACES_ONLY` when several masks share one index space.
- Hidden objects (`hide_viewport`) are not evaluated by the depsgraph: un-hide anything whose `matrix_world` you read per frame.
- Chrome + llvmpipe peaks ~1.6 GB: never run other heavy jobs during a render (OOM kills the page). Use a 2k HDRI.
- llvmpipe speed: ~5-8 s/frame single-sample, ~10-15 s/frame with 2 motion-blur sub-frames (720x1280, 2 cores).

## Character integrity gate (user report 2026-11-29: scraps floating behind the red samurai, hole in the shin guard)
Run before every export: `production_engine/quality_control/mesh_audit.py CHAR.blend [--fix OUT]` and `.../debris_check.py actors.blend 15`
(both are part of `qa_gate.py`, see PIPELINE_LOCK.md).
- Root cause of the scraps: the sheathed sword was cut out of the samurai mesh with a capsule that stopped short of the scabbard tip;
  148 tip vertices stayed in the skinned body at the hip, so after the throw a dark scrap hung behind him. Fix: capsule +7 cm at the
  tip and whole islands grown in when >60 % inside. (Earlier: a second mask on shifted indices selected random shards; FACES_ONLY.)
- mesh_audit --fix: deletes islands < 4 mm and face-less vertices (8 524 verts on Kojiro), dissolves degenerate faces, limits every
  vertex to 4 bone influences and normalises (the ronin had up to 18 unnormalised influences, which glTF truncates differently),
  re-orients normals on closed shells, and marks materials double-sided (the samurai is 963 open armour shells; back-face culling
  in three.js produced the 'hole' in the right shin guard).
- debris_check: evaluates every skinned mesh every 15 frames over the whole performance and flags vertices farther than 0.38 m
  (armour 0.42 m) from every bone segment. Result after the fixes: 0 debris vertices for all 7 characters.

## Lessons from the first full render (video_003, 2026-11-29/30)
- Layered library clothing pokes through itself. `characters/cloth_fix.py`: remove inner-layer faces covered by an outer layer
  (all corners covered, eroded 2 rings), tuck the margin 1.2 cm under, transfer the inner garment's weights to the outer one,
  keep thick-shell garments single-sided. Never delete 'self-covered' faces of pleated garments (opens slits).
- Motion-blur sub-frames must be clamped to the shot, and every cut where something teleports must start exactly on the frame grid
  (`make_shots.py` snaps S09/S13/S24); otherwise frame 0 interpolates across the jump and shows a ghost.
- Never run Blender jobs next to the renderer on this 7 GB box: Chrome was OOM-killed and once came back with a lost GL context,
  writing black frames. `render_shot.py` now aborts on a black frame (except first/last fade frames) so the resume loop retries.
- Library clips with root at rest need explicit staging fits (blade vs brow, oar vs helmet) and a solved hand placement for
  actions the library lacks (the sword draw: Nelder-Mead on arm offsets + a world-animated blade sliding out of the scabbard).

## Staging and contact (2026-11-30, after "a character stuck at the back of the boat, weapons inside bodies")
Root causes and the permanent fixes (all in code, gated by `qa_gate.py`):
- **Rig parent map** (`characters/maps.py`): the BlenderKit ronin is an Auto-Rig Pro export whose `*_twist` / `*_stretch` limb halves are
  positioned by constraints in the source file. They form SERIES chains (each head on the previous tail) and must be parented in series.
  The hand-written map hung `arm_stretch`, `forearm_twist`, `hand`, `thigh_stretch`, `leg_twist`, `foot` on the wrong parents, so every
  second limb segment pivoted at its rest position: 0.2-0.38 m gaps, skin/cloth edges stretched up to 20x ("clothes tearing").
  Gate: `rig_gates.py` (series chains static, posed chain gaps, edge stretch).
- **Measured supports**: boat interior is ray-cast once (floor boards, thwart tops/extents, oarlocks). Seated characters: hip joints over
  the thwart centre, skin under the hips 2 cm above the wood; feet placed on the boards by leg IK; standing characters: lowest skin +
  footwear 12 mm above the surface, per frame.
- **Source-space IK** (`rig_tools.EditedTimeline`, `two_bone`, `src_for_target`): edits the retarget SOURCE pose so split limb segments
  follow; fingers are carried by the same delta (grip fingers copied from Sword_Idle, mirrored for the left hand). Additive local
  "extras" on mapped bones do not accumulate and do not carry split segments: never use them for posture changes larger than a few degrees.
- **Designed contacts**: rowing (fists on oar handles on a stroke path, oars driven through their locks, blade squared/feathered),
  carving (oar resting on the knees, left fist on the shaft, knife stroking along it), a weapon across the lap. Nothing is left to a
  rigid grip borrowed from an unrelated clip.
- **Contact-aware prop solver** (`production_engine/animation/contact_solver.py`) for free-held weapons: per frame the smallest rotation
  about the grip that keeps the prop out of the holder's core capsules (skin, pct 55) and posed garment surface (KD-tree, 12 mm pad),
  other bodies, hulls (distance field) and terrain; temporal smoothing; bone-relative keys so later mover fits carry it.
- **Staging limits learned**: Sitting_Idle_Loop slouches ~35 deg (chair back) -> composite clips (sitting pelvis/legs + another upper body)
  and an explicit torso pitch from the target rest pose. A one-knee kneel needs ~1 m of floor: does not fit a 3.7 m rowboat's bays.
