"""Hybrid benchmark analysis: timings, memory, video validation, temporal QA (global + per region), comparison frames,
3-way detail crops, contact sheet, encoded-video inspection. Writes logs/summary_refined.json and out/compare/*."""
import json, os, glob, subprocess, statistics as st
import numpy as np, cv2
B = '/home/claude/bench'; R = f'{B}/hybrid_office_benchmark'; RF = f'{B}/threejs_refinement'; L = f'{R}/logs'; C = f'{R}/out/compare'; os.makedirs(C, exist_ok=True)

def frames(path): return [json.loads(l) for l in open(path) if json.loads(l).get('stage') == 'frame']
def initrec(path): return [json.loads(l) for l in open(path) if json.loads(l).get('stage') == 'init'][-1]
def probe(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries',
                        'stream=width,height,r_frame_rate,nb_read_frames,codec_name,pix_fmt,profile:format=duration,size,bit_rate', '-of', 'json', p], capture_output=True, text=True)
    return json.loads(r.stdout)
def mon(name):
    p = f'{L}/{name}.monitor.json'
    if not os.path.exists(p): return None
    m = json.load(open(p)); m.pop('samples', None); m.pop('samples_cols', None); return m

REG = {  # 1080x1920 regions for localized temporal checks
    'character_zone': (180, 300, 900, 1500),
    'glassware': (0, 1000, 420, 1500), 'lamp_shade': (520, 760, 900, 1050), 'floor_contact': (200, 1500, 720, 1920),
    'window_rain': (520, 150, 1080, 900), 'desk_top': (0, 1250, 1080, 1500), 'lower_half': (0, 960, 1080, 1920)}
def temporal(paths):
    Y = [cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2GRAY).astype(np.float32) for p in paths]
    small = [cv2.resize(y, (360, 640), interpolation=cv2.INTER_AREA) for y in Y]
    fl = [float(np.abs(small[i] - (small[i - 1] + small[i + 1]) / 2).mean()) for i in range(1, len(small) - 1)]
    jumps = [float(np.abs(small[i] - small[i - 1]).mean()) for i in range(1, len(small))]
    lum = [float(y.mean()) for y in small]
    out = dict(flicker_mean=round(np.mean(fl), 3), flicker_p95=round(float(np.percentile(fl, 95)), 3), flicker_max=round(max(fl), 3),
               flicker_max_frame=int(np.argmax(fl)) + 1, luma_mean=round(np.mean(lum), 2), luma_frame_to_frame_max=round(max(jumps), 3),
               luma_std_over_time=round(float(np.std(lum)), 3))
    z = (np.array(fl) - np.mean(fl)) / (np.std(fl) + 1e-9); out['flicker_outlier_frames_z>4'] = [int(i) + 1 for i in np.where(z > 4)[0]]
    reg = {}
    for k, (x0, y0, x1, y1) in REG.items():
        crop = [y[y0:y1, x0:x1] for y in Y]
        f2 = [float(np.abs(crop[i] - (crop[i - 1] + crop[i + 1]) / 2).mean()) for i in range(1, len(crop) - 1)]
        m = [float(c.mean()) for c in crop]
        reg[k] = dict(flicker_mean=round(np.mean(f2), 3), flicker_max=round(max(f2), 3), flicker_max_frame=int(np.argmax(f2)) + 1,
                      mean_luma=round(np.mean(m), 2), luma_second_diff_max=round(float(np.max(np.abs(np.diff(m, 2)))), 3))
    out['regions'] = reg
    return out

S = {}
# refined
fj = f'{R}/frames_hybrid/hybrid_frames.jsonl'; fr = frames(fj); ini = initrec(fj)
seen = {}
for x in fr: seen[x['frame']] = x          # resume-safe: last record per frame
fr = [seen[k] for k in sorted(seen)]
rend = [x['render'] for x in fr]; tot = [x['total'] for x in fr]
stg = {k: [x['render_stages_ms'][k] for x in fr] for k in ('grab', 'main', 'char')}
S['hybrid'] = dict(init_s=round(ini['seconds'], 2), init_stages_ms=ini['init_stages_ms'], frames_logged=len(fr), frame_ids_missing=sorted(set(range(120)) - set(seen)),
    render_avg=round(st.mean(rend), 3), render_median=round(st.median(rend), 3), render_min=round(min(rend), 3), render_max=round(max(rend), 3),
    slowest_frame=fr[int(np.argmax(rend))]['frame'], fastest_frame=fr[int(np.argmin(rend))]['frame'],
    stage_avg_ms={k: round(st.mean(v), 1) for k, v in stg.items()}, stage_sum_s={k: round(sum(v) / 1000, 2) for k, v in stg.items()},
    readback_encode_sum=round(sum(x['readback_encode'] for x in fr), 2), transfer_write_sum=round(sum(x['transfer_write'] for x in fr), 2),
    scene_update_sum=round(sum(x['scene_update'] for x in fr), 2), frame_total_sum=round(sum(tot), 2), per_frame_total_avg=round(st.mean(tot), 3),
    stages={n: mon(n) for n in ('H1_hybrid_init_render', 'hybrid_upscale', 'hybrid_encode')}, gl=ini.get('gl'), cfg=ini.get('cfg'), console=ini.get('console'), lm_errors=ini.get('lm_errors'),
    validation=json.load(open(f'{L}/hybrid_frame_validation.json')), video=probe(f'{R}/hybrid_office_1080p.mp4'))
# original re-run (same day, untouched original code)
fo = f'{R}/frames_orig_rerun/three_frames.jsonl'
if os.path.exists(fo):
    fr2 = frames(fo); r2 = [x['render'] for x in fr2]; i2 = initrec(fo)
    S['original_rerun'] = dict(init_s=round(i2['seconds'], 2), frames_logged=len(fr2), render_avg=round(st.mean(r2), 3), render_median=round(st.median(r2), 3),
        render_min=round(min(r2), 3), render_max=round(max(r2), 3), per_frame_total_avg=round(st.mean([x['total'] for x in fr2]), 3),
        stages={n: mon(n) for n in ('O1_original_rerun_init_render', 'orig_rerun_upscale', 'orig_rerun_encode')},
        validation=json.load(open(f'{L}/orig_rerun_frame_validation.json')) if os.path.exists(f'{L}/orig_rerun_frame_validation.json') else None)
S['original_published'] = json.load(open(f'{B}/logs/summary.json'))  # immutable reference numbers
S['refined_published'] = json.load(open(f'{RF}/logs/summary_refined.json'))['refined']
for k, d in (('hybrid', f'{R}/up_hybrid'), ('refined_threejs', f'{RF}/up_refined'), ('original_threejs', f'{B}/up_three'), ('blender', f'{B}/up_blender')):
    ps = sorted(glob.glob(f'{d}/*.png'))
    if len(ps) == 120: S.setdefault('temporal', {})[k] = temporal(ps)

# encoded video inspection: decode the final MP4 and compare against the upscaled PNG input
cap = cv2.VideoCapture(f'{R}/hybrid_office_1080p.mp4'); dec = []
while True:
    ok, im = cap.read()
    if not ok: break
    dec.append(im)
S['encoded_inspection'] = dict(decoded_frames=len(dec), shape=list(dec[0].shape) if dec else None)
ps = []
for f in (0, 40, 80, 119):
    src = cv2.imread(f'{R}/up_hybrid/{f + 1:04d}.png'); mse = float(np.mean((src.astype(np.float32) - dec[f].astype(np.float32)) ** 2))
    ps.append(dict(frame=f, psnr_db=round(10 * np.log10(255 ** 2 / max(mse, 1e-9)), 2)))
    cv2.imwrite(f'{C}/encoded_hybrid_frame_{f:03d}.jpg', dec[f], [cv2.IMWRITE_JPEG_QUALITY, 92])
S['encoded_inspection']['psnr_vs_source'] = ps
json.dump(S, open(f'{L}/summary_hybrid.json', 'w'), indent=1)

# comparison frames
def lab(im, t):
    cv2.putText(im, t, (30, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 0, 0), 8); cv2.putText(im, t, (30, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (255, 255, 255), 3); return im
gap = np.zeros((1920, 16, 3), np.uint8)
SRC = [('BLENDER CYCLES', f'{B}/up_blender'), ('ORIGINAL THREE.JS', f'{B}/up_three'), ('REFINED THREE.JS', f'{RF}/up_refined'), ('HYBRID 2D+BLENDER-BAKED', f'{R}/up_hybrid')]
for f in (0, 40, 60, 80, 100, 119):
    ims = [lab(cv2.imread(f'{d}/{f + 1:04d}.png'), t) for t, d in SRC]
    cv2.imwrite(f'{C}/four_way_frame_{f:03d}.jpg', cv2.resize(np.hstack([ims[0], gap, ims[1], gap, ims[2], gap, ims[3]]), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])
    if f in (0, 40, 80, 119):
        cv2.imwrite(f'{C}/blender_vs_hybrid_frame_{f:03d}.jpg', np.hstack([ims[0], gap, ims[3]]), [cv2.IMWRITE_JPEG_QUALITY, 90])
        cv2.imwrite(f'{C}/original_three_vs_hybrid_frame_{f:03d}.jpg', np.hstack([ims[1], gap, ims[3]]), [cv2.IMWRITE_JPEG_QUALITY, 90])

# 3-way detail crops (identical timestamps and crop windows, 1080x1920 upscaled outputs)
CROPS = dict(character_head_hand=(119, 280, 330, 620, 620), character_walk=(50, 200, 300, 620, 1100), feet_contact=(60, 240, 1450, 450, 420), decanter_whiskey=(80, 0, 1040, 330, 380), tumblers=(0, 150, 1220, 260, 240), lamp_shade=(80, 570, 840, 270, 360),
             magnifier_lens=(119, 600, 810, 330, 330), metal_brass_watch=(80, 540, 1260, 420, 200), character_outline=(119, 330, 560, 480, 480),
             clock_markings=(119, 0, 300, 360, 360), newspaper_text=(119, 380, 1150, 480, 360), shoes_contact=(80, 240, 1560, 450, 360),
             floor_shadows=(60, 160, 1450, 600, 420), rain_window=(30, 560, 200, 480, 600), dust_wall=(80, 570, 90, 480, 390))
rows = []
for name, (f, x, y, w, h) in CROPS.items():
    ims = [cv2.imread(f'{d}/{f + 1:04d}.png')[y:y + h, x:x + w] for _, d in SRC]
    sep = np.zeros((h, 8, 3), np.uint8); row = np.hstack([ims[0], sep, ims[1], sep, ims[2], sep, ims[3]])
    row = cv2.resize(row, (int(row.shape[1] * 300 / h), 300), interpolation=cv2.INTER_AREA)
    cv2.putText(row, f'{name} f{f} (Blender | orig Three | refined Three | HYBRID)', (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4)
    cv2.putText(row, f'{name} f{f} (Blender | orig Three | refined Three | HYBRID)', (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 1)
    rows.append(row)
wmax = max(r.shape[1] for r in rows)
rows = [np.pad(r, ((0, 0), (0, wmax - r.shape[1]), (0, 0))) for r in rows]
for i in range(0, len(rows), 5): cv2.imwrite(f'{C}/detail_crops_4way_{i // 5 + 1}.jpg', np.vstack(rows[i:i + 5]), [cv2.IMWRITE_JPEG_QUALITY, 88])
# contact sheet: all 120 refined frames
th = [cv2.resize(cv2.imread(f'{R}/up_hybrid/{f + 1:04d}.png'), (108, 192), interpolation=cv2.INTER_AREA) for f in range(120)]
for i, t in enumerate(th): cv2.putText(t, str(i), (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
cv2.imwrite(f'{C}/contact_sheet_hybrid.jpg', np.vstack([np.hstack(th[r * 12:(r + 1) * 12]) for r in range(10)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
print(json.dumps({k: S[k] for k in ('hybrid',)}, default=str)[:1800])
print(json.dumps(S.get('original_rerun', {}), default=str)[:800])
print(json.dumps(S.get('temporal', {}), default=str)[:3000])
print(json.dumps(S['encoded_inspection']))
