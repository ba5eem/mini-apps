#!/usr/bin/env python3
"""Does the reader always end with an answer?  ../../quick/check/poison.py for ../read.py, with ways of its own for what is new here.  SIMULATED photo; how the reader ends is MEASURED.

    python3 poison.py WAY photo [photo ...] [out.bin]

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
and new:
  lesson     1 pixel in 1000 has an infinite number when the finer weights are learnt, each time
  shifts     one number of the map of shifts of the finer weights is none, each time it is made
  huge       the finer weights are 1e30 times too big, once
  errors     what the guesses go wrong by is no number for 1 cell in 50, from the second look on
  guesses    1 in 50 of the guesses that are handed to the error-correcting code is no number, 1 in 50 without end, in every round
"""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('the_reader', os.path.join(HERE, '..', 'read.py'))
r = importlib.util.module_from_spec(spec)
sys.modules['the_reader'] = r
spec.loader.exec_module(r)
import numpy as np                                                     # noqa: E402
import pixels, places                                                  # noqa: E402
new, finer, base = r.anylens, r.finer, r.base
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
if way == 'lesson':
    lesson = finer.Shot.learn

    def learn(self, X, E, *a, **k):
        if self.parts[0]['P'] is not None:
            for p in self.parts:
                p['Y'][np.random.default_rng(2).random(len(p['Y'])) < .001] = np.inf
            said()
        return lesson(self, X, E, *a, **k)
    finer.Shot.learn = learn
if way == 'shifts':
    move = finer.Shot.move_to

    def move_to(self, new):
        if new is not None:
            new = np.array(new)
            new[0, 5, 5] = np.nan
            said()
        return move(self, new)
    finer.Shot.move_to = move_to
if way == 'huge':
    lesson2 = finer.Shot.learn

    def learn(self, X, E, *a, **k):
        lesson2(self, X, E, *a, **k)
        if self.parts[0]['P'] is not None and not count[0]:
            count[0] = 1
            for p in self.parts:
                p['W'] = p['W'] * 1e30
            said()
    finer.Shot.learn = learn
if way == 'errors':
    errors_ = pixels.Joint.errors

    def errors(self):
        e = np.array(errors_(self))
        if self.fixed.mean() < .5:
            count[0] += 1
            if count[0] > 2:
                e[np.random.default_rng(3).random(len(e)) < .02] = np.nan
                said()
        return e
    pixels.Joint.errors = errors
if way == 'guesses':
    make = base.Correct

    def correct(code):
        dec = make(code)
        run = dec.run

        def run_(llr, passes, *a):
            llr, w = np.array(llr, np.float32), np.random.default_rng(4).random(len(llr))
            llr[w < .02], llr[w > .98] = np.nan, np.inf
            said()
            return run(llr, passes, *a)
        dec.run = run_
        return dec
    base.Correct = correct
r.main(sys.argv[2:])
