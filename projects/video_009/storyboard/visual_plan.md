# video_009 — Survivorship Bias: The Missing Bullet Holes — visual plan

**Story**: WWII. Engineers inspect bombers returning shot up in the wings and tail and weld steel armour over those spots. A quiet
mathematician (unnamed; 1940s civilian statistician) says: move the armour to the engines, where there are no holes. Generals laugh him
out of the room. Point: they only saw the survivors — planes hit in the engines exploded and fell into the sea. Armour on the "empty"
spots brings hundreds more bombers home. Bombers are a generic 1943 four-engine heavy bomber (B-17-like silhouette, olive drab over
neutral grey, white star insignia; no unit codes of a real aircraft).

## Worlds (all new for this video)
| env | what | look |
|---|---|---|
| `hangar` | wartime steel-truss hangar (46 × 36 × 13 m), concrete floor with oil stains + joints, corrugated walls, sliding doors open to the apron; hero bomber parked inside (lightmapped, holes in wings/tail), work stands, welding cart + gas bottles, tool chests, hanging lamps; briefing corner: planning table with map, chalkboard (bomber diagram with red hit dots), filing cabinet | overcast daylight through the door + skylights, warm hanging lamps; welding arc as a realtime flicker light |
| `airfield` | apron + runway, row of 5 parked survivor bombers (DYNAMIC, holes), hangar exterior, control tower, Nissen huts, fuel bowser, windsock, grass, tree lines (far, no lightmap) | states: `overcast` (cool grey late afternoon), `sunset` (low warm sun, long shadows) |
| `sky` | open sea seen from a bomber formation at low altitude: hero bomber + 3 wingmen (DYNAMIC), ocean + sky effects, flak/fire/smoke trails (new `trail` effect), crash splash | `day` (hazy bright overcast, sun high behind clouds) |

## Characters (3D, style boards in reports/)
mathematician (dark grey three-piece suit, round glasses, receding dark hair, notebook) · chief (USAAF engineering officer: khaki shirt
+ tie, olive officer cap, clipboard) · mechanic (olive coveralls, cap) · welder (dark coveralls, gloves, dark goggles) ·
general_a/b/c (olive-drab uniform jackets with epaulettes, officer caps, ribbons; grey/brown hair, one mustache).

## Major story assets (new)
bomber (`_shared/bomber.py`: fuselage, glazed nose + cockpit, 4 nacelles + 3-blade props (DYNAMIC, spin), wings with dihedral,
tail fin + stabilisers, turrets, gear; damage sets = procedural bullet holes ray-cast onto wings/tail), armour plates, chalkboard
diagram texture, planning map, star insignia + tail numbers (fictional). Generic library: slate_chalkboard_01, steel_brushed_01,
paint_enamel_grey_01 (fit: era-neutral materials). No library props fit (all 1940s-specific).

## Engine additions (tested on _engine_test)
ocean/sky/splash (ported from the video_006 branch unchanged), `trail` effect (particles emitted along a moving path: smoke/fire
trails), `officer` peaked cap for 3D characters.
