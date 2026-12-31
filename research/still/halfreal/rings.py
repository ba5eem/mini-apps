#!/usr/bin/env python3
"""From the spectra measure.py has summed: how sharp the photo is, by distance from its middle, outwards and across, and by how busy the picture is; and how strong what is left over is at each fineness.

    python3 -I rings.py FOLDER PREFIX [PREFIX ...] [each=1] [focal=1586]            FOLDER holds NAME-k.npz; pairs whose names begin with PREFIX are taken together

For a ring (or a kind) the photo's Y, R - Y, B - Y are explained by the shown three at each fineness (least squares over all tiles): that is the transfer.  A bell curve is fitted to it, outwards and
across apart, from .03 to .25 cycles a pixel, each fineness weighing as much as the shown pictures have of it.  Height: the bell's height (1.2 = sharpened by a fifth).  half: the fineness at which half comes through
"""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.optimize import least_squares
from measure import pairs, NF1, NF2, RINGS, BUSY, COLOUR


def full(S):
    """(…, 21) -> (…, 6, 6) hermitian"""
    out = np.zeros(S.shape[:-1] + (6, 6), complex)
    for p, (i, j) in enumerate(pairs):
        out[..., i, j] = S[..., p]
        if i != j:
            out[..., j, i] = np.conj(S[..., p])
    return out


def split(S, hold=1e-3):
    """-> transfer (…, 3 out, 3 in), what is left (…, 3, 3), the shown strength (…, 3)"""
    G = full(S)
    A, B, C = G[..., :3, :3], G[..., 3:, :3], G[..., 3:, 3:]                          # shown x shown*, photo x shown*, photo x photo*
    d = np.real(np.trace(A, axis1=-1, axis2=-2))[..., None, None] / 3 * hold
    H = B @ np.linalg.inv(A + d * np.eye(3) + 1e-12 * np.eye(3))
    return H, C - H @ np.conj(np.swapaxes(B, -1, -2)), np.real(np.einsum('...ii->...i', A))


def bell(h, w, o, a):
    """-> sigma outwards, sigma across, height"""
    m = (np.hypot(o, a) > .03) & (np.hypot(o, a) < .26) & np.isfinite(h) & (w > 0)
    s = np.sqrt(w[m] / w[m].max())
    f = lambda p: (p[2] * np.exp(-2 * np.pi ** 2 * (p[0] * abs(p[0]) * o[m] ** 2 + p[1] * abs(p[1]) * a[m] ** 2)) - h[m]) * s
    p = least_squares(f, [1., 1., 1.]).x
    return p


def gather(folder, prefix, out=None):
    out = out or [n[:-6] for p in prefix for n in sorted(glob.glob(f'{folder}/{p}*-k.npz'))]
    T = None
    for n in out:
        z = np.load(n + '-k.npz')
        q = dict(ring=z['ring'].astype(complex), nring=z['nring'], far=z['far'] * z['nring'], kind=z['kind'].astype(complex), nkind=z['nkind'], colour=z['colour'].astype(complex), ncolour=z['ncolour'])
        T = q if T is None else {k: T[k] + q[k] for k in T}
    return T, [os.path.basename(n) for n in out]


def ringlines(T, focal, least=8):
    o, a = np.meshgrid(np.arange(NF2) / 32, np.arange(NF2) / 32, indexing='ij')
    out = []
    for r in range(len(RINGS) - 1):
        if T['nring'][r] < least:
            continue
        H, N, A = split(T['ring'][r])
        far = T['far'][r] / T['nring'][r]
        row = [far, np.degrees(np.arctan(far / focal)), T['nring'][r]]
        for c in range(3):
            row += list(bell(np.real(H[..., c, c]), A[..., c], o, a))
        out.append(row)
    return np.array(out)


def show(name, T, focal):
    print(f'\n{name}')
    print('  by distance from the middle of the photo:  sigma outwards, across (height)')
    print('   pixels  degrees  tiles |  Y                  |  R - Y              |  B - Y')
    for r in ringlines(T, focal):
        print(f'   {r[0]:5.0f}   {r[1]:5.1f}   {r[2]:5.0f} | ' + ' | '.join(f'{r[3 + 3 * c]:5.2f} {r[4 + 3 * c]:5.2f} ({r[5 + 3 * c]:.2f})' for c in range(3)))
    f = np.arange(NF1) / (NF1 - 1) / 2
    for key, what, names in (('kind', 'how busy the shown brightness is', BUSY), ('colour', 'how strong the detail of the shown colour is', COLOUR)):
        S, n = T[key], T['n' + key]
        if key == 'kind':
            S, n = S.sum(1), n.sum(1)
        print(f'  by {what}:  sigma (height) of Y, R - Y, B - Y | share that comes through at .1 and .15 | left over: root of its strength in the band .08 to .16, % of white, Y RY BY; shown in that band')
        w2 = (np.hanning(128) ** 2).sum() ** 2                                        # so that sums of squares of the transform become mean squares of the picture
        for k in range(5):
            if n[k] < 8:
                continue
            H, N, A = split(S[k])
            t = [bell(np.real(H[:, c, c]), A[:, c], f, 0 * f) for c in range(3)]
            b = (f >= .08) & (f <= .16)
            lev = lambda v: 100 * np.sqrt(np.maximum(2 * v[b].sum(0) / n[k] / w2 / 128 ** 2, 0))
            left = lev(np.real(np.einsum('fcc->fc', N))); shown = lev(A)
            i, j = np.argmin(abs(f - .1)), np.argmin(abs(f - .15))
            print(f'   class {k} ({n[k]:5.0f} tiles): ' + '  '.join(f'{p[0]:.2f} ({p[2]:.2f})' for p in t) + ' | ' + '  '.join(f'{np.real(H[i, c, c]):.2f} {np.real(H[j, c, c]):.2f}' for c in range(3))
                  + ' | ' + ' '.join(f'{v:.2f}' for v in left) + ' ; ' + ' '.join(f'{v:.2f}' for v in shown))


if __name__ == '__main__':
    words = dict(w.split('=') for w in sys.argv[2:] if '=' in w)
    pre = [w for w in sys.argv[2:] if '=' not in w]
    T, names = gather(sys.argv[1], pre)
    show(f"{' '.join(pre)}: {len(names)} pairs", T, float(words.get('focal', 1586)))
    if words.get('each'):
        for n in names:
            show(n, gather(sys.argv[1], [n])[0], float(words.get('focal', 1586)))
