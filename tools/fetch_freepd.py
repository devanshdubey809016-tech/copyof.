#!/usr/bin/env python3
"""Find and download credit-free music from the FreePD archive mirror (archive.org/details/freepd).
  python3 tools/fetch_freepd.py list [WORD ...]          # list titles (optionally filtered)
  python3 tools/fetch_freepd.py get OUT_DIR "Page2/Dragon Dance.mp3" ...
`get` checks the ID3 tags and REFUSES files that are not marked public domain / FreePD (e.g. "Royalty Free" Incompetech copies,
CC-BY tracks mixed into the mirror), and prints a licence entry for data/audio_licences.json."""
import sys, json, subprocess, urllib.parse, urllib.request, os

ITEM = "https://archive.org/metadata/freepd"
OK = ("public domain", "freepd")
BAD = ("royalty free", "attribution", "cc by", "cc-by")

def files():
    d = json.load(urllib.request.urlopen(ITEM, timeout=60))
    return [f["name"] for f in d["files"] if f["name"].lower().endswith(".mp3")]

def tags(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags", "-of", "json", path], capture_output=True, text=True).stdout
    return {k.lower(): v for k, v in json.loads(out).get("format", {}).get("tags", {}).items()}

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "list":
        words = [w.lower() for w in sys.argv[2:]]
        for f in files():
            if not words or any(w in f.lower() for w in words): print(f)
    elif cmd == "get":
        out = sys.argv[2]; os.makedirs(out, exist_ok=True); entries = {}
        for name in sys.argv[3:]:
            dst = os.path.join(out, os.path.basename(name))
            urllib.request.urlretrieve("https://archive.org/download/freepd/" + urllib.parse.quote(name), dst)
            t = tags(dst); blob = " ".join(t.values()).lower()
            if any(b in blob for b in BAD) or not any(o in blob for o in OK):
                os.remove(dst); print("REFUSED (not marked public domain):", name, t); continue
            entries[os.path.basename(dst)] = dict(licence="public domain", author=t.get("artist", ""), source="FreePD via archive.org/details/freepd",
                                                 evidence=f"ID3 album={t.get('album', '')} comment={t.get('comment', '')}", credit_required=False)
            print("ok", name)
        print(json.dumps(entries, indent=1))
