#!/usr/bin/env python3
"""Every line of the count, and the tables of README.md.  python3 table.py > results.txt.  All SIMULATED; the 95 % ranges are COMPUTED (Wilson)."""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = (('usual', 'Mac, usual setting'), ('exact', 'Mac, exact setting'), ('tablet', 'Tablet'), ('phone', 'Another phone'), ('desk24', '24-inch monitor'), ('desk27', '27-inch monitor'))


def wilson(k, n, z=1.959964):
    if not n:
        return 0., 1.
    p, q = k / n, z * z / n
    mid, by = (p + q / 2) / (1 + q), z * np.sqrt(p * (1 - p) / n + q / 4 / n) / (1 + q)
    return max(0., mid - by), min(1., mid + by)


def said(k, n):
    lo, hi = wilson(k, n)
    return f'{k} of {n} ({100 * lo:.0f} to {100 * hi:.0f} %)'


def load(name):
    path = os.path.join(HERE, name)
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []


def ladder(R):
    """{hold: photos it took (1, 2, 3), 0 if never read, None if it has not ended}"""
    by = {}
    for r in R:
        by.setdefault(r['seed'], {})[tuple(r['photos'])] = r['read']
    out = {}
    for seed, b in by.items():
        out[seed] = next((k for k, which in ((1, (1,)), (2, (1, 2)), (3, (1, 2, 3))) if b.get(which) == 'yes'), 0 if (1, 2, 3) in b else None)
    return out


def table(H, L, kinds):
    rows, total = [], np.zeros((3, 2), int)
    for screen, name in kinds:
        got = [L[h['seed']] for h in H if h['screen'] == screen and L.get(h['seed']) is not None]
        n = len(got)
        k = [sum(0 < g <= m for g in got) for m in (1, 2, 3)]
        total += np.array([[x, n] for x in k])
        rows.append(f'| {name} | ' + ' | '.join(said(x, n) for x in k) + ' |')
    rows.append('| **All, each kind alike** | ' + ' | '.join('**' + said(*t) + '**' for t in total) + ' |')
    return '\n'.join(['| Screen | One photo | Up to two | Up to three |', '|---|---|---|---|'] + rows)


def singles(H, R):
    """Photos of one hold, each read by itself."""
    one = {(r['seed'], r['photos'][0]): r['read'] == 'yes' for r in R if len(r['photos']) == 1}
    S = [[one[(h['seed'], n)] for n in (1, 2, 3)] for h in H if h['singles'] and all((h['seed'], n) in one for n in (1, 2, 3))]
    if not S:
        return 'none yet'
    S = np.array(S)
    p = S.mean()
    c = np.bincount(S.sum(1), minlength=4)
    pairs = sum(((s[a] != s[b]) for s in S for a, b in ((0, 1), (0, 2), (1, 2))))
    asked = {(r['seed'], r['photos'][0]): r['asked'] for r in R if len(r['photos']) == 1 and r['asked']}
    A = np.array([[asked[(h['seed'], n)] for n in (1, 2, 3)] for h in H if h['singles'] and all((h['seed'], n) in asked for n in (1, 2, 3))])
    return (f'{len(S)} holds, {S.size} photos each read by itself: {S.sum()} read ({100 * p:.0f} %).  Of the three photos of a hold none was read in {c[0]} holds, one in {c[1]}, two in {c[2]}, all in {c[3]}.\n'
            f'If each photo had its own luck: {len(S) * (1 - p) ** 3:.1f}, {len(S) * 3 * p * (1 - p) ** 2:.1f}, {len(S) * 3 * p * p * (1 - p):.1f}, {len(S) * p ** 3:.1f} (computed).  Two photos of one hold ended unlike in {pairs} of {3 * len(S)} pairs, by luck alone it would be {3 * len(S) * 2 * p * (1 - p):.0f}.\n'
            f'First, second, third photo by itself: {S.sum(0).tolist()} of {len(S)}.  The share when the code is first asked: from hold to hold it differs by {A.mean(1).std(ddof=1):.3f}, between photos of one hold by {np.sqrt(A.var(1, ddof=1).mean()):.3f} (root of the mean square; {len(A)} holds)')


def every(H, R, title):
    print(f'\n{title}\n')
    print('hold  screen  single| nits  1/open colour blur corner  px   fills tip  hand | photos  read  first            asked  best   rounds  s     MB    ')
    by = {}
    for r in R:
        by.setdefault(r['seed'], []).append(r)
    for h in H:
        d, p = h['drawn'], h['photos'][0]
        for i, r in enumerate(sorted(by.get(h['seed'], []), key=lambda r: (len(r['photos']) == 1 and r['photos'] != [1], len(r['photos']), r['photos']))):
            m = r['made'][0]
            head = f"{h['seed']}  {h['screen']:7s} {'yes' if h['singles'] else '':5s} | {d['nits']:4.0f}  {1 / d['open']:4.0f}   {d['colour']:.2f}   {d['blur']:.2f}  {d.get('blur_corner', d.get('blur_side')):.2f}   {m['pixels_a_cell']:.2f} {m['fills']:.2f}  {p['tip']:4.1f} {p['shake']:4.1f} " if i == 0 else ' ' * 92
            f = lambda v: f'{v:.3f}' if v is not None else '  -  '
            print(f"{head:92s}| {'+'.join(map(str, r['photos'])):6s}  {r['read']:5s} {' '.join(f'{x:.2f}' for x in r['first']):16s} {f(r['asked'])}  {f(r['best'])}  {r['rounds']:4d} {r['seconds']:5d}  {r['mb']:5d}  {'both votes ' if r['again'] else ''}{'looked for bent sides ' if r['bent'] else ''}{'' if r['read'] == 'yes' or r['asked'] else r['end'][-90:]}".rstrip())


def main():
    H, R, E, X = load('holds.jsonl'), load('count.jsonl'), load('extra.jsonl'), load('extra-results.jsonl')
    print(__doc__.split('\n')[0].replace('python3 table.py > results.txt.  ', '') + '\n')
    M, F, L = [h for h in H if h['part'] == 'main'], [h for h in H if h['part'] == 'harsher'], ladder(R + X)
    print('THE COUNT (near-close, near-main15), one hold drawn by lot after the other\n\n' + table(M, L, KINDS))
    print('\nTHE HARSHER CAMERA ("first")\n\n' + table(F, L, [k for k in KINDS if k[0] in ('usual', 'phone')]))
    print('\nPHOTOS OF ONE HOLD, EACH BY ITSELF\nmain: ' + singles(M, R) + '\nharsher: ' + singles(F, R))
    for part, name in (('numbers', 'COLOUR SMOOTHED ON THE NUMBERS OF THE FILE'), ('nearer', 'A PHONE FROM NEARER')):
        P = [h for h in E if h['part'] == part and L.get(h['seed']) is not None]
        if P:
            w = lambda v: {None: '-', 0: 'never', 1: 'one', 2: 'two', 3: 'three'}[v]
            print(f'\n{name}: ' + ', '.join(f'up to {m}: {said(sum(0 < L[h["seed"]] <= m for h in P), len(P))}, the same holds before {sum(0 < (L.get(h["like"]) or 0) <= m for h in P)}' for m in (1, 2, 3)))
            print('hold (from) screen: photos it took before -> now:  ' + ';  '.join(f'{h["seed"]} ({h["like"]}) {h["screen"]}: {w(L.get(h["like"]))} -> {w(L[h["seed"]])}' for h in P))
    A = R + X
    print(f"\nWrong bytes: {sum(r['read'] == 'WRONG' for r in A)} of {len(A)} reads.  Reader: {sorted({r['mark'] for r in A})}.  Ended for time: {sum(r['exit'] == 'late' for r in A)}.  Code not found: {sum(not r['first'] for r in A)}.  "
          f"Lines ended by a signal and run again: {len(load('count.jsonl.stopped')) + len(load('extra-results.jsonl.stopped'))}")
    for name, G in (('one photo, read', [r for r in A if len(r['photos']) == 1 and r['read'] == 'yes']), ('one photo, not read', [r for r in A if len(r['photos']) == 1 and r['read'] != 'yes']), ('two', [r for r in A if len(r['photos']) == 2]), ('three', [r for r in A if len(r['photos']) == 3])):
        if G:
            print(f"{name}: {len(G)} reads, seconds of one core {min(r['cpu'] for r in G)} to {max(r['cpu'] for r in G)}, half under {np.median([r['cpu'] for r in G]):.0f}; most memory {max(r['mb'] for r in G)} MB (measured on a shared computer)")
    print('''
WHAT THE COLUMNS SAY.  nits: light of a white page.  colour: how far the phone smooths colour differences, blur and corner: the lens in the middle and at 45 degrees (monitors: 24, harsher camera: 35), all in pixels of the
photo.  px: camera pixels to a cell in the first photo.  fills: how much of the photo's short side the code takes.  tip: degrees.  hand: mm a second.  first: share of the known cells' bits after the first look, for each photo.
asked: the same when the code is first asked.  best: the most in the rounds.  MB: the most memory of the reader.  s: seconds by the clock.  holds.jsonl has the rest of what was drawn''')
    every(M, R, 'EVERY LINE OF THE MAIN PART')
    every(F, R, 'EVERY LINE WITH THE HARSHER CAMERA')
    if X:
        every(E, X, 'EVERY LINE OF extra.jsonl')


if __name__ == '__main__':
    main()
