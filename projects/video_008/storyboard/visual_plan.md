# video_008 — Burn the Boats: visual plan

**Story**: a general lands his army on the enemy bank of a wide river, orders every boat burnt and every iron cooking pot smashed;
his commanders are horrified (outnumbered 10:1, three days of food, no retreat); the narrator explains why soldiers with a way out
run; with no way back the outnumbered troops charge, break the enemy lines, take their supplies and win nine straight battles.
Period/look: late Warring States (Chu army in red / Qin-style enemy in black), stylised 3D characters, cinematic 3D worlds.

## Worlds (all new for this video)
| env | what | states |
|---|---|---|
| `river` | far bank of a wide river: mud beach with six beached flat-bottomed river boats (bamboo stern canopies, furled mat sails), camp terrace with hearths + iron cauldrons, rice sacks, tents, spear racks, red banners; separate wreck beach (three burnt hulls, smashed cauldrons, a bowl in the dirt) | `dawn` (low warm sun from inland), `fire` (dusk, burning boats + campfire: flickering mask lights) |
| `plain` | our ridge (south) → grass plain → enemy camp: palisade of sharpened logs with a DYNAMIC two-leaf gate, two watchtowers, ~380 tents, black banners, standing formations (no-lightmap low-poly figures), supply depot (grain-sack piles, cauldrons, cart) | `day` (low late-afternoon sun from the SW) |

Water = `ocean` effect (calm, short river waves, muddy colours; firelit variant). Skies = `sky` effect (dawn, gloom for the
hypothetical/aftermath, dusk, day, sunset). Fire = new `fire` effect (flame-tongue particles) + smoke + embers + `light_anim` flicker.

## Characters (3D, style boards in reports/)
general (red tunic, black-lacquer lamellar, war helmet with red plume, red cape, pauldrons) · cmdr_a (green tunic, leather lamellar, guan cap,
grey hair + moustache) · cmdr_b (indigo tunic, iron lamellar, guan cap, moustache) · soldier1–4 (tunics in ochre / red-brown / indigo / olive,
lamellar vests, topknots, headbands, wraps) · enemy1–2 (black). Hand props (new): spear, torch (animated flame), sword, banner (waving flag),
mallet, sack, bowl.

## Major story assets (new, `environments/_shared/ancient.py`)
river boat (intact + burnt wreck), iron cauldron + shatter shards (DYNAMIC hero pot), hearth, tent, banner, rice sack, spear rack, palisade,
gate leaves, watchtower, grain cart, enemy formation blocks. Generic library additions: mud_riverbank_01, grass_dry_field_01,
wood_weathered_planks_01, canvas_hemp_01 (materials).

## Look per sequence
1 landing & order (0–5.4 s): dawn, warm side light. 2 burning / smashing / horror (5.4–19.6 s): dusk, orange firelight, embers.
3 the explanation (19.6–28.1 s): same beach, intact boats, grey "gloom" sky (hypothetical). 4 aftermath & the choice (28.1–36.3 s):
grey morning on the wreck beach, smoke. 5 the camp they must take (11–13 s, 32–34 s) and the charge/victory (36.3–47.6 s): golden day → sunset.
