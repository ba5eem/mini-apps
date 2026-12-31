#!/usr/bin/env python3
"""The rounds with the error-correcting code from a kept state, with more patience.  SIMULATION ONLY: it needs the true bytes to say what is carried.

    python3 patient.py SNAP.pkl TRUTH ROUNDS WAIT      at most ROUNDS rounds; stops when the last WAIT rounds brought less than 0.005

The reader has 60 and 3 (../final/rounds.py, plain).
"""
import importlib.util, os, pickle, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
snap, truth, most, wait = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
sys.argv = ['read.py']
spec = importlib.util.spec_from_file_location('trust_reader', os.path.join(HERE, '..', 'trust', 'read.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
import cellcode, glass, inspect, pixels, rounds                          # noqa: E402
if os.environ.get('LIMIT'):                                             # as in ../trust/other/read.py
    m.judge.far = lambda shot: not shot.raw and len(shot.parts) > 1 and sum(len(p['home']) for p in shot.parts) ** .5 / (cellcode.SIDE + 2) < float(os.environ['LIMIT'])
text = inspect.getsource(rounds.plain)
for a, b in (('r > 5 and max(was[-3:]) < max(was[:-3]) + 0.005', f'r > {wait + 2} and max(was[-{wait}:]) < max(was[:-{wait}]) + 0.005'), ("say(f'round {r}: the code tells {told:.3f}')", "say(f'round {r}: the code tells {told:.4f}')")):
    assert a in text
    text = text.replace(a, b)
exec(compile(text, 'rounds.plain, patient', 'exec'), rounds.__dict__)
t0 = time.time()
say = lambda *a: print(f'{time.time() - t0:5.0f} s', *[str(x)[:120] for x in a], flush=True)
one = pickle.load(open(snap, 'rb'))
lay = cellcode.layout(one['size'])
coded = lay.coded(open(truth, 'rb').read())


def spy(cells):
    l = np.concatenate([x[lay.data.ravel()].ravel() for x in cells])
    l = (l[lay.perm] * (1 - 2.0 * lay.scramble)).astype(np.float32) * (1 - 2.0 * coded)
    say(f'      TRUE {1 - np.logaddexp(0, -l).mean() / np.log(2):.4f}')
    return ''


def whole(b, good):
    right = (b[:lay.code.k] == coded[:lay.code.k]).all()
    if right or good:
        say('THE RIGHT BITS' if right else 'ALL SUMS HOLD, WRONG BITS')
    return b'read' if right else None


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
data, passes, r = rounds.plain(lay, shots, one['x'], one['v'], one['p'], say, whole, eyes, one['T'], rounds=most, spy=spy)
say('READ' if data else 'not read', r, 'rounds')
