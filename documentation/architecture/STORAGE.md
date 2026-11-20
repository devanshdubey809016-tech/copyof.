# What is stored where

| Kind | In git | Notes |
|---|---|---|
| Engine, tools, docs, reference benchmark code + reports | yes | |
| Project script, storyboard, shot files, character designs, environment build scripts, reports | yes | the project is reproducible from these |
| Voiceover / script source files | yes (Git LFS if > 20 MB) | never modified |
| `env.blend`, `bake/env.glb`, `scene_meta.json`, bake runtime packages (`lightmap/mask/pano/visvol`) | runtime packages: yes, if < ~50 MB per env (else LFS); raw `*.npy`, `*.exr`, `work.blend` no | bakes are content-hash cached and fully regenerable |
| Library assets (`asset.blend`, textures, previews) | yes | small by design |
| Frames (`renders/`), upscaled frames, sequences | no | regenerable, resumable |
| Final videos | GitHub Release asset per video (or LFS) | `final/` is git-ignored |

`.gitignore` encodes this. Before committing run `git status` and check no frame folders or raw bakes slipped in.
