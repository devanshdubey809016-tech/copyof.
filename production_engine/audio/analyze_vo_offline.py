"""OFFLINE copy of analyze_vo.py (video_011): same outputs, ASR replaced by --asr-json.\n\nVoiceover intake: the voiceover is the timing authority.

  python3 analyze_vo.py PROJECT_DIR [--model small.en|small|medium] [--fps 30]

Reads PROJECT_DIR/script/script.txt (or .md) and the single audio file in PROJECT_DIR/voiceover/. Writes PROJECT_DIR/analysis/:
  vo_analysis.json   duration, loudness (EBU R128), pauses, every script word with start/end (Whisper word timestamps aligned to
                     the script text), sentences with start/end, match rate
  timing_sheet.md    compact sentence timeline for storyboarding (read this instead of the raw JSON)
  vo_envelope.json   RMS envelope per video frame (optional lip/gesture sync)
The narration audio is never modified here."""
import sys, os, re, json, glob, subprocess, argparse, difflib, time
import numpy as np


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)


def norm(w):
    w = w.lower().replace('’', "'")
    w = re.sub(r"[^a-z0-9']+", '', w)
    return w.strip("'")


def loudness(path):
    r = sh(f'ffmpeg -hide_banner -nostats -i "{path}" -filter_complex ebur128=peak=true -f null - 2>&1')
    txt = r.stdout + r.stderr
    g = lambda k: (re.findall(rf'{k}:\s+(-?[\d.]+)', txt) or [None])[-1]
    return dict(integrated_lufs=float(g('I') or 'nan'), lra_lu=float(g('LRA') or 'nan'), true_peak_dbtp=float(g('Peak') or 'nan'))


def silences(path, db=-38, d=0.18):
    r = sh(f'ffmpeg -hide_banner -nostats -i "{path}" -af silencedetect=noise={db}dB:d={d} -f null - 2>&1')
    txt = r.stdout + r.stderr
    st = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', txt)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', txt)]
    return [dict(start=round(max(a, 0), 3), end=round(b, 3), dur=round(b - max(a, 0), 3)) for a, b in zip(st, en)]


def asr_words(path, x, fps_env=100):
    """Group sherpa-onnx tokens into words, then snap every word boundary to the nearest energy minimum (+-0.2 s) of the audio.
    Token emission times of the streaming ASR jitter by up to +-0.2 s; the envelope minima are the real word gaps."""
    d = json.load(open(path)); words = []
    for tk, ts in zip(d['tokens'], d['ts']):
        if tk.startswith(' ') or not words: words.append(dict(w=tk.strip(), ts=[ts]))
        else: words[-1]['w'] += tk; words[-1]['ts'].append(ts)
    words = [w for w in words if w['w']]
    hop = 160; n = len(x) // hop
    env = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2)) for i in range(n)]); k = np.hanning(5); env = np.convolve(env, k / k.sum(), 'same')
    def snap(t, r=0.2):
        a = max(int((t - r) * fps_env), 0); b = min(int((t + r) * fps_env) + 1, n)
        return (a + int(np.argmin(env[a:b]))) / fps_env if b > a else t
    st = [w['ts'][0] for w in words]
    bounds = [snap(0.5 * (words[i]['ts'][-1] + 0.1 + st[i + 1])) for i in range(len(words) - 1)]   # boundary between word i and i+1
    out = []
    for i, w in enumerate(words):
        s = max(st[i] - 0.05, 0.0) if i == 0 else bounds[i - 1]
        e = (w['ts'][-1] + 0.2) if i == len(words) - 1 else bounds[i]
        out.append(dict(w=w['w'].lower(), s=s, e=max(e, s + 0.05), p=1.0))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('project'); ap.add_argument('--model', default='small.en'); ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--language', default=None); ap.add_argument('--asr-json', required=True)
    A = ap.parse_args(); P = os.path.abspath(A.project); T0 = time.time()
    scr = [f for f in glob.glob(os.path.join(P, 'script', '*')) if f.endswith(('.txt', '.md'))]
    aud = [f for f in glob.glob(os.path.join(P, 'voiceover', '*')) if f.lower().endswith(('.wav', '.mp3', '.m4a', '.aac', '.flac', '.ogg'))]
    assert scr and len(aud) == 1, f'need script/*.txt and exactly one voiceover file (found {scr}, {aud})'
    script = open(scr[0], encoding='utf-8').read(); audio = aud[0]
    out = os.path.join(P, 'analysis'); os.makedirs(out, exist_ok=True)
    pr = json.loads(sh(f'ffprobe -v error -show_entries format=duration:stream=sample_rate,channels,codec_name -of json "{audio}"').stdout)
    dur = float(pr['format']['duration']); st = pr['streams'][0]
    # 16 kHz mono float for analysis
    wav = os.path.join(out, '_vo16k.wav'); sh(f'ffmpeg -v error -y -i "{audio}" -ac 1 -ar 16000 "{wav}"')
    import wave
    with wave.open(wav) as wf:
        x = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
    # OFFLINE variant: word timings come from a token-timestamp ASR dump (--asr-json) instead of faster-whisper (HF is blocked in some sandboxes)
    t = time.time(); hyp = asr_words(A.asr_json, x); info = type('I', (), dict(language='en'))()
    asr_s = time.time() - t
    # align script tokens to recognised tokens
    toks = [(m.group(0), m.start()) for m in re.finditer(r"[^\s]+", script)]
    sw = [norm(x) for x, _ in toks]; hw = [norm(h['w']) for h in hyp]
    sm = difflib.SequenceMatcher(a=sw, b=hw, autojunk=False)
    times = [None] * len(sw)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            times[a + k] = (hyp[b + k]['s'], hyp[b + k]['e'])
    for op, a0, a1, b0, b1 in sm.get_opcodes():           # replaced spans (numbers, names): spread over the recognised span
        if op == 'replace' and b1 > b0:
            s0, e0 = hyp[b0]['s'], hyp[b1 - 1]['e']
            for k in range(a0, a1):
                f0 = (k - a0) / (a1 - a0); f1 = (k - a0 + 1) / (a1 - a0); times[k] = (s0 + (e0 - s0) * f0, s0 + (e0 - s0) * f1)
    matched = sum(1 for x in times if x is not None)
    # interpolate unmatched words between neighbours
    known = [i for i, x in enumerate(times) if x]
    for i in range(len(times)):
        if times[i] is None and known:
            pv = max([k for k in known if k < i], default=None); nx = min([k for k in known if k > i], default=None)
            s0 = times[pv][1] if pv is not None else 0.0; e0 = times[nx][0] if nx is not None else dur
            span = [j for j in range(len(times)) if (pv is None or j > pv) and (nx is None or j < nx)]; k = span.index(i)
            times[i] = (s0 + (e0 - s0) * k / len(span), s0 + (e0 - s0) * (k + 1) / len(span))
    words = [dict(w=toks[i][0], start=round(times[i][0], 3), end=round(times[i][1], 3), matched=bool(sw[i] and i in set(known))) for i in range(len(toks))]
    # hand-check pass: snap each sentence boundary to the real quiet gap (longest run < -28 dB re p95 within +-0.4 s; >= 40 ms)
    _hop = 80; _e = np.array([np.sqrt(np.mean(x[i:i + _hop] ** 2)) + 1e-9 for i in range(0, len(x) - _hop, _hop)]); _db = 20 * np.log10(_e); _db -= np.percentile(_db, 95)
    def _gap(c, r=0.4):
        a = max(int((c - r) / 0.005), 0); b = min(int((c + r) / 0.005), len(_db)); runs = []; cur = None
        for i in range(a, b):
            if _db[i] < -28: cur = [i, i] if cur is None else [cur[0], i]
            elif cur: runs.append(cur); cur = None
        if cur: runs.append(cur)
        runs = [q for q in runs if (q[1] - q[0] + 1) * 0.005 >= 0.04]
        if not runs: return None
        q = max(runs, key=lambda q: (q[1] - q[0], -abs((q[0] + q[1]) * 0.0025 - c))); return q[0] * 0.005, (q[1] + 1) * 0.005
    _ends = [i for i, (tok, _) in enumerate(toks) if re.search(r'[.!?…][\"”’)\]]*$', tok)]
    for i in _ends[:-1]:
        g = _gap(words[i]['end'])
        if g: words[i]['end'] = round(g[0], 3); words[i + 1]['start'] = round(g[1], 3)
    words[-1]['end'] = round(min(words[-1]['end'], dur), 3)
    # sentences (script punctuation), paragraphs
    sents = []; cur = []
    for i, (tok, pos) in enumerate(toks):
        cur.append(i)
        if re.search(r'[.!?…]["”’)\]]*$', tok) or i == len(toks) - 1:
            sents.append(cur); cur = []
    S = [dict(i=k + 1, text=' '.join(toks[j][0] for j in s), start=words[s[0]]['start'], end=words[s[-1]]['end']) for k, s in enumerate(sents)]
    pauses = silences(audio)
    for k in range(len(S) - 1):
        S[k]['gap_after'] = round(S[k + 1]['start'] - S[k]['end'], 3)
    # RMS envelope per frame
    hop = 16000 // A.fps; env = [float(np.sqrt(np.mean(x[i:i + hop] ** 2)) if i < len(x) else 0) for i in range(0, int(dur * 16000) + hop, hop)]
    mx = max(env) or 1
    json.dump(dict(fps=A.fps, rms=[round(v / mx, 4) for v in env]), open(os.path.join(out, 'vo_envelope.json'), 'w'))
    res = dict(script=os.path.relpath(scr[0], P), audio=os.path.relpath(audio, P), duration_s=round(dur, 3), frames_at_fps=int(round(dur * A.fps)), fps=A.fps,
               audio_stream=st, loudness=loudness(audio), asr=dict(model='sherpa-zipformer-en-2023-06-26(offline)', language=info.language, seconds=round(asr_s, 1), words=len(hyp)),
               match_rate=round(matched / max(len(sw), 1), 3), speech_start=words[0]['start'] if words else 0, speech_end=words[-1]['end'] if words else dur,
               pauses=pauses, sentences=S, words=words, analysis_s=round(time.time() - T0, 1))
    json.dump(res, open(os.path.join(out, 'vo_analysis.json'), 'w'), indent=1)
    L = [f"# Voiceover timing sheet\n", f"Duration **{dur:.2f} s** ({res['frames_at_fps']} frames @ {A.fps}) · loudness {res['loudness']['integrated_lufs']} LUFS, peak {res['loudness']['true_peak_dbtp']} dBTP · script/ASR match {res['match_rate']*100:.1f}%\n",
         f"Speech {res['speech_start']:.2f}–{res['speech_end']:.2f} s\n", '| # | start | end | dur | gap after | sentence |', '|---|---|---|---|---|---|']
    for s in S:
        L.append(f"| {s['i']} | {s['start']:.2f} | {s['end']:.2f} | {s['end']-s['start']:.2f} | {s.get('gap_after', 0):.2f} | {s['text']} |")
    L.append('\nPauses ≥ 0.18 s: ' + ', '.join(f"{p['start']:.2f}+{p['dur']:.2f}" for p in pauses))
    open(os.path.join(out, 'timing_sheet.md'), 'w').write('\n'.join(L) + '\n')
    os.remove(wav)
    print(json.dumps(dict(duration=res['duration_s'], sentences=len(S), match_rate=res['match_rate'], lufs=res['loudness']['integrated_lufs'], seconds=res['analysis_s'])))


if __name__ == '__main__':
    main()
