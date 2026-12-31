#!/usr/bin/env python3
"""Runs one of the three readers as it is, and writes down on the way what it had in hand.  It is given the photos and a folder to write in, nothing else.

    python3 watch.py crooked|final|reader NOTES OUT photo [photo ...]

NOTES gets: maps.json, where on the photo the reader looked for 25 x 25 places of the picture (green) at each step, with what its guard said; and
llr-first.npy, llr-1.npy ...: the guesses at the coded bits each time the error-correcting code was asked.  trial.py compares them with the truth afterwards.

reader+place is an experiment, not the reader: ../read.py with one thing changed.  ../../final/pixels.py finds from the known cells how far to trust its guesses, one
number for the whole picture.  Here it finds one for each of eight rings round the middle, from the same known cells.
"""
import importlib.util, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STILL = os.path.join(HERE, 'still') if os.path.isdir(os.path.join(HERE, 'still')) else os.path.join(HERE, '..', '..')
which, notes, out, *photos = sys.argv[1:]
which, _, change = which.partition('+')
q = (np.arange(25) + .5) * 15
V, U = (z.ravel() for z in np.meshgrid(q, q, indexing='ij'))
maps, asked, sys.argv = [], [0], ['read.py']


def note(name, pl, **more):
    x, y = pl(U, V, 1)
    maps[-1].append(dict(name=name, at=[x.tolist(), y.tolist()], centre=list(map(float, pl.centre)), **more))


def keep(name, llr):
    np.save(f'{notes}/llr-{name}.npy', np.asarray(llr, np.float16))


def around(cls, name, before=None, after=None):
    old = getattr(cls, name)

    def new(self, *a, **k):
        if before:
            before(self, *a, **k)
        r = old(self, *a, **k)
        if after:
            after(self, r, *a, **k)
        return r
    setattr(cls, name, new)


def asks(self, r, *a, **k):
    asked[0] += 1
    keep(asked[0], r)


if which == 'final':
    sys.path.insert(0, os.path.join(STILL, 'final'))
    import read as m
else:
    spec = importlib.util.spec_from_file_location('one_reader', os.path.join(STILL, which, 'read.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
R = m.Reader
around(R, 'look', before=lambda self, *a, **k: maps.append([]))
around(R, 'answers', before=lambda self, *a, **k: note('guess', self.pl))
around(R, 'finish', before=lambda self, lay, T, llr, *a, **k: keep('first', llr))
if which == 'crooked':
    around(R, 'better', after=lambda self, r, *a, **k: note('kept' if r else 'put back', self.pl))
    import talk
    around(talk.Talk, 'to_code', after=asks)
else:
    import rounds
    around(rounds.Bits, 'to_code', after=asks)
if which == 'reader':
    K = m.places.Known
    around(K, 'alone', before=lambda self, pl: note('four sides', pl))
    around(K, 'search', after=lambda self, r, pl, who, see, far, step, order, loose, way, *a, **k: note(f'search {way} {far}', r) if who.all() else None)
    around(K, 'follow', after=lambda self, r, *a, **k: note(f'order {r.order}', r))
    around(K, 'better', after=lambda self, r, what, old, new, *a, **k: maps[-1].append(dict(vote=what, old=float(old.mean()), new=float(new.mean()), sigma=float((old - new).mean() / ((old - new).std() / np.sqrt(len(old)) + 1e-12)), kept=bool(r))))


def by_place(Joint, I, J):
    old, r = Joint.tune, np.hypot(I - 187, J - 187) / (187 * 2 ** .5)

    def tune(self):
        old(self)
        k = np.flatnonzero(self.held)
        if len(k) < 1000:                                                              # the small patch in the middle
            return
        ring = np.minimum((r[k] * 8).astype(int), 7)
        many = np.bincount(ring, minlength=8)
        use = many >= 30
        mid = np.bincount(ring, r[k], 8)[use] / many[use]
        for c in range(3):
            sym, total = self.sym[k, c], np.ones(use.sum())
            for _ in range(2):
                off = np.minimum((self.c[k, c] - self.at[c][sym]) ** 2 / (self.s[k, c] * self.scale[c] * self.each[c][sym]), 9)
                f = np.clip(np.bincount(ring, off, 8)[use] / many[use], .2, 5)
                self.s[:, c] *= np.interp(r, mid, f)
                total *= f
                best = (9,)
                for t in np.geomspace(.5, 6, 26):
                    self.scale[c] = t
                    d = self.chances(c, False, at=k)
                    best = min(best, (-np.mean(d[np.arange(len(d)), sym]), t))
                self.scale[c] = best[1]
            if c == 1:
                print('   by place, green: ' + ' '.join(f'{x:.2f}' for x in total), flush=True)
    Joint.tune = tune


if change == 'place':
    import pixels
    by_place(pixels.Joint, pixels.I, pixels.J)
say = lambda s: print(s, flush=True)
if which == 'crooked':
    data, facts = R(photos[0], log=say).read() if len(photos) == 1 else m.read_several(photos, log=say)
else:
    data, facts = m.read_photos(photos, log=say)
print(facts)
json.dump(maps, open(f'{notes}/maps.json', 'w'))
if data is None:
    sys.exit('not read')
print(f'read {len(data)} bytes, SHA-256 matches')
open(out, 'wb').write(data)
