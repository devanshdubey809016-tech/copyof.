# video_006 — The Captain Who Flooded His Own Ship: visual plan

**Story**: an empty general-cargo freighter is caught by a category-five hurricane. The captain orders the sea valves opened to take
on ~10 000 t of seawater ballast; the first mate panics (pumps broken, "we'll sink"), the crew stare. Explanation: an empty hull rides
high like an empty bottle and big waves roll it over; ballasted, it sits 20 ft (6.1 m) deeper — a heavy dart, not a cork. All night
green water sweeps the deck and the ship holds; by morning three lighter ships have capsized and his crew reach port.
Ship, name and people are fictional (MV *CORAL MERIDIAN*, no real person named). Era: 1970s–80s steel freighter.

## Worlds (all new for this video)
| env | what | look |
|---|---|---|
| `deck` | forward main deck of the freighter seen from the superstructure: house front (portholes, doors, ladders, bridge windows + wing), 3 hatch coamings with steel covers, 2 cargo cranes on pedestals, mast with lights, bulwarks + rails, bitts, vents, winches, forecastle; harbour backdrop group `port_*` (hidden in storm shots) | states: `storm` (dark overcast, cold), `night` (deck floodlights, black sky, lightning), `morning` (low warm sun, clear) |
| `hold` | empty cargo hold #3 interior: 24 × 17 × 12 m steel box, web frames, side ribs, tank-top floor, hatch underside, vertical ladders + upper platform, work lamps; sea-valve manifold (big hand wheels, pipes, sea-chest gratings) at the after bulkhead | dim sodium/LED work lamps, cold spill from above; water = bounded ocean patch rising (`level_keys`) |
| `sea` | open ocean: hero ship (whole freighter, DYNAMIC, same design as `deck` via `_shared/freighter.py`, draft marks), 3 lighter freighters B/C/D (DYNAMIC, other liveries), floating props (plastic bottle, cork, weighted dart), harbour (breakwater, lighthouse, quay cranes) | states: `storm` (overcast probe), `dawn` (low sun from the east); sky/ocean/rain/spray from the engine's ocean effects |

## Characters (2D toon, style boards in reports/)
captain (navy double-breasted jacket, gold buttons + epaulettes, white peaked officer cap, grey beard) · mate (yellow oilskin coat,
yellow sou'wester, dark mustache) · sailors s1–s4 (orange foul-weather coats with reflective bands, beanies / hard hat, varied skin).

## Major story assets (new)
the freighter (deck-level detail + full-hull version) · hatch covers, cranes, sea-valve manifold · three other freighters ·
plastic bottle, cork, dart · harbour + lighthouse. Generic library props: none fit (all steel ship-specific) — checked.

## Engine extension (v1.1, tested on `_engine_test/o01`)
`ocean` (Gerstner surface, foam, fog, ship-frame motion, bounded patches with rising level), `sky` (storm clouds, hurricane wall,
lightning, sun), `splash` (spray / jets). Python twin `production_engine/utilities/ocean.py` makes ships ride the same waves.
