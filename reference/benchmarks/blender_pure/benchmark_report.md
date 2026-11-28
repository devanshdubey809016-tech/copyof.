# Blender vs Three.js rendering benchmark: Victorian detective office, 4 s

## Setup (same for both pipelines)
- **Hardware:** 2 CPU cores, about 7.6 GB RAM, **no GPU**. Both engines ran entirely on the CPU:
  - Blender: Cycles on the CPU.
  - Three.js: headless Chrome using WebGL 2 through SwiftShader, a software (CPU) implementation of the graphics API.
- **One shared scene source:** `shared/gen_scene.py` generates everything both engines load:
  - geometry: 257 objects, 21,042 triangles;
  - 11 textures, including the clock numerals, the lettered door glass and the newspaper text;
  - per-frame character and clock-hand transforms, and the camera path;
  - lights, plus the rain and dust particle seeds and formulas.
- **Equivalent features in both engines:**
  - **Toon character:** 3 flat bands from the same key-light direction (node setup in Blender, shader in Three.js).
  - **Outlines:** the same pre-inflated "hull" mesh, drawn black on its back faces.
  - **Tone curve:** the identical AgX curve (exact port of Three.js r170) and sRGB output.
  - **Light units:** watts ÷ 4π in both. No per-engine brightness tuning.
- **Output:** 120 frames at 30 fps, rendered at 720×1280. Both were upscaled with the same ffmpeg Lanczos command to 1080×1920, then encoded with libx264 (CRF 18, medium preset, yuv420p).
- **Engine settings:**
  - Blender: Cycles, 16 samples with adaptive sampling (threshold 0.01), default bounces, CPU. Denoised as a separate stage with OpenImageDenoise 2.5 (the library Blender itself ships), guided by colour and normal passes.
  - Three.js: r170, 4× MSAA anti-aliasing, PCF soft shadow maps (2048 px spot, 1024 px point), physical transmission for glass, a static cube-map capture at start-up for reflections, AgX tone mapping.

## Performance (wall-clock, measured)
| Stage | Blender (Cycles) | Three.js (SwiftShader) |
|---|---|---|
| 1. Scene initialisation | 0.71 s (in-script build) | 7.42 s (browser launch, loading, shader compile, reflection capture) |
| 2. Frame rendering, 120 frames | 3,880 s total; render stage wall time 3,883.6 s | 232 s total; render stage wall time 246.2 s (includes initialisation) |
| Average / median per frame | 32.34 s / 32.29 s | 1.93 s / 1.93 s |
| Slowest / fastest frame | 36.56 s (frame 118) / frame 92 | 2.32 s (frame 6) / frame 56 |
| Frame output (write / read-back) | 0.89 s total EXR write | 3.16 s read-back + PNG encode, 3.37 s transfer + write |
| 3. Denoise / post-processing | 43.3 s stage total (OIDN 13.9 s, EXR read about 17 s, tone map + PNG about 12 s) | Tone mapping happens inside the render, so no separate stage |
| 4. Upscaling | 6.3 s | 7.3 s |
| 5. Video encoding | 3.0 s | 3.0 s |
| **Total execution** | **3,936.2 s (65.6 min)** | **256.5 s (4.3 min)** |
| Whole pipeline per frame | 32.8 s | 2.14 s |
| CPU utilisation (render stage) | 98.9% of 2 cores | 94.5% of 2 cores |
| Peak RAM | 615 MB (render stage) | 1,351 MB (sum of every Chrome process's own memory figure; this overcounts shared memory) |
| Missing or failed frames | 0 (120 EXR, 120 PNG, 120 upscaled, video has 120 frames, 4.000 s) | 0 (120 PNG, 120 upscaled, video has 120 frames, 4.000 s) |

Speed result: **Three.js was about 15× faster overall, and about 17× faster per rendered frame.**

## Visual validation
Inspected on the 1080p outputs. See `compare/frame_*.jpg` and `compare/detail_crops.jpg`.

| Check | Blender | Three.js |
|---|---|---|
| Character outlines | Clean, even line | Clean, even line; no visible difference |
| Toon bands | 3 bands, crisp | Identical banding |
| Clock numerals and ticks | Readable; slightly softened by the glass dome and the denoiser | Readable and slightly crisper |
| Newspaper / door text | Readable | Readable |
| Fine textures (wallpaper, wood, rug) | Present; slightly softened by denoising | Present and crisper, with anisotropic filtering |
| Glass and metal | Convincing: amber whiskey visible through the decanter and tumblers, refraction, accurate reflections | **Weak:** the decanter and tumblers are nearly invisible and the whiskey inside doesn't show (transmission can't see through other transmissive objects); metal reflects a static cube map |
| Shadows | Soft, physically correct contact shadows plus bounced light; lamp shade correctly green | Harder shadow-map shadows; **light leaks through the thin lamp shade**, so it renders white, and leaks around the shoes; no bounced light, so more contrast and a strong lamp hotspot |
| Rain and dust | Rain seen through the glass, dust in the moon beam | Present. The rain had to be drawn opaque, because Three.js transmission ignores transparent objects behind glass |
| Upscaling artifacts | No visible ringing (same Lanczos for both) | Same |
| Frame-to-frame flicker (temporal residual in a particle-free floor region; lower = steadier) | 1.41 (high-frequency part 0.51) | 1.39 (high-frequency part 0.66) |
| Animation consistency | Identical timing and poses (same transform data) | Identical |

## Failures and issues fixed during setup
- **Three.js:** the first toon shader failed to compile because some shader code was duplicated. Fixed before the measured run.
- **Blender 5:** the EXR output settings changed in this version, and the denoising guide passes are only written to multi-part EXR files. I adapted the script; the guides used are the colour and normal passes.
- The measured runs had no failures.

## Notes
- Neither engine had a GPU. With a GPU, Three.js would likely be real-time, and Cycles (CUDA/OptiX) about 10–30× faster. Neither was tested here.
- Blender's quality is mainly limited by the sample count (16) plus denoising. Three.js quality is limited by rasterisation: transmission, shadow-map leaks and the lack of bounced light.
