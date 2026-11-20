# Generic asset library (Layer B)

Ordinary, reusable things only: furniture, small props, household objects, generic materials, effect presets, animation
foundations. Story-defining environments, structures, vehicles, machines and objects stay inside their video project.
Grown progressively from real productions; never filled in advance. `index.json` is the catalogue — search it with
`python3 tools/library.py search "..."` and read `preview.png` before reusing; check scale, era, style, materials and camera
distance fit. Never modify a master asset: make a variant with a new id. Add with `tools/library.py add-asset|add-material`.

Current contents: `plaster_painted_01` (material), `mug_ceramic_01` (household object) — created to verify the tooling.
