#!/usr/bin/env python3
"""The 0.5x camera of a Samsung Galaxy S23 Ultra, only the middle of the photo (180 x 242 photosites), first photo of each burst of RAW-56.   python3 -I s23.py OUT.jsonl FOLDER
Their full range isn't in the pictures; the highest number seen, 960, is taken for burned out (10 bits, 64 for black taken off).  All edges count as "middle"."""
import glob, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edge3
n = 0
for p in sorted(glob.glob(sys.argv[2] + '/*.npy')):
    v = np.load(p).astype(np.float32)
    v = np.where(v < 955, v / max(60, np.percentile(v, 99.8)) * .8, 2)                      # dim photos made as bright as the others; burned out stays out
    H, W = v.shape
    c = np.empty((H, W), np.int8)
    c[0::2, 0::2], c[0::2, 1::2], c[1::2, 0::2], c[1::2, 1::2] = 0, 1, 1, 2
    e = edge3.measure(v, c, step=8, most=200)
    n += len(e)
    with open(sys.argv[1], 'a') as f:
        f.write(json.dumps(dict(file=os.path.basename(p), camera='Samsung S23 Ultra 0.5x, middle only', shape=[H, W], edges=[{k: ([round(z, 4) for z in x] if isinstance(x, list) else round(x, 5)) for k, x in r.items()} for r in e])) + '\n')
print(n, 'clean edges')
