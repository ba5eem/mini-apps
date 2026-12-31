#!/usr/bin/env python3
"""Where on the picture the bits were lost.  SIMULATION ONLY: it needs the true bytes.

    python3 rings.py SIZE TRUTH NOTES [NOTES ...]          NOTES: a folder written by watch.py

The share of the code's bits that the guesses carried, by how far a cell lies from the middle of the picture, in eighths of the way to a corner, and by colour.
"at the right strength" says how much the same guesses would have carried if, in each of the eight rings, all had been made weaker or stronger by the one factor that suits
that ring best (written after it): the difference was lost only because the reader was surer of its guesses there than it should be, or less sure."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'final'))
import cellcode
size, truth, *all_ = sys.argv[1:]
lay = cellcode.layout(size)
bits = lay.coded(open(truth, 'rb').read())
i, j = np.nonzero(lay.data)
ring = np.minimum((np.hypot(i - 187, j - 187) / (187 * 2 ** .5) * 8).astype(int), 7)
where, colour = (np.concatenate([np.repeat(x, b) for x, b in zip(y, lay.b)])[lay.perm] for y in ([ring] * 3, [np.full(lay.nd, c) for c in range(3)]))
for notes in all_:
    names = sorted((f[4:-4] for f in os.listdir(notes) if f.startswith('llr-')), key=lambda n: -1 if n == 'first' else int(n))
    for n in names[:2] + names[-1:]:
        l = np.load(f'{notes}/llr-{n}.npy').astype(np.float32) * (1 - 2.0 * bits)
        got = 1 - np.logaddexp(0, -l) / np.log(2)
        print(f'{os.path.basename(notes):<8} {n:>5}: all {got.mean():.3f}   from the middle out ' + ' '.join(f'{got[where == r].mean():.2f}' for r in range(8)) + '   red, green, blue ' + ' '.join(f'{got[colour == c].mean():.2f}' for c in range(3)))
        share = lambda q, k: 1 - np.logaddexp(0, -k * l[q]).mean() / np.log(2)
        best = [max(np.geomspace(.05, 3, 40), key=lambda k: share(where == r, k)) for r in range(8)]
        print(f'{"":>16} at the right strength {sum(share(where == r, k) * (where == r).mean() for r, k in enumerate(best)):.3f}   ' + ' '.join(f'{share(where == r, k):.2f} (x{k:.2f})' for r, k in enumerate(best)))
