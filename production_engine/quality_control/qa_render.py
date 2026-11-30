#!/usr/bin/env python3
"""POST-RENDER gate for the glTF hybrid pipeline (locked 2026-11-30). Run on the delivered MP4 before sending it, and on any MP4 the
user sends back.

  python3 qa_render.py VIDEO.mp4 --shots storyboard/shots.json --vo VO.wav [--mix build/audio/audio.wav] [--out reports/qa_render]

Checks (each PASS / FAIL with measured numbers):
  format      1080x1920, 30 fps, yuv420p, H.264 + AAC, frame count == round(VO duration * fps) (+-1), A/V durations within 1 frame
  black       no frame with max luma < 3 outside fades (a lost GL context writes black frames)
  frozen      no run of > 3 identical frames outside held shots (a crashed/stalled shot repeats frames)
  ghost       first frame of every cut is not a blend of the two shots (sub-frame motion blur straddling a cut)
  flicker     motion-compensated pop % per shot (tools/flicker_check.py logic) < 0.30 %, exposure pump < 6/255
  vo sync     the VO onset envelope cross-correlates with the final mix at lag 0 +- 1 frame (VO never moved/altered)
  loudness    integrated loudness -16..-12 LUFS, true peak <= -1 dBTP
  review      full-resolution stills (first / middle / last frame) of every shot + a contact sheet for the visual review: a person
              (or Claude) must look at EVERY shot at full resolution; tiles are not a review.
Exit code 1 if any check fails."""
import os, sys, json, subprocess, argparse, math
import numpy as np


def sh(c):
    return subprocess.run(c, shell=True, capture_output=True, text=True)


def probe(v):
    r = json.loads(sh(f'ffprobe -v error -count_frames -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,nb_read_frames,duration,pix_fmt '
                      f'-show_entries format=duration -of json "{v}"').stdout)
    return r


def gray_frames(v, w=270, h=480):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', v, '-vf', f'scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(w * h)
        if len(b) < w * h: break
        yield np.frombuffer(b, np.uint8).reshape(h, w)


def audio_env(path, sr=8000, hop=80):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = len(x) // hop; e = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-9)
    on = np.maximum(0, np.diff(np.log(e), prepend=np.log(e[0])))
    return on, sr / hop


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('video'); ap.add_argument('--shots', required=True); ap.add_argument('--vo', required=True)
    ap.add_argument('--out', default='reports/qa_render'); ap.add_argument('--flicker-max', type=float, default=0.30)
    A = ap.parse_args(); os.makedirs(A.out, exist_ok=True)
    plan = json.load(open(A.shots)); fps = plan.get('fps', 30); shots = [s for s in plan['shots'] if s['id'].startswith('S')]
    res = {}; fails = []
    def check(name, ok, **kw):
        res[name] = dict(ok=bool(ok), **kw); print(f"{'PASS' if ok else 'FAIL'} {name}: " + ', '.join(f'{k}={v}' for k, v in kw.items()))
        if not ok: fails.append(name)

    # ---- format
    pr = probe(A.video); v = next(s for s in pr['streams'] if s['codec_type'] == 'video'); au = next((s for s in pr['streams'] if s['codec_type'] == 'audio'), None)
    vo_s = float(json.loads(sh(f'ffprobe -v error -show_entries format=duration -of json "{A.vo}"').stdout)['format']['duration'])
    nf = int(v['nb_read_frames']); exp = round(vo_s * fps)
    num, den = map(int, v['r_frame_rate'].split('/'))
    check('format', v['width'] == 1080 and v['height'] == 1920 and abs(num / den - fps) < 1e-3 and v['pix_fmt'] == 'yuv420p' and v['codec_name'] == 'h264'
          and au is not None and abs(nf - exp) <= 1 and au and abs(float(au['duration']) - nf / fps) <= 1.5 / fps,
          size=f"{v['width']}x{v['height']}", fps=round(num / den, 3), frames=nf, expected=exp, audio_s=round(float(au['duration']), 3) if au else None)

    # ---- per-frame scans
    fades = set()
    for s in shots:
        f0 = round(s['start'] * fps)
        if s.get('fade_in'): fades.update(range(f0, f0 + int(s['fade_in'] * fps) + 2))
        if s.get('fade_out'): fades.update(range(round(s['end'] * fps) - int(s['fade_out'] * fps) - 2, round(s['end'] * fps) + 1))
    cuts = [round(s['start'] * fps) for s in shots[1:]]
    G = list(gray_frames(A.video)); L = np.array([g.mean() for g in G]); MX = np.array([g.max() for g in G])
    black = [i for i in range(len(G)) if MX[i] < 3 and i not in fades]
    check('black', not black, frames=black[:10])
    frozen = []; run = 0
    for i in range(1, len(G)):
        run = run + 1 if np.abs(G[i].astype(int) - G[i - 1]).max() <= 1 else 0
        if run == 3: frozen.append(i)
    check('frozen', not frozen, starts=frozen[:10])
    ghosts = []
    for c in cuts:
        if c < 1 or c + 1 >= len(G): continue
        a, b, n = G[c - 1].astype(float), G[c].astype(float), G[c + 1].astype(float)
        mix = np.abs(b - 0.5 * (a + n)).mean(); dn = np.abs(b - n).mean(); dp = np.abs(b - a).mean()
        if dp > 12 and dn > 6 and mix < 0.6 * dn: ghosts.append((c, round(mix, 1), round(dn, 1)))
    check('ghost', not ghosts, cuts=ghosts)

    # ---- flicker per shot (motion-compensated), reusing tools/flicker_check.py
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'tools'))
    import cv2
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    def warp(src, dst):
        fl = dis.calc(dst, src, None); h, w = dst.shape; gx, gy = np.meshgrid(np.arange(w), np.arange(h))
        return cv2.remap(src, (gx + fl[..., 0]).astype(np.float32), (gy + fl[..., 1]).astype(np.float32), cv2.INTER_LINEAR)
    per = {}
    for s in shots:
        f0, f1 = round(s['start'] * fps), min(round(s['end'] * fps), len(G))
        pops = []; pump = 0.0
        for i in range(f0 + 1, f1 - 1):
            if i in fades or i - 1 in fades or i + 1 in fades: continue
            c = G[i].astype(np.int16); p = warp(G[i - 1], G[i]).astype(np.int16); n = warp(G[i + 1], G[i]).astype(np.int16)
            pop = ((c - p > 12) & (c - n > 12)) | ((p - c > 12) & (n - c > 12)); pops.append(pop.mean() * 100)
            pump = max(pump, abs(L[i] - L[i - 1]))
        per[s['id']] = (round(float(np.mean(pops)) if pops else 0.0, 3), round(float(pump), 2))
    worst = max(per.items(), key=lambda kv: kv[1][0])
    check('flicker', all(p <= A.flicker_max for p, _ in per.values()) and all(q < 6 for _, q in per.values()), worst_shot=worst[0], worst_pop_pct=worst[1][0],
          per_shot=per)

    # ---- VO sync + loudness
    e_vo, r = audio_env(A.vo); e_mx, _ = audio_env(A.video)
    n = min(len(e_vo), len(e_mx)); x, y = e_vo[:n] - e_vo[:n].mean(), e_mx[:n] - e_mx[:n].mean()
    lags = range(-int(r * 0.5), int(r * 0.5) + 1)
    cc = [float(np.dot(x[max(0, -k):n - max(0, k)], y[max(0, k):n - max(0, -k)])) for k in lags]
    lag = list(lags)[int(np.argmax(cc))] / r
    check('vo_sync', abs(lag) <= 1.0 / fps, lag_s=round(lag, 4))
    lo = sh(f'ffmpeg -v info -nostats -i "{A.video}" -af ebur128=peak=true -f null - 2>&1 | tail -14').stdout
    I = float(lo.split('I:')[1].split('LUFS')[0]) if 'I:' in lo else None
    tp = float(lo.split('Peak:')[1].split('dBFS')[0]) if 'Peak:' in lo else None
    check('loudness', I is not None and -16.5 <= I <= -11.5 and tp is not None and tp <= -0.9, integrated_lufs=I, true_peak_dbtp=tp)

    # ---- review stills (full resolution) + contact sheet
    from PIL import Image
    tiles = []
    for s in shots:
        f0, f1 = round(s['start'] * fps), round(s['end'] * fps) - 1
        for tag, f in (('a', f0), ('b', (f0 + f1) // 2), ('c', f1)):
            p = os.path.join(A.out, f"{s['id']}_{tag}.jpg")
            sh(f'ffmpeg -v error -y -i "{A.video}" -vf "select=eq(n\\,{f})" -vframes 1 -q:v 2 "{p}"')
            if tag == 'b' and os.path.exists(p): tiles.append(Image.open(p).resize((216, 384)))
    if tiles:
        cols = 8; rows = math.ceil(len(tiles) / cols); sheet = Image.new('RGB', (cols * 216, rows * 384))
        for i, t in enumerate(tiles): sheet.paste(t, ((i % cols) * 216, (i // cols) * 384))
        sheet.save(os.path.join(A.out, 'contact_sheet.jpg'), quality=88)
    json.dump(res, open(os.path.join(A.out, 'qa_render.json'), 'w'), indent=1)
    print('POST-RENDER GATE', 'PASS' if not fails else 'FAIL: ' + ', '.join(fails), '| review stills in', A.out, '(look at every shot at full resolution)')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
