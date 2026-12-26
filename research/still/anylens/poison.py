#!/usr/bin/env python3
"""Does the reader always end?  Its sums are spoilt on purpose, in one place at a time, while it reads.  SIMULATION ONLY.

    python3 poison.py WAY photo [photo ...]

  pixels     an infinite number in the sums of 1 cell in 50, at each look at the whole picture
  all        the same in every cell, at the first look at the whole picture
  weights    the weights that say how a pixel is made of cells are no numbers at the first look at the whole picture
  answers    1 cell in 50 has no number for an answer, before the first guesses
  map        the map of the places holds no numbers after the known cells have been followed
  view       the usual way of finding hands on a view of the code that is no view: numbers without end
  clock      numpy's own least squares is put back and given an infinite number, so that it never comes back.  The clock is set to 60 seconds
"""
import importlib.util, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('anylens_read', os.path.join(HERE, 'read.py'))
new = importlib.util.module_from_spec(spec)
spec.loader.exec_module(new)
import numpy as np                                                     # noqa: E402
way, pixels, places, looks = sys.argv[1], new.pixels, new.places, [0]
said = lambda: print(f'      poisoned: {way}', flush=True)


class Joint(pixels.Joint):
    def look(self, *a, **k):
        super().look(*a, **k)
        if self.fixed.mean() > .5:                                     # only the patch in the middle
            return
        looks[0] += 1
        if way == 'pixels' or way == 'all' and looks[0] == 1:
            some = np.random.default_rng(looks[0]).random(len(self.G)) < (.02 if way == 'pixels' else 2)
            self.G[some] = np.inf
            said()
        if way == 'clock' and looks[0] == 1:
            said()
            A = np.random.default_rng(0).normal(size=(500, 3))         # hang.py's.  Not every matrix with an infinite number in it hangs
            A[7, :2] = np.inf
            new.least(A, np.random.default_rng(1).normal(size=500), rcond=None)


if way in ('pixels', 'all', 'clock'):
    pixels.Joint = Joint
if way == 'clock':
    new.QUIET = 60
if way == 'weights':
    plain = pixels.Shot.learn

    def learn(self, X, E, *a, **k):
        plain(self, X, E, *a, **k)
        if len(X) and sum(len(p['home']) for p in self.parts) > 3e6 and not looks[0]:
            looks[0] = 1
            for p in self.parts:
                p['W'][:] = np.nan
            said()
    pixels.Shot.learn = learn
if way == 'answers':
    ask = new.Reader.answers

    def answers(self, *a, **k):
        Y = ask(self, *a, **k)
        if not looks[0]:
            looks[0] = 1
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
    find = new.usual

    def usual(img):
        said()
        return [(new.find.frame.Places(np.full((3, 3), np.inf), 0., (2015., 1511.), 2520.), 5.9, .1)] + find(img)
    new.usual = usual
new.trust.main(sys.argv[2:])
