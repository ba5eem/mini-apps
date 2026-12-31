#!/usr/bin/env python3
"""How far off are the views of the usual way and of find.py, and how well do the known cells agree on each?  For the rule in ../read.py by which one is taken for the other.  SIMULATION ONLY.

    python3 which-way.py FOLDER ...        folders that ../trial.py left with KEEP=1: given/0.dng and places-1.npz, which says where each 8th green photosite really looks

The reader sees the photo alone; the true places are used here only to say how far off a view is.  off: cells of the picture, typical and worst, over all of the code, before any known cell is followed.
"""
import importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('anylens_read', os.path.join(HERE, '..', 'read.py'))
new = importlib.util.module_from_spec(spec)
spec.loader.exec_module(new)
import numpy as np                                                     # noqa: E402
SIDE = new.SIDE


def off(pl, z, move):
    U, V = z['U'] - move[0], z['V'] - move[1]
    y, x = np.mgrid[0:U.shape[0], 0:U.shape[1]] * 8.
    k = (U > 3) & (V > 3) & (U < SIDE - 3) & (V < SIDE - 3)
    best = None
    for t in range(4):
        u, v = pl.turned(t).back(x[k] + 1, y[k])
        d = np.hypot(u - U[k], v - V[k])
        if best is None or np.median(d) < best[0]:
            best = float(np.median(d)), float(d.max())
    return best


for d in sys.argv[1:]:
    photo = next(f'{d}/given/{n}' for n in sorted(os.listdir(f'{d}/given')))
    z = np.load(f'{d}/places-1.npz')
    rd = new.Reader(photo)
    whole, seen = (rd.v, rd.sites), rd.img
    print(os.path.basename(d))
    for way, f in (('usual', new.usual), ('find.py', new.find.find)):
        for frame, m, fit in f(seen):
            rd.cut_out(frame, whole)
            q, k, r = new.trust.Reader.which(rd, new.trust.one.FIRST)
            o = off(frame, z, (37, 30) if '-phone-' in d else (0, 0))
            print(f'  {way:8s} fit {fit:.3f}  known cells agree {q:.3f} ({r})  off {o[0]:.2f} typical, {o[1]:.2f} at worst')
    sys.stdout.flush()
