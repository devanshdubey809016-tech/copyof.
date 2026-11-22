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

## video_003 (1904 Olympic marathon, 2026-11-21) — first outdoor video
- **Far hills can swallow the set**: an ellipsoid hill (half-length 140 m) centred 110 m away enclosed the origin; the camera saw its
  inside (black frame, characters only). `nature.far_hills` now keeps every hill centre > 1.15 × its size + 40 m away.
- Outdoor balance: sun 6 W/m² with world strength 0.6 gives readable shadows; sun 4.2 / sky 0.85 looked overcast and flat.
- A big outdoor set needs `shot.sun_shadow` (tight shadow window) and `shot.sky` (engine v1.1); far scenery `no_lightmap` keeps the
  receiver bounds (and the visibility volume) small.
- `pgrep -f PATTERN` inside `sh -c "while pgrep -f PATTERN ..."` matches its own shell → waits forever. Chain bakes with `;` or wait on
  a log marker instead.
- `reach2` does not auto-bend (only `reach` does): hands-on-knees = `reach2` to points in front of the knees + `bend` 38–40° + `crouch` 0.07.
- Hand props attached with `snap`: the label faces along the forearm; turn it to the camera with `rot` about the hand's y axis.
  Hand-overs: both characters reach a shared world midpoint, the receiver attaches with `snap` (a `follow` attach keeps the gap → floating bottle).
  `obj:NAME:grip` resolves from rest/keys, not from an attachment — useless for objects that are being carried.
- Two characters walking side by side seen from one side: stagger them (0.8 m along the path) or the near one hides the far one's action.
- Portrait frames and wide signage: a 12 m fascia banner never fits a 9:16 frame — hang a portrait-proportioned banner for the title beat.
- Text textures: measure the line width against the canvas (Gelasio 800 at 230 px overflowed a 2000 px banner).
- (user review of video_003) **Overlapping canopy lobes read as "broken trees"**: intersecting noisy icospheres leave hard creases and
  dark seams. `nature._organic` fuses them (voxel remesh + smooth, applied) into one continuous foliage mass — use it for every
  procedural canopy / tree line.
- (user review) **A carried cup flew into the air**: `orient='upright'` attaches keep the hand→object gap at attach time; when the
  reach never touched the cup the cup floated with the hand. For anything picked up, attach with `snap` (object in the hand frame).
