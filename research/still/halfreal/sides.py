#!/usr/bin/env python3
"""How sharp the 0.5x lens draws from the middle to the corners: every clean straight edge in whole photos from that lens, with how far out it lies and which way it runs.  MEASURED.

    python3 -I sides.py OUT.jsonl GROUP photo [...]          one line a photo, named by the first 12 letters of its SHA-256.  keep=N as a word: so many places are tried (3000)
    python3 -I sides.py --table OUT.jsonl                    the table

The edges are found and fitted by ../real2x/edges.py as it is.  "width": a quarter to three quarters of the way up, over 1.349, in pixels of the photo, sharpened by the phone as it was.
"out": the edge is crossed on the way outwards, so its width is the smear along the radius.  "across": the smear at right angles to it.  Edges between 30 and 60 degrees count for neither.
"""
import hashlib, json, os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'real2x'))
import numpy as np                                                                    # noqa: E402
import edges as G                                                                     # noqa: E402
F = 1586.
RINGS = (0, 10, 20, 28, 34, 39, 44, 49, 57)                                           # degrees off the axis


def run(out, group, photos, keep):
    done = {json.loads(l)['id'] for l in open(out)} if os.path.exists(out) else set()
    for p in photos:
        name = hashlib.sha256(open(p, 'rb').read()).hexdigest()[:12]
        if name in done:
            continue
        light, mask, kind, clip = G.load(p)
        H, W = light.shape
        ys, xs, an = G.candidates(light, keep, False)
        rows = []
        for y, x, a in zip(ys, xs, an):
            e = G.one(light, mask, y, x, a, clip)
            if e and np.isfinite(e['width']):
                dy, dx = y - H / 2, x - W / 2
                off = abs((np.degrees(a - np.arctan2(dy, dx)) + 90) % 180 - 90)       # between the way over the edge and the way outwards
                rows.append([round(float(np.degrees(np.arctan(np.hypot(dy, dx) / F))), 1), round(float(off)), round(e['width'], 3), round(e['step'], 2), round(e['over'], 3)])
        open(out, 'a').write(json.dumps(dict(id=name, group=group, size=[W, H], edges=rows)) + '\n')
        print(group, name, len(rows), flush=True)


def table(path):
    L = [json.loads(l) for l in open(path)]
    for g in dict.fromkeys(l['group'] for l in L):
        S = [l for l in L if l['group'] == g]
        E = np.array([r + [k] for k, l in enumerate(S) for r in l['edges']])
        print(f'\n{g}: {len(S)} photos, {len(E)} edges')
        print('  degrees off the axis | all: edges, photos, sharpest tenth, quarter, half | out: tenth, quarter | across: tenth, quarter | middle photo\'s sharpest quarter (photos with 8 edges or more)')
        for a, b in zip(RINGS[:-1], RINGS[1:]):
            q = E[(E[:, 0] >= a) & (E[:, 0] < b)]
            if len(q) < 12:
                print(f'  {a:2d} to {b:2d}: {len(q)} edges, too few'); continue
            p = lambda v: ' '.join(f'{x:.2f}' for x in np.percentile(v, [10, 25])) if len(v) >= 12 else '  too few'
            each = [np.percentile(q[q[:, 5] == k, 2], 25) for k in set(q[:, 5]) if (q[:, 5] == k).sum() >= 8]
            print(f'  {a:2d} to {b:2d}: {len(q):5d} {len(set(q[:, 5])):3d}  {p(q[:, 2])} {np.median(q[:, 2]):.2f} | {p(q[q[:, 1] < 30, 2])} | {p(q[q[:, 1] > 60, 2])} | {np.median(each) if each else np.nan:.2f} ({len(each)})')


if __name__ == '__main__':
    if sys.argv[1] == '--table':
        table(sys.argv[2])
    else:
        k = [w for w in sys.argv[3:] if w.startswith('keep=')]
        run(sys.argv[1], sys.argv[2], [w for w in sys.argv[3:] if not w.startswith('keep=')], int(k[0][5:]) if k else 3000)
