#!/usr/bin/env python3
"""Is the code wholly in a pretend photo?  SIMULATED photos.

    python3 lost-photo.py FOLDER [phone]        a folder of ../trial.py with given/*.dng and places-N.npz (what each 8th photosite sees; the reader never gets it)

1. ../failed.jsonl, line 5 (8501, three careful photos of a tablet, asfile=1) says "read", but two of the three photos were used: the third was "cut off at the right, top, bottom".  Was the code in it?
2. E76 says that in 8516 (a phone, asfile=1) the code was cut off by 17 cells, and yet ../read.py reads it.  Was it?
places-N.npz counts cells from the corner of what is on the screen.  That is the corner of the code, but for a phone's screen, where the code begins at cell 37, 30 (page() in ../../nearer/close.py).
"""
import importlib.util, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, '..', '..', 'final'))
sys.path.insert(0, os.path.join(HERE, '..'))
spec = importlib.util.spec_from_file_location('anylens_read', os.path.join(HERE, '..', 'read.py'))
new = importlib.util.module_from_spec(spec)
spec.loader.exec_module(new)
find = new.find
for n, p in enumerate(sorted(os.listdir(sys.argv[1] + '/given')), 1):
    at = np.load(f'{sys.argv[1]}/places-{n}.npz')
    U, V = at['U'] - (37 if 'phone' in sys.argv else 0), at['V'] - (30 if 'phone' in sys.argv else 0)      # rows 0, 8, 16 ...; columns 1, 9, 17 ...
    room = {}
    for side, sl in dict(left=np.s_[:, 0], right=np.s_[:, -1], top=np.s_[0], bottom=np.s_[-1]).items():
        u, v = U[sl], V[sl]
        out = np.maximum(np.maximum(-u, u - 375), np.maximum(-v, v - 375))      # how many cells outside the code this rim of the photo is: below 0 the code is cut off
        room[side] = round(float(out.min()), 1)
    lum = sys.modules['lean'].open_photo(f'{sys.argv[1]}/given/{p}')[0].mean(-1)
    said = []
    for name, f in (('usual', new.usual), ('find.py', find.find)):
        got = f(lum[:, :, None])
        said.append(f'{name}: ' + ('; '.join(f'fit {g[2]:.3f}' for g in got) or 'NOTHING'))
        for g in got[:1]:
            i, j = np.nonzero((U > 0) & (U < 375) & (V > 0) & (V < 375))
            x, y = g[0].coarse(U[i, j].astype(float), V[i, j].astype(float))
            d = np.hypot(x - (j * 8 + 1), y - i * 8) / g[1]
            said[-1] += f' (first one off by {np.median(d):.2f} cells typical, {d.max():.2f} at worst)' if d.max() < 20 else ' (first one: turned or wrong)'
    print(f'{os.path.basename(sys.argv[1])[:40]} photo {n}: cells between the code and the rim of the photo {room} | ' + ' | '.join(said), flush=True)
