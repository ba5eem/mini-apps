#!/usr/bin/env python3
"""How often are the corners of the code found within a cell?  The finding alone, on the quick pretend photos of quick.py.  SIMULATION ONLY.

    python3 find-test.py FROM TO [all] [name=value ...] > out.txt      seeds FROM to TO - 1.  `all`: three ways of finding on the same photos, not only find.py

  usual    ../final/frame.py's as ../trust/ uses it (with ../reader/places.py's looser second try)
  trial    the trial mends of ../raw/read4.py and ../raw/check/inwards.py, only if the usual way finds nothing
  new      find.py by itself
What is found counts if one of the frames that are handed on (the known cells choose between them) has all four corners within a cell of the true ones, whichever way up.
bow, tip and so on: see quick.py.  What isn't given is drawn by lot: the bow from -15 to 15 cells near, -3 to 3 from afar.
"""
import importlib.util, os, sys, time
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, '..', 'final'))
KINDS = ('tablet', 'near'), ('phone', 'near'), ('mac', 'near'), ('monitor', 'desk'), ('phone', 'far'), ('tablet', 'far'), ('mac', 'far'), ('monitor', 'near')


def off(pl, see, SIDE):
    """The worst corner and the worst place inside, in cells of the picture, for the best way up: where does the reader believe that it is looking, when it looks at the true place?
    (Near the corner of a code whose sides bow in by 15 cells a cell is up to three times as long in the photo as in the middle, so camera pixels would say something else.)"""
    g = np.linspace(4, SIDE - 4, 24)
    U, V = [q.ravel() for q in np.meshgrid(g, g)]
    best = (99., 99.)
    for k in range(4):
        q, d = pl.turned(k), []
        for u, v in ((np.array([0., SIDE, SIDE, 0]), np.array([0., 0, SIDE, SIDE])), (U, V)):
            a, b = q.back(*see(u, v))
            d.append(float(np.hypot(a - u, b - v).max()))
        best = min(best, tuple(d))
    return best


def main(a, b, *words):
    if 'all' in words:                                                 # the trial mends change frame.py for good, so they come first and are kept by name
        spec = importlib.util.spec_from_file_location('inwards', os.path.join(HERE, '..', 'raw', 'check', 'inwards.py'))
        inwards = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(inwards)
        frame, places = sys.modules['frame'], sys.modules['places']
        ways = dict(usual=inwards.four.before, trial=inwards.find_frames)
    else:
        import frame
        ways = {}
    import find, quick
    ways['new'] = find.find
    given = dict(w.split('=') for w in words if '=' in w)
    given = {k: v if k in ('kind', 'way') else float(v) for k, v in given.items()}
    total = {w: [0, 0, 0.] for w in ways}
    for seed in range(int(a), int(b)):
        rng = np.random.default_rng([seed, 1])
        kind, way = KINDS[seed % len(KINDS)]
        what = dict(dict(kind=kind, way=way, bow=rng.uniform(-15, 15) if way == 'near' else rng.uniform(-3, 3)), **given)
        try:
            img, see, facts = quick.shot(seed, **what)
        except ValueError as e:
            print(seed, what, e, flush=True)
            continue
        line = f"{seed} {what['kind']:7s} {what['way']:4s} bow {what['bow']:+5.1f} a {facts['a']:+.2f} b {facts['b']:+.2f} tip {facts['tip']:4.1f} apart {facts['apart']:3.0f} m {facts['m']:.2f}"
        for w, f in ways.items():
            t = time.time()
            try:
                got = f(img[:, :, None])
            except Exception as e:
                got = []
                line += f' {type(e).__name__}'
            t = time.time() - t
            d = [off(g[0], see, frame.SIDE) for g in got]
            n = int(np.argmin([q[0] for q in d])) if d else -1
            ok = n >= 0 and d[n][0] < 1
            total[w][0] += ok
            total[w][1] += 1
            total[w][2] += t
            line += f' | {w} {"yes" if ok else "NO "} ' + (f'corners {d[n][0]:.2f} inside {d[n][1]:.2f} fit {got[n][2]:.3f} no {n + 1} of {len(d)}' if d else 'nothing') + f' {t:.0f} s'
        print(line, flush=True)
    print('within a cell: ' + ', '.join(f'{w} {k} of {n} ({t / max(n, 1):.1f} s each)' for w, (k, n, t) in total.items()))


if __name__ == '__main__':
    main(*sys.argv[1:])
