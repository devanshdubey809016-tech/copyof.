# Per-video standalone Blender repos (user standard since 2026-11-28)

The user renders on their own rented cloud PC (RTX 5070 Ti, Blender 5.2 LTS, via SSH). For each video they give: **script + voiceover +
GitHub repo name + access token**. Deliverable = that repo's `main` branch, containing:

| file | requirement |
|---|---|
| `scene.py` | builds the entire scene (environment, lighting, realistic/procedural materials, characters, animation, camera) and renders **1080x1920 (vertical 9:16 Shorts — user rule 2026-11-28: every video is portrait), 30 fps PNG** to `./frames/frame_####.png` |
| GPU | Cycles, prefer **OPTIX** with denoising, automatic fallback to **CUDA** (then CPU with a warning); print clearly which device is used (`vidkit.setup_gpu`) |
| `audio.wav` | voiceover + music + SFX, exactly the video length (`tools/make_standalone_audio.py`) |
| `render.sh` | `mkdir -p frames` → `blender -b -P scene.py` → check frames + audio.wav → `ffmpeg -y -framerate 30 -i frames/frame_%04d.png -i audio.wav -c:v libx264 -pix_fmt yuv420p -crf 18 -c:a aac -b:a 192k -shortest final_video.mp4` |

All other user rules still apply: new story-specific environments and assets, fully 3D-shaded characters, burnt-in word-timed captions
(rendered in Blender as camera-parented text, `vidkit.captions`), background music + SFX, VO is the timing authority, QA before delivery.
The per-video code lives **only** in the user's video repo, not in this production repo. This repo keeps the reusable template and tools.

## Workflow
1. `bash tools/setup_env.sh`; analyse the VO as usual (`analysis/vo_analysis.json`, timing sheet), plan shots.
2. `bash tools/new_standalone_repo.sh OWNER/REPO` → working dir `/home/claude/video_repos/REPO` (template copied).
3. Music cue → `tools/make_music.py`; SFX list (json, seconds); then
   `python3 tools/make_standalone_audio.py DIR --vo VO --vo-analysis .../vo_analysis.json --music music.mp3 --sfx sfx.json`.
4. Write the story's `scene.py` with `vidkit` (environment builders, `Character`, `Camera.shot`, `captions`). Set caption `y` per shot so text never covers faces/hands/story object.
5. QA here (CPU, no GPU in this workspace): `TEST=1 FRAMES=a-b python3 scene.py` probe frames at the busiest moments + a few full-res frames; check characters,
   contacts, captions, lighting. Full-quality frames come from the user's GPU — ask for a few frames/MP4 if a check needs them.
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
8. **Captions are a post step**: render clean frames (template default), ship `captions.ass`, made by `tools/burn_captions.py --ass-only` with the
   house style. render.sh burns it in seconds. Caption centre 0.58–0.70 of the height (Shorts UI covers the bottom ~20 %). A caption change never
   needs a re-render; a clean MP4 from the user can be captioned with `tools/burn_captions.py VIDEO --script script.txt` (~1 min per minute of video).
