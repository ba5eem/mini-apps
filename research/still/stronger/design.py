"""Designs a mix of light and heavy bits for a code that is read back from a photo.  COMPUTED: messages taken as Gaussian; nothing is read here.

    python3 design.py 9001 a9.json           the best mix for that kept photo when the number of sums may go by the kind of bit (needs what guesses.py leaves behind)

A first try.  Letting the number of sums go by the place looked better here and was not when the reader and the code went back and forth (a9 against a1 in
results/loop-9001-a1-a9-c1.txt), so mix.py does without, and reckons better.  Kept for that result, and because mix.py and trials.py use Photo.

What is new against search.py:
  photos    a code is judged on photos as they are, not on one even strength: every kind of bit (first, second, third bit of a level, of red, green, blue) in every ring of
            the picture has its own strength, taken from the reader's own guesses (guesses.py), and grows its own way as the code tells more.
  places    how many sums a bit is in may go by its kind and by how far it is from the middle.  So may which places the parity bits get.
  slope     not tried at random.  A code comes out if, at every point on the way, what the sums say next is more than what they say now.  How that margin changes with every
            share is worked out, and the best small step for all photos at once is a linear programme.  Then again from there.

    x[q, k]   data bits in q sums at places of kind k, as a share of all coded bits;  y[k] the same for parity bits.  Together w[k], how many such places there are.
"""
import json, os
import numpy as np
from scipy.optimize import linprog

RATE = float(os.environ.get('RATE', 0.6677))
SCRATCH = os.environ.get('SCRATCH', '/tmp/claude-0/s/527848912626/scratchpad/x100')
CURVES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results', 'curves.json')
_s = np.linspace(0, 40, 8001)
_x, _w = np.polynomial.hermite_e.hermegauss(160)
_w = _w / _w.sum()
_J = np.array([1 - (_w * np.logaddexp(0, -(s * s / 2 + s * _x))).sum() / np.log(2) for s in _s])
_J = np.maximum.accumulate(np.clip(_J, 0, 1))
_J[0] = 0
_u = np.concatenate([[True], np.diff(_J) > 1e-13])
_r = np.linspace(0, 40, 40001)                                            # even steps, so that looking up is quick
_Jr = np.interp(_r, _s, _J)


def J2(v):
    """How much a message of this variance carries."""
    t = np.minimum(np.sqrt(v), 39.9) * 1000
    i = t.astype(np.int32)
    a = _Jr[i]
    return a + (_Jr[i + 1] - a) * (t - i)


def V(i):
    return np.interp(np.clip(i, 0, 1 - 1e-11), _J[_u], _s[_u]) ** 2


class Photo:
    """How the places of a photo look: at (told, 9 kinds, 8 rings) what they carry, many (9, 8) how many there are (shares).
    group (9, 8): which places the design tells apart, a number for each."""

    def __init__(self, name, told, at, many, group, weight=1.0):
        self.name, self.told, self.weight = name, np.asarray(told, float), weight
        at = np.maximum.accumulate(at, 0)                                 # what is told more never makes it less
        k = np.asarray(group).ravel()
        kinds = k.max() + 1
        self.kinds, self.w = kinds, np.bincount(k, many.ravel(), kinds)
        # sub places: (kinds, most) with their share within the kind
        most = max(np.bincount(k))
        self.v, self.p = np.zeros((len(told), kinds, most)), np.zeros((kinds, most))
        for a in range(kinds):
            q = np.flatnonzero(k == a)
            self.p[a, :len(q)] = many.ravel()[q] / self.w[a]
            self.v[:, a, :len(q)] = V(at.reshape(len(told), -1)[:, q])
        self.start = float((at[0] * many).sum())
        self.mean = (at * many).sum((1, 2))

    def strength(self, told, gain):
        """-> (len(told), kinds, sub): the variance of every kind of guess, all of them times gain"""
        i = np.clip(np.searchsorted(self.told, told, 'right') - 1, 0, len(self.told) - 2)
        f = np.clip((told - self.told[i]) / (self.told[i + 1] - self.told[i]), 0, None)[:, None, None]
        return np.maximum(gain * (self.v[i] * (1 - f) + self.v[i + 1] * f), 0)

    def helped(self, gain, n=61):
        """What counts for the reader is not how loud the code speaks but how much is still open once it has spoken: a word about a bit that the photo showed clearly tells
        the reader nothing new.  -> how much of a bit is still open when every bit alike is told a, and a, for looking up"""
        a = np.linspace(0, 1, n)
        open_ = ((1 - J2(self.strength(a, gain) + V(a)[:, None, None])) * self.p).sum(-1) @ self.w
        open_[-1] = 0
        return np.minimum.accumulate(open_)[::-1], a[::-1]

    def carried(self, gain, told=0.):
        """What the guesses carry when so much is told already"""
        v = self.strength(np.atleast_1d(np.asarray(told, float)), gain)
        return ((J2(v) * self.p).sum(-1) * self.w).sum(-1)

    def perfect(self, rate=RATE):
        """What a perfect code would need: the mean over the whole way is the rate."""
        a = np.linspace(0, 1, 101)
        lo, hi = .2, 5.
        for _ in range(30):
            m = (lo * hi) ** .5
            lo, hi = (m, hi) if np.trapezoid(self.carried(m, a), a) < rate else (lo, m)
        return float(self.carried(hi)[0])


def curves(name):
    """-> told, what the guesses of a kept photo carried then by (channel and bit, ring), how many bits of each sort there are.  From results/curves.json, or else from what guesses.py
    left behind (some 20 MB a photo, not kept in the repository)."""
    known = json.load(open(CURVES)) if os.path.exists(CURVES) else {}
    if name not in known:
        z = np.load(f'{SCRATCH}/g{name}.npz')
        told, ring = z['told'], z['ring']
        mi = 1 - np.logaddexp(0, -z['guess'].reshape(len(told), 3, len(ring), 3).astype(np.float32)) / np.log(2)
        at = np.stack([mi[:, :, ring == r].mean(2) for r in range(8)], -1).reshape(-1, 9, 8)
        known[name] = dict(told=told.round(4).tolist(), at=at.round(5).astype(float).tolist(), ring=np.bincount(ring, minlength=8).tolist())
        json.dump(known, open(CURVES, 'w'))
    c = known[name]
    return np.array(c['told']), np.array(c['at']), np.repeat(np.array(c['ring'], float)[None], 9, 0) / sum(c['ring']) / 9


def kept(name, group=None, weight=1.0):
    """The guesses of a kept photo, averaged over every kind of bit in every ring."""
    told, at, many = curves(name)
    at = np.concatenate([at, at[-1:] + (at[-1:] - at[-2:-1]) * (1 - told[-1]) / (told[-1] - told[-2])])           # told all: drawn on from the last two
    return Photo(name, np.r_[told, 1.], np.clip(at, .003, .999), many, np.zeros((9, 8), int) if group is None else group, weight)


def even(name, much, group, told=(0, .25, .5, .75, .9, 1), more=(0, .051, .098, .132, .138, .142), base=.62, weight=1.0):
    """The three made-up photos of search.py: every place alike."""
    return Photo(name, told, np.repeat(np.repeat((base + much * np.array(more))[:, None, None], 9, 1), 8, 2), np.full((9, 8), 1 / 72), group, weight)


class Mix:
    def __init__(self, Q, x, y):
        self.Q, self.x, self.y = np.asarray(Q, float), np.asarray(x, float), np.asarray(y, float)

    def flat(self):
        return np.concatenate([self.x.ravel(), self.y])

    @staticmethod
    def back(Q, z, kinds):
        return Mix(Q, z[:len(Q) * kinds].reshape(len(Q), kinds), z[len(Q) * kinds:])

    def show(self):
        t = self.x.sum(1) / self.x.sum()
        return ' '.join(f'{int(q)}:{v:.3f}' for q, v in zip(self.Q, t) if v > .0005) + f'  mean {(t * self.Q).sum():.2f}'


B = np.concatenate([[0], V(np.concatenate([np.linspace(.004, .12, 24), np.linspace(.13, .9, 40), 1 - np.geomspace(.09, 1e-4, 16)]))])       # where on the way the margin is looked at


def ways(photo, mixes, gain, b=B, turns=40, checks=None):
    """For each mix, and each b (the variance of what the sums say to the data bits): everything else settled, what do the sums say next?
    mixes: x (n, Q, K), y (n, K) -> next (n, b) as a share of a bit, and told (n, b)"""
    Q, x, y = mixes
    n, nb = len(x), len(b)
    R1 = y.sum(1)                                                          # sums, as a share of all coded bits
    edges = (x * Q[None, :, None]).sum((1, 2))
    c = edges / R1
    lo = np.floor(c)
    frac = c - lo                                                         # sums with one more
    e_hi = frac * (lo + 1) / c                                            # of the data edges, those in bigger sums
    told, bpar = np.zeros((n, nb)), np.zeros((n, nb))
    still_open, alike = photo.helped(gain)
    l, f = lo[:, None], frac[:, None]
    used = [i for i in range(len(Q)) if x[:, i].any()]
    for t in range(turns):
        ch = photo.strength(told.ravel(), gain).reshape(n, nb, photo.kinds, -1)           # (n, b, K, sub)
        vp = ((J2(ch + bpar[:, :, None, None]) * photo.p).sum(-1) * y[:, None]).sum(-1) / R1[:, None]
        vd, known = np.zeros((n, nb)), np.zeros((n, nb))
        for i in used:
            q = Q[i]
            vd += q * ((J2(ch + (q - 1) * b[None, :, None, None]) * photo.p).sum(-1) * x[:, None, i]).sum(-1)
            known += ((J2(ch + q * b[None, :, None, None]) * photo.p).sum(-1) * x[:, None, i]).sum(-1)
        vd /= edges[:, None]
        ud, up = V(1 - vd), V(1 - vp)
        for _ in range(4):                                                 # the parity bits among themselves, the photo as it stands
            new = V(1 - (1 - f) * J2(l * ud + up) - f * J2((l + 1) * ud + up))
            vp = ((J2(ch + new[:, :, None, None]) * photo.p).sum(-1) * y[:, None]).sum(-1) / R1[:, None]
            up = V(1 - vp)
        known += ((J2(ch + 2 * new[:, :, None, None]) * photo.p).sum(-1) * y[:, None]).sum(-1)
        told_new = np.interp(1 - known / (x.sum((1, 2)) + R1)[:, None], still_open, alike)
        still = max(np.abs(J2(new) - J2(bpar)).max(), np.abs(told_new - told).max())
        bpar, told = new, told_new
        if still < 1e-5:
            break
    f = e_hi[:, None]
    nxt = 1 - (1 - f) * J2((l - 1) * ud + 2 * up) - f * J2(l * ud + 2 * up)
    return nxt, told


def margins(photo, mix, gain, **kw):
    n, t = ways(photo, (mix.Q, mix.x[None], mix.y[None]), gain, **kw)
    return n[0] - J2(kw.get('b', B)), t[0]


def slack(b=B, d=.0012):
    """How much the sums must say more each time, so that it does not take for ever."""
    return np.minimum(d, .12 * (1 - J2(b)))


def needs(photo, mix, lo=.6, hi=1.6, steps=12, d=.0012):
    """The least gain at which the mix comes out, and what the guesses then carry at the start."""
    s = slack(d=d)
    for _ in range(steps):
        m = (lo * hi) ** .5
        ok = (margins(photo, mix, m)[0] > s).all()
        lo, hi = (lo, m) if ok else (m, hi)
    return hi, float(photo.carried(hi)[0])


def improve(photos, mix, trust=.01, d=.0012, tail=0., allow=None):
    """One step: a linear programme over small changes.  -> the new mix, or the old one with None if nothing is better"""
    Q, K = mix.Q, mix.x.shape[1]
    z = mix.flat()
    n = len(z)
    w = photos[0].w
    h = 2e-4
    A, r, gains, now = [], [], [], []
    for p in photos:
        g, start = needs(p, mix, d=d)
        gains.append(g)
        now.append(start)
        base, _ = margins(p, mix, g)
        near = base < slack(d=d) + .02
        b = B[near]
        X = np.repeat(z[None], n, 0) + h * np.eye(n)
        x, y = X[:, :len(Q) * K].reshape(n, len(Q), K), X[:, len(Q) * K:]
        out = np.concatenate([ways(p, (Q, x[i:i + 16], y[i:i + 16]), g, b=b)[0] for i in range(0, n, 16)])
        D = (out - (base[near] + J2(b))[None]) / h                          # (n, b)
        dg = (margins(p, mix, g * 1.002, b=b)[0] - base[near]) / (g * .002)
        ds = float(p.carried(g * 1.002)[0] - start) / (g * .002)               # change of the start with the gain
        A.append((D.T, dg / ds, len(photos)))
        r.append(base[near] - slack(b, d))
    # unknown: dz (n), dstart (photos).  margin + D dz + (dg/ds) dstart >= 0
    rows, rhs = [], []
    for i, ((D, G, m), q) in enumerate(zip(A, r)):
        s = np.zeros((len(q), m))
        s[:, i] = G
        rows.append(np.concatenate([-D, -s], 1))
        rhs.append(q)
    c = np.concatenate([np.full(n, 0.) + tail * np.concatenate([np.repeat(Q, K), np.zeros(K)]), [p.weight for p in photos]])
    Aeq, beq = [], []
    for k in range(K):                                                     # every place is used once
        e = np.zeros(n + len(photos))
        e[[i * K + k for i in range(len(Q))]] = 1
        e[len(Q) * K + k] = 1
        Aeq.append(e)
        beq.append(0)
    e = np.zeros(n + len(photos))
    e[len(Q) * K:n] = 1
    Aeq.append(e)
    beq.append(0)
    most = np.inf if allow is None else allow
    bounds = [(max(-trust, -v), min(trust, m - v) if np.isfinite(m) else trust) for v, m in zip(z, np.broadcast_to(most, n))] + [(-.03, .03)] * len(photos)
    got = linprog(c, A_ub=np.concatenate(rows), b_ub=np.concatenate(rhs), A_eq=np.array(Aeq), b_eq=beq, bounds=bounds, method='highs')
    if got.status:
        return None, now, None
    new = np.maximum(z + got.x[:n], 0)
    new[new < 1e-7] = 0
    return Mix.back(Q, new, K), now, got.fun


if __name__ == '__main__':
    import sys
    Q = [2, 3, 4, 5, 6, 8, 10, 13, 17, 22, 30, 40, 60]
    group = np.repeat(np.arange(9)[:, None], 8, 1)
    p = kept(sys.argv[1], group)
    x = np.zeros((len(Q), 9))
    for q, v in ((2, .25), (3, .5), (6, .17), (13, .05), (40, .03)):
        x[Q.index(q)] = v * RATE * p.w
    new, best, trust = Mix(Q, x, (1 - RATE) * p.w), None, .03
    print('a perfect code would need', round(p.perfect(), 4))
    for _ in range(25):
        got, now, _ = improve([p], new, trust)
        if best is None or now[0] < best[1] - 3e-5:
            best = new, now[0]
        else:
            trust /= 2
            if trust < 4e-4:
                break
            got = improve([p], best[0], trust)[0]
        if got is None:
            break
        new = got
    print('needs', round(best[1], 4), best[0].show())
    json.dump(dict(Q=Q, x=best[0].x.round(6).tolist(), y=best[0].y.round(6).tolist(), group=group.tolist()), open(sys.argv[2], 'w'))
