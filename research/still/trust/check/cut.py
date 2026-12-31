#!/usr/bin/env python3
"""What ../read.py says of photos in which the code is not whole, or is not there.  SIMULATION ONLY.

    python3 cut.py PHOTO [PHOTO ...]        pretend photos in which the code is whole

Each is cut so that a corner or a side is missing, or changed so that no code can be found though nothing is cut off, and the words are looked at."""
import importlib.util, os, sys, time
import numpy as np
from PIL import Image
import pillow_heif
pillow_heif.register_heif_opener()
HERE, photos = os.path.dirname(os.path.abspath(__file__)), sys.argv[1:]
sys.argv = ['read.py']
spec = importlib.util.spec_from_file_location('trust_reader', os.path.join(HERE, '..', 'read.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
decode = sys.modules['cellcode'].decode_srgb


def says(a):
    t, img = time.time(), decode(a / 255.).astype(np.float32).mean(-1)[:, :, None]
    frames = sys.modules['places'].find_frames(img)
    return ('FOUND WHOLE' if frames else m.say_where(img)['say']), round(time.time() - t, 1), (m.where(img)['say'] if not frames else '')


for p in photos:
    a = np.asarray(Image.open(p).convert('RGB'))
    img = decode(a / 255.).astype(np.float32).mean(-1)[:, :, None]
    pl = sys.modules['places'].find_frames(img)[0][0]
    x, y = pl(np.array([0., 375, 375, 0]), np.array([0., 0, 375, 375]), 1)
    H, W = a.shape[:2]
    lo, hi = lambda z: np.sort(z)[:2], lambda z: np.sort(z)[2:]
    cuts = {}
    for k, name in ((.5, 'one corner'), (1.4, 'side a little'), (3, 'side more')):
        at = lambda z, o, far: (z[0] + k * (z[1] - z[0]) if k < 1 else z.max() + (k - 1) * o * .06 * far)
        n = 1100 * 2
        cuts[f'left {name}'] = a[:, int(at(lo(x), 1, n)):], ['left']
        cuts[f'right {name}'] = a[:, :int(at(-hi(-(-x)), 1, n) if False else (np.sort(x)[3] - (np.sort(x)[3] - np.sort(x)[2]) * k if k < 1 else np.sort(x)[2] - (k - 1) * .06 * n))], ['right']
        cuts[f'top {name}'] = a[int(at(lo(y), 1, n)):], ['top']
        cuts[f'bottom {name}'] = a[:int(np.sort(y)[3] - (np.sort(y)[3] - np.sort(y)[2]) * k if k < 1 else np.sort(y)[2] - (k - 1) * .06 * n)], ['bottom']
    good = 0
    for name, (b, sides) in cuts.items():
        s, t, before = says(b)
        ok = s == 'cut off at the ' + ', '.join(sides)
        good += ok
        if not ok:
            print(f'   {name}: "{s}" ({t} s), ../../reader/ says "{before}"')
    print(f'{os.path.basename(os.path.dirname(os.path.dirname(p)))}: {good} of {len(cuts)} cuts said with the right side and no other')
    thumb = a.copy()                                                    # a thumb over one corner, that comes in from the photo's edge: the code is all in the photo
    i = int(np.argmin(x + y))
    yy, xx = np.mgrid[:H, :W]
    thumb[(np.hypot(xx - x[i] + 100, yy - y[i] + 100) < 420) | ((xx < x[i] + 200) & (np.abs(yy - y[i]) < 250))] = (70, 45, 40)
    print('   a thumb over a corner, nothing cut off:', says(thumb))
    dark = np.full_like(a, 235)
    dark[:, :900] = 20
    print('   a white page beside something dark, no code:', says(dark))
    print('   a dark photo, no code:', says(np.full_like(a, 9)))
