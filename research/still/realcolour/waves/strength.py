#!/usr/bin/env python3
"""Is faint colour detail smoothed more than strong?  A code's colours are much stronger than a picture's.  MEASURED on the photos named.

    python3 -I strength.py photo.jpg shown.jpg [photo.jpg shown.jpg ...] >> results/strength.txt
    python3 -I strength.py --made case shown.jpg      a made-up photo of test.py, whose colour blur is the same everywhere: SIMULATED

The 8 x 8 blocks of the file (16 x 16 pixels of the photo) are sorted by how much fine colour the SHOWN picture has in them (0.035 to 0.115 cycles a pixel, in levels of 255, rms),
and steps.py is run on each class alone.  The colours of a code drawn by chance (each colour evenly between 0.02 and 1 in light) have an rms of about 35 levels over all finenesses.
"""
import importlib.util, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
s = importlib.util.spec_from_file_location('waves', os.path.join(HERE, 'waves.py'))
V = importlib.util.module_from_spec(s); s.loader.exec_module(V)
ST, J = V.ST, V.J
CLASSES = ((0, .02), (.02, .10), (.10, .30), (.30, 1))


def classes(tiles, q, unbend, M, table, quiet=()):
    Z, X, num = ST.setup(tiles, None, q, unbend, M)
    box = ST.smooth_box(ST.CENTRE)
    for c, name in enumerate(('Cb', 'Cr')):
        fine = np.sqrt((X[c][:, :, 1:, 1:6].sum(-1) ** 2).sum(-1) / 64)      # tiles x blocks, levels
        order = np.argsort(np.argsort(-fine.ravel())).reshape(fine.shape) / fine.size
        out = []
        for lo, hi in CLASSES:
            m = (order >= lo) & (order < hi)
            h, cov, _, _ = ST.solve(Z, X[c], num[c], table, rounds=15, mask=m)
            a = ST.gaussian_through(h * box, cov * np.outer(box, box))
            out.append(f'{np.sqrt((fine[m] ** 2).mean()):5.1f} levels: {a[0]:.2f} (.046 .086 .125: ' + ' '.join(f'{(h * box)[k] / a[1]:.2f}' for k in (1, 3, 5)) + ')')
        print(f'  {name}  ' + ' | '.join(out), flush=True)
    return None


if __name__ == '__main__':
    ST.run = classes
    a = sys.argv[1:]
    if a[0] == '--made':
        s = importlib.util.spec_from_file_location('test', os.path.join(HERE, 'test.py'))
        T = importlib.util.module_from_spec(s); s.loader.exec_module(T)
        p, q, _ = T.make(a[2], **T.CASES[a[1]])
        print('SIMULATED, the same blur everywhere:', a[1], a[2].split('/')[-1], flush=True)
        V.measure(J.light(p), J.light(q, True), planes=J.planes(p))
        sys.exit()
    for ph, sh in zip(a[::2], a[1::2]):
        print(ph.split('/')[-1], '  strongest 2 in 100 blocks | next 8 | next 20 | the other 70:  sigma as found', flush=True)
        V.measure(J.light(ph), J.light(sh, True), planes=J.planes(ph))
