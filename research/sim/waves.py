"""Data written as waves instead of cells, through the same pretend screen and camera.  SIMULATION ONLY.

Why.  ceiling.py says a blurred photo holds several times what the cell-by-cell reader gets from it.  The classic
way to collect that (it is how DSL modems work on bad telephone lines) is to stop writing the data into cells at
all.  Write it into waves: every ripple a grid of cells can show, each with its own height and position, all added
up into one picture.  Blur does not smear one wave into another.  It only makes each one fainter, by an amount the
reader can learn, and the fine waves that blur wipes out are simply not used.

What this script does.  A picture N x N cells is made as a sum of waves up to a chosen fineness (`fc`, in ripples
per cell: 0.5 is the finest a grid can show), each colour by itself, with a bell-curve spread of brightness about
mid grey that is clipped at black and white.  A margin of `G` cells all round repeats the far side, so that blur
at the edges brings in what the waves expect.  sim.photo photographs it as a raw Bayer photo.  The reader averages
the photo over each cell, takes the picture apart into waves again, and learns from the photo how strongly each
colour of the camera saw each wave of each colour of the screen (a short pattern of 9 x 9 cells for each pair of
colours, fitted to the whole picture - a real reader would fit it to known waves).  What is left over after that
is counted as noise, whatever it really is (sensor noise, clipping, the screen's unevenness, detail folded back).
The bits a wave carries follow from its strength over that noise:  log2 det(I + P H' R^-1 H) for each wave and its
mirror image together, added up over waves.

That figure is what a code could carry if it wrote a bell-curve signal on each wave.  A real code writes steps and
pays for it; `gap` (in dB) says how much strength to take off for that before counting.  The KB figures use the
folder's usual 8% for marks and 85% for the code on top, so they can be set beside sim375.py's.

    python3 waves.py one
    python3 waves.py main      -> results/waves.txt, waves.json
"""
import json, os, sys
import numpy as np
from scipy import ndimage as ndi
import sim

RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
SIDE, OVERHEAD, CODE = 375, 0.08, 0.85


def kb(bits, margin=0):
    """KB for a picture SIDE cells wide of which `margin` cells all round are the repeated edge."""
    return (SIDE - 2 * margin) ** 2 * (1 - OVERHEAD) * bits * CODE / 8 / 1000


def make(N, fc, rng, power=None):
    """Random waves up to fc ripples a cell: (N, N, 3) with mean 0 and variance 1 in each colour, and the waves
    X (N, N, 3) complex that made it.  power(fr) gives the relative strength of a wave of fineness fr."""
    f = np.fft.fftfreq(N)
    fr = np.hypot(*np.meshgrid(f, f, indexing='ij'))
    P = ((fr <= fc) & (fr > 0)).astype(float) if power is None else power(fr) * (fr > 0)
    s = np.empty((N, N, 3))
    X = np.empty((N, N, 3), complex)
    for c in range(3):
        white = np.fft.fft2(rng.normal(size=(N, N)))
        Xc = white * np.sqrt(P)
        sc = np.fft.ifft2(Xc).real
        k = sc.std()
        s[:, :, c], X[:, :, c] = sc / k, Xc / k
    return s, X, P


def cells_seen(rgb, geo, N, G, m):
    """The photo averaged over each cell: (N, N, 3) for the N x N cells inside the margin."""
    box = max(1, int(round(m)))
    sm = np.stack([ndi.uniform_filter(rgb[:, :, c], box, mode='nearest') for c in range(3)], -1)
    ci, cj = np.mgrid[0:N, 0:N]
    r, c = sim.to_camera(geo, cj + G + 0.5, ci + G + 0.5)
    return np.stack([ndi.map_coordinates(sm[:, :, p], np.stack([r, c]), order=1, mode='nearest') for p in range(3)], -1)


def learn(Y, X, used, R=4):
    """Fit, for each camera colour, a pattern of (2R+1)^2 cells for each screen colour, from the used waves.
    Returns H (N, N, 3, 3): how strongly camera colour i sees a wave of screen colour j."""
    N = Y.shape[0]
    f = np.fft.fftfreq(N)
    fy, fx = np.meshgrid(f, f, indexing='ij')
    idx = np.flatnonzero(used.ravel())
    d = [(a, b) for a in range(-R, R + 1) for b in range(-R, R + 1)]
    E = np.stack([np.exp(-2j * np.pi * (fy.ravel()[idx] * a + fx.ravel()[idx] * b)) for a, b in d], 1)      # (n, taps)
    A = np.concatenate([E * X[:, :, j].ravel()[idx, None] for j in range(3)], 1)                           # (n, 3 taps)
    Eall = np.stack([np.exp(-2j * np.pi * (fy.ravel() * a + fx.ravel() * b)) for a, b in d], 1)
    H = np.empty((N * N, 3, 3), complex)
    AhA = A.conj().T @ A + 1e-6 * len(idx) * np.eye(A.shape[1])
    for i in range(3):
        h = np.linalg.solve(AhA, A.conj().T @ Y[:, :, i].ravel()[idx]).real          # the pattern is real
        for j in range(3):
            H[:, i, j] = Eall @ h[j * len(d):(j + 1) * len(d)]
    return H.reshape(N, N, 3, 3)


def run(m, blur, noise, uneven=0.0, fc=0.3, clip=2.5, N=128, G=6, seed=1, gap_db=0.0, power=None, detail=False):
    rng = np.random.default_rng(seed)
    s, X, P = make(N, fc, rng, power)
    span, mid = sim.HI - sim.LO, (sim.HI + sim.LO) / 2
    sigma = span / (2 * clip)
    lev = np.clip(mid + sigma * s, sim.LO, sim.HI)
    clipped = float(np.mean((mid + sigma * s < sim.LO) | (mid + sigma * s > sim.HI)))
    big = np.pad(lev, ((G, G), (G, G), (0, 0)), mode='wrap')
    shown = big * (1 + rng.normal(0, uneven, big.shape)) if uneven else big
    raw, masks, geo = sim.photo(shown, m, blur, noise, rng)
    rgb = sim.demosaic(raw, masks)
    y = cells_seen(rgb, geo, N, G, m)
    Y = np.fft.fft2(y - y.mean((0, 1)), axes=(0, 1))
    Xs = X * sigma                                                 # the waves as shown, in light
    used = P > 0
    H = learn(Y, Xs, used)
    resid = Y - np.einsum('abij,abj->abi', H, Xs)
    # the noise at each wave: what is left over, averaged over waves of about the same fineness
    f = np.fft.fftfreq(N)
    fy, fx = np.meshgrid(f, f, indexing='ij')
    Rn = np.stack([ndi.uniform_filter(np.abs(resid[:, :, i]) ** 2, 9, mode='wrap') for i in range(3)], -1)
    Pm = sigma ** 2 * N ** 4 * P / P.sum()                         # the strength a wave is shown with, on average
    gap = 10 ** (-gap_db / 10)
    A = np.einsum('abki,abk,abkj->abij', H.conj(), 1 / Rn, H)      # H' R^-1 H
    det = np.linalg.det(np.eye(3)[None, None] + gap * Pm[:, :, None, None] * A).real
    bits = np.where(used, 0.5 * np.log2(np.clip(det, 1, None)), 0.0)    # half: a wave and its mirror image are one
    out = dict(m=m, blur=blur, noise=noise, uneven=uneven, fc=fc, clip=clip, clipped=clipped, bits=float(bits.sum() / (N * N)),
               waves_used=float(used.mean()), kb=kb(float(bits.sum() / (N * N)), margin=G))
    if detail:
        out['bits_by_wave'], out['H'], out['Rn'], out['Pm'] = bits, H, Rn, Pm
    return out


if __name__ == '__main__':
    which = sys.argv[1]
    if which == 'one':
        for fc in (0.15, 0.2, 0.25, 0.3, 0.4, 0.5):
            for clip in (2.0, 2.5):
                r = run(3.5, 3.5, 0.02, 0.02, fc=fc, clip=clip)
                print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    if which == 'main':
        from multiprocessing import Pool
        cases = [(m, blur, un) for un in (0.0, 0.02) for m in (3.0, 3.5, 4.0, 4.5) for blur in (1.5, 2.5, 3.5, 4.5, 6.0)]
        jobs = [(m, blur, 0.02, un, fc, clip) for (m, blur, un) in cases for fc in (0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.71) for clip in (2.0, 2.5)]
        with Pool(4) as p:
            res = p.starmap(run, jobs, chunksize=2)
        res2 = p = None
        with Pool(4) as p:
            res2 = p.starmap(run, [j + (128, 6, 1, 2.0) for j in jobs], chunksize=2)
        lines = ['Data written as waves, through the pretend screen and camera of sim.py (raw Bayer photo, noise 2% in a photosite,',
                 'cells one screen pixel wide drawn exactly, the reader knows where the cells are).  SIMULATION ONLY.',
                 'Bits are per cell, all colours.  "as steps" takes 2 dB of strength off every wave first, for a real code that writes',
                 'steps and not a bell curve.  KB: a picture 375 cells wide with a margin of 6, 8% for marks, a code that keeps 85%.',
                 'fc is the finest wave used (ripples per cell), clip is how many spreads of the brightness fit between grey and white.', '',
                 f"{'uneven':>6} {'cam px':>6} {'blur':>5} | {'bits':>5} {'KB':>4} {'fc':>5} {'clip':>4} | as steps: {'bits':>5} {'KB':>4} {'fc':>5} {'clip':>4}"]
        out = []
        for (m, blur, un) in cases:
            a = max((r for r in res if (r['m'], r['blur'], r['uneven']) == (m, blur, un)), key=lambda r: r['bits'])
            b = max((r for r in res2 if (r['m'], r['blur'], r['uneven']) == (m, blur, un)), key=lambda r: r['bits'])
            out.append(dict(best=a, best_as_steps=b))
            lines.append(f"{un:6.2f} {m:6.1f} {blur:5.1f} | {a['bits']:5.2f} {a['kb']:4.0f} {a['fc']:5.2f} {a['clip']:4.1f} |           {b['bits']:5.2f} {b['kb']:4.0f} {b['fc']:5.2f} {b['clip']:4.1f}")
        text = '\n'.join(lines)
        print(text)
        open(os.path.join(RESULTS, 'waves.txt'), 'w').write(text + '\n')
        json.dump(dict(all=res, all_as_steps=res2, best=out), open(os.path.join(RESULTS, 'waves.json'), 'w'), indent=1)
