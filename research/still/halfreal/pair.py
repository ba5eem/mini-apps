#!/usr/bin/env python3
"""One pair (or the 0.5x photo of a triple) -> a small file for the next steps, kept outside the repository.

    python3 -I pair.py KIND PHOTO SHOWN OUT.npz          KIND: smooth (the shown picture was only turned and slanted, UHDM and pretend pairs), flow (DCID, 1x), wide (DCID, 0.5x)

Lays the shown picture on the photo (lay.py), undoes the photo's tone curve and mix of colours, and writes both in the shown picture's terms.
"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
import lay as L, learn as Q
STEPS = ((300, 1.2, 64), (150, 1.2, 64))


def make(kind, photo, shown, out, say=None):
    P, S = L.light(photo), L.light(shown)
    full = P.shape[:2]
    where, base = (0, 0, *full), None
    if kind == 'wide':
        where, base, f = L.lay_wide(P @ L.W3, S @ L.W3, say=say)
        P = P[where[0]:where[0] + where[2], where[1]:where[1] + where[3]]
        f = L.ripple(P @ L.W3, S @ L.W3, f, 30, soft=1.0, say=say, base=base)
    else:
        f = L.lay(P @ L.W3, S @ L.W3, STEPS, say)
        if kind == 'flow':
            f = L.ripple(P @ L.W3, S @ L.W3, f, 40, say=say)
    X = L.put(S, f, 5, base)
    m = Q.mixed(P, X)
    lin = m.use(P)
    d = f.map()
    ok = ~(ndi.maximum_filter((P.max(-1) > .965) | (X.max(-1) > .98), 9) | ndi.maximum_filter(P.max(-1) < .004, 9))         # burnt out or black places say nothing
    np.savez(out, P=lin.astype(np.float16), X=X.astype(np.float16), ok=ok, d=np.stack(d)[:, ::8, ::8], where=where, full=full, base=base or L.BASE, at=m.at, to=m.to, M=m.M, o=m.o, left=m.left, kind=kind)
    return m


if __name__ == '__main__':
    kind, photo, shown, out = sys.argv[1:5]
    t = time.time()
    lines = []
    m = make(kind, photo, shown, out, lines.append)
    print(os.path.basename(photo), '|', lines[-1], '|', [l for l in lines if l.startswith('knots')][-1], f'| mix left {m.left:.3f} | {time.time() - t:.0f} s', flush=True)
