"""Designs the mix of light and heavy bits, better reckoned than design.py and for bits that are strewn over the picture without regard to the place.  COMPUTED.

    python3 mix.py                       what p100, the mix of search.py, x100 and z100 need, and a perfect code
    python3 mix.py 0 .5 .5 1.5 1.5 1     the best mix when the photos flat, half, full, 9001, 9015 and 9012x2 (a pair of a phone) count so much (results/curves.json)

design.py kept only one number of a crowd of messages, how much they carry on average, and got from there to what a sum says by a rule of thumb.  That is out by some thousandths of
a bit when very sure and very unsure messages come together, as here.  What a sum says can be had exactly: with t = tanh(message / 2), what it carries is a series in the means of t^2,
t^4, t^6 ..., and each of those means is simply the product of the same means of what goes in.  So those means are what is kept here.  Still taken for granted: a sum's own
word is spread like a Gaussian.  trials.py says with the real decoder how good that is.
"""
import numpy as np
from scipy.optimize import linprog
from design import J2, RATE, V, even, kept

Q = np.array([2, 3, 4, 5, 6, 7, 8, 10, 13, 17, 22, 30, 40, 60, 80], float)
# the powers that are looked at, and how much each counts: 1 to 8 one by one, after that one for a whole stretch
_e = np.unique(np.round(np.geomspace(8.5, 60000, 14) - .5)).astype(int)
_all = np.arange(1, 60001)
_c = 1 / (2. * _all * (2 * _all - 1)) / np.log(2)
POWER, COUNT = list(range(1, 9)), list(_c[:8])
for _a, _b in zip(_e[:-1], _e[1:]):
    _k = _all[_a:_b]
    POWER.append(int(round((_c[_a:_b].sum() / (_c[_a:_b] / _k).sum()))))
    COUNT.append(_c[_a:_b].sum())
COUNT[-1] += 1 - sum(COUNT)
POWER, COUNT = np.array(POWER), np.array(COUNT)
_s = np.concatenate([np.linspace(0, 12, 1201), np.linspace(12.05, 45, 660)])
_x, _w = np.polynomial.hermite_e.hermegauss(180)
_w = _w / _w.sum()
_m = _s[:, None] ** 2 / 2 + _s[:, None] * _x
_l = np.log(np.maximum(np.abs(np.tanh(_m / 2)), 1e-30))
LEFT = np.stack([-np.expm1(2 * k * _l) @ _w for k in POWER], 1)            # 1 - mean of t^2k, by strength
LEFT[0] = 1
LEFT = np.maximum(np.minimum.accumulate(LEFT, 0), 1e-14)
_r = np.linspace(0, 45, 9001)
LEFT = np.stack([np.exp(np.interp(_r, _s, np.log(l))) for l in LEFT.T], 1).astype(np.float32)


def left(v):
    return LEFT[np.minimum(np.sqrt(v) * 200, 9000).astype(np.int32)]


X = np.linspace(0, 40, 321)                                               # square roots of variances
A = np.r_[np.linspace(0, .3, 25), np.linspace(.32, 1, 35)]
B = np.concatenate([V(np.concatenate([np.linspace(.002, .03, 15), np.linspace(.035, .15, 24), np.linspace(.16, .9, 40), 1 - np.geomspace(.09, 1e-4, 16)]))])


class Seen:
    """A photo at one gain: everything about its places averaged, for looking up."""

    def __init__(self, photo, gain):
        v, p = photo.strength(A, gain), (photo.p * photo.w[:, None]).ravel()
        v = v.reshape(len(A), -1)
        keep = p > 0
        v, p = v[:, keep], (p[keep] / p[keep].sum()).astype(np.float32)
        self.known, self.left = np.empty((len(A), len(X)), np.float32), np.empty((len(A), len(X), len(POWER)), np.float32)
        for i, x in enumerate(X):
            t = v + x * x
            self.known[:, i] = J2(t) @ p
            self.left[:, i] = np.einsum('ask,s->ak', left(t), p)
        u = (1 - J2(v + V(A)[:, None])) @ p
        u[-1] = 0
        self.open, self.alike = np.minimum.accumulate(u)[::-1], A[::-1]
        self.start = float(self.known[0, 0])

    def at(self, a, x, what):
        """a, x (n, b): looked up between four points"""
        i = np.clip(np.searchsorted(A, a, 'right') - 1, 0, len(A) - 2)
        f = (a - A[i]) / (A[i + 1] - A[i])
        s = np.minimum(np.sqrt(x), X[-1] - 1e-6) / (X[1] - X[0])
        j = s.astype(int)
        g = s - j
        if what == 'known':
            T = self.known
        else:
            T, f, g = self.left, f[..., None], g[..., None]
        return (1 - f) * ((1 - g) * T[i, j] + g * T[i, j + 1]) + f * ((1 - g) * T[i + 1, j] + g * T[i + 1, j + 1])


_kept = {}


def seen(photo, gain):
    key = photo.name, round(float(gain), 6)
    if key not in _kept:
        if len(_kept) > 400:
            _kept.clear()
        _kept[key] = Seen(photo, gain)
    return _kept[key]


def ways(s, x, b=B, turns=60):
    """x (n, len(Q)): data bits by number of sums, as shares of all coded bits.  At each b (the variance of a sum's word to a data bit), the rest settled:
    -> what the sums say next, in bits (n, b), and how far the telling has come (n, b)"""
    n, nb = len(x), len(b)
    R = x.sum(1)
    P = 1 - R
    edges = x @ Q
    c = edges / P
    lo = np.floor(c)
    fr = c - lo                                                           # sums with one more
    a, bp = np.zeros((n, nb)), np.zeros((n, nb))
    use = np.flatnonzero(x.any(0))
    es = x[:, use] * Q[use] / edges[:, None]
    big = np.broadcast_to
    lx, fx = lo[:, None, None], fr[:, None, None]
    for t in range(turns):
        D = sum(es[:, i, None, None] * s.at(a, big((Q[q] - 1) * b, a.shape), 'left') for i, q in enumerate(use))
        L = np.log1p(-np.minimum(D, 1 - 1e-7))
        for _ in range(3):
            Y = np.log1p(-np.minimum(s.at(a, bp, 'left'), 1 - 1e-7))
            say = 1 - (-(1 - fx) * np.expm1(lx * L + Y) - fx * np.expm1((lx + 1) * L + Y)) @ COUNT
            bp = V(say)
        known = sum(x[:, q, None] * s.at(a, big(Q[q] * b, a.shape), 'known') for q in use) + P[:, None] * s.at(a, 2 * bp, 'known')
        a_new = np.interp(1 - known, s.open, s.alike)
        still = np.abs(a_new - a).max()
        a = a_new
        if still < 2e-5 and t > 2:
            break
    Y = np.log1p(-np.minimum(s.at(a, bp, 'left'), 1 - 1e-7))
    e = (fr * (lo + 1) / c)[:, None, None]
    return 1 - (-(1 - e) * np.expm1((lx - 1) * L + 2 * Y) - e * np.expm1(lx * L + 2 * Y)) @ COUNT, a


HAVE = J2(B)


def slack(d=.0012, end=.2, b=HAVE):
    """How much more than now the sums must say next: d, and near the end that share of what is left."""
    return np.minimum(d, end * (1 - b))


GAINS = np.geomspace(.5, 2.2, 298)                                          # half a hundredth apart


def needs(photo, x, d=.0012, end=.2, full=False):
    """The least the guesses must carry at the start.  Between two gains a straight line."""
    lo, hi = 0, len(GAINS) - 1
    m = lambda i: (ways(seen(photo, GAINS[i]), x[None])[0][0] - HAVE - slack(d, end)).min()
    while hi - lo > 1:
        i = (lo + hi) // 2
        lo, hi = (lo, i) if m(i) >= 0 else (i, hi)
    a, b = m(lo), m(hi)
    f = -a / (b - a) if b > a else 1.
    s = (1 - f) * seen(photo, GAINS[lo]).start + f * seen(photo, GAINS[hi]).start
    return (s, hi) if full else s


def improve(photos, x, trust, d, end, most_edges=None):
    n, h = len(Q), 1e-4
    rows, rhs, now = [], [], []
    for j, p in enumerate(photos):
        start, i = needs(p, x, d, end, True)
        now.append(start)
        X_ = np.concatenate([x[None], x[None] + h * np.eye(n)])
        t = ways(seen(p, GAINS[i]), X_)[0]                                 # more data bits than there is room for; put right by the balance below
        up = ways(seen(p, GAINS[min(i + 1, len(GAINS) - 1)]), x[None])[0][0]
        base = t[0] - HAVE - slack(d, end)
        near = base < .03
        ds = seen(p, GAINS[min(i + 1, len(GAINS) - 1)]).start - seen(p, GAINS[i]).start
        D, G = (t[1:] - t[0]) / h, (up - t[0]) / ds
        g = np.zeros((near.sum(), len(photos)))
        g[:, j] = G[near]
        rows.append(np.concatenate([-D[:, near].T, -g], 1))
        rhs.append(base[near] + G[near] * (start - seen(p, GAINS[i]).start) * 0)
    cost = np.r_[np.zeros(n), [p.weight for p in photos]]
    eq = [np.r_[np.ones(n), np.zeros(len(photos))]]
    A_ub, b_ub = np.concatenate(rows), np.concatenate(rhs)
    if most_edges:
        A_ub, b_ub = np.concatenate([A_ub, np.r_[Q, np.zeros(len(photos))][None]]), np.r_[b_ub, most_edges * RATE - x @ Q]
    got = linprog(cost, A_ub=A_ub, b_ub=b_ub, A_eq=np.array(eq), b_eq=[0], bounds=[(max(-trust, -v), trust) for v in x] + [(-.03, .03)] * len(photos), method='highs')
    if got.status:
        return None, now
    new = np.maximum(x + got.x[:n], 0)
    new[new < 1e-6] = 0
    return new * RATE / new.sum(), now


def optimise(photos, x, rounds=40, trust=.03, d=.0012, end=.2, most_edges=None):
    w, best, new = np.array([p.weight for p in photos]), None, x
    for _ in range(rounds):
        got, now = improve(photos, new, trust, d, end, most_edges)
        if best is None or now @ w < best[0] - 2e-5:
            best = now @ w, new, now
        else:
            trust /= 2
            if trust < 3e-4:
                break
            got, now = improve(photos, best[1], trust, d, end, most_edges)
        if got is None:
            trust /= 2
            got = best[1]
        new = got
    return best


def words(text):
    x = np.zeros(len(Q))
    for e in text.split():
        q, v = e.split(':')
        x[list(Q).index(float(q))] = float(v)
    return x * RATE / x.sum()


def show(x):
    return ' '.join(f'{int(q)}:{v / x.sum():.3f}' for q, v in zip(Q, x) if v > 3e-4) + f'  mean {x @ Q / x.sum():.2f}'


if __name__ == '__main__':
    import sys
    import x100
    one = np.zeros((9, 8), int)
    photos = [even('flat', 0, one), even('half', .5, one), even('full', 1, one), kept('9001'), kept('9015'), kept('9012x2')]
    print('COMPUTED: what the guesses must carry at the start.  ' + ' '.join(p.name for p in photos))
    line = lambda name, got: print(f'{name:32s}' + ' '.join(f'{g:.4f}' for g in got), flush=True)
    if len(sys.argv) == 1:
        line('a perfect code', [p.perfect() for p in photos])
        for name, x in (('p100', words('3:1')), ('search.py', words('2:.304 3:.371 5:.156 6:.084 8:.043 40:.042')), *((n, words(' '.join(f'{q}:{v}' for q, v in m.items()))) for n, m in (('x100', x100.FIRST), ('z100', x100.MIX)))):
            line(name, [needs(p, x, 1e-5, .02) for p in photos])
    else:
        w = np.array([float(v) for v in sys.argv[1:7]])
        for p, v in zip(photos, w / w.sum()):
            p.weight = v
        b = optimise([p for p in photos if p.weight], words('2:0.320 3:0.523 6:0.10 22:0.035 80:0.022'), d=.0006, end=.12, trust=.04)
        print(show(b[1]))
        line('needs', [needs(p, b[1], 1e-5, .02) for p in photos])
