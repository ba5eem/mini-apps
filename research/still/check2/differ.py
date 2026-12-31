"""Are "several photos of one code" really different photos?  python3 differ.py a.heic b.heic c.heic     (simulated photos)

Finds the picture in each photo with the reader's own first step, then compares: where its corners land, and the noise in a
patch of plain white beside it (the same share of the photo in each)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import read
flat, all_ = [], []
for p in sys.argv[1:]:
    v, _ = read.open_photo(p)
    pl, m, _ = max(read.find_frames(read.decode_srgb(v)), key=lambda f: f[1])
    c = [np.round(np.ravel(pl.coarse(np.array([x], float), np.array([y], float))), 1).tolist() for x, y in ((0, 0), (375, 0), (375, 375), (0, 375))]
    print(os.path.basename(p), f'{m:.3f} camera pixels to a cell, corners at', c)
    g = v[1200:1800, 300:900, 1].astype(float)
    flat.append((g - read.ndi.uniform_filter(g, 9)).ravel())
    all_.append(v[1200:1800, 1700:2300, 1].ravel())
print('how alike the noise is on plain white (1 would be the same noise):', np.round(np.corrcoef(flat), 3).tolist())
print('how alike the middle of the code is, pixel for pixel:', np.round(np.corrcoef(all_), 3).tolist())
