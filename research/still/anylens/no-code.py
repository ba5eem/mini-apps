#!/usr/bin/env python3
"""Does the reader end with an answer on files that hold no code, or are no pictures?    S=folder python3 no-code.py > no-code.txt      SIMULATED pictures; how it ends is MEASURED on this computer."""
import os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
HERE, S = os.path.dirname(os.path.abspath(__file__)), os.environ['S']
os.makedirs(S, exist_ok=True)
r, H, W = np.random.default_rng(1), 3024, 4032


def boxes():                                                          # twelve frames with a black rim, as big as a code
    im = Image.new('RGB', (W, H), (240, 240, 240))
    d = ImageDraw.Draw(im)
    for _ in range(12):
        x, y, (a, b) = r.integers(0, 3000), r.integers(0, 2200), r.integers(400, 1000, 2)
        d.rectangle([x, y, x + a, y + b], outline=(10, 10, 10), width=20, fill=tuple(int(v) for v in r.integers(60, 250, 3)))
    return im


def tiles():                                                          # a wall of 48 dark tiles
    im = Image.new('RGB', (W, H), (240, 240, 240))
    d = ImageDraw.Draw(im)
    for k in range(48):
        x, y = 200 + k % 8 * 460, 150 + k // 8 * 460
        d.rectangle([x, y, x + 400, y + 400], fill=(20, 20, 20))
    return im


def room():
    g = ndi.gaussian_filter(r.normal(size=(H, W, 3)), (30, 30, 0))
    return Image.fromarray(np.clip(128 + 60 * g / g.std(), 0, 255).astype('uint8'))


what = {'black': lambda: Image.new('RGB', (W, H)), 'white': lambda: Image.new('RGB', (W, H), (255,) * 3), 'noise': lambda: Image.fromarray(r.integers(0, 256, (H, W, 3), dtype='uint8')),
        'soft blobs': room, 'twelve frames': boxes, '48 tiles': tiles, '80 x 60 pixels': lambda: Image.fromarray(r.integers(0, 256, (60, 80, 3), dtype='uint8'))}
files = {}
for k, f in what.items():
    files[k] = os.path.join(S, k.replace(' ', '-') + '.png')
    f().save(files[k])
for k, b in (('a text file named .jpg', b'no picture\n'), ('an empty file named .jpg', b''), ('half a .png', open(files['noise'], 'rb').read(3000)), ('noise named .dng', r.bytes(100000))):
    files[k] = os.path.join(S, k.replace(' ', '-').replace('.', '') + ('.png' if 'png' in k else '.dng' if 'dng' in k else '.jpg'))
    open(files[k], 'wb').write(b)
for k, p in files.items():
    t = time.time()
    e = subprocess.run([sys.executable, os.path.join(HERE, 'read.py'), p], capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
    print(f'{k:26s} {time.time() - t:4.0f} s  exit {e.returncode}  {e.stderr.strip().splitlines()[-1].replace(S, "")[:100]}  {(e.stdout.strip().splitlines() or [""])[-1][-150:] if "why" in e.stdout else ""}', flush=True)
