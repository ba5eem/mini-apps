"""The pretend screen and camera of ../../sim/sim.py with switches, and two ways of getting from a photo to waves.
SIMULATION ONLY.  A copy of sim.photo and waves.cells_seen, changed so that single things can be turned off.

Switches of photo():
  noise     0 turns the sensor's noise off
  bayer     False: every photosite sees all three colours (no demosaicing at all).  The noise of each colour is
            raised (red and blue x2, green x1.41) so that the photo holds the same light as the Bayer one and
            the only thing that changed is that nothing has to be filled in.
Ways of reading (front()):
  'box'     the reader of E24: the photo averaged over a box of about one cell, sampled once a cell
  'fine'    the photo sampled `os` times a cell each way with no averaging, taken apart into waves, and only the
            waves a grid of cells can show kept.  Nothing finer than a cell is folded back onto them.
"""
import os, sys
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'sim'))
sys.path.insert(0, os.path.join(HERE, '..'))
import sim

SS = sim.SS


def photo(levels, m, blur, noise, rng, bayer=True, theta=1.7, off=(0.31, 0.17)):
    N = levels.shape[0]
    fine = sim.screen(levels)
    sig = np.sqrt(blur ** 2 + 1 / 12.0) * SS / m
    for c in range(3):
        fine[:, :, c] = ndi.gaussian_filter(fine[:, :, c], sig, mode='nearest')
    W = int(np.ceil(N * m * 1.06)) + 8
    W += W % 2
    geo = dict(m=m, th=np.deg2rad(theta), c0=(W - 1) / 2.0, N=N, off=off)
    ii, jj = np.mgrid[0:W, 0:W].astype(np.float64)
    x, y = (jj - geo['c0']) / m, (ii - geo['c0']) / m
    u = np.cos(geo['th']) * x - np.sin(geo['th']) * y + N / 2.0 + off[0]
    v = np.sin(geo['th']) * x + np.cos(geo['th']) * y + N / 2.0 + off[1]
    at = np.stack([v * SS - 0.5, u * SS - 0.5])
    seen = np.stack([ndi.map_coordinates(fine[:, :, c], at, order=1, mode='nearest') for c in range(3)], -1) @ sim.XT.T
    del fine
    if bayer:
        masks = np.zeros((W, W, 3), bool)
        masks[0::2, 0::2, 0] = masks[0::2, 1::2, 1] = masks[1::2, 0::2, 1] = masks[1::2, 1::2, 2] = True
        raw = (seen * masks).sum(-1)
        gain = (sim.NOISE_GAIN[None, None, :] * masks).sum(-1)
        sd = gain * np.sqrt((0.2 * noise) ** 2 + (noise ** 2 - (0.2 * noise) ** 2) * np.clip(raw, 0, None))
        raw = raw + rng.normal(0, 1, raw.shape) * sd
        return sim.demosaic(raw, masks), geo
    gain = sim.NOISE_GAIN * np.array([2.0, np.sqrt(2.0), 2.0])
    sd = gain * np.sqrt((0.2 * noise) ** 2 + (noise ** 2 - (0.2 * noise) ** 2) * np.clip(seen, 0, None))
    return seen + rng.normal(0, 1, seen.shape) * sd, geo


def front(rgb, geo, N, G, m, how='box', os_=3):
    """The photo -> waves Y (N, N, 3), as the fft2 of what each cell showed (mean taken off)."""
    if how == 'box':
        box = max(1, int(round(m)))
        sm = np.stack([ndi.uniform_filter(rgb[:, :, c], box, mode='nearest') for c in range(3)], -1)
        ci, cj = np.mgrid[0:N, 0:N]
        r, c = sim.to_camera(geo, cj + G + 0.5, ci + G + 0.5)
        y = np.stack([ndi.map_coordinates(sm[:, :, p], np.stack([r, c]), order=1, mode='nearest') for p in range(3)], -1)
        return np.fft.fft2(y - y.mean((0, 1)), axes=(0, 1))
    n = N * os_
    ci, cj = np.mgrid[0:n, 0:n]
    r, c = sim.to_camera(geo, (cj + 0.5) / os_ + G, (ci + 0.5) / os_ + G)
    order = 3 if how == 'fine3' else 1
    y = np.stack([ndi.map_coordinates(rgb[:, :, p], np.stack([r, c]), order=order, mode='nearest') for p in range(3)], -1)
    Yo = np.fft.fft2(y - y.mean((0, 1)), axes=(0, 1)) / os_ ** 2
    k = np.rint(np.fft.fftfreq(N) * N).astype(int)                # the waves a grid of cells can show
    Y = Yo[np.ix_(k % n, k % n)]
    ph = np.exp(2j * np.pi * k * (0.5 - 0.5 / os_) / N)           # as if sampled at the middle of each cell
    return Y * ph[:, None, None] * ph[None, :, None]
