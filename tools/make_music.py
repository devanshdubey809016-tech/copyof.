#!/usr/bin/env python3
"""Generate a music bed from a cue sheet: python3 tools/make_music.py CUE.json OUT.mp3 [--target-lufs -28] [--keep-wav]
See production_engine/audio/music_synth.py for the cue-sheet format."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'production_engine', 'audio'))
import music_synth
music_synth.main()
