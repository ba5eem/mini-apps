#!/usr/bin/env python3
"""More sums spoilt on purpose than ../poison.py spoils, and later in the reading.  SIMULATED photo; how the reader ends is MEASURED.

    python3 poison2.py WAY photo [photo ...] [out.bin]

  one        an infinite number in the sums of one single cell, at every look, the slow rounds too
  minus      the same with minus infinity and "not a number" in turn, in five cells
  late       nothing until the slow rounds have begun; then no numbers in the sums of all cells, once
  told       what the cells tell the error-correcting code is no number in 1 bit of 20, in every round
  first      the picture's light has a hole of 150 x 150 camera pixels without numbers, in the middle of the photo, from the moment it is opened
  second     several photos: from the second photo on, the answers of all cells are no numbers.  Is the first one read alone?
"""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('anylens_read', os.path.join(HERE, '..', 'read.py'))
new = importlib.util.module_from_spec(spec)
spec.loader.exec_module(new)
import numpy as np                                                     # noqa: E402
way, pixels, count = sys.argv[1], new.pixels, [0]
said = lambda s='': print(f'      poisoned: {way} {s}', flush=True)
plain = pixels.Joint


class Joint(plain):
    def look(self, *a, **k):
        super().look(*a, **k)
        if self.fixed.mean() > .5:
            return
        count[0] += 1
        n = len(self.G)
        if way == 'one':
            np.asarray(self.G)[n // 2 + 7] = np.inf
        elif way == 'minus':
            np.asarray(self.G)[n // 3:n // 3 + 5] = [-np.inf, np.nan][count[0] % 2]
        elif way == 'late' and count[0] == 3:
            np.asarray(self.G)[:] = np.nan
        else:
            return
        said(f'look {count[0]}')


if way in ('one', 'minus', 'late'):
    pixels.Joint = Joint
if way == 'told':
    rounds = importlib.import_module('rounds')
    BT = next(v for k, v in vars(rounds).items() if isinstance(v, type) and hasattr(v, 'to_code'))
    ask = BT.to_code

    def to_code(self, cells):
        llr = np.array(ask(self, cells))
        llr[np.random.default_rng(count[0]).random(llr.shape) < .05] = np.nan
        count[0] += 1
        said(f'round {count[0]}')
        return llr
    BT.to_code = to_code
if way == 'first':
    begin = new.Reader.__init__

    def init(self, *a, **k):
        begin(self, *a, **k)
        H, W = self.v.shape[:2]
        sl = np.s_[H // 2 - 75:H // 2 + 75, W // 2 - 75:W // 2 + 75]
        self.v[sl] = np.nan
        self.img[sl] = np.nan
        if self.sites:
            self.sites[0][sl] = np.nan
        said()
    new.Reader.__init__ = init
if way == 'second':
    ask = new.Reader.answers
    opened = new.Reader.__init__

    def init(self, *a, **k):
        opened(self, *a, **k)
        count[0] += 1

    def answers(self, *a, **k):
        Y = ask(self, *a, **k)
        if count[0] > 1:
            Y[:] = np.nan
            said()
        return Y
    new.Reader.__init__, new.Reader.answers = init, answers
if __name__ == '__main__':
    new.trust.main(sys.argv[2:])
