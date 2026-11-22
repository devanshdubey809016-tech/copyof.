# Environment pipeline (Blender build → bake → Three.js)

Every video gets **new** major environments, built as code in `projects/<video>/environments/<env>/build_env.py` with
`production_engine/blender/envkit.py`. Generic small props may come from the library (`envkit.import_asset`), only when they fit.

## envkit essentials
`new_scene(world_color, world_strength)` · materials: `mat_pbr(name, color, rough, metal, lib=ID, tile=m, normal=k, emission, emit_strength)`,
`mat_glass(style=front|solid|thin)`, `mat_liquid(tint, sigma, scatter)`, `mat_emit(color, strength, states)` · geometry:
`box`, `cylinder`, `lathe(profile, thickness)`, `extrude(poly, height)`, `from_bmesh`, `cut(obj, cutter)`, `import_asset` ·
`make_dynamic(obj)` for anything animated in shots · `light(kind, power, radius, mode=mask|baked|realtime, states)` ·
`probe(loc, box_min, box_max)` · `mat_image(path, emissive=...)` + `decal(name, mat, size, loc, rot)` for signs, labels, calendars,
LED displays (emissive images render unlit) · `save(__file__)`. Far scenery (skylines, ground planes) must set
`obj['no_lightmap'] = True` or it eats the atlas (uniform texel density). Story assets reused across a project's environments
go in `projects/<video>/environments/_shared/` (e.g. video_001's elevator panel module); signage textures are generated there too. All geometry gets world-scale UVs (1 UV = 1 m) so library materials tile
at real size. Any modelling bpy can do is allowed (modifiers, curves, bmesh); keep objects in the conventions below.

**Conventions**: collections STATIC (lightmapped), DYNAMIC (animated; probe + visibility-volume lit, real-time shadows), LIGHTS,
PROBES, HELPERS (not exported). Object props: `collide` (character contacts/QA), `no_lightmap`. Open surfaces seen from both
sides (shades, bowls, awnings) need `thickness` (one lightmap texel per face otherwise).
**Lights**: `mask` = real-time direct light × baked soft shadow mask (max 3 per state; these also define character light level),
`baked` = entirely in the lightmap (area lights, fills, bounce cards), `realtime` = unbaked effects lights (flicker, muzzle
flash; they cast no shadows from static geometry — use sparingly). World/sky light is always baked.
**States**: lights/emissives with `states=[...]` and `energy_<state>` overrides give alternative lighting (day/night, lamp on/off)
baked into `bake/<state>/`.

## Bake stages (`bake_env.py ENV_DIR --quality draft|final --state S --stage ...`)
| stage | output | notes |
|---|---|---|
| prepare | `bake/env.glb`, `scene_meta.json`, `work.blend` | modifiers applied, `lm` atlas (smart project 66°, average scale, pack margin ≥ 2× bake margin), glTF with extras, lights/probes/colliders in three Y-up |
| bakes | `raw_*.npy` | indirect GI, direct (baked lights + emissives + sky), per mask light shadowed/unshadowed with white-diffuse override (sky off), AO 0.6 m; DYNAMIC hidden |
| export | `lightmap.f16.bin`, `mask.u8.bin` (RGB lights, A AO), previews | OIDN; rows top-down (glTF v flip) |
| pano | `pano_<probe>.f16.bin` | Cycles GI equirect per probe → PMREM + box projection |
| visvol | `visvol.u8.bin` | per mask light visibility on a 3D grid (BVH rays, soft) for DYNAMIC objects, dust, character light level |

Quality presets: draft (lm 512, masks 1024, low spp) for layout; final (lm 1024, masks 2048, pano 1024×512 @128) for delivery.
Everything is cached by content hash: unchanged environments never re-bake. Large environments: split into several env packages
or raise mask size; check `scene_meta.json → lm_coverage` and texel density on probe frames.

## Validation per environment (before final shots)
Probe frames from 2–3 planned camera positions; check lightmap seams/bleed, leaks at wall joints, mask alignment, reflections
during the planned camera moves (box volume fits the room), glass/liquid readability, character shadows and light level.
Units are validated (hybrid benchmark: real-time vs baked diffuse ratio 1.003); re-check if light conversion code changes.

## Large outdoor sets (video_004)
- `K.visvol_box(bmin, bmax, cell)` limits the DYNAMIC / character visibility volume to the action area (else bounds = lightmapped
  receivers only, and a 500 m bridge at 0.12 m cells is impossible). Outside the box the volume clamps to its edge values: keep the
  box edges in open light. River set: 545×85×34 cells at 1 m in 17 s.
- Sky: an emissive dome (`bridgekit.sky_dome`, UV = azimuth / elevation) put in **DYNAMIC** so it never occludes the sun or sky in the
  bakes or the visibility-volume BVH; the world colour still provides the baked sky light. Shots need `camera.far` beyond the dome
  radius. Two domes for two lighting states: each shot `hide`s the one it does not use (emissives that are "off" in a state still
  render at 2 % and would block the other dome).
- Thin, many-part steel (ribs, lacing, railings) and far scenery: `no_lightmap` (real-time sun × visibility volume + probe IBL) keeps
  the atlas for big receivers (piers, deck, ground).
- Same structure in several environments: build it from one shared module with an offset (`_shared/bridgekit.py`), so a wide river
  shot and a close deck shot show identical geometry.
