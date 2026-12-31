#!/usr/bin/env python3
"""The whole reader (../../whole/read.py), which first takes back what the phone did to the numbers of the file (undo.py).  EXPERIMENT, tried on half-real photos only.

    python3 read-undo.py photo [photo ...] [out.bin]

Nothing of ../../whole/ is changed: once the frame of the code is found, the numbers inside it go through undo.py and the reader goes on from there.  Finding the frame uses the file as it is.
KERNEL=w, m or u        the mean kernel of the 14 Pro at 0.5x, of the 14 Pro at 1x, of XR and 13 at 1x (../kernels.json).  none: leave the numbers alone.  m*1.2: stretched, as if it were 1.2 times as wide
WITHOUT=m               not this one: as if nobody had measured that phone
AGAIN=phone or even     what is put on in light afterwards: undo.py, Phone
NOISE, POWER, ABOUT     numbers for undo.py's Phone          ONLY=looks   ends when the code has been asked once
KERNEL=vote             (the usual way) all of VOTE are tried, each up to the first look, and the one with which the known cells carry most is taken.  It is told nothing about the phone
"""
import importlib.util, os, sys
STILL = os.environ.get('STILL') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


whole = load('whole_reader', os.path.join(STILL, 'whole', 'read.py'))
undo = load('undo', os.path.join(HERE, 'undo.py'))
import numpy as np                                                                    # noqa: E402
from PIL import Image, ImageDraw                                                      # noqa: E402
lean, base, anylens, SIDE = whole.lean, whole.base, whole.anylens, whole.judge.SIDE
VOTE = tuple(k for k in ('none', 'w', 'm', 'u') if k not in os.environ.get('WITHOUT', '').split(','))
KERNEL, AGAIN = os.environ.get('KERNEL', 'vote'), os.environ.get('AGAIN', 'even')
MEANS = undo.means(os.environ.get('HALFREAL') or os.path.join(STILL, 'halfreal'))
REAL = os.environ.get('HALFREAL') or os.path.join(STILL, 'halfreal')


def kernel(name):
    k, wide = (name.split('*') + ['1'])[:2]
    x = np.linspace(0, 1, 17); M = MEANS[k]
    return np.stack([[np.interp(np.minimum(x * float(wide), 1), x, M[:, a, b]) for b in range(3)] for a in range(3)]).transpose(2, 0, 1), k


class Reader(anylens.Reader):
    way = 'none'

    def cut_out(self, frame, whole_):
        super().cut_out(frame, whole_)
        if self.way == 'none' or self.no_view or not self.processed:
            return
        x, y = self.frame(np.array([20., SIDE - 20, SIDE - 20, 20]), np.array([20., 20, SIDE - 20, SIDE - 20]), 1)
        cell = float(np.mean(np.hypot(np.diff(np.r_[x, x[0]]), np.diff(np.r_[y, y[0]]))) / (SIDE - 40))
        if not 2.5 < cell < 12:
            return
        t = np.linspace(-1, SIDE + 1, 40); z = np.full(40, 1.); x, y = self.frame(np.r_[t, z * (SIDE + 1), t[::-1], -z], np.r_[-z, t, z * (SIDE + 1), t[::-1]], 1)
        im = Image.new('1', self.v.shape[1::-1]); ImageDraw.Draw(im).polygon([(float(a), float(b)) for a, b in zip(x, y)], fill=1)
        M, k = kernel(self.way); self.phone = undo.Phone(M, undo.left_over(REAL, k), cell, AGAIN, **{k.lower(): float(os.environ[k]) for k in ('NOISE', 'POWER', 'ABOUT') if k in os.environ})
        L = self.phone.lighten(self.v.a.astype(np.float32) / 255); self.before = L.astype(np.float16)
        self.v = lean.Numbers(np.round(255 * np.clip(undo.number(np.clip(self.phone.finish(L, np.array(im)), 0, 1)), 0, 1)).astype(np.uint8))         # whole numbers: the quick functions take no others

    def look(self, rungs=None):
        ways = VOTE if KERNEL == 'vote' else (KERNEL,)
        if not self.processed:
            ways = ('none',)
        first, best = {k: v for k, v in self.__dict__.items()}, None
        for w in ways:
            self.__dict__.clear(); self.__dict__.update(first); self.way = w
            if self.img is None:
                self.img = self.brightness()
            facts = super().look(rungs)
            told = -1. if 'why' in facts else float(anylens._names['carries'](self.lay, self.Y)[0])
            self.say(f'what the phone did taken for {w}: first look {told:.4f}')
            if best is None or told > best[0]:
                best = told, dict(self.__dict__), facts, w
            rungs = [facts['rung']] if told > .1 else rungs                          # the size is known by now
        self.__dict__.clear(); self.__dict__.update(best[1])
        if len(ways) > 1:
            self.say(f'taken: {best[3]}')
        self.say(f'first look: the known cells carry {best[0]:.4f} of their bits; that is what goes on')
        return best[2]


base.Reader = anylens.base.Reader = Reader
if os.environ.get('ONLY') == 'looks':                                                  # to try something: the code is asked once and no more
    import rounds, sys as _s
    _s.modules['stronger_read'].MOST = 1
if __name__ == '__main__':
    whole.main(sys.argv[1:])
