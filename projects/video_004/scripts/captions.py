# Word-timed 1-2 word pop captions (ASS) in the reference style, spelled from the user's script.
import os as _os, sys as _sys
ROOT = _os.environ.get("VIDEO_ROOT", _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
PIPE = _os.environ.get("PIPELINE", _os.path.join(ROOT, "..", "..", "pipeline"))
_sys.path.insert(0, PIPE); _sys.path.insert(0, _os.path.join(ROOT, "scripts"))
import json, re, sys
SCRIPT = """150,000 soldiers marched on his city. He had no army left—so he threw the gates wide open and started playing music.
China, 228 AD. Dust rises on the horizon. Rival general Sima Yi is minutes away, and inside the walls, strategist Zhuge Liang has barely two thousand men—mostly clerks and wounded soldiers.
His officers beg him to bar the gates.
Instead, Zhuge Liang orders every war banner hidden. Every drum silenced. He swings all four gates wide open and sends a few old men into the street with brooms to sweep the dirt.
Then he climbs the watchtower, lights incense, and begins to play a wooden zither.
Sima Yi rides up to the open archway and halts his horse. He stares up at the tower. Not a single note trembles.
Sima Yi knows his rival. Zhuge Liang is the most cautious man in China. He never takes reckless risks.
Sima Yi's blood goes cold. There is an ambush waiting inside those walls.
He raises his hand. "Retreat."
150,000 armed men turned around and marched away. Without a single arrow fired."""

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
    if toks[i].lower() == "two" and i + 1 < len(toks) and toks[i + 1].lower().startswith("thousand"):
        toks2.append("2,000" + toks[i + 1][len("thousand"):]); i += 2
    else: toks2.append(toks[i]); i += 1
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
    text = " ".join(x[2] for x in ch)
    y = int(H * ypos(ch[0][0]))
    pop = r"{\pos(%d,%d)\fscx82\fscy82\t(0,70,\fscx108\fscy108)\t(70,140,\fscx100\fscy100)\blur0.6}" % (W // 2, y)
    ev.append(f"Dialogue: 0,{ts(st)},{ts(en)},Cap,,0,0,0,,{pop}{text}")
open(f"{ROOT}/data/captions.ass", "w").write(head + "\n".join(ev) + "\n")
print(len(chunks), "chunks;", " | ".join(" ".join(x[2] for x in c) for c in chunks[:30]))
