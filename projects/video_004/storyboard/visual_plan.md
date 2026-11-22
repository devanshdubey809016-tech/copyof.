# video_004 — The Elephant on the Bridge: visual plan

**Story**: St. Louis, June 1874. The first great steel arch bridge across the Mississippi is finished, but the engineer bars every
carriage; officials say he is stalling, a newspaper mocks him. The city fears the "spindly" steel arches. Knowing the folk belief
that elephants never step onto a weak structure, he marches a circus elephant across the centre span; when it reaches the far side,
twenty thousand people rush onto the bridge. (Bridge layout follows the real three-span tubular arch design, 502 / 520 / 502 ft;
the newspaper, its masthead and the businesses are fictional; no real person is named.)

## Worlds (all new for this video)
| env | what | look |
|---|---|---|
| `river` | Mississippi wide: the three-span bridge (4 ribs of paired steel tube chords per span, lacing, spandrel posts, stone piers with cutwaters, abutments, approach viaduct), levee with moored packets, brick warehouses, domed courthouse, Illinois flats with trees, moving sternwheeler | late-morning sun from the SE, blue sky dome; state `gold`: low evening sun from the west + gold sky (final shot) |
| `deck` | the roadway at the west entrance: plank road, granite curbs, cast-iron railings, gas lamps, entrance pylons, striped barrier with BRIDGE CLOSED board (DYNAMIC), brougham carriage, stone-loaded test wagons, surveyor's level + staff, warehouse street, painted crowd cut-outs (DYNAMIC); the same bridge geometry continues below and ahead | same sun as `river` (continuity) |
| `office` | council room: walnut wainscot, sage damask, oak floor, three tall east windows, conference table with the elevation drawing, drafting table with the stress calculations, bookcases, portraits, brass gas chandelier, thrown newspaper (DYNAMIC) | warm afternoon shafts through the windows, cool sky fill |
| `creek` | folk-tale vignette: wooded creek, rickety log-and-plank footbridge (first plank DYNAMIC: creaks), reeds, rocks, bushes, trees, far hills | golden low sun, storybook greens |

## Characters (2D toon, style boards in reports/)
engineer (frock coat, top hat, greying beard) · mayor (portly, black coat, grey top hat) · councilman (tweed, bowler, spectacles) ·
handler (red braided circus tunic, cap, boots, rod) · townsfolk cit_a–f (bowlers, caps, long dresses, newsboy) · driver = cit_e ·
**elephant** and **horse**: new 2D toon quadruped system (`production_engine/characters/quadruped2d.js`): circus caparison + head cap and plume.

## Major story assets (new, in the env scripts / `_shared/bridgekit.py`)
the steel arch bridge · steamboats · barrier gate + sign · carriage · test wagons + level · newspaper front page · bridge elevation
drawing · calculation sheet · painted crowd strips · rickety footbridge.
Generic library: `wood_oak_strip_01` (office floor), `wood_walnut_01` (office furniture), `plaster_painted_01` (ceiling) — era fit OK.
