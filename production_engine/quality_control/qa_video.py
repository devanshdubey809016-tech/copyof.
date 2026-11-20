"""Automated QA for a project's final video + shot renders (run before the visual review; it tells you where to look).

  python3 qa_video.py PROJECT_DIR [--video final/final.mp4]

Checks: decode of the encoded file (frame count, duration, fps, size), A/V duration match, final loudness, black / frozen frames,
flicker (luma) with outliers away from shot boundaries, character audits from each shot (penetrations into colliders, stance-foot
sliding, contact pushes, primitive overflow), console errors, per-shot render timing. Writes reports/qa/qa_report.json,
reports/qa/QA_SUMMARY.md, reports/qa/contact_sheet.jpg and per-shot first/middle/last frames for visual review."""
import os, sys, json, glob, subprocess, argparse, re, statistics as stt
import numpy as np
from PIL import Image, ImageDraw


def sh(c):
    return subprocess.run(c, shell=True, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('project'); ap.add_argument('--video', default=None)
    A = ap.parse_args(); P = os.path.abspath(A.project); Q = os.path.join(P, 'reports', 'qa'); os.makedirs(Q, exist_ok=True)
    plan = json.load(open(os.path.join(P, 'storyboard', 'shots.json'))); fps = plan.get('fps', 30)
    asm = json.load(open(os.path.join(P, 'reports', 'assembly.json')))
    vid = os.path.join(P, A.video or asm['output']); R = dict(video=os.path.relpath(vid, P), problems=[], warnings=[])
    pr = json.loads(sh(f'ffprobe -v error -count_frames -show_entries stream=codec_type,codec_name,width,height,r_frame_rate,nb_read_frames,duration,pix_fmt -show_entries format=duration -of json "{vid}"').stdout)
    v = next(s for s in pr['streams'] if s['codec_type'] == 'video'); a = next((s for s in pr['streams'] if s['codec_type'] == 'audio'), None)
    R['decode'] = dict(frames=int(v['nb_read_frames']), expected=asm['sequence_frames'], size=[v['width'], v['height']], fps=v['r_frame_rate'], pix_fmt=v['pix_fmt'],
                       video_s=float(v.get('duration', 0)), audio_s=float(a['duration']) if a else None, container_s=float(pr['format']['duration']))
    if R['decode']['frames'] != asm['sequence_frames']:
        R['problems'].append(f"decoded {R['decode']['frames']} frames, expected {asm['sequence_frames']}")
    if a and abs(R['decode']['audio_s'] - R['decode']['video_s']) > 1.5 / fps:
        R['problems'].append(f"audio {R['decode']['audio_s']:.3f}s vs video {R['decode']['video_s']:.3f}s")
    if asm.get('voiceover_s') and asm['video_s'] + 1 / fps < asm['voiceover_s']:
        R['problems'].append('video shorter than the voiceover')
    if a:
        t = sh(f'ffmpeg -hide_banner -nostats -i "{vid}" -map 0:a -filter_complex ebur128=peak=true -f null - 2>&1'); txt = t.stdout + t.stderr
        R['loudness'] = dict(integrated_lufs=float((re.findall(r'I:\s+(-?[\d.]+)', txt) or ['nan'])[-1]), true_peak=float((re.findall(r'Peak:\s+(-?[\d.]+)', txt) or ['nan'])[-1]))
        if R['loudness']['true_peak'] > -0.5:
            R['warnings'].append(f"audio true peak {R['loudness']['true_peak']} dBTP (> -0.5): risk of clipping after platform transcode")
    # decoded luma at low resolution
    w, h = 180, 320
    raw = subprocess.run(f'ffmpeg -v error -i "{vid}" -vf scale={w}:{h} -pix_fmt gray -f rawvideo -', shell=True, capture_output=True).stdout
    Y = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
    mean = Y.mean((1, 2)); d = np.abs(np.diff(Y, axis=0)).mean((1, 2))
    bounds = {s['start_frame'] for s in asm['shots']}
    tot = asm['sequence_frames']; fi, fo = plan.get('fade_in', 0), plan.get('fade_out', 0)
    trans = set(range(0, fi + 1)) | set(range(tot - fo - 1, tot))
    for s, sd in zip(asm['shots'], sorted(plan['shots'], key=lambda x: x['start'])):
        ti = sd.get('transition_in', {}); k = ti.get('frames', 0) if ti.get('type') in ('dissolve', 'fade_black') else 0
        trans |= set(range(s['start_frame'] - (k if ti.get('type') == 'fade_black' else 0), s['start_frame'] + k + 1))
    near = lambda i: any(abs(i + 1 - b) <= 1 for b in bounds) or (i + 1) in trans or i in trans
    dd = np.array([x for i, x in enumerate(d) if not near(i)]) if len(d) else np.zeros(1)
    med, mad = float(np.median(dd)), float(np.median(np.abs(dd - np.median(dd))) + 1e-6)
    out = [int(i + 1) for i, x in enumerate(d) if not near(i) and (x - med) / (1.4826 * mad) > 6 and x > 4]
    R['temporal'] = dict(flicker_mean=round(float(dd.mean()), 3), flicker_p95=round(float(np.percentile(dd, 95)), 3), outlier_frames=out[:40],
                         black_frames=[int(i) for i in np.where(mean < 4)[0]][:40], frozen_runs=[])
    run = 0
    for i, x in enumerate(d):
        run = run + 1 if x < 0.05 else 0
        if run == 15:
            R['temporal']['frozen_runs'].append(int(i - 13))
    if out:
        R['warnings'].append(f'{len(out)} temporal outlier frames (inspect): {out[:10]}')
    if R['temporal']['black_frames']:
        R['warnings'].append(f"black frames: {R['temporal']['black_frames'][:10]}")
    # per-shot audits and timing
    R['shots'] = []
    for s in asm['shots']:
        d0 = os.path.join(P, 'renders', s['id']); ini = json.load(open(os.path.join(d0, 'init.json')))
        recs = [json.loads(l) for l in open(os.path.join(d0, 'frames.jsonl'))]; byf = {r['frame']: r for r in recs}; rt = [r['render'] for r in byf.values()]
        aud = ini.get('audit') or {}; pen = {k: len(v['penetrations']) for k, v in aud.items()}; slide = {k: round(v['footSlide'], 4) for k, v in aud.items()}
        ovf = max([c.get('overflow', 0) for r in byf.values() for c in (r.get('chars') or {}).values()] or [0])
        errs = [e for e in ini.get('console', []) if e.startswith('error') and '404' not in e or 'pageerror' in e]
        S = dict(id=s['id'], frames=s['frames'], render_avg_s=round(stt.mean(rt), 3) if rt else None, render_median_s=round(stt.median(rt), 3) if rt else None,
                 render_min_s=round(min(rt), 3) if rt else None, render_max_s=round(max(rt), 3) if rt else None, init_s=ini.get('wall_init_s'), gl=ini['gl']['renderer'],
                 software=bool(ini.get('software_rendering')), penetrations=pen, foot_slide_m=slide, contact_fix=ini.get('charFix'), prim_overflow=ovf, console_errors=errs[:5])
        for k, n in pen.items():
            if n:
                ex = aud[k]['penetrations'][:3]; R['warnings'].append(f"{s['id']}/{k}: {n} frames with body/collider penetration, e.g. {ex}")
        for k, v in slide.items():
            if v > 0.01:
                R['warnings'].append(f"{s['id']}/{k}: stance foot moved {v} m between frames")
        if ovf:
            R['problems'].append(f"{s['id']}: character primitive overflow {ovf} (raise maxPrims)")
        if errs:
            R['problems'].append(f"{s['id']}: console errors {errs[:2]}")
        R['shots'].append(S)
    # review images: contact sheet + first/mid/last per shot (from the exact render sequence)
    seq = os.path.join(P, 'renders', '_sequence'); files = sorted(glob.glob(os.path.join(seq, '*.png')))
    step = max(1, len(files) // 48); thumbs = files[::step]; tw, th = 135, 240; cols = 12; rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * tw, rows * (th + 14)), (20, 20, 20)); dr = ImageDraw.Draw(sheet)
    for i, f in enumerate(thumbs):
        x, y = (i % cols) * tw, (i // cols) * (th + 14); sheet.paste(Image.open(f).convert('RGB').resize((tw, th)), (x, y + 14)); dr.text((x + 3, y + 1), os.path.basename(f)[:-4], fill=(230, 230, 230))
    sheet.save(os.path.join(Q, 'contact_sheet.jpg'), quality=85)
    for s in asm['shots']:
        ims = [Image.open(files[min(len(files) - 1, s['start_frame'] + k)]).convert('RGB') for k in (0, s['frames'] // 2, s['frames'] - 1)]
        W, H = ims[0].size; S = Image.new('RGB', (W * 3 // 2, H // 2))
        for i, im in enumerate(ims):
            S.paste(im.resize((W // 2, H // 2)), (i * W // 2, 0))
        S.save(os.path.join(Q, f"shot_{s['id']}_first_mid_last.jpg"), quality=85)
    rt_all = [x for s in R['shots'] for x in [s['render_avg_s']] if x]
    R['verdict'] = 'FAIL' if R['problems'] else ('REVIEW' if R['warnings'] else 'PASS (automated checks; visual review still required)')
    json.dump(R, open(os.path.join(Q, 'qa_report.json'), 'w'), indent=1)
    L = [f"# Automated QA — {R['verdict']}", f"Video: {R['video']} · {R['decode']['frames']}/{R['decode']['expected']} frames · {R['decode']['size'][0]}x{R['decode']['size'][1]} · "
         f"video {R['decode']['video_s']:.3f}s / audio {R['decode']['audio_s']}s · {R.get('loudness', {})}",
         f"Temporal: flicker {R['temporal']['flicker_mean']} (p95 {R['temporal']['flicker_p95']}), outliers {len(R['temporal']['outlier_frames'])}, black {len(R['temporal']['black_frames'])}, frozen runs {len(R['temporal']['frozen_runs'])}",
         '', '| shot | frames | render avg / med / min / max s | penetrations | foot slide m | contact fix |', '|---|---|---|---|---|---|']
    for s in R['shots']:
        L.append(f"| {s['id']} | {s['frames']} | {s['render_avg_s']} / {s['render_median_s']} / {s['render_min_s']} / {s['render_max_s']} | {s['penetrations']} | {s['foot_slide_m']} | {s['contact_fix']} |")
    L += ['', '**Problems**: ' + ('; '.join(R['problems']) or 'none'), '', '**Warnings**: ' + ('; '.join(R['warnings']) or 'none'),
          '', f"Renderer: {R['shots'][0]['gl'] if R['shots'] else '?'} ({'software, CPU' if R['shots'] and R['shots'][0]['software'] else 'hardware'})"]
    open(os.path.join(Q, 'QA_SUMMARY.md'), 'w').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
