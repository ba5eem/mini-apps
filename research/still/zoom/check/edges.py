#!/usr/bin/env python3
"""How sharp are the photos of camera.py, by the project's own measures?  SIMULATED: drawn charts, no screen, no phone.

    python3 edges.py FOLDER_FOR_THE_PICTURES [LENS or blur=1.0:colour=2.0:... ...]

The star of ../quad-test.py and the tilted colour patches of ../quad-colour.py are drawn, blurred by the lens of camera.py (its middle, or with at=code its blur where the code's corners
lie), counted in electrons as in a photo of a white page of 200 nits at 1/120 s, developed by camera.py's own steps and saved.  Then ../star.py and ../chart-edges.py measure the files as
they measured the published photos of a printed chart (../chart.txt).  No hand, no miss in focus.

  brightness   from the star: the Gaussian blur that would leave half of the contrast (first number) and a tenth of it (second), in fine pixels.  Real: 0.8 to 1.3, middle 0.95 | 1.25 to 1.6
  edge         width of a brightness edge, the sharpest tenth.  Real: 0.55 to 0.81 (24 megapixels), 1.0 to 1.9 (raw photos of 48, E39)
  colour       width of an edge between two colours, blue and red minus brightness, the sharpest tenth.  Real: 1.5 to 3.2, middle 2.6
  near-close and near-main15 (near.py) are 12-megapixel photos with the ordinary pattern, in their own pixels.  Real ones (the 13 and the 14): brightness 0.5 | 0.7 to 0.75, edge 0.30 to
               0.33, colour 1.4 to 2.1
  as 24        the same after the picture is made smaller by 0.708, as the real files were 24 megapixels, times 1.414: the measure cannot find edges wider than 3 pixels of the file
"""
import importlib.util, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from PIL import Image
from scipy import fft
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..')]
import camera, near, star                                                      # noqa: E402
spec = importlib.util.spec_from_file_location('chart_edges', os.path.join(HERE, '..', 'chart-edges.py'))
CE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CE)
CE.KEEP = 1500
SIZE, SS = 1008, 3


def through(m, fine, s, path, seed=1):
    """fine: the light of the drawn thing (rows, columns, 3), SS samples a photosite, white = 1."""
    n = SIZE * SS
    fx, fy = fft.rfftfreq(n, 1 / SS)[None], fft.fftfreq(n, 1 / SS)[:, None]
    light = np.empty((SIZE, SIZE, 3), np.float32)
    for p in range(3):
        o = m.transfer(dict(s, shake=0.0, shake_way=0.0, fringe=0.0, coma=0.0), fx, fy, s.get('at', 0.0), 1.0, 0.0, 0.0, 1.0, p)
        light[..., p] = fft.irfft2(fft.rfft2(fine[..., p]) * o, s=(n, n)).reshape(SIZE, SS, SIZE, SS).mean((1, 3))
    m.W = m.H = SIZE
    rng = np.random.default_rng(seed)
    raw, cfa, white, _ = m.sense(np.maximum(light, 0), s, rng)
    photo = m.develop(raw, cfa, np.ones((SIZE, SIZE), np.float32), white, s, rng)
    m.save(photo, path, s['quality'])
    half = os.path.splitext(path)[0] + '-24.png'
    Image.fromarray(photo).resize((round(SIZE * .7071),) * 2, Image.LANCZOS).save(half)
    return path, half


def spokes():
    n = SIZE * SS
    Y, X = np.mgrid[0:n, 0:n].astype(np.float32)
    dx, dy = (X + .5) / SS - 504.8, (Y + .5) / SS - 495.2
    r, th = np.hypot(dx, dy), np.arctan2(dy, dx)
    a = np.where(np.sin(36 * th + .3) > 0, .80, .03).astype(np.float32)
    a[r > 330] = .22
    a[r < 5] = .80
    a[(dx > 6) & (dy > 9)] = .80
    return np.repeat(a[..., None], 3, -1)


def patches():
    rng = np.random.default_rng(7)
    n = SIZE * SS
    Y, X = np.mgrid[0:n, 0:n].astype(np.float32) / SS
    t = np.deg2rad(7.0)
    u, v = X * np.cos(t) + Y * np.sin(t), -X * np.sin(t) + Y * np.cos(t)
    iu, iv = np.floor(u / 140).astype(int), np.floor((v + 200) / 140).astype(int)
    inside = ((u % 140) > 20) & (((v + 200) % 140) > 20)
    cols = np.where(rng.random((40, 40, 3)) < .5, .08, .60).astype(np.float32)
    return np.where(inside[..., None], cols[iv % 40, iu % 40], np.float32(.35)).astype(np.float32)


def measure(m, s, folder, name):
    a, _ = through(m, spokes(), s, f'{folder}/{name}-star.heic')
    r = star.measure(a)
    b, c = through(m, patches(), s, f'{folder}/{name}-patches.heic')
    out = dict(f50=.1874 / r['f50'] if r['f50'] else None, f10=.3415 / r['f10'] if r['f10'] else None, peak=r['peak'])
    for tag, path, times in (('', b, 1.0), ('24', c, 2 ** .5)):
        P = CE.planes(path)
        for plane in ('light', 'blue', 'red'):
            w = CE.measure(P[plane], .95 + .002 * (plane == 'light'))
            out[plane + tag] = (w['all']['width'][0] * times, w['all']['n']) if 'all' in w else (None, w['edges'])
    return out


def main():
    folder, rows = sys.argv[1], sys.argv[2:] or list(camera.LENSES)
    t = lambda v: '  -  ' if v is None else f'{v:5.2f}'
    e = lambda q: f'{t(q[0])} ({q[1]:3d})'
    print(__doc__.split('\n')[0])
    print('Real photos of a chart (../chart.txt), fine pixels: brightness 0.8 to 1.3, middle 0.95 | 1.25 to 1.6;  edge 0.55 to 0.81;  colour 1.5 to 3.2, middle 2.6.  In brackets: edges found')
    print(f"{'lens':58s} | brightness  | most | edge        | colour: blue   red         | as 24: edge   blue        red")
    for row in rows:
        s = dict(camera.common(), lens='', screen='tablet', f=5600.0, fnumber=1.78, photosite=1.22, near=200, nits=200, open=1 / 120, peak=.85, glare=0.0, **camera.LENSES['likely'])
        for w in row.split(':'):
            if '=' in w:
                k, v = w.split('=')
                s[k] = float(v)
            else:
                s.update(camera.LENSES[w])
        way = [p for p in near.PHONES if row.startswith('near-' + p)]
        if way:                                                            # near.py: the ordinary pattern, pixels of its own 12-megapixel photo
            s.update(near.PHONES[way[0]])
        r = measure(near.load(way[0]) if way else camera.load(), s, folder, row.replace('=', '').replace(':', '-'))
        print(f"{row:58s} | {t(r['f50'])} {t(r['f10'])} | {r['peak']:.2f} | {e(r['light'])} | {e(r['blue'])} {e(r['red'])} | {e(r['light24'])} {e(r['blue24'])} {e(r['red24'])}", flush=True)


if __name__ == '__main__':
    main()
