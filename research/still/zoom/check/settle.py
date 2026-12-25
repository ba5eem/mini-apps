#!/usr/bin/env python3
"""The one number that decides about the 2x button, from one real photo: how wide is an edge between two colours?  Tried on pretend photos only.

    python3 settle.py photo.heic [more photos]            measures photos of patches.html
    python3 settle.py try LENS SCREEN [name=value ...]    makes a pretend photo of that page with camera.py and measures it (S=folder for the picture)

Show patches.html on the screen, turn the phone a little (5 to 10 degrees, so that no edge runs along the rows of the photo), press 2x and take the photo from where a code would be photographed.
The measure is ../chart-edges.py, unchanged: width of the edges between flat patches, the sharpest tenth and then the middle one, in pixels of the file, in brightness and in the two colour
differences a file stores.
It cannot find edges wider than 3 pixels, so each photo is measured once more at half its size, times 2.
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location('chart_edges', os.path.join(HERE, '..', 'chart-edges.py'))
CE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CE)
SIDE, N = 25, 15                                                          # patches of 25 page pixels, 15 x 15 of them


def colours():
    """The page's patches: each of red, green and blue is dark or bright, by a rule that patches.html has too."""
    out, x = np.zeros((N, N, 3), int), 7
    for r in range(N):
        for c in range(N):
            for k in range(3):
                x = (x * 1103515245 + 12345) % 2 ** 31
                out[r, c, k] = 200 if x >> 16 & 1 else 90
    return out


def measure(path):
    import pillow_heif
    pillow_heif.register_heif_opener()
    CE.KEEP = 2000
    im = Image.open(path).convert('RGB')
    for times in (1, 2):
        small = os.path.join(os.environ.get('S', '/tmp'), f'settle-{os.getpid()}.png')
        im.resize((im.width // times, im.height // times), Image.LANCZOS).save(small)
        P = CE.planes(small)
        os.remove(small)
        row = []
        for name in ('light', 'blue', 'red'):
            m = CE.measure(P[name], .95 + .002 * (name == 'light'))
            row.append(f"{name} {m['all']['width'][0] * times:.2f}, {m['all']['width'][2] * times:.2f} ({m['all']['n']} edges)" if 'all' in m else f"{name} too few ({m['edges']} edges)")
        print(f"{os.path.basename(path)}, {im.width} x {im.height}, {'as it is ' if times == 1 else 'half size'}: width of an edge in its pixels, the sharpest tenth and the middle one: " + ', '.join(row), flush=True)


def pretend(lens, screen, *more):
    import camera
    m, rng = camera.load(), np.random.default_rng(1)
    s = camera.draw(rng, screen, 'pro2', lens)
    s['turn'] = 7.0
    for e in more:
        k, v = e.split('=')
        s[k] = float(v)
    page = np.repeat(np.repeat(colours(), SIDE, 0), SIDE, 1).astype(np.uint8)
    path = os.path.join(os.environ.get('S', '/tmp'), '-'.join(['patches', lens, screen, *more]) + '.heic')
    photo, facts = camera.shoot(m, page, s, rng)
    m.save(photo, path)
    print('SIMULATED', lens, screen, *more, facts, flush=True)
    measure(path)


if __name__ == '__main__':
    pretend(*sys.argv[2:]) if sys.argv[1] == 'try' else [measure(p) for p in sys.argv[1:]]
