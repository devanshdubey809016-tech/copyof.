# Standalone video repo (Blender + Cycles only)

Everything needed to render this video on your own GPU machine. No Three.js, no browser.

## Run (over SSH)
```bash
git clone <this repo> && cd <repo>
tmux new -s render            # or: nohup bash render.sh > render.log 2>&1 &
bash render.sh                # -> final_video.mp4
```
Needs: Blender 5.2 LTS (`blender` on PATH, or `BLENDER=/path/to/blender bash render.sh`), FFmpeg, an NVIDIA GPU + driver.

## What happens
1. `mkdir -p frames`
2. `blender -b -P scene.py` builds the whole scene (environment, lights, procedural materials, characters, animation, camera) — a clean video, no captions
   and renders 1080x1920 (vertical 9:16 Shorts), 30 fps PNG frames to `./frames/frame_####.png` with Cycles on the GPU.
   The log prints the device: `GPU RENDERING: Cycles OPTIX on: NVIDIA GeForce RTX 5070 Ti` (falls back to CUDA, then CPU with a warning). Denoising is on.
3. Checks that frames and `audio.wav` exist, then FFmpeg muxes them into `final_video.mp4`.

`audio.wav` already contains the voiceover, the mood-changing score, scene ambience and sound effects, timed to the video (its length sets the
video length). `data/moods.json` lists the story's mood segments; scene.py uses the same file to grade each scene (fight = tense look, etc.).

## Options
| env | effect |
|---|---|
| `TEST=1` | quarter resolution, 16 samples — fast preview |
| `SAMPLES=n` | Cycles samples (default 128, adaptive + denoise) |
| `FRAMES=a-b` | render only frames a..b |
| `RES_PCT=n` / `STEP=n` | resolution % / every n-th frame |
| `BUILD_ONLY=1` | save `scene.blend` (to inspect in the Blender UI) instead of rendering |

The render is **resumable**: if it stops, run `bash render.sh` again and finished frames are kept.

## Files
- `scene.py` — this video's scene (story-specific)
- `vidkit.py` — shared building blocks (GPU setup, render settings, generated textures, PBR materials, detail kit: furniture/props/rain/dust/light shafts, characters, camera)
- `audio.wav`, `data/mouth.json` (lip-sync levels), `fonts/` (only used if captions are requested)
