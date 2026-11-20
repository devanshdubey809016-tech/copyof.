# QUALITY AND QA STANDARD

**These are outcome requirements. Claude chooses the best methods to
satisfy them.**

## Zero-tolerance delivery defects

The final video must not contain: - Misspellings, incorrect
dates/numbers/names, broken glyphs, clipped or unreadable text. -
Missing, duplicated, mistimed, orphaned, or contextually detached
text. - Broken, missing, duplicated, malformed, or visibly disconnected
character/object parts. - Unintentional object intersections, clipping,
merging, floating, penetration, or impossible placement. - Unexplained
continuity breaks, teleporting objects, sudden material/lighting
changes, or inconsistent character appearance. - Visible rendering
corruption, shader failures, flicker, unstable outlines, crawling
textures, shadow acne, z-fighting, temporal shimmer, frame tearing,
freezes, unintended black frames, or corrupted frames. - Unintended
camera clipping, poor framing, unsafe text placement, or important
action hidden by captions/effects. - Audio clipping, unintelligible
narration, accidental silence, sync errors, harsh level jumps, or
music/SFX masking speech. - Temporary debug elements, watermarks, test
assets, editor controls, or production artefacts.

A defect is not acceptable merely because it is brief or difficult to
notice on a small screen. Fix it or disclose the precise limitation and
obtain approval before final delivery.

## Visual quality

The finished video must look intentional and professionally art-directed
at full output resolution. Evaluate: - Composition, visual hierarchy,
silhouette readability, depth, materials, lighting, colour, atmosphere,
and visual consistency. - Character anatomy/design integrity, facial
readability, posing, movement, contact, and continuity. - Object
placement, scale, spacing, occlusion, collisions, and physical
plausibility. - Camera framing, motion smoothness, transitions, focus,
and the relationship between image and narration. - Text accuracy,
legibility, timing, hierarchy, and safe placement. - Temporal stability
across consecutive frames, not just the appearance of isolated stills.

Do not accept a technically valid file as proof of visual quality.

## Audio and synchronization

Narration must be clear and intelligible. Music and sound effects must
support the story without competing with speech. Match meaningful sound
effects to visible actions. Check the final encoded audio and video
together.

Voiceover timing must be checked against the actual audio. Automated
transcription or alignment can assist, but it must not be trusted
blindly, especially for long sentences, fast speech, names, numbers,
unusual pronunciations, pauses, or overlapping sounds. Correct errors
through the most reliable available method.

## Inspection standard

Use a layered QA approach suited to the project. It should combine
appropriate automated analysis with direct visual and auditory
inspection. Evolve or replace weak detection methods when better methods
are available.

At minimum, the completed work must receive: 1. Technical inspection of
the final encoded file: resolution, frame rate, duration, frame
integrity, audio stream, encoding, and synchronization. 2. Visual
inspection of the complete video, not only selected stills. 3. Audio
inspection of the complete final mix. 4. Focused inspection of high-risk
moments: text, fast motion, transitions, close interactions, crowds,
complex geometry, effects, and scene changes. 5. Temporal inspection
across consecutive frames for flicker, jitter, instability, clipping,
and continuity problems. 6. A final check that every important on-screen
word and visual effect is correct and fully visible.

Contact sheets and key stills are useful for composition and placement
checks, but cannot prove motion quality. Automated detectors are useful
for finding likely defects, but a clean detector result does not prove
the absence of defects. Use multiple complementary checks and inspect
detected anomalies at adequate resolution.

## Final acceptance

Do not deliver until all critical and major defects are fixed. Minor
defects should also be fixed wherever practical. Any remaining exception
must be clearly described and approved by the user.

The QA report must state: - What was actually checked. - The measured
output properties. - What passed and what failed. - What was
corrected. - Any remaining limitation or unverified item. - Whether the
final file is ready for publication.

Never claim full inspection, perfect quality, GPU use, successful
alignment, or a passed test unless supported by actual evidence.


## Cinematic and scene-specific quality checks

Inspect environments for meaningful depth and specificity. Main structures, hero objects, terrain, and props should have coherent construction and material cues rather than generic placeholder geometry. Use foreground depth and layered composition when they benefit the shot. Check detail density against the frame: richly developed worlds should still have a clear focal point and readable negative space; clutter is not quality.

Review camera work for intention and variety. Verify that framing, lens choice, camera height, angle, movement, pacing, and transitions serve the narration and action. Inspect moving shots in motion for ease, acceleration, settling, and subject readability. Avoid repetitive camera moves across scenes or videos.

For characters and interactions, inspect silhouette, pose, expression, view orientation, hand/prop contact, foot placement, body-to-environment relationships, and consistency across angles and consecutive shots. Verify that character movement and object movement have understandable causes and consequences. If a character is interacting with an object, inspect the contact and action—not only the final pose.

Use reference comparisons when available to identify concrete quality gaps. Compare similar shot types, not unrelated frames, and use the result as a diagnostic—not as a license to copy.


## Originality and repeatability checks

Verify that characters are original to this production and were not derived from the supplied character-view or character-sheet packages. Verify multi-angle identity consistency for the production's own characters. Check each video for over-reuse of environments, layouts, colour treatments, camera moves, transitions, and shot compositions from previous videos. Reuse of technical systems is encouraged; repetitive visual output is not.


## Clothing and costume QA

Inspect important clothing in motion and in final lighting/camera angles. Check layer order, wearable logic, silhouette, fabric/material identity, fold and motion behavior, accessory attachments, and continuity. Detect or visually correct clipping through body/props, intersecting layers, floating accessories, missing geometry, texture stretching, jitter, popping, and unstable folds. Verify details remain readable at final output resolution and do not distract from the subject. Use reliable checks suited to the chosen implementation; no fixed tool is required.
