"""The wave reader mended for very sharp photos, second version.  SIMULATION ONLY.

The first version (wave_fix.py, kept) looked for steady ripples blindly: any wave 40 times stronger than its
neighbours.  It took out the strongest one and missed the next (sharp_where.py: at 3.5 camera pixels a cell and blur
1.0 the ripple at 0.251 down, 0.052 across was hundreds of times the noise the reader expected, yet under the
threshold), so code D still failed there.

There is no need to search.  The ripples come from the screen's grid of pixels beating against the camera's grid of
colours, which repeats every two camera pixels.  A reader that knows where the cells are knows both grids, so it can
work out where every ripple must fall: every whole multiple (p, q) of half a ripple a camera pixel, along the rows
and down the columns, turned into ripples a cell.  Only those places are looked at, so the threshold can be low.

  known_tones()  the places, from the geometry the reader already has
  detone()       at each place: if it stands `thresh` times above the middle value of the waves round it, find its
                 exact fineness (the place may be a wave or so off), take the ripple out, and stop trusting the waves
                 next to it
  too_loud()     a second net, blind: a wave estimated far outside the largest step its data could be is not trusted

Nothing in the picture changes, so codes already made can be read.  decode() is ../wave.py decode with these in it.
"""
import hashlib, os, sys
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'sim'))
import wave, ldpc
from wave_fix import _strength

TOP = 6             # multiples of the beat looked at, each way
THRESH = 10.0
DISTRUST = 1e4


def known_tones(geo, top=TOP):
    """Every place a ripple can fall: (ripples a cell down, across), one of each mirror pair, no doubles."""
    m, th = geo['m'], geo['th']
    w = lambda z: (z + 0.5) % 1 - 0.5
    out = []
    for q in range(-top, top + 1):              # q halves of a ripple a camera pixel down the photo, p along a row
        for p in range(-top, top + 1):
            if (q, p) <= (0, 0):
                continue
            fr, fc = q / 2, p / 2
            f = (w(m * (np.cos(th) * fr + np.sin(th) * fc)), w(m * (-np.sin(th) * fr + np.cos(th) * fc)))
            if np.hypot(*f) > 0.004:
                out.append(f)
    return out


def detone(y, tones, thresh=THRESH):
    N = y.shape[0]
    out = y - y.mean((0, 1))
    bad = np.zeros(y.shape, bool)
    found = []
    ii, jj = np.mgrid[0:N, 0:N]
    for c in range(3):
        P0 = np.abs(np.fft.fft2(out[:, :, c])) ** 2
        mid = ndi.median_filter(P0, 9, mode='wrap') + 1e-30
        todo = list(tones)
        while todo:
            # how strongly each place shows now, looking up to 1.2 waves either way
            d = np.arange(-3, 4) * 0.4 / N
            best = []
            for fy, fx in todo:
                S = np.abs(_strength(out[:, :, c], fy + d, fx + d)) ** 2
                p, q = np.unravel_index(S.argmax(), S.shape)
                best.append((S[p, q] / mid[int(round(fy * N)) % N, int(round(fx * N)) % N], fy + d[p], fx + d[q]))
            k = int(np.argmax([b[0] for b in best]))
            ratio, fy, fx = best[k]
            if ratio < thresh:
                break
            todo.pop(k)
            for step in (0.1, 0.02, 0.004):
                e = np.arange(-4, 5) * step / N
                S = np.abs(_strength(out[:, :, c], fy + e, fx + e))
                p, q = np.unravel_index(S.argmax(), S.shape)
                fy, fx = fy + e[p], fx + e[q]
            ph = 2 * np.pi * (fy * ii + fx * jj)
            A = np.stack([np.cos(ph).ravel(), np.sin(ph).ravel()], 1)
            coef = np.linalg.lstsq(A, out[:, :, c].ravel(), rcond=None)[0]
            out[:, :, c] -= (A @ coef).reshape(N, N)
            found.append((c, float(fy), float(fx), float(np.hypot(*coef)), float(ratio)))
            for s in (1, -1):
                a, b = s * fy * N, s * fx * N
                for u in {int(np.floor(a)), int(np.ceil(a)), int(round(a))}:
                    for v in {int(np.floor(b)), int(np.ceil(b)), int(round(b))}:
                        bad[u % N, v % N, c] = True
    return out, bad, found


def too_loud(plan, Z, nv, times=5.0):
    """Waves whose estimate lies further beyond their outermost step than `times` the expected noise."""
    top = np.zeros(wave.MAXB + 1)
    for b in range(1, wave.MAXB + 1):
        top[b] = wave.gray_levels(b).max()
    lim = top[plan.bits] + times * np.sqrt(nv / 2)
    return (plan.bits > 0) & (np.maximum(np.abs(Z.real), np.abs(Z.imag)) > lim)


def decode(y_cells, plan, nbytes, geo=None, iters=80, tones=True, loud=True, clip=10.0):
    found, bad = [], None
    if tones:
        y_cells, bad, found = detone(y_cells, known_tones(geo))
    Y = np.fft.fft2(y_cells - y_cells.mean((0, 1)), axes=(0, 1))
    H, noise = wave.learn(plan, Y)
    if tones:
        noise = np.where(bad, noise * DISTRUST, noise)
    Z, nv = wave.estimate(plan, Y, H, noise)
    nloud = 0
    if loud:
        l = too_loud(plan, Z, nv)
        nloud = int(l.sum())
        nv = np.where(l, nv * DISTRUST, nv)
    llr = plan.soft(Z, nv)
    scr = np.random.default_rng(plan.scramble_seed).integers(0, 2, plan.nbits)
    llr = np.clip(llr * (1 - 2.0 * scr), -clip, clip)
    code = ldpc.Code(8 * (nbytes + 32), plan.nbits)
    bits, ok, it = code.decode(llr, iters)
    raw = np.packbits(bits).tobytes()
    data = raw[32:]
    good = ok and hashlib.sha256(data).digest() == raw[:32]
    return (data if good else None), dict(parity=bool(ok), passes=it, llr=llr, Z=Z, nv=nv, tones=found, loud=nloud, raw=raw)
