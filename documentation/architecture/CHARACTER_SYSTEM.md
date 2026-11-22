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
  "headwear": { "type": "none|fedora|tophat|bowler|cap|hardhat|helmet|beanie|turban", "color": [], "shade": [], "band": [] },
  "facial_hair": "none|mustache|beard|fullbeard", "beardColor": [],   // fullbeard: jaw-line beard below the eyes (19th c.)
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

## Quadrupeds (video_004) — `characters/quadruped2d.js`
A design with `"kind": "quadruped"` is drawn by the quadruped module in the same visual language (flat fills, constant ink outline,
two-tone cel shading from the key light, true-depth placement, shadow proxy + contact spheres). Species: `elephant`, `horse`.
```jsonc
{ "id": "elephant", "kind": "quadruped", "species": "elephant", "height": 2.75,          // shoulder / withers height (m)
  "palette": { "skin": [], "skinShade": [], "nail": [], "earInner": [], "tuft": [], "mane": [], "hoof": [], "blaze": [] },
  "caparison": { "color": [], "trim": [] },  "headdress": { "color": [], "trim": [], "plume": [] },   // circus blanket / head cap
  "harness": { "color": [], "blinker": [] }, "tusks": true, "shadowTint": [] }
```
Track: `path` keys as for people (`face` = keep that heading → backing up works; `ease` per segment: inOut|in|out|linear; `preroll`),
`ground_height` honoured. Gait: four-beat lateral-sequence walk planned in distance (stance feet pinned → `footSlide` 0), lift scales
with speed, body bob/roll, head nod, tail and ear motion. Actions: `look {target}`, `nod`, `shake`, `raise_head {angle}`, `lower_head {angle}`,
`trunk {pose: up|reach|curl, target}` (elephant), `ears {speed}` (flapping). Expressions: neutral, calm, happy, worried, surprised,
afraid, determined, focused, angry (eye openness, brow, mouth). `char:ID:head` / `char:ID:trunk` targets work. Style board:
`tools/style_board.py` detects quadrupeds (wider framing, head close-ups, walk / trunk / back-away poses).
Limits: no body-collider audit (penetrations list is empty), walk only (no trot/run), legs cross visually in a pure side view at mid-stride.
