"""The most the modelled screen and camera could carry, whatever the reader.  COMPUTED - arithmetic on the model
of sim.py, with no photo made and no reader in it.  Not a measurement.

Every figure so far in this folder came from one kind of reader: it looks at a patch round each cell, weighs the
samples (a linear equaliser), and decides each cell by itself.  When blur spreads a cell over its neighbours, that
reader counts what the neighbours spill in as noise.  But the spill is not noise: it is made of the neighbours'
own data, and the blur is known.  Information theory says how much a photo holds when the blur is treated as part
of the channel (Shannon; for channels with blur, the "water-filling" formula):

    bits per cell = half the average, over every spatial frequency f a grid of cells can show,
                    of log2 det( I + S H(f)' N(f)^-1 H(f) )

(Half, because a picture is made of real numbers: a ripple and its mirror image are one thing, not two.  The first
run of this script left the half out and every ceiling came out double.  Caught the same day, when a real wave
code decoded half of what the ceiling promised; no result of that run was kept.)

where H(f) says how strongly the camera's three colours see a ripple of frequency f in the screen's three colours
(the stripe shape of a pixel, the blur, the colour mixing of sim.XT), N is the noise, and S is how much the cells
vary.  This script works that out for the model of sim.py and puts it beside what the cell-by-cell reader of
sim375.py gets on the same screen and camera.

What goes in, all from sim.py:  m camera pixels to a cell, lens blur in camera pixels, the photosite noise and its
gains, one colour at each photosite (a quarter red, half green, a quarter blue), the colour mixing, the stripes,
and the screen's own unevenness (which no reader can undo: it is noise at the screen).

Three ceilings are printed, loosest last:
  even    cells that use their levels evenly, as today's do (a bell-curve source of the same power; a real code
          with evenly used levels can get within about a quarter of a bit a light of it, less where blur is heavy)
  shaped  the same total power, spent on the frequencies that pay (water-filling)
  hard    nothing with levels between black and white can beat this: the power of cells that are only ever
          black or white, water-filled

Left out, and all of it lowers the real ceiling: the camera's sample grid folding fine detail back (small unless
the photo is sharp), the reader not knowing exactly where the cells are, the phone's own processing of an ordinary
photo, and everything sim.py leaves out.

    python3 ceiling.py           the table -> results/ceiling.txt and ceiling.json
    python3 ceiling.py --quick   without the cell-by-cell reader beside it
"""
import json, os, sys
import numpy as np
import sim

RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
FRAC = np.array([.25, .5, .25])                 # share of photosites of each colour
SIDE, OVERHEAD, CODE = 375, 0.08, 0.85          # as sim375.kb


def gains(m, blur, G=48, aliases=2):
    """For each frequency of the cell grid: the 3x3 matrix A(f) = sum over aliases of H' N^-1 H, and the
    3x3 matrix B(f) = the same without noise weighting pieces needed for screen unevenness.  Returns (A, Hs, Ninv)
    where Hs[alias] are the H matrices, so that unevenness can be put in exactly."""
    f = (np.arange(G) + 0.5) / G - 0.5
    fx, fy = np.meshgrid(f, f)
    sig = np.sqrt(blur ** 2 + 1 / 12.0) / m                       # blur and photosite width, in cells
    Hs = []
    for ax in range(-aliases, aliases + 1):
        for ay in range(-aliases, aliases + 1):
            gx, gy = fx + ax, fy + ay
            p = np.sinc(gx * 2 / 9) * np.sinc(gy * 8 / 9) * np.exp(-2 * np.pi ** 2 * sig ** 2 * (gx ** 2 + gy ** 2))
            # the three stripes sit side by side: a phase each, which matters once colours mix
            ph = np.stack([np.exp(-2j * np.pi * gx * ((3 * k + 1) / 9 - 0.5 + 0.5 / 9)) for k in range(3)], -1)
            Hs.append(sim.XT[None, None, :, :] * (p[:, :, None] * ph)[:, :, None, :])
    return np.stack(Hs, 2)                                         # (G, G, aliases, 3 camera, 3 screen)


def noise_psd(m, noise, mean_level=0.49):
    sd2 = sim.NOISE_GAIN ** 2 * ((0.2 * noise) ** 2 + (noise ** 2 - (0.2 * noise) ** 2) * mean_level)
    return sd2 / (m ** 2 * FRAC)                                   # white noise, per cell area, each camera colour


def rate(H, npsd, S, uneven_var=0.0):
    """Bits per cell for a source of covariance S (3x3 per frequency, or a scalar) through H with noise npsd and
    screen unevenness of variance uneven_var per light (in light units squared)."""
    G = H.shape[0]
    K = H.shape[2]
    Hbig = H.reshape(G, G, K * 3, 3)                               # all aliases stacked as one tall channel
    Nbig = np.tile(npsd, K)
    HN = Hbig.conj().transpose(0, 1, 3, 2) / Nbig[None, None, None, :]
    A = HN @ Hbig                                                  # H' N^-1 H, 3x3
    I = np.eye(3)
    if uneven_var:
        # y = H (x + e) + n:  info = log det(I + (S+E) A) - log det(I + E A)
        E = uneven_var * I
        return lambda Sm: 0.5 * float(np.mean(np.log2(np.linalg.det(I + (Sm + E) @ A).real) - np.log2(np.linalg.det(I + E @ A).real)))
    return lambda Sm: 0.5 * float(np.mean(np.log2(np.linalg.det(I + Sm @ A).real)))


def waterfill(H, npsd, power, uneven_var=0.0):
    """Spend `power` per light on average where it pays.  Done on the eigen-channels of A(f) (with unevenness
    folded in as a cap on each one's quality)."""
    G, K = H.shape[0], H.shape[2]
    Hbig = H.reshape(G, G, K * 3, 3)
    Nbig = np.tile(npsd, K)
    A = (Hbig.conj().transpose(0, 1, 3, 2) / Nbig[None, None, None, :]) @ Hbig
    g = np.clip(np.linalg.eigvalsh(A).real.ravel(), 1e-30, None)   # gain of each eigen-channel: snr = power * g
    if uneven_var:
        # unevenness e rides with the signal: rate = log2(1 + p g / (1 + E g))
        g_eff = g / (1 + uneven_var * g)
    else:
        g_eff = g
    lo, hi = 0.0, 1e12
    total = power * 3 * G * G
    for _ in range(200):
        mu = (lo + hi) / 2
        p = np.clip(mu - 1 / g_eff, 0, None)
        lo, hi = (mu, hi) if p.sum() < total else (lo, mu)
    p = np.clip(mu - 1 / g_eff, 0, None)
    return 0.5 * float(np.sum(np.log2(1 + p * g_eff)) / (G * G)), float(np.mean(p > 0))


def ceilings(m, blur, noise, uneven=0.0):
    H = gains(m, blur)
    npsd = noise_psd(m, noise)
    span = sim.HI - sim.LO
    p_even, p_hard = span ** 2 / 12, span ** 2 / 4
    mean_sq = sim.LO ** 2 + sim.LO * span + span ** 2 / 3          # mean square of an evenly used level
    ev = (uneven ** 2) * mean_sq
    even = rate(H, npsd, p_even, ev)(p_even * np.eye(3))
    shaped, used = waterfill(H, npsd, p_even, ev)
    hard, _ = waterfill(H, npsd, p_hard, (uneven ** 2) * (sim.LO ** 2 + sim.HI ** 2) / 2)
    return dict(even=even, shaped=shaped, hard=hard, used=used)


def kb(bits):
    return SIDE * SIDE * (1 - OVERHEAD) * bits * CODE / 8 / 1000


def reader(args):
    import sim375
    m, blur, noise, uneven = args
    best = max((sim375.run(M, m, blur, noise, uneven, 0.0, gamma=g, reach=2.0, K=13) for M in (2, 3, 4, 6, 8, 12, 16) for g in (1.0, 1.6)), key=lambda r: r['total'])
    return best['total'], best['M']


if __name__ == '__main__':
    quick = '--quick' in sys.argv
    cases = [(m, blur, 0.02, un) for un in (0.0, 0.02) for m in (3.0, 3.5, 4.0, 4.5, 5.5, 7.2) for blur in (1.5, 2.5, 3.5, 4.5, 6.0)]
    if quick:
        got = [(None, None)] * len(cases)
    else:
        from multiprocessing import Pool
        with Pool(4) as p:
            got = p.map(reader, cases, chunksize=1)
    rows, lines = [], []
    lines.append('The ceiling of the modelled screen and camera, beside the cell-by-cell reader.  COMPUTED from the model of sim.py')
    lines.append('(the reader column is SIMULATED).  Bits are per cell, all three colours together.  KB is for 375 x 375 cells with')
    lines.append('8% of the picture spent on marks and a code that keeps 85% of what the photo carries, as everywhere in this folder.')
    lines.append('100 KB needs 7.27 bits a cell.  Noise 2% in a photosite.  Cells one screen pixel wide, drawn exactly.')
    lines.append('')
    lines.append(f"{'uneven':>6} {'cam px':>6} {'blur':>5} | {'reader':>7} {'levels':>6} {'KB':>5} | {'even':>6} {'KB':>5} | {'shaped':>6} {'KB':>5} | {'hard':>6} {'KB':>5} | reader gets of even")
    for (m, blur, noise, un), (rd, M) in zip(cases, got):
        c = ceilings(m, blur, noise, un)
        rows.append(dict(m=m, blur=blur, noise=noise, uneven=un, reader_bits=rd, reader_levels=M, **c))
        rdt = f"{rd:7.2f} {M:6d} {kb(rd):5.0f}" if rd is not None else f"{'':7} {'':6} {'':5}"
        share = f"{100 * rd / c['even']:5.0f}%" if rd is not None else ''
        lines.append(f"{un:6.2f} {m:6.1f} {blur:5.1f} | {rdt} | {c['even']:6.2f} {kb(c['even']):5.0f} | {c['shaped']:6.2f} {kb(c['shaped']):5.0f} | {c['hard']:6.2f} {kb(c['hard']):5.0f} | {share}")
    text = '\n'.join(lines)
    print(text)
    if not quick:
        open(os.path.join(RESULTS, 'ceiling.txt'), 'w').write(text + '\n')
        json.dump(rows, open(os.path.join(RESULTS, 'ceiling.json'), 'w'), indent=1)
