#!/usr/bin/env python3
"""How noisy is a bare raw photo at its red, green and blue photosites, and is the noise alike from one photosite to the next?

    python3 -I noise3.py OUT.jsonl photo.dng [...]

The photo is taken apart into its four kinds of photosites (red, two greens, blue).  Each is cut into squares of 16 x 16 of its own; a sloping plane is
taken off each square.  What is left over is noise and what the thing itself has of grain.  To find even squares without cheating, a square of one kind
is chosen by how even the OTHER three kinds are there: their noise knows nothing of this one's, so picking even squares does not make the noise look smaller
than it is.  The evenest tenth at each brightness is used.

Written down for each photo and colour, all in shares of the full range:
  S, O     the straight line  spread^2 = S x brightness + O  through the brightness steps
  at       the steps themselves: brightness, spread, how many squares
  grain    how much alike the two greens are at one place (they sit cornerwise next to each other): 0 = pure noise, above 0 = there is still real grain in
           the squares, or the phone has smoothed
  next     how much alike neighbours of one kind are, to the side, down and cornerwise (two photosites apart).  0 = every photosite for itself
  cell     noise of the average over 6 x 6 photosites (about one cell of our code in a near photo; 9 red, 18 green, 9 blue), against what it would be if every
           photosite were for itself: 1 = as expected, 1.3 = the cell is 1.3 times noisier than the single photosites say
  rows, columns   the spread of whole rows (columns) of 16 against what independent photosites would give; 1 = no stripes
"""
import json, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edge3
n = 16
t = (np.arange(n) - (n - 1) / 2) / n
P = np.stack([np.ones((n, n)), np.repeat(t[:, None], n, 1), np.repeat(t[None], n, 0)]).reshape(3, -1)
P = P / np.sqrt((P ** 2).sum(1, keepdims=True))
DOF = n * n - 3


def tiles(p):
    H, W = p.shape[0] // n, p.shape[1] // n
    b = p[:H * n, :W * n].reshape(H, n, W, n).swapaxes(1, 2).reshape(H * W, n * n).astype(np.float64)
    k = b @ P.T
    return b.mean(1), b - k @ P


def small(r):
    """left-overs of 16 x 16 of one kind -> averages of 3 x 3 of them, 5 x 5 to a square"""
    return r.reshape(-1, n, n)[:, :15, :15].reshape(-1, 5, 3, 5, 3).mean((2, 4))


_e = np.random.default_rng(0).normal(size=(4000, n * n))
SMALL = (small(_e - _e @ P.T @ P) ** 2).mean() * 9                                       # what independent photosites give (the sloping plane takes a little away)


def one(v, c):
    planes = {}
    for y in (0, 1):
        for x in (0, 1):
            col = int(c[y, x])
            planes[('red', 'green', 'blue')[col] + ('2' if col == 1 and 'green' in planes else '')] = v[y::2, x::2]
    h, w = min(p.shape[0] for p in planes.values()), min(p.shape[1] for p in planes.values())
    T = {k: tiles(p[:h, :w]) for k, p in planes.items()}
    var = {k: (r ** 2).sum(1) / DOF for k, (m, r) in T.items()}
    out = {}
    for k, (m, r) in T.items():
        rest = [q for q in T if q != k]
        rel = sum(var[q] / np.maximum(T[q][0], .004) for q in rest)                   # noise grows with the light: compare spread^2 to brightness
        ok = np.all([(T[q][0] < .93) & (T[q][0] > .002) for q in T], axis=0)
        rows, used = [], []
        for lo in np.geomspace(.004, .9, 22):
            s = np.nonzero(ok & (m >= lo) & (m < lo * 1.28))[0]
            if len(s) < 60:
                continue
            s = s[np.argsort(rel[s])[:max(12, len(s) // 10)]]
            rows.append((float(m[s].mean()), float(var[k][s].mean()), len(s)))
            used.append(s)
        if len(rows) < 3:
            continue
        a = np.array(rows)
        wgt = np.sqrt(a[:, 2]) / a[:, 1]
        S, O = np.linalg.lstsq(np.stack([a[:, 0], np.ones(len(a))], 1) * wgt[:, None], a[:, 1] * wgt, rcond=None)[0]
        s = np.unique(np.concatenate(used))
        q = (r[s] / np.sqrt(np.maximum(S * m[s] + O, 1e-9))[:, None]).reshape(-1, n, n)       # noise made alike at every brightness
        V = (q ** 2).mean()
        other = 'green2' if k == 'green' else 'green'
        cross = np.corrcoef(r[s].ravel(), T[other][1][s].ravel())[0, 1] if k != other else 0
        bias = 3 / n / n
        w = 1 / np.maximum(S * m[s] + O, 1e-9)[:, None, None]
        a = small(r[s])
        if k in ('green', 'green2'):
            o = small(T[other][1][s])
            a, w, count = (a + o) / 2, 1 / np.maximum((var[k][s] + var[other][s]) / 2, 1e-9)[:, None, None], 18
        else:
            count = 9
        out[k] = dict(cell=float(np.sqrt((a ** 2 * w).mean() * count / SMALL)), S=float(S), O=float(O), at=[[round(x, 6 if i != 1 else 10) for i, x in enumerate(z)] for z in rows], grain=float(cross),
                      next=[float((q[:, :, 1:] * q[:, :, :-1]).mean() / V + bias), float((q[:, 1:] * q[:, :-1]).mean() / V + bias), float((q[:, 1:, 1:] * q[:, :-1, :-1]).mean() / V + bias)],
                      rows=float((q.mean(2) ** 2).mean() / V * n * n / (n - 2)), columns=float((q.mean(1) ** 2).mean() / V * n * n / (n - 2)))
    return out


def at(S, O, x):
    """spread as a share of the light x"""
    return float(np.sqrt(max(0, S * x + O)) / x)


def main():
    out = sys.argv[1]
    done = {json.loads(l)['file'] for l in open(out)} if os.path.exists(out) else set()
    for p in sys.argv[2:]:
        f = os.path.basename(p)
        if f in done:
            continue
        w = edge3.load(p)
        if w is None:
            print(f, 'colours filled in already, not measured'); continue
        r = one(*w)
        with open(out, 'a') as g:
            g.write(json.dumps(dict(file=f, **r)) + '\n')
        print(f, '  '.join(f"{k} {at(d['S'], d['O'], .6) * 100:.2f}% at 0.6, {at(d['S'], d['O'], .1) * 100:.2f}% at 0.1, grain {d['grain']:+.2f}, next {d['next'][0]:+.2f} {d['next'][1]:+.2f}, rows {d['rows']:.2f} columns {d['columns']:.2f} cell {d['cell']:.2f}" for k, d in r.items()), flush=True)


if __name__ == '__main__':
    main()
