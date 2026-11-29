# Per-video standalone Blender repos (user standard since 2026-11-28)

The user renders on their own rented cloud PC (RTX 5070 Ti, Blender 5.2 LTS, via SSH). For each video they give: **script + voiceover +
GitHub repo name + access token**. Deliverable = that repo's `main` branch, containing:

| file | requirement |
|---|---|
| `scene.py` | builds the entire scene (environment, lighting, realistic/procedural materials, characters, animation, camera) and renders **1080x1920 (vertical 9:16 Shorts — user rule 2026-11-28: every video is portrait), 30 fps PNG** to `./frames/frame_####.png` |
| GPU | Cycles, prefer **OPTIX** with denoising, automatic fallback to **CUDA** (then CPU with a warning); print clearly which device is used (`vidkit.setup_gpu`) |
| `audio.wav` | voiceover + music + SFX, exactly the video length (`tools/make_standalone_audio.py`) |
| `render.sh` | `mkdir -p frames` → `blender -b -P scene.py` → check frames + audio.wav → `ffmpeg -y -framerate 30 -i frames/frame_%04d.png -i audio.wav -c:v libx264 -pix_fmt yuv420p -crf 18 -c:a aac -b:a 192k -shortest final_video.mp4` |

All other user rules still apply: new story-specific environments and assets, fully 3D-shaded characters, a clean video with no captions
(captions only on request, as a post step), background music + SFX, VO is the timing authority and is never edited, QA before delivery.
The per-video code lives **only** in the user's video repo, not in this production repo. This repo keeps the reusable template and tools.

## Workflow
1. `bash tools/setup_env.sh`; analyse the VO as usual (`analysis/vo_analysis.json`, timing sheet), plan shots.
2. `bash tools/new_standalone_repo.sh OWNER/REPO` → working dir `/home/claude/video_repos/REPO` (template copied).
3. Music cue → `tools/make_music.py`; SFX list (json, seconds); then
   `python3 tools/make_standalone_audio.py DIR --vo VO --vo-analysis .../vo_analysis.json --music music.mp3 --sfx sfx.json`.
4. Write the story's `scene.py` with `vidkit` (environment builders, detail kit, `Character`, `Camera.shot`). Every set must pass the **Detail standard** below.
5. QA here (CPU, no GPU in this workspace): `TEST=1 FRAMES=a-b python3 scene.py` probe frames at the busiest moments + a few full-res frames; check characters,
   contacts, lighting, detail density. Full-quality frames come from the user's GPU — ask for a few frames/MP4 if a check needs them.
6. Commit and push to `main` using the token only in the push URL (`https://x-access-token:TOKEN@github.com/OWNER/REPO.git`); never write it to a file,
   git config, commit or log. Recommend the user uses a fine-grained token limited to that one repo and revokes it after.

## Measured (this workspace, CPU, no GPU)
Template demo scene (measured when it was still landscape): 1920x1080 at 50 % scale, 16–24 spp ≈ 35–52 s/frame on 2 CPU cores. GPU numbers must be measured on the user's machine.
Benchmark guide (Blender Open Data, OptiX): RTX 5070 Ti ≈ 7,700 vs RTX 3090 ≈ 5,400 → keep the 5070 Ti.

## Known limits of vidkit v1
Characters: rigid smooth-mesh parts on an empty hierarchy (no skinning/cloth folds), preset poses + procedural walk (no foot IK on slopes/stairs),
lip flap from VO level (no phonemes). Captions: one text object per spoken-word state (fine for < ~300 words).

## Lessons from the first portrait repo (Two Suns, devanshdubey809016-tech/cloud, 2026-11-28)
- ~~Voiceover rework on request~~ **Superseded 2026-11-28: the user wants the voiceover never edited.** Use it as delivered; only music + SFX.
- **Keep every set within ±4096 m of the origin.** Sets at 10–15 km made 0.5 mm caption layers z-fight (float32 ulp ≈ 1–2 mm there).
- `Camera.shot`: the last key of a shot must sit on the frame BEFORE the next cut (fixed in vidkit); otherwise the camera drifts toward the next set.
- `show_ranges`/visibility keys must step only the `hide_render` curve (fixed); stepping all curves froze moving objects.
- `instance()` must un-hide copies of a `keep_out()` prototype (fixed).
- Template font `Montserrat-Bold.ttf` was really a variable *italic* file (rendered Thin Italic): replaced by static Poppins Bold (OFL).
- Portrait captions: sensor fit AUTO puts 36 mm on the height; captions use a text box (84 % width, 2 lines), size 0.027, outline layer 2 % deeper
  and scaled 2 % so it projects exactly under the fill.
- White flash card (camera-parented emission, behind the captions) at strength 2.6: partial values reveal the scene; 6 was solid white at 0.4.
- CPU checks: `PROBE=frames` stills (TEST=1, 8 spp) and `PREVIEW=workbench STEP=2` animatics; volumes are ~60 s/frame on CPU, so keep them out of animatics.

## Pre-render gate (must pass before pushing a video repo) — from the Two Suns render review
Full list with causes: `production_lessons/REVIEW_TWO_SUNS.md`.
1. **Voiceover untouched** (user rule 2026-11-28): `audio.wav` = the user's VO exactly + music + SFX. No pause cuts, EQ, reverb or loudness changes to the voice.
2. **Overlap test**: `K.overlap_report(char_objects, set_objects, keyed_frames)` on every seated/contact/landing pose. Only pelvis-on-seat and
   feet-on-floor contacts may report; torso, thighs, shins, arms or hands inside furniture = fix before render.
3. **Look check**: 1 frame per shot at 50 % with volumes and final lighting (not workbench). Check the first, middle and last frame of every shot:
   the subject is fully readable, there are no wires or poles through heads, no blank or white frames.
4. **Action animatic** at STEP=1 for every action the narration names (throws, dives, falls): the action has key poses with in-betweens, and it fills
   ≥ 25 % of the frame height.
5. **Flash/whiteout budget**: full white ≤ 0.4 s per beat, ≤ 0.8 s washed in a row; a flash is followed by HARD light with shadows (no world boost).
6. **Volumes**: none contains the camera at any frame; no scene-wide haze; a mushroom cloud's cap is lit, not self-emissive.
7. **Accessories** (bandages, glasses, props in hands) checked in a front + profile close-up: they sit on the surface, are off the eyes and are
   visible only in their story range.
8. **No captions in the video (user rule 2026-11-28): deliver a CLEAN video.** Nothing is burnt in Blender or by render.sh. Only if the user asks:
   ship `captions.ass` separately, made by `tools/burn_captions.py --ass-only`. Caption centre 0.58–0.70 of the height (Shorts UI covers the bottom ~20 %). A caption change never
   needs a re-render; a clean MP4 from the user can be captioned with `tools/burn_captions.py VIDEO --script script.txt` (~1 min per minute of video).

## Realism standard (user rule 2026-11-28): real simulated light, never flat cartoon brightness
The Two Suns look (flat, evenly bright, a blobby cloud, no reflections, no depth) is rejected. Every video must pass this:
1. **Light is physically motivated.** Daylight = `K.physical_sky()` (Multiple-Scattering sky + a sun lamp on the sky's own sun, 0.53° disc, sun clearly
   dominating the sky fill). Interiors are lit by their windows and practical lamps (area lights in the window openings, bulbs as emitters + lights),
   not by a big fill. No light without a source in the story world. The custom gradient world (`world_gradient`) is for stylised tests only.
2. **Contrast and direction**: low or side sun (elevation 8–35°) and backlight/rim on characters; never a frontal flat key. Shadows must be readable in
   every frame (cast shadows, contact shadows, occlusion). Keep exposure with `K.key_exposure()`; never raise world strength to "see better".
3. **Depth**: `K.dof()` on every shot (f/1.8–2.8 close-ups, f/4–8 wides); local `K.atmosphere()` aerial perspective / god rays per set (never
   scene-wide); foreground, mid-ground and background layers in each composition.
4. **Materials**: `K.mat_pbr()` or better (roughness variation + micro-bump on every visible surface); reflections where real (glass, varnish,
   metal, wet ground, polished floors). No uniform plastic. Albedo ≤ 0.8 (white shirts ~0.7) so highlights are not clipped.
5. **Volumes look like the real thing**: clouds and smoke are dense, detailed (noise detail ≥ 8, high contrast) and lit by the sun with
   self-shadowing; only fire and the fireball core emit. Compare with a reference photo before rendering.
6. **Camera**: motion blur on (180° shutter, `MBLUR=1` default); 256 spp adaptive 0.01, 12 bounces (template defaults). Expect longer GPU
   renders than Two Suns (3.54 h at 128 spp, no motion blur); quality comes first.
7. **Look check (gate step 3) is done with this full lighting** at ≥ 50 % resolution, not with workbench or quarter-res probes, and compared
   side by side with the previous video: if it is not clearly more real, it does not ship.

## Detail standard (user rule 2026-11-28): every set at least as dense as the pure-Cycles benchmark
Reference: `reference/benchmarks/blender_pure/` (Victorian office, `blender_test_1080p.mp4`: 257 objects, ~21k triangles, 11 image textures).
The template demo (`blender_standalone/template/scene.py`, a lawyer's office at blue hour) is built to that level with the vidkit detail kit and
measures 680 render meshes, ~75k triangles, 10 generated textures, 6 lights (DETAIL line printed by `K.detail_report()`). Before pushing, each set needs:
1. **Patterned / textured surfaces, not flat colour**: generated textures (`tex_planks`, `tex_wallpaper`, `tex_rug`, `tex_paper`, `tex_skyline` or new
   story-specific generators) through `mat_tex` / `mat_pbr`, with bump and roughness variation. Pages, signs and screens carry text-like detail.
2. **Layered set dressing**: architecture trim (dado/wainscot, skirting, crown, sills, frames), furniture with construction detail (drawers, knobs,
   panels), and many small props in the foreground, mid-ground and background. `K.detail_report()` ≥ 250 render meshes for an interior hero set.
3. **Practical lights you can see** (lamp bulbs, pendants, sconces, screens) plus the motivated window/sky light; lamps never visible as cards
   (`light()` hides them from camera and transmission rays).
4. **Glass, liquid and metal with real refraction/reflection** (`decanter_set`, `lathe(..., thick=...)`, `mat_glass`, `mat_liquid`).
5. **Life in the air and outside**: something moving beyond windows (rain, traffic, clouds, a backdrop plate via `backdrop()`), dust in a light shaft
   (`light_shaft()` with a `vol_box` limited to the room + `dust()`).
6. **Compare a ≥ 50 % resolution probe side by side with the benchmark frame** (`/home/claude/bench/up_blender/0060.png` if present, else
   `reference/benchmarks/blender_pure/frame_060.jpg`). If it is not at least as rich, it does not ship.

### Lessons from building the detail kit (2026-11-28, CPU probes)
- Window glass with transmission blocks lamps behind it (refractive caustics are off): window glass gets `visible_shadow = False` (done in `room()`).
- A lamp seen *through* glass washed the whole window white: every lamp has `visible_camera = visible_transmission = False` (done in `light()`).
- A window backdrop with a Principled base colour is lit by scene lamps and turns white: `backdrop()` is pure emission.
- A haze box that reaches the window or a bright pendant fogs the frame: limit `light_shaft(..., vol_box=...)` to the beam path, density 0.01–0.02.
- Box-projected images on objects centred at the origin straddle tile edges: rugs, pages and paintings use `mat_tex(..., scale=(1/w, 1/d, 1), center=True)`.
- Probe cost here: 540x960, 64 spp, 680 meshes ≈ 145 s/frame on 2 CPU cores (no GPU). GPU time must be measured on the user's RTX 5070 Ti.

## Character standard (user rule 2026-11-28): improved, believable 3D characters
`vidkit.Character` body v2 (template): sculpted garment torso (lathe profile chest/waist/hips, flattened front-back, subdivided), deltoid caps,
tapered sleeves with cuffs and bare wrists, hands with a palm, four two-segment curled fingers and a thumb, tapered trousers with a break, shaped
shoes (upper, rounded toe, sole, heel), belt with buckle, shirt placket + buttons on the real surface, folded collar points, collar band, pocket,
tie with knot; ONE smooth sculpted head mesh (`_head_mesh`: jaw taper, soft chin, cheeks, brow ridge and eye sockets as smooth
deformations — separate spheres for cheeks/chin/nostrils looked like pimples and were removed 2026-11-28), smooth teardrop nose, ears, eyeballs with iris, pupil and upper lids (blink
with the eye group), two-part brows, lips (open with the voice), hair cap with volume displacement; skin with subsurface + roughness variation.
Before using a character in a video:
1. Close-up probe (front at eye level, 50 mm, and a full-body three-quarter view) under a soft probe key; check face read, hands, costume.
2. Costume must fit the story (era, job, place): extend `Character` with new garments/accessories per story; never reuse another video's cast look.
3. Pose sign convention (fixed 2026-11-28, was inverted for nods/leans): hips/chest/head **+X = lean/nod forward**; shoulders and leg hips
   **−X = swing forward**; elbows −X bend; knees +X bend. `look_down` = head +25°.
4. Arms hang clear of the torso (rest abduction 6°). Keep `present_R` / gestures above furniture height when the character stands at a desk.
Known limits (v2): rigid parts per joint (no skinning or cloth simulation), so very long coats are pierced by walking legs — avoid walking in
knee-length coats or keep those shots static; fingers have one fixed curl (no grip poses yet).

## Integrity gate (user rule 2026-11-28): nothing inside anything, nothing floating, nothing broken
Run `CHECK=1 BUILD_ONLY=1 python3 scene.py` (calls `K.integrity_report(characters, ...)`; with `CHECK=1` and no `BUILD_ONLY` the render refuses to
start if anything fails). It must report **0 problems** before a repo is pushed. It measures real penetration depth (vertices inside a closed
volume), so touching surfaces pass and sunk/pierced ones fail (tolerance 4 mm; 12 mm only for feet on floors/rugs and furniture on rugs):
- static props, furniture and architecture inside each other (parts of one assembly — same top-level parent empty — are not tested together,
  so build assemblies under one root, e.g. `desk()`, `bookshelf()`, `wainscot()`);
- characters inside props, walls, floors or each other at sampled frames (default every 5th; use every 2nd for contact-heavy action), and a
  character's forearms/hands/fingers inside its own torso, pelvis or thighs;
- objects below the floor; props floating with no contact (rests-on rays + proximity); broken meshes (NaN, degenerate faces).
Allowed-free objects must be listed explicitly (`float_ok=`: things hanging from cables, birds, sparks); plates go in `ignore=`.
Negative test (2026-11-28): the character pushed 30 cm into the desk was caught at once (fingers 6–22 mm inside the desk top).
Defects the gate found in the first dense template and fixed at the source: desk top hovering 15 mm above its pedestals; stacked books with gaps;
curtain rod with no brackets, rings and curtains not touching the rod; sconce shade and lamp shade with no support; sill/frames/glass sunk into
the wall and each other; chair pushed into the wall, then into the desk; chair back floating above the seat; thin bevelled boxes with degenerate
faces; a decanter's glass shell grown through the desk (lathe normals); a presenting hand passing through the desk top at frame 86.

## Mood standard (user rule 2026-11-28): music, sound and picture change with every scene
Until 2026-11-28 every video had ONE background track for the whole video and one look. Not allowed any more. Each story beat gets a mood, and
both the score and the image follow it:
1. **Mood segments** (one per story beat, boundaries on sentence starts from the timing sheet; the VO is the timing authority) in the video repo's
   `data/moods.json`: `[{"t0":0,"t1":6.2,"mood":"mystery","ambience":"amb_rain"}, {"t0":6.2,"t1":14,"mood":"tension"},
   {"t0":14,"t1":22.5,"mood":"fight","in":"impact"}, ...]`. Moods: calm cheerful serious tension intense fight sad mystery epic horror wonder
   (+ dream for the picture; aliases happy, suspense, action, battle, triumph, flashback...). Transitions `in`: crossfade (default), cut, impact
   (hit into action), riser (build into a peak), swell (into calm/sad). Optional `intensity` (music), `strength` (picture), `ambience` + `ambience_db`.
2. **Score**: `tools/make_standalone_audio.py REPO --vo VO --score REPO/data/moods.json --sfx sfx.json` builds a score whose tempo, key/mode,
   harmony, instruments, drums and loudness change per segment (`production_engine/audio/score_synth.py`: e.g. calm = 72 bpm major pad + e-piano
   + flute, -31 LUFS; tension = phrygian ostinato, drone, heartbeat, riser, -28; fight = 150 bpm taiko + drums + string ostinato + brass stabs,
   impact on entry, -25), plus scene ambience beds (`amb_room rain wind city crowd fire birds war heartbeat drone`) and the action SFX.
   Measured on the 11-mood demo: calm -30.5 dB RMS ... fight -23.2 dB, all well under the voice. Single-track `--music` is legacy only.
3. **Picture**: `K.mood_look(cam, SEGMENTS)` in scene.py (same file) keys a compositor grade per segment — highlight/mid/shadow tint, saturation,
   contrast, exposure, vignette, chromatic aberration, bloom — plus the motion-blur shutter (table `MOOD_LOOKS` in vidkit). **No camera shake,
   no handheld wobble, ever** (user rule 2026-11-29). Fight/intense: teal shadows + warm highlights, contrast, vignette, aberration, long shutter;
   tension: cold, desaturated, dark edges; cheerful: warm, saturated, bright, steady; sad: muted blue; horror: near-mono, crushed; wonder/dream: bloom.
   Blends over 0.5 s; `cut`/`impact` switch on the frame. Probe one frame per segment side by side (template: `template_moods_probe.jpg`).
4. **Staging follows the mood too** (plan it in the shot list): fight/intense = faster cuts, closer and lower angles, motion (smooth camera, no shake); tension =
   slow push-ins, longer holds, characters partly in shadow; calm/cheerful = steady wide/medium shots, open light; sad = static, distance, space.

## Post-production of a video the user rendered (2026-11-29, Musashi duel) — no re-render
When the user sends back a rendered MP4 that has only the voiceover:
1. **Shake reduction**: split at the detected cuts (`ffmpeg select='gt(scene,0.25)'`), run `vidstabdetect`/`vidstabtransform`
   (smoothing=20, optzoom=1, maxshift=48, maxangle=0.03) per shot, measure jitter before/after per shot (phase correlation), and keep the
   original pixels for shots the stabiliser did not improve (intended camera moves). Musashi: mean jitter 9.5 → 5.0 px, worst shot 46 → 7 px;
   shots where the CHARACTER shakes (rage close-up) cannot be fixed without re-rendering.
2. **Audio**: VO extracted from the MP4 and kept bit-identical; `make_standalone_audio.py --score moods.json --sfx sfx.json --music-gain-db N`
   sets the bed ~8–11 dB under the voice per scene (6–7 dB in fights). The tool now turns down only the bed where VO + bed would clip
   (never the voice) and `--bed-out` writes the bed alone for per-scene level checks.
3. **Captions on request**: `tools/burn_captions.py VIDEO --script --ass-only --ys ...` then one final encode (stabilised video + captions +
   mixed audio). Move captions to 0.72 on close-ups so they never sit on a mouth/chin; a `--ys` switch time must be BEFORE the phrase start.
New SFX kinds for period/outdoor stories: sword_draw sword_ring splash water_step wood_whittle boat_scrape oar_row cloth_rip wood_crack
body_fall sand_step; ambience amb_sea amb_gulls.

## Musashi render review (2026-11-29): defects in a GPU render made with vidkit characters
User verdict: no more of these procedurally built characters and objects ("a lot of issues with objects"). Seen in the render:
blocky tube limbs and huge flat shoulder slabs; a mannequin with suspender straps from behind; folded/merged legs in the "charge"; Kojiro
tumbling in mid-air and lying above the water after the strike; floating ring/scabbard pieces; the dead body as giant pillow-like blobs
filling the foreground; camera inside or touching characters (arm filling the frame); extreme face close-up with flat eyes; framing that cuts
both fighters off at the edges during the key strike; a white-out frame (44.5 s); double-exposure dissolve (28.6 s); camera shake.
Until a new character/object approach is chosen with the user, do not ship another video with `vidkit.Character`.
