#!/usr/bin/env python3
"""Burn word-timed captions (house style) onto an already-rendered video, with no Blender re-render. Takes about a minute.

  python3 tools/burn_captions.py VIDEO --script script.txt [--out out.mp4] [--y 0.66] [--ys "0:0.66,32.1:0.62"] [--ass-only]

1. Takes the audio from VIDEO and gets word timings with faster-whisper (small.en). The timings are aligned to the script, so the
   captions keep the script's spelling ("8:15 a.m.", "Tsutomu", "ninety-three").
2. Groups the words into short phrases (assemble.caption_phrases), then glues one-word orphans back onto their phrase.
3. Writes an .ass file in the house style (production_engine/rendering/assemble.py CAPTION_STYLE: bold white, heavy dark outline,
   spoken word in the accent colour with a small pop). Long phrases split into two balanced lines.
4. Burns it with ffmpeg/libass (video re-encode only: CRF 16, audio stream copied unchanged).

The video must be CLEAN (rendered without captions); this tool cannot remove captions that are already burnt in.
Vertical position: fraction of frame height (centre of the text). Shorts safe zone: 0.58-0.70. The bottom ~20 % is covered by
the YouTube/Instagram UI (title, buttons), so captions never go below 0.72. --ys sets a different y from a given time (per shot).
"""
import argparse, difflib, json, os, re, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'production_engine', 'rendering'))
from assemble import CAPTION_STYLE, caption_phrases, _ass_col   # noqa: E402

FONT_DIR = os.path.join(HERE, '..', 'blender_standalone', 'template', 'fonts')
FONT_NAME = 'Poppins'          # static bold face shipped in the template (OFL)


def probe(video):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', video],
                         capture_output=True, text=True).stdout.strip().split(',')
    return int(out[0]), int(out[1])


def word_timings(video):
    from faster_whisper import WhisperModel
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-vn', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    m = WhisperModel('small.en', device='cpu', compute_type='int8')
    segs, _ = m.transcribe(x, word_timestamps=True, beam_size=5, language='en', condition_on_previous_text=False)
    return [dict(w=w.word.strip(), start=float(w.start), end=float(w.end)) for s in segs for w in s.words if w.word.strip()]


def align_to_script(asr, script):
    """Script tokens carry the text; ASR words carry the timing. Unmatched script tokens are interpolated."""
    toks = script.split()
    norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
    sm = difflib.SequenceMatcher(a=[norm(t) for t in toks], b=[norm(w['w']) for w in asr], autojunk=False)
    tim = [None] * len(toks)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            tim[a + k] = (asr[b + k]['start'], asr[b + k]['end'])
    for op, a0, a1, b0, b1 in sm.get_opcodes():          # replaced spans ("8:15 a.m." vs "8 .15 am.") share the ASR span
        if op == 'replace' and b1 > b0:
            s, e = asr[b0]['start'], asr[b1 - 1]['end']
            for k in range(a0, a1):
                f0 = (k - a0) / (a1 - a0); f1 = (k - a0 + 1) / (a1 - a0)
                tim[k] = (s + (e - s) * f0, s + (e - s) * f1)
    known = [i for i, t in enumerate(tim) if t]
    for i, t in enumerate(tim):                          # leftovers: squeeze between neighbours
        if t is None:
            p = max([k for k in known if k < i], default=None); n = min([k for k in known if k > i], default=None)
            s = tim[p][1] if p is not None else (tim[n][0] - 0.3 if n is not None else 0)
            e = tim[n][0] if n is not None else s + 0.3
            tim[i] = (s, max(s + 0.05, e))
    matched = sum(1 for a, b, n in sm.get_matching_blocks() for _ in range(n))
    return [dict(w=t, start=round(a, 3), end=round(b, 3)) for t, (a, b) in zip(toks, tim)], matched / max(1, len(toks))


def build_ass(words, W, H, y_of, st):
    phs = []
    for ph in caption_phrases(words, 4, 12):
        if phs and len(ph) == 1 and len(' '.join(w['w'] for w in phs[-1] + ph)) <= 28 and ph[0]['start'] - phs[-1][-1]['end'] < 0.3:
            phs[-1] = phs[-1] + ph
        else:
            phs.append(ph)
    weak = {'the', 'a', 'an', 'on', 'at', 'to', 'of', 'from', 'in', 'into', 'and', 'over', 'across', 'his', 'her', 'my', 'with', 'for', 'one'}
    for i in range(len(phs) - 1):                      # never end a phrase on an article / preposition ("train home..." stays together)
        while len(phs[i]) > 1 and phs[i][-1]['w'].lower().strip(',.') in weak and phs[i][-1]['w'][-1:] not in ',.;:!?':
            phs[i + 1].insert(0, phs[i].pop())
    ts = lambda t: f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}'
    fs = int(H * st['size']); ol = max(2, round(H * st['outline'])); sh = max(1, round(H * st['shadow'])); mx = int(W * st['margin_x'])
    L = ['[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {W}', f'PlayResY: {H}', 'WrapStyle: 0', 'ScaledBorderAndShadow: yes', '', '[V4+ Styles]',
         'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
         f"Style: Cap,{FONT_NAME},{fs},{_ass_col(st['fill'])},{_ass_col(st['accent'])},{_ass_col(st['outline_col'])},{_ass_col((0, 0, 0), 0x70)},-1,0,0,0,100,100,0,0,1,{ol},{sh},5,{mx},{mx},0,1",
         '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    acc = '\\c' + _ass_col(st['accent']) + '&'; wht = '\\c' + _ass_col(st['fill']) + '&'
    for ph in phs:
        t0 = ph[0]['start']; t_end = ph[-1]['end'] + 0.12
        nxt = next((w for w in words if w['start'] > ph[-1]['start'] + 1e-6), None)
        if nxt is not None and nxt['start'] - ph[-1]['end'] < 0.6:
            t_end = min(t_end + 0.25, nxt['start'] - 0.01)
        pos = f'\\an5\\pos({W // 2},{int(H * y_of(t0))})'
        toks = [w['w'] for w in ph]
        brk = None
        if len(' '.join(toks)) > 18 and len(toks) > 1:     # two balanced lines on a 9:16 frame (~19 chars fit one line)
            brk = min(range(1, len(toks)), key=lambda k: abs(len(' '.join(toks[:k])) - len(' '.join(toks[k:]))))
        for k, w in enumerate(ph):
            a = w['start'] if k else t0; b = ph[k + 1]['start'] if k + 1 < len(ph) else t_end
            if b - a < 0.01:
                continue
            parts = []
            for m, tk in enumerate(toks):
                parts.append('\\N' if (brk is not None and m == brk) else (' ' if m else ''))
                parts.append('{' + (acc if m == k else wht) + '}' + tk.replace('{', '(').replace('}', ')'))
            pop = '\\fscx112\\fscy112\\t(0,90,\\fscx100\\fscy100)' if k == 0 else ''
            fade = '\\fad(70,0)' if k == 0 else ''
            L.append(f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{{{pos}{pop}{fade}}}" + ''.join(parts))
    return '\n'.join(L) + '\n', phs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('--script', required=True)
    ap.add_argument('--out'); ap.add_argument('--y', type=float, default=0.64)
    ap.add_argument('--ys', default='', help='per-time y: "t:y,t:y" (seconds:fraction)')
    ap.add_argument('--words', help='use this word-timing json instead of running ASR')
    ap.add_argument('--ass-only', action='store_true')
    a = ap.parse_args()
    W, H = probe(a.video)
    script = re.sub(r'\s+', ' ', open(a.script, encoding='utf-8').read()).strip()
    if a.words:
        words = json.load(open(a.words)); cover = 1.0
    else:
        words, cover = align_to_script(word_timings(a.video), script)
    if cover < 0.85:
        print(f'WARNING: only {cover:.0%} of script words matched the audio; check the captions.')
    ys = sorted((float(p.split(':')[0]), float(p.split(':')[1])) for p in a.ys.split(',') if p.strip())
    def y_of(t):
        y = a.y
        for t0, v in ys:
            if t >= t0 - 1e-6:
                y = v
        return min(y, 0.72)                       # never inside the Shorts UI zone
    ass, phs = build_ass(words, W, H, y_of, dict(CAPTION_STYLE))
    base = os.path.splitext(a.out or a.video)[0]
    ass_path = (base if a.out else base + '_captions') + '.ass'
    open(ass_path, 'w', encoding='utf-8').write(ass)
    json.dump(words, open(ass_path[:-4] + '_words.json', 'w'), indent=0)
    print(f'{len(phs)} phrases, script match {cover:.0%} -> {ass_path}')
    if a.ass_only:
        return
    out = a.out or base + '_captioned.mp4'
    esc = lambda p: p.replace('\\', '/').replace(':', '\\:').replace("'", "\\'")
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', a.video, '-vf', f"ass='{esc(ass_path)}':fontsdir='{esc(os.path.abspath(FONT_DIR))}'",
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', out]
    subprocess.run(cmd, check=True)
    print('wrote', out)


if __name__ == '__main__':
    main()
