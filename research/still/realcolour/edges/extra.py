#!/usr/bin/env python3
"""COMPUTED from the measured sigmas: how much more colour is smeared than brightness, every photo a line.     python3 extra.py results > results/extra.txt

extra = root of (colour sigma^2 - brightness sigma^2), both from local.py, camera pixels.  It is the "colour=" of the pretend cameras: the blur put on the colour differences after all else.
The set makers' softening of the shown file (warp.txt) and the camera's own optics are in both sigmas and drop out.  "less the known fault": the colour sigma less what the made-up photos were
found too wide by, the middle of results/made-up.txt (local, smeared as coded).  - where a sigma could not be counted (rule in summary.py).
"""
import json, sys
import numpy as np
from bits import fine as counted
print(__doc__.split('\n\n')[1])
FAULT = {'': 0.0, '-coded': float(sys.argv[2]) if len(sys.argv) > 2 else .25}
for c in ('-coded', ''):
    D = {q['name']: q for q in map(json.loads, open(f'{sys.argv[1]}/local{c}.jsonl'))}
    print(f"\n{'On coded values (known fault taken: %.2f)' % FAULT[c] if c else 'In light (the made-up photos show this one to come out too sharp when the smear is on coded values)'}")
    pool = {}
    for n in sorted(D):
        q, line = D[n], f'{n:<22}'
        for k, t in (('RY', 'R - Y'), ('BY', 'B - Y')):
            if counted(q[k]) and counted(q['Y']):
                b, s = q['Y']['sigma'], q[k]['sigma']
                e = [np.sqrt(max(v ** 2 - b ** 2, 0)) for v in (s, s - FAULT[c])]
                pool.setdefault((n[:4], t), []).append(e)
                line += f'  {t}: brightness {b:.2f} colour {s:.2f} extra {e[0]:.2f}' + (f' less the known fault {e[1]:.2f}' if c else '')
            else:
                line += f'  {t}: -' + ' ' * 60
        print(line)
    for (st, t), v in sorted(pool.items()):
        v = np.array(v)
        print(f"  {st} {t}: middle of {len(v)} photos {np.median(v[:, 0]):.2f} (a tenth below {np.percentile(v[:, 0], 10):.2f}, a tenth above {np.percentile(v[:, 0], 90):.2f})" + (f"; less the known fault {np.median(v[:, 1]):.2f} ({np.percentile(v[:, 1], 10):.2f} to {np.percentile(v[:, 1], 90):.2f})" if c else ''))
