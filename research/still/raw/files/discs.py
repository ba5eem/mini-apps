#!/usr/bin/env python3
"""The bare raw photos of a monitor from "Learning Lens Blur Fields" (https://blur-fields.github.io), iPhone 12 Pro, main camera.

    python3 -I discs.py unprocessed.npz OUT.jsonl [focus steps, for example 12 11 13]

The photos show white discs on black, at 15 focus steps, and the same with an all white and an all black screen.  (discs - black) / (white - black) takes
away the dark corners, the uneven screen and the dark level, photosite by photosite.  Then edge3.py measures the discs' edges, which lie all over the photo and in every direction.
"""
import json, os, sys, zipfile
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from numpy.lib import format as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edge3


def slice_of(z, name, i):
    with z.open(name + '.npy') as f:
        F.read_magic(f)
        shape, _, dt = F.read_array_header_1_0(f)
        n = int(np.prod(shape[1:]))
        f.seek(n * dt.itemsize * i, 1)
        return np.frombuffer(f.read(n * dt.itemsize), dt).reshape(shape[1:]).astype(np.float32)


def main():
    z, out = zipfile.ZipFile(sys.argv[1]), sys.argv[2]
    H, W = 3024, 4032
    c = np.empty((H, W), np.int8)
    c[0::2, 0::2], c[0::2, 1::2], c[1::2, 0::2], c[1::2, 1::2] = 0, 1, 1, 2
    done = {(json.loads(l)['step'], json.loads(l)['shown']) for l in open(out)} if os.path.exists(out) else set()
    for i in [int(x) for x in sys.argv[3:]] or range(15):
        black, white = slice_of(z, 'black_capture', i), slice_of(z, 'white_capture', i)
        for name in ('dots', 'dots_conjugate'):
            if (i, name) in done:
                continue
            v = (slice_of(z, name, i) - black) / np.maximum(white - black, 1)
            v = np.where(white - black > 50, v, 0)
            e = edge3.measure(v, c, step=28, most=1400, top=1.3)
            with open(out, 'a') as f:
                f.write(json.dumps(dict(step=i, shown=name, shape=[H, W], edges=[{k: ([round(q, 4) for q in x] if isinstance(x, list) else round(x, 5)) for k, x in r.items()} for r in e])) + '\n')
            print(i, name, len(e), 'clean edges', flush=True)


if __name__ == '__main__':
    main()
