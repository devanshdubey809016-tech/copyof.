#!/usr/bin/env python3
"""Mood-based background score (changes with each scene): python3 tools/make_score.py score.json OUT.mp3
Moods: calm cheerful serious tension intense fight sad mystery epic horror wonder (+ aliases happy, suspense, action, battle, triumph...).
See production_engine/audio/score_synth.py for the score.json format."""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'production_engine', 'audio'))
import score_synth
if len(sys.argv) < 3:
    print(__doc__); sys.exit(1)
print(json.dumps(score_synth.write(json.load(open(sys.argv[1])), sys.argv[2])))
