#!/usr/bin/env python3
"""What the shown picture does not explain in real photos of screens, cut out of them and laid together, so that it can stand for the noise of a half-real photo.

    python3 -I rest.py cut KIND PHOTO SHOWN FOLDER/NAME.npz        one real pair (KIND: smooth, flow, wide, as ../pair.py has them) -> what is left over, outside the repository.  Never put into it
    python3 -I rest.py pool FOLDER                                 what there is of it, and how strong

    from rest import Pool
    e = Pool(FOLDER, 'w_').lay(H, W, rng, strength, version)       e: (H, W, 3), as Y, R - Y, B - Y, on the numbers of the file, white = 1

cut    ../pair.py lays the shown picture on the photo and undoes the photo's tone curve; ../learn.py learns the camera's kernel from four fifths of the picture; what the photo has more than the shown picture
       through that kernel is what is left over.  Two versions are kept.
         as it is   all of it
         cleaned    what goes with a further small shift, with a local change of strength and of softness is taken off (../measure.py, explained, windows of 24 pixels, never judged on the pixels it was learnt
                    from), and peaks in the spectrum that stand ten times above their surroundings (moire) are cut down to them.  So what is a fault of the fit, or of those very screens, is mostly gone;
                    and a part of what the phone itself does wrong is gone with it
lay    pieces of 128 x 128 pixels from the busy parts (the two busiest classes of ../measure.py: more than 4.5 % of fine detail in the shown brightness), drawn by lot, each turned and mirrored by lot, laid over
       each other by half with weights whose squares add up to 1, so that the strength stays.  The scale is never changed: a pixel of the real photo is a pixel of ours.  What is broader than some 60 pixels is
       taken off first, for that is tone and not noise.
strength   of the three, as the root of the mean square at the size of a cell of 4.4 pixels, less its surroundings: the measure of ../README.md, part 2.
"""
import glob, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
REAL = os.environ.get('HALFREAL') or os.path.dirname(HERE)
sys.path.insert(0, REAL)
import numpy as np                                                                    # noqa: E402
from scipy import ndimage as ndi                                                      # noqa: E402
S, BROAD, BUSY4, BUSY3 = 128, 10., .07, .045


def no_peaks(E, n=256):
    """Moire: peaks more than ten times above the middle strength of their fineness, in overlapping tiles, cut down to it."""
    H, W = E.shape[:2]; w = np.sqrt(np.outer(*[.5 - .5 * np.cos(2 * np.pi * (np.arange(n) + .5) / n)] * 2)).astype(np.float32)
    out = np.zeros((H + n, W + n, 3), np.float32); big = np.pad(E, ((n // 2, n // 2), (n // 2, n // 2), (0, 0)))
    big = np.pad(big, ((0, n), (0, n), (0, 0))); out = np.zeros_like(big)
    ring = np.minimum((np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]) * 64).astype(int), 40)
    order = np.argsort(ring, None); cuts = np.searchsorted(ring.ravel()[order], np.arange(42))
    for y in range(0, big.shape[0] - n + 1, n // 2):
        for x in range(0, big.shape[1] - n + 1, n // 2):
            q = np.s_[y:y + n, x:x + n]
            if not big[q].any():
                continue
            F = np.fft.rfft2(big[q] * w[..., None], axes=(0, 1))
            for c in range(3):
                P = np.abs(F[..., c]) ** 2; p = P.ravel()[order]
                mid = np.concatenate([np.full(b - a, np.median(p[a:b]) / .69 if b > a else 0) for a, b in zip(cuts[:-1], cuts[1:])])
                M = np.empty(P.size); M[order] = mid; M = M.reshape(P.shape)
                F[..., c] *= np.where(P > 10 * M, np.sqrt(M / np.maximum(P, 1e-30)), 1)
            out[q] += np.fft.irfft2(F, (n, n), axes=(0, 1)) * w[..., None]
    return out[n // 2:n // 2 + H, n // 2:n // 2 + W]


def cut(kind, photo, shown, out):
    import pair, measure as M, learn as Q
    lines = []; laid = out[:-4] + '-laid.npz'
    pair.make(kind, photo, shown, laid, lines.append)
    z = np.load(laid); P, X, ok = z['P'].astype(np.float32), z['X'].astype(np.float32), z['ok']; os.remove(laid)
    H, W = P.shape[:2]; yy, xx = np.ogrid[:H, :W]
    ok = ok & (yy > 20) & (xx > 20) & (yy < H - 21) & (xx < W - 21)
    A, B = M.enc(X) @ Q.TO.T, M.enc(P) @ Q.TO.T; del P, X
    act = np.sqrt(np.maximum(ndi.gaussian_filter((A[..., 0] - ndi.gaussian_filter(A[..., 0], 3)) ** 2, 8), 0))
    tile = ((yy // 128) * 7 + (xx // 128) * 3) % 5; rng = np.random.default_rng(1)
    sel = np.flatnonzero(ok & (tile != 0) & (act > np.quantile(act[ok][::17], .3)))
    K = Q.solve(Q.lesson(A, B, rng.choice(sel, min(len(sel), 200000), replace=False)))
    m = Q.through(A, K); E = (B - m) * ok[..., None]; del A, B
    e = M.explained(E, m, ok)[2]
    clean = np.zeros_like(E); clean[:e.shape[0], :e.shape[1]] = e * ndi.minimum_filter(ok, 15)[:e.shape[0], :e.shape[1], None]
    clean = no_peaks(clean)
    np.savez(out, E=E.astype(np.float16), clean=clean.astype(np.float16), ok=ok, act=act.astype(np.float16))
    c = [M.cells(q, 4.4) for q in (E, clean)]; busy = ndi.minimum_filter(ok, 9) & (act >= BUSY4)
    say = lambda q: ' '.join(f'{100 * v:.2f}' for v in np.sqrt((q[busy] ** 2).mean(0)))
    print(os.path.basename(out), [l for l in lines if l.startswith('knots')][-1], f'| busiest {busy.mean():.2f} of it | left over, % of white, Y R-Y B-Y: as it is {say(c[0])} | cleaned {say(c[1])}', flush=True)


def cellwise(e, c=4.4):
    """the strength of (H, W, 3) at the size of a cell"""
    import measure as M
    return np.sqrt((M.cells(e, c)[24:-24, 24:-24] ** 2).mean((0, 1)))


class Pool:
    def __init__(s, folder, pre):
        s.tiles = []                                                                  # (file, row, column), the busiest class first
        s.of = {}
        for f in sorted(glob.glob(f'{folder}/{pre}*.npz')):
            z = np.load(f); ok, act = z['ok'], z['act'].astype(np.float32)
            s.of[f] = {k: z[k].astype(np.float32) for k in ('E', 'clean')}
            for y in range(0, ok.shape[0] - S + 1, S // 2):
                for x in range(0, ok.shape[1] - S + 1, S // 2):
                    q = np.s_[y:y + S, x:x + S]
                    if ok[q].mean() > .95:
                        s.tiles.append((float(np.sqrt((act[q] ** 2).mean())), f, y, x))
        s.tiles = sorted((t for t in s.tiles if t[0] >= BUSY3), key=lambda t: -t[0])

    def lay(s, H, W, rng, version='E', most=400):
        """most: only so many of the busiest pieces are drawn from"""
        w = np.sin(np.pi * (np.arange(S) + .5) / S); w = np.outer(w, w)[..., None].astype(np.float32)
        out = np.zeros((H + S, W + S, 3), np.float32); T = s.tiles[:most]
        for y in range(0, H + S // 2, S // 2):
            for x in range(0, W + S // 2, S // 2):
                _, f, a, b = T[rng.integers(len(T))]
                e = s.of[f][version][a:a + S, b:b + S]
                e = e - ndi.gaussian_filter(e, (BROAD, BROAD, 0), mode='nearest')
                e = np.rot90(e, rng.integers(4))
                if rng.random() < .5:
                    e = e[:, ::-1]
                q = out[y:y + S, x:x + S]; q += (e * w)[:q.shape[0], :q.shape[1]]
        return out[S // 2:S // 2 + H, S // 2:S // 2 + W]


if __name__ == '__main__':
    if sys.argv[1] == 'cut':
        cut(*sys.argv[2:6])
    else:
        for pre in ('w_', 'm_', 'u_'):
            p = Pool(sys.argv[2], pre)
            if p.tiles:
                for v in ('E', 'clean'):
                    e = p.lay(1024, 1024, np.random.default_rng(1), v)
                    print(pre, len(p.of), 'photos,', sum(t[0] >= BUSY4 for t in p.tiles), 'pieces of the busiest kind and', sum(t[0] < BUSY4 for t in p.tiles), 'of the next |', v, 'laid together, % of white at a cell of 4.4:',
                          (100 * cellwise(e)).round(2), 'all finenesses:', (100 * e.std((0, 1))).round(2), flush=True)
