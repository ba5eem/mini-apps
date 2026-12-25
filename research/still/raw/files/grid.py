#!/usr/bin/env python3
"""The monitor's own fine grid as a ruler for the lens.   python3 -I grid.py unprocessed.npz [steps] > results/grid.txt

In the white photos of the iPhone 12 Pro (see discs.py) one pixel of the monitor is 1.37 photosites wide (from 11 to 12 the picture shrinks by 0.4 parts in a hundred and the grid's
waves move the way a 1.37 grid would and a 3.7 grid would not).  Its red, green and blue stripes make waves of 0.73 to a photosite.  They show up in the photo folded over, at 0.27, and their
strength says how much a lens leaves of so fine a wave.  In front of the photosites the waves are 1.72 strong (stripes a quarter to a third of a pixel wide);
a photosite's own width leaves 0.33 of them; and since a filter lets the other two colours through as well, only a share K of the wave counts (red 0.7, green 0.4, blue 0.5: from how
far apart the stripes land; sure to a quarter, which moves a blur of 0.45 by 0.03).  From what is left:  blur = root(-ln(left) / (2 pi^2 0.73^2)).
Blurs above about 0.7 leave nothing to see and are written as "soft".  A ruler for the sharpest places only.
"""
import sys, zipfile, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import discs
T = 96                                                             # tile, in photosites of one kind
K = {'red': .7, 'green': .4, 'blue': .5}
F = .733


def main():
    z = zipfile.ZipFile(sys.argv[1])
    steps = [int(s) for s in sys.argv[2:]] or [9, 10, 11, 12, 13]
    h = np.hanning(T + 2)[1:-1]
    win = h[:, None] * h
    half = np.hypot(3024, 4032) / 2
    print('MEASURED: iPhone 12 Pro, main camera, bare raw, f/1.6, a monitor about 40 cm away.  Blur in photosites, middle value of the places in each ring ("soft" = over 0.7) and the share of places that are not soft')
    print('across standing lines (the monitor\'s stripes)')
    print('Only readings up to about 0.42 are sure.  An evenly lit disc of a blur up to 1 leaves as much of this one fine wave as a bell curve of 0.44 to 0.6 does, so those readings mean "0.45, or slightly out of focus".')
    best = {}
    for s in steps:
        w = discs.slice_of(z, 'white_capture', s) - discs.slice_of(z, 'black_capture', s)
        out = {}
        for name, (y0, x0) in dict(red=(0, 0), green=(0, 1), blue=(1, 1)).items():
            p = w[y0::2, x0::2]
            for y in range(0, 1512 - T + 1, T // 2):
                for x in range(0, 2016 - T + 1, T // 2):
                    t = p[y:y + T, x:x + T]
                    t = t / t.mean() - 1
                    G = np.abs(np.fft.rfft2(t * win, (256, 256))) / win.sum() * 2
                    # the stripes: up and down nearly 0, sideways 0.20 to 0.25 of a photosite (0.40 to 0.50 of this kind's own steps)
                    a = np.concatenate([G[:12, 102:], G[-12:, 102:]]).max()
                    n = np.median(np.concatenate([G[40:90, 102:], G[-90:-40, 102:]])) * 3.2                # what pure noise would give as its strongest of so many
                    left = a / (1.72 * K[name] * .327)
                    out.setdefault((y, x), {})[name] = np.sqrt(max(0, -np.log(min(.999, left)) / (2 * np.pi ** 2 * F ** 2))) if a > n else np.nan
        rad = {k: np.hypot((k[0] + T / 2) * 2 - 1511, (k[1] + T / 2) * 2 - 2015) / half for k in out}
        for c in K:
            line = f'step {s:>2} {c:<6}'
            for lo, hi in ((0, .15), (.15, .3), (.3, .45), (.45, .6), (.6, .75), (.75, 1)):
                q = np.array([out[k][c] for k in out if lo <= rad[k] < hi])
                line += ('soft' if np.isnan(q).mean() > .5 else f'{np.median(np.where(np.isnan(q), 9, q)):.2f}').rjust(9) + f' {100 * (1 - np.isnan(q).mean()):3.0f}%'
                b = best.setdefault((c, lo), {})
                for k in out:
                    if lo <= rad[k] < hi:
                        b[k] = np.nanmin([b.get(k, 9), out[k][c] if out[k][c] == out[k][c] else 9])
            print(line, flush=True)
    print('each place at its own best step:')
    for c in K:
        print(f'        {c:<6}' + ''.join((f'{np.median(list(best[c, lo].values())):.2f}').rjust(9) + f' {100 * np.mean(np.array(list(best[c, lo].values())) < 9):3.0f}%' for lo in (0, .15, .3, .45, .6, .75)))


if __name__ == '__main__':
    main()
