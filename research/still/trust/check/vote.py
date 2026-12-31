#!/usr/bin/env python3
"""Is the vote on the maps that guesses moved (settled() in ../maps.py) a fair one?  SIMULATION ONLY: the lines that say "off" use the true places.

    TURN=0 python3 vote.py PHOTO PLACES.npz

../read.py says that its votes are cast "by cells that had no part in it".  For this one that is not so.  The step (settle() in ../../final/read.py) is given all
the cells, and the known ones among them with their true levels and full weight, so the judges helped to make the map they judge.  The old map has to forget the
judges first and the new one has not.  Here, at each of the two steps:

  as it is     what the vote says
  same rule    the new map judged by the very rule that the old one is judged by (it forgets the judges too): what ../maps.py itself says two lines later, before the net
  blind        the step made once more with no known cell in it at all, and then judged: now the judges really had no part
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
photo, truth = sys.argv[1], np.load(sys.argv[2])
sys.argv = ['read.py']
spec = importlib.util.spec_from_file_location('trust_reader', os.path.join(HERE, '..', 'read.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
q = (np.arange(25) + .5) * 15
V, U = (z.ravel() for z in np.meshgrid(q, q, indexing='ij'))
FOLDS = sys.modules['places'].FOLDS


def off(pl):
    res = []
    for p in range(3):
        x, y = pl(U, V, p)
        x, y = x - pl.centre[0], y - pl.centre[1]
        for _ in range(int(os.environ.get('TURN', 0))):
            x, y = -y, x
        x, y = x + 4031 / 2, y + 3023 / 2
        d = np.stack([ndi.map_coordinates(truth[k], [y / 8, (x - 1) / 8], order=3, mode='nearest') - z for k, z in (('U', U), ('V', V))])
        d -= np.median(d, 1, keepdims=True)
        res.append(np.sqrt((np.hypot(*d) ** 2).mean()))
    return f'off {res[1]:.4f} in green'


def forget(known, pl):
    out = np.empty(len(known.u))
    for who, res, _ in known.without(pl):
        out[who] = known.size(res[who])
    return out


def as_is(known, pl):
    out = np.empty(len(known.u))
    for h in range(FOLDS):
        who = known.part == h
        out[who] = known.size(known.slopes(pl, ~who)[0][who])
    return out


def says(name, was, now, pl):
    d = was - now
    print(f'VOTE {name:<10} {was.mean():.4f} -> {now.mean():.4f} {d.mean() / (d.std() / np.sqrt(len(d)) + 1e-12):+6.1f} sigma   {off(pl)}', flush=True)


plain = m.one.Reader.settle


class Reader(m.Reader):
    def settle(self, lay, T, sure, *more, **names):
        old, k = self.pl.copy(), self.known
        moved = plain(self, lay, T, sure, *more, **names)
        new = self.pl
        self.pl = old.copy()
        less = sure.copy()
        less[lay.known] = 0
        plain(self, lay, T, less, *more, **names)
        blind = self.pl
        k.img, k.seen = self.img, [None]
        k.guesses(T, sure)
        was = forget(k, old)
        print(f'VOTE before     {was.mean():.4f}                          {off(old)}')
        now = as_is(k, new)
        says('as it is', was, now, new)
        says('same rule', was, forget(k, new), new)
        says('blind', was, as_is(k, blind), blind)
        k.seen = [None]
        self.pl = new if now.mean() < was.mean() else old
        return moved


rd = Reader(photo, log=lambda s: print(s, flush=True))
rd.look()
