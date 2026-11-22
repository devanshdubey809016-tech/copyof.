# Production lessons (append; newest last)

## From the benchmarks (2026-11)
- Validate bake units with a real-time light vs the baked result on diffuse-only surfaces (ratio 1.003 achieved).
- Bake padding must be smaller than half the island gap, or tiny islands get neighbours' light.
- Shadow-mask bakes need a white diffuse override: metals have no diffuse response (mask = 0 → black brass).
- Single-sided surfaces bake one side only: give them thickness.
- Glossy surfaces in recesses reflect the open room: use baked AO + lightmap-normalised reflection occlusion.
- three r170 picks shadow casters using the main camera's layers: enable the proxy layer on every pass.
- Original keyframes clipped through props; a contact audit on the real rig code finds these before rendering.

## Engine v1 build (2026-11-20)
- glTF flips v: write baked textures top-down for TEXCOORD_1.
- Sky light leaks into per-light masks unless the world is switched off for mask passes.
- AgX tone mapping greys flat character colours: invert it for display-referred design colours.
- Painter order for arms must use true depth, or arms in front of a character show through from behind.
- A style board catches rig and drawing defects in one minute (split legs on fast starts, blocky hats): always make one.
- Hand-held objects: grab at the side facing the character (`obj:NAME:grip:CHAR`), keep containers upright when attached.
- Dust near the lens becomes large blobs: fade particles within ~1 m of the camera.
- Contact pushes must iterate: IK may not reach the pushed target.

## video_001 (elevator door-close button, 2026-11-21)
- Blender XYZ Euler ≠ three.js 'XYZ' order: object keys must use three's 'ZYX' (found when wheelchair wheels faced the camera).
- Joined objects keep the first part's origin: set origins explicitly (pivots for swinging plugs, seat origins for chairs).
- Panel buttons: finger presses need fingertip IK, not hand-centre targets (missed by 15–18 cm otherwise).
- Actions that run to the cut must not ease out before it (t1 beyond the shot end).
- In a tiny cab + 9:16 frame, characters must be staggered in depth; use wild walls (near plane + hide) for wider views.
- Macro shots: place the character beside/behind the camera so only the arm enters frame (the body otherwise fills the lens).
- Light, polished materials + many baked lights over-expose: balance light power per area, then set per-environment exposure
  (character colours are display-referred, so exposure does not change them).
- Metallic recipes bake black albedo: bake albedo with metallic 0 and store the scalar metallic in meta.json.
- Mirrored text on a decal means you are looking at its back face (glTF materials are double-sided).
- Probe frames are kept by the resumable renderer: delete probe frames (or whole shot folders) after any bake / staging change.
- Hide lights a shot cannot see (`lights_off`): fewer light loops per pixel cut SwiftShader time noticeably on interior shots.
- Run two render chains when no bake is running: SwiftShader used ~1 core per Chrome instance here.
- QA body audits catch real clipping (handrails, low panels); fix staging (position, crouch) rather than hiding it.

### video_001 revision after user review (2026-11-21)
- **Coplanar faces flicker (z-fighting).** Corridor ceiling/walls ran into the lobby wall's doorway cut and shared its faces exactly;
  Three.js flickered those strips every frame (s11 background, s15, s16). Rule: a box that meets a wall opening ends at the wall's far
  face, never at its near face; trim/inset overlapping trims (jamb vs head, door frame vs head) by a few mm. Run
  `production_engine/quality_control/coplanar_check.py ENV_DIR` after every build_env and before baking: it lists same-facing
  coplanar overlaps between different objects (bottom faces at z=0 sitting on floors are harmless; anything visible is not).
- **Joined assets keep the first part's rotation** (wheelchair: rest rotation (90, 0, 90) from its first tube). Keys that set an
  absolute rotation tipped the chair over. Compose keyed rotation = yaw @ rest rotation, and express `obj:NAME@x,y,z` targets in the
  mesh-local frame (`wc_pt` in make_shots.py) — or apply rotation in build_env before export.
- **Posture actions must not end during a hand action.** The firefighter's crouch/bend ended 0.15 s into the press while the reach's
  auto-crouch also released: the body popped up ~25 cm in a few frames. Hold crouch/bend to the cut (t1 99) and overlap reach→press
  with eased weights; stage the character far enough back that a small crouch suffices.
- **Headwear must read from the back.** Two overlapping caps on the helmet showed a moving seam and a horn-like brim in back/3-4 back
  views. Style boards now get checked at back and 3/4-back angles too.
- Temporal QA must not dismiss flicker as camera motion without looking at adjacent full-res frames of static regions.

## video_002 (first computer bug, 2026-11-21)
- Thousands of tiny objects starve the lightmap atlas (0.8 % coverage): mark many-part detail `no_lightmap` (bake_env now warns < 0.2).
- 2D characters behind the camera projected flipped and huge: sdf2d now skips primitives at/behind the camera plane.
- Probe every shot before final bakes: most fixes were staging (camera too close, characters between lens and subject, edge-on hero
  object). Hero props must face the lens (the moth read as a speck edge-on).
- Writing close-ups: keep the hand right of / below the words being written so the text stays readable; pencil tip just ahead of the hand.
- Captions: place per shot; recheck on the assembled video (they covered a head and two hands on first pass).

## audio (2026-11-22)
- Videos 001/002 shipped without music/SFX because the pipeline only mixed the voiceover. Music + SFX are now mandatory: `tools/make_music.py`
  (cue sheet -> synthesised, royalty-free bed, -28 LUFS) and `audio/sfx_synth.py` (24 effects); `assemble.py` mixes them with the voiceover
  (limiter 0.99 only trims a VO peak that would otherwise clip; voiceover timing/gain unchanged) and reports a MANDATORY problem if missing.
- Music is composed from the timing sheet: one section per beat, sparse under key quoted lines, riser into the "something went wrong" beat.
  Verified by per-second level + spectrogram (no listening possible in the workspace); synthesised sound is simple, not studio quality.
- Past videos (001, 002): music-only MP3s delivered to the user for their own editor; no SFX, no new video.
- Fresh sessions: run `bash tools/setup_env.sh` first (workspace installs do not persist between chats).

## video_005 (eyes on the cows, 2026-11-22)
- Animals as 2D toon quadrupeds (animal2d.js): a single torso ellipsoid + tube legs reads as a cartoon cow/lion; the exact ellipsoid
  silhouette keeps the body solid from every angle (a band between two points collapses when seen end-on).
- Draw tube chains (legs, tails) as ink pass + fill pass: per-segment outlines leave lines across the joints.
- A lion's mane must go behind the skull unless the head faces away (dot(head fwd, to camera) < -0.3); depth of the mane centre alone
  put it over the face in profile.
- Outdoor sets: an emissive sky dome is the sky light of the bake; turn its shadow visibility off (`visible_shadow = False`) or it
  blocks the sun. Keep the lightmapped ground to the play area; far ground, hills, grass, wires, thorn branches, crowns `no_lightmap`.
- Tall grass at the lens turns into planks: clear grass within ~1.3-2.7 m of every planned camera spot (density × clearance) and thin a
  sight line for long-lens shots. Lions behind 1 m grass vanish: keep stalking cover at 0.45-0.95 m.
- 9:16 frames: two subjects side by side rarely fit; stack them in depth (over-the-shoulder of the predator toward the prey).
- Compute framing before probing (subject angle vs half horizontal FOV ≈ 0.28 × vertical FOV); most probe failures were subjects
  outside the frame.
- `bpy` 5.x: bmesh operators take the BMesh positionally (`bmesh.ops.create_icosphere(bm, ...)`).
- Rig: an action that hands over to another (reach -> hold, attach) must overlap it; a reach that eases out exactly at the attach time
  leaves the object attached with the hand already gone (bucket floated). Attach at the reach's full-weight frames.
- Animal `face` path keys (walk backwards) are not supported: the animal turned 180° into the lens. Keep frightened animals frozen.
- Story SFX (video_005): added brush, rustle, moo, growl, clank, zap, hoof to sfx_synth.py; synthesised laughter is not convincing, so the
  laughing beat uses claps + head-bob animation instead.
