# Review of the delivered render: "Two Suns" (devanshdubey809016-tech/cloud, 2026-11-28)

The user's final render (Blender 5.2, Cycles OPTIX on an RTX 5070 Ti, 1590 frames in 3.54 h) was reviewed frame by frame
(5 fps contact sheets, plus full-resolution frames at each problem moment). Every problem below is a **rule for the next video**.
`STANDALONE_BLENDER_REPOS.md` → "Pre-render gate" turns them into a checklist that must pass before delivery.

## A. Bodies going through furniture, props and each other
| # | where | what the viewer sees | cause | rule |
|---|---|---|---|---|
| A1 | s30 (52 s) | Old Tsutomu sits **inside the veranda board**: the plank cuts through his hips, his shins hang through it | root placed mid-platform (y 1.05; front edge at 0.55); seat height taken from a formula, never checked | **Seat solve**: back of thighs on the seat top, knees ≥ 5 cm past the front edge, feet on the floor (or hanging clear). Check every seated pose with a side-view probe **and** the automatic overlap test (`tools/overlap_check` idea: BVH overlap of character meshes vs furniture at keyed frames) |
| A2 | s02, s18 train | Right hand sinks into the seat cushion; forearms float; big mitten hands with stick thumbs in close-up | hands left at pose defaults, no contact targets; close-up shows the simplified hand | Hands always **rest on something** (thigh, knee, sill, desk) or hang clear: keyed contact targets. Close-ups need real hands (fingers) |
| A3 | s15 wrap | Forearms pass through each other; the "gauze" is a rigid white plank | crossed-arm pose not checked; cloth modelled as a box | No intersecting limbs in any held pose. Cloth = thin bent strip (curve + bevel, with sag), never a box |
| A4 | s20, s24, s27 | Gauze rings cross **over the eyes** and float off the skull (reads as a blindfold) | tori placed by guesswork, tilted 14° | Head accessories follow the skull surface (shrinkwrap/offset), stay **above the brow line**; check front + profile close-up |
| A5 | s28 dive | He jumps straight **up** with arms raised (reads as cheering), then pops onto the floor, away from camera | 3 root keys, Euler blend, no in-betweens | Big actions need key poses: anticipation → lunge → contact → settle, ≥ 8 frames, arc toward/across camera. Check with a STEP=1 animatic of the action |
| A6 | s09 throw | The thrown body is tiny, far away, airborne for 0.6 s, lands among plants | wide lens, no follow | The action that the line names must fill ≥ 25 % of the frame height |

## B. Light, flash, blast, volumes
| # | where | what the viewer sees | cause | rule |
|---|---|---|---|---|
| B1 | s08 13.4–16.2 | "White and **hard**" became 2.6 s of **milky fog**: everything evenly white, no shadows, face unreadable | world strength ×7 + white overlay card fading over 1.2 s + white shirt/skin; AgX compresses it all to pale grey | Flash = **2–4 frames** of full white, then a **hard key** from the fireball direction (small angle, strong) with deep shadows; do NOT boost the world; exposure keyed down; overlay ≤ 0.3 s |
| B2 | 16.2–16.6 | White fog, then a **near-black brown frame** | the camera was inside the dust-wall volume | Volumes must never contain the camera (check volume bbox vs camera per frame); a dust front passes **in front of** the camera |
| B3 | s09 blast | Weak blast: houses intact and still, plants upright, no shockwave, no heat light, no shake | only debris + one volume | An explosion beat shows ≥ 3 reactions in the character's shot: a dust/shock front, things flung, foliage/cloth bending, a flare with falloff, camera shake |
| B4 | s01, s13, s14 | Mushroom cloud looks like a glowing lamp/UFO: soft blobs, a bright orb under the cap, hardly grows | emission on the cap core; low noise detail; growth spread over 8 s | Emission only low in the stem/base; the cap is **lit**, with crisp billows (detail ≥ 8, higher density contrast); visible rise in every shot; compare with reference photos |
| B5 | s29–s30 47.8–51.6 | **~3.7 s of white / washed frames** (white 1.2 s, washed 1.4 s, white 0.8 s, fade) | long whiteout plus a fade into the last shot | Full white ≤ 0.4 s per beat; never > 0.8 s of washed frames in a row (Shorts retention) |
| B6 | s10–s15 | Field shots flat and slow (11–23 s/frame vs 2–9 elsewhere) | one field-wide haze volume | No scene-wide volumes; local volumes only where the camera sees them |

## C. Composition, assets, design
| # | where | problem | rule |
|---|---|---|---|
| C1 | s06, s14, s15 | Power line crossing the frame near the camera; a **pole growing out of his head** | Tangent check: no lines through faces; move poles and wires out of close and medium shots |
| C2 | s05, s06, s11 | Shot opens with him half out of frame; his head cut at the bottom edge; s11 is an arm mass with moiré furrows | Check the **first, middle and last frame** of every shot; no macro close-ups of stylised geometry |
| C3 | s03, field, s17 | Flat washed wide; blob hills; identical house rows; plants like cactus clumps; handcart reads as a chair; **train wheels are chrome balls**, smoke puffs are dark spheres | Any asset that is big in frame gets a close-up probe and a silhouette check (wheels are spoked discs, not chrome) |
| C4 | all | Mannequin characters: cylinder torso, ball hands, googly eyes; the boss's glasses with big eyes read as goggles | Close-up-ready characters: fingers, eyelids, smaller eye whites, glasses sized to the eyes. Probe face, hands and costume before shot design (directive rule, now enforced in the gate) |

## D. Captions
| # | problem | rule |
|---|---|---|
| D1 | Captions at 0.80–0.86 of the height, **under the Shorts/Reels UI** (title, channel, buttons cover the bottom ~20 %) | Caption centre at **0.58–0.70**; never below 0.72 |
| D2 | Accent highlight too pale; phrases split on weak words ("Then he took the / train home…", "an engineer on a", "Three kilometers from") | House accent (255, 201, 74); never end a phrase on an article or preposition (`tools/burn_captions.py` enforces this) |
| D3 | Captions baked into the Blender frames, so any caption change means a **3.5 h re-render** | Render **clean**; captions are a post step: `captions.ass` + `render.sh` (seconds), or `tools/burn_captions.py VIDEO --script` (~1 min for 53 s) |

## E. Process and audio
| # | problem | rule |
|---|---|---|
| E1 | Approved on 25 % CPU probes and a solid-shaded animatic (no sky, no volumes), so B1–B5 were not seen before the GPU render | Before delivery: a **look check** (1 frame per shot at 50 %, volumes on), a STEP=1 animatic of every action beat, and a review of the first, middle and last frame of each shot |
| E2 | The voiceover was edited (pauses tightened, cinematic chain) at the user's request for this video | **User rule (2026-11-28): never edit the voiceover again.** Use it exactly as delivered; add only background music and SFX |
