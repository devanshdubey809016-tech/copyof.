"""Runs both full pipelines stage by stage under a process-tree monitor (CPU time, RSS). Logs -> bench/logs."""
import subprocess, time, json, os, sys, psutil
B = '/home/claude/bench'; LOGS = f'{B}/logs'; os.makedirs(LOGS, exist_ok=True)
NCPU = psutil.cpu_count()

def run(name, cmd, cwd=B):
    out = open(f'{LOGS}/{name}.stdout.log', 'w')
    t0 = time.time(); p = subprocess.Popen(cmd, cwd=cwd, stdout=out, stderr=subprocess.STDOUT, shell=isinstance(cmd, str))
    pp = psutil.Process(p.pid); peak = 0; samples = []; cpu_prev = {}; cpu_total = 0.0
    while p.poll() is None:
        try:
            procs = [pp] + pp.children(recursive=True)
            rss = 0; cpu_now = {}
            for q in procs:
                try:
                    ct = q.cpu_times(); cpu_now[q.pid] = ct.user + ct.system + getattr(ct, 'children_user', 0) * 0
                    rss += q.memory_info().rss
                except psutil.Error: pass
            d = sum(max(0, v - cpu_prev.get(k, v if k in cpu_prev else 0)) for k, v in cpu_now.items())
            cpu_total += d; cpu_prev.update(cpu_now)
            peak = max(peak, rss); samples.append((round(time.time() - t0, 2), round(rss / 2**20, 1), round(d, 3)))
        except psutil.Error: pass
        time.sleep(0.25)
    wall = time.time() - t0
    rec = dict(stage=name, cmd=cmd if isinstance(cmd, str) else ' '.join(cmd), exit=p.returncode, wall_s=round(wall, 3),
               cpu_seconds=round(cpu_total, 2), avg_cpu_util_pct_of_all_cores=round(100 * cpu_total / max(wall, 1e-6) / NCPU, 1),
               peak_rss_mb=round(peak / 2**20, 1), cores=NCPU)
    json.dump(dict(**rec, samples=samples), open(f'{LOGS}/{name}.monitor.json', 'w'))
    print(json.dumps(rec), flush=True)
    return rec

which = sys.argv[1]
res = []
if which in ('three', 'both'):
    res.append(run('B1_three_init_render', ['python3', f'{B}/threejs/run_three.py', f'{B}/frames_three', '1']))
    res.append(run('B4_three_upscale', f'ffmpeg -v error -y -framerate 30 -i {B}/frames_three/%04d.png -vf scale=1080:1920:flags=lanczos+accurate_rnd+full_chroma_int -pix_fmt rgb24 {B}/up_three/%04d.png'))
    res.append(run('B5_three_encode', f'ffmpeg -v error -y -framerate 30 -i {B}/up_three/%04d.png -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -movflags +faststart {B}/out/threejs_test_1080p.mp4'))
if which in ('blender', 'both'):
    res.append(run('A1_blender_init_render', ['python3', f'{B}/blender/render_blender.py', f'{B}/frames_blender_raw']))
    res.append(run('A3_blender_denoise_tonemap', ['python3', f'{B}/blender/post_blender.py', f'{B}/frames_blender_raw', f'{B}/frames_blender_den']))
    res.append(run('A4_blender_upscale', f'ffmpeg -v error -y -framerate 30 -i {B}/frames_blender_den/%04d.png -vf scale=1080:1920:flags=lanczos+accurate_rnd+full_chroma_int -pix_fmt rgb24 {B}/up_blender/%04d.png'))
    res.append(run('A5_blender_encode', f'ffmpeg -v error -y -framerate 30 -i {B}/up_blender/%04d.png -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -movflags +faststart {B}/out/blender_test_1080p.mp4'))
json.dump(res, open(f'{LOGS}/stages_{which}.json', 'w'), indent=1)
