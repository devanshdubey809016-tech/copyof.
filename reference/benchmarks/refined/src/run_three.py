"""Pipeline B stage 1+2: headless Chrome (SwiftShader WebGL2, CPU) renders the Three.js scene; frames saved as PNG.
Usage: run_three.py OUTDIR K [preview f,f,f]"""
import sys, os, json, time, base64, threading, http.server, functools, socketserver
T0 = time.time()
from playwright.sync_api import sync_playwright
OUT = sys.argv[1]; K = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
mode = sys.argv[3] if len(sys.argv) > 3 else 'full'
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory='/home/claude/bench')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory='/home/claude/bench')); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
LOG = open(os.path.join(OUT, 'three_frames.jsonl'), 'a')
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                          args=['--use-angle=swiftshader', '--use-gl=angle', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'])
    pg = b.new_page(viewport={'width': 720, 'height': 1280})
    errs = []; pg.on('console', lambda m: errs.append(m.text) if m.type in ('error', 'warning') else None)
    pg.goto(f'http://127.0.0.1:{port}/threejs/index.html?k={K}')
    pg.wait_for_function('window.BENCH && (window.BENCH.ready || window.BENCH.error)', timeout=600000)
    st = pg.evaluate('({ready: BENCH.ready, error: BENCH.error, initMs: BENCH.initMs, gl: BENCH.gl})')
    if not st['ready']:
        print('THREE INIT ERROR', st['error'], errs[:5]); sys.exit(2)
    init = time.time() - T0
    LOG.write(json.dumps(dict(stage='init', seconds=init, page_init_ms=st['initMs'], gl=st['gl'], console=errs[:10])) + '\n'); LOG.flush()
    print(f"INIT {init:.2f}s page={st['initMs']/1000:.2f}s gl={st['gl']}", flush=True)
    frames = [int(x) for x in sys.argv[4].split(',')] if mode == 'preview' else range(json.load(open('/home/claude/bench/shared/scene.json'))['frames'])
    for f in frames:
        path = os.path.join(OUT, f'{f:04d}.png')
        if mode != 'preview' and os.path.exists(path): continue
        t0 = time.time()
        r = pg.evaluate(f'BENCH.renderFrame({f})')
        cap = pg.evaluate('BENCH.capture()')
        t1 = time.time()
        open(path, 'wb').write(base64.b64decode(cap['data'].split(',', 1)[1]))
        t2 = time.time()
        rec = dict(stage='frame', frame=f, scene_update=r['update'] / 1000, render=r['render'] / 1000, readback_encode=cap['ms'] / 1000,
                   transfer_write=(t2 - t1) + (t1 - t0) - (r['update'] + r['render'] + cap['ms']) / 1000, total=t2 - t0)
        LOG.write(json.dumps(rec) + '\n'); LOG.flush()
        print(f"F{f} render={rec['render']:.2f}s total={rec['total']:.2f}s", flush=True)
    b.close()
