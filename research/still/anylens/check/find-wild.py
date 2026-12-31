#!/usr/bin/env python3
"""The finding alone on bends it was not made for (wild.py), on the quick pretend photos of ../quick.py.  SIMULATION ONLY.

    python3 find-wild.py FROM TO KIND [name=value ...]         seeds FROM to TO - 1

usual: the usual way of ../../trust/.   new: ../find.py by itself.   best: the four sides' own best view with r^2 and r^4, fitted to where the true sides are: nothing of find.py's shape can do better.
For each: the worst corner, the worst place inside, in cells.  The next step looks for the known cells up to 4 cells away from there, so 3 cells inside is taken as "near enough".
"""
import importlib.util, os, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, '..', '..', 'final'))
import wild                                                            # noqa: E402
spec = importlib.util.spec_from_file_location('find_test', os.path.join(HERE, '..', 'find-test.py'))
test = importlib.util.module_from_spec(spec)
spec.loader.exec_module(test)
spec = importlib.util.spec_from_file_location('trust_read', os.path.join(HERE, '..', '..', 'trust', 'read.py'))
trust = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trust)                                         # its finding is places.find_frames
usual = sys.modules['places'].find_frames
import find, quick                                                     # noqa: E402
frame = sys.modules['frame']
KINDS = dict(moustache='near', aside='near', slanted='near', ripple='near', rows='near', curved='desk', turned='far')
NEAR = 'tablet', 'phone', 'mac'


def best(see):
    """find.py's own fit, given the true rim."""
    t = np.linspace(.02, .98, 100)
    pts, side = [], []
    for k in range(4):
        a, b = find.WANT[k], find.WANT[(k + 1) % 4]
        q = a + t[:, None] * (b - a)
        pts.append(np.stack(see(q[:, 0], q[:, 1]), 1))
        side.append(np.full(100, k))
    pts, side = np.concatenate(pts), np.concatenate(side)
    centre, half = np.array([(wild.W - 1) / 2, (wild.H - 1) / 2]), np.hypot(wild.W, wild.H) / 2
    q = find.start(np.stack(see(*find.WANT.T), 1), centre)
    for loose in (4., .3):
        q, off = find.fit(pts, side, q, centre, half, loose)
    return test.off(find.places(q, centre, half), see, 375)


def main(a, b, kind, *words):
    given = {k: v if k in ('kind', 'way') else float(v) for k, v in (w.split('=') for w in words)}
    count = dict(usual=[0, 0, 0], new=[0, 0, 0])
    n = 0
    for seed in range(int(a), int(b)):
        rng = np.random.default_rng([seed, 9])
        what = dict(kind='monitor' if kind == 'curved' else NEAR[seed % 3], way=KINDS[kind], **{})
        what.update(given)
        lens = [None]

        def lens_for(bow, share, m, half, x, y):
            lens[0] = lens[0] or wild.draw(kind, np.random.default_rng([seed, 9]), m)
            return lens[0]
        if kind != 'turned':
            quick.lens_for = lens_for
        else:
            what.setdefault('turn', float(rng.uniform(20, 340)))
        img, see, facts = quick.shot(seed, **what)
        bows = wild.bow(lens[0], facts['m'] * 187.5) / facts['m'] if lens[0] else np.zeros(4)
        line = f"{seed} {kind:9s} {what['kind']:7s} {what['way']:4s} sides bow {' '.join(f'{q:+5.1f}' for q in bows)} tip {facts['tip']:4.1f} turn {facts['turn']:+6.1f} m {facts['m']:.2f} | best {'%.2f %.2f' % best(see)}"
        n += 1
        for w, f in (('usual', usual), ('new', find.find)):
            t = time.time()
            got = f(img[:, :, None])
            t = time.time() - t
            d = [test.off(g[0], see, 375) for g in got]
            k = int(np.argmin([q[0] for q in d])) if d else -1
            if d:
                count[w][0] += d[k][0] < 1
                count[w][1] += d[k][1] < 3
            else:
                count[w][2] += 1
            line += f' | {w} ' + (f'corners {d[k][0]:.2f} inside {d[k][1]:.2f} fit {got[k][2]:.3f} no {k + 1} of {len(d)}' if d else 'NOTHING') + f' {t:.0f} s'
        print(line, flush=True)
    print(f'{kind} {" ".join(words)}: ' + '; '.join(f'{w}: corners within a cell {c[0]} of {n}, inside within three {c[1]}, nothing found {c[2]}' for w, c in count.items()), flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
