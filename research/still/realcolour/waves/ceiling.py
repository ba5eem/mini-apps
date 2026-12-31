"""From what comes through and what is not explained: how many bits a cell red, green and blue could carry between them with a perfect reader.  COMPUTED.

The code: cells w x w camera pixels, side by side.  Red, green and blue of each cell are drawn by chance, each by itself, evenly between 0.02 and 1 of white in linear light.
The channel: each of Y, R - Y, B - Y is made softer as measured, G(f), the same in all directions, and noise with the measured strengths N(f) (3 x 3) is added, whatever the code shows there.
The sum: with b(f) the picture of one cell in waves, Q(v) = 1/w^2 x the sum over all f = (v + whole numbers) / w of |b|^2 G' N^-1 G, the most that can get through is the middle over v of
log2 det(1 + S Q(v)), S the 3 x 3 spread of the code's colours, for light that is spread like a bell.  Evenly spread light carries up to 0.254 bits a colour less, 0.76 for three: taken off.
It leaves out: that a real phone's faults grow with the code's own strong detail, clipping, the map of the cells, the known cells, and how far a real reader and a real error-correcting code
stay behind.  So it is a ceiling and a rough one.
"""
import numpy as np
YW = np.array([.25, .60, .15])
OPP = np.array([YW, [1 - .25, -.60, -.15], [-.25, -.60, 1 - .15]])
SPREAD = .98 ** 2 / 12
S = SPREAD * OPP @ OPP.T


def bits(w, G, N, n=24, reach=2, S=S):
    """G(f) -> f.shape + (3,): share that comes through.  N(f) -> f.shape + (3, 3)."""
    v = (np.arange(n) + .5) / n - .5
    vy, vx = np.meshgrid(v, v, indexing='ij')
    Q = np.zeros(vy.shape + (3, 3))
    for my in range(-reach, reach + 1):
        for mx in range(-reach, reach + 1):
            fy, fx = (vy + my) / w, (vx + mx) / w
            f = np.hypot(fy, fx)
            b2 = (w * w * np.sinc(w * fy) * np.sinc(w * fx)) ** 2
            g = G(f)
            Q += (b2 / w ** 2)[..., None, None] * g[..., :, None] * np.linalg.inv(N(f)) * g[..., None, :]
    L = np.linalg.cholesky(S)
    d = np.linalg.slogdet(np.eye(3) + L.T @ Q @ L)[1] / np.log(2)
    one = lambda k: .5 * np.log2(1 + S[k, k] * Q[..., k, k]).mean()
    return .5 * d.mean() - 3 * .254, one(0)


if __name__ == '__main__':
    print('check: white noise only, nothing softer.  One cell of w x w pixels then has a signal to noise ratio of spread x w^2 / noise^2')
    for w, s in ((6, .05), (4, .1)):
        got = bits(w, lambda f: np.ones(f.shape + (3,)), lambda f: np.broadcast_to(OPP @ OPP.T * s ** 2, f.shape + (3, 3)), reach=12)[0]
        print(w, s, 'sum', round(got, 3), 'by hand', round(3 * (.5 * np.log2(1 + SPREAD * w * w / s ** 2) - .254), 3))
