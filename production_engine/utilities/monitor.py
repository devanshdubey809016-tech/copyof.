"""Run a command under a resource monitor (validated in the benchmarks). Memory: summed RSS, summed PSS (shared pages counted once)
and system-wide used-RAM delta; CPU utilisation as % of all cores. Usage: run_monitored(name, cmd, logdir) or
  python3 monitor.py NAME LOGDIR -- command args..."""
import subprocess, time, json, os, sys
import psutil


def sysused():
    v = psutil.virtual_memory(); return v.total - v.available


def run_monitored(name, cmd, logdir, cwd=None):
    os.makedirs(logdir, exist_ok=True); ncpu = psutil.cpu_count()
    out = open(os.path.join(logdir, f'{name}.stdout.log'), 'w'); base = sysused(); t0 = time.time()
    p = subprocess.Popen(cmd, cwd=cwd, stdout=out, stderr=subprocess.STDOUT, shell=isinstance(cmd, str))
    pp = psutil.Process(p.pid); peak_rss = peak_pss = peak_sys = 0; prev = {}; cpu = 0.0; k = 0
    while p.poll() is None:
        try:
            procs = [pp] + pp.children(recursive=True); rss = pss = 0; now = {}
            for q in procs:
                try:
                    ct = q.cpu_times(); now[q.pid] = ct.user + ct.system
                    if k % 2 == 0:
                        mi = q.memory_full_info(); rss += mi.rss; pss += mi.pss
                except psutil.Error:
                    pass
            cpu += sum(max(0, v - prev.get(kk, 0)) for kk, v in now.items()); prev.update(now)
            if k % 2 == 0:
                peak_rss = max(peak_rss, rss); peak_pss = max(peak_pss, pss)
            peak_sys = max(peak_sys, sysused() - base)
        except psutil.Error:
            pass
        k += 1; time.sleep(0.25)
    wall = time.time() - t0
    rec = dict(stage=name, exit=p.returncode, wall_s=round(wall, 3), cpu_seconds=round(cpu, 2), avg_cpu_util_pct=round(100 * cpu / max(wall, 1e-6) / ncpu, 1),
               peak_rss_mb=round(peak_rss / 2**20, 1), peak_pss_mb=round(peak_pss / 2**20, 1), peak_system_delta_mb=round(peak_sys / 2**20, 1), cores=ncpu)
    with open(os.path.join(logdir, 'perf.jsonl'), 'a') as f:
        f.write(json.dumps(rec) + '\n')
    if p.returncode:
        print(open(os.path.join(logdir, f'{name}.stdout.log')).read()[-2000:])
    return rec


if __name__ == '__main__':
    i = sys.argv.index('--')
    print(json.dumps(run_monitored(sys.argv[1], sys.argv[i + 1:], sys.argv[2])))
