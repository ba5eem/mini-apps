#!/usr/bin/env python3
"""Runs ../../reader/read.py on a pretend photo as far as the single pixels, and keeps what it has in hand there, so that what comes after can be tried on the same
state again and again (lab.py).  For trying things out only.

    python3 snap.py OUT.pkl photo [photo ...]

TRUEMAP=PLACES-0.npz (one photo; TURN: quarters it was turned by): a second state is kept, OUT-true.pkl, whose pixels lie where the pretend camera says they do."""
import importlib.util, os, pickle, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
out, *photos = sys.argv[1:]
who = os.environ.get('READER', 'reader')
sys.argv = ['read.py']
spec = importlib.util.spec_from_file_location('one_reader', os.path.join(HERE, '..', '..', who, 'read.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
import glass, pixels, rounds                                            # noqa: E402


class Done(Exception):
    pass


def begin(lay, shots, x, v, p, say, readers, T, spy=None):
    raise Done(lay, shots, x, v, p, readers, T)


rounds.begin = begin
if os.environ.get('TRUEMAP'):
    import copy
    import numpy as np
    from scipy import ndimage as ndi
    places, turn, back = np.load(os.environ['TRUEMAP']), int(os.environ.get('TURN', 0)), pixels.Shot.back

    def true_back(pl, p, x0, x1, y0, y1, step=8):
        u, v = back(pl, p, x0, x1, y0, y1, step)
        y, x = np.mgrid[y0:y1, x0:x1].astype(float)
        x, y = x - pl.centre[0], y - pl.centre[1]
        for _ in range(turn):
            x, y = -y, x
        x, y = x + 4031 / 2, y + 3023 / 2
        out = []
        for k, z in (('U', u), ('V', v)):
            t = ndi.map_coordinates(places[k], [y / 8, (x - 1) / 8], order=3, mode='nearest')
            in_ = (u > 0) & (u < 375) & (v > 0) & (v < 375)
            d = (t - z)[in_]
            print('true places against the reader\'s:', k, 'shift', np.median(d), 'left', np.std(d))
            out.append(t - np.median(d))
        return out
    single = m.base.Reader.single

    def both(self):
        if self.shot is None:
            keep = {k: getattr(self, k) for k in ('v', 'sites', 'even', 'soften')}
            pixels.Shot.back = staticmethod(true_back)
            self.true = pixels.Shot(self)
            pixels.Shot.back = staticmethod(back)
            for k, x in keep.items():
                setattr(self, k, x)
            true.append(self.true)
        return single(self)
    true = []
    m.base.Reader.single = both
try:
    m.read_photos(photos, log=lambda s: print(s, flush=True))
    print('read at once, nothing kept')
except Done as e:
    lay, shots, x, v, p, readers, T = e.args
    often, far = 0, 0
    for rd in readers:
        if far < 3:
            often, far = max((often, far), glass.repeat(rd, T), key=lambda t: t[1])
    print('repeat', often, far)
    parts = [dict(raw=s.raw, parts=s.parts, m=float(getattr(s, 'm', 0))) for s in shots]
    eyes = [dict(img=r.img, pl=r.pl) for r in readers] if far > 1.8 else None
    if os.environ.get('TRUEMAP'):
        pickle.dump(dict(size=lay.name, shots=[dict(raw=s.raw, parts=s.parts) for s in true], x=x, v=v, p=p, T=T, often=often, far=far, eyes=None), open(out[:-4] + '-true.pkl', 'wb'), 4)
    pickle.dump(dict(size=lay.name, shots=parts, x=x, v=v, p=p, T=T, often=often, far=far, eyes=eyes), open(out, 'wb'), 4)
    print('kept', os.path.getsize(out) >> 20, 'MB')
