# LOCKED visual + production pipeline (user decision 2026-11-30)

> "this is the visual and production pipeline I am locking in" — the user, after the video_003 Musashi vs Kojiro delivery.

Every new video uses this pipeline unchanged unless the user says otherwise. Improvements are allowed only when they keep every gate
below green and are recorded in `documentation/` (decision / lesson) in the same commit. The older pipelines (Three.js procedural
`production_engine/` videos 001/002, standalone Blender+Cycles repos 2026-11-28) are legacy.

## The pipeline (reference implementation: `projects/video_003/`)
| step | what | where |
|---|---|---|
| 0 intake | VO saved untouched + `sha256sum VO > data/vo.sha256`; word timings (faster-whisper) drive every beat | `data/` |
| 1 assets | ONLY from the connected `3d` library (prefer CC0: Poly Haven, ambientCG, Quaternius, Kenney, grab3d); licences in `ASSETS.md` | `ASSET_LIBRARY_WORKFLOW.md` |
| 2 set | height-field terrain + library assets, instanced; Cycles bakes the static ground light (sun visibility + AO) | `set/build_set.py` |
| 3 characters | library characters, `clean_rig` with a CORRECT series parent map, `mesh_audit --fix` -> garment repair (`cloth_fix`) -> `mesh_audit --fix` again (weight transfers add influences) | `characters/prep_chars.py` |
| 4 performance | Quaternius UAL clips retargeted on one timeline; movers; solved staging (supports, IK, prop contact); choreography fits; `contacts.json` | `characters/animate.py` + `production_engine/animation/contact_solver.py` |
| 5 shots | smooth Catmull-Rom cameras from the staging tracks, per-scene mood look, DOF; cuts on the frame grid; no shake | `storyboard/make_shots.py` |
| 6 audio | VO unaltered + per-mood score + ambience + SFX on the action times | `tools/make_standalone_audio.py --score --sfx` |
| 7 frames | glTF hybrid renderer: Three.js r170 in headless Chrome (CPU here), baked ground light + real-time sun shadows, analytic water, MSAA x4, 2-sub-frame motion blur, bloom, AgX, mood grade; 720x1280 | `production_engine/threejs/gltf_main.js`, `rendering/render_shot.py --page render_gltf.html` |
| 8 delivery | per-shot MP4 (crf 14) -> concat -> Lanczos 1080x1920 -> mux; no captions; total render <= 15 h | `render_all.sh` |
Engine details and flicker causes: `GLTF_HYBRID_ENGINE.md`.

## Mandatory gates (both must PASS; nothing is delivered on "the render finished")
**Pre-render** `production_engine/quality_control/qa_gate.py PROJECT [--flicker S..,S..]`
1. rig: series-chain parenting (static); posed chain gaps < 5 mm; skin/cloth edge stretch within [0.3x, 2.2x]
2. mesh: no loose debris islands, <= 4 normalised weights, no weights to missing bones, no degenerate faces
3. debris: no skin vertex > 0.38 m (armour 0.42 m) from its skeleton in any frame
4. contact (exact triangle overlap every 2nd frame): props x every body (only the holder's grip faces may touch), bodies x boat/
   supports (only feet), character pairs, prop pairs, props/bodies x terrain (sinking > 4 cm, props under the sand/seabed),
   floating characters on land; timed `events` (a strike landing) are the only other allowed contacts
5. cameras: not below terrain/water, not inside a body or the boat; subject head inside the frame (warnings feed the review); no shake
6. timeline: shots contiguous, starts on the frame grid, every teleport on a cut
7. audio: VO hash unchanged, mix length == VO, no burnt-in captions unless requested
8. flicker: 30-frame test renders of the hardest shots, motion-compensated pop < 0.15 %; stills + clips shown to the user

**Post-render** `production_engine/quality_control/qa_render.py VIDEO.mp4 --shots storyboard/shots.json --vo VO.wav`
format (1080x1920, 30 fps, frame count == VO), black frames, frozen frames, cut ghosts, per-shot flicker, VO sync (lag 0 +- 1 frame),
loudness (-16..-12 LUFS, TP <= -1 dBTP), and full-resolution first/middle/last stills of EVERY shot. Claude looks at every still at
full resolution (not tiles) before delivery and fixes what it sees; then delivers the MP4 with a short note.

## Why each gate exists (defects that reached the user before the lock)
| defect seen by the user | root cause | gate that now catches it |
|---|---|---|
| very high screen flickering (v1 of video_003 tests) | shadow crawl, grain, z-fighting, specular/foliage twinkle, jittery clips | 8 flicker, post-render flicker |
| floating red/black scraps behind Kojiro, hole in the shin guard | scabbard-tip vertices left in the skinned body; open armour shells culled | 2 mesh, 3 debris |
| Musashi's clothes tearing in the boat and single frames | (a) inner kimono through the haori; (b) **ronin skeleton parented flat**: ARP `*_twist`/`*_stretch` limb halves are constraint-driven in the source, so a hand-written parent map hung every second segment on the shoulder/hip and it pivoted in the wrong place (edge stretch up to 20x) | 1 rig (series chains, stretch), 2 mesh |
| a character "stuck" at the back of the boat | boat anchors guessed: the boatman stood inside the stern thwart, Musashi knelt 7 cm under the boards | 4 contact (bodies x hull) + solved supports |
| Musashi's oar/bokken and Kojiro's sword inside their bodies | one rigid grip per prop from one reference pose, reused through clips it was never fitted to | 4 contact (props x bodies) + contact-aware prop solver |
| QA did not catch it | there was no contact test, and the review looked at tiles/thumbnails | gates 4 + post-render full-resolution review |

## Staging rules baked into the solver (`contact_solver.py`)
- Characters on a support (boat boards, a seat) are placed by measuring their lowest skin points against the measured surface every
  3rd frame (gap 4-6 mm), never by a guessed anchor. Positions inside a vehicle are chosen by an exact overlap test.
- Hand props: per frame, the smallest rotation about the grip point that keeps the prop out of the holder's skin capsules (measured
  from the real meshes, garments and armour included), other bodies, hulls and terrain; temporal smoothing; keys are bone-relative.
- Tools held by two parties or driven by a mechanism (oars in locks) are kinematic: the fist holds the handle, the shaft passes the pivot.
- Limb IK for library rigs is applied to the SOURCE pose before the retarget (split twist/stretch segments follow; fingers carried).
