#!/usr/bin/env python3
"""Tests noise.py on pretend photos of known noise (SIMULATION ONLY).   python3 noisecal.py folder results/noisecal.txt"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'chart')]
import pretend as P
import subprocess
folder, out = sys.argv[1:3]
os.makedirs(folder, exist_ok=True)
log = open(out, 'w')
def say(s): print(s, flush=True); log.write(s + '\n'); log.flush()
def run(*a): return subprocess.run([sys.executable, os.path.join(HERE, 'noise.py'), *a], capture_output=True, text=True).stdout.strip()
say('SIMULATED.  A plain picture with a slow ramp, screen grid included, photographed by pretend.py')
g = np.linspace(120, 250, 640).astype(np.uint8)
ramp = np.repeat(np.broadcast_to(g, (520, 640))[..., None], 3, 2)
even = np.full((520, 640, 3), 235, np.uint8)
for noise in (0.01, 0.02, 0.04):
    n = os.path.join(folder, f'r{noise}.dng')
    P.pretend(P.arguments().parse_args([n, '--sub', '1', '--ss', '6', '--m', '2.03', '--blur', '1.5', '--noise', str(noise), '--uneven', '0', '--sensor', '1280', '1024']), ramp)
    say(f'raw, noise put in {noise * 100:.0f}% at white, screen perfectly even:  ' + run('raw', n))
Image.fromarray(np.full((1024, 1280, 3), 235, np.uint8)).save(os.path.join(folder, 'even.png'))
for noise, uneven, blur in ((0.01, .02, 1.0), (0.02, .02, 1.0), (0.04, .02, 1.0), (0.02, 0, 1.0), (0.02, .02, 0.7), (0.02, .02, 1.5)):
    n = os.path.join(folder, f'e{noise}-{uneven}-{blur}.heic')
    P.pretend(P.arguments().parse_args([n, '--sub', '1', '--ss', '6', '--m', '2.03', '--blur', str(blur), '--noise', str(noise), '--uneven', str(uneven), '--contrast', '0.8', '--sensor', '1280', '1024']), even)
    say(f'HEIC, noise put in {noise * 100:.0f}%, uneven {uneven}, blur {blur}:  ' + run('even', n, os.path.join(folder, 'even.png')))
