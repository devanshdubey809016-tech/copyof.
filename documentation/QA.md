# QA gates (only these)

| When | Command | Pass |
|---|---|---|
| Before the long render (hardest 3-4 shots, 16 frames each) | `SPP=4 N=16 scripts/shots.py SID test`, `pipeline/deflicker.py`, `TH=14 qa/shimmer.py DIR` | shimmer < 4 % per test clip after deflicker, and the stills look right |
| Every rendered shot | `qa/qa_shot.py SID` | 0 dark frames, 0 frozen pairs, big jumps only where a cut/impact is intended; look at `qa/sheet_SID.jpg` |
| Every rendered shot | `qa/qa_scene.py $VIDEO_ROOT SID` | all PASS (below) |
| Delivery | `qa/qa_final.py $VIDEO_ROOT out/video.mp4` | all PASS, then look at every `qa/final/stills_*.jpg` |
| Delivery (retention) | look at frame 1 and the first 30 frames; watch the cut **muted** | frame 1 already in motion with the hook image; the story reads with no sound; the last shot hands back to the first when the script loops |

## qa_scene.py (runs on `renders/SID.blend`)
- **render**: 720x1280, 30 fps, fixed seed, no NOISE modifier on the camera (no shake), transparent bounces >= 64 with dust.
- **eyes**: per character sequence <= 12 % frames with closed eyes (blinks/winks only). Data: `meta.json["eyes"]`.
- **walk_dir**: a walking front-view character moving sideways on screen must look the way it moves (|look| >= 0.25, same sign
  as the screen motion). Toward/away walks use foot lifts and pass. Data: `meta.json["poses"]`.
- **grounded**: card feet within 0.10 m of the surface below (first/mid/last frame); riding/seated cards skipped; set the custom
  property `allow_air` on a card that really jumps.
- **inside**: animated meshes that actually move in the shot (doors, poles, props) have < 15 % of their vertices inside a static
  closed mesh (ray parity test) — catches gate leaves swinging into walls.
- **framing**: the opaque pixels of every character card (head, body, limbs, carried props) stay inside the frame on 6 sampled
  frames; an intentional crop sets the card property `allow_cut` = "feet" (bottom edge may cut) or "any".
- **continuity**: `data/continuity.json` — `attached` (child parented to the parent pattern and within 0.15 m of it, e.g. flags on
  poles) and `state` rules from a shot on (e.g. banners hidden from S13).

## qa_final.py (runs on the MP4)
format 1080x1920/30/H.264+AAC · frame count = VO length · VO untouched (hash + mix-bed-vo residual) · VO sync 0 +- 1 ms ·
loudness -20..-13 LUFS, peak <= -0.3 dBFS · no black frames / frozen runs >= 12 · shimmer < 2.5 % (TH 14) · every audio file
credit-free and listed in `data/audio_licences.json` · captions present · one still per shot written for the visual review.

## What the numbers mean
`qa/shimmer.py`: frame t+1 warped onto t with optical flow; only pixels where forward/backward flow agree and the residual is small
(same surface) count; the score is the % of those pixels changing > TH/255. Animation and occlusions drop out; what is left is
crawl/aliasing/denoiser noise on static surfaces. Measured: old Empty Fort army shot 8.7 %, after LOD 5.7 %, after deflicker 3.4 %;
reference video (Slow Eddie) 2.3 %.
