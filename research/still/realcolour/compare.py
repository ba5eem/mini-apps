#!/usr/bin/env python3
"""Real photos against pretend photos of the same shown pictures, by both measurers' own measures.  Reads results/*.jsonl (run.sh) and the measurers' own result files.

    python3 compare.py > results/compare.txt

Colour sigmas are given as each measure finds them (nothing put right), for real and pretend alike, so a fault of the measure falls out of the comparison.
"the colour= that fits": between the pretend photos of the same picture, sigma squared is taken as a straight line in colour= squared, and read off where the real photo's sigma lies.  0 means that even
colour=0 is softer than the real photo.  Beyond the largest colour= tried the last line is carried on.
A fit is left out where its measurer's own rule leaves it out (waves: table.py works(); edges: bits.py fine()).
"""
import importlib.util, json, os, sys
import numpy as np
np.seterr(all='ignore')
HERE = os.path.dirname(os.path.abspath(__file__))


def load(folder, name):
    p = os.path.join(HERE, folder, name + '.py')
    sys.path.insert(0, os.path.dirname(p))
    s = importlib.util.spec_from_file_location(folder + '_' + name, p)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    sys.path.pop(0)
    return m


W, E = load('waves', 'table'), load('edges', 'bits')
PICS = [f'dcid_iphone_{n}' for n in ('3_0011', '1_0040', '3_0049', '2_0025', '3_0198', '3_0090')] + [f'uhdm_pair_{n}' for n in ('19_0162', '15_0020', '15_0091', '16_0044', '22_0156', '18_0018')]
CAMS = ('near,colour=0', 'near,colour=1.5', 'near,colour=2.2', 'near,colour=3.0', 'near,colour=1.5,coded=1', 'near,colour=3.0,coded=1', 'maker', 'maker,colour=1.5', 'maker,colour=2.2', 'maker,colour=3.0')
CELLS = (6, 5, 4.4, 4)


def lines(*path):
    p = os.path.join(HERE, *path)
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []


wave, local, fir, firl = {}, {}, {}, {}
for f, k in (('photos-14pro', 'dcid_'), ('photos-xr13', 'uhdm_')):
    for q in lines('waves', 'results', f + '.jsonl'):
        if q.get('steps'):
            wave[k + q['photo']] = q
own_w = set(wave)
for q in lines('results', 'waves.jsonl'):
    if q.get('steps'):
        n = q['photo'].replace('_photo.jpg', '')
        wave[n + (' again' if n in own_w else '')] = q
for d, f in ((local, 'local-coded'), (fir, 'fir-coded'), (firl, 'fir')):
    for q in lines('edges', 'results', 'raw', f + '.jsonl'):
        d[q['name']] = q
    own_e = set(d)
    for q in lines('results', f + '.jsonl'):
        d[q['name'] + (' again' if q['name'] in own_e else '')] = q


def sw(n, c):                                                                # waves: Cr, Cb
    q = wave.get(n)
    return q['steps'][c]['sigma'] if q and W.works(q, c) else np.nan


def se(n, c):
    q = local.get(n)
    return q[c]['sigma'] if q and E.fine(q[c]) else np.nan


def fits(real, c, s):
    """c: values of colour=, s: sigma found for each.  -> colour= that gives real."""
    k = [i for i in range(len(c)) if np.isfinite(s[i])]
    c, s = np.array(c, float)[k] ** 2, np.array(s, float)[k] ** 2
    if len(k) < 2 or not np.isfinite(real):
        return np.nan
    r = real * real
    if r <= s[0]:
        return 0.
    for i in range(1, len(s)):
        if r <= s[i] or i == len(s) - 1:
            return float(np.sqrt(max(0, c[i - 1] + (r - s[i - 1]) * (c[i] - c[i - 1]) / max(s[i] - s[i - 1], 1e-6))))


def mid(v, d=2):
    v = np.array(v, float); v = v[np.isfinite(v)]
    return f'{np.median(v):.{d}f} ({np.percentile(v, 10):.{d}f} to {np.percentile(v, 90):.{d}f}; {len(v)})' if len(v) else '-'


w4 = lambda v: '  x ' if not np.isfinite(v) else f'{v:4.2f}'
LADDER = [('near,colour=0', 0), ('near,colour=1.5', 1.5), ('near,colour=2.2', 2.2), ('near,colour=3.0', 3.0)]


def part1():
    print('1. THE SAME PHOTO BY BOTH MEASURES (MEASURED).  Sigma as found.  brightness | red minus brightness | blue minus brightness')
    print(f"{'photo':<24} waves               edges")
    D = []
    for p in PICS:
        a = [wave[p]['sigma']['Y'] if p in wave else np.nan, sw(p, 'Cr'), sw(p, 'Cb')]
        b = [local[p]['Y']['sigma'] if p in local else np.nan, se(p, 'RY'), se(p, 'BY')]
        D.append(np.array(a) - b)
        print(f"{p:<24} {'  '.join(map(w4, a))}    {'  '.join(map(w4, b))}")
    D = np.array(D)
    print('waves less edges, middle (a tenth below to a tenth above; photos): ' + '   '.join(mid(D[:, k]) for k in range(3)))
    for n in sorted(set(wave) | set(local)):
        if n.endswith(' again'):
            o = n[:-6]
            if n in wave:
                print(f"run again, {o}: waves was {wave[o]['sigma']['Y']:.2f} {sw(o, 'Cr'):.2f} {sw(o, 'Cb'):.2f}, is {wave[n]['sigma']['Y']:.2f} {sw(n, 'Cr'):.2f} {sw(n, 'Cb'):.2f}")
            if n in local:
                print(f"run again, {o}: edges was {local[o]['Y']['sigma']:.2f} {se(o, 'RY'):.2f} {se(o, 'BY'):.2f}, is {local[n]['Y']['sigma']:.2f} {se(n, 'RY'):.2f} {se(n, 'BY'):.2f}")


def part2():
    print('\n2. REAL AGAINST PRETEND, SAME PICTURES.  Sigma as found: real (MEASURED), then the pretend cameras (SIMULATED)')
    F = {}
    for what, f, cs in (('waves', sw, ('Cr', 'Cb')), ('edges', se, ('RY', 'BY'))):
        for c in cs:
            print(f"\n{what}, {'red' if c in ('Cr', 'RY') else 'blue'} minus brightness")
            print(f"{'photo':<24} real | " + ' | '.join(x.replace('colour=', '').replace('coded=1', 'coded') for x in CAMS) + ' | colour= that fits (near.py)')
            for p in PICS:
                v = [f(f'{x}_{p}', c) for x in CAMS]
                q = fits(f(p, c), [k for _, k in LADDER], [f(f'{x}_{p}', c) for x, _ in LADDER])
                F[what, c, p] = q
                print(f'{p:<24} {w4(f(p, c))} | ' + ' '.join(map(w4, v)) + f' | {w4(q)}')
            print(f"{'middle':<24} {np.nanmedian([f(p, c) for p in PICS]):4.2f} | " + ' '.join(w4(np.nanmedian([f(f'{x}_{p}', c) for p in PICS])) for x in CAMS))
    print('\nbrightness, sigma as found: real and pretend, middle over the pictures')
    for what, d, g in (('waves', wave, lambda q: q['sigma']['Y']), ('edges', local, lambda q: q['Y']['sigma'])):
        print(f'  {what}: ' + '   '.join(f"{x or 'real'} {np.nanmedian([g(d[k]) if (k := (x + '_' if x else '') + p) in d else np.nan for p in PICS]):.2f}" for x in ('',) + CAMS))
    print('\nTHE colour= OF near.py THAT FITS, middle over the photos (a tenth below to a tenth above; how many)')
    for st, name in (('dcid', 'iPhone 14 Pro'), ('uhdm', 'iPhone XR or 13'), ('', 'all')):
        for what, cs in (('waves', ('Cr', 'Cb')), ('edges', ('RY', 'BY'))):
            print(f'  {name:<16} {what}: ' + '   '.join(f"{n} {mid([F[what, c, p] for p in PICS if p.startswith(st)])}" for n, c in zip(('red', 'blue'), cs)) + '   both ' + mid([F[what, c, p] for c in cs for p in PICS if p.startswith(st)]))
        print(f'  {name:<16} both measures together: ' + mid([F[k] for k in F if k[2].startswith(st)]))
    one = [np.nanmedian([v for k, v in F.items() if k[2] == p]) for p in PICS]
    print('  one figure a photo (the middle of its two to four): ' + '  '.join(f'{p[5:]} {v:.2f}' for p, v in zip(PICS, one)) + '      together ' + mid(one) + f', lowest {min(one):.2f}, highest {max(one):.2f}')
    return F


def part3():
    print('\n3. ALL 28 AND 40 REAL PHOTOS, by the middle of what the pretend photos of the twelve pictures gave (sigma found at each colour=; MEASURED against SIMULATED)')
    for what, d, f, cs in (('waves', wave, sw, ('Cr', 'Cb')), ('edges', local, se, ('RY', 'BY'))):
        for c in cs:
            s = [np.nanmedian([f(f'{x}_{p}', c) for p in PICS]) for x, _ in LADDER]
            for st in ('dcid', 'uhdm'):
                N = [n for n in d if n.startswith(st) and not n.endswith('again')]
                N = [n for n in N if n in (own_w if what == 'waves' else own_e)]
                r = [f(n, c) for n in N]
                print(f"  {what} {c} {st}: sigma found {mid(r)}   colour= {mid([fits(v, [k for _, k in LADDER], s) for v in r])}      (pretend, as found: " + ' '.join(f'{k}: {v:.2f}' for (_, k), v in zip(LADDER, s)) + ')')


def part3b():
    print("\n   The maker's camera (../nearer/verify/harsh.py, \"all\"), its own colour= (../zoom/trial.py, on the numbers), read off for the twelve real photos by the middle of its pretend photos (colour=0 on all pictures, 1.5 and 3 on four)")
    for what, f, cs in (('waves', sw, ('Cr', 'Cb')), ('edges', se, ('RY', 'BY'))):
        for c in cs:
            s = [np.nanmedian([f(f'{x}_{p}', c) for p in PICS]) for x in ('maker', 'maker,colour=1.5', 'maker,colour=3.0')]
            print(f'  {what} {c}: colour= ' + mid([fits(f(p, c), [0, 1.5, 3], s) for p in PICS]) + '      (pretend, as found: ' + ' '.join(f'{q:.2f}' for q in s) + ')')


def part4():
    print('\n4. SHARE THAT COMES THROUGH, middle over the same pictures.  waves: in the bands of steps.py; edges: at the finenesses of local.py')
    for c in ('Cr', 'Cb'):
        print(f"  waves {c} at " + ' '.join(f'{v:6.3f}' for v in W.ST.CENTRE))
        for st in ('dcid', 'uhdm'):
            for x in ('',) + CAMS:
                v = [W.share(wave[k], c) for p in PICS if p.startswith(st) and (k := (x + '_' if x else '') + p) in wave and W.works(wave[k], c)]
                if v:
                    print(f"    {st} {x or 'REAL':<24}" + ' '.join(f'{q:6.2f}' for q in np.median(v, 0)) + f'   ({len(v)})')
    L = load('edges', 'local')
    for c in ('RY', 'BY', 'Y'):
        print(f"  edges {c} at " + ' '.join(f'{v:6.3f}' for v in L.C))
        for st in ('dcid', 'uhdm'):
            for x in ('',) + CAMS:
                v = [local[k][c]['H'] for p in PICS if p.startswith(st) and (k := (x + '_' if x else '') + p) in local and (c == 'Y' or E.fine(local[k][c]))]
                if v:
                    print(f"    {st} {x or 'REAL':<24}" + ' '.join(f'{q:6.2f}' for q in np.median(v, 0)) + f'   ({len(v)})')


def part5():
    print('\n5. NOT EXPLAINED BY THE SHOWN PICTURE, places of middling detail, amplitude for each cycle a pixel, % of white, middle over the same pictures')
    f = np.array([.03, .05, .07, .10, .125, .15, .20])
    print('  waves (in light; colour as before the last saving; its own floor for colour is 1.6 to 3.2, SIMULATED by its writer) at ' + ' '.join(f'{v:5.3f}' for v in f))
    for st in ('dcid', 'uhdm'):
        for x in ('',) + CAMS:
            v = []
            for p in PICS:
                k = (x + '_' if x else '') + p
                if p.startswith(st) and k in wave and all(W.works(wave[k], c) for c in ('Cr', 'Cb')):
                    N = W.noise(wave[k])
                    v.append([[100 * np.sqrt(np.exp(np.interp(q, W.V.MID, np.log(N[:, c, c])))) for q in f] for c in range(3)])
            if v:
                v = np.median(v, 0)
                print(f"    {st} {x or 'REAL':<24}" + ' | '.join(n + ' ' + ' '.join(f'{q:5.2f}' for q in v[c]) for c, n in enumerate(('Y', 'R-Y', 'B-Y'))))
    print('  edges (coded values, after the last saving) at ' + ' '.join(f'{v:5.3f}' for v in f))
    for st in ('dcid', 'uhdm'):
        for x in ('',) + CAMS:
            v = [[100 * np.interp(f, E.FB, fir[k][c]['noise']) for c in E.C3] for p in PICS if p.startswith(st) and (k := (x + '_' if x else '') + p) in fir and fir[k]['middling'] >= 3]
            if v:
                n, v = len(v), np.median(v, 0)
                print(f"    {st} {x or 'REAL':<24}" + ' | '.join(m + ' ' + ' '.join(f'{q:5.2f}' for q in v[c]) for c, m in enumerate(('Y', 'R-Y', 'B-Y'))) + f'   ({n})')


def part5b():
    print('\n   How many times as much is unexplained in the real photo as in the pretend photo of the same picture, middle over the pictures (lowest to highest), at .07 .10 .15 .20 cycles a pixel, in light')
    f = np.array([.07, .10, .15, .20])
    def waves(q, c):
        N = np.array(q['N'])
        return np.sqrt(np.exp(np.interp(f, W.V.MID, np.log(N[:, c, c]))))
    for x in ('near,colour=1.5', 'maker'):
        for what in ('waves', 'edges'):
            for c, n in enumerate(('Y', 'R-Y', 'B-Y')):
                r = []
                for p in PICS:
                    k = f'{x}_{p}'
                    if what == 'waves' and p in wave and k in wave:
                        r.append(waves(wave[p], c) / waves(wave[k], c))
                    if what == 'edges' and p in firl and k in firl:
                        r.append(np.interp(f, E.FB, firl[p][E.C3[c]]['noise']) / np.interp(f, E.FB, firl[k][E.C3[c]]['noise']))
                if r:
                    r = np.array(r)
                    print(f'    real / {x:<16} {what} {n:<4}' + '   '.join(f'{np.median(v):.1f} ({v.min():.1f} to {v.max():.1f})' for v in r.T) + f'   ({len(r)})')


def part7():
    print('\n7. IN LIGHT AND ON CODED VALUES.  The straight filter of edges/fir.py, sigma, middle over the pictures: brightness, R - Y, B - Y in light | the same on coded values')
    for st in ('dcid', 'uhdm'):
        for x in ('',) + CAMS:
            v = [[d[k][c]['tight'] for d in (firl, fir) for c in E.C3] for p in PICS if p.startswith(st) and (k := (x + '_' if x else '') + p) in fir and k in firl]
            if v:
                q = np.median(v, 0)
                print(f"    {st} {x or 'REAL':<24}" + ' '.join(f'{a:5.2f}' for a in q[:3]) + '  | ' + ' '.join(f'{a:5.2f}' for a in q[3:]) + f'   ({len(v)})')


def part8():
    print('\n8. HOW WELL colour= CAN BE READ OFF.  Pretend photos of known colour=, read off as if they were real (SIMULATED)')
    for what, f, cs in (('waves', sw, ('Cr', 'Cb')), ('edges', se, ('RY', 'BY'))):
        S = {(c, p): [f(f'{x}_{p}', c) for x, _ in LADDER] for c in cs for p in PICS}
        for i, (x, true) in enumerate(LADDER):
            own, others = [], []
            for c in cs:
                for p in PICS:
                    v = S[c, p]
                    k = [j for j in range(len(LADDER)) if j != i]
                    if true and true < 3:                                              # by its own picture's other photos
                        own.append(fits(v[i], [LADDER[j][1] for j in k], [v[j] for j in k]))
                    rest = [np.nanmedian([S[c, q][j] for q in PICS if q != p]) for j in range(len(LADDER))]
                    others.append(fits(v[i], [q for _, q in LADDER], rest))
            print(f'  {what}, colour={true}: by the same picture\'s other photos {mid(own)}   by the middle of the other pictures {mid(others)}')
    print('  cameras of another make, read off by the same picture\'s ladder of near.py')
    for x in ('near,colour=1.5,coded=1', 'near,colour=3.0,coded=1', 'maker', 'maker,colour=1.5', 'maker,colour=3.0'):
        for what, f, cs in (('waves', sw, ('Cr', 'Cb')), ('edges', se, ('RY', 'BY'))):
            r = [fits(f(f'{x}_{p}', c), [q for _, q in LADDER], [f(f'{y}_{p}', c) for y, _ in LADDER]) for c in cs for p in PICS]
            print(f'    {x:<24} {what}: ' + mid(r))


def mixed(a, b, w):
    """waves' sum with what comes through from one photo and what is not explained from another."""
    g = [W.through(a, n) for n in ('Cr', 'Cb')]
    return W.K.bits(w, lambda f: np.stack([W.bright(a, f), g[0](f), g[1](f)], -1), W.noise_at(W.noise(b)))[0]


def part9():
    print('\n9. WHERE THE GAP IN BITS COMES FROM (COMPUTED with waves\' sum; cells of 6 / 5 / 4.4 / 4; middle over the same pictures).  Real and near,colour=1.5, parts exchanged')
    ok = lambda q: all(W.works(q, c) for c in ('Cr', 'Cb'))
    for st in ('dcid', 'uhdm', ''):
        P = [p for p in PICS if p.startswith(st) and p in wave and (k := f'near,colour=1.5_{p}') in wave and ok(wave[p]) and ok(wave[k])]
        if P:
            for t, i, j in (('real', 0, 0), ('softness real, the rest pretend', 0, 1), ('softness pretend, the rest real', 1, 0), ('pretend', 1, 1)):
                v = np.median([[mixed((wave[p], wave[f'near,colour=1.5_{p}'])[i], (wave[p], wave[f'near,colour=1.5_{p}'])[j], w) for w in CELLS] for p in P], 0)
                print(f"    {st or 'all':<5} {t:<34}" + '  '.join(f'{q:5.1f}' for q in v) + f'   ({len(P)})')


def ebits(k, grow=False, back=False):
    """edges' sum for one photo; .76 taken off, as waves' sum has it, because evenly spread levels carry so much less."""
    q, n = local[k], fir[k]
    if not all(E.fine(q[c]) for c in ('RY', 'BY')) or n['middling'] < 3:
        return None
    no, co = [n[c]['noise'] for c in E.C3], [n['together'][c] for c in ('Y RY', 'Y BY', 'RY BY')]
    g = E.growth(n['by_tile']) if grow else None
    return [E.bits(w, [E.gauss(q[c]['sigma']) for c in E.C3], E.whole(no) if back else no, co, E.SPREAD['coded'], g) - .76 for w in CELLS]


def part6():
    print('\n6. COMPUTED: bits a cell, red green and blue together, perfect reader, cells of 6 / 5 / 4.4 / 4 camera pixels.  Middle over the same pictures.  The code needs 5.69')
    for t, kw in (('waves, as measured', {}), ("waves, the noise measure's floor taken off", dict(no_floor=True)), ('waves, faults growing with the detail', dict(growing=True)), ('waves, brightness alone', dict(no_colour=True))):
        print('  ' + t)
        for st in ('dcid', 'uhdm'):
            for x in ('',) + CAMS:
                v = [[W.ceiling(wave[k], w, **kw) for w in CELLS] for p in PICS if p.startswith(st) and (k := (x + '_' if x else '') + p) in wave and all(W.works(wave[k], c) for c in ('Cr', 'Cb'))]
                if v:
                    print(f"    {st} {x or 'REAL':<24}" + '  '.join(f'{q:5.1f}' for q in np.median(v, 0)) + f"   at 4.4: {np.min(v, 0)[2]:.1f} to {np.max(v, 0)[2]:.1f}   ({len(v)})")
    for t, kw in (('edges, even noise, less .76', {}), ('edges, colour noise put back, less .76', dict(back=True)), ('edges, growing noise, less .76', dict(grow=True))):
        print('  ' + t)
        for st in ('dcid', 'uhdm'):
            for x in ('',) + CAMS:
                v = [b for p in PICS if p.startswith(st) and (k := (x + '_' if x else '') + p) in local and k in fir and (b := ebits(k, **kw))]
                if v:
                    print(f"    {st} {x or 'REAL':<24}" + '  '.join(f'{q:5.1f}' for q in np.median(v, 0)) + f"   at 4.4: {np.min(v, 0)[2]:.1f} to {np.max(v, 0)[2]:.1f}   ({len(v)})")


def part6b():
    print('\n   Real less pretend, bits a cell at 6 | 4.4 camera pixels, the same picture each time: middle (lowest to highest; pictures)')
    def wbits(k):
        return [W.ceiling(wave[k], w) for w in CELLS] if k in wave and all(W.works(wave[k], c) for c in ('Cr', 'Cb')) else None
    def eb(k):
        return ebits(k, back=True) if k in local and k in fir else None
    for x in ('near,colour=0', 'near,colour=1.5', 'near,colour=3.0', 'maker', 'maker,colour=3.0'):
        for what, f in (('waves', wbits), ('edges', eb)):
            for st in ('dcid', 'uhdm', ''):
                v = np.array([np.subtract(a, b) for p in PICS if p.startswith(st) and (a := f(p)) and (b := f(f'{x}_{p}'))])
                if len(v):
                    print(f"    less {x:<18} {what} {st or 'all':<5}" + ' | '.join(f'{np.median(v[:, i]):5.1f} ({v[:, i].min():.1f} to {v[:, i].max():.1f})' for i in (0, 2)) + f'   ({len(v)})')


def part10():
    print("\n10. WHY THE TWO MEASURERS' BITS DIFFER (COMPUTED from real photos both could use; edges' sum, less .76; sigmas and noise exchanged; cells of 6 / 5 / 4.4 / 4)")
    r = {}
    for p in PICS:
        if p in wave and p in local and all(W.works(wave[p], c) for c in ('Cr', 'Cb')) and all(E.fine(local[p][c]) for c in ('RY', 'BY')) and fir[p]['middling'] >= 3:
            N = W.noise(wave[p])
            M = np.stack([[np.interp(E.FB, W.V.MID, N[:, a, b]) for b in range(3)] for a in range(3)])
            sd = [np.sqrt(M[i, i]) for i in range(3)]
            nw = [q * E.SPREAD['coded'] / E.SPREAD['light'] for q in sd]                  # waves' noise is in light, edges' on coded values: the same share of the spread
            cw = [M[a, b] / sd[a] / sd[b] for a, b in ((0, 1), (0, 2), (1, 2))]
            ne, ce = [fir[p][c]['noise'] for c in E.C3], [fir[p]['together'][c] for c in ('Y RY', 'Y BY', 'RY BY')]
            sw_, se_ = [wave[p]['sigma']['Y'], sw(p, 'Cr'), sw(p, 'Cb')], [local[p][c]['sigma'] for c in E.C3]
            for t, s, n, c in (("edges' sigmas and noise", se_, ne, ce), ("waves' sigmas, edges' noise", sw_, ne, ce), ("edges' sigmas, waves' noise", se_, nw, cw), ("waves' sigmas and noise", sw_, nw, cw)):
                r.setdefault((p[:4], t), []).append([E.bits(w, [E.gauss(v) for v in s], n, c, E.SPREAD['coded']) - .76 for w in CELLS])
    for (st, t), v in sorted(r.items()):
        print(f'    {st} {t:<30}' + '  '.join(f'{q:5.1f}' for q in np.median(v, 0)) + f'   ({len(v)})')


if __name__ == '__main__':
    print('MEASURED: real photos.  SIMULATED: pretend photos.  COMPUTED: sums.  Made by compare.py.\n' + __doc__.split('\n\n', 2)[2].strip() + '\n')
    for f in (part1, part2, part3, part3b, part4, part5, part5b, part6, part6b, part7, part8, part9, part10):
        f()
