
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
PIPE = _os.environ.get("PIPELINE", _os.path.join(ROOT, "..", "..", "pipeline"))
_sys.path.insert(0, PIPE); _sys.path.insert(0, _os.path.join(ROOT, "scripts"))
import json, scipy.io.wavfile as W, numpy as np
from faster_whisper import WhisperModel
m=WhisperModel("small.en",device="cpu",compute_type="int8",cpu_threads=2)
sr,x=W.read("audio/vo16.wav"); x=x.astype(np.float32)/32768
segs,_=m.transcribe(x,word_timestamps=True,beam_size=5,initial_prompt="A bankrupt winemaker, purple bricks, federal agents, Prohibition, grape paste, a gallon of water, twenty days, wine.")
out=[{"t0":s.start,"t1":s.end,"text":s.text,"words":[[w.start,w.end,w.word] for w in s.words]} for s in segs]
json.dump(out,open("data/asr.json","w"),indent=1)
for s in out: print(f"{s['t0']:6.2f}-{s['t1']:6.2f} {s['text']}")
