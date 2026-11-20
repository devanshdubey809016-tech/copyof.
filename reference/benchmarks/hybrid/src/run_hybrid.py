"""Refined Pipeline B renderer driver: headless Chrome (SwiftShader WebGL2, CPU) -> PNG frames + per-frame JSONL timings.
Usage: run_refined.py OUTDIR [--cfg JSON|orig] [--frames 0,40,80] [--log name.jsonl] [--caps]
Full mode (no --frames) renders 0..119 and skips frames whose PNG already exists and is valid (safe resume)."""
import sys, os, json, time, base64, threading, http.server, functools, socketserver, argparse, urllib.parse
T0 = time.time()
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--cfg', default='{}'); ap.add_argument('--frames', default='')
ap.add_argument('--log', default='hybrid_frames.jsonl'); ap.add_argument('--caps', action='store_true')
A = ap.parse_args(); OUT = A.out; os.makedirs(OUT, exist_ok=True)
ROOT = '/home/claude/bench'
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT)); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
LOG = open(os.path.join(OUT, A.log), 'a')

def valid_png(p):
    try:
        b = open(p, 'rb').read(); return len(b) > 1000 and b[:8] == b'\x89PNG\r\n\x1a\n' and b[-8:-4] == b'IEND'
    except OSError: return False

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                          args=['--use-angle=swiftshader', '--use-gl=angle', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'])
    pg = b.new_page(viewport={'width': 720, 'height': 1280})
    errs = []; pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type in ('error', 'warning') else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.goto(f'http://127.0.0.1:{port}/hybrid_office_benchmark/src/index.html?k=1&cfg=' + urllib.parse.quote(A.cfg))
    pg.wait_for_function('window.BENCH && (window.BENCH.ready || window.BENCH.error)', timeout=900000)
    st = pg.evaluate('({ready: BENCH.ready, error: BENCH.error, initMs: BENCH.initMs, gl: BENCH.gl, cfg: BENCH.cfg, initStages: BENCH.initStages, lmErrors: BENCH.lmErrors, charFix: BENCH.charFix})')
    if not st['ready']:
        print('THREE INIT ERROR', st['error'], errs[:8]); sys.exit(2)
    if A.caps:
        caps = pg.evaluate('''(() => { const c = document.createElement('canvas').getContext('webgl2'); const g = (k) => c.getParameter(c[k]);
          return { renderer: c.getParameter(c.RENDERER), version: c.getParameter(c.VERSION), glsl: c.getParameter(c.SHADING_LANGUAGE_VERSION),
            extensions: c.getSupportedExtensions(), MAX_SAMPLES: g('MAX_SAMPLES'), MAX_TEXTURE_SIZE: g('MAX_TEXTURE_SIZE'),
            MAX_CUBE_MAP_TEXTURE_SIZE: g('MAX_CUBE_MAP_TEXTURE_SIZE'), MAX_DRAW_BUFFERS: g('MAX_DRAW_BUFFERS'), MAX_COLOR_ATTACHMENTS: g('MAX_COLOR_ATTACHMENTS'),
            MAX_FRAGMENT_UNIFORM_VECTORS: g('MAX_FRAGMENT_UNIFORM_VECTORS'), MAX_TEXTURE_IMAGE_UNITS: g('MAX_TEXTURE_IMAGE_UNITS'),
            DEPTH_BITS_default: c.getParameter(c.DEPTH_BITS), aa: c.getContextAttributes().antialias, hwConcurrency: navigator.hardwareConcurrency }; })()''')
        json.dump(caps, open(os.path.join(OUT, 'capabilities.json'), 'w'), indent=1)
    init = time.time() - T0
    LOG.write(json.dumps(dict(stage='init', seconds=init, page_init_ms=st['initMs'], init_stages_ms=st['initStages'], lm_errors=st.get('lmErrors'), char_fix=st.get('charFix'), gl=st['gl'], cfg=st['cfg'], console=errs[:20])) + '\n'); LOG.flush()
    print(f"INIT {init:.2f}s page={st['initMs']/1000:.2f}s stages={st['initStages']} errs={len(errs)}", flush=True)
    full = not A.frames
    frames = range(json.load(open(f'{ROOT}/shared/scene.json'))['frames']) if full else [int(x) for x in A.frames.split(',')]
    for f in frames:
        path = os.path.join(OUT, f'{f:04d}.png')
        if full and valid_png(path): continue
        t0 = time.time()
        r = pg.evaluate(f'BENCH.renderFrame({f})')
        cap = pg.evaluate('BENCH.capture()')
        t1 = time.time()
        tmp = path + '.tmp'; open(tmp, 'wb').write(base64.b64decode(cap['data'].split(',', 1)[1])); os.replace(tmp, path)
        t2 = time.time()
        rec = dict(stage='frame', frame=f, scene_update=r['update'] / 1000, render=r['render'] / 1000, render_stages_ms=r['stages'],
                   readback_encode=cap['ms'] / 1000, transfer_write=(t2 - t1) + (t1 - t0) - (r['update'] + r['render'] + cap['ms']) / 1000, total=t2 - t0)
        LOG.write(json.dumps(rec) + '\n'); LOG.flush()
        print(f"F{f} render={rec["render"]:.2f}s {r["stages"]} total={rec["total"]:.2f}s", flush=True)
    if errs: print('CONSOLE', errs[:8])
    b.close()
