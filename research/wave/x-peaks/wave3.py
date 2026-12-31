"""The third wave code: everything this folder tries, each with its own switch.  SIMULATION ONLY.

Against ../wave.py (E24):

  the plan    steps are given to each wave, each colour, and each of a wave's two halves (cosine and sine) by itself,
              with its own height; how many waves are known to the reader is a setting
  making      cells that stick out past black or white are cut off (peak 'clip'), or the waves the code does not use
              are spent on taking the peaks off first (peak 'free')
  reading     front 'box'   the photo averaged over each cell, one value a cell (E24)
              front 'wide'  the photo sampled 4 times a cell.  A fine wave shows up in the photo more than once: a
                            ripple of 0.45 a cell drawn with square pixels also makes one of 0.55 the other way (its
                            "copy").  One value a cell folds the copies onto each other, noise and all, and for red
                            and blue, whose stripes sit off-centre, the two partly cancel.  Here each is read by
                            itself and they are added up in step.
              noise         a sum of two known shapes: the sensor's (even over the photo, shaped by the filling-in the
                            reader does itself) and the screen's (rides on the waves).  Six numbers, fitted.
              going round   the reader makes a soft guess at the steps, rebuilds what cutting off did to the waves and
                            takes it away, learns the camera again from every wave, takes each colour's spill out of
                            the others, and guesses again - first without the error-correcting code, then between
                            passes of it (its messages are kept).

Waves are kept as flat lists over half the plane: `iy, ix` of nw waves; X is (nw, 3) complex.
"""
import hashlib, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')          # the machine is shared; many threads on small sums only get in the way
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import nnls
from scipy.special import erf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'sim'))
import ldpc, sim

MAXB = 7
OS = 4                    # samples a cell of the 'wide' front


class Waves:
    """The half plane of waves of an N x N grid, and the way back to a picture."""
    _kept = {}

    def __new__(cls, N):
        if N not in cls._kept:
            cls._kept[N] = super().__new__(cls)
            cls._kept[N].setup(N)
        return cls._kept[N]

    def setup(self, N):
        self.N = N
        k = np.rint(np.fft.fftfreq(N) * N).astype(int)
        ky, kx = np.meshgrid(k, k, indexing='ij')
        half = (ky > 0) | ((ky == 0) & (kx > 0))
        self.ky, self.kx = ky[half], kx[half]
        self.fy, self.fx = self.ky / N, self.kx / N
        self.fr = np.hypot(self.fy, self.fx)
        self.nw = len(self.ky)
        self.iy, self.ix = self.ky % N, self.kx % N

    def cells(self, X):
        """(nw, c) waves -> (N, N, c) real picture."""
        N = self.N
        F = np.zeros((N, N, X.shape[1]), complex)
        F[self.iy, self.ix] = X
        F[-self.iy % N, -self.ix % N] = X.conj()
        return np.fft.ifft2(F, axes=(0, 1)).real

    def waves(self, s):
        return np.fft.fft2(s, axes=(0, 1))[self.iy, self.ix]


def levels(b):
    """2^b steps in Gray order, power 1/2 (so that a whole wave has power 1)."""
    L = 1 << b
    g = np.arange(L) ^ (np.arange(L) >> 1)
    lev = np.empty(L)
    lev[g] = 2 * np.arange(L) - (L - 1)
    return lev / np.sqrt(2 * (L * L - 1) / 3)


class Plan:
    """bits (nw, 3, 2): bits on each half of each wave.  amp (nw, 3, 2): its height (1 = the usual)."""

    def __init__(self, N, bits, amp=None, pilot_every=13, seed=11):
        w = self.w = Waves(N)
        self.N, self.pilot_every = N, pilot_every
        bits = np.array(bits, int)
        if bits.ndim == 2:
            bits = np.repeat(bits[:, :, None], 2, 2)
        shown = bits.max((1, 2)) > 0
        self.pilot = ((3 * w.iy + w.ix) % pilot_every == 0) & shown
        self.bits = np.where(self.pilot[:, None, None], 0, bits)
        amp = np.ones(bits.shape) if amp is None else np.array(amp, float)
        self.amp = np.where(self.bits > 0, amp, 0.0)
        rng = np.random.default_rng(seed)
        self.pilot_sym = (rng.choice([-1, 1], (w.nw, 3)) + 1j * rng.choice([-1, 1], (w.nw, 3))) / np.sqrt(2)
        self.used = (self.bits.max(2) > 0) | self.pilot[:, None]                      # (nw, 3)
        pw = np.where(self.pilot[:, None], 1.0, (self.amp ** 2).sum(2) / 2)           # power of each wave
        self.power = pw
        self.k = np.sqrt(2 * pw.sum(0)) / N ** 2                                      # spread of the picture, by plan
        self.nbits = int(self.bits.sum())
        self.sel = {b: np.flatnonzero((self.bits == b).ravel()) for b in range(1, MAXB + 1) if (self.bits == b).any()}

    def place(self, coded):
        """Coded bits -> the waves (nw, 3)."""
        x = np.zeros(self.bits.size)
        at = 0
        for b, sel in self.sel.items():
            chunk = coded[at:at + b * len(sel)].reshape(len(sel), b)
            at += chunk.size
            x[sel] = levels(b)[(chunk * (1 << np.arange(b - 1, -1, -1))).sum(-1)]
        x = x.reshape(self.bits.shape) * self.amp
        X = x[:, :, 0] + 1j * x[:, :, 1]
        X[self.pilot] = self.pilot_sym[self.pilot]
        return X

    def demap(self, Z, nz, prior=None):
        """Guess Z of the waves with noise nz (nw, 3) (whole wave; half on each half) -> how sure each bit is
        (> 0: more likely 0), the expected waves, and how uncertain they are (nw, 3).  prior: what the
        error-correcting code says about each bit (its own opinion only), used for the expected waves."""
        z = np.stack([Z.real, Z.imag], -1).ravel()
        s2 = np.repeat(nz.ravel(), 2) / 2
        a = self.amp.ravel()
        out = np.empty(self.nbits, np.float32)
        mean, var = np.zeros(z.shape), np.zeros(z.shape)
        at = 0
        for b, sel in self.sel.items():
            lev = levels(b)
            lab = np.arange(1 << b)
            for c0 in range(0, len(sel), 40000):
                s_ = sel[c0:c0 + 40000]
                d = -(z[s_, None] - a[s_, None] * lev) ** 2 / (2 * s2[s_, None])
                pr = None if prior is None else prior[at:at + b * len(s_)].reshape(len(s_), b)
                m = d.max(1, keepdims=True)
                p = np.exp(np.clip(d - m, -700, 0))
                ll = np.empty((len(s_), b), np.float32)
                for i in range(b):
                    one = (lab >> (b - 1 - i)) & 1 == 1
                    ll[:, i] = np.log(p[:, ~one].sum(1) + 1e-300) - np.log(p[:, one].sum(1) + 1e-300)
                out[at:at + ll.size] = ll.ravel()
                at += ll.size
                if pr is not None:
                    sg = 1 - 2.0 * ((lab[None, :] >> np.arange(b - 1, -1, -1)[:, None]) & 1)         # (b, L)
                    d = d + 0.5 * pr @ sg
                    p = np.exp(np.clip(d - d.max(1, keepdims=True), -700, 0))
                p /= p.sum(1, keepdims=True)
                mu = p @ lev
                mean[s_] = mu * a[s_]
                var[s_] = (p @ lev ** 2 - mu ** 2) * a[s_] ** 2
        mean = mean.reshape(self.bits.shape)
        xb = mean[:, :, 0] + 1j * mean[:, :, 1]
        xb[self.pilot] = self.pilot_sym[self.pilot]
        return out, xb, np.clip(var, 0, None).reshape(self.bits.shape).sum(2)


# ------------------------------------------------------------------------------------------------ making

def cut(s, clip, sd=None):
    """Cut at +-clip.  With sd (one per colour): the expected result when s is only known to within sd."""
    if sd is None:
        return np.clip(s, -clip, clip)
    out = np.empty_like(s)
    for c in range(s.shape[2]):
        q = max(float(sd[c]), 1e-6)
        a, b = (clip - s[:, :, c]) / q, (clip + s[:, :, c]) / q
        F = lambda t: 0.5 * (1 + erf(t / np.sqrt(2)))
        f = lambda t: np.exp(-t * t / 2) / np.sqrt(2 * np.pi)
        inside = F(a) + F(b) - 1
        out[:, :, c] = s[:, :, c] * inside + clip * (1 - F(a)) - clip * (1 - F(b)) + q * (f(b) - f(a))
    return out


def shape(plan, X, clip, peak='clip', rounds=60, sd=None):
    """The picture in spreads about mid grey, within +-clip.  See wave2.shape; the spread is the plan's, not the
    picture's own, so the reader knows it."""
    s = plan.w.cells(X) / plan.k
    if peak == 'none':
        return s
    w = cut(s, clip, sd)
    if peak == 'free':
        v, Xt = s.copy(), X / plan.k
        for _ in range(rounds):
            E = np.where(plan.used, plan.w.waves(w) - Xt, 0)
            v -= plan.w.cells(E)
            w = np.clip(v, -clip, clip)
    return w


def to_light(w, lo, hi, clip, G):
    mid, sigma = (hi + lo) / 2, (hi - lo) / (2 * clip)
    return np.pad(mid + sigma * w, ((G, G), (G, G), (0, 0)), mode='wrap')


# ------------------------------------------------------------------------------------------------ front

def front(rgb, geo, N, G, m, how='wide'):
    """The photo -> what was seen of every wave: Y (nw, r, 3) for r copies, and where each copy sits in ripples a
    cell: at (nw, r, 2).  'box' has one copy."""
    w = Waves(N)
    if how == 'box':
        box = max(1, int(round(m)))
        sm = np.stack([ndi.uniform_filter(rgb[:, :, c], box, mode='nearest') for c in range(3)], -1)
        ci, cj = np.mgrid[0:N, 0:N]
        r, c = sim.to_camera(geo, cj + G + 0.5, ci + G + 0.5)
        y = np.stack([ndi.map_coordinates(sm[:, :, p], np.stack([r, c]), order=1, mode='nearest') for p in range(3)], -1)
        return w.waves(y - y.mean((0, 1)))[:, None, :], np.stack([w.fy, w.fx], -1)[:, None, :]
    n = N * OS
    ci, cj = np.mgrid[0:n, 0:n]
    r, c = sim.to_camera(geo, (cj + 0.5) / OS + G, (ci + 0.5) / OS + G)
    F = np.empty((n, n, 3), np.complex64)
    for p in range(3):
        y = ndi.map_coordinates(rgb[:, :, p], np.stack([r, c]), order=3, mode='nearest')
        F[:, :, p] = np.fft.fft2(y - y.mean()) / OS ** 2
    Y, at = [], []
    sy, sx = np.where(w.ky > 0, -1, 1) * N, np.where(w.kx > 0, -1, 1) * N
    copies = ((0, 0),) if how == 'wide1' else ((0, 0), (0, 1), (1, 0), (1, 1))
    for a, b in copies:
        ky, kx = w.ky + a * sy, w.kx + b * sx
        ph = np.exp(2j * np.pi * (ky + kx) * (0.5 - 0.5 / OS) / N)                     # as if sampled at cell centres
        # a copy one ripple a cell away: turn it back by the half cell too
        Y.append(F[ky % n, kx % n] * ph[:, None])
        at.append(np.stack([ky / N, kx / N], -1))
    return np.stack(Y, 1).astype(complex), np.stack(at, 1)


def fill_shape(at, m, th=np.deg2rad(1.7)):
    """How the reader's own filling-in of missing colours (sim.demosaic) weighs even sensor noise: (nw, r, 3)."""
    v = 2 * np.pi * (np.cos(th) * at[..., 0] + np.sin(th) * at[..., 1]) / m
    u = 2 * np.pi * (np.cos(th) * at[..., 1] - np.sin(th) * at[..., 0]) / m
    rb = ((1 + np.cos(u)) * (1 + np.cos(v))) ** 2 / 4
    g = (1 + (np.cos(u) + np.cos(v)) / 2) ** 2 / 2
    return np.stack([rb, g, rb], -1) * np.array([1.0, 1.0, 1.0])


class Reader:
    """Knows the plan, the cut, and how far to look (reach, step of the pattern in cells)."""

    def __init__(self, plan, Y, at, m, how='wide', reach=2.0, step=0.5, maxfit=20000, seed=3):
        self.plan, self.Y, self.at = plan, Y, at
        self.how = how
        d = np.arange(-reach, reach + step / 2, step)
        self.dy, self.dx = [q.ravel() for q in np.meshgrid(d, d, indexing='ij')]
        self.nd = len(self.dy)
        self.nr = Y.shape[1]
        self.sh = fill_shape(at, m) if how != 'box' else None
        self.fit_order = np.random.default_rng(seed).permutation(plan.w.nw)
        self.maxfit = maxfit
        self.Yc = Y
        self.noise = None
        key = (at.shape, how, reach, step)
        if Reader._key != key:                                  # the same for every photo, so kept
            Reader._key, Reader._E = key, None
            a = at.reshape(-1, 2).astype(np.float32)
            Ey, Ex = [np.exp(-2j * np.pi * a[:, i:i + 1] * d.astype(np.float32)).astype(np.complex64) for i in (0, 1)]
            Reader._E = (Ey[:, :, None] * Ex[:, None, :]).reshape(plan.w.nw, self.nr, self.nd)

    _key = _E = None

    def E(self, idx):
        return Reader._E[idx].reshape(-1, self.nd)              # (n r, nd)

    def learn(self, X, var, which):
        """Fit the camera and the noise from waves `which` where the shown waves are X, uncertain by var."""
        p, nd, nr = self.plan, self.nd, self.nr
        idx = self.fit_order[which[self.fit_order]][:self.maxfit]
        self.H = np.zeros((p.w.nw, nr, 3, 3), complex)
        wt = np.ones((len(idx), nr, 3)) if self.noise is None else 1 / self.noise[idx]
        AtA = np.zeros((3, 3 * nd, 3 * nd))
        Atb = np.zeros((3, 3 * nd))
        for c0 in range(0, len(idx), 4000):
            s_ = idx[c0:c0 + 4000]
            E = self.E(s_)
            Xr = np.repeat(X[s_], nr, 0).astype(np.complex64)
            A = np.concatenate([E * Xr[:, j:j + 1] for j in range(3)], 1)
            y = self.Yc[s_].reshape(-1, 3)
            w = wt[c0:c0 + 4000].reshape(-1, 3)
            same = np.ptp(w) == 0
            for i in range(3):
                if same and i:
                    AtA[i] += last
                else:
                    Aw = A * np.sqrt(w[:, i:i + 1]).astype(np.float32)
                    R = np.concatenate([Aw.real, Aw.imag])
                    last = (R.T @ R).astype(float)
                    AtA[i] += last
                Atb[i] += (A.conj().T @ (w[:, i] * y[:, i])).real
        h = np.stack([np.linalg.solve(AtA[i] + 1e-7 * np.trace(AtA[i]) / (3 * nd) * np.eye(3 * nd), Atb[i]) for i in range(3)], 1).astype(np.float32)
        us = np.flatnonzero(p.used.any(1))
        for c0 in range(0, len(us), 8000):
            s_ = us[c0:c0 + 8000]
            E = self.E(s_)
            for j in range(3):
                self.H[s_, :, :, j] = (E @ h[j * nd:(j + 1) * nd]).reshape(len(s_), nr, 3)
        r2 = np.abs(self.Yc[idx] - np.einsum('nrij,nj->nri', self.H[idx], X[idx])) ** 2
        H2 = np.abs(self.H) ** 2
        r2 = r2 * (1 + 3 * nd / max(1, 2 * nr * len(idx) - 3 * nd))
        if self.how == 'box':                  # ring by ring, as E24
            bins = np.minimum((p.w.fr * 32).astype(int), 32)
            self.noise = np.empty((p.w.nw, 1, 3))
            for i in range(3):
                q = np.clip(r2[:, 0, i] - (H2[idx, 0, i] * var[idx]).sum(1), 0.02 * r2[:, 0, i], None)
                cnt = np.bincount(bins[idx], None, 33)
                good = np.flatnonzero(cnt > 0)
                self.noise[:, 0, i] = np.interp(np.arange(33), good, (np.bincount(bins[idx], q, 33)[good] / cnt[good]))[bins]
            self.q = np.zeros(3)
            self.a = None
        else:
            sh = self.sh[idx]
            rows = np.zeros((len(idx), nr, 3, 6))
            for i in range(3):
                rows[:, :, i, i] = sh[:, :, i]
                rows[:, :, i, 3:] = H2[idx, :, i]
            off = np.einsum('nrij,nj->nri', H2[idx], var[idx])
            pred = r2.mean((0, 1), keepdims=True) * np.ones(r2.shape) if self.noise is None else self.noise[idx] + H2[idx] @ self.q + off
            for _ in range(4):
                W = 1 / pred
                AA = (rows * W[..., None]).reshape(-1, 6)
                sc = np.sqrt((AA ** 2).sum(0)) + 1e-30
                M = AA / sc
                Lc = np.linalg.cholesky(M.T @ M + 1e-9 * np.eye(6))
                par = nnls(Lc.T, np.linalg.solve(Lc, M.T @ ((r2 - off) * W).ravel()))[0] / sc
                pred = rows @ par + off + 1e-9 * r2.mean()
            self.a, self.q = par[:3], par[3:]
            self.noise = self.sh * self.a + 1e-9 * r2.mean()
        # what each wave says about the three colours, whichever copies it came from
        Hn = np.where(p.used[:, None, None, :], self.H, 0)
        W = 1 / self.noise
        self.Gm = np.einsum('nrij,nri,nrik->njk', Hn.conj(), W, Hn)
        self.W, self.Hn = W, Hn

    def guess(self, xb=None, v=None):
        """The best straight guess at every wave and its noise.  xb, v: what is known of the waves already; each
        colour is then read with the other two taken out."""
        b = np.einsum('nrij,nri,nri->nj', self.Hn.conj(), self.W, self.Yc)
        tr = np.trace(self.Gm, axis1=1, axis2=2).real[:, None, None]
        L = np.linalg.cholesky(self.Gm + (1e-6 * tr + 1e-12) * np.eye(3))
        A = L.conj().transpose(0, 2, 1)
        y = np.linalg.solve(L, b[..., None])[..., 0]
        pw = self.plan.power * self.plan.used
        if xb is None:
            xb, v = np.zeros(b.shape, complex), pw
        Z, nz = np.zeros(b.shape, complex), np.ones(b.shape)
        res = y - np.einsum('nij,nj->ni', A, xb)
        for j in range(3):
            vj = v + self.q
            vj = np.where(self.plan.used, vj, 0)
            vj[:, j] = self.q[j]
            C = np.eye(3) + np.einsum('nik,nk,njk->nij', A, vj, A.conj())
            aj = A[:, :, j]
            Ci = np.linalg.solve(C, aj[..., None])[..., 0]
            g = np.clip(np.einsum('ni,ni->n', aj.conj(), Ci).real, 1e-9, None)
            Z[:, j] = np.einsum('ni,ni->n', Ci.conj(), res + aj * xb[:, j:j + 1]) / g
            nz[:, j] = 1 / g
        return Z, nz

    def rebuild(self, xb, v, clip, peak, rounds=60):
        """What cutting the peaks off did to each wave, from the guess xb; taken off what was seen."""
        p = self.plan
        sd = np.sqrt(2 * v.sum(0)) / p.N ** 2 / p.k
        w = shape(p, xb, clip, peak, rounds, sd if peak == 'clip' else None)
        D = np.where(p.used, p.w.waves(w) * p.k - xb, 0)
        self.Yc = self.Y - np.einsum('nrij,nj->nri', self.H, D)
        return D


# ------------------------------------------------------------------------------------------------ the code

class Passes:
    """ldpc.Code's decoder with its messages kept between calls, by the exact rule (kind 'sum') or as in ldpc.py."""

    def __init__(self, code, kind='sum'):
        self.c, self.kind = code, kind
        self.c2v = np.zeros(len(code.chk), np.float32)

    def run(self, llr, iters):
        c, c2v = self.c, self.c2v
        llr = np.asarray(llr, np.float32)
        ok = False
        for it in range(1, iters + 1):
            total = llr + np.bincount(c.var, weights=c2v, minlength=c.n).astype(np.float32)
            v2c = total[c.var] - c2v
            neg = v2c < 0
            sign = 1 - 2 * ((np.add.reduceat(neg.astype(np.int32), c.starts) & 1)[c.chk] ^ neg).astype(np.float32)
            a = np.abs(v2c)
            if self.kind == 'sum':
                t = -np.log(np.tanh(np.clip(a, 1e-4, 24) / 2))
                S = np.add.reduceat(t, c.starts)[c.chk] - t
                mag = -np.log(np.tanh(np.clip(S, 1e-7, 12) / 2))
            else:
                m1 = np.minimum.reduceat(a, c.starts)
                m1e = m1[c.chk]
                ismin = a == m1e
                cnt = np.add.reduceat(ismin.astype(np.int32), c.starts)
                m2 = np.minimum.reduceat(np.where(ismin, np.float32(np.inf), a), c.starts)
                mag = 0.8 * np.where(ismin, np.where(cnt > 1, m1, m2)[c.chk], m1e)
            c2v = (sign * mag).astype(np.float32)
            post = llr + np.bincount(c.var, weights=c2v, minlength=c.n).astype(np.float32)
            hard = post < 0
            if not (np.add.reduceat(hard[c.var].astype(np.int32), c.starts) & 1).any():
                ok = True
                break
        self.c2v = c2v
        return hard[:c.k].astype(np.uint8), ok, it, post


def carried(llr, coded):
    """How much of a bit each soft guess really carries (llr > 0 means 0)."""
    x = np.clip(llr * (1 - 2.0 * coded), -60, 60)
    return float(1 - np.mean(np.logaddexp(0, -x)) / np.log(2))


def body_of(data):
    return np.unpackbits(np.frombuffer(hashlib.sha256(data).digest() + data, np.uint8))


def scramble(plan, seed=12):
    return np.random.default_rng(seed).integers(0, 2, plan.nbits).astype(np.uint8)


def pre_read(plan, Y, at, m, how, reach, step, clip, peak, redo=('clip', 'learn', 'spill'), before=4, X=None, peak_rounds=60):
    """Everything the reader does before the error-correcting code: learn from the known waves, then go round
    `before` times with its own soft guesses.  X (the truth) is only used to report."""
    rd = Reader(plan, Y, at, m, how, reach, step)
    none = np.zeros((plan.w.nw, 3))
    rd.learn(plan.pilot_sym, none, plan.pilot)
    rd.learn(plan.pilot_sym, none, plan.pilot)             # again, now with the noise known roughly
    Z, nz = rd.guess()
    trace = [db(plan, Z, X)] if X is not None else []
    for r in range(before):
        llr, xb, v = plan.demap(Z, nz)
        go_round(rd, xb, v, clip, peak, redo, peak_rounds)
        Z, nz = rd.guess(xb, v) if 'spill' in redo else rd.guess()
        if X is not None:
            trace.append(db(plan, Z, X))
    return rd, Z, nz, trace


def go_round(rd, xb, v, clip, peak, redo, peak_rounds=60):
    p = rd.plan
    none = np.zeros((p.w.nw, 3))
    if 'clip' in redo:
        rd.rebuild(xb, v, clip, peak, peak_rounds)
    if 'learn' in redo:
        rd.learn(xb, v, p.used.any(1))
        if 'clip' in redo:
            rd.rebuild(xb, v, clip, peak, peak_rounds)
    elif 'clip' in redo:
        rd.learn(p.pilot_sym, none, p.pilot)


def db(plan, Z, X, sel=None):
    s = plan.bits.max(2) > 0 if sel is None else sel
    return float(-10 * np.log10(np.mean(np.abs(Z[s] - X[s]) ** 2)))


def finish(rd, Z, nz, code, sgn, clip, peak, redo, rounds=12, passes=12, last=80, limit=15.0, kind='sum', check=None, peak_rounds=60):
    """The error-correcting code, with the reader going round between its passes.  sgn: the scramble as +-1.
    check(bits) says whether the answer passes its SHA-256."""
    plan = rd.plan
    dec = Passes(code, kind)
    llr, xb, v = plan.demap(Z, nz)
    done = 0
    for r in range(rounds + 1):
        L = np.clip(llr * sgn, -limit, limit)
        bits, ok, it, post = dec.run(L, last if r == rounds else passes)
        done += it
        if ok or r == rounds or not redo:
            if not ok and not redo:
                bits, ok, it, post = dec.run(L, last)
                done += it
            break
        ext = (post - L) * sgn
        _, xb, v = plan.demap(Z, nz, prior=np.clip(ext, -limit, limit))
        go_round(rd, xb, v, clip, peak, redo, peak_rounds)
        Z, nz = rd.guess(xb, v) if 'spill' in redo else rd.guess()
        llr = plan.demap(Z, nz)[0]
    good = bool(ok and (check is None or check(bits)))
    return good, bits, dict(rounds=r, passes=done)
