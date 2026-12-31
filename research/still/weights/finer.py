"""How the photo makes a cell may change over the picture in finer ways than before.  A part of read.py.

../final/pixels.py lets the weights change over the picture, but only in bumps about one cell wide, and only as a parabola does.  A lens that is softer at one side
makes the middle of a cell's picture lower and its rim higher, within half a cell.  Bumps one cell wide cannot follow that, and what they miss looks like noise.
Here the changes are made of the shapes that such changes really have: the weights as they are in the middle of the picture, and how those change when they are moved
a little (first slopes) and softened a little, one way or the other (second slopes), and so on.  And each may change over the picture as a surface of the fourth order.
"""
import copy, ctypes, inspect, os, shutil, subprocess, sys, tempfile
import numpy as np
from scipy import ndimage as ndi
import glass, pixels, rounds
from cellcode import SIDE

judge = sys.modules['judge']
HERE = os.path.dirname(os.path.abspath(__file__))
NF, TF, FT, OLD = pixels.NF, pixels.TF, pixels.FT, judge.Shot
EVEN = NF * NF * 3
OFF, ON = os.environ.get('OFF', '').split(), os.environ.get('ON', '').split()
if 'mix' not in ON and 'mix' not in judge.OFF:
    judge.OFF.append('mix')                                              # taking the three colours of a pixel apart costs a lot where colour is soft: see vote()
SHAPES, MORE = int(os.environ.get('SHAPES', 27)), 2                    # so many times more pixels to learn from than ../trust/ takes, if they come in classes
_x = np.linspace(-2.5, 2.5, 101)
_B = TF[np.round((_x + 2.5) / 5 * pixels.STEPS).astype(int)]          # the bumps on a grid of 1/20 cell
_back = np.linalg.solve(_B.T @ _B + 1e-6 * np.eye(NF), _B.T)
KNOTS, SEEN, FASTER, LIKELY_SHIFT = 17, 600000, 2., .02
f32 = pixels.f32


def compiled():
    own = tempfile.mkdtemp()
    try:
        subprocess.run(['cc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', os.path.join(HERE, 'finer.c'), '-o', own + '/finer.so', '-lm'], check=True, capture_output=True)
        lib = ctypes.CDLL(own + '/finer.so')
    except (OSError, subprocess.CalledProcessError):
        return None
    finally:
        shutil.rmtree(own, ignore_errors=True)
    f, i, h = (np.ctypeslib.ndpointer(t, flags='C') for t in (np.float32, np.int32, np.int16))
    n, k = ctypes.c_long, ctypes.c_int
    lib.weigh.argtypes, lib.weigh.restype = [n, k, k, k, i, h, h, f, f, i, f, f], None
    return lib


FAST = None if os.environ.get('NO_FAST') else compiled()


def place(u, v):
    """How the weights may change over the picture: every product of the two directions up to the fourth order, each about as big as the others, 0 in the mean."""
    a, b = (u - SIDE / 2) / (SIDE / 2), (v - SIDE / 2) / (SIDE / 2)
    L = lambda t: (t, 1.5 * t * t - .5, 2.5 * t ** 3 - 1.5 * t, (35 * t ** 4 - 30 * t * t + 3) / 8)        # Legendre's: 0 in the mean and apart from each other
    A, B = L(a), L(b)
    q = [A[0], B[0], A[1], A[0] * B[0], B[1], A[2], A[1] * B[0], A[0] * B[1], B[2], A[3], A[2] * B[0], A[1] * B[1], A[0] * B[2], B[3]]
    return np.stack(q, -1).astype(np.float32)


Q = place(np.zeros(1), np.zeros(1)).shape[1]
_k = np.linspace(0, SIDE, KNOTS)
_s = np.linalg.qr(np.c_[np.ones(KNOTS ** 2), place(np.tile(_k, KNOTS), np.repeat(_k, KNOTS))].astype(float))[0]
SMOOTH = _s @ _s.T                                                      # the part of a map of shifts that place() can say
ORDER = np.array([1, 1, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 4])


def shapes(W, many=SHAPES):
    """W: the weights that are the same everywhere (bumps down, colour, bumps across; channels) -> the shapes in which they may change, (NF * NF, many), on the fine bumps."""
    W = W.reshape(NF, 3, NF, -1)
    C, out = W.shape[-1], []
    K = [_B @ W[:, c, :, c if C == 3 else 0] @ _B.T for c in range(3)]  # the weight of a cell in its own colour, by how far off it lies
    size = [np.sqrt((k ** 2).mean()) for k in K]
    for k, s in zip(K, size):
        if s < .25 * max(size):                                         # a pixel of a raw photo hardly sees the other two colours: nothing to go by
            continue
        d = lambda a, ax: np.gradient(a, _x, axis=ax)
        x, y = d(k, 1), d(k, 0)
        xx, xy, yy = d(x, 1), d(x, 0), d(y, 0)
        lap = xx + yy
        out += [k, x, y, xx, xy, yy, d(lap, 1), d(lap, 0), d(d(lap, 0), 0) + d(d(lap, 1), 1)]
    A = np.stack([(_back @ (a / np.sqrt((a ** 2).mean())) @ _back.T).ravel() for a in out], 1)
    return np.linalg.svd(A, full_matrices=False)[0][:, :many]


class Shot(OLD):
    def add(self, uv, mask, values):
        super().add(uv, mask, values)
        self.parts[-1]['P'] = True                                      # the terms of place are worked out where they are asked for

    def begin(self, s):
        """Takes over the weights another one has learnt from the middle."""
        self.through(s.src)
        for p, q in zip(self.parts, s.parts):
            W = np.zeros((EVEN * (1 + Q) + 1 + Q, q['W'].shape[1]), np.float32)
            W[:EVEN], W[-1 - Q] = q['W'][:-1], q['W'][-1]
            p['W'], p['seen'] = W, q['seen']
            p['var'] = np.ones((len(p['home']), p['many']), np.float32)

    def weights(self, p, at, W):
        if p['P'] is None:
            return super().weights(p, at, W)
        n, C, V = len(at), W.shape[1], self.src.V
        P, ku, kv = place(p['u'][at], p['v'][at]), p['ku'][at], p['kv'][at]
        H = np.empty((C, n, V * V * 3), np.float32)
        for c in range(C):
            if FAST:
                FAST.weigh(n, V, NF, Q, np.ascontiguousarray(p['home'][at], np.int32), ku, kv, P, TF, FT, f32(W[:-1 - Q, c]), H[c])
                continue
            w = W[:-1 - Q, c].reshape(1 + Q, -1)
            new = np.r_[True, np.diff(p['home'][at]) != 0]
            whose = np.cumsum(new) - 1
            w = (w[0] + P[new] @ w[1:]).reshape(-1, NF, 3, NF)
            for s in range(0, n, 4000):
                k = np.s_[s:s + 4000]
                t = np.einsum('nrd,ndca->nrca', TF[kv[k]], w[whose[k]], optimize=True)
                H[c, k] = np.einsum('nrca,nqa->nrqc', t, TF[ku[k]], optimize=True).reshape(-1, V * V * 3)
        return H, W[-1 - Q] + P @ W[-Q:]

    def rows(self, p, S, at, X, far):
        """One line of the lesson for every pixel: what lies round it, times each bump; times each shape and each term of place; and the terms by themselves."""
        n, M = len(at), S.shape[1]
        F, P = self.features(dict(p, P=None), at, X, far), place(p['u'][at], p['v'][at])
        B = F[:, :EVEN].reshape(n, NF, 3, NF).transpose(0, 2, 1, 3).reshape(n * 3, NF * NF) @ S
        return np.concatenate([F, far * P, (P[:, :, None] * B.reshape(n, 1, 3 * M)).reshape(n, Q * 3 * M)], 1)

    @staticmethod
    def spread(W, S):
        """What the lesson found -> the weights: (the same everywhere, then times each term of place; the rest; channels)."""
        C, M, a = W.shape[1], S.shape[1], EVEN + 1 + Q
        q = np.einsum('qcmo,sm->qsco', W[a:].reshape(Q, 3, M, C), S).reshape(Q, NF, NF, 3, C).transpose(0, 1, 3, 2, 4)
        return np.concatenate([W[:EVEN], q.reshape(-1, C), W[EVEN:a]]).astype(np.float32)

    def places(self, X, chunk=10000):
        """Where on the picture the pixels lie is known to about a fiftieth of a cell, and what it is off by differs from place to place.  What is left over once the guesses
        are taken away goes with how the picture would change if it were moved: that gives the shift, on a grid of KNOTS x KNOTS, for all colours together.  The guesses
        have taken in part of it already, so the way is gone FASTER; and a shift is held to be about LIKELY_SHIFT cells big."""
        V, m, n = self.src.V, KNOTS * KNOTS, KNOTS
        r = np.arange(-(V // 2), V // 2 + 1)
        around, reach = (r[:, None] * self.src.across + r).ravel(), 10       # steps of the tables, of which 1000 are a cell
        G, T = np.zeros((2 * m, 2 * m)), np.zeros(2 * m)
        for p in self.parts:
            at = np.sort(self.rng.permutation(len(p['home']))[:max(1, SEEN // len(self.parts))])
            for s in range(0, len(at), chunk):
                q = at[s:s + chunk]
                x = X[p['seat'][q][:, None] + around].reshape(len(q), -1)
                here = {k: p[k][q] for k in ('home', 'u', 'v', 'ku', 'kv', 'seat')}
                here['P'], all_ = True, np.arange(len(q))
                puts = lambda k: np.stack([np.einsum('na,na->n', h, x) for h in self.weights(k, all_, p['W'])[0]], 1)
                now = puts(here)
                left = p['Y'][q] - now - self.even(here, p['W'])
                D = [(puts(dict(here, **{k: np.minimum(here[k] + reach, pixels.STEPS).astype(np.int16)})) - now) * (pixels.STEPS / 5 / reach) for k in ('ku', 'kv')]
                w = 1 / p['var'][q]
                g = np.clip(np.stack([here['u'], here['v']], 1) / SIDE * (n - 1), 0, n - 1 - 1e-4)
                k = g.astype(int)
                f = g - k
                near = np.stack([(k[:, 1] + a) * n + k[:, 0] + b for a in (0, 1) for b in (0, 1)], 1)
                much = np.stack([(f[:, 1] if a else 1 - f[:, 1]) * (f[:, 0] if b else 1 - f[:, 0]) for a in (0, 1) for b in (0, 1)], 1)
                for a in (0, 1):
                    T += np.bincount((near + a * m).ravel(), (much * (D[a] * left * w).sum(1)[:, None]).ravel(), 2 * m)
                    for b in (0, 1):
                        h = (D[a] * D[b] * w).sum(1)[:, None, None] * much[:, :, None] * much[:, None]
                        G += np.bincount(((near[:, :, None] + a * m) * 2 * m + near[:, None] + b * m).ravel(), h.ravel(), 4 * m * m).reshape(2 * m, 2 * m)
        was = np.zeros((2, n, n)) if self.moved is None else self.moved
        G, T = G / 5, T / 5                                             # pixels side by side are off together: five count as one
        hold = 1 / LIKELY_SHIFT ** 2
        d = np.linalg.solve(G + hold * np.eye(2 * m), T).reshape(2, n, n)
        new = was + FASTER * d                                          # smooth shifts over the whole picture are in the weights already
        self.move_to(np.clip(new - (new.reshape(2, -1) @ SMOOTH).reshape(new.shape), -.1, .1))

    def through(self, src):
        if self.src is not src:
            self.moved = None                                           # the tables are made anew
        super().through(src)

    def move_to(self, new):
        """new: a map of shifts in cells, down and across the grid, (across, down): from where the pixels were at first."""
        was, zero = self.moved, np.zeros((2, KNOTS, KNOTS))
        self.moved, was, new = new, zero if was is None else was, zero if new is None else new
        for p in self.parts:
            spot = [np.clip(p[k], 0, SIDE) / SIDE * (KNOTS - 1) for k in 'vu']
            for a, k in enumerate(('ku', 'kv')):
                now, old = (np.round(ndi.map_coordinates(z[a], spot, order=1, mode='nearest') * pixels.STEPS / 5).astype(np.int16) for z in (new, was))
                p[k] = np.clip(p[k] + (now - old)[:, None], 0, pixels.STEPS).astype(np.int16)

    moved = None

    def even(self, p, W):
        """What does not come from the cells."""
        return W[-1 - Q] + place(p['u'], p['v']) @ W[-Q:]

    def learn(self, X, E, most=80000, lam=1e-6, eager=1.0, chunk=10000):
        if self.parts[0]['P'] is None:
            return super().learn(X, E, most, lam, eager)
        if 'places' not in OFF and all(p['W'] is not None and p['var'] is not None for p in self.parts):
            self.places(X)
        for p in self.parts:
            n, C = len(p['home']), p['many']
            pick = np.sort(self.rng.permutation(n)[:most * (MORE if len(self.parts) > 1 else 1)])
            if p['var'] is None:
                p['var'] = np.ones((n, C), np.float32)
            if p['W'] is None:                                          # what is the same everywhere first
                one = OLD.__new__(OLD)
                one.src, one.raw, one.rng, one.parts = self.src, self.raw, np.random.default_rng(3), [dict(p, P=None)]
                pixels_learn(one, X, E, 40000, lam)
                even = one.parts[0]['W'][:EVEN]
            else:
                even = p['W'][:EVEN]
            S, w = shapes(even).astype(np.float32), np.sqrt(1 / p['var'].mean(1))
            G = Fy = Ge = thirds = 0
            for s in range(0, len(pick), chunk):
                at = pick[s:s + chunk]
                F = self.rows(p, S, at, X, 1.0) * w[at, None]
                G, Fy = G + F.T @ F, Fy + F.T @ (p['Y'][at] * w[at, None])
                if s // chunk % 3 == 0:
                    F = self.rows(p, S, at, E, 0.0) * w[at, None]
                    Ge, thirds = Ge + F.T @ F, thirds + len(at)
            G = G.astype(np.float64) + Ge.astype(np.float64) * len(pick) / thirds
            G[np.diag_indices(len(G))] += lam * np.trace(G) / len(G)
            W = self.spread(np.linalg.solve(G, Fy.astype(np.float64)), S)
            p['W'] = W if p['W'] is None else p['W'] + eager * (W - p['W'])


def _base_learn():
    for k in OLD.__mro__:
        if 'learn' in k.__dict__:
            return k.__dict__['learn']


pixels_learn = _base_learn()


FLAT, strength, N = judge.FLAT, judge.strength, SIDE * SIDE
_far = np.abs(np.arange(-2, 3))
_far = np.sort(np.stack(np.broadcast_arrays(_far[:, None], _far[None]), -1), -1) @ [1, 10]
RINGS = [(_far == f).astype(np.float32)[:, :, None] for f in np.unique(_far)]                                          # the cell itself, and the 24 round it by how far off they are
SPOTS = np.c_[np.ones(N), place(pixels.J + .5, pixels.I + .5)].astype(np.float32)
INNER = (np.minimum(pixels.I, pixels.J) >= 4) & (np.maximum(pixels.I, pixels.J) < SIDE - 4)


class Joint(pixels.Joint):
    """levels: a level shines a little brighter or darker than the reader took it to (the screen has a curve of its own, and the phone's is known only roughly).  The known
    cells say how much: the mean of what the answers of all known cells of one level are off by.  From then on every sum is done with the levels as they are seen."""
    own_levels = False
    RINGS, PLACES, HOLD, LIKELY = 6, 14, 1 / .008 ** 2, (.01, .01, .005, .003)

    def levels(self):
        if self.src.grid is not None or self.fixed.mean() > .5 or 'levels' in OFF:
            return
        k = np.flatnonzero(self.known & ~self.fixed)
        if not self.own_levels:
            self.lay, self.own_levels = copy.copy(self.lay), True
            self.lay.level = [l.copy() for l in self.lay.level]
        for c in range(3):
            lev, sym, w = self.lay.level[c], self.sym[k, c], 1 / self.s[k, c]
            A = np.stack([lev[sym], np.ones(len(k))], 1)
            slope, at0 = np.linalg.solve((A * w[:, None]).T @ A, (A * w[:, None]).T @ self.c[k, c])
            off = self.c[k, c] - at0 - slope * lev[sym]
            off = np.clip(off, *(np.array([-4, 4]) * np.sqrt(np.average(off ** 2, weights=w))))
            n = np.bincount(sym, w, len(lev))
            d = np.bincount(sym, w * off, len(lev)) / n
            noise = np.average(off ** 2, weights=w) * w.mean()                 # how much more than expected the answers are off, squared
            d *= .03 ** 2 / (.03 ** 2 + noise / n)
            self.lay.level[c] = lev + d / slope
            self.x[:, c] += self.p[c] @ (d / slope) * ~self.lay.frame.ravel()
            self.truth[k, c] = self.lay.level[c][sym]
        self.tell()

    def tune(self):
        self.levels()
        super().tune()

    def lean(self, chunk=20000):
        """What the guesses go wrong by, as the guesses round them show it -> (N, 3), to be added to them.

        The weights are learnt from guesses, and a guess that were the mean of all that is possible would teach them rightly.  The reader's are not quite that: what a guess
        is off by still goes with the guesses round it, a little, and every lesson hands that on to the next.  How much it does cannot be seen in one cell.  But the levels
        that were sent have nothing to do with each other: over many cells they do not go together at all, and each is spread as the levels are.  So however the guesses go
        together, that much their errors must make up for, less what the errors have among themselves.  Half of it goes each way; between two colours the more unsure one
        has the bigger share.  All cells take part, by place, and nothing that was sent is asked for."""
        fixed = self.lay.frame.ravel()
        x = (self.x - [l.mean() for l in self.lay.level]).astype(np.float32)
        e = self.errors().astype(np.float32)
        x[fixed | self.told], e[fixed | self.told] = 0, 0
        k = np.flatnonzero(self.held)
        d = self.truth[k] - self.x[k]
        for c in range(3):                                              # how big the errors are, by place, the held back known cells say
            e[:, c] *= np.exp(FLAT @ strength(np.minimum(d[:, c] ** 2 / np.maximum(self.v[k, c], 1e-5), 36), FLAT[k]) / 2)
        a = np.flatnonzero(INNER & ~self.told & ~fixed)
        own, said = d.T @ d / len(k), e[a].T @ e[a] / len(a)
        both = np.clip(own / np.where(said == 0, 1, said), 0, 1.5)      # and how those of two colours go together
        both[np.diag_indices(3)] = 1
        sd = np.sqrt((e[a] ** 2).mean(0))
        rings = lambda x: np.concatenate([ndi.correlate(x.reshape(SIDE, SIDE, 3), r, mode='constant') for r in RINGS], 2).reshape(N, -1)
        RX, RE, m = rings(x)[:, :3 * self.RINGS], rings(e)[:, :3 * self.RINGS], 3 * self.RINGS
        spots = SPOTS[:, :1 + self.PLACES]
        size = m * spots.shape[1]
        G, T, alone = np.zeros((size, size)), np.zeros((size, 3)), [l.var() for l in self.lay.level]
        lines = lambda at: (RX[at][:, :, None] * spots[at][:, None]).reshape(len(at), size)
        share = np.where(np.eye(3) > 0, .5, sd[:, None] / (sd[:, None] + sd[None]))
        for s in range(0, len(a), chunk):
            at = a[s:s + chunk]
            B = lines(at)
            G += B.T @ B
            for c in range(3):
                q = -(RX[at] * x[at, c:c + 1] + RE[at] * e[at, c:c + 1] * np.tile(both[c], self.RINGS))
                q[:, c] += alone[c]
                T[:, c] += ((q * np.tile(share[c], self.RINGS)).T @ spots[at]).ravel()
        G[np.diag_indices(size)] += np.tile(np.mean(alone) / np.r_[.03, np.array(self.LIKELY)[ORDER[:self.PLACES] - 1]] ** 2, m)          # small unless the cells say so
        g = np.linalg.solve(G, T).astype(np.float32)
        out = np.concatenate([lines(np.arange(s, min(N, s + chunk))) @ g for s in range(0, N, chunk)])
        if self.HOLD:                                                   # which way it goes between two colours of one cell: the held back cells, nine numbers
            for c in range(3):
                w, t, A = 1 / np.maximum(self.v[k, c], 1e-4), d[:, c] - out[k, c], np.c_[x[k], np.ones(len(k))]
                w = w * np.minimum(1, 9 / np.maximum(t ** 2 * w, 1e-9))
                g = np.linalg.solve((A * w[:, None]).T @ A + np.diag([self.HOLD] * 3 + [.1 * w.sum()]), (A * w[:, None]).T @ t)
                out[:, c] += (x @ g[:3]).astype(np.float32)
        out[fixed | self.known] = 0
        return out


def _mended(old, screen):
    def show(self, jt):
        X, E = old(self, jt)
        if jt.fixed.mean() > .5 or 'lean' in OFF:                       # the patch in the middle has too few cells for it
            return X, E
        h = jt.lean()
        if not screen:
            return X + jt.wide(h, 0), E
        e = np.zeros((glass.C, glass.C, 3), np.float32)                 # what the real pixels of the screen show of it
        e[glass.PAD:-glass.PAD, glass.PAD:-glass.PAD] = h.reshape(SIDE, SIDE, 3)
        X = X.reshape(self.slope.shape[0], self.slope.shape[1], 3).copy()
        for i in range(self.L):
            for j in range(self.L):
                X += self.slope[:, :, i * self.L + j] * e[np.minimum(self.fd + i, glass.C - 1)[:, None], np.minimum(self.fa + j, glass.C - 1)[None]]
        return X.reshape(-1, 3), E
    return show


def keep(jt):
    """All that a look changes.  The sums of all pixels are made anew by every look, so here it is enough to hold on to them."""
    whole = {k: v if k in ('lay', 'shots', 'src', 'G', 'Z', 'm', 'P') else copy.deepcopy(v) for k, v in jt.__dict__.items()}
    whole['lay'] = copy.copy(jt.lay)
    whole['lay'].level = [l.copy() for l in jt.lay.level]
    return whole, [(s.band, s.moved, [dict(p, var=p['var'].copy()) for p in s.parts]) for s in jt.shots]


def put_back(jt, kept):
    jt.__dict__.clear()
    jt.__dict__.update(kept[0])
    for s, (band, moved, parts) in zip(jt.shots, kept[1]):
        s.move_to(moved)
        s.band = band
        for p, q in zip(s.parts, parts):
            p.update({k: v for k, v in q.items() if k not in ('ku', 'kv')})


def colours_apart(on, jt):
    """The step 'mix' of ../trust/judge.py on or off, from the next look on."""
    judge.OFF[:] = [o for o in judge.OFF if o != 'mix'] + ([] if on else ['mix'])
    for p in (p for s in jt.shots for p in s.parts):
        p.pop('mix', None)


def vote(jt, bt, cells, now, full, say):
    """Taking the three colours of a pixel apart costs a lot where colour is as soft as in real photos, and is worth something where the noise is mostly the pixels' own.  So it
    is tried once, after the first looks and with the same weights, and the known cells say whether it stays."""
    if 'mix' not in judge.OFF or now > jt.lay.rate + .04 or any(judge.far(s) or s.raw for s in jt.shots):
        return cells
    before, dice = keep(jt), [copy.deepcopy(s.rng) for s in jt.shots]
    colours_apart(True, jt)
    new, then = full(jt, LOOKS_DONE, learn=False)
    say(f'the colours of a pixel taken apart: the known cells carry {then:.4f}, before {now:.4f}: {"kept" if then > now + BETTER else "not kept"}')
    if then > now + BETTER:
        return new
    colours_apart(False, jt)
    put_back(jt, before)
    for s, d in zip(jt.shots, dice):                                    # so that all goes on as if it had not been tried
        s.rng = d
    return cells


LOOKS_DONE, BETTER = 9, .002


def _keep_the_best():
    """The first looks end when one brings hardly anything, and that last one is often a little worse than the one before.  The known cells say so: then that one is taken back."""
    text = inspect.getsource(rounds.begin)
    for a, b in (("        cells, now = full(jt, look, eager=1.0 if look < 2 else 1.5)\n", "        before = keep(jt), cells\n" + "        cells, now = full(jt, look, eager=1.0 if look < 2 else 1.5)\n"
                  "        if now < was:\n            put_back(jt, before[0])\n            cells, now = before[1], was\n            say('that look is taken back')\n            break\n"),
                 ("    return jt, bt, cells\n", "    cells = vote(jt, bt, cells, now, full, say)\n    return jt, bt, cells\n")):
        assert text.count(a) == 1
        text = text.replace(a, b)
    rounds.keep, rounds.put_back, rounds.vote = keep, put_back, vote
    exec(compile(text, 'rounds.begin, the best look kept', 'exec'), rounds.__dict__)
    begin = rounds.begin

    def afresh(*a, **k):
        if 'mix' not in ON and 'mix' not in judge.OFF:                   # the vote about another photo has put it back
            judge.OFF.append('mix')
        return begin(*a, **k)
    rounds.begin = afresh


if 'best' not in OFF:
    _keep_the_best()
pixels.Cells.show, pixels.Screen.show = _mended(pixels.Cells.show, False), _mended(pixels.Screen.show, True)
pixels.Shot, pixels.Joint = Shot, Joint
