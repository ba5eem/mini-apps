"""Every remaining route to 100 KB in one still picture 375 page pixels wide, with a ceiling for each.
COMPUTED - arithmetic on a model of a screen and a camera.  No photo is made here and no reader is in it.

This is ../../sim/ceiling.py made more exact, so that it can tell the routes apart.  ceiling.py leaves the camera's
sample grid out: it knows only how many photosites of each colour there are, not where they sit, so a 12 MP sensor and
a 48 MP sensor with the same total noise look the same to it.  Here the sensor is put in photosite by photosite:

    a block of N x N cells (the picture repeats beyond it, so nothing is lost at the edge)
    every photosite that lands on the block: where it is, which colour it is, how noisy it is
    A = how much each photosite sees of each light of each cell (the stripes of the screen's pixels, the blur,
        the colour mixing of sim.XT), worked out exactly with the bell curve's own integral
    bits = half of log2 det(I + S A' N^-1 A), over the whole block at once, divided by the cells

That is the same formula as ceiling.py's, but nothing is assumed about frequencies, so detail folded back by the
sample grid, the Bayer pattern, a quad-Bayer pattern (48 MP: colours in 2 x 2 clumps), several photos at different
positions, and cells made of 2 x 2 real screen pixels are all in it as they are.

Three ceilings, as in ceiling.py: even (levels used evenly), shaped (the same power spent where it pays; this is
what a code that loads brightness and colour differently could at most get), hard (nothing between black and white
can beat it).  Also brightness alone and colour alone, to see where the information lives.

The model's choices that are not in sim.py:
  48 MP    each 12 MP photosite is four small ones.  Each small one has twice the noise (relative to its own
           signal), so the four together are exactly the 12 MP photosite.  Colours in 2 x 2 clumps (quad Bayer).
           An app CANNOT get these samples raw (prior-art.md); this is what the sensor holds, not what iOS gives.
  bayer2x  a pretend sensor with four times the photosites AND an ordinary Bayer pattern: what "2x" would be if
           it were a real lens.  On a Pro iPhone 2x is the middle of the 48 MP sensor, so the true figure is the
           quad row; this row is only there to show how much of the gap is the colour pattern.
  photos   each extra photo sits at a different position and angle (a hand moved) and has its own noise.  The
           screen's unevenness is the same in all of them and does not average away.
  s = 2    a cell one page pixel wide on a MacBook at its exact 2x setting is 2 x 2 real pixels, six stripes.
           Unevenness is 2% of each real pixel, so 1% of such a cell.  s = 1 is one real pixel a cell, as sim.py
           draws it: used for the 750-cell route (camera pixels a cell halve) and to compare with E22 to E25.

    python3 routes.py calib          the model against ceiling.py and against the wave codes of E24
    python3 routes.py grid PART      PART = a b c d e f: work out the ceilings (each part a few minutes)
    python3 routes.py table          the tables -> results/routes.txt, routes.json
"""
import json, os, sys, time
os.environ.setdefault('OMP_NUM_THREADS', '2')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import numpy as np
from scipy.special import ndtr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'sim'))
import sim

RESULTS = os.path.join(HERE, 'results')
PAGE = 375
SPAN = sim.HI - sim.LO
P_EVEN, P_HARD = SPAN ** 2 / 12, SPAN ** 2 / 4
MEAN_SQ = sim.LO ** 2 + sim.LO * SPAN + SPAN ** 2 / 3


def photosites(N, m, w, quad, theta, off):
    """Photosites that land on a block of N x N cells.  m: 12 MP camera pixels a cell.  w: photosite width in
    12 MP pixels (1, or 0.5 at 48 MP).  Returns positions u, v in cells and the colour of each (0 red 1 green 2 blue)."""
    p = w / m
    n = int(N / p * 0.8) + 4
    a, b = np.mgrid[-n:n, -n:n]
    th = np.deg2rad(theta)
    x, y = b * p, a * p
    u = np.cos(th) * x - np.sin(th) * y + N / 2.0 + off[0]
    v = np.sin(th) * x + np.cos(th) * y + N / 2.0 + off[1]
    q = 2 if quad else 1
    ra, rb = (a // q) % 2, (b // q) % 2
    col = np.where((ra == 0) & (rb == 0), 0, np.where((ra == 1) & (rb == 1), 2, 1))
    keep = (u >= 0) & (u < N) & (v >= 0) & (v < N)
    return u[keep], v[keep], col[keep]


def gram(N, m, blur, s=1, w=1.0, quad=False, theta=1.7, off=(0.31, 0.17)):
    """A' N^-1 A for one photo, with the noise of a 12 MP green photosite taken as 1 (scale it afterwards).
    Columns: cell row, cell column, light (3 N N of them)."""
    u, v, col = photosites(N, m, w, quad, theta, off)
    sig = np.sqrt(blur ** 2 + w * w / 12.0) / m                    # blur and the photosite's own width, in cells
    cells = np.arange(N)
    wrap = lambda d: (d + N / 2.0) % N - N / 2.0
    G = np.zeros((3 * N * N, 3 * N * N))
    for c in range(3):
        idx = np.flatnonzero(col == c)
        var = sim.NOISE_GAIN[c] ** 2 / (w * w)                     # a small photosite: twice the noise
        for at in range(0, len(idx), 3000):
            i = idx[at:at + 3000]
            dx, dy = wrap(u[i][:, None] - cells[None, :]), wrap(v[i][:, None] - cells[None, :])      # (P, N)
            hy = np.zeros_like(dy)
            for r in range(s):                                      # each real pixel row lights 8/9 of its height
                hy += ndtr((dy - r / s) / sig) - ndtr((dy - (r + 8 / 9) / s) / sig)
            hy *= 9 / 8
            hx = np.zeros(dx.shape + (3,))
            for k in range(3):                                      # the stripe of light k in each real pixel
                for q in range(s):
                    hx[:, :, k] += ndtr((dx - (q + 3 * k / 9) / s) / sig) - ndtr((dx - (q + (3 * k + 2) / 9) / s) / sig)
            hx *= 9 / 2
            hx = hx * sim.XT[c][None, None, :]
            B = (hy[:, :, None, None] * hx[:, None, :, :]).reshape(len(i), -1)
            G += (B.T @ B) / var
    return G, len(u)


def base_noise(noise, mean_level=0.49):
    return (0.2 * noise) ** 2 + (noise ** 2 - (0.2 * noise) ** 2) * mean_level


def waterfill(g_eff, power, ncells):
    lo, hi = 0.0, 1e12
    total = power * 3 * ncells
    for _ in range(200):
        mu = (lo + hi) / 2
        p = np.clip(mu - 1 / g_eff, 0, None)
        lo, hi = (mu, hi) if p.sum() < total else (lo, mu)
    p = np.clip(mu - 1 / g_eff, 0, None)
    return 0.5 * float(np.sum(np.log2(1 + p * g_eff))) / ncells


def eigen(G, split):
    return np.linalg.eigh(G) if split else (np.linalg.eigvalsh(G), None)


def rates(G, N, noise, uneven, s=1, split=False, eig=None):
    """Bits a cell (all three lights) from the Gram matrix of gram()."""
    lam, V = eig or eigen(G, split)
    lam = np.clip(lam / base_noise(noise), 1e-30, None)
    ev = (uneven / s) ** 2 * MEAN_SQ
    evh = (uneven / s) ** 2 * (sim.LO ** 2 + sim.HI ** 2) / 2
    n2 = N * N
    out = dict(even=0.5 * float(np.sum(np.log2((1 + (P_EVEN + ev) * lam) / (1 + ev * lam)))) / n2,
               shaped=waterfill(lam / (1 + ev * lam), P_EVEN, n2),
               hard=waterfill(lam / (1 + evh * lam), P_HARD, n2))
    if split:
        geff = lam / (1 + ev * lam)
        ld = lambda M: 0.5 * float(np.linalg.slogdet(np.eye(len(M)) + P_EVEN * M)[1]) / np.log(2) / n2
        Vr = V.reshape(n2, 3, -1)
        luma = Vr.sum(1) / np.sqrt(3)                               # the three lights of a cell moving together
        C = np.array([[1, -1, 0], [1, 1, -2]]) / np.sqrt([[2], [6]])
        chroma = np.einsum('kc,ncv->nkv', C, Vr).reshape(2 * n2, -1)
        out['bright_only'] = ld((luma * geff) @ luma.T) * 3 / 3      # power P_EVEN in each light, all three alike: 3 P on the brightness direction
        out['bright_only'] = 0.5 * float(np.linalg.slogdet(np.eye(n2) + 3 * P_EVEN * (luma * geff) @ luma.T)[1]) / np.log(2) / n2
        out['colour_only'] = ld((chroma * geff) @ chroma.T)
    return out


# ---------------------------------------------------------------------------------------------------------------
BLURS = (0.7, 1.0, 1.3, 1.5, 2.5, 3.5)
NOISES = (0.01, 0.02)
SENSORS = {'bayer': dict(w=1.0, quad=False), 'quad': dict(w=0.5, quad=True), 'bayer2x': dict(w=0.5, quad=False)}


def poses(K, seed=5):
    rng = np.random.default_rng(seed)
    out = [(1.7, (0.31, 0.17), 1.0)]
    for _ in range(K - 1):
        out.append((float(rng.uniform(-3, 3)), (float(rng.uniform(0, 1)), float(rng.uniform(0, 1))), float(rng.uniform(0.97, 1.03))))
    return out


def work(cells, m_page, sensor, blur, kmax, N=None, uneven=0.02):
    """Ceilings for 1, 2, 4, 8 photos (up to kmax) at both noises.  cells: 375 (2 x 2 real pixels a cell), 750
    (one real pixel a cell), or '375s1' (one real pixel a cell, 375 of them: the screen as sim.py draws it)."""
    s = 2 if cells == 375 else 1
    m = m_page / 2 if cells == 750 else m_page
    N = N or (32 if cells == 750 else 24)
    out, G, n = [], 0, 0
    for k, (theta, off, scale) in enumerate(poses(kmax), 1):
        g, n1 = gram(N, m * scale, blur, s=s, theta=theta, off=off, **SENSORS[sensor])
        G, n = G + g, n + n1
        if k in (1, 2, 4, 8):
            eig = eigen(G, k == 1)                                  # the noise only scales it: once is enough
            for noise in NOISES:
                r = rates(G, N, noise, uneven, s, split=(k == 1), eig=eig)
                out.append(dict(cells=str(cells), m_page=m_page, sensor=sensor, blur=blur, photos=k, noise=noise, uneven=uneven, N=N, photosites=n, **r))
    return out


PARTS = {
    'a': [(375, 3.3, 'bayer', b, 8) for b in BLURS] + [('375s1', 3.3, 'bayer', b, 4) for b in BLURS],
    'b': [(375, 3.3, 'quad', b, 8) for b in BLURS],
    'c': [(375, 3.3, 'bayer2x', b, 1) for b in BLURS] + [(375, 2.9, sn, b, 1) for sn in ('bayer', 'quad') for b in BLURS],
    'd': [(750, 3.3, 'bayer', b, 8) for b in BLURS],
    'e': [(750, 3.3, 'quad', b, 4) for b in BLURS] + [(750, 3.3, 'bayer2x', b, 1) for b in BLURS],
    # blur 2.0 for every kind of row, added afterwards: 100 KB often falls between 1.5 and 2.5
    'f': [(375, 3.3, 'bayer', 2.0, 8), ('375s1', 3.3, 'bayer', 2.0, 4), (375, 3.3, 'quad', 2.0, 8), (375, 3.3, 'bayer2x', 2.0, 1),
          (375, 2.9, 'bayer', 2.0, 1), (375, 2.9, 'quad', 2.0, 1), (750, 3.3, 'bayer', 2.0, 8), (750, 3.3, 'quad', 2.0, 4), (750, 3.3, 'bayer2x', 2.0, 1)],
}


def calib():
    """The model against ceiling.py, and against the wave codes that really decoded (E24)."""
    import ceiling
    trial = json.load(open(os.path.join(HERE, '..', 'results', 'trial.json')))
    best = {}
    for rec in trial:
        got = [t['bytes'] for t in rec['tried'] if t['whole'] == 2]
        if got:
            best[(rec['m'], rec['blur'])] = max(best.get((rec['m'], rec['blur']), 0), max(got))
    lines = ['The photosite-by-photosite ceiling of routes.py beside ../../sim/ceiling.py (which leaves the sample grid out), and',
             'beside the bytes a wave code really returned from a pretend raw photo in E24 (../results/trial.txt).',
             'Ceilings are COMPUTED; decoded bytes are SIMULATED.  One real pixel a cell, 12 MP Bayer, noise 2%, unevenness 2%,',
             'as in E24.  Bits are per cell.  "whole picture" = 375 x 375 cells x shaped bits / 8, nothing taken off.', '',
             f"{'cam px':>6} {'blur':>5} | ceiling.py {'even':>6} {'shaped':>6} | routes.py {'even':>6} {'shaped':>6} {'hard':>6} | {'whole picture KB':>16} {'decoded':>8} {'decoded / shaped ceiling':>25}"]
    rows = []
    for m in (3.0, 3.5, 4.0):
        for blur in (1.5, 2.5, 3.5, 4.5):
            G, _ = gram(24, m, blur)
            r = rates(G, 24, 0.02, 0.02)
            c = ceiling.ceilings(m, blur, 0.02, 0.02)
            whole = PAGE * PAGE * r['shaped'] / 8000
            d = best[(m, blur)]
            rows.append(dict(m=m, blur=blur, ceiling_py_even=c['even'], ceiling_py_shaped=c['shaped'], decoded=d, ratio=d / 1000 / whole, **r))
            lines.append(f"{m:6.1f} {blur:5.1f} |            {c['even']:6.2f} {c['shaped']:6.2f} |           {r['even']:6.2f} {r['shaped']:6.2f} {r['hard']:6.2f} | {whole:16.1f} {d:8d} {d / 1000 / whole:25.3f}")
            print(lines[-1], flush=True)
    ra = np.array([r['ratio'] for r in rows])
    lines += ['', f"decoded / shaped ceiling: lowest {ra.min():.3f}, middle {np.median(ra):.3f}, highest {ra.max():.3f}"]
    # does the block size matter?
    for N in (16, 24, 32):
        G, _ = gram(N, 3.5, 1.5)
        r = rates(G, N, 0.02, 0.02)
        lines.append(f"block of {N} x {N} cells, 3.5 / 1.5: even {r['even']:.3f} shaped {r['shaped']:.3f} hard {r['hard']:.3f}")
    text = '\n'.join(lines)
    print(text)
    open(os.path.join(RESULTS, 'calib.txt'), 'w').write(text + '\n')
    json.dump(dict(rows=rows, ratio_low=float(ra.min()), ratio_mid=float(np.median(ra)), ratio_high=float(ra.max())), open(os.path.join(RESULTS, 'calib.json'), 'w'), indent=1)


if __name__ == '__main__':
    os.makedirs(RESULTS, exist_ok=True)
    which = sys.argv[1]
    if which == 'calib':
        calib()
    if which == 'grid':
        for part in sys.argv[2:]:
            out, t0 = [], time.time()
            for job in PARTS[part]:
                out += work(*job)
                print(part, job, f"{time.time() - t0:.0f} s", flush=True)
            json.dump(out, open(os.path.join(RESULTS, f'grid-{part}.json'), 'w'), indent=1)
    if which == 'table':
        import table
        table.main()
