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
