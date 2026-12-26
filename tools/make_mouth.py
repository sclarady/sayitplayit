#!/usr/bin/env python3
"""Builds app/assets/mouth.json: the mouth shapes for every built-in clip, from its spoken text.
Needs espeak-ng (sudo apt install espeak-ng). Run from the project folder: python3 tools/make_mouth.py"""
import json, os, re, subprocess, sys
sys.path.insert(0, 'app')
from words import GAMES, PHRASES, NUMBER_WORDS
import mouth

said = {}
for g, items in GAMES.items():
    for k, t in items:
        said[k] = NUMBER_WORDS[int(k) - 1] if g == 'numbers' else (k.upper() + '.') if g == 'letters' else t.replace('-', ' ')
said.update({k: t for k, t in PHRASES})
out = {}
for k, t in said.items():
    ipa = subprocess.run(['espeak-ng', '-q', '--ipa', '-v', 'en-us', t], capture_output=True, text=True).stdout.strip()
    out[k] = mouth.from_ipa(ipa)
    print('%-12s %-14s %s' % (k, ipa, ' '.join(out[k])))
with open('app/assets/mouth.json', 'w') as f: json.dump(out, f, separators=(',', ':'), sort_keys=True)
print(len(out), 'words written to app/assets/mouth.json')
