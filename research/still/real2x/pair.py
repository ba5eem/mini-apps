#!/usr/bin/env python3
"""Compares two photos of the same thing, one taken at 1x and one with the 2x button, by the same phone.

    python3 -I pair.py OUT.jsonl 1x.jpg 2x.jpg [1x.jpg 2x.jpg ...]
    python3 -I pair.py --table OUT.jsonl
    python3 -I pair.py --test photo.jpg          tries the method on pairs made from one photo with a known difference

The second photo is laid over the first: turned, scaled and shifted, then shifted again square by square.  In every
square of 192 pixels the detail of the two is compared at each fineness.  What the subject has cancels out, so what is
left is the difference between the cameras: contrast at 2x divided by contrast at 1x.  If both are blurred by a
Gaussian and sharpened alike, ln(that) = -2 pi^2 f^2 (s2^2 - s1^2), which gives the difference of the squared blurs.
All finenesses and blurs are in pixels of each photo itself (the change of scale is worked out and taken away).
AGREE=0.6 in the environment lets squares in that agree less than the usual 0.85 (for grass that moved).
'agree' is how far the two photos show the same detail, 1 at best: noise, movement or a different side of a pebble lower it.
"""
import hashlib, json, os, sys
import numpy as np
from scipy import ndimage as nd

F = np.array([.03, .04, .05, .06, .076, .09, .11, .13, .15, .175, .20, .225, .25, .30, .35, .40])


def load(p):
    from PIL import Image, ImageOps
    g = np.asarray(ImageOps.exif_transpose(Image.open(p)).convert('L')).astype(np.float32) / 255
    return np.where(g < .04045, g / 12.92, ((g + .055) / 1.055) ** 2.4).astype(np.float32)


def shift(a, b, top=None):
    """How far b must move to lie on a, to a fraction of a pixel, and how clear the answer is."""
    A, B = np.fft.rfft2(a), np.fft.rfft2(b)
    X = A * np.conj(B); X /= np.abs(X) ** .7 + 1e-9
    c = np.fft.irfft2(X, a.shape)
    if top:
        m = np.zeros(c.shape, bool); m[:top + 1, :top + 1] = m[:top + 1, -top:] = m[-top:, :top + 1] = m[-top:, -top:] = True
        c = np.where(m, c, c.min())
    i = np.unravel_index(c.argmax(), c.shape); d = []
    for k in (0, 1):
        n = c.shape[k]
        v = [c[tuple((i[j] + (q if j == k else 0)) % c.shape[j] for j in (0, 1))] for q in (-1, 0, 1)]
        den = v[0] - 2 * v[1] + v[2]; e = 0 if den == 0 else .5 * (v[0] - v[2]) / den
        x = i[k] + e; d.append(x - n if x > n / 2 else x)
    return np.array(d), float((c.max() - c.mean()) / c.std())


def tidy(a):
    a = np.log(np.maximum(a, 0) + .02); return a - nd.gaussian_filter(a, 12)


def lay(a, b):
    """The map from places in a to places in b, as a 3 x 2 matrix: (y, x) in b = [y, x, 1] of a times it."""
    k = 8; sa, sb = (tidy(nd.zoom(nd.gaussian_filter(q, 3), 1 / k, order=1)) for q in (a, b))
    n = (max(sa.shape + sb.shape) + 63) // 64 * 64; w = lambda s: np.hanning(s[0])[:, None] * np.hanning(s[1])[None]
    pa = np.zeros((n, n), np.float32); pa[:sa.shape[0], :sa.shape[1]] = sa * w(sa.shape)
    best = (-1,)
    ca, cb = np.array(sa.shape) / 2, np.array(sb.shape) / 2
    def attempt(s, r):
        nonlocal best
        M = s * np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])            # b place = M (a place - ca) + cb
        t = nd.affine_transform(sb * w(sb.shape), M, cb - M @ ca, sa.shape, order=1)
        q = np.zeros((n, n), np.float32); q[:sa.shape[0], :sa.shape[1]] = t
        d, v = shift(pa, q)
        if v > best[0]:
            best = (v, s, r, M, d)
    for s in np.exp(np.arange(-.8, 1.01, .05)):
        for r in np.radians(np.arange(-8, 8.1, 2)):
            attempt(s, r)
    _, s0, r0 = best[:3]
    for s in s0 * np.exp(np.arange(-.04, .041, .01)):
        for r in r0 + np.radians(np.arange(-1.5, 1.6, .5)):
            attempt(s, r)
    v, _, _, M, d = best
    P = np.vstack([M.T, (cb - M @ (ca + d)) * k + (k - 1) / 2 - M @ np.full(2, (k - 1) / 2)])      # rows: y, x, 1
    for size, most in ((256, 60), (192, 24), (192, 12)):                                             # match squares, fit, twice more
        U, V = [], []
        for y in range(0, a.shape[0] - size, size):
            for x in range(0, a.shape[1] - size, size):
                q = cut(b, P, y, x, size)
                if q is None:
                    continue
                A = tidy(a[y:y + size, x:x + size]); w2 = np.hanning(size)[:, None] * np.hanning(size)[None]
                if A.std() < .05:
                    continue
                d, c = shift(A * w2, tidy(q) * w2, most)
                if c > 8:
                    m = np.array([y + size / 2, x + size / 2, 1.]); U.append(m); V.append((m - [d[0], d[1], 0]) @ P)
        U, V = np.array(U), np.array(V)
        if len(U) < 8:
            return None, v
        keep = np.ones(len(U), bool)
        for _ in range(8):
            Q = np.linalg.lstsq(U[keep], V[keep], rcond=None)[0]; e = np.hypot(*(U @ Q - V).T); keep = e < max(2.5 * np.median(e), 1.0)
        P = Q
    return P, v


def cut(b, P, y, x, size, d=(0, 0), order=1):
    c = np.array([[y, x, 1.], [y + size, x, 1.], [y, x + size, 1.], [y + size, x + size, 1.]]) - [d[0], d[1], 0]
    e = c @ P
    if e.min() < 8 or e[:, 0].max() > b.shape[0] - 8 or e[:, 1].max() > b.shape[1] - 8:
        return None
    lo = np.floor(e.min(0)).astype(int) - 7; hi = np.ceil(e.max(0)).astype(int) + 8; lo = np.maximum(lo, 0)
    return nd.affine_transform(b[lo[0]:hi[0], lo[1]:hi[1]], P[:2].T, (np.array([y - d[0], x - d[1], 1.]) @ P) - lo, (size, size), order=order)


def compare(a, b, agree=.85):
    P, v = lay(a, b)
    if P is None:
        return None
    s = float(np.sqrt(abs(np.linalg.det(P[:2]))))                         # pixels of b to a pixel of a
    soft = .6 if s > 1.2 else 0                                           # b has finer pixels: soften it by a known amount first, or its finest detail folds over
    if soft:
        b = nd.gaussian_filter(b, soft * s)
    T = 96 if s > 1.6 else 192                                            # from the same place the two share a quarter of the first photo only: smaller squares
    w = np.hanning(T)[:, None] * np.hanning(T)[None]
    r = np.hypot(np.fft.fftfreq(T)[:, None], np.fft.rfftfreq(T)[None]); band = [(r >= f * .9) & (r < f * 1.1) for f in F]
    R = []
    for y in range(0, a.shape[0] - T, T if T > 96 else 48):
        for x in range(0, a.shape[1] - T, T if T > 96 else 48):
            A = a[y:y + T, x:x + T]
            if (A > .93).mean() > .01 or A.std() < .01:
                continue
            d = np.zeros(2); B = None
            for most in (16, 4, 4):
                B = cut(b, P, y, x, T, d)
                if B is None:
                    break
                e, c = shift((A - A.mean()) * w, (B - B.mean()) * w, most); d = d + e
            if B is None or (B > .93).mean() > .01:
                continue
            B = cut(b, P, y, x, T, d, 5)
            if B is None:
                continue
            fa, fb = np.fft.rfft2((A - A.mean()) * w), np.fft.rfft2((B - B.mean()) * w)
            R.append([[(np.abs(fa[q]) ** 2).mean(), (np.abs(fb[q]) ** 2).mean(), (fa[q] * np.conj(fb[q])).mean()] for q in band])
    R = np.array(R); same = np.abs(R[:, :, 2]) / np.sqrt(R[:, :, 0].real * R[:, :, 1].real)
    good = same[:, 1:6].mean(1) > agree
    if good.sum() < 6:
        return dict(scale=s, squares=len(R), used=int(good.sum()))
    G = R[good]
    fine = np.log(G[:, 7:9, 0].real).mean(1) - np.log(G[:, :3, 0].real).mean(1) + np.log(G[:, 7:9, 1].real).mean(1) - np.log(G[:, :3, 1].real).mean(1)
    out = dict(scale=s, squares=len(R), used=int(good.sum()))
    for name, pick in (('all', np.ones(len(G), bool)), ('sharpest', fine >= np.quantile(fine, .75))):      # sharpest quarter, judged by both photos
        g = G[pick] / (G[pick][:, 1:4, 0].real.mean(1)[:, None, None])                                      # each square counts the same
        p1, p2, x = g[:, :, 0].real.mean(0), g[:, :, 1].real.mean(0), np.abs(g[:, :, 2].mean(0))
        undo = np.exp(2 * np.pi ** 2 * soft ** 2 * F ** 2); ratio = np.sqrt(p2 / p1) * undo; ratio = ratio / ratio[:3].mean(); lower = x / p1 * undo; lower = lower / lower[:3].mean()
        # the exponent, from 0.05 to 0.2 cycles a pixel: ln ratio = -2 pi^2 f^2 K,  K = (s2/scale)^2 - s1^2
        u = (F >= .05) & (F <= .2); K = -np.polyfit(F[u] ** 2, np.log(ratio[u]), 1)[0] / (2 * np.pi ** 2); L = -np.polyfit(F[u] ** 2, np.log(lower[u]), 1)[0] / (2 * np.pi ** 2)
        out[name] = dict(ratio=[round(float(q), 3) for q in ratio], agree=[round(float(q), 3) for q in x / np.sqrt(p1 * p2)], K=round(float(K), 3), K_shared=round(float(L), 3))
    return out


def table(path):
    R = [json.loads(l) for l in open(path)]; ok = [r for r in R if 'sharpest' in r]
    print(f'MEASURED from real photos: {len(R)} pairs, {len(ok)} laid over each other well enough.\n')
    print('contrast at 2x divided by contrast at 1x, at each fineness in cycles a pixel of the 1x photo (middle pair; 1 at the coarse end)')
    print(' ' * 34 + ' '.join(f'{f:5.3f}' for f in F))
    for w in ('all', 'sharpest'):
        for q, n in ((50, 'middle'), (10, 'lowest tenth'), (90, 'highest tenth')):
            print(f'{w + " squares":18s} {n:14s} ' + ' '.join(f'{v:5.2f}' for v in np.percentile([r[w]['ratio'] for r in ok], q, axis=0)))
        print(f'{"":18s} {"agree":14s} ' + ' '.join(f'{v:5.2f}' for v in np.median([r[w]['agree'] for r in ok], axis=0)))
    print("\nK = (blur at 2x, in pixels of the 1x photo)^2 - (blur at 1x)^2, each pair.  'scale' is pixels of the 2x photo to a pixel of the 1x one.")
    for r in ok:
        print(f"  {r['id'][0]} {r['id'][1]}  scale {r['scale']:.3f}  squares {r['used']:4d}  K all {r['all']['K']:+.2f}  sharpest quarter {r['sharpest']['K']:+.2f}  (from shared detail only {r['sharpest']['K_shared']:+.2f})")
    near = [r for r in ok if r['scale'] > 1.6]
    if near:
        print('\nSo, from the same place, blur at 2x divided by blur at 1x, each in its own pixels, and set right for the little the camera enlarged besides (COMPUTED from K):')
        for s1 in (.5, .6, .7, .8, 1.0):
            v = [2 * np.sqrt(max(0, 1 + r[w]['K'] / s1 ** 2)) for r in near for w in ('all', 'sharpest')]
            print(f'  if the blur at 1x is {s1}: {min(v):.2f} to {max(v):.2f}')


if __name__ == '__main__':
    if sys.argv[1] == '--table':
        table(sys.argv[2])
    elif sys.argv[1] == '--test':
        a = load(sys.argv[2]); H, W = (min(3000, q) for q in a.shape); y0, x0 = (a.shape[0] - H) // 2, (a.shape[1] - W) // 2; a = a[y0:y0 + H, x0:x0 + W]
        rng = np.random.default_rng(1)
        print('SIMULATED pairs, both made from one real photo.  true and found K, in square pixels of the first')
        for s1, s2, sc, turn in ((.6, 1.2, 1.0, 1.0), (.6, .9, 1.0, -2.0), (1.0, 1.0, 1.05, .5), (.6, 1.2, 1.25, 1.5), (1.2, .8, .95, 0)):
            r = np.radians(turn); M = np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]]) / sc; c = np.array(a.shape) / 2
            A = nd.gaussian_filter(a, s1) + rng.normal(0, .004, a.shape).astype(np.float32)
            B = nd.affine_transform(a, M, c - M @ c + [7.3, -11.6], a.shape, order=5); B = nd.gaussian_filter(B, s2) + rng.normal(0, .004, a.shape).astype(np.float32)
            q = compare(A, B)
            print(f'  blur {s1} and {s2}, scale {sc}, turned {turn}: true K {(s2 / sc) ** 2 - s1 ** 2:+.2f}', '; found' + (f" all {q['all']['K']:+.2f}, sharpest {q['sharpest']['K']:+.2f}, shared {q['sharpest']['K_shared']:+.2f}, scale {q['scale']:.3f}, squares {q['used']}" if q and 'all' in q else f' nothing {q}'), flush=True)
        for s1, s2, sc in ((.6, 1.2, 2.1), (.8, 1.0, 2.1), (.6, 1.0, 1.36)):                          # from the same place: b has sc times finer pixels
            M = np.eye(2) * sc; c = np.array(a.shape) / 2; n = (int(H / sc) - 8, int(W / sc) - 8)
            A = nd.affine_transform(nd.gaussian_filter(a, s1 * sc), M, [5.2, 9.7], n, order=5) + rng.normal(0, .004, n).astype(np.float32); B = nd.gaussian_filter(a, s2) + rng.normal(0, .004, a.shape).astype(np.float32)
            q = compare(A, B)
            print(f'  blur {s1} and {s2}, scale {sc}: true K {(s2 / sc) ** 2 - s1 ** 2:+.2f}', '; found' + (f" all {q['all']['K']:+.2f}, sharpest {q['sharpest']['K']:+.2f}, shared {q['sharpest']['K_shared']:+.2f}, scale {q['scale']:.3f}, squares {q['used']}" if q and 'all' in q else f' nothing {q}'), flush=True)
    else:
        out = sys.argv[1]; P = sys.argv[2:]
        done = {tuple(json.loads(l)['id']) for l in open(out)} if os.path.exists(out) else set()
        for p, q in zip(P[::2], P[1::2]):
            n = tuple(hashlib.sha256(open(x, 'rb').read()).hexdigest()[:12] for x in (p, q))
            if n in done:
                continue
            r = compare(load(p), load(q), float(os.environ.get('AGREE', .85))) or {}
            open(out, 'a').write(json.dumps(dict(id=n, **r)) + '\n'); print(n, {k: (v if not isinstance(v, dict) else (v['K'], v['K_shared'], v['ratio'][4], v['ratio'][8], v['agree'][8])) for k, v in r.items()}, flush=True)
