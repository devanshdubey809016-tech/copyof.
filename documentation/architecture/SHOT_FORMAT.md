# Shot plan format — `projects/<video>/storyboard/shots.json`

All positions are **Blender coordinates (Z up, metres)** of the shot's environment. Times inside a shot are **seconds from the
shot start**. Character yaw is degrees CCW from +X seen from above (90 = facing +Y).

```jsonc
{
  "fps": 30, "width": 720, "height": 1280, "output": [1080, 1920],
  "fade_in": 6, "fade_out": 12,                 // frames, optional
  "music": { "file": "audio/music.mp3", "gain_db": 0 },   // MANDATORY: bed mastered at -28 LUFS by tools/make_music.py, mixed under the narration
  "sfx": [ { "t": 12.4, "kind": "buzz", "gain_db": -10 } ],  // optional master-level effects (seconds); per-shot lists below are preferred
  "shots": [ {
    "id": "s03", "start": 7.42, "end": 11.10,   // master timeline (from analysis/timing_sheet.md); shots tile it exactly
    "narration": "…the words this shot supports…",   // documentation only
    "sfx": [ { "f": 12, "kind": "click", "gain_db": -8, "pan": 0.0, "pitch": 1.0 } ],   // MANDATORY: effects on the visible action frames (f = frame inside the shot)
    "env": "workshop", "state": "default",       // environments/<env>/bake/<state>/
    "background": [0, 0, 0],
    "transition_in": { "type": "cut" },          // cut | dissolve {frames} (render the previous shot with --tail frames) | fade_black {frames}
    "camera": {
      "keys": [ { "t": 0, "pos": [x, y, z], "target": [x, y, z], "fov": 40, "roll": 0 }, { "t": 3.68, "pos": [], "target": [], "fov": 35 } ],
      "ease": "inOut",                           // inOut | in | out | linear (3+ keys: centripetal Catmull-Rom path)
      "shake": 0.0,                              // degrees of handheld motion (0 = locked)
      "near": 0.03, "far": 200
    },
    "characters": [ {
      "id": "anna", "design": "anna",            // characters/<design>.json
      "path": [ { "t": 0, "pos": [x, y], "yaw": 90 }, { "t": 2.0, "pos": [x, y] }, { "t": 2.6, "pos": [x, y], "yaw": 180 } ],
      //  moving between keys = walking (footsteps planned automatically, no sliding); same pos + new yaw = turn on the spot;
      //  "stop": true on a key forces a full stop there.
      "actions": [ /* see CHARACTER_SYSTEM.md: look, point, present, reach, reach2, hold, hand, gesture, bend, lean, crouch, nod, shake, tilt, sit */ ],
      "expr": [ { "t": 0, "face": "neutral" }, { "t": 1.4, "face": "surprised" } ],
      "talk": [ [0.5, 2.2] ],                     // mouth animation intervals (on-screen speech only)
      "blinks": [1.2], "blink": true,
      "props": [ { "type": "magnifier", "hand": "R", "t0": 0, "t1": 3 } ]   // 2D hand props (props2d.js)
    } ],
    "objects": [                                  // DYNAMIC environment objects
      { "name": "lever", "keys": [ { "t": 0, "pos": [x,y,z], "rot": [0,0,0], "scale": 1 }, { "t": 1, "pos": [], "rot": [0,0,-40] } ] },
      { "name": "cup", "attach": [ { "t0": 1.0, "t1": 3.0, "char": "anna", "hand": "R", "orient": "upright" } ] }   // or "follow"
    ],
    "effects": [ { "type": "dust", "box": [x0, x1, y0, y1, z0, z1], "count": 220 }, { "type": "shaft", "from": [], "to": [], "r0": 0.1, "r1": 0.8 } ],
    //  dust | rain | snow | embers (box, count, speed, size, color, strength) · sparks (at, t0, count, speed, life) · smoke (at, count, life, rise, size, opacity, wind) · shaft
    //  splash (at | line, t0, spread, repeat, count, dir, elev, cone, speed, life, size, gravity, drag, color, opacity, motion) - spray, jets, foam bursts
    //  ocean (level | level_keys, center, radius | bounds, waves, deep, scatter, foam, foam_amount, foam_bias, detail, rough, env_intensity, fog, motion, time_offset)
    //  sky (zenith, horizon, cloud, cloud_dark, cover, speed, wall {dir,width,height}, sun {dir,elev,color,size}, flash [[t,decay,k,dir,elev]], motion)
    "grade": { "exposure": 1.0, "vignette": 0.25, "characterExposure": 1.0, "characterAmbient": 0.0 },
    "ground_height": 0.0
  } ]
}
```

**Also**: a path key with a yaw may carry `"turn_in": seconds` (the character turns toward that yaw while still arriving, instead of turning
after it stops); a character with `"preroll": true` and a first path key at t < 0 is simulated from that time, so it is already in stride
at frame 0 (without preroll, keys before 0 are only interpolated from t = 0 and the feet start at rest). Path keys accept `"face": deg` (keep that heading while moving: backing away, side-steps). Walking up to ~1.6 m/s,
running (flight phase, arm pump) from ~1.8 to ~4 m/s. `camera.impulses: [{t, amp (deg), decay (s), freq}]` adds a damped
shake (impacts). `camera.near` + shot `hide: [names or prefix*]` give a wild wall: put the camera inside/behind a set wall and
hide that wall's meshes (cramped interiors in a 9:16 frame). Objects' rest transforms (Blender) are in
`bake/scene_meta.json → dynamic_rest_blender`; generate complex keys with a project script (see video_001/storyboard/make_shots.py:
button presses, door leaves, floor displays, a rolling wheelchair with spinning wheels).
Characters are drawn far → near each frame (whole-character order).

**Targets** (look/point/reach/hold/sit): `[x, y, z]`, `"camera"`, `"obj:NAME"` (centre), `"obj:NAME:top"`,
`"obj:NAME:grip:CHAR"` (side of the object facing that character, 60 % height: natural grab point), `"obj:NAME@x,y,z"` (a point in
the object's own Blender-local frame — follows its animation: seats, footrests, plugs), `"char:ID:head"` (any joint).

Held from the start (tools): `"snap": true, "offset": [x, y, z], "rot": [deg]` puts the object origin at the hand in the hand frame
(x right, y up, z along the forearm; three.js axes) instead of keeping its rest offset.
Picking up: `reach` with `obj:cup:grip:anna` ending as the `attach` starts, then `hold`. Putting down: `reach` to the place,
attach ends, object `keys` from that time hold it where released.

**Captions** (mandatory): each shot carries `"caption": {"y": 0.74}` — the caption block centre as a fraction of the frame height.
Pick it per shot so captions never cover faces, hands or the story object (e.g. 0.16–0.22 when the action is low in frame).
`plan.captions.override` may change the style (font, size, accent colour) for a video. **Grade flash**: `grade.flash: [[t, decay_s, strength]]`.

**Open water (engine v1.1, video_006)**: `production_engine/threejs/ocean.js`. `ocean` = Gerstner surface (polar grid around `center`, or a
`bounds` rectangle for water inside a set: a flooding hold, green water on a deck) with `level_keys` for rising water; it takes the reflection
probe nearest its centre and sets scene fog. `sky` = procedural storm/dawn dome drawn at infinity (clouds, hurricane wall, sun, lightning
that lights the clouds). `motion` {pivot, heading, roll/pitch/heave: [amp, period, phase]} moves sea + sky (+ splash) as seen from a rolling
ship while the baked deck stays static. Generate wave sets and ship-riding object keys with `production_engine/utilities/ocean.py`
(`preset(name)`, `ride_keys(...)`) so DYNAMIC hulls follow the same waves; give a shot `camera.far` ≥ 3000 for open-sea views.
