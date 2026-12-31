#!/usr/bin/env python3
"""What the camera did in one pair, and what is left over.

    python3 -I measure.py LAID.npz OUT-FOLDER          LAID.npz: made by pair.py.  Writes OUT-FOLDER/NAME.json, NAME-k.npz (kernels and spectra, numbers only) and, for the next step, NAME-e.npz
                                                       (what is left over as a picture: this one stays outside the repository)

Everything is on the numbers of the file (sRGB's curve on, white = 1), as Y, R - Y, B - Y.  Lengths are pixels of the photo, fineness in cycles a pixel.

1. Kernel: learn.py, from pixels of four fifths of the tiles.  Nothing below is judged on the pixels it was learnt from (except the spectra, which have far fewer numbers than tiles).
2. Spectra: for tiles of 128 x 128, how the photo's Y, R - Y, B - Y go together with the shown ones, summed by RING (how far from the middle of the photo, with the direction outwards and the one
   across kept apart) and by KIND (how busy and how bright the shown picture is there).
3. What is left over, at the size of a cell: the mean over a cell of 4.4 or 6.5 pixels, less the mean of its surroundings (a bell of twice the cell).  Taken apart in this order:
     shift      what goes with the slopes of the picture, in bell windows of 24 pixels: the picture lies a little off there, or red and blue lie beside green
     strength   what goes with the picture's own detail: the phone made it stronger or weaker in that place
     softness   what goes with its curvature: it is softer or sharper in that place
   each learnt on every second block of 8 x 8 pixels and judged on the others, so that nothing is explained by chance;
     moire      peaks in the spectrum of tiles of 256 x 256: where there is more than ten times the middle strength of that fineness
     rest       all else
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
import lay as L, learn as Q
CELLS = (4.4, 6.5)
RINGS = np.array([0, 300, 500, 700, 900, 1100, 1300, 1600, 2600])                     # pixels of the photo from its middle
T, NF2, NF1 = 128, 17, 33
FOCAL = dict(wide=1586.)
enc = lambda v: L.number(np.clip(v, 0, 1)).astype(np.float32)
pairs = [(i, j) for i in range(6) for j in range(i, 6)]


def cellwise(f2, c):
    """Mean over a cell less its surroundings, as a function of the squared fineness parts (fy, fx)."""
    fy, fx = f2
    return np.sinc(c * fy) * np.sinc(c * fx) - np.exp(-2 * np.pi ** 2 * (2 * c) ** 2 * (fy ** 2 + fx ** 2))


def cells(a, c):
    from scipy import fft
    H, W = a.shape[:2]
    n = [fft.next_fast_len(q + 64, True) for q in (H, W)]
    F = cellwise((np.fft.fftfreq(n[0])[:, None], np.fft.rfftfreq(n[1])[None]), c).astype(np.float32)
    return np.stack([fft.irfft2(fft.rfft2(a[..., k], n) * F, n)[:H, :W] for k in range(a.shape[-1])], -1)


def explained(E, M, ok, width=24, B=8):
    """Local fits, learnt on every second block, used on the others.  -> what is left after shift, + strength, + softness.  E: left over (H, W, 3); M: what the kernel makes (H, W, 3)."""
    H, W = [q // B * B for q in E.shape[:2]]
    E, M, ok = E[:H, :W], M[:H, :W], ok[:H, :W].astype(np.float32)
    y = M[..., 0]
    fine = lambda a: a - ndi.gaussian_filter(a, 6)
    gy, gx = np.gradient(y)
    base = [gy, gx, fine(y)]
    lap = ndi.gaussian_laplace(y, .8)
    by, bx = np.mgrid[:H // B, :W // B]
    half = ((by + bx) % 2).astype(np.float64)
    g = lambda q: ndi.gaussian_filter(q, width / B, mode='nearest')
    out = [np.empty_like(E) for _ in range(3)]
    for c in range(3):
        F = base + [lap] if c == 0 else base + [fine(M[..., c]), lap]
        n = len(F)
        G = np.empty((n, n) + by.shape); R = np.empty((n,) + by.shape)
        for i in range(n):
            for j in range(i, n):
                G[i, j] = G[j, i] = L.blocks(F[i] * F[j] * ok)
            R[i] = L.blocks(F[i] * E[..., c] * ok)
        mean = np.array([G[i, i].mean() for i in range(n)])
        use = [np.zeros((n, H, W), np.float32) for _ in range(3)]
        for h in (0, 1):                                                              # learnt where half == h, used where it is not
            m = half == h
            GG = np.stack([[g(G[i, j] * m) for j in range(n)] for i in range(n)])
            RR = np.stack([g(R[i] * m) for i in range(n)])
            for s, k in enumerate((2, n - 1, n)):
                A = GG[:k, :k].transpose(2, 3, 0, 1) + .02 * np.diag(mean[:k])
                x = np.linalg.solve(A, RR[:k].transpose(1, 2, 0)[..., None])[..., 0]
                for i in range(k):
                    v = np.where(m, 0, x[..., i]).astype(np.float32)
                    use[s][i] += np.repeat(np.repeat(v, B, 0), B, 1)
        for s in range(3):
            out[s][..., c] = E[..., c] - sum(u * f for u, f in zip(use[s], F))
    return out


def peaks(E, ok, act, edges, c, S=256):
    """Tiles of S x S: how much of what is left at the size of a cell lies in peaks.  -> by busy fifth: (all, in peaks) mean squares for each of the three, and the number of tiles."""
    H, W = E.shape[:2]
    w = np.outer(np.hanning(S), np.hanning(S)).astype(np.float32)
    fy, fx = np.fft.fftfreq(S)[:, None], np.fft.rfftfreq(S)[None]
    fr = np.hypot(fy, fx)
    F2 = cellwise((fy, fx), c) ** 2 * np.where((fx == 0) | (fx == .5), 1, 2)
    ring = np.minimum((fr * 64).astype(int), 40)
    order = np.argsort(ring, None); cuts = np.searchsorted(ring.ravel()[order], np.arange(42))
    out, n = np.zeros((5, 2, 3)), np.zeros(5)
    for y in range(0, H - S + 1, S // 2):
        for x in range(0, W - S + 1, S // 2):
            q = np.s_[y:y + S, x:x + S]
            if ok[q].mean() < .97:
                continue
            k = min(4, int(np.searchsorted(edges, np.sqrt((act[q] ** 2).mean()))))
            n[k] += 1
            for c_ in range(3):
                P = np.abs(np.fft.rfft2(E[q][..., c_] * w)) ** 2 / (S * S * (w ** 2).mean() * S * S)
                p = P.ravel()[order]
                mid = np.concatenate([np.full(b - a, np.median(p[a:b]) / .69 if b > a else 0) for a, b in zip(cuts[:-1], cuts[1:])])
                M = np.empty(P.size); M[order] = mid; M = M.reshape(P.shape)
                out[k, 0, c_] += (P * F2).sum(); out[k, 1, c_] += (np.where(P > 10 * M, P - M, 0) * F2).sum()
    return out, n


def spectra(A, B, ok, act, light, edges, where, full, colour, step=64):
    """-> rings (ring, out f, across f, 21) and kinds (5 busy, 3 bright, f, 21): sums of the products of the six (shown 3, photo 3); and how many tiles."""
    H, W = A.shape[:2]
    w = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
    fy, fx = [a.ravel() for a in np.meshgrid(np.fft.fftfreq(T), np.fft.rfftfreq(T), indexing='ij')]
    f1 = np.round(np.hypot(fy, fx) * (NF1 - 1) * 2).astype(int); in1 = f1 < NF1
    r_ = np.zeros((len(RINGS) - 1, NF2 * NF2, 21), complex); k_ = np.zeros((5, 3, NF1, 21), complex)
    c_, nc = np.zeros((5, NF1, 21), complex), np.zeros(5)
    good = np.zeros(2)
    nr, nk = np.zeros(len(RINGS) - 1), np.zeros((5, 3)); far = np.zeros(len(RINGS) - 1)
    for y in range(0, H - T + 1, step):
        for x in range(0, W - T + 1, step):
            q = np.s_[y:y + T, x:x + T]
            share = ok[q].mean()                                                      # burnt-out places were filled with what the kernel makes (B below): up to a fifth of a tile
            if share < .8:
                continue
            Z = np.concatenate([A[q], B[q]], -1)
            Z = np.fft.rfft2(((Z - Z.mean((0, 1))) * w[..., None]).transpose(2, 0, 1)).reshape(6, -1)
            S = np.stack([Z[i] * np.conj(Z[j]) for i, j in pairs], -1)
            dy, dx = y + T / 2 + where[0] - full[0] / 2, x + T / 2 + where[1] - full[1] / 2
            r = np.hypot(dy, dx); k = np.searchsorted(RINGS, r, side='right') - 1
            uy, ux = (dy / r, dx / r) if r > 1 else (0., 1.)
            o, a = np.abs(fy * uy + fx * ux), np.abs(-fy * ux + fx * uy)
            j = np.round(o * 32).astype(int) * NF2 + np.round(a * 32).astype(int)
            m = (o < .5) & (a < .5)
            b, l = min(4, int(np.searchsorted(edges, np.sqrt((act[q] ** 2).mean())))), int(np.searchsorted([.3, .6], light[q].mean()))
            h = min(4, int(np.searchsorted(COLOUR, np.sqrt((colour[q] ** 2).mean()))))
            nc[h] += 1
            for p in range(21):
                c_[h, :, p] += np.bincount(f1[in1], S[in1, p].real, NF1) + 1j * np.bincount(f1[in1], S[in1, p].imag, NF1)
                r_[k, :, p] += np.bincount(j[m], S[m, p].real, NF2 * NF2) + 1j * np.bincount(j[m], S[m, p].imag, NF2 * NF2)
                k_[b, l, :, p] += np.bincount(f1[in1], S[in1, p].real, NF1) + 1j * np.bincount(f1[in1], S[in1, p].imag, NF1)
            nr[k] += 1; far[k] += r; nk[b, l] += 1; good[0] += share; good[1] += 1
    return r_.reshape(-1, NF2, NF2, 21), nr, far / np.maximum(nr, 1), k_, nk, c_, nc, good[0] / max(good[1], 1)


BUSY = np.array([.01, .025, .045, .07])                                               # detail of the shown brightness finer than 3 pixels, root mean square, on the numbers
COLOUR = np.array([.004, .008, .015, .03])                                            # the same of the shown colour, both differences together, finer than 5 pixels


def main(path, folder):
    t = time.time()
    z = np.load(path)
    name = os.path.basename(path)[:-4]
    P, X = z['P'].astype(np.float32), z['X'].astype(np.float32)
    H, W = P.shape[:2]
    yy, xx = np.ogrid[:H, :W]
    ok = z['ok'] & (yy > 20) & (xx > 20) & (yy < H - 21) & (xx < W - 21)
    A, B = enc(X) @ Q.TO.T, enc(P) @ Q.TO.T
    act = np.sqrt(np.maximum(ndi.gaussian_filter((A[..., 0] - ndi.gaussian_filter(A[..., 0], 3)) ** 2, 8), 0))
    colour = np.sqrt(np.maximum(sum(ndi.gaussian_filter((A[..., c] - ndi.gaussian_filter(A[..., c], 5)) ** 2, 8) for c in (1, 2)), 0))
    tile = ((yy // 128) * 7 + (xx // 128) * 3) % 5
    rng = np.random.default_rng(1)
    can = ok & (tile != 0)
    sel = np.flatnonzero(can & (act > np.quantile(act[ok][::17], .3)))
    sel = rng.choice(sel, min(len(sel), 200000), replace=False)
    K = Q.solve(Q.lesson(A, B, sel))
    k = Q.table(K)
    M = Q.through(A, K)
    E = (B - M) * ok[..., None]
    test = ok & (tile == 0)
    near = ndi.minimum_filter(ok, 15)
    out = dict(name=name, kind=str(z['kind']), size=[H, W], usable=float(ok.mean()), mix_left=float(z['left']), busy=[float(q) for q in np.quantile(act[ok][::17], [.1, .5, .9])])
    fs = (.05, .08, .1, .125, .15, .2, .25, .3)
    out['kernel'] = dict(dc=k.sum((-1, -2)).round(3).tolist(), sigma=[[round(float(v), 3) for v in Q.sigma(k[i, i])] for i in range(3)],
                         through=[[round(Q.wave(k[i, i], f), 3) for f in (.02,) + fs] for i in range(3)])
    # what is left over
    lefts = [E] + [np.pad(e * near[:e.shape[0], :e.shape[1], None], ((0, H - e.shape[0]), (0, W - e.shape[1]), (0, 0))) for e in explained(E, M, ok)]
    judge = ndi.minimum_filter(test, 9)
    out['left'] = {}
    for c in CELLS:
        q = ndi.minimum_filter(ok, int(2 * c)) & judge
        rows = []
        Fm = cells(M, c)
        F = [cells(e, c) for e in lefts]
        pk, n = peaks(lefts[3], ok, act, BUSY, c)
        b = np.digitize(act, BUSY)
        for i in range(5):
            m = q & (b == i)
            if m.sum() < 3000:
                rows.append(None); continue
            v = [float(a) for a in np.sqrt((Fm[m] ** 2).mean(0))]
            rows.append(dict(pixels=int(m.sum()), detail=v, left=[[float(a) for a in np.sqrt((f[m] ** 2).mean(0))] for f in F], tiles=int(n[i]), peaks=(pk[i, 1] / np.maximum(pk[i, 0], 1e-30)).tolist(),
                             light=float(A[..., 0][m].mean())))
        out['left'][str(c)] = rows
        b, rows = np.digitize(colour, COLOUR), []
        for i in range(5):                                                            # the same, sorted by how strong the shown colour's detail is
            m = q & (b == i)
            rows.append(None if m.sum() < 3000 else dict(pixels=int(m.sum()), detail=[float(a) for a in np.sqrt((Fm[m] ** 2).mean(0))], left=[[float(a) for a in np.sqrt((f[m] ** 2).mean(0))] for f in F]))
        out.setdefault('left_by_colour', {})[str(c)] = rows
    S = spectra(A, np.where(ok[..., None], B, M), ok, act, A[..., 0], BUSY, z['where'], z['full'], colour)
    out['tiles'] = dict(ring=S[1].tolist(), far=S[2].tolist(), kind=S[4].tolist(), colour=S[6].tolist(), good=float(S[7]))
    out['seconds'] = round(time.time() - t)
    json.dump(out, open(f'{folder}/{name}.json', 'w'))
    np.savez_compressed(f'{folder}/{name}-k.npz', K=K, ring=S[0].astype(np.complex64), nring=S[1], far=S[2], kind=S[3].astype(np.complex64), nkind=S[4], colour=S[5].astype(np.complex64), ncolour=S[6], good=S[7], at=z['at'], to=z['to'], M=z['M'], o=z['o'])
    if name[:2] in ('m_', 'w_') and 'iphone' in name:                                                      # for twice.py: what is left over in brightness and red, with the place of every eighth pixel in the shown picture
        np.savez(f'{folder}/{name}-e.npz', E=E.astype(np.float16), M=M[..., 0].astype(np.float16), ok=ok, d=z['d'], where=z['where'], base=z['base'])
    show(out)


def show(o):
    p = lambda v: ' '.join(f'{100 * a:5.2f}' for a in v)
    print(f"{o['name']} ({o['kind']}): usable {o['usable']:.2f}, busy {p(o['busy'])}, {o['seconds']} s")
    print('   sigma (height) of Y, R-Y, B-Y:', '  '.join(f'{s:.2f} ({h:.2f})' for s, h in o['kernel']['sigma']))
    for c, rows in o['left'].items():
        print(f'   left over at a cell of {c}, % of white: detail Y RY BY | all | after shift | + strength | + softness | peaks, % of what is left then')
        for i, r in enumerate(rows):
            if r:
                print(f"     busy {i}: {p(r['detail'])} | " + ' | '.join(p(v) for v in r['left']) + ' | ' + ' '.join(f'{100 * v:3.0f}' for v in r['peaks']) + f"   ({r['pixels'] // 1000}k, {r['tiles']} tiles)", flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:3])
