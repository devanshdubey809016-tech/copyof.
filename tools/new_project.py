"""Create an isolated video project (Layer C).

  python3 tools/new_project.py "Working title" [--script path/to/script.txt] [--voiceover path/to/vo.wav]

Creates projects/video_NNN/ with the standard layout, project.json (pins the engine commit), STATUS.md (resume point for
future sessions: read it first instead of re-exploring) and copies the script / voiceover in unchanged."""
import os, sys, json, shutil, subprocess, argparse, datetime, re
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
DIRS = ['script', 'voiceover', 'analysis', 'storyboard', 'characters', 'environments', 'major_assets', 'animations', 'blender_bakes', 'scenes', 'renders', 'audio', 'final', 'reports']
ap = argparse.ArgumentParser(); ap.add_argument('title'); ap.add_argument('--script'); ap.add_argument('--voiceover'); A = ap.parse_args()
nums = [int(m.group(1)) for d in os.listdir(os.path.join(REPO, 'projects')) if (m := re.match(r'video_(\d{3})$', d))]
vid = f'video_{(max(nums) + 1 if nums else 1):03d}'; P = os.path.join(REPO, 'projects', vid)
for d in DIRS: os.makedirs(os.path.join(P, d))
commit = subprocess.run('git rev-parse --short HEAD', shell=True, cwd=REPO, capture_output=True, text=True).stdout.strip() or 'uncommitted'
if A.script: shutil.copy(A.script, os.path.join(P, 'script', os.path.basename(A.script)))
if A.voiceover: shutil.copy(A.voiceover, os.path.join(P, 'voiceover', os.path.basename(A.voiceover)))
json.dump(dict(id=vid, title=A.title, created=str(datetime.date.today()), engine_commit=commit, fps=30, render=[720, 1280], output=[1080, 1920]),
          open(os.path.join(P, 'project.json'), 'w'), indent=1)
open(os.path.join(P, 'STATUS.md'), 'w').write(f"""# {vid} — {A.title}
Engine commit {commit}. Follow documentation/PRODUCTION_GUIDE.md. Update this file at the end of every work session.

## Stage checklist
- [ ] 1 intake: script + voiceover in place, `analyze_vo.py` run, analysis/timing_sheet.md reviewed
- [ ] 2 story & visual plan: storyboard/visual_plan.md (worlds, characters, major assets, look per sequence)
- [ ] 3 shot plan: storyboard/shots.json + storyboard/shot_breakdown.md (timestamps from the VO)
- [ ] 4 character style boards validated (characters/*.json + reports/style_board_*.jpg)
- [ ] 5 environments built + baked (environments/<env>/build_env.py, bake/), previews validated
- [ ] 6 major assets
- [ ] 7 shots rendered (renders/<shot>/), per-shot review done
- [ ] 8 assembly + QA (final/, reports/qa/) + visual review
- [ ] 9 reports: performance, QA, limitations, lessons; generic assets promoted to the library

## Decisions / notes
-

## Next action
- Run intake.
""")
print(P)
