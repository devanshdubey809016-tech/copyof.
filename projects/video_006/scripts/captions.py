# Word-timed 1-2 word pop captions (ASS) in the reference style, spelled from the user's script.
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
PIPE = _os.environ.get("PIPELINE", _os.path.join(ROOT, "..", "..", "pipeline"))
_sys.path.insert(0, PIPE); _sys.path.insert(0, _os.path.join(ROOT, "scripts"))
import json, re, sys
SCRIPT = """A bankrupt winemaker boiled his harvest into solid purple bricks—and stacked them right in front of federal agents.
Alcohol was newly illegal, and selling one bottle meant losing his farm and going straight to prison.
Other farmers watched him box up dry grape paste and laughed. Nobody's buying solid juice. You're finished.
Even federal agents inspected a brick at the store and walked out empty-handed—not a drop of alcohol inside.
Yet within weeks, lines wrapped around every block, and millions of bricks vanished off the shelves.
The secret was printed right on the back of the box: after dissolving this brick in a gallon of water, do NOT leave the jug in a dark cupboard for twenty days, because then it would turn into wine.
He gave America the exact recipe while begging them to obey the law—and it all started the day..."""
# ("Warning—" is printed on the box in the video but not spoken in the VO, so it is not captioned)
HILITE = {"purple": "&H00F070C8", "bricks": "&H00F070C8", "brick": "&H00F070C8", "illegal": "&H003C3CFF", "prison.": "&H003C3CFF",
          "laughed.": "&H0000D7FF", "finished.": "&H003C3CFF", "empty-handed,": "&H0000D7FF", "millions": "&H0000D7FF",
          "secret": "&H0000D7FF", "NOT": "&H003C3CFF", "twenty": "&H0000D7FF", "wine.": "&H003C1ED2", "recipe": "&H0000D7FF", "law,": "&H003C3CFF"}

def norm(w): return re.sub(r"[^a-z0-9]", "", w.lower())

asr = json.load(open(f"{ROOT}/data/asr.json"))
aw = []
for s in asr:
    for st, en, w in s["words"]:
        w = w.strip()
        if aw and re.match(r"^[,.]?\d", w) and w.startswith(","):   # "150" ",000" -> one token
            aw[-1] = [aw[-1][0], en, aw[-1][2] + w]
        else: aw.append([st, en, w])
# script tokens: speakable chunks ("two thousand" -> spoken "2,000")
txt = SCRIPT.replace("—", ", ").replace(" ,", ",").replace('"', '')
toks = [t for t in txt.split() if t != "—"]
toks2 = []
i = 0
while i < len(toks):
    toks2.append(toks[i]); i += 1
# align by normalised text (greedy, both lists ~same length)
words = []; j = 0
for t in toks2:
    nt = norm(t)
    best = None
    for k in range(j, min(j + 4, len(aw))):
        if norm(aw[k][2]) == nt or (nt and norm(aw[k][2]).startswith(nt[:4])): best = k; break
    if best is None: best = min(j, len(aw) - 1)
    words.append((aw[best][0], aw[best][1], t)); j = best + 1
assert len(words) == len(toks2)
# chunk: 1-2 words, <= 13 chars, break after punctuation, keep chunks >= 0.25 s
chunks = []; cur = []
for st, en, w in words:
    if cur:
        txtc = " ".join(x[2] for x in cur + [(st, en, w)])
        if len(cur) >= 2 or len(txtc) > 13 or re.search(r"[.,!?;:]$", cur[-1][2]):
            chunks.append(cur); cur = []
    cur.append((st, en, w))
if cur: chunks.append(cur)

def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

# per-shot vertical override (fraction of height for the baseline-centre); default 0.70
POS = json.load(open(f"{ROOT}/data/caption_pos.json")) if len(sys.argv) > 1 else {}
SH = json.load(open(f"{ROOT}/data/shots_time.json"))
def ypos(t):
    for sid, (a, b) in SH.items():
        if a <= t < b: return POS.get(sid, 0.70)
    return 0.70

W, H = 1080, 1920
head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Poppins ExtraBold,98,&H00FFFFFF,&H00FFFFFF,&H00101010,&H8C000000,0,0,0,0,100,100,0,0,1,8,3.5,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev = []
for k, ch in enumerate(chunks):
    st = ch[0][0] - 0.03; en = chunks[k + 1][0][0] - 0.03 if k + 1 < len(chunks) else ch[-1][1] + 0.3
    nxt = chunks[k + 1][0][0] - 0.03 if k + 1 < len(chunks) else 1e9
    en = min(max(en, st + 0.25), nxt)
    HN = {norm(k_): v_ for k_, v_ in HILITE.items()}
    text = " ".join((r"{\c%s}%s{\c&H00FFFFFF}" % (HN[norm(x[2])], x[2])) if norm(x[2]) in HN else x[2] for x in ch)
    y = int(H * ypos(ch[0][0]))
    pop = r"{\pos(%d,%d)\fscx82\fscy82\t(0,70,\fscx108\fscy108)\t(70,140,\fscx100\fscy100)\blur0.6}" % (W // 2, y)
    ev.append(f"Dialogue: 0,{ts(st)},{ts(en)},Cap,,0,0,0,,{pop}{text}")
open(f"{ROOT}/data/captions.ass", "w").write(head + "\n".join(ev) + "\n")
# plain .srt delivered next to the MP4 (platform captions / accessibility): one line per spoken phrase
def ts_srt(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s_ = t % 60
    return f"{h:02d}:{m:02d}:{int(s_):02d},{int(round((s_ % 1) * 1000)) % 1000:03d}"
lines = []; cur = []
for st, en, w in words:
    cur.append((st, en, w))
    if re.search(r"[.,!?:]$", w) or len(" ".join(x[2] for x in cur)) > 38: lines.append(cur); cur = []
if cur: lines.append(cur)
srt = []
for k, ln in enumerate(lines):
    st = ln[0][0]; en = lines[k + 1][0][0] - 0.02 if k + 1 < len(lines) else ln[-1][1] + 0.4
    srt.append(f"{k + 1}\n{ts_srt(st)} --> {ts_srt(en)}\n{' '.join(x[2] for x in ln)}\n")
open(f"{ROOT}/data/captions.srt", "w").write("\n".join(srt))
print(len(chunks), "chunks;", " | ".join(" ".join(x[2] for x in c) for c in chunks[:30]))
