#!/usr/bin/env python3
"""Build the audio + timing data for a standalone Blender video repo.

  python3 tools/make_standalone_audio.py OUT_REPO_DIR --vo voiceover.mp3 [--vo-analysis projects/video_NNN/analysis/vo_analysis.json]
         [--score OUT_REPO_DIR/data/moods.json | --music music.mp3] [--music-gain-db 0] [--sfx sfx.json] [--duration SEC]

--score (preferred, user rule 2026-11-28): the story's mood segments [{t0,t1,mood,in?,intensity?,ambience?,ambience_db?}] — the SAME file scene.py
reads for the mood looks — become a mood-changing score (production_engine/audio/score_synth.py) plus scene ambience beds
(e.g. "ambience": "amb_rain"). One flat music track for a whole video is no longer allowed.

Writes into OUT_REPO_DIR:
  audio.wav            48 kHz stereo 16-bit: voiceover (unaltered timing and gain) + music bed + synthesised SFX, limited to -1 dBFS peaks.
                       Length = duration (default: voiceover length + 0.5 s) — scene.py reads it, so video and audio match exactly.
  data/mouth.json      per-frame (30 fps) voice level 0..1 for lip flap.
  data/captions.json   word-timed caption phrases [{t0,t1,y,words:[{w,t0,t1}]}] (same phrasing rules as assemble.py), if --vo-analysis is given.
sfx.json: [{"t": 3.2, "kind": "click", "gain_db": -8, "pan": 0}, ...]  (kinds: production_engine/audio/sfx_synth.py --list)"""
import argparse, json, os, subprocess, sys, tempfile
import numpy as np
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'production_engine', 'audio'))
sys.path.insert(0, os.path.join(HERE, '..', 'production_engine', 'rendering'))
SR, FPS = 48000, 30


def load(path, sr=SR):
    tmp = tempfile.mktemp(suffix='.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-ac', '2', '-ar', str(sr), '-f', 'wav', '-acodec', 'pcm_f32le', tmp], check=True)
    r, y = wavfile.read(tmp); os.remove(tmp)
    return y.astype(np.float64).T


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--vo'); ap.add_argument('--vo-analysis'); ap.add_argument('--music'); ap.add_argument('--music-gain-db', type=float, default=0.0)
    ap.add_argument('--sfx'); ap.add_argument('--duration', type=float); ap.add_argument('--caption-y', type=float, default=0.84)
    ap.add_argument('--score'); ap.add_argument('--bed-out', help='also write the music+ambience+SFX bed alone (for level checks)')
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, 'data'), exist_ok=True)
    vo = load(a.vo) if a.vo else np.zeros((2, 0))
    dur = a.duration or (vo.shape[1] / SR + 0.5)
    N = int(round(dur * FPS)) * SR // FPS
    mix = np.zeros((2, N))
    mix[:, :min(N, vo.shape[1])] += vo[:, :N]
    if a.music:
        m = load(a.music) * 10 ** (a.music_gain_db / 20)
        mix[:, :min(N, m.shape[1])] += m[:, :N]
    sfx = json.load(open(a.sfx)) if a.sfx else []
    if a.score:
        import score_synth
        from scipy.signal import resample_poly
        segs = json.load(open(a.score)); segs = segs['segments'] if isinstance(segs, dict) else segs
        sm = score_synth.compose_score(dict(duration=dur, seed=7, segments=segs))
        sm = resample_poly(sm, 160, 147, axis=1) * 10 ** (a.music_gain_db / 20)
        mix[:, :min(N, sm.shape[1])] += sm[:, :N]
        for sg in segs:                                         # scene ambience beds
            if sg.get('ambience'):
                for amb in (sg['ambience'] if isinstance(sg['ambience'], list) else [sg['ambience']]):
                    sfx.append(dict(t=sg['t0'], kind=amb, params=dict(d=max(0.5, min(sg['t1'], dur) - sg['t0'] + 0.6)), gain_db=sg.get('ambience_db', -20)))
    if sfx:
        import sfx_synth
        fx = sfx_synth.mix(sfx, dur, FPS)                       # 44.1 kHz -> resample to 48 kHz
        from scipy.signal import resample_poly
        fx = resample_poly(fx, 160, 147, axis=1)
        mix[:, :min(N, fx.shape[1])] += fx[:, :N]
    # never touch the voice: where VO + bed would clip, only the bed (music/ambience/SFX) is turned down locally
    vo_full = np.zeros((2, N)); vo_full[:, :min(N, vo.shape[1])] = vo[:, :N]
    bed = mix - vo_full
    head = np.clip(0.985 - np.abs(vo_full), 0, None)
    need = np.abs(bed) > head
    if need.any():
        g = np.where(need, head / np.maximum(np.abs(bed), 1e-9), 1.0).min(0)
        from scipy.ndimage import minimum_filter1d, uniform_filter1d
        g = uniform_filter1d(minimum_filter1d(g, size=int(0.02 * SR)), size=int(0.02 * SR))
        bed *= np.minimum(g, 1.0)[None, :]
    mix = vo_full + bed
    if a.bed_out:
        from scipy.io import wavfile as _w
        _w.write(a.bed_out, SR, (np.clip(bed, -1, 1).T * 32767).astype(np.int16))
    wavfile.write(os.path.join(a.out, 'audio.wav'), SR, (np.clip(mix, -1, 1).T * 32767).astype(np.int16))
    # lip-flap levels from the voice only
    mono = vo.mean(0) if vo.size else np.zeros(N)
    hop = SR // FPS
    lv = [float(np.sqrt(np.mean(mono[i * hop:(i + 1) * hop] ** 2))) if i * hop < len(mono) else 0.0 for i in range(N // hop)]
    ref = np.percentile([x for x in lv if x > 0] or [1], 95)
    lv = [round(min(1.0, max(0.0, (x / ref - 0.08) / 0.92)), 3) for x in lv]
    json.dump(lv, open(os.path.join(a.out, 'data', 'mouth.json'), 'w'))
    caps = []
    if a.vo_analysis:
        import assemble
        va = json.load(open(a.vo_analysis))
        words = [w for w in va['words'] if w.get('w')]
        for ph in assemble.caption_phrases(words, assemble.CAPTION_STYLE['max_words'], assemble.CAPTION_STYLE['max_chars']):
            t1 = ph[-1]['end'] + 0.12
            nxt = next((w for w in words if w['start'] > ph[-1]['start'] + 1e-6), None)
            if nxt is not None:
                t1 = min(t1 + 0.25, nxt['start'] - 0.01) if nxt['start'] - ph[-1]['end'] < 0.6 else t1
            caps.append(dict(t0=ph[0]['start'], t1=min(t1, dur), y=a.caption_y, words=[dict(w=w['w'], t0=w['start'], t1=w['end']) for w in ph]))
        json.dump(caps, open(os.path.join(a.out, 'data', 'captions.json'), 'w'), indent=0)
    print(json.dumps(dict(audio=os.path.join(a.out, 'audio.wav'), seconds=round(N / SR, 3), frames=N // hop, sfx=len(sfx), captions=len(caps))))


if __name__ == '__main__':
    main()
