#!/usr/bin/env python3
"""MEASURED on real raw files: do photosites that show a wrong number reach the app in an iPhone's plain raw photo?

    python3 -I dead-spots.py FOLDER [FOLDER ...] > dead-spots.txt        a folder with raw photos (.dng) of one kind of phone; no photo is kept or copied here

A bad photosite is bad at the same place in every photo of one phone.  A bright grain of dust or a fly is not.  So: in each photo, mark the photosites that stand out from all 8 nearest ones of
their own colour (over 1.5 times the biggest of them plus 40 steps of 4095, or under .5 times the smallest less 40), and from the mean of the four beside them, whatever their colour, the
same way: no lens draws anything that small.  Then count in how many photos the same place is marked.  Photos of several phones of one kind may be mixed in a folder; so "in 3 photos or more"
is what counts, against what chance alone gives (the photos' marks are laid at places moved by a few photosites).
A check of the method itself: the same again on the first ten photos of each folder with 100 wrong numbers put in at the same 100 places of each photo, any number from black to white.
"""
import glob, os, sys
import numpy as np
import rawpy
from scipy import ndimage as ndi

ring = np.ones((5, 5), bool)
ring[1::2] = ring[:, 1::2] = False
ring[2, 2] = False
cross = np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]], bool)


def marked(path, planted=0):
    with rawpy.imread(path) as f:
        if f.raw_type != rawpy.RawType.Flat:
            return None
        v = f.raw_image_visible.astype(np.float32) - f.black_level_per_channel[0]
    if planted:
        rng = np.random.default_rng(5)
        v[rng.integers(0, v.shape[0], planted), rng.integers(0, v.shape[1], planted)] = rng.integers(0, 3568, planted)
    big, small = ndi.maximum_filter(v, footprint=ring), ndi.minimum_filter(v, footprint=ring)
    b2, s2 = ndi.maximum_filter(v, footprint=cross), ndi.minimum_filter(v, footprint=cross)
    high = (v > 1.5 * np.maximum(big, 0) + 40) & (v > 1.5 * np.maximum(b2, 0) + 40)
    low = (v < .5 * small - 40) & (v < .5 * s2 - 40)
    return high, low, v.shape


for folder in sys.argv[1:]:
    files = sorted(p for p in glob.glob(os.path.join(folder, '**', '*.dng'), recursive=True) if os.path.isfile(p))
    many, chance, n, each = {}, {}, 0, []
    for q, p in enumerate(files):
        got = marked(p)
        if got is None:
            continue
        high, low, shape = got
        n += 1
        each.append((int(high.sum()), int(low.sum())))
        for y, x in np.argwhere(high | low):
            many[(shape, y, x)] = many.get((shape, y, x), 0) + 1
            k = (shape, y + 2 * (q % 7), x + 2 * (q // 7 % 7))
            chance[k] = chance.get(k, 0) + 1
    e = np.array(each)
    c, d = (np.bincount(list(m.values()), minlength=4) if m else np.zeros(4, int) for m in (many, chance))
    print(f'MEASURED  {os.path.basename(folder.rstrip("/"))}: {n} photos.  Marked in one photo: too bright {np.median(e[:, 0]):.0f} (middle), {e[:, 0].max()} (most); too dark {np.median(e[:, 1]):.0f}, {e[:, 1].max()}')
    print(f'          places marked in 2 photos {c[2]}, in 3 or more {c[3:].sum()}, most often in {max(many.values(), default=0)} photo(s).  By chance: {d[2]} and {d[3:].sum()}', flush=True)
    again = {}
    for p in files[:10]:
        got = marked(p, 100)
        if got:
            for y, x in np.argwhere(got[0] | got[1]):
                again[(got[2], y, x)] = again.get((got[2], y, x), 0) + 1
    print(f'          check: 100 wrong numbers put in at the same places of {min(10, len(files))} photos: {sum(k >= 3 for k in again.values())} of them found, that is, marked in 3 photos or more', flush=True)
