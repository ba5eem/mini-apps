"""A wave code: bytes -> a picture made of waves -> (a photo) -> bytes.  An experiment; SIMULATION ONLY so far.

The idea is in ../sim/waves.py: data is not written into cells but into waves across the whole picture, because
blur does not mix waves, it only weakens the fine ones.  This file is a whole code of that kind, not an estimate:

  making   bytes + SHA-256 -> error-correcting code (ldpc.py) -> steps on each wave -> the picture
           Coarse waves, which a camera sees well, carry more steps (up to 32 each way); fine ones fewer or none.
           That plan ("the loading") is fixed when the code is designed, for a photo of a stated quality.
           About one wave in thirteen is known to the reader.  A margin all round repeats the far side.
  reading  the photo, averaged over each cell -> waves -> from the known waves, how strongly the camera saw each
           wave and how much noise sat on it -> a soft guess at every bit -> the error-correcting code -> bytes,
           accepted only if the SHA-256 matches.

Not here yet: finding the picture in a photo (the reader is told where the cells are, as every simulation in
../sim is), and an ordinary phone photo (this is a raw sensor photo).
"""
import hashlib
import numpy as np
import ldpc

MAXB = 7            # most bits each way on one wave: 128 steps
PILOT = 13          # one wave in this many is known to the reader
TAPS = 4            # the reader learns a pattern (2 TAPS + 1) cells across for each pair of colours


def grid(N):
    f = np.fft.fftfreq(N)
    fy, fx = np.meshgrid(f, f, indexing='ij')
    iy, ix = np.meshgrid(np.arange(N), np.arange(N), indexing='ij')
    half = (fy > 0) | ((fy == 0) & (fx > 0))                       # one of each pair of mirror-image waves
    return fy, fx, np.hypot(fy, fx), half, ((3 * iy + ix) % PILOT == 0)


def gray_levels(b):
    """The 2^b steps in the order their bit patterns count (so neighbours differ in one bit), scaled to power 1/2."""
    L = 1 << b
    g = np.arange(L) ^ (np.arange(L) >> 1)
    lev = np.empty(L)
    lev[g] = 2 * np.arange(L) - (L - 1)
    return lev / np.sqrt(2 * (L * L - 1) / 3)


class Plan:
    """What every wave carries.  `table[bin, colour]` is bits each way for waves of fineness bin/BINS ripples a cell."""
    BINS = 128

    def __init__(self, N, table, seed=11):
        self.N, self.table = N, np.asarray(table, int)
        fy, fx, fr, half, pil = grid(N)
        b = self.table[np.minimum((fr * self.BINS).astype(int), len(self.table) - 1)]          # (N, N, 3)
        b[~half] = 0
        any_used = b.max(-1) > 0
        self.pilot = pil & any_used
        self.bits = np.where(self.pilot[:, :, None], 0, b)          # data bits each way
        self.used = (b > 0) | self.pilot[:, :, None]               # waves that are shown at all (half plane)
        rng = np.random.default_rng(seed)
        self.pilot_sym = (rng.choice([-1, 1], (N, N, 3)) + 1j * rng.choice([-1, 1], (N, N, 3))) / np.sqrt(2)
        self.scramble_seed = seed + 1
        self.nbits = int(2 * self.bits.sum())

    def place(self, coded):
        """Coded bits -> the waves X (N, N, 3), half plane filled, power 1 on every used wave."""
        X = np.zeros((self.N, self.N, 3), complex)
        X[self.pilot] = self.pilot_sym[self.pilot]
        at = 0
        for b in range(1, MAXB + 1):
            sel = np.flatnonzero((self.bits == b).ravel())
            if not len(sel):
                continue
            chunk = coded[at:at + 2 * b * len(sel)].reshape(len(sel), 2, b)
            at += chunk.size
            idx = (chunk * (1 << np.arange(b - 1, -1, -1))).sum(-1)
            lev = gray_levels(b)
            X.reshape(-1)[sel] = lev[idx[:, 0]] + 1j * lev[idx[:, 1]]
        assert at == len(coded)
        return X

    def soft(self, Z, nv):
        """Estimates Z of the waves with noise variance nv each (complex) -> how sure each coded bit is (LLR)."""
        out = np.empty(self.nbits, np.float32)
        at = 0
        for b in range(1, MAXB + 1):
            sel = np.flatnonzero((self.bits == b).ravel())
            if not len(sel):
                continue
            lev = gray_levels(b)
            lab = np.arange(1 << b)
            z = np.stack([Z.reshape(-1)[sel].real, Z.reshape(-1)[sel].imag], 1)             # (n, 2)
            d = -(z[:, :, None] - lev[None, None, :]) ** 2 / nv.reshape(-1)[sel][:, None, None]      # noise each way is nv/2
            ll = np.empty((len(sel), 2, b), np.float32)
            for i in range(b):
                one = (lab >> (b - 1 - i)) & 1 == 1
                ll[:, :, i] = d[:, :, ~one].max(-1) - d[:, :, one].max(-1)
            out[at:at + ll.size] = ll.ravel()
            at += ll.size
        return out


def picture(plan, coded, lo, hi, clip=2.5, G=6):
    """The picture, in light (lo = black, hi = white), with its margin: (N + 2G, N + 2G, 3)."""
    X = plan.place(coded)
    X = X + np.conj(np.roll(X[::-1, ::-1], (1, 1), (0, 1)))        # the mirror-image waves, so the picture is real
    s = np.fft.ifft2(X, axes=(0, 1)).real
    s = s / s.std((0, 1))
    mid, sigma = (hi + lo) / 2, (hi - lo) / (2 * clip)
    return np.pad(np.clip(mid + sigma * s, lo, hi), ((G, G), (G, G), (0, 0)), mode='wrap')


def learn(plan, Y):
    """From the known waves: H (N, N, 3, 3), how camera colour i sees a wave of screen colour j, and the noise
    on each wave for each camera colour (N, N, 3)."""
    N = plan.N
    fy, fx, fr, half, _ = grid(N)
    idx = np.flatnonzero(plan.pilot.ravel())
    d = [(a, b) for a in range(-TAPS, TAPS + 1) for b in range(-TAPS, TAPS + 1)]
    ph = lambda sel: np.stack([np.exp(-2j * np.pi * (fy.ravel()[sel] * a + fx.ravel()[sel] * b)) for a, b in d], 1)
    E = ph(idx)
    Xp = plan.pilot_sym.reshape(-1, 3)[idx]
    A = np.concatenate([E * Xp[:, j:j + 1] for j in range(3)], 1)
    Ar = np.concatenate([A.real, A.imag])
    AtA = Ar.T @ Ar + 1e-6 * len(idx) * np.eye(Ar.shape[1])
    sel = np.flatnonzero(plan.used.any(-1).ravel())
    Es = ph(sel)
    H = np.zeros((N * N, 3, 3), complex)
    noise = np.zeros((N, N, 3))
    nb = Plan.BINS
    for i in range(3):
        y = Y[:, :, i].ravel()[idx]
        h = np.linalg.solve(AtA, Ar.T @ np.concatenate([y.real, y.imag]))
        for j in range(3):
            H[sel, i, j] = Es @ h[j * len(d):(j + 1) * len(d)]
        r = np.abs(y - A @ h) ** 2
        bins = np.minimum((fr.ravel()[idx] * nb / 4).astype(int), nb)              # coarse rings of fineness
        tot, cnt = np.bincount(bins, r, nb + 1), np.bincount(bins, None, nb + 1)
        ring = np.where(cnt > 0, tot / np.maximum(cnt, 1), np.nan)
        good = np.flatnonzero(cnt > 0)
        ring = np.interp(np.arange(nb + 1), good, ring[good])
        noise[:, :, i] = ring[np.minimum((fr * nb / 4).astype(int), nb)] * len(d) * 3 / max(1, len(idx)) * 0 + ring[np.minimum((fr * nb / 4).astype(int), nb)] * (1 + 2 * 3 * len(d) / (2 * len(idx)))
    return H.reshape(N, N, 3, 3), noise


def estimate(plan, Y, H, noise):
    """The best straight guess at every wave from the three camera colours, and the noise left on each guess."""
    A = np.einsum('abki,abk,abkj->abij', H.conj(), 1 / noise, H)                   # H' R^-1 H
    M = np.linalg.inv(np.eye(3)[None, None] + A)                                   # error covariance (signal power 1)
    b = np.einsum('abki,abk,abk->abi', H.conj(), 1 / noise, Y)
    x = np.einsum('abij,abj->abi', M, b)
    e = np.clip(np.einsum('abii->abi', M).real, 1e-9, 1 - 1e-9)
    return x / (1 - e), e / (1 - e)                                                # unbiased guess, its noise


def encode(data: bytes, plan, lo, hi, clip=2.5, G=6):
    body = np.unpackbits(np.frombuffer(hashlib.sha256(data).digest() + data, np.uint8))
    k = len(body)
    code = ldpc.Code(k, plan.nbits)
    coded = code.encode(body)
    scr = np.random.default_rng(plan.scramble_seed).integers(0, 2, plan.nbits).astype(np.uint8)
    return picture(plan, coded ^ scr, lo, hi, clip, G), k


def decode(y_cells, plan, nbytes, iters=80):
    """y_cells: what the camera saw of each of the N x N cells inside the margin, (N, N, 3).  Returns the bytes,
    or None if they do not pass their SHA-256, and a few facts."""
    N = plan.N
    Y = np.fft.fft2(y_cells - y_cells.mean((0, 1)), axes=(0, 1))
    H, noise = learn(plan, Y)
    Z, nv = estimate(plan, Y, H, noise)
    llr = plan.soft(Z, nv)
    scr = np.random.default_rng(plan.scramble_seed).integers(0, 2, plan.nbits)
    llr = llr * (1 - 2.0 * scr)
    llr = np.clip(llr, -10, 10)        # never be surer than this: a few waves are read far worse than the reader thinks
    k = 8 * (nbytes + 32)
    code = ldpc.Code(k, plan.nbits)
    bits, ok, it = code.decode(llr, iters)
    raw = np.packbits(bits).tobytes()
    data = raw[32:]
    good = ok and hashlib.sha256(data).digest() == raw[:32]
    return (data if good else None), dict(parity=bool(ok), passes=it, llr=llr, Z=Z, nv=nv)
