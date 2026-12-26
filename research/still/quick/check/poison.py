#!/usr/bin/env python3
"""Does the quick reader always end with an answer?  ../../anylens/poison.py and its check/poison2.py spoil sums on purpose, but they write into arrays that ../read.py does not use any more.  These ways reach
what it does use.  SIMULATED photo; how the reader ends is MEASURED.

    python3 poison.py WAY photo [photo ...] [out.bin]          READER=old: the same with ../../anylens/read.py, as far as it has the same numbers

  none       nothing is spoilt
  pixels     an infinite number in the sums of 1 cell in 50, at each look at the whole picture
  all        no numbers in the sums of every cell, at the first look at the whole picture
  one        an infinite number in one single cell, at every look
  late       nothing until the third look at the whole picture; then no numbers in all sums, once
  weights    the weights that say how a pixel is made of cells are no numbers at the first look at the whole picture
  answers    1 cell in 50 has no number for an answer, before the first guesses
  map        the map of the places holds no numbers after the known cells have been followed
  view       the usual way of finding hands on a view that is no view: numbers without end
  shot       one number of the map of the places is none when the single pixels are taken out of the photo
  hole       the map of the places is good but for a patch of 6 x 6 cells, where it holds no numbers when the single pixels are taken out
  site       a raw photo: 150 x 150 camera pixels in the middle without numbers when the single pixels are taken out
"""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
old = os.environ.get('READER') == 'old'
spec = importlib.util.spec_from_file_location('the_reader', os.path.join(HERE, *(('..', '..', 'anylens', 'read.py') if old else ('..', 'read.py'))))
r = importlib.util.module_from_spec(spec)
sys.modules['the_reader'] = r
spec.loader.exec_module(r)
import numpy as np                                                     # noqa: E402
import pixels, places                                                  # noqa: E402
new = r if old else r.reader                                           # ../../anylens/read.py
way, count = sys.argv[1], [0]
said = lambda s='': print(f'      poisoned: {way} {s}', flush=True)


def spoil(G, who, what):
    if isinstance(G, np.ndarray):
        G[who] = what
        return
    n = np.arange(len(G.own))[who]
    G.own[n] = G.sum[n] = what
    skip = -G.room.ctypes.data % 64 // 2                               # where the table begins in its room
    wide, line = G.wide, 41 * 9 * 400
    for k in np.atleast_1d(n)[:20000]:                                 # the cell with those round it: sums[row][of 41][16 cells][pair of colours][cell]
        i, j = divmod(int(k), wide)
        t = G.room[skip + i * line:skip + (i + 1) * line].reshape(41, 25, 9, 16)
        t[:, j // 16, :, j % 16] = what


class Joint(pixels.Joint):
    def look(self, *a, **k):
        super().look(*a, **k)
        if self.fixed.mean() > .5:
            return
        count[0] += 1
        n = pixels.NW
        if way == 'pixels':
            spoil(self.G, np.random.default_rng(count[0]).random(n) < .02, np.inf)
        elif way == 'all' and count[0] == 1 or way == 'late' and count[0] == 3:
            spoil(self.G, np.ones(n, bool), np.nan)
        elif way == 'one':
            spoil(self.G, np.arange(n) == n // 2 + 7, np.inf)
        else:
            return
        said(f'look {count[0]}')


if way in ('pixels', 'all', 'one', 'late'):
    pixels.Joint = Joint
if way == 'weights':
    plain = pixels.Shot.learn

    def learn(self, X, E, *a, **k):
        plain(self, X, E, *a, **k)
        if sum(len(p['home']) for p in self.parts) > 1e6 and not count[0]:
            count[0] = 1
            for p in self.parts:
                p['W'] = np.full_like(p['W'], np.nan)
            said()
    pixels.Shot.learn = learn
if way == 'answers':
    ask = new.Reader.answers

    def answers(self, *a, **k):
        Y = ask(self, *a, **k)
        if not count[0]:
            count[0] = 1
            Y[np.random.default_rng(1).random(Y.shape[:2]) < .02] = np.nan
            said()
        return Y
    new.Reader.answers = answers
if way == 'map':
    follow = places.Known.alone

    def alone(self, pl):
        pl = follow(self, pl)
        pl.coef[:] = np.nan
        said()
        return pl
    places.Known.alone = alone
if way == 'view':
    usual_ = new.usual

    def usual(img):
        said()
        return [(new.find.frame.Places(np.full((3, 3), np.inf), 0., (2015., 1511.), 2520.), 5.9, .1)] + usual_(img)
    new.usual = usual
if way in ('shot', 'site', 'hole'):
    begin = pixels.Shot.__init__

    def init(self, rd, *a, **k):
        said()
        if way == 'shot':
            keep = rd.pl.coef.copy()
            rd.pl.coef[1, 0, 0] = np.nan
        elif rd.sites:
            H, W = rd.sites[0].shape
            rd.sites[0][H // 2 - 75:H // 2 + 75, W // 2 - 75:W // 2 + 75] = np.nan
        kind = type(rd.pl)
        if way == 'hole':
            rd.pl.__class__ = type('Places', (kind,), dict(__call__=lambda pl, u, v, p: np.where((np.abs(np.asarray(u) - 100) < 3) & (np.abs(np.asarray(v) - 100) < 3), np.nan, kind.__call__(pl, u, v, p))))
        try:
            begin(self, rd, *a, **k)
        finally:
            rd.pl.__class__ = kind
        if way == 'shot':
            rd.pl.coef[:] = keep
    pixels.Shot.__init__ = init
r.trust.main(sys.argv[2:])
