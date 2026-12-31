#!/usr/bin/env python3
"""An evenly lit grey slope put through the noise of ../camera.py and saved as its raw file, for real-numbers.py to measure beside real photos.  SIMULATED.    python3 flat.py WAY OUT.dng"""
import sys
import numpy as np
sys.path[:0] = ['..', '../../nearer', '/home/user/mini-apps/research/still/raw']
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import camera
way, out = sys.argv[1:]
w = camera.WAYS[way]
H, W = 1536, 2048
yy, xx = np.mgrid[0:H, 0:W]
cfa = (yy % 2 + xx % 2).astype(np.int8)
full = 1.0                                                                       # light 1 fills the range
S = lambda x: 3.95e-4 / w['site'] ** 2 * w['iso'] / 50 * x                        # the rule, only for choosing the light; the noise itself is camera.py's
light = np.linspace(.03, .75, W)[None, :] * np.ones((H, 1))
sens = np.array(camera.SENS)
a = dict(camera.MINE, white=.95)                                                 # HI / white = 1: raw is then a share of the range
from importlib import import_module
sys.path.insert(0, os.path.join(camera.STILL, 'nearer'))
from close import noise_of
nits, t = 300, .0083
fill = np.pi * nits * .9 / (4 * w['stop'] ** 2) * t / (78 / w['iso'])            # what camera.py takes white to fill at 300 nits, 1/120 s
n = noise_of(nits * .51, t, w['stop'], w['site']) * np.sqrt(fill / .95)          # the same, for a white that fills .95
raw = (light * sens[cfa]).astype(np.float32)
v = raw + camera.noise(a, raw, cfa, sens[cfa], n, np.random.default_rng(3))
camera.write_dng(out, np.clip(np.round(528 + v * (4095 - 528)), 0, 4095).astype(np.uint16), w['bggr'])
