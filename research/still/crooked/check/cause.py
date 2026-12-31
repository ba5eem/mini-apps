#!/usr/bin/env python3
"""Is it the reader's own guesses that hold the map in the wrong place?  SIMULATION ONLY.  The truth is used here, to find the cause.

    python3 cause.py SEED SCREEN [name=value ...]        a photo as in trial.py, looked at by ../../nearer/read.py as it is.  Then, from where it got stuck:

  more of the same      the last step again, taught by its own guesses, up to twelve more rounds
  known cells alone     the same step with the same order, taught by the known cells and nothing else
  guesses made again    from the stuck map: answer, judge, step; four times over
"""
import copy, os, subprocess, sys, tempfile
import numpy as np
import trial
from scipy import ndimage as ndi
seed, screen, more = sys.argv[1], sys.argv[2], sys.argv[3:]
sys.path[:0] = [os.path.join(trial.STILL, 'nearer')]
with tempfile.TemporaryDirectory(dir=os.environ.get('S')) as d:
    r = subprocess.run([sys.executable, os.path.abspath(trial.__file__), 'photo', seed, screen, f'{d}/p.heic', f'{d}/truth', f'{d}/places.npz'] + more, capture_output=True, text=True)
    assert not r.returncode, r.stderr[-800:]
    places = {k: v for k, v in np.load(f'{d}/places.npz').items()}
    import read
    base = read.base if hasattr(read, 'base') else read
    R = base.Reader(f'{d}/p.heic', log=None)
q = (np.arange(25) + .5) * 15
v, u = (z.ravel() for z in np.meshgrid(q, q, indexing='ij'))


def off():
    x, y = R.pl(u, v, 1)
    s = np.stack([ndi.map_coordinates(places[n], [y / 8, (x - 1) / 8], order=3, mode='nearest') - w for n, w in (('U', u), ('V', v))])
    e = np.hypot(*(s - np.median(s, 1, keepdims=True)))
    return f'map off by {np.sqrt((e ** 2).mean()):.3f} cells, {e.max():.2f} at worst'


print(seed, screen, *more, '|', next(l.strip() for l in r.stdout.splitlines() if 'simulation' in l)[:130])
R.look()
lay, T, sure = R.lay, R.last, 1.0 - R.lay.frame
T0 = np.stack([lay.level[c][lay.known_sym[:, :, c]] for c in range(3)], -1)
s0 = lay.known.astype(float)
u0, v0 = base.middles(lay.known)


def seen():
    """How often known cells are guessed wrong, answered as after the first look."""
    R.X = None
    Y = R.answers(lay, T, sure, blocks=3)
    return 'known cells wrong ' + str(np.round(R.judge(lay, Y)[3], 3).tolist())


start = copy.deepcopy(R.pl)
print('  where it got stuck:                  ', off(), '|', seen(), flush=True)
R.settle(lay, T, sure, 6, 12)
print('  more of the same:                    ', off(), '|', seen(), flush=True)
R.pl = copy.deepcopy(start)
for _ in range(4):
    R.X = None
    _, T1, s1, _ = R.judge(lay, R.answers(lay, T, sure, blocks=3))
    s1[lay.frame] = 0
    R.settle(lay, T1, s1, 6, 3)
print('  guesses made again, four times over: ', off(), '|', seen(), flush=True)
R.pl = copy.deepcopy(start)
R.settle(lay, T0, s0, 6, 12, lam=1e-2)
print('  known cells alone, the same order:   ', off(), '|', seen(), flush=True)
