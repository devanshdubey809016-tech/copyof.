"""Hybrid (2D character + Blender-baked lighting) full benchmark under a monitor. Memory: summed RSS (same metric as the original report),
summed PSS (shared pages split between processes = no double counting) and system-wide used RAM delta.
Usage: run_refined_all.py refined|orig_rerun"""
import subprocess, time, json, os, sys, psutil
R = '/home/claude/bench/hybrid_office_benchmark'; LOGS = f'{R}/logs'; os.makedirs(LOGS, exist_ok=True)
NCPU = psutil.cpu_count()

def sysused(): v = psutil.virtual_memory(); return v.total - v.available

def run(name, cmd):
    out = open(f'{LOGS}/{name}.stdout.log', 'w')
    base_used = sysused()
    t0 = time.time(); p = subprocess.Popen(cmd, cwd=R, stdout=out, stderr=subprocess.STDOUT, shell=isinstance(cmd, str))
    pp = psutil.Process(p.pid); peak_rss = peak_pss = peak_sys = 0; samples = []; cpu_prev = {}; cpu_total = 0.0; k = 0
    while p.poll() is None:
        try:
            procs = [pp] + pp.children(recursive=True); rss = pss = 0; cpu_now = {}
            for q in procs:
                try:
                    ct = q.cpu_times(); cpu_now[q.pid] = ct.user + ct.system
                    if k % 2 == 0: mi = q.memory_full_info(); rss += mi.rss; pss += mi.pss
                except psutil.Error: pass
            d = sum(max(0, v - cpu_prev.get(kk, 0)) for kk, v in cpu_now.items()); cpu_total += d; cpu_prev.update(cpu_now)
            su = sysused() - base_used
            if k % 2 == 0: peak_rss = max(peak_rss, rss); peak_pss = max(peak_pss, pss)
            peak_sys = max(peak_sys, su)
            samples.append((round(time.time() - t0, 2), round(rss / 2**20, 1) if k % 2 == 0 else None, round(pss / 2**20, 1) if k % 2 == 0 else None, round(su / 2**20, 1), round(d, 3)))
        except psutil.Error: pass
        k += 1; time.sleep(0.25)
    wall = time.time() - t0
    rec = dict(stage=name, cmd=cmd if isinstance(cmd, str) else ' '.join(cmd), exit=p.returncode, wall_s=round(wall, 3), cpu_seconds=round(cpu_total, 2),
               avg_cpu_util_pct_of_all_cores=round(100 * cpu_total / max(wall, 1e-6) / NCPU, 1), peak_rss_sum_mb=round(peak_rss / 2**20, 1),
               peak_pss_sum_mb=round(peak_pss / 2**20, 1), peak_system_used_delta_mb=round(peak_sys / 2**20, 1),
               system_used_baseline_mb=round(base_used / 2**20, 1), cores=NCPU)
    json.dump(dict(**rec, samples_cols=['t', 'rss_mb', 'pss_mb', 'sys_used_delta_mb', 'cpu_s'], samples=samples), open(f'{LOGS}/{name}.monitor.json', 'w'))
    print(json.dumps(rec), flush=True)
    return rec

def validate(d, n=120):
    from PIL import Image
    bad = []
    for f in range(n):
        p = f'{d}/{f:04d}.png'
        try:
            im = Image.open(p); im.verify()
            if Image.open(p).size != (720, 1280): bad.append((f, 'size'))
        except Exception as e: bad.append((f, str(e)[:60]))
    return bad

which = sys.argv[1]
UP = 'scale=1080:1920:flags=lanczos+accurate_rnd+full_chroma_int'
ENC = '-c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -movflags +faststart'
res = []
if which == 'hybrid':
    FR, UPD, OUT = f'{R}/frames_hybrid', f'{R}/up_hybrid', f'{R}/hybrid_office_1080p.mp4'
    res.append(run('H1_hybrid_init_render', ['python3', f'{R}/src/run_hybrid.py', FR, '--log', 'hybrid_frames.jsonl']))
elif which == 'orig_rerun':   # untouched original Three.js renderer + runner, output redirected here (same-day baseline)
    FR, UPD, OUT = f'{R}/frames_orig_rerun', f'{R}/up_orig_rerun', f'{R}/out/threejs_original_rerun_1080p.mp4'
    res.append(run('O1_original_rerun_init_render', ['python3', '/home/claude/bench/threejs/run_three.py', FR, '1']))
elif which == 'refined_rerun':   # previous refined Three.js renderer (untouched copy), same-day baseline
    FR, UPD, OUT = f'{R}/frames_refined_rerun', f'{R}/up_refined_rerun', f'{R}/out/threejs_refined_rerun_1080p.mp4'
    res.append(run('F1_refined_rerun_init_render', ['python3', '/home/claude/bench/threejs_refinement/src/run_refined.py', FR, '--log', 'three_refined_frames.jsonl']))
bad = validate(FR); json.dump(dict(frames_dir=FR, invalid_or_missing=bad), open(f'{LOGS}/{which}_frame_validation.json', 'w'))
print('VALIDATION', 'OK 120/120' if not bad else bad, flush=True)
if bad: sys.exit(3)                      # never encode with missing frames
os.makedirs(UPD, exist_ok=True)
res.append(run(f'{which}_upscale', f'ffmpeg -v error -y -framerate 30 -i {FR}/%04d.png -vf {UP} -pix_fmt rgb24 {UPD}/%04d.png'))
res.append(run(f'{which}_encode', f'ffmpeg -v error -y -framerate 30 -i {UPD}/%04d.png {ENC} {OUT}'))
json.dump(res, open(f'{LOGS}/stages_{which}.json', 'w'), indent=1)
