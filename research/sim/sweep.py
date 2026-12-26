"""Sweeps for the capacity check.  SIMULATION ONLY - not a measurement.

    python3 sweep.py blur     every layout against blur          -> results/out_blur.json
    python3 sweep.py slip     alignment error the reader misses  -> results/out_slip.json
    python3 sweep.py size     how many cells across is best      -> results/out_size.json

Print the tables with tables.py.  Run on 22 December 2026 for the review of the 100 KB proposal.
"""
import os
RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
import json, sys, itertools
from multiprocessing import Pool
import numpy as np
import sim

BLURS = [0.6, 1.0, 1.4, 1.8, 2.2, 2.6, 3.0, 3.5]


def job(a):
    kind, args, m, blur, noise, slip = a
    try:
        if kind == 'rgb':
            r = sim.run_rgb(args[0], args[1], m, blur, noise, slip)
            return (a, r['total'], r['bits'], r['err'])
        r = sim.run_dual(args[0], args[1], args[2], m, blur, noise, slip)
        return (a, r['total'], [r['bits_y']] + r['bits_c'], [r['err_y']] + r['err_c'])
    except Exception as e:
        return (a, float('nan'), [], [str(e)])


SCHEMES = {
    '8col@1px':        ('rgb', ((2, 2, 2), 1)),
    '8col@2px':        ('rgb', ((2, 2, 2), 2)),
    '27col@1px':       ('rgb', ((3, 3, 3), 1)),
    '64col@1px':       ('rgb', ((4, 4, 4), 1)),
    'G4,RB2@1px':      ('rgb', ((2, 4, 2), 1)),
    'dual Y4 C4':      ('dual', (4, 4, 0.1125)),
    'dual Y6 C4':      ('dual', (6, 4, 0.1125)),
    'dual Y4 C8':      ('dual', (4, 8, 0.1125)),
    'dual Y3 C4 a.15': ('dual', (3, 4, 0.15)),
    'dual Y2 C4 a.15': ('dual', (2, 4, 0.15)),
}

if __name__ == '__main__':
    which = sys.argv[1]
    jobs = []
    if which == 'blur':            # every scheme against blur, at 3.75 camera px per screen px (a 720 px code filling a 12 MP frame)
        for noise in (0.012, 0.03):
            for name, (kind, args) in SCHEMES.items():
                for blur in BLURS:
                    jobs.append((kind, args, 3.75, blur, noise, 0.0))
    elif which == 'slip':          # alignment error the receiver does not know about
        for slip in (0.0, 0.1, 0.2, 0.3):
            for name in ('8col@1px', '64col@1px', 'G4,RB2@1px', 'dual Y4 C4', 'dual Y6 C4'):
                kind, args = SCHEMES[name]
                for blur in (1.0, 1.8, 2.6):
                    jobs.append((kind, args, 3.75, blur, 0.02, slip))
    elif which == 'size':          # how many cells across is best when the code fills the same 2,700 camera pixels
        for m in (2.25, 2.7, 3.0, 3.375, 3.75, 4.22, 5.4):
            for name in ('8col@1px', 'G4,RB2@1px', 'dual Y4 C4'):
                kind, args = SCHEMES[name]
                for blur in (0.6, 1.0, 1.4, 1.8, 2.2, 2.6, 3.0):
                    jobs.append((kind, args, m, blur, 0.02, 0.0))
    with Pool(4) as p:
        res = p.map(job, jobs, chunksize=1)
    names = {(k, json.dumps(a)): n for n, (k, a) in SCHEMES.items()}
    out = [{'scheme': names[(a[0], json.dumps(a[1]))], 'm': a[2], 'blur': a[3], 'noise': a[4], 'slip': a[5], 'bits': t, 'parts': parts, 'err': err} for a, t, parts, err in res]
    json.dump(out, open(os.path.join(RESULTS, f'out_{which}.json'), 'w'))
    print('done', len(out))
