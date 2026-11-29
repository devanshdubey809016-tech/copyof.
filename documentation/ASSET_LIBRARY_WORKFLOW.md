# Asset-library workflow (user rule 2026-11-29)

The user connected a 3D asset library (the `3d` connector: Poly Haven, ambientCG, Kenney, Quaternius, BlenderKit, grab3d, polyfork,
3dassets, CGTrader, itch.io ...). From now on every character, prop, plant, material, HDRI and animation comes from it; nothing major is
modelled procedurally (procedural characters/objects produced the broken, floating, blocky results in the Musashi and Two Suns renders).

## Fetching
1. `search_assets(query, types, free_only=true, downloadable_only=true)` -> `get_asset(id, format='blend'|'glb', resolution='1k'|'2k')`.
2. Download the bundle in the workspace: `curl -sSL -o <dir>/bundle.zip "<selection.bundleUrl>"` and unzip (the shell can reach
   3d.shep.bot, dl.polyhaven.org, assets.blendkit.com, grab3d.com, quaternius.com / itch.io).
3. Keep raw downloads in `/home/claude/assets/raw/<name>` (not in git); record id, licence and author in the project's `ASSETS.md`.
4. Licences: CC0 (Poly Haven, ambientCG, Quaternius, Kenney, grab3d) need no credit. BlenderKit "Royalty Free" is free to use in videos,
   no redistribution of the files. Paid/non-downloadable results: tell the user, do not use.

## Animations
Quaternius **Universal Animation Library** 1 and 2 (CC0, free "Standard" packs on itch.io; download flow: GET /purchase -> POST /download_url
with csrf -> GET download page -> POST /file/<upload_id>?source=game_download&after_download_lightbox=true with csrf -> signed URL).
86 clips on a UE-mannequin skeleton (root, pelvis, spine_01..03, neck_01, Head, clavicle/upperarm/lowerarm/hand_l|r, thigh/calf/foot/ball_l|r,
fingers): walk/jog/sprint, idles (talking, fold arms, no/yes), sitting idle/talking, sword idle/attack/dash/combos/block, overhand throw,
hit chest/head/knockback, death, lay-to-idle, crouch, interact, pick up, kneeling fix, tree chopping (overhead strike) ...
They are retargeted onto each library character's own deform bones (rest-direction aligned, see the project's retarget script).

## Characters found so far
- `grab3d:samurai` (CC0): realistic samurai in red-gold lacquered armour, kabuto with crescent, rigged (54 Mixamo-style bones), 295k polys
  (decimate for real-time).
- `blenderkit:f4d4ba28-...` "Japanese Samurai Warrior" (Royalty Free): ronin in blue kimono + hakama, straw kasa, sandals, Auto-Rig Pro rig.
- `blenderkit:8857456d-...` anime samurai with facial shape keys (toon style; does not match realistic sets).
No realistic character in the library has facial blend shapes yet: expressions come from body language (head, gesture, posture, weight);
plan shots so spoken lines are not in tight face close-ups.
