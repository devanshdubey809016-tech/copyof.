# Binding user rules (newest first)

Every rule here came from the user. If a rule below conflicts with anything else in the repo, this file wins.

## Style and look
- **Character accessories are 2D too (2026-12-06).** **Everything a character wears, carries or has is part of the 2D drawing** — crown, beard, hair, hat, helmet, armor, robe, weapon, fan, scroll, bandage, jewellery. Draw it in `pipeline/chars.py` (new `hat`/`beard`/`extras` style or `draw_prop`); never search the `3d` connector for it. The `3d` connector is ONLY for the world: buildings, terrain, furniture, set props standing in the scene, textures, HDRIs.
- **A-to-Z copy of the reference style for every topic (2026-12-06).** Characters are 2D drawings on cards — never 3D rigged or
  library characters.
- **Style lock (2026-12-05):** 2D cut-out characters (Skia-drawn, flat colours, ink outlines, round heads) on camera-facing
  cards inside a detailed, physically lit 3D world (Blender Cycles). Reference: the 9 reference videos + the "Style Bible" doc;
  implementation: `projects/video_004`. Target "exactly the same visuals" as the references, absolute top-tier quality.
- **No flicker (2026-12-05):** no shimmering walls, ground, mountains, dust or long-shot crowds. Use the anti-flicker kit
  (STYLE.md "Image stability") and pass the shimmer gate (QA.md).
- **Eyes open (2026-12-05):** characters keep their eyes open while walking, standing and talking. Closed eyes only as a
  2-3 frame blink or a deliberate wink. No sleepy / squinting default faces.
- **Walk the way you face (2026-12-05):** a walking character faces its direction of travel. Toward / away from camera = front /
  back view with alternating foot lifts; sideways = face turned to the travel side. Never "moonwalk", never walk backwards.
  Feet land on stairs/terrain (stair climbs step tread by tread).
- **Physical continuity (2026-12-05):** objects stay attached and stay in the state the story left them: flags fixed to their
  poles; banners taken down stay down in every later shot; opened gates stay visible (no leaves vanishing into walls).
- **Dust and smoke read as billowing clouds (2026-12-05):** never a flat textured wall/plane.
- **No camera shake** (2026-11-29). Intensity comes from cutting, lens, staging and grade.
- **Nothing floating, nothing inside anything** (2026-11-28/30): characters, props, walls, floors, each other.
- **Fresh environments and story-specific assets for every video** (2026-11-22). Small generic props may be reused only if
  they fit the era/scale. Assets come from the connected 3D library (`3d` connector) — prefer CC0.

## Sound
- **The voiceover is the timing authority and is never altered** (no EQ, compression, limiting, pause cuts or effects).
- **Background music AND sound effects in every video**, changing with each scene's mood.
- **Credit-free audio only (2026-12-05):** music and SFX must be public domain / CC0 or synthesised by Claude. Nothing that needs
  an attribution (no CC-BY, no Incompetech, no "royalty free with credit"). Every audio file is listed in the project's
  `data/audio_licences.json`; QA fails on anything else.

## Captions
- Captions burnt in like the references (1-2 words, bold, centred, pop-in), never covering faces or key information.

## Rendering and delivery
- Render in this sandbox at **720x1280, upscale to 1080x1920 (Lanczos)**; the user asks for native 1080p if needed.
  Total render time for a video <= 15 h. Report measured numbers only and say it was CPU.
- Deliver the MP4 file itself. A finished render is not a finished video: look at the stills and run the final QA first.
- Keep messages short. For video work: no long reports, no step-by-step updates.
- **Never commit, push or write memory unless the user says so** (2026-12-02). Repo changes go on a branch + PR.
