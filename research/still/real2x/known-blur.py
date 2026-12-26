#!/usr/bin/env python3
"""Tests edges.py on pretend photos whose blur is known.  SIMULATION ONLY.

    python3 known-blur.py SCRATCH-FOLDER [dng|heic] [noise] >> known-blur.txt

The scene is rectangles of many greys, photographed by ../../chart/pretend.py turned by 7 degrees, as a raw photo and
as an ordinary one (.heic, contrast 0.8, sharpening 0.6).  The table it prints is also the way back: which --blur
gives an ordinary photo whose edges are as sharp as the ones measured.
"""
import os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'chart')); sys.path.insert(0, HERE)
import pretend, edges                       # noqa: E402


def scene(seed, n=210):
    r = np.random.default_rng(seed)
    a = np.full((n, n, 3), 150, np.uint8)
    for _ in range(150):
        h, w = r.integers(8, 45, 2); y, x = r.integers(0, n - 8, 2)
        a[y:y + h, x:x + w] = r.integers(60, 235)
    return a


if __name__ == '__main__':
    tmp = sys.argv[1]; os.makedirs(tmp, exist_ok=True)
    print('SIMULATION ONLY. Pretend photos of rectangles, blur known. All in camera pixels. Two photos of each kind.')
    print('blur    = what pretend.py was told; total = with the photosite\'s own width, which is what a raw edge shows')
    print(f"{'file':5s} {'blur':>5s} {'total':>6s} noise edges | width 10% 25% 50% | sigma 10% 25% 50% | plain 10% 25% 50% | overshoot")
    for ext in (sys.argv[2:3] or ('dng', 'heic')):
        for noise in ([float(sys.argv[3])] if len(sys.argv) > 3 else (0.02, 0.04)):
            for blur in (0.3, 0.5, 0.7, 1.0, 1.3, 1.6, 2.0, 2.5, 3.0, 3.5):
                if noise == 0.04 and blur not in (0.7, 1.3, 2.0):
                    continue
                got = []
                for seed in (1, 2):
                    p = os.path.join(tmp, f'c.{ext}')
                    args = pretend.arguments().parse_args([p, '--m', '9', '--sub', '6', '--ss', '18', '--sensor', '2400', '2000', '--bend', '0', '--uneven', '0', '--blur', str(blur), '--noise', str(noise), '--rotate', '7', '--seed', str(seed)] + (['--contrast', '0.8'] if ext == 'heic' else []))
                    # One plain light to a screen pixel, so that the screen's stripes play no part.
                    real = pretend.screen
                    pretend.screen = lambda rgb, per, sub, *z, **k: real(rgb, 1, sub, *z, **k)
                    try:
                        pretend.pretend(args, rgb=scene(seed))
                    finally:
                        pretend.screen = real
                    got += edges.measure(p, 300)[1]
                q = lambda n: ' '.join(f'{v:5.2f}' for v in np.percentile([e[n] for e in got], [10, 25, 50])) if got else '-'
                print(f"{ext:5s} {blur:5.2f} {np.hypot(blur, 12 ** -.5):6.2f} {noise:5.2f} {len(got):5d} |  {q('width')} |  {q('sigma')} |  {q('plain')} | {np.median([e['over'] for e in got]) if got else 0:.2f}", flush=True)
