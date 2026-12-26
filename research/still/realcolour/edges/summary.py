#!/usr/bin/env python3
"""Every photo a line, and the middle of each set.

    python3 summary.py results "" > results/summary.txt          the real photos
    python3 summary.py results -sim > results/made-up.txt        the made-up ones, against what was put in

A colour figure is counted if leaving out a fifth of the tiles moves it by no more than .6 pixels, if the colour comes through with .5 to 1.6 of its size at the coarse end, and if the fit
explains at least 3% of the photo's own colour detail.  These three rules were written down after four photos had been seen and before the other 36.  Not counted ones are shown in brackets.
"""
import json, os, sys
import numpy as np
import sim
R, E = sys.argv[1], sys.argv[2]
C3 = ('Y', 'RY', 'BY')


def read(f):
    out = {}
    p = f'{R}/{f}.jsonl'
    if os.path.exists(p):
        for l in open(p):
            q = json.loads(l); out[q['name']] = q
    return out


D = {k: read(k) for k in [a + E + b for a in ('fir', 'local', 'edges') for b in ('', '-coded')]}
fine = lambda q: q['sure'] is not None and q['sure'] <= .6 and .5 < q['gain'] < 1.6 and q['left'] < .97
mark = lambda q, v: f'{v:5.2f}' if fine(q) else f'({v:.2f})'.rjust(5)
root = lambda v: float(np.sign(v) * np.sqrt(abs(v)))


def one(q, k):
    e = q[k]
    ok = e.get('one') is not None and e.get('sure') is not None and e['sure'] <= .6 and e['places'] >= 15
    return (e['one'], ok, e['places']) if e.get('one') is not None else (np.nan, False, e.get('places', 0))


def mid(v):
    v = np.array([x for x in v if np.isfinite(x)])
    return f'{np.median(v):.2f} ({np.percentile(v, 10):.2f} to {np.percentile(v, 90):.2f}, {len(v)})' if len(v) else '-'


FB = np.array([.02, .03, .04, .05, .06, .08, .10, .12, .14, .16, .18, .20, .22, .25, .28, .30])
CB = np.array([.02, .035, .05, .07, .09, .11, .135, .16, .19, .22, .26, .30])
names = [n for n in D['local' + E] if all(n in D[k] for k in D)]

if E == '-sim':
    print('SIMULATED photos: sigma put in (brightness, R - Y, B - Y), and what each way found.  "coded": the smear, or the measure, is on coded values and not on light.')
    print('Local: local.py.  Filter: the straight filter of fir.py.  Edges: "one blur" of edges.py, colour-only edges.  Cases starting with s: the shown file was softened by its makers, see sim.py.')
    err = {}
    for n in names:
        case = n.split('-')[1]
        t = sim.CASES[case]
        coded = case in ('ga', 'gb', 'gc', 'xg')
        a, b, f, g, e, h = [D[k + E + c][n] for k in ('local', 'fir', 'edges') for c in ('', '-coded')]
        print(f"{n[4:]:<26} in {t[0]:.1f} {t[1]:.1f} {t[2]:.1f}{' coded' if coded else ' light'} | local, light: " + ' '.join(mark(a[k], a[k]['sigma']) for k in C3) + ' coded: ' + ' '.join(mark(b[k], b[k]['sigma']) for k in C3) +
              ' | filter, light: ' + ' '.join(f"{f[k]['sigma']:5.2f}" for k in C3) + ' coded: ' + ' '.join(f"{g[k]['sigma']:5.2f}" for k in C3) +
              ' | edges, light: ' + ' '.join(('{:5.2f}' if o[1] else '({:.2f})').format(o[0]) for o in (one(e, k) for k in ('Y', 'RY only', 'BY only'))) + ' coded: ' + ' '.join(('{:5.2f}' if o[1] else '({:.2f})').format(o[0]) for o in (one(h, k) for k in ('Y', 'RY only', 'BY only'))))
        for k, tt in zip(C3, t):
            nm = 'brightness' if k == 'Y' else 'colour'
            fam = 'softened by the makers' if case[0] == 's' else ('smeared as coded' if coded else 'smeared as light')
            for what, q in (('local light', a), ('local coded', b)):
                if fine(q[k]): err.setdefault((nm, fam, what), []).append(q[k]['sigma'] - tt)
            for what, q in (('filter light', f), ('filter coded', g)):
                err.setdefault((nm, fam, what), []).append(q[k]['sigma'] - tt)
            kk = 'Y' if k == 'Y' else k + ' only'
            for what, q in (('edges light', e), ('edges coded', h)):
                o = one(q, kk)
                if o[1]: err.setdefault((nm, fam, what), []).append(o[0] - tt)
    print('\nFound less put in: middle (a tenth below to a tenth above, how many)')
    for k in sorted(err):
        print(f'  {k[0]:<10} {k[1]:<24} {k[2]:<13} {mid(err[k])}')
    sys.exit()

print('MEASURED.  Sigma of the Gaussian that takes the shown file to the photo, pixels of the photo.  dcid: iPhone 14 Pro.  uhdm: iPhone XR or 13.  Three numbers: brightness, R - Y, B - Y.')
print(__doc__.split('\n\n')[2].replace('\n', ' '))
print('light: measured on light.  coded: on coded values, where phones smear colour; the better figure for colour (see notes.md).\n')
col = {}
for st in ('dcid', 'uhdm'):
    for n in sorted(x for x in names if x.startswith(st)):
        a, b, f, g, e, h = [D[k + E + c][n] for k in ('local', 'fir', 'edges') for c in ('', '-coded')]
        ee, hh = [[one(q, k) for k in ('Y', 'RY only', 'BY only')] for q in (e, h)]
        sh = lambda v: ' '.join((f'{o[0]:5.2f}' if o[1] else f'({o[0]:.2f})').replace('(nan)', '    -') + f'[{o[2]}]' for o in v)
        print(f"{n:<20}{a['tiles']:3d} tiles | local, light " + ' '.join(mark(a[k], a[k]['sigma']) for k in C3) + ' | coded ' + ' '.join(mark(b[k], b[k]['sigma']) for k in C3) + ' +-' + ' '.join(f"{9 if b[k]['sure'] is None else b[k]['sure']:.2f}" for k in C3) + ' size ' + ' '.join(f"{b[k]['gain']:.2f}" for k in C3) +
              ' | filter, light ' + ' '.join(f"{f[k]['sigma']:.2f}" for k in C3) + ' coded ' + ' '.join(f"{g[k]['sigma']:.2f}" for k in C3) + f' | edges, light {sh(ee)} coded {sh(hh)}')
        for c, q in (('light', a), ('coded', b)):
            for k in C3:
                col.setdefault((st, 'local', c, k), []).append(q[k]['sigma'] if fine(q[k]) else np.nan)
                col.setdefault((st, 'H', c, k), []).append(q[k]['H'] if fine(q[k]) else [np.nan] * 12)
        for c, q in (('light', f), ('coded', g)):
            for k, k2 in zip(C3, (a, b)):
                pass
            for k in C3:
                col.setdefault((st, 'filter', c, k), []).append(q[k]['sigma'])
                col.setdefault((st, 'FH', c, k), []).append(q[k]['H'])
                if q['middling'] >= 3:
                    col.setdefault((st, 'noise', c, k), []).append(q[k]['noise'])
        for c, v in (('light', ee), ('coded', hh)):
            for k, o in zip(C3, v):
                col.setdefault((st, 'edges', c, k), []).append(o[0] if o[1] else np.nan)
    print()
for st in ('dcid', 'uhdm'):
    print(f'{st}: middle of the photos (a tenth below to a tenth above, photos counted)')
    for what in ('local', 'filter', 'edges'):
        for c in ('light', 'coded'):
            print(f'  {what:<7}{c:<6} ' + '   '.join(f"{'brightness' if k == 'Y' else k[0] + ' - Y'} {mid(col[st, what, c, k])}" for k in C3 if (st, what, c, k) in col))
    for c in ('light', 'coded'):
        for k in C3:
            v = np.array(col[st, 'H', c, k], float)
            v = v[np.isfinite(v[:, 0])]
            if len(v):
                print(f"  comes through, {c}, {'brightness' if k == 'Y' else k[0] + ' - Y'} (local, {len(v)} photos): " + '  '.join(f'{f:g}: {np.median(q):.2f} ({np.percentile(q, 10):.2f} to {np.percentile(q, 90):.2f})' for f, q in zip(CB, v.T)))
    for c in ('light', 'coded'):
        for k in C3:
            v = np.array(col.get((st, 'noise', c, k), []), float)
            if len(v):
                print(f"  not explained, {c}, {'brightness' if k == 'Y' else k[0] + ' - Y'} ({len(v)} photos), % of white a pixel: " + '  '.join(f'{f:g}: {100 * np.median(q):.1f} ({100 * np.percentile(q, 10):.1f} to {100 * np.percentile(q, 90):.1f})' for f, q in zip(FB, v.T)))
