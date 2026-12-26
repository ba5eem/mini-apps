#!/usr/bin/env python3
"""What the reader's guesses at the coded bits look like as the code tells it more.  SIMULATION ONLY: it needs the true bytes.

    python3 guesses.py KEPT.pkl TRUTH OUT.npz

The reader of ../trust/ starts from a state kept by ../shared/snap.py, with its own weights learnt from its own guesses: nothing but the made-up words of the code comes from the truth.
It is told 0, .05, .1, .2, .3, .45, .6, .8, .95 of every bit, one after the other, as in the rounds.  At each step all its guesses are kept, turned so that a plus is right.
OUT  told (steps), guess (steps, places) float16; places in the order colour, cell, bit of the level, as in ../final/cellcode.py before the shuffle; ring (cells): 0 middle to 7 corner.
trials.py uses them to try a code on hints that are as unequal as in a photo.
"""
import importlib.util, os, pickle, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
snap, truth, out = sys.argv[1:4]
sys.argv = ['read.py']
spec = importlib.util.spec_from_file_location('trust_reader', os.path.join(HERE, '..', 'trust', 'read.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
import cellcode, glass, pixels, rounds                                    # noqa: E402
t0 = time.time()
say = lambda *a: print(f'{time.time() - t0:5.0f} s', *a, flush=True)
one = pickle.load(open(snap, 'rb'))
lay = cellcode.layout(one['size'])
bits = lay.coded(open(truth, 'rb').read())
turn = np.empty(lay.nbits, np.float32)                                     # +1 where a plus is right, by place
turn[lay.perm] = 1 - 2.0 * (bits ^ lay.scramble)


class Eye:
    pass


shots, eyes = [], []
for s in one['shots']:
    q = pixels.Shot.__new__(pixels.Shot)
    q.raw, q.parts, q.rng = s['raw'], s['parts'], np.random.default_rng(3)
    shots.append(q)
for e in one['eyes'] or []:
    q = Eye()
    q.img, q.pl = e['img'], e['pl']
    eyes.append(q)
if one['far'] < 1.8:
    rounds.which_screen = lambda *a: pixels.Cells()
else:
    glass.repeat = lambda rd, T: (one['often'], one['far'])
jt, bt, cells = rounds.begin(lay, shots, one['x'], one['v'], one['p'], lambda s: None, eyes, one['T'], None)
i, j = np.nonzero(lay.data)
ring = np.minimum((np.hypot(i - 187, j - 187) / (187 * 2 ** .5) * 8).astype(int), 7)
x = np.random.default_rng(1).normal(size=200000)
share = lambda s: 1 - np.logaddexp(0, -(s * s / 2 + s * x)).mean() / np.log(2)


def size(want):
    lo, hi = .01, 12.
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if share(m) < want else (lo, m)
    return lo


def keep(cells, t):
    l = np.concatenate([x[lay.data.ravel()].ravel() for x in cells]) * turn
    got = 1 - np.logaddexp(0, -l) / np.log(2)
    kinds = got.reshape(3, lay.nd, 3)
    told.append(t)
    say(f'told {t}: TRUE {got.mean():.4f} | rings ' + ' '.join(f'{kinds[:, ring == r].mean():.2f}' for r in range(8)) + ' | bits of red, green, blue ' + ' '.join(f'{v:.2f}' for v in kinds.mean(1).ravel()))
    return l.astype(np.float16)


told, kept = [], []
noise = np.random.default_rng(11).normal(size=lay.nbits)
kept.append(keep(cells, 0))
for t in (.05, .1, .2, .3, .45, .6, .8, .95):
    s = size(t)
    jt.give(bt.from_code(((1 - 2.0 * bits) * (s * s / 2 + s * noise)).astype(np.float32)))
    for r in range(3):
        jt.pass_on()
        if r == 1:
            jt.together()
            jt.look(1.0)
        jt.judge()
        jt.tune()
    kept.append(keep(jt.out(), t))
np.savez(out, told=told, guess=np.stack(kept), ring=ring)
