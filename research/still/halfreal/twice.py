#!/usr/bin/env python3
"""The same screen, photographed twice from the same place by the same phone: 1x (m_) and 0.5x (w_).  What is left over in both at the same place of the screen is not the camera's noise and not its
moire: it is a fault of the shown picture (its own saving, the way the data set pulled it straight), or what the screen or the phone's treatment of the picture does to it alike both times.

    python3 -I twice.py --table OUT.jsonl
    python3 -I twice.py FOLDER OUT.jsonl [remove=1]          FOLDER holds m_NAME-e.npz and w_NAME-e.npz from measure.py.  remove=1: they are deleted once read

Both pictures of what is left over are put on the grid of the 0.5x photo (1.8 pixels of the 1x photo to one of its), and taken at the size of a cell of 4.4 pixels of that photo (measure.py, cells).
"""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
from measure import cells, BUSY


def spread(d, shape):
    """the map, given at every eighth pixel -> at every pixel"""
    y, x = np.arange(shape[0], dtype=np.float32) / 8, np.arange(shape[1], dtype=np.float32) / 8
    return [ndi.map_coordinates(q, np.meshgrid(y, x, indexing='ij'), order=1, mode='nearest') for q in d]


def one(folder, n):
    m, w = [dict(np.load(f'{folder}/{k}_{n}-e.npz')) for k in 'mw']
    shape = w['ok'].shape
    k, y0, x0 = w['base']
    dy, dx = spread(w['d'].astype(np.float32), shape)
    Y, X = np.ogrid[:shape[0], :shape[1]]
    sy, sx = (Y + dy - y0) / k, (X + dx - x0) / k                                     # places in the shown picture
    py, px = sy.copy(), sx.copy()
    for _ in range(4):                                                                # places in the 1x photo that show them
        q = [ndi.map_coordinates(a.astype(np.float32), [py / 8, px / 8], order=1, mode='nearest') for a in m['d']]
        py, px = sy - q[0], sx - q[1]
    soft = .5 * np.sqrt(max(1 / k ** 2 - 1, 0))                                       # so that nothing finer than its pixels is left
    E = np.stack([ndi.map_coordinates(ndi.gaussian_filter(m['E'][..., c].astype(np.float32), soft), [py, px], order=1, mode='constant') for c in range(3)], -1)
    good = ndi.map_coordinates(ndi.minimum_filter(m['ok'], 5).astype(np.float32), [py, px], order=1, mode='constant') > .999
    ok = w['ok'] & good
    Ew, Mw = w['E'].astype(np.float32), w['M'].astype(np.float32)
    act = np.sqrt(np.maximum(ndi.gaussian_filter((Mw - ndi.gaussian_filter(Mw, 3)) ** 2, 8), 0))
    a, b = cells(Ew * ok[..., None], 4.4), cells(E * ok[..., None], 4.4)
    judge = ndi.minimum_filter(ok, 11)
    judge[:20] = judge[-20:] = False; judge[:, :20] = judge[:, -20:] = False
    cl, rows = np.digitize(act, BUSY), []
    for i in range(5):
        q = judge & (cl == i)
        if q.sum() < 3000:
            rows.append(None); continue
        u, v = a[q], b[q]
        rows.append(dict(pixels=int(q.sum()), ww=(u * u).mean(0).tolist(), mm=(v * v).mean(0).tolist(), wm=(u * v).mean(0).tolist()))
    return dict(name=n, scale=float(k), rows=rows)


def table(path):
    L = [json.loads(l) for l in open(path)]
    print(len(L), 'screens.  Median over them, for Y, R - Y, B - Y')
    for b in range(5):
        q = np.array([[r[k] for k in ('ww', 'mm', 'wm')] for l in L for i, r in enumerate(l['rows']) if i == b and r and r['pixels'] > 30000])
        if len(q) < 2:
            continue
        t = lambda v: ' '.join(f'{x:5.2f}' for x in np.median(v, 0))
        print(f'  busy {b}: {len(q):2d} screens | left over in 0.5x, % of white {t(100 * np.sqrt(q[:, 0]))} | in 1x {t(100 * np.sqrt(q[:, 1]))} | alike {t(q[:, 2] / np.sqrt(q[:, 0] * q[:, 1]))}'
              f' | of the strength (mean square) in 0.5x is alike in both {t(q[:, 2] / q[:, 0])} | in 1x {t(q[:, 2] / q[:, 1])}')


if __name__ == '__main__':
    if sys.argv[1] == '--table':
        sys.exit(table(sys.argv[2]))
    folder, out = sys.argv[1:3]
    done = {json.loads(l)['name'] for l in open(out)} if os.path.exists(out) else set()
    for f in sorted(glob.glob(f'{folder}/w_*-e.npz')):
        n = os.path.basename(f)[2:-6]
        if n in done or not os.path.exists(f'{folder}/m_{n}-e.npz') or not os.path.exists(f'{folder}/w_{n}.json'):
            continue
        r = one(folder, n)
        open(out, 'a').write(json.dumps(r) + '\n')
        for i, q in enumerate(r['rows']):
            if q:
                print(n, 'busy', i, f"{q['pixels'] // 1000}k", '| alike:', ' '.join(f"{a / np.sqrt(b * c):+.2f}" for a, b, c in zip(q['wm'], q['ww'], q['mm'])), '| left in 0.5x, in 1x, % of white:', ' '.join(f'{100 * np.sqrt(v):.2f}' for v in q['ww'] + q['mm']), flush=True)
        if 'remove=1' in sys.argv:
            for k in 'mw':
                os.remove(f'{folder}/{k}_{n}-e.npz')
