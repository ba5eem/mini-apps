#!/usr/bin/env python3
"""Which neighbours carry the same noise?   python3 -I alike.py OUT.jsonl photo.dng [...]

noise3.py found that the two kinds of green photosites, which sit cornerwise next to each other, carry partly the same noise.  This draws the map: for a photosite of each
colour, how much its noise is like that of the photosites 1 to 4 places to the side and down, whatever colour they are.  Even squares only: 32 x 32 photosites, the evenest
twentieth of the photo by the middle value of the four kinds' spread against the light, a sloping plane taken off each kind.  The other colours are the control: grain of the thing itself would
show between red and green as well.
Also: "power" = 1 + the sum of all likenesses = how much bigger the noise is over a large area than its spread at one photosite tells.
"""
import json, os, sys
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edge3, noise3
N, FAR = 32, 4
KIND = ['red', 'green in the red rows', 'green in the blue rows', 'blue']


def maps(v, c, share=.05, lo=.03, hi=.7):
    H, W = v.shape[0] // N, v.shape[1] // N
    b = v[:H * N, :W * N].reshape(H, N, W, N).swapaxes(1, 2).reshape(H * W, N, N).astype(np.float64)
    y, x = np.mgrid[0:N, 0:N]
    yr, xr = next((i, j) for i in (0, 1) for j in (0, 1) if c[i, j] == 0)
    kind = np.where(y % 2 == yr, np.where(x % 2 == xr, 0, 1), np.where(x % 2 == xr, 2, 3))
    res, rel, mean = np.empty_like(b), [], []
    for k in range(4):
        m = kind == k
        A = np.stack([np.ones(m.sum()), (y[m] - 15.5) / 16, (x[m] - 15.5) / 16], 1)
        Q = np.linalg.qr(A)[0]
        d = b[:, m]
        r = d - (d @ Q) @ Q.T
        mu = d.mean(1)
        sd = np.sqrt((r ** 2).sum(1) / (m.sum() - 3))
        res[:, m] = r / np.maximum(sd, 1e-6)[:, None]
        rel.append(sd ** 2 / np.maximum(mu, .004)); mean.append(mu)
    mean = np.array(mean)
    ok = (mean.min(0) > lo) & (mean.max(0) < hi)
    if ok.sum() < 200:
        return None
    s = np.nonzero(ok)[0]
    s = s[np.argsort(np.max(np.array(rel)[:, s], 0))[:max(60, int(len(s) * share))]]
    r = res[s]
    out = {}
    for k in range(4):
        M = np.zeros((2 * FAR + 1, 2 * FAR + 1))
        ys, xs = np.nonzero((kind == k) & (y >= FAR) & (y < N - FAR) & (x >= FAR) & (x < N - FAR))
        for dy in range(-FAR, FAR + 1):
            for dx in range(-FAR, FAR + 1):
                M[dy + FAR, dx + FAR] = (r[:, ys, xs] * r[:, ys + dy, xs + dx]).mean()
        out[KIND[k]] = M / M[FAR, FAR]
    return out, len(s), kind


def main():
    for p in sys.argv[2:]:
        w = edge3.load(p)
        if w is None:
            continue
        q = maps(*w)
        if q is None:
            print(os.path.basename(p), 'too few even squares'); continue
        with open(sys.argv[1], 'a') as f:
            f.write(json.dumps(dict(file=os.path.basename(p), squares=q[1], map={k: np.round(m, 4).tolist() for k, m in q[0].items()})) + '\n')
        g = q[0][KIND[1]]
        print(os.path.basename(p), q[1], 'squares; a green and its four corner neighbours', np.round([g[3, 3], g[3, 5], g[5, 3], g[5, 5]], 3), 'beside it (red, blue)', np.round([g[4, 3], g[4, 5], g[3, 4], g[5, 4]], 3), flush=True)


if __name__ == '__main__':
    main()
