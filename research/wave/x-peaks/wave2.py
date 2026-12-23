"""A copy of ../wave.py with the parts this experiment changes.  SIMULATION ONLY.

What is different from ../wave.py:
  the plan   bits are given wave by wave (N, N, 3), not ring by ring, and each wave can have its own height (amp);
             how many waves are known to the reader is a setting (pilot_every)
  making     picture(..., peak=...) can spend the waves the code does not use on taking the peaks off
  reading    the reader works from waves Y (see cam.front); it can learn the noise as a 3 x 3 table for the three
             camera colours together; after a first try it can use its own guess at the data to (a) rebuild what
             clipping did and take it off, (b) learn the camera again from every wave, (c) take each colour's
             spill out of the other two
"""
import hashlib, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import ldpc

MAXB = 7
RINGS = 32          # rings of fineness the noise is learnt in (as ../wave.py: 128 / 4)


def grid(N, pilot_every=13):
    f = np.fft.fftfreq(N)
    fy, fx = np.meshgrid(f, f, indexing='ij')
    iy, ix = np.meshgrid(np.arange(N), np.arange(N), indexing='ij')
    half = (fy > 0) | ((fy == 0) & (fx > 0))
    return fy, fx, np.hypot(fy, fx), half, ((3 * iy + ix) % pilot_every == 0)


def gray_levels(b):
    L = 1 << b
    g = np.arange(L) ^ (np.arange(L) >> 1)
    lev = np.empty(L)
    lev[g] = 2 * np.arange(L) - (L - 1)
    return lev / np.sqrt(2 * (L * L - 1) / 3)


def table_bits(N, table, BINS=128):
    """The ring-by-ring table of ../wave.py as bits wave by wave."""
    table = np.asarray(table, int)
    fr = grid(N)[2]
    return table[np.minimum((fr * BINS).astype(int), len(table) - 1)]


def mirror(X):
    return X + np.conj(np.roll(X[::-1, ::-1], (1, 1), (0, 1)))


class Plan:
    def __init__(self, N, bits, amp=None, pilot_every=13, seed=11):
        self.N = N
        fy, fx, fr, half, pil = grid(N, pilot_every)
        self.fr, self.half = fr, half
        b = np.array(bits, int)
        b[~half] = 0
        self.pilot = pil & (b.max(-1) > 0)
        self.bits = np.where(self.pilot[:, :, None], 0, b)
        self.used = (b > 0) | self.pilot[:, :, None]
        a = np.ones((N, N, 3)) if amp is None else np.array(amp, float)
        a[self.pilot] = 1.0
        self.amp = np.where(self.used, a, 0.0)
        rng = np.random.default_rng(seed)
        self.pilot_sym = (rng.choice([-1, 1], (N, N, 3)) + 1j * rng.choice([-1, 1], (N, N, 3))) / np.sqrt(2)
        self.scramble_seed = seed + 1
        self.nbits = int(2 * self.bits.sum())
        self.sel = {b_: np.flatnonzero((self.bits == b_).ravel()) for b_ in range(1, MAXB + 1) if (self.bits == b_).any()}

    def place(self, coded):
        """Coded bits -> steps of power 1 on every data wave, the known waves filled in (half plane)."""
        X = np.zeros((self.N, self.N, 3), complex)
        X[self.pilot] = self.pilot_sym[self.pilot]
        at = 0
        for b, sel in self.sel.items():
            chunk = coded[at:at + 2 * b * len(sel)].reshape(len(sel), 2, b)
            at += chunk.size
            idx = (chunk * (1 << np.arange(b - 1, -1, -1))).sum(-1)
            lev = gray_levels(b)
            X.reshape(-1)[sel] = lev[idx[:, 0]] + 1j * lev[idx[:, 1]]
        assert at == len(coded)
        return X

    def soft(self, Z, nv):
        out = np.empty(self.nbits, np.float32)
        at = 0
        for b, sel in self.sel.items():
            lev = gray_levels(b)
            lab = np.arange(1 << b)
            z = np.stack([Z.reshape(-1)[sel].real, Z.reshape(-1)[sel].imag], 1)
            d = -(z[:, :, None] - lev[None, None, :]) ** 2 / nv.reshape(-1)[sel][:, None, None]
            ll = np.empty((len(sel), 2, b), np.float32)
            for i in range(b):
                one = (lab >> (b - 1 - i)) & 1 == 1
                ll[:, :, i] = d[:, :, ~one].max(-1) - d[:, :, one].max(-1)
            out[at:at + ll.size] = ll.ravel()
            at += ll.size
        return out

    def guess(self, L):
        """From how sure each coded bit is (L > 0: more likely 0): the expected step on every wave and how
        uncertain it still is (0 = known, 1 = no idea).  Known waves come back exact."""
        xb = np.zeros((self.N, self.N, 3), complex)
        v = np.zeros((self.N, self.N, 3))
        xb[self.pilot] = self.pilot_sym[self.pilot]
        p1 = 1 / (1 + np.exp(np.clip(L, -30, 30)))
        at = 0
        for b, sel in self.sel.items():
            lev = gray_levels(b)
            lab = np.arange(1 << b)
            p = p1[at:at + 2 * b * len(sel)].reshape(len(sel), 2, b)
            at += p.size
            pl = np.ones((len(sel), 2, 1 << b))
            for i in range(b):
                one = ((lab >> (b - 1 - i)) & 1 == 1)[None, None, :]
                pl = pl * np.where(one, p[:, :, i:i + 1], 1 - p[:, :, i:i + 1])
            mean = (pl * lev).sum(-1)
            var = (pl * lev ** 2).sum(-1) - mean ** 2
            xb.reshape(-1)[sel] = mean[:, 0] + 1j * mean[:, 1]
            v.reshape(-1)[sel] = var.sum(1)
        return xb, np.clip(v, 0, 1)

    def colour_of_bits(self):
        return np.concatenate([np.repeat(sel % 3, 2 * b) for b, sel in self.sel.items()])


# ---------------------------------------------------------------------------------------------- making

def in_band_error(plan, w, Xt):
    """How far the in-band waves of picture w (in spreads) are from the wanted ones, in dB under the signal."""
    E = (np.fft.fft2(w, axes=(0, 1)) - Xt)[plan.used]
    return float(10 * np.log10(np.mean(np.abs(Xt[plan.used]) ** 2) / max(np.mean(np.abs(E) ** 2), 1e-30)))


def shape(plan, coded, clip=2.5, peak='clip', rounds=40, relax=1.0):
    """The picture in spreads about mid grey, held between -clip and +clip: (N, N, 3).  Also the wanted waves and
    the number k that the reader needs to rebuild the picture from the steps.
      peak 'clip'  cut off whatever sticks out (as ../wave.py)
      peak 'free'  the waves the code does not use are set so that, after cutting, the used waves come out as
                   wanted: cut, put the used waves back, cut again ... (`rounds` times; the last step is a cut)
      peak 'none'  nothing is cut: not a picture a screen can show, for measuring only"""
    X = mirror(plan.place(coded) * plan.amp)
    s = np.fft.ifft2(X, axes=(0, 1)).real
    k = s.std((0, 1))
    s, Xt = s / k, X / k
    used2 = plan.used | np.roll(plan.used[::-1, ::-1], (1, 1), (0, 1))
    if peak == 'none':
        return s, Xt, k, dict(err_db=np.inf, cut=0.0)
    w = np.clip(s, -clip, clip)
    cut = float(np.mean(np.abs(s) > clip))
    if peak == 'free':
        v = s
        for _ in range(rounds):
            E = np.where(used2, np.fft.fft2(w, axes=(0, 1)) - Xt, 0)
            v = v - relax * np.fft.ifft2(E, axes=(0, 1)).real       # push the used waves back to where they belong
            w = np.clip(v, -clip, clip)
    return w, Xt, k, dict(err_db=in_band_error(plan, w, Xt), cut=cut, at_limit=float(np.mean(np.abs(w) >= clip - 1e-12)),
                          power=float(w.var()))


def to_light(w, lo, hi, clip, G):
    mid, sigma = (hi + lo) / 2, (hi - lo) / (2 * clip)
    return np.pad(mid + sigma * w, ((G, G), (G, G), (0, 0)), mode='wrap')


def code_bits(data, plan):
    body = np.unpackbits(np.frombuffer(hashlib.sha256(data).digest() + data, np.uint8))
    coded = ldpc.Code(len(body), plan.nbits).encode(body)
    scr = np.random.default_rng(plan.scramble_seed).integers(0, 2, plan.nbits).astype(np.uint8)
    return coded ^ scr


# ---------------------------------------------------------------------------------------------- reading

def learn(plan, Y, Xref, which, taps=4, fullcov=False):
    """Fit how camera colour i sees a wave of screen colour j (a pattern (2 taps + 1) cells across for each pair)
    from the waves `which` (N, N) where the shown waves Xref are known or guessed.  Returns H (N, N, 3, 3) on the
    used waves and the noise: (N, N, 3) by camera colour, or (N, N, 3, 3) with fullcov."""
    N = plan.N
    fy, fx, fr, half, _ = grid(N)
    idx = np.flatnonzero(which.ravel())
    d = [(a, b) for a in range(-taps, taps + 1) for b in range(-taps, taps + 1)]
    nd = len(d)
    da, db = np.array([a for a, b in d]), np.array([b for a, b in d])
    ph = lambda sel: np.exp(-2j * np.pi * (fy.ravel()[sel, None] * da + fx.ravel()[sel, None] * db))
    Xr, Yr = Xref.reshape(-1, 3), Y.reshape(-1, 3)
    AtA, Atb = np.zeros((3 * nd, 3 * nd)), np.zeros((3 * nd, 3))
    for at in range(0, len(idx), 6000):
        sel = idx[at:at + 6000]
        E = ph(sel)
        A = np.concatenate([E * Xr[sel, j:j + 1] for j in range(3)], 1)
        AtA += (A.conj().T @ A).real
        Atb += (A.conj().T @ Yr[sel]).real
    h = np.linalg.solve(AtA + 1e-6 * len(idx) * np.eye(3 * nd), Atb)           # (3 nd, 3 camera colours)
    sel = np.flatnonzero(plan.used.any(-1).ravel())
    H = np.zeros((N * N, 3, 3), complex)
    for at in range(0, len(sel), 6000):
        s_ = sel[at:at + 6000]
        E = ph(s_)
        for i in range(3):
            for j in range(3):
                H[s_, i, j] = E @ h[j * nd:(j + 1) * nd, i]
    r = Yr[idx] - np.einsum('nij,nj->ni', H[idx], Xr[idx])
    bins = np.minimum((fr.ravel() * RINGS).astype(int), RINGS)
    cnt = np.bincount(bins[idx], None, RINGS + 1)
    good = np.flatnonzero(cnt > 0)
    grow = 1 + 3 * nd / max(1, len(idx))                                       # the fit took some of the noise with it
    def rings(q):
        t = np.bincount(bins[idx], q, RINGS + 1)
        return np.interp(np.arange(RINGS + 1), good, t[good] / cnt[good])[bins] * grow
    if not fullcov:
        return H.reshape(N, N, 3, 3), np.stack([rings(np.abs(r[:, i]) ** 2) for i in range(3)], -1).reshape(N, N, 3)
    R = np.zeros((N * N, 3, 3), complex)
    for i in range(3):
        for j in range(3):
            q = r[:, i] * r[:, j].conj()
            R[:, i, j] = rings(q.real) + 1j * rings(q.imag)
    return H.reshape(N, N, 3, 3), R.reshape(N, N, 3, 3)


def estimate(plan, Y, H, R, xb=None, v=None):
    """The best straight guess at every step (power 1) and the noise left on it.  With xb, v (a guess at the steps
    and how uncertain it is): each colour is read with what is already known of the other two taken out first."""
    N = plan.N
    He = H * plan.amp[:, :, None, :]
    Rm = R if R.ndim == 4 else np.einsum('abi,ij->abij', R, np.eye(3))
    ok = plan.used.any(-1) & plan.half
    Rm = np.where(ok[:, :, None, None], Rm, np.eye(3))
    if xb is None:
        xb, v = np.zeros((N, N, 3), complex), np.ones((N, N, 3))
    Z, nv = np.zeros((N, N, 3), complex), np.ones((N, N, 3))
    resid = Y - np.einsum('abij,abj->abi', He, xb)
    for j in range(3):
        vj = v.copy()
        vj[:, :, j] = 0
        C = Rm + np.einsum('abik,abk,abjk->abij', He, vj, He.conj())
        hj = He[:, :, :, j]
        Cih = np.linalg.solve(C, hj[..., None])[..., 0]
        sinr = np.clip(np.einsum('abi,abi->ab', hj.conj(), Cih).real, 1e-9, None)
        yj = resid + hj * xb[:, :, j:j + 1]
        Z[:, :, j] = np.einsum('abi,abi->ab', Cih.conj(), yj) / sinr
        nv[:, :, j] = 1 / sinr
    return Z, nv


def decode_soft(code, llr, iters, scale=0.8):
    """As ldpc.Code.decode, but also returns how sure the decoder ended up about every coded bit."""
    llr = np.asarray(llr, np.float32)
    c2v = np.zeros(len(code.chk), np.float32)
    for it in range(1, iters + 1):
        total = llr + np.bincount(code.var, weights=c2v, minlength=code.n).astype(np.float32)
        v2c = total[code.var] - c2v
        a = np.abs(v2c)
        neg = v2c < 0
        par = np.add.reduceat(neg.astype(np.int32), code.starts) & 1
        m1 = np.minimum.reduceat(a, code.starts)
        m1e = m1[code.chk]
        ismin = a == m1e
        cnt = np.add.reduceat(ismin.astype(np.int32), code.starts)
        m2 = np.minimum.reduceat(np.where(ismin, np.float32(np.inf), a), code.starts)
        m2 = np.where(cnt > 1, m1, m2)
        mag = np.where(ismin, m2[code.chk], m1e)
        sign = 1 - 2 * (par[code.chk] ^ neg).astype(np.float32)
        c2v = scale * sign * mag
        post = llr + np.bincount(code.var, weights=c2v, minlength=code.n).astype(np.float32)
        hard = post < 0
        if not (np.add.reduceat(hard[code.var].astype(np.int32), code.starts) & 1).any():
            return hard[:code.k].astype(np.uint8), True, it, post
    return hard[:code.k].astype(np.uint8), False, iters, post


def clip_noise(plan, xb, clip):
    """What cutting at +-clip did to the waves, rebuilt from a guess xb at the steps (in the units of Y / H)."""
    X = mirror(xb * plan.amp)
    s = np.fft.ifft2(X, axes=(0, 1)).real
    k = s.std((0, 1))
    s = s / k
    return np.fft.fft2(np.clip(s, -clip, clip) - s, axes=(0, 1)) * k


def decode(Y, plan, nbytes, taps=4, fullcov=False, rounds=0, redo=(), clip=2.5, iters=80, mid_iters=30, trust=0.7,
           truth=None):
    """Y: the photo as waves (cam.front).  rounds: how many times to go round again after a first try that did not
    pass; redo says what the reader does with its guess on each round: 'clip' rebuild and take off the clipping,
    'learn' learn the camera and the noise again from every wave, 'spill' take each colour out of the others.
    truth (the steps really sent) is only used to report how good the guesses were, never to decode."""
    k = 8 * (nbytes + 32)
    code = ldpc.Code(k, plan.nbits)
    scr = 1 - 2.0 * np.random.default_rng(plan.scramble_seed).integers(0, 2, plan.nbits)
    H, R = learn(plan, Y, plan.pilot_sym, plan.pilot, taps, fullcov)
    Yc, xb, v = Y, None, None
    facts = dict(rounds=0, snr=[])
    for rnd in range(rounds + 1):
        Z, nv = estimate(plan, Yc, H, R, xb if 'spill' in redo else None, v if 'spill' in redo else None)
        if truth is not None:
            sel = plan.bits > 0
            facts['snr'].append(float(10 * np.log10(1 / np.mean(np.abs(Z[sel] - truth[sel]) ** 2))))
        llr = np.clip(plan.soft(Z, nv) * scr, -10, 10)
        bits, ok, it, post = decode_soft(code, llr, iters if rnd == rounds else mid_iters)
        raw = np.packbits(bits).tobytes()
        good = ok and hashlib.sha256(raw[32:]).digest() == raw[:32]
        facts.update(rounds=rnd, parity=bool(ok), passes=it, Z=Z, nv=nv, llr=llr, H=H, R=R)
        if good or rnd == rounds:
            break
        xb, v = plan.guess(trust * np.clip(post, -20, 20) * scr)
        if 'clip' in redo:
            D = clip_noise(plan, xb, clip)
            Yc = Y - np.einsum('abij,abj->abi', H, D)
        if 'learn' in redo:
            H, R = learn(plan, Yc, xb * plan.amp, plan.used.any(-1) & plan.half, taps, fullcov)
            if 'clip' in redo:
                Yc = Y - np.einsum('abij,abj->abi', H, D)
    return (raw[32:] if good else None), facts
