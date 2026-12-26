"""Where the steady ripple in a sharp photo comes from.  SIMULATION ONLY.

A picture with NO data in it: every cell the same mid grey, the size of a wave code (375 cells).  Photographed and
read into cells the way the wave reader does, it should come out flat.  This prints the strongest ripple left in
what each camera colour saw (its height as a share of the grey, and its fineness in ripples a cell), for:

  as it is        the screen and camera of ../../sim/sim.py and the reader of ../../sim/waves.py
  no Bayer        a pretend sensor with red, green and blue at every photosite
  no stripes      a pretend screen whose pixels are evenly lit squares, not three stripes
  smooth reading  as it is, but the reader reads between camera pixels with a smooth curve (wave_fix.cells_seen)

and beside each, where the camera's two-pixel grid of red and blue photosites would put a beat with the screen's
grid of pixels: 0.5 ripples a camera pixel, along a row or a column, seen in cells.  No noise is added, so
everything printed is the pattern itself.

    python3 moire_check.py        -> results/moire_check.txt
"""
import os, sys
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'sim'))
sys.path.insert(0, os.path.join(HERE, '..'))
import sim, waves
import wave_fix

SIDE, G = 375, 6
N = SIDE - 2 * G
SS = sim.SS


def photo(levels, m, blur, bayer=True, stripes=True, theta=1.7, off=(0.31, 0.17)):
    """sim.photo copied, without noise, with two switches: a sensor with every colour at every photosite, and a
    screen without stripes."""
    Np = levels.shape[0]
    if stripes:
        fine = sim.screen(levels)
    else:
        fine = np.kron(levels.astype(np.float32), np.ones((SS, SS, 1), np.float32))
    sig = np.sqrt(blur ** 2 + 1 / 12.0) * SS / m
    for c in range(3):
        fine[:, :, c] = ndi.gaussian_filter(fine[:, :, c], sig, mode='nearest')
    W = int(np.ceil(Np * m * 1.06)) + 8
    W += W % 2
    geo = dict(m=m, th=np.deg2rad(theta), c0=(W - 1) / 2.0, N=Np, off=off)
    ii, jj = np.mgrid[0:W, 0:W].astype(np.float64)
    x, y = (jj - geo['c0']) / m, (ii - geo['c0']) / m
    u = np.cos(geo['th']) * x - np.sin(geo['th']) * y + Np / 2.0 + off[0]
    v = np.sin(geo['th']) * x + np.cos(geo['th']) * y + Np / 2.0 + off[1]
    at = np.stack([v * SS - 0.5, u * SS - 0.5])
    seen = np.stack([ndi.map_coordinates(fine[:, :, c], at, order=1, mode='nearest') for c in range(3)], -1) @ sim.XT.T
    if not bayer:
        return seen, geo
    masks = np.zeros((W, W, 3), bool)
    masks[0::2, 0::2, 0] = masks[0::2, 1::2, 1] = masks[1::2, 0::2, 1] = masks[1::2, 1::2, 2] = True
    return sim.demosaic((seen * masks).sum(-1), masks), geo


def strongest(y):
    """For each camera colour: (height of the strongest ripple as a share of the mean, ripples a cell down, across)."""
    out = []
    f = np.fft.fftfreq(N)
    for c in range(3):
        Y = np.fft.fft2(y[:, :, c] - y[:, :, c].mean())
        a, b = np.unravel_index(np.abs(Y[:N // 2 + 1]).argmax(), Y[:N // 2 + 1].shape)
        out.append((2 * abs(Y[a, b]) / N ** 2 / y[:, :, c].mean(), f[a], f[b]))
    return out


def beat(m, theta=1.7):
    """Where 0.5 ripples a camera pixel along a row, and along a column, land in ripples a cell (down, across)."""
    th = np.deg2rad(theta)
    w = lambda z: (z + 0.5) % 1 - 0.5
    row = (w(m * 0.5 * np.sin(th)), w(m * 0.5 * np.cos(th)))
    col = (w(m * 0.5 * np.cos(th)), w(-m * 0.5 * np.sin(th)))
    return row, col


if __name__ == '__main__':
    grey = np.full((SIDE, SIDE, 3), (sim.LO + sim.HI) / 2)
    L = ['A flat grey picture with no data, photographed without noise and read into cells: the strongest ripple left in what',
         'each camera colour saw.  SIMULATION ONLY.  Height is a share of the grey (0.001 = a thousandth); fineness is ripples a',
         'cell (down, across), folded so that a wave and its mirror image are one.  "beat" is where the camera\'s two-pixel grid of',
         'red and blue photosites beats with the screen\'s pixels (computed from the geometry).  For scale: one data wave of a',
         'wave code is a few thousandths of the grey high on the screen, and less in the photo.', '']
    for m in (3.0, 3.5, 4.0, 4.5):
        row, col = beat(m)
        L.append(f"{m} camera pixels a cell.  beat along a row at ({abs(row[0]):.3f}, {row[1] * np.sign(row[0] or 1):+.3f}), along a column at ({abs(col[0]):.3f}, {col[1] * np.sign(col[0] or 1):+.3f})")
        for blur in (1.0, 1.5, 2.5):
            for name, kw, order in (('as it is', {}, 1), ('no Bayer', dict(bayer=False), 1), ('no stripes', dict(stripes=False), 1), ('smooth reading', {}, 3)):
                rgb, geo = photo(grey, m, blur, **kw)
                y = wave_fix.cells_seen(rgb, geo, N, G, m, order=order)
                s = strongest(y)
                L.append(f"   blur {blur}  {name:<15} " + '   '.join(f"{'RGB'[c]} {h:.5f} at ({a:.3f}, {b:+.3f})" for c, (h, a, b) in enumerate(s)))
                print(L[-1], flush=True)
    text = '\n'.join(L)
    os.makedirs(os.path.join(HERE, 'results'), exist_ok=True)
    open(os.path.join(HERE, 'results', 'moire_check.txt'), 'w').write(text + '\n')
    print(text)
