# Character system (fully 3D-shaded characters (default for new videos) · legacy 2D toon/stickman)

**3D style (`plan.character_style = "3d"` or `design.render = "3d"`)** — `characters/character3d.js`: same design JSON, rig, actions, expressions and props as the
2D character, but built from real meshes (garment lathe, capsule limbs, spherical head with ears/nose/eyes/brows/mouth, hair caps and pieces, hats, accessories,
3D hand props) with materials patched by the engine's lighting kit, so they receive visibility-volume light, dynamic lights, shadows and reflection probes like
any DYNAMIC object, and cast shadows. Extra optional design keys: `palette.skin` (natural tone, default [0.93,0.76,0.64]), `limbScale` (1.35), `nose` (default true),
`eyes.iris`, `roughness`, `garmentRough`. Shot grade: `characterAmbient3d` (fill, default 0.22). Hair/helmet/hat parameters follow the 2D tables. Known limits (v1):
rigid-segment limbs (no skinned cloth), garment is a single lathe (no folds), hands are simple (fist / open / point), speech uses the same mouth open/close values.
Armour/period kit (video_008): `lamellar: {color, lace, edge, lo, hi, rows, around, metal, rough}` (plate shell over the garment, lo/hi = fraction of
the torso covered from the hem), `cape: {color, length, width, angle}`, `pauldrons: {}`, `sash: [r,g,b]`, hair `topknot` (+ `tie` colour),
headwear `warhelm` (`plume`), `headband`, `guan`. 3D props: spear (`tilt`, `side`, `length`, `ji`), torch (`tilt`, `glow`), sword (`angle`), banner
(`flag`, `w`, `h`), mallet, sack (`lift`), bowl. Gestures: sword_up, cheer, whisper, two_fingers, spear_ready, carry_high. A design may carry
`board: {label, props, actions, face}` to add a kit tile to its style board.

## Legacy 2D look (videos 001, 002)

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
