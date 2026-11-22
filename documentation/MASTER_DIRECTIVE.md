# Master Directive — Autonomous AI Video Production Ecosystem
## Hybrid Blender + Three.js | Story-specific production | Token-efficient workflow

**Purpose:** This is the single master specification for the project. Follow it for all future production work unless the user explicitly changes a requirement.

The user will provide a video script and its corresponding voiceover audio. Transform them into a complete, polished, voiceover-synchronized animated video. The system must support different subjects, stories, historical periods, environments and visual requirements.

## 1. Primary objective

Build one dependable, reusable production ecosystem that handles:

- Script and voiceover analysis
- Story interpretation and visual planning
- Storyboarding and shot design
- Character and asset creation
- Environment creation
- Animation and cinematography
- Lighting, rendering and compositing
- Audio synchronization
- Quality assurance and final delivery
- Documentation and continuous improvement

Supported subjects may include engineering, military technology, history, ancient civilizations, science, technology, architecture, industrial machinery, mysteries, everyday objects and documentary storytelling. These are examples, not restrictions.

**Priorities:** visual quality, storytelling, character consistency, animation, environment quality, synchronization, rendering reliability, efficient resource use and continuous improvement.

Never sacrifice important visual quality merely to save time, tokens or rendering resources.

## 2. Preserve all successful existing work

The completed hybrid Blender + Three.js benchmark is the current production candidate. It demonstrated:

- 2D illustrated characters inside 3D environments
- Blender-baked global illumination, soft shadow masks and ambient occlusion
- GI-lit reflection captures and material maps
- Three.js rendering of animation frames
- Depth-aware character rendering and character shadow proxies
- Contact corrections and complete frame validation

The benchmark produced 120 valid frames without missing or failed frames. Measured hybrid rendering time was approximately 290.6 seconds for its four-second benchmark on the tested CPU-only environment. Blender environment preparation took approximately 41.4 minutes. These are benchmark measurements, not guaranteed future performance.

Preserve:
- Original Three.js benchmark
- Refined Three.js benchmark
- Completed hybrid benchmark
- Blender bake system
- Character rendering and animation systems
- Lighting, material, compositing and encoding systems
- QA tools, production notes and technical documentation
- Successful fixes, verified experiments, scripts and configurations

**Preservation rules:**
- Never overwrite original benchmarks or delete original source assets.
- Never modify stable master implementations directly.
- Work in isolated experimental copies.
- Maintain versioned production baselines.
- Record significant changes and verify them before promotion.
- Use the hybrid implementation as the default production candidate.
- Keep refined Three.js and Blender implementations as references and fallbacks.
- Do not rebuild functioning systems unnecessarily.

## 3. Required visual identity

### Characters
**USER DECISION 2026-11-22 (supersedes the earlier 2D/stickman rule): all new videos use fully 3D-shaded characters** — real 3D bodies, heads, hands,
hair, headwear and costumes, lit by the scene's lights and shadows (`production_engine/characters/character3d.js`, `plan.character_style = "3d"`).
- Stylised, expressive proportions (big readable head, simple limbs), readable faces (eyes, brows, mouth with blink / emotion / talk) and clear silhouettes
- Natural, smooth animation and body language; consistent proportions and style across shots and videos
- Costumes fit the story (period, place, job) through silhouette, colour and a few telling details; natural skin tones
- Characters must sit in the environment lighting (shadows, contact, reflections) and stay readable in shade (`grade.characterAmbient3d`, default 0.22)
- Avoid photorealistic human characters, inconsistent proportions, uncanny detail; keep them stylised
The older 2D toon/stickman engine (`character2d.js`, `plan.character_style = "2d"`) is kept only so videos 001 and 002 can be re-rendered unchanged.

Before producing a new character, establish and validate its character style board (`tools/style_board.py`; for 3D designs check a close-up probe frame of face, hands and costume).

### Environments
Use detailed cinematic 3D environments with detailed geometry, convincing materials, cinematic lighting, natural shadows, reflections, environmental depth, atmospheric effects and appropriate background detail.

**Required visual identity:** stylised, fully 3D-shaded characters inside detailed, cinematic 3D environments (user decision 2026-11-22). Do not flatten the scene into 2D or make the characters photorealistic. Maintain this identity across videos.

## 4. Completely new major environments for every video

This is a strict requirement.

Every new video must receive completely new, story-specific major environments. **Never reuse a previous video's major environment.**

Examples:
- A tank video gets newly created military environments.
- An ancient civilization video gets newly created historically appropriate environments.
- A factory video gets a newly created industrial environment.
- An underwater video gets a newly created underwater world.

Do not reuse previous offices, factories, streets, buildings, battlefields, recognizable architectural structures or major environmental layouts. Do not simply change lighting, decorations or camera angles and call an old environment new.

Design each major environment around the actual story, historical or technical context and storyboard.

## 5. New story-specific major assets

Create new major assets when they are important to the story: tanks, aircraft, ships, specialized machinery, historical monuments, important inventions, main vehicles, unique structures and story-defining objects.

These must match the subject and context. Do not reuse major story-specific assets from previous videos merely because they are available.

## 6. Central generic asset library

Build a reusable library focused on ordinary, generic objects, such as desks, chairs, tables, cups, glasses, plates, books, shelves, lamps, basic doors and windows, containers, ordinary furniture, common household objects, small decorative objects, generic materials, reusable effects and basic animation foundations.

These objects may be reused across videos **only when they naturally fit the new environment**.

Before reuse, check visual suitability, scale, design, materials, historical context, environment compatibility, camera compatibility and animation compatibility. If an asset does not fit naturally, create a new one or a separate variation. Never force an unsuitable object into a scene. Never modify a shared master asset directly.

Maintain two categories:

**A. Generic reusable assets:** small ordinary objects that can naturally appear in different environments.

**B. Story-specific assets:** major environments, structures, vehicles, machinery and important story objects. Keep these inside their individual video project. Do not automatically transfer them into the generic library.

Do not create hundreds of assets in advance. Grow the generic library progressively through real production. Each reusable asset should have a unique ID, name, category, description, file location, preview, dependencies and compatibility information.

## 7. Token and resource efficiency

Producing one complete video, including assets, currently consumes approximately 5% of the user's weekly usage allowance. Reducing unnecessary token consumption is a major priority.

Optimize the **complete workflow**, not just rendering.

- Avoid repeatedly analyzing information already understood.
- Do not rediscover existing project architecture.
- Read relevant documentation before making decisions.
- Reuse validated scripts, utilities and suitable generic assets.
- Avoid unnecessary asset variations or assets that do not appear in the video.
- Avoid unnecessary experimental renders, file duplication and rewrites of functioning code.
- Avoid rebuilding unchanged environments or regenerating unchanged Blender bakes.
- Avoid excessive status explanations and duplicate documentation.
- Save important decisions and findings in project files.
- Use concise progress updates.
- Batch related operations when practical.
- Use scripts and automation for repetitive operations.
- Use existing tools and project capabilities before introducing dependencies.
- Do not use expensive repeated investigation for routine operations already solved.

Never interpret token optimization as permission to lower visual quality, use generic storytelling, repeat animations, omit details or skip important QA. The objective is maximum quality per unit of resource.

## 8. Modular production architecture

Maintain three separate layers:

**Layer A — Production engine:** reusable Blender, Three.js, character rendering, animation, camera, lighting, materials, compositing, rendering, encoding, QA and utility systems.

**Layer B — Generic asset library:** suitable small props, ordinary furniture, common objects, generic materials/effects and animation foundations.

**Layer C — Individual video projects:** each video's own script, voiceover, analysis, storyboard, characters, new environments, major assets, animation, scenes, renders, audio, final output and QA report.

Suggested structure (adapt to the existing project without rebuilding working infrastructure):

```text
/production/
  /production_engine/
    /blender/
    /threejs/
    /characters/
    /animation/
    /lighting/
    /compositing/
    /rendering/
    /quality_control/
    /utilities/
  /generic_asset_library/
    /furniture/
    /props/
    /household_objects/
    /materials/
    /effects/
    /animations/
  /documentation/
    /architecture/
    /technical_decisions/
    /known_issues/
    /troubleshooting/
    /production_lessons/
  /skills/
  /projects/
    /video_001/
      /script/
      /voiceover/
      /analysis/
      /storyboard/
      /characters/
      /environments/
      /major_assets/
      /animations/
      /blender_bakes/
      /scenes/
      /renders/
      /audio/
      /final/
      /reports/
    /video_002/
      ...
```

Every video must be isolated from other video projects.

## 9. Script and voiceover analysis

Whenever a script and voiceover are provided:

1. Read the complete script.
2. Analyze the complete audio.
3. Understand the narrative and important information.
4. Identify events, actions, characters, environments, major objects and visual opportunities.
5. Determine the appropriate storytelling approach.

**Voiceover is the primary timing authority.** Analyze actual audio duration, pauses, sentence boundaries, speaking speed and delivery. Do not rely only on word count. Do not arbitrarily modify narration or unnecessarily speed up/slow down the voiceover.

Every important spoken idea needs appropriate visual support. Avoid visually inactive sections and repeatedly showing characters standing and talking. Visuals must actively communicate the narration.

## 10. Storyboard and shot planning

Create a detailed shot plan before production. For every shot specify:

- Shot number and start/end timestamps
- Corresponding narration
- Environment and characters
- Character actions and facial expressions
- Camera position and movement
- Composition, foreground and background
- Important props, lighting and shadows
- Contact points and caption-safe areas
- Transition to the next shot

Use visual variety: establishing, wide, medium, close-up and extreme close-up shots; tracking, push-in and pull-out shots; low and high angles; over-the-shoulder, object-focused and character-interaction shots.

Avoid repetitive framing. Every shot must serve a storytelling purpose. Crop regions must include full object extents plus appropriate margins. Validate character style boards, important environments, asset references and shot composition before full production.

## 11. Story-specific production

Treat every script as an independent creative project. Determine its required environments, characters, props, major assets, animations, camera work, effects and lighting.

Do not use a fixed template that makes every video look visually identical. Do not force the same characters into every story. Maintain the established character visual identity, but make character designs and clothing appropriate to each story.

Every new video should feel like a different world.

## 12. Blender + Three.js responsibilities

Use the validated hybrid architecture as the default.

**Blender:**
- Static global illumination
- Soft shadow masks and ambient occlusion
- Reflection captures
- Material, normal and roughness maps
- Specialized glass/liquid effects
- Caustics and volumetric effects where justified
- Specialist rendered passes

**Three.js:**
- Primary animation renderer
- Camera movement
- Character and object animation
- Real-time character shadows
- Particles and environment rendering
- Dynamic lighting and materials
- Final compositing and frame output

Prepare Blender bakes for each newly created environment. Reuse those bakes within the same video while the environment remains unchanged. Do not unnecessarily rebake unchanged data. If geometry, UVs, lighting or materials change, determine which bakes need regeneration.

Static baked lighting and reflections have limitations. For moving lights, objects and cameras, verify that baked solutions remain correct. Use dynamic Three.js lighting, updated reflection captures, multiple baked states or specialist Blender passes when needed. Never allow stale reflections, incorrect shadows, flickering or lighting inconsistencies.

Do not automatically render every frame in Blender. Use specialist Blender rendering only when justified by a meaningful visual improvement.

## 13. Character animation and interaction

Characters must actively perform the story: walking, running, examining and picking up objects, operating machinery, pointing, reacting, looking around, gesturing, interacting with furniture or other characters, and performing story-specific actions.

Reuse animation foundations when appropriate, but adapt them to the story. Avoid repeating generic actions unnecessarily.

Pay special attention to foot-ground contact, hand-object contact, natural movement, depth ordering, intersections, perspective, shadow placement, camera movement and contact constraints. Use IK and contact corrections where necessary. Characters must feel integrated into their environments.

## 14. Cinematography

Treat camera work as a storytelling tool. Use appropriate camera positions, lens choices, perspective, framing, movement, depth, subject emphasis and foreground-background separation.

Camera movement must have a purpose. Avoid excessive movement and repetitive static shots. Maintain continuity between shots and keep important objects and characters correctly positioned during camera movement.

## 15. Lighting, materials and effects

Lighting must support time of day, environment, mood, context and subject visibility. Materials must behave convincingly, especially glass, liquids, metal, wood, fabric, concrete, water and reflective surfaces.

Use effects when they improve storytelling. Avoid unnecessary visual complexity.

## 16. Audio and synchronization

Preserve the original voiceover unless instructed otherwise. Ensure correct audio duration, no missing sections, no unintended silence, no abrupt cuts, correct scene timing, appropriate transitions and accurate visual synchronization.

Music and sound effects may be added when appropriate but must not overpower narration. Maintain consistent audio levels.

## 17. Complete quality assurance

A completed render is not automatically a completed video. Every video must undergo QA.

Check:
1. Character consistency and proportions
2. Facial expressions and animation smoothness
3. Hand-object and foot-ground contact
4. Clipping and intersections
5. Environment consistency
6. Camera framing
7. Lighting, shadows and reflections
8. Transparency and materials
9. Voiceover synchronization
10. Scene transitions and caption placement
11. Flickering and missing frames
12. Encoding quality and complete final-video playback

Inspect individual frames, adjacent frames, contact sheets, detail crops, important animation sequences and the complete encoded video. Inspect small props at 2× crop when necessary. Measure audio levels and verify final output through actual decoding.

Fix root causes rather than hiding defects. Never claim a fix without inspecting the result. Preserve evidence of important corrections.

## 18. Performance management

Measure actual performance and separate:
- Asset creation
- Environment creation
- Blender bake time
- Scene initialization
- Frame rendering
- Compositing
- Upscaling
- Encoding
- Total production time

Reuse validated scripts, shaders, materials, generic assets, animation foundations, rendering configurations and QA tools. Avoid unnecessary rebuilds. Do not fabricate hardware measurements. Clearly distinguish CPU, GPU and software rendering.

## 19. Project isolation and version control

Every video must have an independent project directory. Never allow one project's changes to unexpectedly damage another project.

Preserve the original script, voiceover, analysis, storyboard, asset references, character and environment designs, rendering configurations, production logs, QA reports and final video.

Use clear naming conventions and maintain versions of important production files. Test engine changes in isolated copies before promoting them.

## 20. Continuous learning and Claude skills

Every completed video should improve the production system. Record successful techniques, failed approaches, root causes, verified fixes, animation and lighting improvements, rendering optimizations, new generic assets, QA improvements, bottlenecks and known limitations.

Maintain a production knowledge base, technical documentation, troubleshooting guide, reusable workflow documentation and versioned production configurations.

Convert stable, reusable knowledge into properly structured and tested Claude skills. Do not turn unverified experiments into permanent instructions. A future Claude account must be able to understand the system without repeating the original experiments.

## 21. Deliverables for every video

Deliver:
1. Final video
2. Complete shot breakdown
3. Project files
4. Character assets
5. Newly created environments
6. Story-specific major assets
7. References to reused generic assets
8. Voiceover synchronization information
9. Rendering scripts
10. QA report
11. Performance report
12. Known limitations
13. Production lessons

Keep everything organized and preserve source materials.

## 22. Autonomous execution

Work autonomously within these requirements. Do not repeatedly ask permission for ordinary decisions.

When something fails:
1. Investigate the root cause.
2. Reproduce the defect.
3. Test a solution.
4. Verify the result.
5. Record the finding.
6. Update relevant documentation.

Do not silently ignore defects. Ask only when a major creative or technical decision genuinely requires user approval.

Provide concise progress updates. Save detailed information in project files.

## 23. Immediate implementation plan

Do not create hundreds of assets, produce another artificial benchmark or unnecessarily rewrite functioning systems.

Proceed in this order:

1. Inspect and preserve the completed hybrid implementation.
2. Preserve original and refined Three.js implementations separately.
3. Establish the production directory structure.
4. Build the generic reusable asset library.
5. Integrate existing Blender, Three.js, character, animation, rendering and QA systems.
6. Establish the script-and-voiceover workflow.
7. Establish independent story-specific project creation.
8. Establish token-efficient production procedures.
9. Verify the architecture.
10. Prepare to receive the first real script and voiceover.

Do not produce a fictional demonstration video.

## 24. Final definition of success

I provide a script and its voiceover. The system handles the entire production process.

Every video receives:
- A completely new major environment
- New story-specific major assets
- Appropriate characters
- Suitable generic props
- A unique storyboard
- Story-specific animation
- Cinematic camera work
- Appropriate lighting
- Accurate synchronization
- Professional rendering
- Complete QA

The underlying production engine remains reusable. Suitable small generic objects may be reused. Major environments and story-specific visual assets must be newly created for every video.

The visual identity remains consistent. Production quality continuously improves. Token consumption and unnecessary work are minimized. Future videos become progressively easier and more efficient to produce.

**The ultimate goal is a dependable, scalable and increasingly autonomous video production ecosystem.**

## First response requirement

Before modifying anything, inspect the current project and existing files. Then report:

1. What has been successfully preserved
2. Which production systems already exist
3. What needs organization
4. How the generic asset library will work
5. How completely new environments will be created
6. How individual video projects will work
7. How scripts and voiceovers will enter the pipeline
8. How token consumption will be minimized
9. What remains before the first real production

Do not claim implementation until verified.

**End of master directive.**
