# Character system (2D illustrated toon / stickman in 3D scenes)

Files: `production_engine/animation/rig.js` (skeleton, locomotion, actions, IK, contacts, audit), `characters/character2d.js`
(drawing from a design), `characters/sdf2d.js` (GPU primitives), `characters/props2d.js` (hand props), `characters/colour.js`
(display-accurate colours).

## Look
Flat fills, constant ink outline (3.2 px at 720p, 4.8 px after upscale), two-tone cel shading keyed to the shot's key light,
thin stick limbs, big round head, garment silhouettes, readable face from projected 3D anchors (turns naturally to profile /
back). Design colours are **display sRGB** and appear exactly as authored after tone mapping (AgX inverse); out-of-key-light
areas are tinted by `shadowTint` from the baked visibility volume, so characters sit in the lighting without losing identity.
Shadows: an invisible 3D proxy (capsules, garment cylinder, head, hat) casts real-time shadows; 6 contact spheres darken
indirect light under feet / body. Depth: each primitive is placed at its true depth (furniture occludes correctly).

## Design JSON — `projects/<video>/characters/<id>.json`
```jsonc
{ "id": "anna", "height": 1.65, "build": { "shoulders": 0.95, "head": 1.0, "hips": 1.0 },
  "palette": { "skin": [r,g,b], "skinShade": [], "ink": [0,0,0], "limb": [], "shoe": [] },
  "hair": { "style": "short|long|bun|ponytail|curly|buzz|bald", "color": [] },
  "headwear": { "type": "none|fedora|cap|hardhat|helmet|beanie|turban", "color": [], "shade": [], "band": [] },
  "facial_hair": "none|mustache|beard",
  "garment": { "type": "coat|jacket|shirt|sweater|tunic|robe|dress|uniform|overalls|labcoat|vest", "color": [], "shade": [],
               "hem": 0.8, "top": 0.16, "bot": 0.19, "belt": true, "beltColor": [], "buttons": 3, "lapels": true, "opening": true,
               "collar": "none|round|shirt|high", "pockets": true, "emblem": [], "epaulettes": true, "bib": true },
  "sleeves": "long|short|none", "pants": [], "boots": false, "gloves": null,
  "accessories": [ { "type": "scarf|tie|badge|strap|apron|glasses", "color": [] } ],
  "shadowTint": [0.8, 0.82, 0.9], "outlinePx": 3.2, "detailPx": 2.2, "nose": false, "maxPrims": 180 }
```
Garment extras: `stripes: [chest-local heights]`, `stripeColor` (reflective bands). Helmet: `brim`, `badge`. Long hair is depth-sorted
(behind the body from the front, over the back from behind) and thin in profile. Hands in front of the face draw over the head.
Props: magnifier, rod, paper, book, cup, phone, tool, box, crutch (tip on the ground), key.
Garment presets give silhouette defaults (hem height above the ground for a 1.72 m figure, half widths); any field can be
overridden. Costume must fit the story's period, place and job — research it, then express it through silhouette, colour
and 1–3 telling details (keep the stick-figure clarity).

## Animation
- **Walking** from `path` keys: phase-driven footsteps, stance feet pinned (no sliding), closing steps on stop, shuffle steps
  for turns, pelvis bob from leg reach, arm swing from the opposite foot, counter-twist, lean with speed.
- **Idle**: breathing, weight shift, head drift, automatic blinks.
- **Actions** (`t0`, `t1`, `ease`/`ease_in`/`ease_out`, weights blend):
  `look {target}` · `point {hand, target}` · `present {hand, target}` · `reach {hand, target, pose}` · `reach2 {L, R}` ·
  `hold {hand, at:[x,y,z] chest-local metres}` · `hand {hand, pose: relaxed|open|fist|point|grip}` ·
  `gesture {kind, hand: L|R|both}` kinds: explain, present, shrug, wave, think, hips, cross, clap, fist_pump, hand_up, chin, arms_out ·
  `bend {angle}` · `lean {angle}` · `crouch {amount}` · `nod` · `shake` · `tilt {angle}` · `sit {seat, feet}` (seat/feet may be moving
  object points → wheelchairs, carts) · `press {hand, target, times:[s], width, retract}` (fingertip IK: the fingertip lands exactly
  on the button at each time). More gestures: shush, wave_big, write.
  Low reach targets automatically add bend + crouch.
- **Expressions** (`expr` keys, 0.25 s blends): neutral, smile, happy, surprised, worried, sad, angry, focused, thinking,
  determined, afraid, laugh, relieved, awkward, impatient. `talk` intervals animate the mouth.
- **Contacts**: hands and held 2D props are pushed out of static colliders (from Blender `collide` objects) with a ±6-frame
  envelope; `PROD.audit` (and QA) reports body/collider penetrations and stance-foot sliding per frame.

## Extending
New hand props: `registerProp(name, {draw, points})` in a project module or add to `props2d.js` if generic. New garment /
headwear / gesture: add to the tables in `character2d.js` / `rig.js`, verify on a style board, record in LESSONS.md.
Large or story-defining held objects are 3D DYNAMIC objects attached to the hand (shot `objects[].attach`).

## Quadrupeds (video_005) — `characters/animal2d.js`
Same look (flat fills, cel shading, constant ink, true-depth primitives, shadow proxy, contact spheres); selected when a design has
`"kind": "quadruped"` (shot.js dispatches). Species presets in `SPECIES` (`cow`, `lion`); any field can be overridden per design.
```jsonc
{ "id": "cow_hero", "kind": "quadruped", "species": "cow|lion", "scale": 1.0,
  "palette": { "body": [], "shade": [], "muzzle": [], "muzzleShade": [], "hoof": [], "horn": [], "hornTip": [], "tuft": [], "nose": [], "mane": [], "maneShade": [], "paw": [], "earIn": [] },
  "mane": { "d": 0.17, "h": 0.29, "w": 0.30, "off": -0.08, "dy": -0.03, "scallop": 0.075 },          // lion: scalloped mane ellipsoid
  "rump_eyes": { "y": 0.30, "z": 0.43, "r": 0.115, "color": [], "painted": false },                  // painted eyes on the rear (video_005)
  "body": {...}, "legs": {...}, "neck": {...}, "head": {...}, "horns": {...}, "ears": {...}, "tail": {...}, "stride": 1.0, "duty": 0.64 }
```
- Torso, head, muzzle, mane = **ellipsoid silhouettes** (exact orthographic silhouette of the 3D ellipsoid at its centre, drawn as an affine
  ellipse) with the new SDF shading mode `sm: 3` (light-offset ellipse in the ellipse's own frame). Legs and tails are **seamless
  outlined tubes** (ink pass at r + outline, then fill pass) — no internal outlines at joints. Legs are drawn behind the torso (they
  emerge from under the body); far-side legs use the shade colour. Head parts are depth-sorted sub-groups.
- Track: `path` (same keys as humans; heading tables are the human Rig's), `actions`: `look {target}`, `graze`, `crouch {amount}`
  (stalk: body low, head level), `tail {mode: swish|low|up|tuck}`; `expr` keys from `ANIMAL_FACES` (neutral, focused, surprised,
  annoyed, puzzled, content, afraid: eye size, brows, ears back/forward, mouth, white sclera); `chew [[t0,t1]]`; `paint [{t, L, R}]`
  (rump-eye progress 0..1: white paint grows, then the ink outline, then the pupil + highlight); `blinks`.
- Gait: phase integrated over distance + turning (`turnStep` m/rad), 4-beat lateral walk, duty 0.62-0.64; each lift-off plans the next
  plant under the hip/shoulder at mid-stance; a swing interrupted by a stop closes onto the rest point. Stance feet are pinned (QA
  `audit().footSlide`). 2-bone leg IK with the joint bending backward (hock / carpus).
- Joints for targets: `char:ID:head|chest|tail|eyeL|eyeR` (eyeL/R = rump-eye surface points: painting targets).
- Style board: `tools/style_board.py` detects `kind: quadruped` (5-view turnaround, 6 faces, walk/stalk/trot, look back, graze, rump).
- Hand props added with it: `brush` (paint brush, `angle`, `paint` colour) and `rifle` (`angle`).
