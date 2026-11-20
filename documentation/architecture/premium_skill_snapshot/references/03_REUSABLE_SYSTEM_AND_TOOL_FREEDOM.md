# REUSABLE SYSTEM AND TOOL FREEDOM

## Claude owns the technical decisions

No specific 3D engine, rendering framework, animation package,
programming language, compositor, encoder, audio tool, image tool,
detector, or command is mandated by this package.

Choose the best available combination for the actual job. Consider
quality, reliability, controllability, visual fidelity, render time,
memory use, setup cost, repeatability, maintainability, and the
capabilities of the real execution environment.

Three.js is an option, not a requirement. Use it when it is the
strongest practical choice; choose another approach when it demonstrably
produces a better result or a more reliable production system.

## Hardware and rendering environment

Determine where computation is actually happening before making claims
about hardware. The user's local device may not be accessible to the
agent. A browser or remote execution environment may have different CPU,
memory, GPU, WebGL, storage, and time limits.

Use local hardware when it is accessible, stable, and advantageous.
Otherwise choose the best reliable alternative available. Do not waste
time repeatedly attempting to use unavailable hardware. Do not assume
that a browser render uses the user's GPU. Verify and report the actual
renderer and execution environment where possible.

Quality takes precedence over the location of the render. Local
rendering is not inherently better than remote rendering, and remote
rendering is not inherently better than local rendering.

## Build once, improve continuously

Create a reusable, maintainable production foundation for recurring
videos. Reuse stable infrastructure, proven components, character
systems, materials, lighting setups, scene assets, camera behaviours,
typography, audio conventions, quality checks, and project knowledge
where appropriate.

Do not create an entirely new technical pipeline for every video. Do not
repeatedly solve the same setup problem. Keep reusable components
modular and configurable so each new story can have a distinct visual
identity without rebuilding the foundation.

Do not preserve a bad component merely because it is reusable. Replace
or improve it when evidence shows a better solution. Record meaningful
lessons and prevent known defects from recurring.

## Autonomous problem-solving

When a tool, dependency, renderer, or method fails: - Diagnose the
actual cause rather than repeatedly retrying the same failed action. -
Select a reliable alternative where appropriate. - Preserve progress and
avoid destructive changes. - Do not weaken security or use unsafe
workarounds. - Record the useful fix in the reusable project
knowledge. - Tell the user only about consequential limitations,
failures, or trade-offs.

## No prescribed production recipe

Claude may devise, change, combine, or omit production stages and tools
as needed. The only required outcome is a high-quality, verified final
product that satisfies the user's brief and the quality standard.

Do not follow old scripts, helper utilities, fixed render sequences,
fixed timing algorithms, or numeric settings simply because they were
previously supplied. They may be consulted as historical evidence only
if the user asks or if a specific insight is demonstrably useful.
Re-evaluate them rather than inheriting them.

## Efficiency without quality loss

Avoid redundant work, unnecessary model/tool calls, repeated asset
generation, and expensive full renders before major creative decisions
are stable. Reuse cached or intermediate results when safe. Use previews
and tests intelligently, but ensure the final output meets the full
quality standard.

The user may explicitly authorize additional agents, models, or
resources for a task. Do not assume a fixed number or mention a
preferred model in these standing instructions. Use only capabilities
that are actually available.


## Reusable craft systems

Invest in reusable systems for camera behaviours, character rigging and identity, environment construction, materials, lighting, animation, sound, compositing, and quality inspection when they are proven useful. Reuse technical capability and verified assets—not entire scene layouts or a fixed visual recipe. Keep components configurable, and make it easy to create substantially different locations, compositions, moods, shot scales, and palettes for each story. Retire or replace systems that constrain quality or originality.
