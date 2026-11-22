# Production Guide (read this first)

The binding requirements are in `MASTER_DIRECTIVE.md`. This guide is the working procedure. Quality comes first; token efficiency
comes from **not rediscovering things**. Read only what the current step needs:

| Need | Read |
|---|---|
| Where a video stands | `projects/<video>/STATUS.md` |
| Shot file fields | `architecture/SHOT_FORMAT.md` |
| Character designs / actions | `architecture/CHARACTER_SYSTEM.md` |
| Building + baking environments | `architecture/ENVIRONMENT_PIPELINE.md` |
| Engine internals | `architecture/ENGINE.md` |
| Something broke | `troubleshooting/TROUBLESHOOTING.md`, `known_issues/KNOWN_ISSUES.md` |
| Why things are the way they are | `technical_decisions/`, `production_lessons/LESSONS.md` |

## Setup (new session / new machine)
```bash
git clone <repo> production && cd production
(cd production_engine/threejs && npm ci)            # three 0.170.0
pip install --break-system-packages bpy==5.3.* faster-whisper playwright psutil opencv-python-headless pillow OpenEXR
python3 -m playwright install chromium               # or use system Chrome (render_shot.py prefers /usr/bin/google-chrome)
```
Rendering uses headless Chrome WebGL2. Without a GPU it is SwiftShader (software, CPU); `render_shot.py --gpu` on a GPU machine.
Report which one was used (`renders/<shot>/init.json → gl.renderer`). Never invent GPU numbers.

## The pipeline for one video
1. **Intake**: `python3 tools/new_project.py "Title" --script S --voiceover V`, then
   `python3 production_engine/audio/analyze_vo.py projects/video_NNN` → read `analysis/timing_sheet.md` (not the raw JSON).
   The voiceover is the timing authority; never edit or re-time the narration.
2. **Story & visual plan** (`storyboard/visual_plan.md`): worlds (all major environments NEW for this video), characters and
   costumes appropriate to the story, major story assets (new), look per sequence (time of day, palette, mood), generic props
   to reuse (`python3 tools/library.py search ...`, check scale/era/style fit; otherwise create new).
3. **Shot plan**: `storyboard/shots.json` (machine) + `storyboard/shot_breakdown.md` (human: shot, start–end, narration, framing,
   action, expression, camera, props, lighting, contacts, caption-safe area, transition). Shot boundaries come from the VO
   sentence / pause timings; every spoken idea has visual support; vary shot sizes, angles and movement with purpose.
   Shots tile the timeline exactly; the last shot ends at VO end + a short hold.
4. **Characters**: write `characters/<id>.json`, render a style board (`python3 tools/style_board.py projects/video_NNN <id>`),
   inspect it, fix, then lock the design for the whole video.
5. **Environments**: `environments/<env>/build_env.py` with envkit (new for this video), `python3 <build_env.py>`, then bake
   stage by stage (each call < 10 min):
   `python3 production_engine/blender/bake_env.py projects/video_NNN/environments/<env> --quality draft --stage prepare|bakes|export|pano|visvol`
   Before any bake: `python3 production_engine/quality_control/coplanar_check.py projects/video_NNN/environments/<env>` (fix every
   visible same-facing coplanar overlap — they flicker in Three.js).
   Draft quality while composing, `--quality final` once the layout is locked. Validate with probe frames (step 6) before final.
6. **Probe frames** before full renders: `render_shot.py PROJECT SHOT --frames 0,40,80` and look at them (composition, contacts,
   lighting, readability). Fix, then render.
7. **Render**: `python3 production_engine/rendering/render_shot.py projects/video_NNN s05 --budget 560` (resumable; repeat until
   `missing: 0`). Dissolve into the next shot needs `--tail N` on this shot.
7b. **Music + SFX (mandatory)**: (a) from `analysis/timing_sheet.md` write `projects/video_NNN/audio/music_cue.json` — one section per story beat
    on the bar grid (mood, chords, layers, a short hand-written melody; keep the music sparse where the voice carries a key line, e.g. a quoted
    sentence), then `python3 tools/make_music.py projects/video_NNN/audio/music_cue.json projects/video_NNN/audio/music.mp3` (mastered to -28 LUFS,
    ~12 dB under the voice; check the printed LUFS/peak and the per-second level). Set `"music": {"file": "audio/music.mp3"}` in shots.json.
    (b) add `"sfx": [{"f": frame_in_shot, "kind": "click", "gain_db": -8}]` to shots at each visible action (press, tape, door, footstep…);
    kinds: `python3 production_engine/audio/sfx_synth.py --list`. Keep SFX below the narration (-6…-14 dB); never on top of key words.
8. **Assemble** (captions are burnt in by default — mandatory; per-shot `caption.y` = vertical centre as a fraction of the frame height,
   placed away from faces/hands/story objects): `python3 production_engine/rendering/assemble.py projects/video_NNN --name final` (refuses missing frames;
   upscales with Lanczos, H.264 CRF 18, AAC voiceover).
9. **QA**: `python3 production_engine/quality_control/qa_video.py projects/video_NNN`, then the visual review: contact sheet,
   per-shot first/mid/last images, 2× crops of small props and contacts, adjacent frames around every warning, the full
   decoded video. Fix root causes and re-render only the affected shots.
10. **Report & learn**: `reports/` (QA, performance, limitations, lessons). Append lessons to `production_lessons/LESSONS.md`,
    promote genuinely generic new objects to the library (`tools/library.py add-asset`), update STATUS.md, commit.

## Time and tool limits
A single tool call must finish within ~10 minutes and background jobs die when a reply ends. Therefore every long operation
is resumable and run in chunks: bakes per stage (`--stage bake:indirect,ao`), renders with `--budget 560`.
CPU-only reference speeds (2 cores, SwiftShader): ~1.7–2.3 s per 720×1280 frame; draft bakes of a small room ≈ 1.5 min;
final bakes of an office-sized room ≈ 35–45 min (run pass by pass).

## Token rules
- Start from STATUS.md + this guide; do not re-read engine source unless changing it.
- Use the summaries the tools print (timing sheet, QA_SUMMARY.md, perf.jsonl) instead of raw logs.
- Batch independent commands; do not re-render or re-bake unchanged work (caches are content-hashed).
- Short progress updates; decisions go into STATUS.md / docs.
- Never trade away visual quality, QA or story clarity for tokens.

## Quality gates (a video is not done until all pass)
Character consistency and proportions · expressive faces · hand/object and foot/ground contact · no clipping (QA audit = 0 or
justified) · environment consistency across shots · framing with full object extents and margins · lighting / shadows /
reflections free of leaks and stale reflections · glass and liquids read correctly · VO sync (cuts on sentence boundaries,
action matches the words) · transitions and caption-safe areas · no flicker / missing / black frames · encoded file decoded
and played back end to end.
