#!/usr/bin/env python3
"""How much must a photo carry at the start before a code comes out, when the guesses get better as the code tells more?  SIMULATED, with the real decoder at full length, no reader.

    python3 trials.py CODE [CODE ...] [on=flat,half,full,9001,9015] [from=.58] [step=.0025] [passes=50]

flat, half, full   made-up hints, every bit alike.  Strength = start + much x curve(told), the curve of search.py, much = 0, a half, 1; told = the mean of what the code adds.
9001, 9015         the guesses of the reader itself at every single bit of that kept photo, as guesses.py kept them for nine steps of telling; between two steps a straight line.
                   So they are as unequal over the picture and over the kinds of bit as in a photo, and wrong as often.  How far the code has come is measured by how much is still
                   open (design.py, helped()).  Weaker or stronger photos: every guess is made less or more sure by the same factor.
After every round (`passes` passes of decoder.py) the hints are renewed.  Given up after 100 rounds, or when 8 rounds brought next to nothing.
CODE: p100, or a name in designs.json.
"""
import os, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
import decoder, design, designs
from design import J2, V, Photo
SCRATCH = os.environ.get('SCRATCH', '/tmp/claude-0/s/527848912626/scratchpad/x100')
TOLD, MORE = np.array([0, .25, .5, .75, .9, 1]), np.array([0, .051, .098, .132, .138, .142])                                            # as in search.py


def carried(l):
    a = np.minimum(np.abs(l), 40.0)
    p = 1 / (1 + np.exp(-a))
    return 1 - (p * np.logaddexp(0, -a) + (1 - p) * np.logaddexp(0, a)) / np.log(2)


class Even:
    """Every bit alike."""

    def __init__(self, much, n):
        self.much, self.noise = much, np.random.default_rng(3).normal(size=n)

    def ready(self, start):
        self.start = start

    def hints(self, add=None, llr=None):
        told = 0. if add is None else carried(add[::5]).mean()
        s2 = float(V(self.start + self.much * np.interp(told, TOLD, MORE)))
        return (s2 / 2 + s2 ** .5 * self.noise).astype(np.float32)


class Kept:
    """The guesses of a kept photo."""

    def __init__(self, name):
        z = np.load(f'{SCRATCH}/g{name}.npz')
        self.told, self.guess, ring = z['told'], z['guess'], z['ring']
        g = self.guess.reshape(len(self.told), 3, len(ring), 3).astype(np.float32)
        mi = 1 - np.logaddexp(0, -g) / np.log(2)
        at = np.clip(np.stack([mi[:, :, ring == r].mean(2) for r in range(8)], -1).reshape(-1, 9, 8), .003, .999)
        many = np.repeat(np.bincount(ring, minlength=8)[None], 9, 0) / ring.size / 9
        self.photo = Photo(name, self.told, at, many, np.arange(72).reshape(9, 8))
        self.kind = np.stack([np.stack([(c * 3 + b) * 8 + ring for b in range(3)], 1) for c in range(3)]).ravel()
        self.noise = np.random.default_rng(3).normal(size=len(self.kind)).astype(np.float32)
        self.base = float((at[0] * many).sum())

    def ready(self, start):
        lo, hi = .3, 3.
        for _ in range(30):
            m = (lo * hi) ** .5
            lo, hi = (m, hi) if self.photo.carried(m)[0] < start else (lo, m)
        self.gain = hi
        self.open, self.alike = self.photo.helped(hi)

    def hints(self, add=None, llr=None):
        a = 0. if add is None else float(np.interp((1 - carried((add + llr)[::5])).mean(), self.open, self.alike))
        a = min(a, self.told[-1])
        i = min(np.searchsorted(self.told, a, 'right') - 1, len(self.told) - 2)
        f = (a - self.told[i]) / (self.told[i + 1] - self.told[i])
        l = self.guess[i].astype(np.float32) * (1 - f) + self.guess[i + 1].astype(np.float32) * f
        v = self.photo.strength(np.array([a]), 1.)[0, :, 0][self.kind].astype(np.float32)
        g = self.gain
        if g < 1:
            return (g * l + np.sqrt(g * (1 - g) * v) * self.noise).astype(np.float32)
        return (l + (g - 1) * v / 2 + np.sqrt((g - 1) * v) * self.noise).astype(np.float32)


def comes_out(code, place, photo, start, passes=50, most=100, wait=8):
    """-> True or False, rounds, share of wrong data bits"""
    photo.ready(start)
    dec, open_, add, l = decoder.Decoder(code), [], None, None
    for r in range(1, most + 1):
        l = photo.hints(add if add is None else back(add, place), None if l is None else l)
        bits, good, add = dec.run(l[place], passes)
        if good:
            return not bits.any(), r, float(bits.mean())
        open_.append(float((1 - carried((add + l[place])[::5])).mean()))
        if r > wait + 2 and open_[-1] > open_[-wait] - .0005:
            break
    return False, r, float(bits.mean())


def back(add, place):
    out = np.empty_like(add)
    out[place] = add
    return out


def least(code, place, photo, start, step, passes):
    """The least start that comes out: up from `start` in steps, then halfway back."""
    notes = []
    w = start
    while w < .8:
        ok, r, wrong = comes_out(code, place, photo, w, passes)
        notes.append(f'{w:.4f} {"yes" if ok else "no"} {r} {wrong:.4f}')
        if ok and len(notes) == 1:                                        # began too high
            w -= 4 * step
            notes.pop()
            continue
        if ok:
            return w, notes
        w = round(w + step, 5)
    return None, notes


if __name__ == '__main__':
    words = dict(w.split('=') for w in sys.argv[1:] if '=' in w)
    names = [w for w in sys.argv[1:] if '=' not in w]
    n = designs.cellcode.layout('p100').nbits
    on = words.get('on', 'flat,half,full,9001,9015').split(',')
    first = dict(flat=.69, half=.63, full=.58)
    for photo in on:
        ph = Even(dict(flat=0, half=.5, full=1)[photo], n) if photo in first else Kept(photo)
        for name in names:
            code, place = designs.get(name)
            t = time.time()
            got, notes = least(code, place, ph, float(words.get('from', first.get(photo, .59))), float(words.get('step', .0025)), int(words.get('passes', 50)))
            print(f'{name} on {photo}: comes out from {got}   ({"; ".join(notes[-3:])})  {time.time() - t:.0f} s', flush=True)
