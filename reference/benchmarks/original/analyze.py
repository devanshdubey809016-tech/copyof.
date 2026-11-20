"""Collects timings, validates outputs, computes temporal stability and builds comparison images -> out/ + logs/summary.json"""
import json, os, glob, subprocess, statistics as st
import numpy as np, cv2
B = '/home/claude/bench'; O = f'{B}/out'; L = f'{B}/logs'

def frames(path):
    return [json.loads(l) for l in open(path) if '"frame"' in l and json.loads(l).get('stage') == 'frame']

def probe(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate,nb_read_frames,codec_name,pix_fmt:format=duration,size,bit_rate', '-of', 'json', p], capture_output=True, text=True)
    return json.loads(r.stdout)

def temporal(paths):
    """flicker = mean |f_t - (f_{t-1}+f_{t+1})/2| on luma (smooth motion cancels, frame-to-frame noise/flicker does not)."""
    Y = [cv2.cvtColor(cv2.resize(cv2.imread(p), (360, 640), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32) for p in paths]
    fl = [float(np.abs(Y[i] - (Y[i - 1] + Y[i + 1]) / 2).mean()) for i in range(1, len(Y) - 1)]
    lum = [float(y.mean()) for y in Y]
    jumps = [float(np.abs(Y[i] - Y[i - 1]).mean()) for i in range(1, len(Y))]
    return dict(flicker_mean=round(np.mean(fl), 3), flicker_p95=round(float(np.percentile(fl, 95)), 3), luma_mean=round(np.mean(lum), 2),
                luma_frame_to_frame_max=round(max(jumps), 3), luma_std_over_time=round(float(np.std(lum)), 3))

S = {}
for key, fj, stages, src, up, vid in (
        ('blender', f'{B}/frames_blender_raw/blender_frames.jsonl', ['A1_blender_init_render', 'A3_blender_denoise_tonemap', 'A4_blender_upscale', 'A5_blender_encode'], f'{B}/frames_blender_den', f'{B}/up_blender', f'{O}/blender_test_1080p.mp4'),
        ('threejs', f'{B}/frames_three/three_frames.jsonl', ['B1_three_init_render', 'B4_three_upscale', 'B5_three_encode'], f'{B}/frames_three', f'{B}/up_three', f'{O}/threejs_test_1080p.mp4')):
    if not os.path.exists(fj): continue
    fr = frames(fj); init = [json.loads(l) for l in open(fj) if '"init"' in l][-1]
    rend = [x['render'] for x in fr]; tot = [x['total'] for x in fr]
    mon = {s: json.load(open(f'{L}/{s}.monitor.json')) for s in stages if os.path.exists(f'{L}/{s}.monitor.json')}
    for m in mon.values(): m.pop('samples', None)
    d = dict(init_s=round(init['seconds'], 2), frames_logged=len(fr), frame_ids_missing=sorted(set(range(120)) - {x['frame'] for x in fr}),
             render_avg=round(st.mean(rend), 3), render_median=round(st.median(rend), 3), render_min=round(min(rend), 3), render_max=round(max(rend), 3),
             slowest_frame=fr[int(np.argmax(rend))]['frame'], fastest_frame=fr[int(np.argmin(rend))]['frame'],
             frame_total_sum=round(sum(tot), 2), per_frame_total_avg=round(st.mean(tot), 3), stages=mon,
             pngs_final=len(glob.glob(f'{src}/*.png')), pngs_upscaled=len(glob.glob(f'{up}/*.png')))
    if key == 'blender':
        pf = [json.loads(l) for l in open(f'{B}/frames_blender_den/post_frames.jsonl')] if os.path.exists(f'{B}/frames_blender_den/post_frames.jsonl') else []
        d['denoise_sum'] = round(sum(x['denoise'] for x in pf), 2); d['tonemap_write_sum'] = round(sum(x['tonemap_write'] for x in pf), 2); d['exr_read_sum'] = round(sum(x['read'] for x in pf), 2)
        d['write_sum'] = round(sum(x['write'] for x in fr), 2); d['scene_update_sum'] = round(sum(x['scene_update'] for x in fr), 2)
    else:
        d['readback_encode_sum'] = round(sum(x['readback_encode'] for x in fr), 2); d['transfer_write_sum'] = round(sum(x['transfer_write'] for x in fr), 2)
        d['scene_update_sum'] = round(sum(x['scene_update'] for x in fr), 2); d['gl'] = init.get('gl')
    if os.path.exists(vid): d['video'] = probe(vid)
    ups = sorted(glob.glob(f'{up}/*.png'))
    if len(ups) == 120: d['temporal'] = temporal(ups)
    S[key] = d
json.dump(S, open(f'{L}/summary.json', 'w'), indent=1)

# comparison frames (1080x1920 upscaled outputs side by side) + detail crops
if all(len(glob.glob(f'{B}/{u}/*.png')) == 120 for u in ('up_blender', 'up_three')):
    os.makedirs(f'{O}/compare', exist_ok=True)
    for f in (0, 40, 80, 119):
        a = cv2.imread(f'{B}/up_blender/{f + 1:04d}.png'); b = cv2.imread(f'{B}/up_three/{f + 1:04d}.png')
        im = np.hstack([a, np.zeros((1920, 16, 3), np.uint8), b])
        for t, x in (('BLENDER CYCLES', 30), ('THREE.JS WEBGL', 1080 + 46)):
            cv2.putText(im, t, (x, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 0, 0), 8); cv2.putText(im, t, (x, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (255, 255, 255), 3)
        cv2.imwrite(f'{O}/compare/frame_{f:03d}.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, 92])
    crops = dict(character_outline=(119, 330, 560, 480, 480), clock_text=(119, 0, 300, 360, 360), newspaper_text=(119, 380, 1150, 480, 360),
                 glass_decanter=(60, 0, 1060, 420, 520), shadows_floor=(60, 160, 1450, 600, 420), rain_window=(30, 560, 200, 480, 600))
    rows = []
    for name, (f, x, y, w, h) in crops.items():
        a = cv2.imread(f'{B}/up_blender/{f + 1:04d}.png')[y:y + h, x:x + w]; b = cv2.imread(f'{B}/up_three/{f + 1:04d}.png')[y:y + h, x:x + w]
        pair = np.hstack([a, np.zeros((h, 8, 3), np.uint8), b])
        pair = cv2.resize(pair, (int(pair.shape[1] * 360 / h), 360))
        cv2.putText(pair, name + ' (L: Blender  R: Three.js)', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        rows.append(pair)
    wmax = max(r.shape[1] for r in rows)
    cv2.imwrite(f'{O}/compare/detail_crops.jpg', np.vstack([np.pad(r, ((0, 0), (0, wmax - r.shape[1]), (0, 0))) for r in rows]), [cv2.IMWRITE_JPEG_QUALITY, 92])
print(json.dumps({k: {kk: v[kk] for kk in ('init_s', 'render_avg', 'render_median', 'render_max', 'frames_logged', 'pngs_final', 'pngs_upscaled')} for k, v in S.items()}, indent=0))
