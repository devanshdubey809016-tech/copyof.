# video_003 — QA report and known limitations

Final: `final/video_003_1904_marathon.mp4` (1080×1920, 30 fps, 1426 frames, 47.53 s, H.264 CRF 18 + AAC voiceover, captions burnt in).
Automated QA (`reports/qa/QA_SUMMARY.md`): **no problems**; decoded end to end, 0 black / frozen frames.

## Warnings — reviewed
| warning | verdict |
|---|---|
| audio true peak +3.0 dBTP | the supplied voiceover itself peaks at +3.4 dBTP; VO is never altered (directive). Flag to the user if platforms clip it. |
| temporal outliers 119–120, 1319 | intended: the car whips past the lens (s01 end) and the punch-in on the strychnine vial (s17) |
| stance-foot "slide" for lorz / driver in s01, s04, s09–s12 | seated passengers travel with the moving car (feet on the car floor) — expected |
| s06 carvajal × boulder (≤ 11.5 cm) | the boulder collider is its bounding box; he sits on the rock and his shins hang in front of it — no visible intersection |
| s14 official × judges' deck | **fixed**: he stood inside the deck; moved beside it and re-rendered s14 only |

## Visual review (contact sheets of probes, per-shot frames, decoded-video sheet at 1.5 fps)
Fixed before final renders: farm far hill enclosing the set (black frames), water table inside the fence, WATER sign out of frame,
banner title overflowing its cloth, hands-on-knees (reach2 needs explicit bend), runner drinking with his back to camera, trainer hiding
Hicks (staggered), floating brandy bottle (snap attach + shared hand-over point), vial label turned to camera, s15 restaged so Lorz faces
the camera with the officials behind him. Captions placed per shot (top in s05/s06/s11/s14 where the action is low).

## Known limitations
- Trees are stylised clustered lobes (no leaf cards); far farmsteads are simple blocks.
- The STRYCHNINE label is legible as a poison label (skull) in the close-up; the word itself is small at 1080p.
- Dogs (new engine creature) have no contact audit; their feet are planted by the gait, not IK on uneven ground (ground is flat here).
- The 2D crowd in the grandstand is small in frame; the grandstand interior is dark under its roof (physically lit).
- Rendering was software (SwiftShader, 2 CPU cores): 14 241 s render, 3 293 s final bakes (plus draft iterations).
- No generic assets promoted to the library: every prop here is period/story-specific (1904 tin cups, barrel, car, banner).

## Revision 1 (2026-11-22, user review)
- "Trees are broken": overlapping canopy lobes left creases/dark seams → canopies and tree lines fused with `nature._organic`
  (voxel remesh + smooth). All three envs rebuilt + final-baked, all 17 shots re-rendered.
- "Glass went in the air" (s05 ~15 s): the tin cup was attached with `orient='upright'` and kept the hand→cup gap → now `snap`
  attach, held at the mouth. QA after revision: no problems; renders 11 168 s + final bakes 4 989 s (software, SwiftShader).
