#!/usr/bin/env python3
"""Which of the drawn numbers decide.  python3 decide.py > decide.txt.  COMPUTED from the lines of the count (simulated).  First photos of the main part only, unless it says otherwise.

1. A straight fit: how the share of the known cells' bits that the first look carries goes with all drawn numbers at once.  Close-ups and monitors apart.
   (plan.txt says "when the code is first asked".  An easy photo is asked at the first look, the others only after the first vote, so those two numbers are not of one kind; the first look is there for every photo.)
2. Rules with one or two numbers that part read from not read; found and tried on the same holds, and once more with the hold left out that is tried.
3. The rule on what it was not made from: more photos, the harsher camera."""
import itertools, json, os
import numpy as np
from table import load, ladder, wilson
SMEAR = dict(usual=.1975, exact=.2268, tablet=.1924, phone=.1657, desk24=.27445, desk27=.31134)


def numbers(h, r, n=0):
    """What a photo has, in the terms that a cell feels: softness in cells and not in pixels."""
    d, p, m = h['drawn'], h['photos'][n], r['made'][r['photos'].index(n + 1)]
    px, corner = m['pixels_a_cell'], d.get('blur_corner', d.get('blur_side'))
    return dict(px=px, blur=d['blur'], corner=corner, colour=d['colour'], light=np.log2(d['nits'] * d['open']), tilt=p['tip'], hand=p['shake'] * d['open'] / SMEAR[h['screen']], bow=abs(d.get('bow', 0)), angle=d.get('half_angle', 30),
                glare=d['glare'] + d.get('room', 0), quiet=d.get('quiet', 1), quiet_colour=d.get('quiet_colour', 1), sharp=d.get('sharp', d.get('sharpen')), lift=d.get('lift', 0), focus=abs(p['focus_off']), astig=d.get('stretch', 0),
                blur_c=d['blur'] / px, corner_c=corner / px, colour_c=d['colour'] / px, nits=d['nits'])


def fit(X, y, w=1e-6):
    A = np.c_[np.ones(len(X)), X]
    return np.linalg.solve(A.T @ A + w * np.eye(A.shape[1]), A.T @ y)


def straight(F, y, names, title):
    X = np.array([[f[k] for k in names] for f in F])
    mean, sd = X.mean(0), X.std(0)
    keep = sd > 0
    names, Z = [n for n, k in zip(names, keep) if k], ((X - mean) / np.where(keep, sd, 1))[:, keep]
    b = fit(Z, y)
    res = y - np.c_[np.ones(len(Z)), Z] @ b
    df = max(1, len(y) - Z.shape[1] - 1)
    s2 = res @ res / df
    A = np.c_[np.ones(len(Z)), Z]
    se = np.sqrt(np.diag(np.linalg.inv(A.T @ A)) * s2)
    print(f'\n{title}: {len(y)} photos, {100 * (1 - res.var() / y.var()):.0f} % of the differences explained, {np.sqrt(s2):.3f} left over (root of the mean square)')
    print('   what one usual step (a third of the holds lie farther out) of each number does to the share, with its uncertainty (95 %), the others held still:')
    for i in np.argsort(-np.abs(b[1:])):
        print(f'   {names[i]:12s} {b[i + 1]:+.3f}  +- {1.96 * se[i + 1]:.3f}   (middle {mean[keep][i]:.2f}, step {sd[keep][i]:.2f})')


def split(x, y):
    """The best line through one number: read on one side, not read on the other -> right ones, place, side."""
    best = (0, 0, 1)
    v = np.unique(x)
    for t in np.r_[v[0] - 1, (v[1:] + v[:-1]) / 2]:
        for side in (1, -1):
            ok = int(((side * (x - t) > 0) == y).sum())
            best = max(best, (ok, t, side))
    return best


def logistic(X, y, w=.3):
    A, b = np.c_[np.ones(len(X)), X], np.zeros(X.shape[1] + 1)
    R = w * np.eye(len(b))
    R[0, 0] = 1e-6
    for _ in range(60):
        p = 1 / (1 + np.exp(-A @ b))
        step = np.linalg.solve((A * (p * (1 - p))[:, None]).T @ A + R, A.T @ (y - p) - R @ b)
        b += step
        if np.abs(step).max() < 1e-8:
            break
    return b


def left_out(X, y):
    X = (X - X.mean(0)) / X.std(0)
    ok = 0
    for i in range(len(y)):
        m = np.arange(len(y)) != i
        if y[m].all() or not y[m].any():
            ok += y[i] == y[m][0]
            continue
        b = logistic(X[m], y[m].astype(float))
        ok += (b[0] + X[i] @ b[1:] > 0) == y[i]
    return int(ok)


def main():
    print(__doc__)
    H, R = {h['seed']: h for h in load('holds.jsonl')}, load('count.jsonl')
    first = [r for r in R if r['photos'] == [1] and r['part'] == 'main']
    names = ['px', 'blur', 'corner', 'colour', 'light', 'tilt', 'hand', 'bow', 'angle', 'glare', 'quiet', 'quiet_colour', 'sharp', 'lift', 'focus', 'astig']
    for title, kinds in (('Close-ups', ('usual', 'exact', 'tablet', 'phone')), ('Monitors', ('desk24', 'desk27'))):
        G = [r for r in first if r['screen'] in kinds and r['first']]
        F, y, read = [numbers(H[r['seed']], r) for r in G], np.array([r['first'][0] for r in G]), np.array([r['read'] == 'yes' for r in G])
        if len(G) < 8:
            continue
        print(f'\n================ {title} ================')
        a = np.sort(y[read]), np.sort(y[~read])
        print(f'at the first look the photos that were read carried {a[0][0] if len(a[0]) else 0:.3f} at the least, those that were not {a[1][-1] if len(a[1]) else 0:.3f} at the most; best line between them: {split(y, read)[1]:.3f}, {split(y, read)[0]} of {len(y)} right')
        for F_ in F:
            for k in kinds[1:]:
                F_['is ' + k] = 0.
        for f, r in zip(F, G):
            if r['screen'] != kinds[0]:
                f['is ' + r['screen']] = 1.
        straight(F, y, names + ['is ' + k for k in kinds[1:]], 'The fit with all of them')
        straight(F, y, ['px', 'blur', 'corner', 'colour', 'light'] + ['is ' + k for k in kinds[1:]], 'The fit with five of them and the kind of screen')
        print('\nRules with one number')
        use = names + ['blur_c', 'corner_c', 'colour_c']
        for ok, k, t, side in sorted(((*(split(np.array([f[k] for f in F]), read)[0:1]), k, *split(np.array([f[k] for f in F]), read)[1:]) for k in use), reverse=True)[:8]:
            print(f'   read if {k} {">" if side > 0 else "<"} {t:.2f}: {ok} of {len(y)} right (always the same answer: {max(read.sum(), (~read).sum())})')
        print('Rules with two or three numbers (a line between them): right with the tried hold left out')
        out = []
        for n in (1, 2, 3):
            for c in itertools.combinations(['px', 'blur', 'corner', 'colour', 'light', 'blur_c', 'corner_c', 'colour_c'], n):
                out.append((left_out(np.array([[f[k] for k in c] for f in F]), read), -n, c))
        for ok, n, c in sorted(out, reverse=True)[:8]:
            print(f'   {" and ".join(c):32s} {ok} of {len(y)}')
    L = ladder(R)
    print('\n================ How soft the corners are, in cells, and how many photos it took ================')
    print('corner_c: the softness of the lens in the corners (one sigma of the blur, green), in cells of the code, in the first photo.  Harsher camera: at 35 degrees.')
    for title, S in (('close-ups', [h for h in H.values() if h['part'] == 'main' and h['camera'] == 'near-close']), ('monitors', [h for h in H.values() if h['part'] == 'main' and h['camera'] == 'near-main15']), ('harsher camera', [h for h in H.values() if h['part'] == 'harsher'])):
        P = [(numbers(h, next(r for r in R if r['seed'] == h['seed'] and r['photos'] == [1])), L[h['seed']]) for h in S if L.get(h['seed']) is not None]
        for key, edges in (('corner_c', (0, .3, .4, .5, .6, .7, 9)), ('colour_c', (0, .15, .25, .35, .5, 9)), ('px', (0, 4.5, 5, 5.5, 6, 9)), ('nits', (0, 150, 200, 300, 600))):
            out = []
            for a, b in zip(edges, edges[1:]):
                q = [l for f, l in P if a <= f[key] < b]
                if q:
                    out.append(f'{a} to {b}: ' + '/'.join(str(sum(0 < l <= m for l in q)) for m in (1, 2, 3)) + f' of {len(q)}')
            print(f'   {title:15s} {key:9s} read with 1/2/3 photos   ' + ';   '.join(out))


if __name__ == '__main__':
    main()
