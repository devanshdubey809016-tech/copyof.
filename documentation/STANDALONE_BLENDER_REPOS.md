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
- **Voiceover rework on request**: when the user asks for a tighter/cinematic VO, cut pauses per gap (targets 0.12–0.30 s, longer only for a deliberate
  beat), then EQ + de-ess + compression + light saturation + short plate reverb, loudnorm -16 LUFS. Re-run `analyze_vo.py` on the NEW file for timings.
  We cannot re-voice: say so plainly; the processing keeps the same voice.
- **Keep every set within ±4096 m of the origin.** Sets at 10–15 km made 0.5 mm caption layers z-fight (float32 ulp ≈ 1–2 mm there).
- `Camera.shot`: the last key of a shot must sit on the frame BEFORE the next cut (fixed in vidkit); otherwise the camera drifts toward the next set.
- `show_ranges`/visibility keys must step only the `hide_render` curve (fixed); stepping all curves froze moving objects.
- `instance()` must un-hide copies of a `keep_out()` prototype (fixed).
- Template font `Montserrat-Bold.ttf` was really a variable *italic* file (rendered Thin Italic): replaced by static Poppins Bold (OFL).
- Portrait captions: sensor fit AUTO puts 36 mm on the height; captions use a text box (84 % width, 2 lines), size 0.027, outline layer 2 % deeper
  and scaled 2 % so it projects exactly under the fill.
- White flash card (camera-parented emission, behind the captions) at strength 2.6: partial values reveal the scene; 6 was solid white at 0.4.
- CPU checks: `PROBE=frames` stills (TEST=1, 8 spp) and `PREVIEW=workbench STEP=2` animatics; volumes are ~60 s/frame on CPU, so keep them out of animatics.
