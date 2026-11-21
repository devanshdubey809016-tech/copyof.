"""Performance report for a project from the measured logs (bake perf.jsonl, renders/*/frames.jsonl + init.json, reports/assembly.json).

  python3 perf_report.py PROJECT_DIR   -> reports/PERFORMANCE.md + reports/performance.json"""
import os, sys, json, glob, statistics as st

P = os.path.abspath(sys.argv[1]); R = {}
plan = json.load(open(os.path.join(P, 'storyboard', 'shots.json')))
bk = {}
for env in sorted(glob.glob(os.path.join(P, 'environments', '*', 'bake'))):
    name = os.path.basename(os.path.dirname(env)); recs = []
    for f in [os.path.join(env, 'perf.jsonl')] + glob.glob(os.path.join(env, '*', 'perf.jsonl')):
        if os.path.exists(f):
            recs += [json.loads(l) for l in open(f)]
    q = json.load(open(os.path.join(env, 'scene_meta.json')))['quality']; final = q.get('mask') == 2048
    # keep the last record per stage/pass (re-runs replace earlier ones), final-quality sizes only when final
    last = {}
    for r in recs:
        k = (r['stage'], r.get('pass_'), r.get('probe'))
        if r['stage'] == 'bake' and final and r.get('size') not in (q['lm'], q['mask'], q['ao']):
            continue
        last[k] = r
    bk[name] = dict(quality='final' if final else 'draft', stages={f"{k[0]}{':' + k[1] if k[1] else ''}{':' + k[2] if k[2] else ''}": v['s'] for k, v in last.items()},
                    total_s=round(sum(v['s'] for v in last.values()), 1))
R['bakes'] = bk
shots = []
for s in plan['shots']:
    d = os.path.join(P, 'renders', s['id'])
    if not os.path.exists(os.path.join(d, 'frames.jsonl')):
        continue
    n = round((s['end'] - s['start']) * plan['fps']); recs = {}
    for l in open(os.path.join(d, 'frames.jsonl')):
        r = json.loads(l); recs[r['frame']] = r
    rt = [recs[f]['render'] for f in range(n) if f in recs]; tt = [recs[f]['total'] for f in range(n) if f in recs]
    ini = json.load(open(os.path.join(d, 'init.json')))
    shots.append(dict(id=s['id'], env=s['env'], frames=n, render_avg=round(st.mean(rt), 3), render_med=round(st.median(rt), 3), render_min=round(min(rt), 3), render_max=round(max(rt), 3),
                      total_s=round(sum(tt) + ini.get('wall_init_s', 0), 1), init_s=ini.get('wall_init_s'), gl=ini['gl']['renderer']))
R['shots'] = shots
asm = json.load(open(os.path.join(P, 'reports', 'assembly.json'))) if os.path.exists(os.path.join(P, 'reports', 'assembly.json')) else {}
R['assembly'] = asm.get('encode'); R['sequence_s'] = asm.get('sequence_s')
allr = [x['render_avg'] * x['frames'] for x in shots]; fr = sum(x['frames'] for x in shots)
R['totals'] = dict(frames=fr, render_s=round(sum(x['total_s'] for x in shots), 1), avg_frame_s=round(sum(allr) / max(fr, 1), 3),
                   bake_s=round(sum(b['total_s'] for b in bk.values()), 1), encode_s=(asm.get('encode') or {}).get('wall_s'))
json.dump(R, open(os.path.join(P, 'reports', 'performance.json'), 'w'), indent=1)
L = [f"# Performance report — {os.path.basename(P)}", '', 'All values measured on this machine. Renderer: ' + (shots[0]['gl'] if shots else '?') +
     (' → **software rendering (SwiftShader, CPU)**' if shots and 'SwiftShader' in shots[0]['gl'] else ''), '',
     '## Environment preparation (Blender, one-time per environment)', '', '| environment | quality | total s | stages (s) |', '|---|---|---|---|']
for k, b in bk.items():
    L.append(f"| {k} | {b['quality']} | {b['total_s']} | " + ', '.join(f"{a} {v}" for a, v in b['stages'].items()) + ' |')
L += ['', '## Shot rendering (Three.js, 720×1280)', '', '| shot | env | frames | avg / median / min / max s per frame | shot wall s (incl. init) |', '|---|---|---|---|---|']
for x in shots:
    L.append(f"| {x['id']} | {x['env']} | {x['frames']} | {x['render_avg']} / {x['render_med']} / {x['render_min']} / {x['render_max']} | {x['total_s']} |")
t = R['totals']
L += ['', f"**Totals**: {t['frames']} frames · render {t['render_s']} s (avg {t['avg_frame_s']} s/frame) · environment bakes {t['bake_s']} s · "
      f"assembly sequence {R.get('sequence_s')} s · upscale+encode {t['encode_s']} s", '',
      'Notes: renders and bakes partly ran concurrently on the 2 CPU cores, which inflates per-frame times of the overlapping shots.',
      f"Encode stage resources: {R['assembly']}" if R['assembly'] else '']
open(os.path.join(P, 'reports', 'PERFORMANCE.md'), 'w').write('\n'.join(L) + '\n'); print('\n'.join(L[-6:]))
