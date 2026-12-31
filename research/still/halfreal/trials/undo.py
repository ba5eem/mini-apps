"""Takes back what an iPhone does to the numbers of a photo before the reader looks at it.  A part of read-undo.py and read-back.py.  HALF REAL is all it was tried on.

A phone sharpens brightness and smooths colour on the numbers of the file (../README.md, part 1).  The reader looks for straight sums of light.  So here
  1. the numbers are taken as brightness, red less brightness, blue less brightness, and the phone's kernel is divided out of them as far as the noise allows (Wiener's way: what the code's own picture has at each
     fineness against what real photos leave over there);
  2. they are turned into light;
  3. the same kernel is put back on, now in light.  That leaves the noise as even as it was in the file, and what the reader then sees is a straight sum of light, but for what the phone had smoothed away.
The kernel is not known for a phone that nobody measured.  MEANS holds the means over real photos (../kernels.json); which one is used, or how far it is stretched, the known cells can say.
"""
import json, os
import numpy as np
from scipy import fft, ndimage as ndi
TO = np.array([[.25, .6, .15], [.75, -.6, -.15], [-.25, -.6, .85]], np.float32)       # R G B -> Y, R - Y, B - Y
BACK = np.linalg.inv(TO).astype(np.float32)
number = lambda v: np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
light = lambda n: np.where(n <= .04045, n / 12.92, ((np.maximum(n, 0) + .055) / 1.055) ** 2.4)
ROOM = .9                                                                             # so much of the scale is used, so that what comes out a little over white is not cut off


def means(folder):
    """phone and lens -> (17, 3, 3): how much of each of the three comes through into each, at 0, 1/32 ... 1/2 waves a pixel"""
    B = json.load(open(os.path.join(folder, 'kernels.json')))
    return {k: np.array(B[k + '_']['mid']) for k in 'wmu'}


def left_over(folder, k, D=(.095 ** 2, .06 ** 2)):
    """(33, 3): what real photos of busy pictures leave over at 0, 1/64 ... 1/2 waves a pixel, as a mean square a (wave a pixel)^2"""
    b = json.load(open(os.path.join(folder, 'kernels.json')))[k + '_']
    n = np.array(b['still']) + D[0] * np.array(b['grows_y']) + D[1] * np.array(b['grows_c'])
    ring = 2 * np.pi * np.arange(33) / 64 / 64; ring[0] = np.pi * (.5 / 64) ** 2
    n = n / ring[:, None]; n[:3] = n[3]
    return n


def shown(cell, soft=1.3, seed=1, side=96):
    """(33, 3, 3): how strong the code's own picture is at each fineness, in numbers, behind a lens of softness `soft`, if a cell is `cell` pixels wide.  The levels of the code are drawn by lot."""
    rng = np.random.default_rng(seed); L = rng.integers(0, 8, (side, side, 3)) / 7 * .9 + .02; n = int(side * cell)
    at = np.minimum((np.arange(n * 2) / 2 / cell).astype(int), side - 1); big = L[at][:, at].astype(np.float32)
    big = ndi.gaussian_filter(big, (2 * soft, 2 * soft, 0)).reshape(n, 2, n, 2, 3).mean((1, 3))
    N = (number(big) @ TO.T); N = N - N.mean((0, 1)); F = np.fft.fft2(N, axes=(0, 1))
    r = np.round(np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]) * 64).astype(int); ok = r < 33
    c = np.bincount(r[ok], minlength=33)
    return np.stack([np.stack([np.bincount(r[ok], (F[..., a] * F[..., b].conj()).real[ok], 33) / c / n ** 2 for b in range(3)], -1) for a in range(3)], -2)


def finer(M, n=33):
    x = np.linspace(0, 1, len(M)); return np.stack([[np.interp(np.linspace(0, 1, n), x, M[:, a, b]) for b in range(3)] for a in range(3)]).transpose(2, 0, 1)


def way_back(M, S, N, noise=1.):
    """(33, 3, 3): from the photo's three to the best guess at what they were before the phone's kernel.  Held to 1 where the fineness is 0."""
    M = finer(M); out = np.empty_like(M)
    for i in range(33):
        s, m = S[max(i, 2)], M[i]
        out[i] = s @ m.T @ np.linalg.inv(m @ s @ m.T + noise * np.diag(N[i]) + 1e-9 * np.eye(3))
    out[0] = np.linalg.inv(M[0]); out[1] = (out[0] + out[2]) / 2
    return out


def through(T, K):
    """(H, W, 3) through a kernel given by fineness"""
    H, W = T.shape[:2]; h, w = [fft.next_fast_len(q + 48, True) for q in (H, W)]
    big = np.pad(T, ((24, h - H - 24), (24, w - W - 24), (0, 0)), mode='edge')
    q = np.minimum(np.hypot(np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]) * 64, 32).astype(np.float32)
    F = [fft.rfft2(big[..., c]) for c in range(3)]; out = np.empty_like(T)
    for o in range(3):
        out[..., o] = fft.irfft2(sum(F[c] * np.interp(q, np.arange(33), K[:, o, c]).astype(np.float32) for c in range(3)), s=(h, w))[24:24 + H, 24:24 + W]
    return out


def even_noise(M, N, power=1.):
    """(33, 3, 3) in red, green, blue: what is to follow way_back() in light so that what real photos leave over is as strong at every fineness and goes together in no two colours.  power: 0 would leave it as it is in the file, 1 is all the way"""
    M = finer(M); out = np.empty_like(M)
    for i in range(33):
        w, V = np.linalg.eigh(BACK @ np.diag(N[max(i, 2)]) @ BACK.T); out[i] = V @ np.diag(w ** (-.5 * power)) @ V.T @ BACK @ M[i] @ TO
    top = np.linalg.norm(out[2:9], axis=(1, 2)).max(); out /= top                       # the strongest is 1
    return out


class Phone:
    """What is done to one photo, kept so that the same can be done to a picture of what the reader takes the cells to be.
    again   phone  the phone's own kernel is put back on, in light: a straight sum of light whose noise is as it was in the file; times ROOM
            even   even_noise() is put on, once the slow changes over the picture (`about` pixels, inside the code: `where`) are divided out.  They come to lie at HALF, and all is made so strong
                   that hardly anything leaves the scale"""
    HALF, SPREAD = .5, .13

    def __init__(self, M, N, cell, again='phone', about=60., noise=.4, power=1.):
        self.M, self.again, self.about = finer(M), again, about
        self.back, self.A = way_back(M, shown(cell), N, noise), even_noise(M, N, power)

    def lighten(self, num):
        """numbers of the file -> light before the phone"""
        return light(np.clip(through(num.astype(np.float32) @ TO.T, self.back) @ BACK.T, 0, 1.6)).astype(np.float32)

    def finish(self, L, where=None):
        """that light -> what the reader is given, all of it straight sums.  where: only the first time"""
        if self.again == 'phone':
            return through(L @ TO.T, self.M) @ BACK.T * ROOM
        if where is not None:
            soft = lambda a: ndi.gaussian_filter(a, self.about, mode='constant'); m = where.astype(np.float32); much = soft(m)
            near = ndi.distance_transform_edt(much < .2, return_distances=False, return_indices=True) if (much < .2).any() else None
            self.slow = np.stack([soft(L[..., c] * m) / np.maximum(much, 1e-6) for c in range(3)], -1)
            if near is not None:
                self.slow = self.slow[near[0], near[1]]
            self.slow = np.maximum(self.slow, 1e-3)
        out = through(L / self.slow - 1, self.A)
        if where is not None:
            self.k = self.SPREAD / np.array([out[..., c][where].std() for c in range(3)], np.float32)
        return self.HALF + self.k * out
