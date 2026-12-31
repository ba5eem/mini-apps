#!/usr/bin/env python3
"""Files that won't open, or that open and are no photo of a code, in one list with a photo that does.  Made-up files only.

    python3 files.py FOLDER GOOD_PHOTO        makes the files in FOLDER, runs ../explain.py on all of them in one go, and prints how it ended
"""
import os, subprocess, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
folder, good = sys.argv[1:]
os.makedirs(folder, exist_ok=True)
at = lambda n: os.path.join(folder, n)
rng = np.random.default_rng(3)
small = rng.integers(0, 255, (300, 400, 3), dtype=np.uint8)
whole = open(good, 'rb').read()
open(at('half.heic'), 'wb').write(whole[:len(whole) // 2])                      # copied from the phone only half way
open(at('holes.heic'), 'wb').write(whole[:len(whole) // 3] + bytes(len(whole) // 3) + whole[2 * len(whole) // 3:])       # its middle lost
os.makedirs(at('folder.heic'), exist_ok=True)
open(at('page.heic'), 'w').write('<!doctype html><title>Sign in</title>')      # a page saved in place of the photo
open(at('film.mov'), 'wb').write(b'\0\0\0\x14ftypqt  \0\0\0\0qt  ' + bytes(500))
Image.fromarray(small[..., 0]).save(at('grey.jpg'))
Image.fromarray((small[..., 0].astype(np.uint16) * 257)).save(at('sixteen-bits.png'))
Image.fromarray(np.dstack([small, small[..., :1]])).save(at('see-through.png'))
Image.fromarray(small).convert('CMYK').save(at('four-inks.jpg'))
Image.fromarray(small[:8, :8]).save(at('tiny.png'))
names = [at(n) for n in ('half.heic', 'holes.heic', 'folder.heic', 'page.heic', 'film.mov', 'gone.heic', 'grey.jpg', 'sixteen-bits.png', 'see-through.png', 'four-inks.jpg', 'tiny.png')]
r = subprocess.run([sys.executable, os.path.join(HERE, '..', 'explain.py'), *names[:6], good, *names[6:], '--quiet', '--json', at('all.json')], capture_output=True, text=True)
print(r.stdout)
print('ended with', r.returncode, '| last words of any error:', r.stderr[-400:])
