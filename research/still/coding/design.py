"""Predicts which share of data an error-correcting code can hold with this reader, without running either.  COMPUTED from
curves measured on pretend photos (results/exit.jsonl, made by exit.py).

    python3 design.py [NAME ...]

The usual bookkeeping of "how much of a bit does a message carry" (an EXIT chart, with messages taken as Gaussian), done
place by place along the code, with every kind of bit (first, second, third bit of red, green, blue) kept apart, since they
are not equally clear.  The codes are all repeat-accumulate, as ../../wave/ldpc.py: a data bit sits in q sums, a parity bit
is the running total.

  plain       every data bit in 3 sums, bits scattered over the whole picture: today's code
  mixed       some data bits in 2 or 3 sums and some in many, the shares searched for at random (150 tries)
  chained     as chaincode.py builds it: read from one end to the other
It is good to a few hundredths, not better: the area is only a strict limit for hints that are either right or absent, and a chained
code comes out up to 5% "above" it here.  Use it to compare codes, not to set a size.  -> results/design.txt
"""
import json, os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))

_s = np.linspace(0, 60, 6001)
_x, _w = np.polynomial.hermite_e.hermegauss(120)
_w = _w / _w.sum()
_J = np.array([1 - (_w * np.logaddexp(0, -(s * s / 2 + s * _x))).sum() / np.log(2) for s in _s])
_J = np.maximum.accumulate(np.clip(_J, 0, 1))
_J[0] = 0


def J2(v):
    """How much a message of variance v carries."""
    return np.interp(np.sqrt(v), _s, _J)


_ok = np.concatenate([[True], np.diff(_J) > 1e-13])


def V(i):
    """And back: the variance of a message that carries i."""
    return np.interp(np.clip(i, 0, 1 - 1e-12), _J[_ok], _s[_ok]) ** 2


class Curve:
    def __init__(self, row):
        self.told = np.array(row['told'], float)
        got = np.maximum.accumulate(np.array([[x for c in b for x in c] for b in row['bits']]), 0)     # (told, kinds of bit)
        self.v = V(got)
        self.mean = got.mean(1)
        self.area = float(np.trapezoid(self.mean, self.told))

    def __call__(self, a):
        """told a (any shape) -> variance for every kind of bit (..., kinds)"""
        return np.stack([np.interp(a, self.told, self.v[:, j]) for j in range(self.v.shape[1])], -1)


def run(curve, k, c, link, q, share, mix=1.0, passes=3, rounds=400, trace=None):
    """k[p], c[p]: data bits and sums of place p (shares of the whole; parity bit = sum).  link[p, t]: the share of a data bit of
    place p's edges that go to the sums of place t.  q: how many sums a data bit is in (list), share: how many bits have each.
    -> how many rounds until every bit is known, or None."""
    L = len(k)
    q, share = np.array(q, float), np.array(share, float)
    edges = (share * q).sum()
    E = k[:, None] * edges * link                               # edges between place p and sums t
    dt = E.sum(0) / c                                           # data bits to a sum
    into = E / np.maximum(E.sum(0), 1e-30)                       # of the edges of sums t, the share from p
    back, bpar = np.zeros(L), np.zeros(L)                       # variance sums -> data bit, sums -> parity bit (by sums' place)
    told, last = np.zeros(L), 0
    for r in range(rounds):
        ch = curve(mix * told + (1 - mix) * told.mean())        # (L, kinds)
        for _ in range(passes):
            bp = link @ back                                    # mean variance over a bit's edges
            es = share * q / edges
            vd = sum(es[i] * J2(ch + (q[i] - 1) * bp[:, None]).mean(1) for i in range(len(q)))
            vp = J2(ch + bpar[:, None]).mean(1)
            id_, ip = into.T @ vd, vp                           # what a sum hears from a data bit / a parity bit
            ud, up = V(1 - id_), V(1 - ip)
            back = V(1 - J2(np.maximum(dt - 1, 0) * ud + 2 * up))
            bpar = V(1 - J2(dt * ud + up))
        bp = link @ back
        kd = sum(share[i] * J2(q[i] * bp) for i in range(len(q)))
        told = (k * kd + c * J2(2 * bpar)) / (k + c)
        if trace is not None:
            trace.append(told.copy())
        if told.min() > 0.9995:
            return r + 1
        if r % 10 == 9:
            if told.sum() < last + 1e-4 * min(L, 10):
                return None
            last = told.sum()
    return None


def plain(curve, R, q=(3,), share=(1,), **kw):
    one = np.ones(1)
    return run(curve, one * R, one * (1 - R), np.ones((1, 1)), q, share, passes=8, **kw)


def chained(curve, R, L=60, seed=(1, 1.2, 1.5, 1.4, 1.2), q=3, tail=.34, **kw):
    """The code as chaincode.py builds it.  L groups of cells, each as many coded bits.  Sums -1 to L.  Every data bit of
    group p has as many of its sums at p - 1 as at p and at p + 1.  Sums -1 (and L) have their parity bits in group 0 (and
    L - 1).  seed: how many sums the first ones (-1, 0, ...) have, against those in the middle; tail: how many the last have."""
    P = L + 2
    size = np.ones(P)
    size[:len(seed)], size[-1] = seed, tail
    c = (1 - R) * size / size.sum()
    cells = np.zeros((L, P))                                    # which group holds the parity bits of which sums
    cells[np.clip(np.arange(-1, L + 1), 0, L - 1), np.arange(P)] = 1
    k = 1 / L - cells @ c
    if k.min() <= 0:
        return None
    link = np.zeros((L, P))
    for p in range(L):
        link[p, p:p + 3] = 1 / 3
    return run2(curve, k, c, link, cells, q, **kw)


def run2(curve, k, c, link, cells, q, mix=0.9, passes=3, rounds=400, trace=None):
    """run(), with groups of cells and groups of sums told apart."""
    E = k[:, None] * q * link
    dt = E.sum(0) / c
    into = E / E.sum(0)
    back, bpar = np.zeros(len(c)), np.zeros(len(c))
    told, last = np.zeros(len(k)), 0
    size = k + cells @ c
    for r in range(rounds):
        ch = curve(mix * told + (1 - mix) * told.mean())
        for _ in range(passes):
            bp = link @ back
            vd = J2(ch + (q - 1) * bp[:, None]).mean(1)
            vp = J2(cells.T @ ch + bpar[:, None]).mean(1)
            ud, up = V(1 - into.T @ vd), V(1 - vp)
            back = V(1 - J2(np.maximum(dt - 1, 0) * ud + 2 * up))
            bpar = V(1 - J2(dt * ud + up))
        told = (k * J2(q * (link @ back)) + cells @ (c * J2(2 * bpar))) / size
        if trace is not None:
            trace.append(told.copy())
        if told.min() > 0.999:
            return r + 1
        if r % 10 == 9:
            if told.sum() < last + 1e-3:
                return None
            last = told.sum()
    return None


def best(f, lo=0.3, hi=0.95, steps=11):
    """The biggest share of data that f reads."""
    for _ in range(steps):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) else (lo, mid)
    return lo


def rows():
    return {json.loads(l)['name']: json.loads(l) for l in open(os.path.join(H, 'results', 'exit.jsonl'))}


def mixed(curve, start, tries=150):
    """The best of some random shares of light and heavy data bits.  -> share of data, sums a bit, shares of bits"""
    rng, top = np.random.default_rng(0), (start, (3,), (1,))
    for _ in range(tries):
        lo, mid, hi = int(rng.choice([2, 3])), int(rng.choice([3, 4, 5])), int(rng.choice([6, 8, 10, 13, 16, 20, 25, 30]))
        s = rng.dirichlet([4, 2, 1])
        if lo == 2:
            s = np.array([min(s[0], .3), 1 - min(s[0], .3) - min(s[2], .3), min(s[2], .3)])
        if plain(curve, top[0] + .001, (lo, mid, hi), s):
            top = (best(lambda r: plain(curve, r, (lo, mid, hi), s), top[0]), (lo, mid, hi), tuple(float(v) for v in s.round(3)))
    return top


if __name__ == '__main__':
    R = rows()
    out = open(os.path.join(H, 'results', 'design.txt'), 'w')

    def say(s):
        print(s, flush=True)
        print(s, file=out, flush=True)
    say('COMPUTED from curves measured on one pretend photo each.  The biggest share of data each code could hold.')
    for n in sys.argv[1:] or R:
        cv = Curve(R[n])
        say(f'{n}: levels {R[n]["M"]}.  The guesses carry {cv.mean[0]:.3f} told nothing, {cv.mean[-1]:.3f} told all; area {cv.area:.4f}')
        p = best(lambda r: plain(cv, r))
        m = mixed(cv, p)
        say(f'   today\'s code {p:.3f}   mixed {m[0]:.3f} (bits in {m[1]} sums, shares {m[2]})   ' +
            '   '.join(f'chained, {q} sums {best(lambda r: chained(cv, r, q=q)):.3f}' for q in (3, 4)))
        cv.v = np.repeat(V(cv.mean)[:, None], cv.v.shape[1], 1)
        say(f'   if every bit were as clear as the average one: today\'s code {best(lambda r: plain(cv, r)):.3f}   chained, 4 sums {best(lambda r: chained(cv, r, q=4)):.3f}'
            '   (so a rate of its own for each colour or each bit would gain nothing)')
