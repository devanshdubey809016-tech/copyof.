"""Render one shot to PNG frames with headless Chrome (WebGL2; SwiftShader CPU when no GPU) + per-frame timing log.

  python3 render_shot.py PROJECT_DIR SHOT_ID [--frames 0,10,20] [--tail N] [--budget SECONDS] [--gpu]

Resumable: valid existing frames are skipped, so long shots can be rendered in several calls (--budget stops cleanly before a
time limit). Output: PROJECT_DIR/renders/<shot>/NNNNN.png, frames.jsonl (timings), init.json (init stages, audit, GL info)."""
import sys, os, json, time, base64, threading, http.server, functools, socketserver, argparse
from playwright.sync_api import sync_playwright

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def valid_png(p):
    try:
        with open(p, 'rb') as f:
            b = f.read()
        return len(b) > 1000 and b[:8] == b'\x89PNG\r\n\x1a\n' and b[-8:-4] == b'IEND'
    except OSError:
        return False


def serve(root):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
        def end_headers(self):
            self.send_header('Cache-Control', 'no-store'); super().end_headers()
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(Q, directory=root))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]


def chrome_args(gpu):
    if gpu:
        return ['--ignore-gpu-blocklist', '--enable-webgl', '--use-angle=default']
    return ['--use-angle=swiftshader', '--use-gl=angle', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project'); ap.add_argument('shot'); ap.add_argument('--frames', default=''); ap.add_argument('--tail', type=int, default=0)
    ap.add_argument('--budget', type=float, default=0); ap.add_argument('--gpu', action='store_true'); ap.add_argument('--out', default=''); ap.add_argument('--page', default='render.html', help='render.html (legacy engine) or render_gltf.html (glTF hybrid v2)')
    A = ap.parse_args(); T0 = time.time()
    proj = os.path.relpath(os.path.abspath(A.project), REPO)
    out = A.out or os.path.join(REPO, proj, 'renders', A.shot); os.makedirs(out, exist_ok=True)
    port = serve(REPO)
    log = open(os.path.join(out, 'frames.jsonl'), 'a')
    with sync_playwright() as p:
        exe = '/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
        b = p.chromium.launch(executable_path=exe, headless=True, args=chrome_args(A.gpu))
        pg = b.new_page(viewport={'width': 720, 'height': 1280})
        errs = []
        pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type in ('error', 'warning') else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        pg.goto(f'http://127.0.0.1:{port}/production_engine/threejs/{A.page}?project={proj}&shot={A.shot}&tail={A.tail}')
        try:
            pg.wait_for_function('window.PROD && (window.PROD.ready || window.PROD.error)', timeout=900000)
        except Exception:
            print('INIT TIMEOUT (module load or asset fetch failed?)', errs[:10]); sys.exit(2)
        st = pg.evaluate('({ready: PROD.ready, error: PROD.error, frames: PROD.frames, W: PROD.W, H: PROD.H, initMs: PROD.initMs, initStages: PROD.initStages, envStats: PROD.envStats, gl: PROD.gl, charFix: PROD.charFix, audit: PROD.audit, sun: PROD.sun})')
        if not st['ready']:
            print('INIT ERROR', st['error'], errs[:10]); sys.exit(2)
        pg.set_viewport_size({'width': st['W'], 'height': st['H']})
        st['console'] = errs[:30]; st['wall_init_s'] = round(time.time() - T0, 2)
        st['software_rendering'] = 'SwiftShader' in (st['gl'] or {}).get('renderer', '')
        json.dump(st, open(os.path.join(out, 'init.json'), 'w'), indent=1)
        print(f"INIT {st['wall_init_s']}s frames={st['frames']} gl={st['gl']['renderer'][:60]} errs={len(errs)}", flush=True)
        full = not A.frames
        frames = range(st['frames']) if full else [int(x) for x in A.frames.split(',')]
        done = 0
        for f in frames:
            path = os.path.join(out, f'{f:05d}.png')
            if full and valid_png(path):
                continue
            if A.budget and time.time() - T0 > A.budget:
                print('BUDGET reached; resume with the same command', flush=True); break
            t0 = time.time()
            r = pg.evaluate(f'PROD.renderFrame({f})'); cap = pg.evaluate('PROD.capture()'); t1 = time.time()
            tmp = path + '.tmp'
            raw = base64.b64decode(cap['data'].split(',', 1)[1])
            # guard: a lost GL context (e.g. after an out-of-memory restart) renders pure black; never save that as a frame
            # (fades are allowed at the first/last frames only)
            try:
                import io
                from PIL import Image as _I
                ex = _I.open(io.BytesIO(raw)).convert('L').getextrema()
                if ex[1] < 3 and 2 < f < st['frames'] - 3:
                    print(f'BLACK FRAME {f}: GL context lost - aborting so the caller restarts and resumes', flush=True); b.close(); sys.exit(3)
            except SystemExit:
                raise
            except Exception:
                pass
            with open(tmp, 'wb') as fh:
                fh.write(raw)
            os.replace(tmp, path)
            rec = dict(frame=f, update=r['update'] / 1000, render=r['render'] / 1000, stages=r['stages'], chars=r['chars'], readback=cap['ms'] / 1000, total=time.time() - t0)
            log.write(json.dumps(rec) + '\n'); log.flush(); done += 1
            if done % 10 == 1:
                print(f"F{f} render={rec['render']:.2f}s total={rec['total']:.2f}s", flush=True)
        missing = [f for f in range(st['frames']) if not valid_png(os.path.join(out, f'{f:05d}.png'))] if full else []
        print(json.dumps(dict(shot=A.shot, rendered=done, missing=len(missing), wall_s=round(time.time() - T0, 1))), flush=True)
        if errs:
            print('CONSOLE', errs[:6])
        b.close()


if __name__ == '__main__':
    main()
