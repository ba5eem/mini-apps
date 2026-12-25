#!/usr/bin/env python3
"""../trust/lab/snap.py with the reader of ../trust/, which besides keeps where in the photo each pixel was (row, column), so that the photo can be filtered later.  For trying things out only.

    python3 snap.py OUT.pkl photo [photo ...]
"""
import importlib.util, os, pickle, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
out, *photos = sys.argv[1:]
sys.argv = ['read.py']
spec = importlib.util.spec_from_file_location('trust_reader', os.path.join(HERE, '..', 'trust', 'read.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
import numpy as np                                                      # noqa: E402
import glass, pixels, rounds                                            # noqa: E402


class Done(Exception):
    pass


def begin(lay, shots, x, v, p, say, readers, T, spy=None):
    raise Done(lay, shots, x, v, p, readers, T)


rounds.begin = begin
add = pixels.Shot.add


def keep(self, uv, mask, values):
    add(self, uv, mask, values)
    u, v = uv
    i, j = np.nonzero(mask & (u > -1) & (v > -1) & (u < pixels.SIDE + 1) & (v < pixels.SIDE + 1))
    home = ((np.floor(v[i, j]).astype(int) + pixels.EDGE) * pixels.WIDE + np.floor(u[i, j]).astype(int) + pixels.EDGE).astype(np.int32)
    o = np.argsort(home, kind='stable')
    p = self.parts[-1]
    assert (p['home'] == home[o]).all()
    p['i'], p['j'], p['shape'], p['uv'], p['image'] = i[o].astype(np.int32), j[o].astype(np.int32), mask.shape, [a.astype(np.float32) for a in uv], values.astype(np.float32)


pixels.Shot.add = keep
try:
    m.base.read_photos(photos, log=lambda s: print(s, flush=True))
    print('read at once, nothing kept')
except Done as e:
    lay, shots, x, v, p, readers, T = e.args
    often, far = 0, 0
    for rd in readers:
        if far < 3:
            often, far = max((often, far), glass.repeat(rd, T), key=lambda t: t[1])
    print('repeat', often, far)
    parts = [dict(raw=s.raw, parts=s.parts) for s in shots]
    eyes = [dict(img=r.img, pl=r.pl) for r in readers] if far > 1.8 else None
    pickle.dump(dict(size=lay.name, shots=parts, x=x, v=v, p=p, T=T, often=often, far=far, eyes=eyes), open(out, 'wb'), 4)
    print('kept', os.path.getsize(out) >> 20, 'MB', [len(q['parts']) for q in parts])
