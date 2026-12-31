"""A copy of the wave reader's front end, mended for very sharp photos.  SIMULATION ONLY.

What was wrong (found with sharp_diag.py and moire_check.py; the story is in README.md): in a sharp photo the
screen's own grid of pixels beats against the camera's grid of red and blue photosites, which sit two camera pixels
apart.  The beat is a steady ripple across the whole picture, and to the wave reader a steady ripple is a wave: it
lands on a handful of data waves with hundreds of times the strength of the noise.  The reader measured noise ring
by ring, so it did not see that those few waves were ruined, trusted them, and a few dozen bits that were wrong and
very sure broke the error-correcting code.  A second, weaker ripple comes from the reader itself: it took each
cell's value from the nearest four camera pixels, which is a little sharper where a cell's centre sits on a
photosite than where it sits between two.

Two changes, both in the reader only (the picture is the same, so codes already made are unchanged):

  cells_seen()   as ../../sim/waves.py cells_seen but reading between camera pixels with a smooth curve (cubic
                 spline) instead of a straight line.  This is the second ripple.
  detone()       finds waves that stand far above their neighbours (40 times the middle value of the 81 waves
                 round them: data never does that by chance), works out each one's exact fineness, which usually
                 falls between two waves, takes that ripple out of the cell values, and marks the nine waves round
                 it as not to be trusted.  This is the first ripple.

decode() is ../wave.py decode with those two in front.
"""
import hashlib, os, sys
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'sim'))
import sim, wave, ldpc

THRESH = 40.0        # a wave this many times the middle value of its neighbourhood is a ripple, not data
MAXTONES = 8         # at most this many taken out of each camera colour
DISTRUST = 1e4       # the noise on the waves round a ripple is multiplied by this


def cells_seen(rgb, geo, N, G, m, order=3):
    """The photo averaged over each cell, (N, N, 3).  order 1 is exactly ../../sim/waves.py cells_seen."""
    box = max(1, int(round(m)))
    sm = np.stack([ndi.uniform_filter(rgb[:, :, c], box, mode='nearest') for c in range(3)], -1)
    ci, cj = np.mgrid[0:N, 0:N]
    r, c = sim.to_camera(geo, cj + G + 0.5, ci + G + 0.5)
    return np.stack([ndi.map_coordinates(sm[:, :, p], np.stack([r, c]), order=order, mode='nearest') for p in range(3)], -1)


def _strength(y, fy, fx):
    """How strongly the ripples of fineness fy (down) x fx (across), in ripples a cell, show in y: (len fy, len fx)."""
    n = np.arange(y.shape[0])
    Ey = np.exp(-2j * np.pi * np.outer(fy, n))
    Ex = np.exp(-2j * np.pi * np.outer(fx, n))
    return Ey @ y @ Ex.T


def detone(y, thresh=THRESH, maxtones=MAXTONES):
    """Take steady ripples out of the cell values.  Returns the cleaned values, a mask (N, N, 3) of the waves not to
    be trusted, and a list of what was found: (camera colour, ripples a cell down, across, height in light)."""
    N = y.shape[0]
    y = y - y.mean((0, 1))
    out = y.copy()
    bad = np.zeros(y.shape, bool)
    found = []
    ii, jj = np.mgrid[0:N, 0:N]
    for c in range(3):
        for _ in range(maxtones):
            P = np.abs(np.fft.fft2(out[:, :, c])) ** 2
            P[0, 0] = 0
            ratio = P / (ndi.median_filter(P, 9, mode='wrap') + 1e-30)
            a, b = np.unravel_index(ratio.argmax(), ratio.shape)
            if ratio[a, b] < thresh:
                break
            fy, fx = np.fft.fftfreq(N)[a], np.fft.fftfreq(N)[b]
            for step in (0.1, 0.01, 0.001):                    # the exact fineness, to a thousandth of a wave
                d = np.arange(-6, 7) * step / N
                S = np.abs(_strength(out[:, :, c], fy + d, fx + d))
                p, q = np.unravel_index(S.argmax(), S.shape)
                fy, fx = fy + d[p], fx + d[q]
            ph = 2 * np.pi * (fy * ii + fx * jj)
            A = np.stack([np.cos(ph).ravel(), np.sin(ph).ravel()], 1)
            coef = np.linalg.lstsq(A, out[:, :, c].ravel(), rcond=None)[0]
            out[:, :, c] -= (A @ coef).reshape(N, N)
            found.append((c, float(fy), float(fx), float(np.hypot(*coef)), float(ratio[a, b])))
            for s in (1, -1):                                   # the wave and its mirror image
                ka, kb = int(round(s * fy * N)), int(round(s * fx * N))
                for da in (-1, 0, 1):
                    for db in (-1, 0, 1):
                        bad[(ka + da) % N, (kb + db) % N, c] = True
    return out, bad, found


def decode(y_cells, plan, nbytes, iters=80, tones=True):
    """../wave.py decode, with the steady ripples taken out first and the waves round them not trusted."""
    found = []
    if tones:
        y_cells, bad, found = detone(y_cells)
    Y = np.fft.fft2(y_cells - y_cells.mean((0, 1)), axes=(0, 1))
    H, noise = wave.learn(plan, Y)
    if tones:
        noise = np.where(bad, noise * DISTRUST, noise)
    Z, nv = wave.estimate(plan, Y, H, noise)
    llr = plan.soft(Z, nv)
    scr = np.random.default_rng(plan.scramble_seed).integers(0, 2, plan.nbits)
    llr = np.clip(llr * (1 - 2.0 * scr), -10, 10)
    code = ldpc.Code(8 * (nbytes + 32), plan.nbits)
    bits, ok, it = code.decode(llr, iters)
    raw = np.packbits(bits).tobytes()
    data = raw[32:]
    good = ok and hashlib.sha256(data).digest() == raw[:32]
    return (data if good else None), dict(parity=bool(ok), passes=it, llr=llr, Z=Z, nv=nv, tones=found)
