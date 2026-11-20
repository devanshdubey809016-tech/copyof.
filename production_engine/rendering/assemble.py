"""Assemble rendered shots + voiceover into the final video.

  python3 assemble.py PROJECT_DIR [--name final] [--no-audio] [--captions]

- validates every shot's frames (refuses to encode with missing frames)
- transitions (shot.transition_in): cut (default) | dissolve {frames} (previous shot must be rendered with --tail frames) |
  fade_black {frames} | first shot fade_in / last shot fade_out via plan.fade_in / plan.fade_out (frames)
- Lanczos upscale (plan.output, default 1080x1920), H.264 CRF 18 medium yuv420p, AAC 192k voiceover (unaltered timing),
  optional music bed (plan.music: {file, gain_db}) mixed under the narration
- logs measured stage times / CPU / memory to reports/assembly.json"""
import sys, os, json, glob, time, subprocess, argparse, shutil
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'utilities'))
from monitor import run_monitored


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('project'); ap.add_argument('--name', default='final'); ap.add_argument('--no-audio', action='store_true')
    ap.add_argument('--captions', action='store_true'); ap.add_argument('--crf', type=int, default=18)
    A = ap.parse_args(); P = os.path.abspath(A.project)
    plan = json.load(open(os.path.join(P, 'storyboard', 'shots.json'))); fps = plan.get('fps', 30)
    W, H = plan.get('width', 720), plan.get('height', 1280); OW, OH = plan.get('output', [1080, 1920])
    shots = sorted(plan['shots'], key=lambda s: s['start'])
    seq = os.path.join(P, 'renders', '_sequence'); shutil.rmtree(seq, ignore_errors=True); os.makedirs(seq)
    rep = dict(shots=[], problems=[])
    # timeline continuity
    for a, b in zip(shots, shots[1:]):
        if abs(a['end'] - b['start']) > 1e-6:
            rep['problems'].append(f"timeline gap/overlap between {a['id']} ({a['end']}) and {b['id']} ({b['start']})")
    g = 0; t0 = time.time()
    load = lambda p: np.asarray(Image.open(p).convert('RGB'), np.float32)
    save = lambda a, p: Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).save(p)
    for k, s in enumerate(shots):
        n = int(round((s['end'] - s['start']) * fps)); d = os.path.join(P, 'renders', s['id'])
        nxt = shots[k + 1] if k + 1 < len(shots) else None
        tail = (nxt or {}).get('transition_in', {}).get('frames', 0) if (nxt or {}).get('transition_in', {}).get('type') == 'dissolve' else 0
        frames = [os.path.join(d, f'{i:05d}.png') for i in range(n + tail)]
        miss = [i for i, f in enumerate(frames) if not os.path.exists(f)]
        if miss:
            rep['problems'].append(f"{s['id']}: {len(miss)} missing frames (first {miss[:5]})"); continue
        tin = s.get('transition_in', {}); prev_tail = rep['shots'][-1]['tail_frames'] if rep['shots'] else []
        for i in range(n):
            dst = os.path.join(seq, f'{g:05d}.png'); src = frames[i]; img = None
            if tin.get('type') == 'dissolve' and i < len(prev_tail):
                w = (i + 1) / (len(prev_tail) + 1); img = load(prev_tail[i]) * (1 - w) + load(src) * w
            elif tin.get('type') == 'fade_black' and i < tin.get('frames', 8):
                img = load(src) * ((i + 1) / (tin.get('frames', 8) + 1))
            if nxt and nxt.get('transition_in', {}).get('type') == 'fade_black' and i >= n - nxt['transition_in'].get('frames', 8):
                img = (img if img is not None else load(src)) * ((n - i) / (nxt['transition_in'].get('frames', 8) + 1))
            if k == 0 and i < plan.get('fade_in', 0):
                img = (img if img is not None else load(src)) * ((i + 1) / (plan['fade_in'] + 1))
            if k == len(shots) - 1 and i >= n - plan.get('fade_out', 0):
                img = (img if img is not None else load(src)) * ((n - i) / (plan['fade_out'] + 1))
            if img is not None:
                save(img, dst)
            else:
                os.symlink(src, dst)
            g += 1
        rep['shots'].append(dict(id=s['id'], frames=n, tail=tail, tail_frames=frames[n:n + tail], start_frame=g - n))
    for s in rep['shots']:
        s.pop('tail_frames', None)
    rep['sequence_frames'] = g; rep['sequence_s'] = round(time.time() - t0, 2)
    if rep['problems'] and any('missing' in p for p in rep['problems']):
        print(json.dumps(rep, indent=1)); sys.exit(3)
    # audio
    vo = [f for f in glob.glob(os.path.join(P, 'voiceover', '*')) if f.lower().endswith(('.wav', '.mp3', '.m4a', '.aac', '.flac', '.ogg'))]
    dur_v = g / fps; aud_args = ''; dur_a = None
    if vo and not A.no_audio:
        dur_a = float(subprocess.run(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{vo[0]}"', shell=True, capture_output=True, text=True).stdout)
        rep['voiceover_s'] = dur_a; rep['video_s'] = dur_v; rep['av_diff_frames'] = round((dur_v - dur_a) * fps, 2)
        if dur_v + 1 / fps < dur_a:
            rep['problems'].append(f'video ({dur_v:.3f}s) shorter than voiceover ({dur_a:.3f}s): narration would be cut')
        m = plan.get('music')
        if m:
            aud_args = (f'-i "{vo[0]}" -i "{os.path.join(P, m["file"])}" -filter_complex "[2:a]volume={m.get("gain_db", -22)}dB,apad[mb];[1:a]apad[v];[v][mb]amix=inputs=2:normalize=0:duration=first[a]" '
                        f'-map 0:v -map "[a]" -c:a aac -b:a 192k -t {dur_v:.3f}')
        else:
            aud_args = f'-i "{vo[0]}" -map 0:v -map 1:a -c:a aac -b:a 192k -af apad -t {dur_v:.3f}'
    vf = f'scale={OW}:{OH}:flags=lanczos+accurate_rnd+full_chroma_int'
    if A.captions:
        ass = os.path.join(P, 'renders', 'captions.ass'); make_captions(P, ass, OW, OH)
        vf += f",ass={ass}"
    os.makedirs(os.path.join(P, 'final'), exist_ok=True); out = os.path.join(P, 'final', f'{A.name}.mp4')
    cmd = (f'ffmpeg -v error -y -framerate {fps} -i "{seq}/%05d.png" {aud_args} -vf "{vf}" -c:v libx264 -preset medium -crf {A.crf} -pix_fmt yuv420p '
           f'-r {fps} -movflags +faststart "{out}"')
    rep['encode'] = run_monitored('upscale_encode', cmd, os.path.join(P, 'reports'))
    rep['output'] = os.path.relpath(out, P); rep['output_mb'] = round(os.path.getsize(out) / 2**20, 2)
    json.dump(rep, open(os.path.join(P, 'reports', 'assembly.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k != 'shots'}, indent=1))


def make_captions(P, path, OW, OH):
    va = json.load(open(os.path.join(P, 'analysis', 'vo_analysis.json')))
    ts = lambda t: f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}'
    L = ['[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {OW}', f'PlayResY: {OH}', '', '[V4+ Styles]',
         'Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, Outline, Shadow, Alignment, MarginL, MarginR, MarginV',
         f'Style: Default,DejaVu Sans,{int(OH * 0.028)},&H00FFFFFF,&H00000000,&H64000000,1,4,0,2,{int(OW * 0.08)},{int(OW * 0.08)},{int(OH * 0.2)}', '', '[Events]',
         'Format: Layer, Start, End, Style, Text']
    for s in va['sentences']:
        L.append(f"Dialogue: 0,{ts(s['start'])},{ts(s['end'] + 0.15)},Default,{s['text']}")
    open(path, 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
