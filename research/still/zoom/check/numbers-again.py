#!/usr/bin/env python3
"""The numbers of ../README.md worked out again from the result files, and the geometry, the light and the noise of ../trial.py from published sizes.

    python3 numbers-again.py        a second or two.  No photo is made and no reader is run.  (Not called numbers.py: numpy asks Python for a "numbers" of its own, and would get this file.)

Written by someone who made nothing in this folder.  It imports nothing from ../trial.py, ../sizes.py, ../counts.py or ../table.py.  "README" is what ../README.md says,
"files" what comes out here.  A line that starts with DIFFERS is one where the two are not the same.
The results are SIMULATED.  The sums are COMPUTED.  What the published pages say was looked up by hand: numbers.txt has that part."""
import json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
UP = os.path.join(HERE, '..')
bad = 0


def rows(name):
    path = os.path.join(UP, name)
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []


def words(d):
    return ' '.join([str(d['seed']), d['rung'], d['screen'], d['camera'], str(d['photos'])] + d['changed'])


def listed(name):
    """-> the lines of a list that are to be run, each with its part."""
    out, part = [], '-'
    for l in open(os.path.join(UP, name)):
        m = re.match(r'#\s+([A-Z]|\d)\. ', l)
        part = m[1] if m else part
        l = ' '.join(l.split('#')[0].split())
        if l:
            out.append((part, l))
    return out


def say(what, readme, files, same=None):
    global bad
    same = readme == files if same is None else same
    bad += not same
    print(f"  {'agrees ' if same else 'DIFFERS'}  {what}: README {readme}; files {files}")


def span(v, n=2):
    a, b = f'{min(v):.{n}f}', f'{max(v):.{n}f}'
    return a if a == b else f'{a} to {b}'


first = lambda d: d['first'][-1] if d['first'] else None
best = lambda d: max(d['carried']) if d['carried'] else None
yes = lambda ds: sum(d['read'] == 'yes' for d in ds)
made = lambda d, k=0: [l for l in d['made'] if ' bytes, ' in l][k]


def facts(d, k=0):
    t = made(d, k)
    g = lambda p: float(re.search(p, t)[1])
    return dict(mm=g(r'from (\d+) mm'), m=g(r', m ([\d.]+)'), corner=g(r'corner at (\d+) deg'), blur=g(r'blur ([\d.]+) in the middle'), noise=g(r'noise ([\d.]+)'), tilt=tuple(map(float, re.search(r'tilt (-?[\d.]+) (-?[\d.]+)', t).groups())),
                turn=g(r'turn (-?[\d.]+)'), off=tuple(map(float, re.search(r'off (-?[\d.]+) (-?[\d.]+)', t).groups())), hand=g(r'hand ([\d.]+)'), smear=g(r'smear ([\d.]+)'), size=int(g(r'file (\d+)')),
                inside=int(re.search(r'corners are (-?\d+) cells', d['made'][2 * 0])[1]), focus=float(re.search(r'focus ([+-][\d.]+) mm', d['made'][0])[1]))


L = {n: rows(n + '.jsonl') for n in ('count', 'count-three', 'break', 'big', 'more')}
print('1. IS EVERY LINE OF EVERY LIST THERE, ONCE?')
for n, ds in L.items():
    want, have = [l for _, l in listed(n + '.jobs')], [words(d) for d in ds]
    print(f"  {n + '.jobs':17s} {len(want)} lines ({len(set(want))} different), {len(have)} results; without a result: {[w for w in want if w not in have] or 'none'}; twice: {[w for w in set(have) if have.count(w) > 1] or 'none'}; "
          f"not in the list: {[h for h in have if h not in want] or 'none'}; stopped by a signal or for time: {sum(bool(d['stopped']) for d in ds)}; wrong bytes: {sum(d['read'] == 'WRONG' for d in ds)}; reader {sorted({d['reader'] for d in ds})}")
want = [' '.join([w[0], w[1], w[2], w[3], '3'] + w[5:]) for p, w in ((p, l.split()) for p, l in listed('count.jobs')) if p in 'ACF' and w[3][-1] == '2'
        and next(d for d in L['count'] if words(d) == ' '.join(w))['read'] != 'yes']
print('  count-three.jobs by its rule (parts A, C and F, a 2x camera, not read from one photo), made again here:', 'the same' if sorted(want) == sorted(l for _, l in listed('count-three.jobs')) else want)
r = open(os.path.join(UP, 'results.txt')).read()
for n, ds in L.items():
    title = {'count': 'THE COUNT.  The', 'count-three': 'THE COUNT, three', 'break': 'ONE FLAW', 'big': 'ROUGH', 'more': 'TRIED AFTER'}[n]
    m = re.search(re.escape(title) + r'.*?: (\d+) lines', r)
    say(f'lines of {n}.jsonl that results.txt shows ("every trial in one table")', int(m[1]) if m else 0, len(ds))

part = {l: p for p, l in listed('count.jobs')}
C = L['count']
for d in C:
    d['part'] = part[words(d)]
get = lambda p, screen=None, camera=None, w=None, rung=None: [d for d in C if d['part'] in p and (not screen or d['screen'] == screen) and (not camera or d['camera'] == camera) and (w is None or d['changed'] == w.split()) and (not rung or d['rung'] == rung)]
find = lambda n, w: next(d for d in L[n] if words(d) == w)

print('\n2. THE ANSWER AND THE COUNT')
say('photos or sets, read', (55, 30), (len(C), yes(C)))
say('part A, all', '12 of 15', f'{yes(get("A"))} of {len(get("A"))}')
say('part B', '0 of 5', f'{yes(get("B"))} of {len(get("B"))}')
say('part C', '3 of 6', f'{yes(get("C"))} of {len(get("C"))}')
T = '''A exact pro2|2 of 2|0.77 to 0.82|0|5.8
A usual pro2|3 of 3|0.56 to 0.57|5 to 7|5.2 to 5.5
A tablet pro2|3 of 3|0.65 to 0.74|1 to 2|5.1 to 5.2
A phone pro2|2 of 3|0.46 to 0.61|4 to 6|4.3 to 4.5
A laptop pro2|0 of 2|0.62 to 0.64|-|4.9
A desk24 pro2|2 of 2|0.83 to 0.86|0|6.8
B exact pro1|0 of 1|0.33|-|2.9
B usual pro1|0 of 1|0.21|-|2.6
B tablet pro1|0 of 1|0.25|-|2.5
B phone pro1|0 of 1|-|-|2.2
B desk24 pro1|0 of 1|0.54|-|3.4
C exact pro2|1 of 1|0.66|2|5.8
C usual pro2|0 of 1|0.43|-|5.2
C tablet pro2|1 of 1|0.57|5|5.1
C phone pro2|0 of 1|0.44|-|4.5
C laptop pro2|0 of 1|0.45|-|4.9
C desk24 pro2|1 of 1|0.84|0|6.8
D usual pro2 likely|1 of 1|0.69|1|5.2
D desk24 pro2 likely|0 of 1|0.74|-|6.8
D usual pro2 honest|0 of 1|0.58|-|5.2
D tablet pro2 honest|1 of 1|0.83|0|5.1
D phone pro2 honest|1 of 1|0.68|10|4.5
F usual plain2 careful all|1 of 1|0.54|9|5.4
F tablet plain2|1 of 1|0.73|1|5.3
F phone plain2 careful all|1 of 1|0.65|3|4.8
F laptop plain2|0 of 1|0.71|-|5.2
F usual plain1|0 of 1|0.21|-|2.7
F usual plain2 careful all near=150|0 of 1|0.59|-|6.5
F phone plain2 careful all near=150|1 of 1|0.80|0|6.3
G exact pro2|1 of 1|0.91|0|5.8
G usual pro2|1 of 1|0.64|4|5.2
G tablet pro2|1 of 1|0.87|0|5.1
G phone pro2|1 of 1|0.69|4|4.5'''


def row(ds):
    f, y = [first(d) for d in ds if first(d) is not None], [d['rounds'][0] for d in ds if d['read'] == 'yes']
    return '|'.join([f'{yes(ds)} of {len(ds)}', span(f) if f else '-', span(y, 0) if y else '-', span([facts(d)['m'] for d in ds], 1)])


def close(a, b):
    """The same but for the last place, as halves are rounded either way."""
    x, y = re.findall(r'[\d.]+', a), re.findall(r'[\d.]+', b)
    return len(x) == len(y) and re.sub(r'[\d.]+', '', a) == re.sub(r'[\d.]+', '', b) and all(abs(float(p) - float(q)) <= 1.01 * 10. ** -len(p.partition('.')[2]) * ('.' in p) for p, q in zip(x, y))


for l in T.splitlines():
    k, want = l.split('|', 1)
    p, screen, camera, *w = k.split()
    say(k, want, row(get(p, screen, camera, ' '.join(w) if w else None)), close(want, row(get(p, screen, camera, ' '.join(w) if w else None))))
four = [d for d in get('D', w='likely') if d['screen'] in ('exact', 'tablet', 'phone', 'laptop')]
say('D exact, tablet, phone, laptop, likely', '4 of 4|0.79 to 0.93|0|4.5 to 5.8', row(four))
say('E', '0 of 6|0.20 to 0.46|-|4.5 to 6.0', row(get('E')))
say('H (first look of the last photo of each set)', '0 of 3|0.19 to 0.31|-|4.5 to 5.2', row(get('H')), close('0 of 3|0.19 to 0.31|-|4.5 to 5.2', row(get('H'))))
print('  distances in the count, mm, 2x:', span([facts(d)['mm'] for d in C if d['camera'].endswith('2') and 'near=150' not in d['changed'] and 'bad' not in d['changed']], 0), 'with every lens but bad;',
      span([facts(d)['mm'] for d in get('EH')], 0), 'with bad;', span([facts(d)['mm'] for d in C if 'near=150' in d['changed']], 0), 'with near=150.  README, over the table: "20 to 23 cm away"')
bad += 1
print('  DIFFERS  the code\'s corner off the axis, 2x, degrees:', span([facts(d)['corner'] for d in C if d['camera'].endswith('2') and d['screen'] != 'desk24'], 0), 'on small screens,',
      span([facts(d)['corner'] for d in C if d['camera'].endswith('2') and d['screen'] == 'desk24'], 0), 'on the monitor.  README: "only 12 to 15 degrees off the axis at 2x"')
A = get('A')
say('seconds, part A, first look enough', '45 to 76', span([d['seconds'] for d in A if d['read'] == 'yes' and d['rounds'][0] == 0], 0))
print('  seconds, part A, read after slow rounds, the longest:', max(d['seconds'] for d in A if d['read'] == 'yes'), ' README: "up to seven minutes"')

print('\n3. THREE PHOTOS')
T3 = '''6041 p100 laptop pro2 3 careful all cheap|yes|3|484
6042 p100 laptop pro2 3 careful all cheap|yes|2|333
6032 p100 phone pro2 3 careful all|yes|20|837
6065 p100 laptop plain2 3 careful all cheap|yes|0|154
6062 p100 usual plain2 3 careful all near=150|yes|1|362
6011 p100 usual pro2 3 soft all|no|-|959
6031 p100 phone pro2 3 soft all|no|-|480
6041 p100 laptop pro2 3 soft all cheap|no|-|534'''
for l in T3.splitlines():
    k, want = l.split('|', 1)
    d = find('count-three', k)
    say(k, want, f"{d['read']}|{d['rounds'][0] if d['read'] == 'yes' else '-'}|{d['seconds']}")
soft = [d for d in L['count-three'] if d['changed'][0] == 'soft']
say('soft lens, three photos together, where the slow rounds ended', '0.50 to 0.53', span([d['carried'][-1] for d in soft]))
print('    (the highest figure in those reads, from an early step, was', span([best(d) for d in soft]) + ', still under the 0.668 that is needed)')
held = {}
for d in L['count'] + L['count-three']:
    if d['rung'] == 'p100' and d['changed'][0] == 'careful' and d['camera'] in ('pro2', 'plain2'):
        k = d['camera'], d['seed'], 'near=150' in d['changed']
        held[k] = held.get(k, False) or d['read'] == 'yes'
say('careful lens, from one photo or three', 'Pro 15 of 15, plain 6 of 6', ', '.join(f"{n} {sum(v for k, v in held.items() if k[0] == c)} of {sum(k[0] == c for k in held)}" for n, c in (('Pro', 'pro2'), ('plain', 'plain2'))))
print('  so with the count\'s own rule (one photo, and three where one failed): careful', f"{yes(get('AF', w='careful all')) + yes(get('AF', w='careful all cheap')) + yes(get('AF', w='careful all near=150'))} of 21 from one photo, 21 of 21 in the end; soft 3 of 6 from one, "
      f"{3 + yes(soft)} of 6 in the end")

print('\n4. ONE THING AT A TIME')
say('lines, read', (35, 22), (len(L['break']), yes(L['break'])))
TB = '''6021 tablet pro2 mid=1.5 side=2.25|yes 2 0.64
6001 exact pro2 mid=1.5 side=2.25|yes 1 0.72
6021 tablet pro2 mid=2.0 side=3.0|no - 0.41
6001 exact pro2 mid=2.0 side=3.0|yes 4 0.53
6021 tablet pro2 mid=2.4 side=3.6|no - 0.30
6001 exact pro2 mid=2.4 side=3.6|no - 0.36
6011 usual pro2 mid=2.4 side=3.6|no - 0.23
6031 phone pro2 mid=2.4 side=3.6|no - 0.18
6021 tablet pro2 nits=100|yes 1 0.72
6021 tablet pro2 nits=50|yes 3 0.69
6001 exact pro2 nits=50|yes 2 0.74
6021 tablet pro2 nits=25|no - 0.62
6001 exact pro2 nits=25|no - 0.66
6021 tablet pro2 quad=0|yes 0 0.82
6021 tablet pro2 colour=0|yes 0 0.81
6021 tablet pro2 colour=3|no - 0.47
6001 exact pro2 colour=3|yes 5 0.56
6021 tablet pro2 shake=2|yes 1 0.74
6021 tablet pro2 shake=4|yes 1 0.74
6001 exact pro2 shake=4|yes 0 0.83
6021 tablet pro2 near=250|no - 0.50
6001 exact pro2 near=250|yes 3 0.63
6021 tablet pro2 near=300|no - 0.32
6001 exact pro2 near=300|no - 0.44
6021 tablet pro2 miss=10|yes 4 0.58
6021 tablet pro2 miss=-10|yes 2 0.65
6001 exact pro2 miss=15|no - 0.41
6021 tablet pro2 loose=1|yes 1 0.73
6021 tablet pro2 sharpen=1.5|yes 0 0.75
6021 tablet pro2 nr=3|yes 1 0.74
6021 tablet pro2 quality=40|no - 0.59
6011 usual pro2 quad=0|yes 2 0.64
6011 usual pro2 colour=0|yes 3 0.63
6011 usual pro2 mid=0.7 side=1.1|yes 12 0.57
6063 tablet plain2 site=.7 open=2.6|yes 1 0.73'''
for l in TB.splitlines():
    k, want = l.split('|')
    seed, screen, camera, *w = k.split()
    d = find('break', f'{seed} p100 {screen} {camera} 1 careful all ' + ' '.join(w))
    have = f"{d['read']} {d['rounds'][0] if d['read'] == 'yes' else '-'} {first(d):.2f}"
    say(k, want, have, want.split()[:2] == have.split()[:2] and abs(float(want.split()[2]) - first(d)) <= .0055)
q, a = find('break', '6021 p100 tablet pro2 1 careful all quality=40'), find('count', '6021 p100 tablet pro2 1 careful all')
print(f"  the file at quality 40: {facts(q)['size'] / 1e6:.2f} million bytes, {facts(q)['size'] / facts(a)['size']:.2f} of the {facts(a)['size'] / 1e6:.2f} at 60 (README: a third, 0.43)")
print(f"  hand four times as fast: smear {facts(find('break', '6021 p100 tablet pro2 1 careful all shake=4'))['smear']} and {facts(find('break', '6001 p100 exact pro2 1 careful all shake=4'))['smear']} fine pixels (README: 3 to 4)")
print('  what the names stand for, once the hold\'s own chance is added (the trials draw the focus within 5 mm and the light within a quarter):')
for w in ('6021 p100 tablet pro2 1 careful all miss=10', '6021 p100 tablet pro2 1 careful all miss=-10', '6001 p100 exact pro2 1 careful all miss=15'):
    print(f"    {w[5:]}: focused {facts(find('break', w))['focus']:+.1f} mm behind the screen, blur in the middle {facts(find('break', w))['blur']}")
for w in ('6021 p100 tablet pro2 1 careful all', '6001 p100 exact pro2 1 careful all'):
    for x, src in (('', 'count'), (' nits=100', 'break'), (' nits=50', 'break'), (' nits=25', 'break')):
        if any(words(d) == w + x for d in L[src]):
            print(f"    {w[5:] + x}: noise {facts(find(src, w + x))['noise']}, which is a white of {200 * (.02902 / facts(find(src, w + x))['noise']) ** 2:.0f} nits")

print('\n5. 24 AND 48 MEGAPIXELS')
B = L['big']
big = lambda f: [d for d in B if f(d)]
K, LL, M, N, O = (big(lambda d: 'whole=48' in d['changed']), big(lambda d: d['camera'] == 'pro24'), big(lambda d: d['changed'][2:] == ['shrink=1']), big(lambda d: 'whole=24' in d['changed']), big(lambda d: d['camera'] == 'plain24'))
for n, ds, want in (('K', K, '2 of 2'), ('L', LL, '4 of 4'), ('M', M, '4 of 4'), ('N', N, '1 of 1'), ('O', O, '1 of 2')):
    say(n, want, f'{yes(ds)} of {len(ds)}')
    print('           ' + ', '.join(f"{d['screen']} {first(d):.2f} {'read' if d['read'] == 'yes' else 'not read'} {d['rounds'][0]} rounds" for d in ds))
say('24 megapixels, all', '10 of 11', f'{yes(LL + M + N + O)} of {len(LL + M + N + O)}')
drop = [first(next(e for e in C if e['seed'] == d['seed'] and e['camera'] == d['camera'].replace('24', '2') and e['changed'] == ['careful', 'all'] and e['rung'] == 'p100' and e['photos'] == 1)) - first(d) for d in LL + M + N + O]
say('24 against 2x at the first look, less by', '0.04 to 0.09', span(drop))
rnd = {(n, d['screen']): d['rounds'][0] for n, ds in (('2x', get('A')), ('kind', LL), ('harsh', M)) for d in ds if d['seed'] in (6011, 6031)}
print(f"  DIFFERS  slow rounds, 2x / kind / harsh: usual MacBook {rnd['2x', 'usual']} / {rnd['kind', 'usual']} / {rnd['harsh', 'usual']}; phone {rnd['2x', 'phone']} / {rnd['kind', 'phone']} / {rnd['harsh', 'phone']}.  README: \"It needs more slow rounds on a usual MacBook and a phone\"")
bad += rnd['kind', 'usual'] < rnd['2x', 'usual']

print('\n6. THE FIRST LOOK BY COLOUR (colours.txt)')
col = {}
for l in open(os.path.join(UP, 'colours.txt')):
    m = re.match(r'(\d{4}-\S+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*$', l)
    if m:
        col.setdefault(m[1], []).append(tuple(map(float, m.groups()[2:])))
for name, seeds, cam, want in (('2x exact', (6001, 6002), 'pro2', '0.71 to 0.77, 0.96 to 0.99, 0.64 to 0.69'), ('2x tablet', (6021, 6022, 6023), 'pro2', '0.57 to 0.66, 0.91 to 0.99, 0.48 to 0.58'), ('2x usual', (6011, 6012, 6013), 'pro2', '0.51 to 0.52, 0.71 to 0.72, 0.46'),
                               ('2x phone', (6031, 6032, 6033), 'pro2', '0.33 to 0.47, 0.79 to 0.96, 0.26 to 0.39'), ('1x tablet', (6021,), 'pro1', '0.18, 0.46, 0.12'), ('1x exact', (6001,), 'pro1', '0.25, 0.58, 0.16')):
    v = [col[f'{s}-p100-{name.split()[1]}-{cam}-1-careful-all'][0] for s in seeds]
    have = ', '.join(span([x[c] for x in v]) for c in range(3))
    say(name + ', red, green, blue', want, have, close(want, have))
print('  so on a MacBook at its usual setting GREEN, which carries the brightness, brings only 0.71 to 0.72 of its bits (0.78 with the likely lens), not 0.91 to 0.99 as on a tablet: there it is not colour alone')

print('\n7. MORE.JOBS, as far as it has come (README: "not back yet")')
for d in L['more']:
    print(f"  {words(d)}: {d['read']}, first look {first(d):.2f}, at its best {best(d):.2f}, {d['rounds'][0]} rounds")

print('\n8. GEOMETRY, LIGHT AND NOISE, WORKED OUT AGAIN.  COMPUTED from published sizes')
CELL = dict(exact=2 * 25.4 / 224, usual=1.741 * 25.4 / 224, tablet=2 * 25.4 / 264, phone=3 * 25.4 / 460, laptop=15.6 * 25.4 / np.hypot(1920, 1080), desk24=23.8 * 25.4 / np.hypot(1920, 1080))
THEIRS = dict(exact=.2268, usual=.1975, tablet=.1924, phone=.1657, laptop=.1799, desk24=.2745)
print('  a page pixel, mm, from the screens\' pixels to the inch:', ', '.join(f'{k} {v:.4f} (trial.py {THEIRS[k]})' for k, v in CELL.items()))
PHONES = {'14 Pro': (6.86, 1.22, 1.78, 5600), '15, 16, 17 Pro': (6.765, 1.22, 1.78, 5600), '15, 16, 17, Air': (5.96, 1.0, 1.6, 5960)}
for p, (f, site, stop, used) in PHONES.items():
    print(f"  {p}: {1000 * f / site:.0f} fine pixels far away, {1000 * f / site / (1 - f / 200):.0f} when the lens has moved out to focus at 200 mm; trial.py has {used}.  Opening {f / stop:.2f} mm")
    print('    camera pixels to a cell, lens moved out, at 2x (at 1x):',
          '; '.join(f"{z / 10:.0f} cm " + ', '.join(f'{s} {1000 * f / site / (1 - f / z) * CELL[s] / z:.2f} ({500 * f / site / (1 - f / z) * CELL[s] / z:.2f})' for s in ('exact', 'usual', 'tablet', 'phone')) for z in (150, 200, 220, 250) if z > 150 or 'Air' in p))
    F, D = 1000 * f / site / (1 - f / 200), f / stop
    print('    out of focus, blur (sigma, fine pixels) with the lens focused at 200 mm: ' + ', '.join(f'phone at {z} mm {D * F * abs(1 / z - 1 / 200) / 4:.2f}' for z in (195, 190, 185, 180, 210)) + '.  In 1x pixels half of that')
    lux = np.pi * 200 * .9 / (4 * stop ** 2) * (1 - f / 200) ** 2
    photons = lux / 120 / 300 / 3.6e-19 * 1e-12 * site ** 2                          # 300 lumens a watt, 3.6e-19 J a photon of green light: photons on one photosite
    print(f"    a white of 200 nits, 1/120 s: {lux:.0f} lux on the sensor, {photons:.0f} photons on a photosite; a green one that gives an electron for a quarter of them: {photons / 4:.0f}, noise {1 / np.sqrt(photons / 4):.4f} of white, half that at 1x")
    short, long = 3024 * 200 / F, 4032 * 200 / F
    print(f"    the 2x photo shows {long:.0f} x {short:.0f} mm from 200 mm; the code is " + ', '.join(f'{375 * CELL[s]:.0f} ({s})' for s in CELL) + ' mm; to spare on each of the short sides: ' + ', '.join(f'{(short - 375 * CELL[s]) / 2:.0f}' for s in CELL) + ' mm')
print('  the least room between a corner of the code and the edge of the 2x photo in the count, as the trials say (10 cells were left on purpose), in cells and mm:',
      ', '.join(f"{s} {min(facts(d)['inside'] for d in C if d['screen'] == s and d['camera'].endswith('2'))} ({min(facts(d)['inside'] for d in C if d['screen'] == s and d['camera'].endswith('2')) * CELL[s]:.0f} mm)" for s in CELL))

print('\n  The holds, drawn again here from the seeds alone, and every number the trials say of them: the greatest difference over all single photos')
worst = dict(m=0, mm=0, tilt=0, turn=0, off=0, hand=0, focus=0, noise=0, blur=0, corner=0)
OPT = {'pro2': (5600, 1, 1.22, 1.78, 3.82), 'pro1': (5600, 2, 2.44, 1.78, 3.82), 'pro24': (5600, 2 ** .5, 1.725, 1.78, 3.82), 'plain2': (5960, 1, 1., 1.6, 3.73), 'plain1': (5960, 2, 2., 1.6, 3.73), 'plain24': (5960, 2 ** .5, 1.414, 1.6, 3.73)}
MID = {1: dict(likely=1., honest=.7, careful=1., soft=1.5, bad=2.), 2: dict(careful=1.2), 2 ** .5: dict(careful=1.)}
n, holds = 0, {}
for d in C + L['break'] + B + L['more']:
    if d['photos'] > 1:
        continue
    n += 1
    opt = dict(e.split('=') for e in d['changed'] if '=' in e)
    o = lambda k, v: float(opt.get(k, v))
    F2, zoom, site, stop, open_ = OPT[d['camera']]
    site, open_, bad_lens = o('site', site), o('open', open_), 'bad' in d['changed']
    cell, loose, time = THEIRS[d['screen']], bad_lens or 'loose' in opt, .00417 if bad_lens else .0083
    chance = np.random.default_rng(d['seed'])
    a = np.random.default_rng(int.from_bytes(chance.bytes(4), 'big'))
    way, tilt = a.uniform(0, 2 * np.pi), 10 * np.sqrt(a.uniform(0, 1))
    tx, ty, turn = tilt * np.cos(way), tilt * np.sin(way), a.uniform(-5, 5)
    b = np.random.default_rng(int.from_bytes(chance.bytes(4), 'big'))
    m = min(7.6, F2 * cell / o('near', 200)) / b.uniform(1, 1.1)
    nits, hand, sx, sy, focus = o('nits', 200) * b.uniform(.75, 1.25), b.uniform(2, 8) * o('shake', 1), b.uniform(-30, 30), b.uniform(-30, 30), (5 if 'all' in d['changed'] else 0) * b.uniform(-1, 1) + o('miss', 0)
    if loose:
        tx, ty, turn, hand, sx, sy = 2 * tx, 2 * ty, 3 * turn, 2.5 * hand, 2 * sx, 2 * sy
    r, x, y = np.radians([turn, tx, ty])
    R = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]]) @ np.array([[1, 0, 0], [0, np.cos(x), -np.sin(x)], [0, np.sin(x), np.cos(x)]]) @ np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]])

    def out(m, more):
        h = 187.5 + more
        X = np.array([[u, v, 0] for u in (-h, h) for v in (-h, h)]) @ R.T + [sx, sy, F2 / m]
        return np.abs(F2 * X[:, :2] / X[:, 2:])
    while (out(m, 10) > [2016, 1512]).any():                              # stand back until the code and 10 cells round it are in the 2x photo
        m *= .99
    mm = F2 / m * cell
    z = (np.array([sx, sy, F2 / m]) @ R[:, 2]) / R[2, 2] * cell            # the screen where the lens's axis meets it
    blur = np.hypot(o('mid', MID[zoom][d['changed'][0]]), open_ / 4 * F2 / zoom * abs(1 / z - 1 / (mm + focus)))
    noise = 1 / np.sqrt(np.pi * nits * .9 / (4 * stop ** 2) / 1.09 * time * 2350 * site ** 2)
    f = facts(d)
    holds.setdefault((d['seed'], loose, opt.get('near', '')), []).append((d['camera'], f['mm'], f['tilt'], f['turn'], f['off'], f['focus'] if 'all' in d['changed'] and 'miss' not in opt else None))
    m0 = m / (1 if d['camera'] in ('pro2', 'plain2') else zoom)
    for k, v in dict(m=abs(f['m'] - m0), mm=abs(f['mm'] - mm), tilt=max(abs(f['tilt'][0] - tx), abs(f['tilt'][1] - ty)), turn=abs(f['turn'] - turn), off=max(abs(f['off'][0] - sx), abs(f['off'][1] - sy)), hand=abs(f['hand'] - hand), focus=abs(f['focus'] - focus),
                     noise=abs(f['noise'] / noise - 1), blur=abs(f['blur'] - blur), corner=abs(f['corner'] - np.degrees(np.arctan(187.5 * 2 ** .5 * m / F2)))).items():
        worst[k] = max(worst[k], v)
print(f'    {n} photos: ' + ', '.join(f'{k} {v:.3f}' for k, v in worst.items()) + '   (m and blur in the photo\'s own pixels, mm, degrees, cells, mm a second, noise as a share)')
odd = [k for k, v in holds.items() if len({x[1:5] for x in v}) > 1 or len({x[5] for x in v if x[5] is not None}) > 1]
print(f"    seeds whose lines do not all have the same distance, tip, turn, place and focus: {odd or 'none'}  ({sum(len(v) > 1 for v in holds.values())} holds were used more than once; 1x and 2x stand in the same place)")

print('\n9. IS THE 1x CAMERA TREATED FAIRLY?  The lens of a phone is the same piece of glass at 1x and at 2x, and here it stands in the same place')
q = {}
for l in open(os.path.join(UP, 'quad-test.txt')):
    m = re.match(r'\s*([\d.]+)\s*\|\s*(ordinary|blocks)[^|]*\|\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(.*)', l)
    if m:
        q[float(m[1]), m[2]] = (float(m[3]), float(m[4]), dict(zip((.15, .2, .25, .3, .35, .4), map(float, m[6].split()))))
print('  the lens blur (mid) in front of the sensor, in 1x pixels: careful 1x 1.2; careful 2x 1.0 / 2 = 0.5; likely 1x (never run) 1.0; likely 2x 0.5; soft 2x 0.75; bad 2x 1.0; "2.4" 1.2, the only 2x lines with the glass of part B')
print(f"  E39 (../../real2x/optics.txt, computed): a 14 Pro's lens in focus 0.49 at 1x and 0.97 at 2x, to 0.72 and 1.44 at the edge, twice exactly.  So the careful 2x glass is the computed one in focus, and the careful 1x glass is {1.2 / .49:.1f} times the computed one")
print('  brightness contrast that the pretend phones keep (../quad-test.txt, simulated), at the same fineness on the screen:')
print('     cycles a fine pixel      2x careful     1x through the glass of the 2x careful lens (0.5)     1x careful (1.2)')
for f1 in (.075, .1, .125, .15, .175, .2):
    two = q[1.0, 'blocks'][2].get(round(f1, 3))
    print(f"     {f1:.3f}                    {'(under the table)' if two is None else f'{two:.2f}':17s} {q[.5, 'ordinary'][2][round(2 * f1, 2)]:.2f}                                                {q[1.2, 'ordinary'][2][round(2 * f1, 2)]:.2f}")
print(f"     half the contrast left at {q[1.0, 'blocks'][0]:.3f}             {q[.5, 'ordinary'][0] / 2:.3f}                                               {q[1.2, 'ordinary'][0] / 2:.3f}")
print(f"     a tenth left at           {q[1.0, 'blocks'][1]:.3f}             {q[.5, 'ordinary'][1] / 2:.3f}                                               {q[1.2, 'ordinary'][1] / 2:.3f}")
print('  README, "softer than the careful 1x lens, each in its own pixels":')
g = lambda s, p: .1874 / q[s, p][0]
for name, s, p, want in (('likely', 1., 'ordinary', (0.9, 0.9)), ('honest', .7, 'blocks', (1.2, 1.1)), ('careful', 1., 'blocks', (1.3, 1.2)), ('soft', 1.5, 'blocks', (1.6, 1.5)), ('bad', 2., 'blocks', (1.95, 1.8))):
    have = (g(s, p), g(s, p) / g(1.2, 'ordinary'))
    say(name + ', all of it as one blur, and against 1x', want, tuple(round(x, 2) for x in have), abs(have[0] - want[0]) <= .06 and abs(have[1] - want[1]) <= .06)
print('  lines at 1x and 12 megapixels in all lists of this folder:', ', '.join(f"{words(d)}" for ds in L.values() for d in ds if d['camera'].endswith('1')))
fin = os.path.join(UP, '..', 'final', 'results', 'counts.jsonl')
print('  100,146 bytes (k100) from 1x photos at 12 megapixels from 20 cm in ../../final/results/counts.jsonl (another pretend camera, a still hand, fewer flaws):')
for l in open(fin):
    d = json.loads(l)
    if d['camera'] in ('typical', 'careful'):
        print(f"     {d['screen']}, {d['camera']} lens, {d['photos']} photo(s): {d['verdict']}, {d['rounds']} rounds")

print('\n10. THE REAL PHOTOS (../chart.txt; measured by the maker of that file on photos others published)')
own, b50 = [], []
for l in open(os.path.join(UP, 'chart.txt')):
    m = re.match(r'(iPhone .*?)\s+(12|24) ', l)
    if m and m[2] == '24' and '/' in l:
        b50.append(float(l.split('|')[-1].split()[0]))
    elif m and m[2] == '24':
        for part_ in l.split('|')[2:4]:
            if 'few' not in part_:
                own.append(float(part_.split()[0]))
fine = np.array(own) * 2 ** .5
say('eight 24-megapixel photos as one blur, fine pixels', '0.8 to 1.3, middle 0.95', f'{min(b50):.1f} to {max(b50):.1f}, middle {np.median(b50):.2f}')
say('colour edges, fine pixels', '1.5 to 3.2, middle 2.6', f'{fine.min():.1f} to {fine.max():.1f}, middle {np.median(fine):.1f}', abs(fine.max() - 3.2) < .06)
say('of how many readings, wider than 2.25', '11 of 15', f'{(fine > 2.25).sum()} of {len(fine)}')
print('  A map of one real 2x photo of a test chart (14 Pro, 12-megapixel raw file, one tester, published 24 April 2023; numbers.txt says where).  Its colour scale has numbers.  READ OFF BY EYE, to about 0.05:')
for what, cyc, vals in (('2x photo at 200 lines a mm', 200, (('best part of the middle', .78), ('middle', .68), ('half way out', .5), ('softest corner', .27))), ('48-megapixel photo at 140 lines a mm', 140, (('middle', .68), ('most of the picture', .42), ('softest band', .17)))):
    f = cyc * 1.22e-3
    lens = lambda s, p: float(np.interp(f, (.15, .2, .25, .3, .35, .4), list(q[s, p][2].values())))
    print(f"    {what} = {f:.3f} cycles a fine pixel: " + ', '.join(f'{n} {v:.2f} (like one blur of {np.sqrt(-np.log(v) / 2) / np.pi / f:.2f})' for n, v in vals)
          + f".  The pretend lenses keep there: likely {lens(1., 'ordinary'):.2f}, honest {lens(.7, 'blocks'):.2f}, careful {lens(1., 'blocks'):.2f}, soft {lens(1.5, 'blocks'):.2f}, bad {lens(2., 'blocks'):.2f}")
v = .2 * 5.5e-4 * 1.78 * 1000
print(f"    light alone at f/1.78 (diffraction, 0.55 um) keeps {2 / np.pi * (np.arccos(v) - v * np.sqrt(1 - v * v)):.2f} at 200 lines a mm; the tester says the photo is \"a tad beyond\" that, so the phone sharpened it")
print(f'\n{bad} lines differ')
