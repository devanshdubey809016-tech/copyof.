# Pure Blender + Cycles benchmark (quality reference for every standalone video)
`blender_test_1080p.mp4` — Victorian detective office, 4 s, 120 frames, Cycles CPU 16 spp + OIDN (albedo/normal guides), 720x1280 upscaled to 1080x1920.
Scene source: `gen_scene.py` (geometry, 11 textures, animation, lights; shared with the Three.js run), `render_blender.py` (Cycles setup),
`post_blender.py` (denoise + AgX tone map). Full measurements: `benchmark_report.md`. `frame_060.jpg` = frame 60 for side-by-side look checks.
What makes it read as detailed: 257 objects / 21k triangles, patterned wallpaper + rug + wood textures, readable newspaper, clock face, glass
decanter with whiskey, green banker's lamp, rain behind the panes, dust in a moon beam, dark moody contrast with warm/cool practicals.
Frozen reference: do not edit. The standalone template must stay at or above this density ("Detail standard" in STANDALONE_BLENDER_REPOS.md).
