"""Assemble rendered shots + voiceover into the final video.

  python3 assemble.py PROJECT_DIR [--name final] [--no-audio] [--no-captions]

- validates every shot's frames (refuses to encode with missing frames)
- transitions (shot.transition_in): cut (default) | dissolve {frames} (previous shot must be rendered with --tail frames) |
  fade_black {frames} | first shot fade_in / last shot fade_out via plan.fade_in / plan.fade_out (frames)
- Lanczos upscale (plan.output, default 1080x1920), H.264 CRF 18 medium yuv420p, AAC 192k voiceover (unaltered timing),
  music bed (plan.music: {file, gain_db}) + synthesised SFX (shots[].sfx / plan.sfx, see audio/sfx_synth.py) mixed under the narration;
  both are MANDATORY for every video (user rule 2026-11-22): a missing layer is reported in rep.problems
- logs measured stage times / CPU / memory to reports/assembly.json"""
import sys, os, json, glob, time, subprocess, argparse, shutil
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'utilities'))
from monitor import run_monitored


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('project'); ap.add_argument('--name', default='final'); ap.add_argument('--no-audio', action='store_true')
    ap.add_argument('--no-captions', action='store_true'); ap.add_argument('--no-sfx-render', action='store_true', help='tests only: skip SFX'); ap.add_argument('--crf', type=int, default=18)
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
        m = plan.get('music'); inputs = [f'-i "{vo[0]}"']; chain = ['[1:a]apad[v0]']; labels = ['[v0]']
        if m:       # music bed: mastered ~ -28 LUFS by tools/make_music.py (about 12 dB under the -16 LUFS voiceover), so gain_db defaults to 0
            inputs.append(f'-i "{os.path.join(P, m["file"])}"'); k = len(inputs)
            chain.append(f'[{k}:a]volume={m.get("gain_db", 0)}dB,apad[mb]'); labels.append('[mb]')
        else:
            rep['problems'].append('MANDATORY audio missing: no music bed (plan.music) — every video needs background music')
        sfx = list(plan.get('sfx', [])); st = {r['id']: r['start_frame'] / fps for r in rep['shots']}
        for s_ in shots:
            for e in s_.get('sfx', []):
                sfx.append(dict(e, t=st[s_['id']] + (e['f'] / fps if 'f' in e else e.get('t', 0))))
        if sfx and not A.no_sfx_render:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audio'))
            import sfx_synth; from scipy.io import wavfile
            fx = sfx_synth.mix(sfx, dur_v, fps); fxp = os.path.join(P, 'renders', 'sfx_track.wav')
            wavfile.write(fxp, sfx_synth.SR, fx.T.astype(np.float32)); inputs.append(f'-i "{fxp}"'); k = len(inputs)
            chain.append(f'[{k}:a]apad[fx]'); labels.append('[fx]'); rep['sfx_count'] = len(sfx)
        else:
            rep['problems'].append('MANDATORY audio missing: no sound effects (shot "sfx" lists / plan.sfx) — every video needs SFX on its key actions')
        chain.append(f'{"".join(labels)}amix=inputs={len(labels)}:normalize=0:duration=first,aresample=192000,alimiter=limit=0.85:attack=1:release=60:level=disabled,aresample=48000[a]')
        aud_args = ' '.join(inputs) + f' -filter_complex "{";".join(chain)}" -map 0:v -map "[a]" -c:a aac -b:a 192k -t {dur_v:.3f}'
    vf = f'scale={OW}:{OH}:flags=lanczos+accurate_rnd+full_chroma_int'
    if not A.no_captions:      # captions are mandatory (user rule, 2026-11-21); --no-captions only for tests
        ass = os.path.join(P, 'renders', 'captions.ass'); make_captions(P, ass, OW, OH)
        vf += f",ass={ass}"
    os.makedirs(os.path.join(P, 'final'), exist_ok=True); out = os.path.join(P, 'final', f'{A.name}.mp4')
    cmd = (f'ffmpeg -v error -y -framerate {fps} -i "{seq}/%05d.png" {aud_args} -vf "{vf}" -c:v libx264 -preset medium -crf {A.crf} -pix_fmt yuv420p '
           f'-r {fps} -movflags +faststart "{out}"')
    rep['encode'] = run_monitored('upscale_encode', cmd, os.path.join(P, 'reports'))
    rep['output'] = os.path.relpath(out, P); rep['output_mb'] = round(os.path.getsize(out) / 2**20, 2)
    json.dump(rep, open(os.path.join(P, 'reports', 'assembly.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k != 'shots'}, indent=1))


CAPTION_STYLE = dict(font='Montserrat', weight_bold=True, size=0.040, outline=0.0056, shadow=0.0022, fill=(255, 255, 255), outline_col=(14, 12, 10),
                     accent=(255, 201, 74), max_words=4, max_chars=18, margin_x=0.09)


def _ass_col(rgb, a=0):
    return f'&H{a:02X}{rgb[2]:02X}{rgb[1]:02X}{rgb[0]:02X}'


def caption_phrases(words, max_words=4, max_chars=18):
    """Group word timings into short phrases: break after punctuation, at pauses > 0.25 s, or at the size limits."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        txt = ' '.join(x['w'] for x in cur); nxt = words[i + 1] if i + 1 < len(words) else None
        brk = (nxt is None or w['w'][-1:] in ',.;:!?\u2014"' or (nxt['start'] - w['end']) > 0.25 or len(cur) >= max_words
               or len(txt) + 1 + len(nxt['w']) > max_chars * 2)
        if brk:
            out.append(cur); cur = []
    merged = []                       # no orphan single short words: glue them to the previous phrase when it is short
    for ph in out:
        if merged and len(ph) == 1 and len(ph[0]['w']) <= 4 and len(merged[-1]) < 4 and ph[0]['start'] - merged[-1][-1]['end'] < 0.2:
            merged[-1] = merged[-1] + ph
        else:
            merged.append(ph)
    return merged


def make_captions(P, path, OW, OH):
    """Burnt-in captions (mandatory for every video): short word-timed phrases, white with a heavy dark outline, the spoken word
    in the video's accent colour with a small pop. Vertical position per shot from shots.json `caption.y` (fraction of the frame
    height, chosen so the caption never covers faces, hands or the story object); horizontal safe margins for phone UIs."""
    va = json.load(open(os.path.join(P, 'analysis', 'vo_analysis.json'))); plan = json.load(open(os.path.join(P, 'storyboard', 'shots.json')))
    st = {**CAPTION_STYLE, **(plan.get('captions') or {}).get('override', {})}
    shots = sorted(plan['shots'], key=lambda s: s['start'])
    def y_at(t):
        for s in shots:
            if s['start'] - 1e-6 <= t < s['end']: return (s.get('caption') or {}).get('y', 0.74)
        return 0.74
    ts = lambda t: f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}'
    fs = int(OH * st['size']); ol = max(2, round(OH * st['outline'])); sh = max(1, round(OH * st['shadow'])); mx = int(OW * st['margin_x'])
    L = ['[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {OW}', f'PlayResY: {OH}', 'WrapStyle: 0', 'ScaledBorderAndShadow: yes', '', '[V4+ Styles]',
         'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
         f"Style: Cap,{st['font']},{fs},{_ass_col(st['fill'])},{_ass_col(st['accent'])},{_ass_col(st['outline_col'])},{_ass_col((0, 0, 0), 0x70)},{-1 if st['weight_bold'] else 0},0,0,0,100,100,0,0,1,{ol},{sh},5,{mx},{mx},0,1",
         '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    words = [w for w in va['words'] if w.get('w')]
    acc = '\\c' + _ass_col(st['accent']) + '&'; wht = '\\c' + _ass_col(st['fill']) + '&'
    for ph in caption_phrases(words, st['max_words'], st['max_chars']):
        t0 = ph[0]['start']; t_end = ph[-1]['end'] + 0.12
        nxt = next((w for w in words if w['start'] > ph[-1]['start'] + 1e-6), None)
        if nxt is not None: t_end = min(t_end + 0.25, nxt['start'] - 0.01) if nxt['start'] - ph[-1]['end'] < 0.6 else t_end
        y = int(OH * y_at(t0)); pos = f'\\an5\\pos({OW // 2},{y})'
        toks = [w['w'] for w in ph]
        if len(' '.join(toks)) > st['max_chars']:          # two balanced lines
            best = min(range(1, len(toks)), key=lambda k: abs(len(' '.join(toks[:k])) - len(' '.join(toks[k:]))))
            brk = best
        else:
            brk = None
        for k, w in enumerate(ph):
            a = w['start'] if k else t0; b = ph[k + 1]['start'] if k + 1 < len(ph) else t_end
            if b - a < 0.01: continue
            parts = []
            for m, tk in enumerate(toks):
                if brk is not None and m == brk: parts.append('\\N')
                elif m: parts.append(' ')
                parts.append('{' + (acc if m == k else wht) + '}' + tk.replace('{', '(').replace('}', ')'))
            pop = '\\fscx112\\fscy112\\t(0,90,\\fscx100\\fscy100)' if k == 0 else ''
            fade = '\\fad(70,0)' if k == 0 else ''
            L.append(f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{{{pos}{pop}{fade}}}" + ''.join(parts))
    open(path, 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
