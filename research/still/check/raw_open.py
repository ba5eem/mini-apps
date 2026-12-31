"""Does read.open_photo open the other kinds of raw file a phone writes?  Small made-up files, no photo in them.  COMPUTED.
    python3 raw_open.py"""
import os, sys, tempfile
import numpy as np, tifffile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import read
XYZ = [6722, 10000, -635, 10000, -963, 10000, -4287, 10000, 12460, 10000, 2028, 10000, -908, 10000, 2162, 10000, 5668, 10000]
rng = np.random.default_rng(1)
flat = np.full((512, 512, 3), (900, 2000, 1400), np.uint16) + rng.integers(0, 40, (512, 512, 3), dtype=np.uint16)


def bayer(order):
    at = {'RGGB': ((0, 1), (1, 2)), 'BGGR': ((2, 1), (1, 0)), 'GRBG': ((1, 0), (2, 1))}[order]
    out = np.empty((512, 512), np.uint16)
    for i in (0, 1):
        for j in (0, 1):
            out[i::2, j::2] = flat[i::2, j::2, at[i][j]]
    return out, bytes(c for r in at for c in r)


def tags(pattern=None):
    t = [(50706, 'B', 4, (1, 4, 0, 0), True), (50708, 's', 0, 'Made up', True), (50721, '2i', 9, XYZ, True), (50778, 'H', 1, 21, True),
         (50717, 'I', 1, 4095, True), (50728, '2I', 3, (1, 1, 1, 1, 1, 1), True)]
    return t + ([(33421, 'H', 2, (2, 2), True), (33422, 'B', 4, pattern, True)] if pattern else [])


def check(name, write):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'x.dng')
        try:
            write(p)
            img, processed = read.open_photo(p)
            mid = img[100:-100, 100:-100].mean((0, 1)) * 4095
            good = np.abs(mid / flat.mean((0, 1)) - 1).max() < 0.02
            print(f'{name:<58} {"opens, colours right" if good else "opens, colours WRONG"}  {img.shape} {np.round(mid).astype(int).tolist()}')
        except Exception as e:
            print(f'{name:<58} {type(e).__name__}: {str(e)[:90]}')


for order in ('RGGB', 'BGGR', 'GRBG'):
    raw, pat = bayer(order)
    check(f'one colour a pixel, {order}', lambda p: tifffile.imwrite(p, raw, photometric=32803, extratags=tags(pat)))
check('three colours already filled in, as Apple ProRAW is', lambda p: tifffile.imwrite(p, flat, photometric=34892, planarconfig=1, extratags=tags()))


def preview_first(p):
    raw, pat = bayer('RGGB')
    with tifffile.TiffWriter(p) as t:
        t.write(np.zeros((64, 64, 3), np.uint8), photometric='rgb', subfiletype=1, extratags=tags())
        t.write(raw, photometric=32803, subfiletype=0, extratags=tags(pat))


check('a small preview first, the raw picture second', preview_first)
