#!/usr/bin/env python3
"""Which pairs count (rule.txt) and what each says.      python3 -I pairs.py FOLDER-OR-JSONL [names]

The shift that is still left: what a further local shift explains of the left over brightness on the busiest class with 20,000 pixels (measure.py: "all" against "after shift", judged on blocks that the shift was
not learnt on), over the slope of the picture there (taken as .63 of its detail a pixel, right for waves of 10 pixels).  0: a further shift explains nothing.  A pair counts under .1 pixel.
"names": only the names that count, for build.py and rings.py.
"""
import glob, json, os, sys
import numpy as np


def lines(p):
    return [json.loads(l) for l in open(p)] if os.path.isfile(p) else [json.load(open(f)) for f in sorted(glob.glob(p + '/*.json'))]


def judged(j):
    c = [(i, r) for i, r in enumerate(j['left']['4.4']) if r and r['pixels'] >= 20000]
    if not c:
        return None
    i, r = c[-1]; q = np.array(r['left']); d = r['detail'][0]
    return dict(busy=i, detail=[100 * v for v in r['detail']], left=(100 * q[0]).tolist(), after=(100 * q[:, 0]).tolist(), shift=float(np.sqrt(max(q[0, 0] ** 2 - q[1, 0] ** 2, 0)) / (.63 * d)))


if __name__ == '__main__':
    L = lines(sys.argv[1])
    for j in L:
        t = judged(j); good = t and t['shift'] < .1
        if 'names' in sys.argv:
            good and print(j['name']); continue
        print(f"{j['name']:22s} usable {j['usable']:.2f}, curve and mix left {100 * j['mix_left']:.1f} % | " + (f"class {t['busy']}: shown " + ' '.join(f'{v:5.2f}' for v in t['detail']) + ' left ' + ' '.join(f'{v:5.2f}' for v in t['left']) +
              f" | shift still left {t['shift']:.3f} {'' if good else ' DOES NOT COUNT'}" if t else 'nothing busy enough: DOES NOT COUNT'))
    if 'names' not in sys.argv:
        print('\nMedians over the pairs that have the busiest class (left over at the size of a cell of 4.4 pixels, % of white)')
        for g in ('w_', 'm_', 'u_', 'c_iph', 'p_', 'pu_'):
            T = [t for t in (judged(j) for j in L if j['name'].startswith(g)) if t and t['busy'] == 4]
            if T:
                m = lambda k: ' '.join(f'{v:5.2f}' for v in np.median([t[k] for t in T], 0))
                print(f"  {g:6s} {len(T):2d} pairs | shown Y RY BY {m('detail')} | left {m('left')} | of brightness left after a further shift, + strength, + softness {m('after')[6:]} | shift {np.median([t['shift'] for t in T]):.2f}")
