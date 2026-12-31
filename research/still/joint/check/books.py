#!/usr/bin/env python3
"""Are the lists of ../ the lines that were run, each once and none left out, and are old and new really the same hold?  THEIRS=folder of the kept photos: python3 books.py"""
import json, os
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
UP, KEPT = os.path.join(HERE, '..'), os.environ.get('THEIRS')
words = lambda f: [tuple(l.split()) for l in open(f'{UP}/{f}') if l.strip() and not l.startswith('#')]
lines = lambda f: [json.loads(l) for l in open(f'{UP}/{f}')]
key = lambda x: (x.get('way') or 'old', str(x['seed']), x['rung'], x['screen'], x['camera'], str(x['photos']), *x['changed'])
for jobs, out in ((('count.jobs', 'same.jobs'), 'count.jsonl'), (('second.jobs',), 'second.jsonl'), (('check.jobs',), 'check.jsonl')):
    asked, ran = Counter(w for j in jobs for w in words(j)), Counter(key(x) for x in lines(out))
    print(f'{" and ".join(jobs)}: {sum(asked.values())} lines asked for, {sum(ran.values())} in {out}; asked and not there {list((asked - ran).elements())}; there more than asked {list((ran - asked).elements())}; '
          f'ended by a signal or for time {[x["seed"] for x in lines(out) if x["stopped"]]}; wrong bytes {[x["seed"] for x in lines(out) if x["read"] not in ("yes", "no")]}; readers {sorted({(x["reader"], x.get("version"), x.get("limit")) for x in lines(out)}, key=str)}')
L = {key(x)[:2]: x for x in lines('count.jsonl')}
seeds = sorted({k[1] for k in L})
got = {w: {s for s in seeds if L[w, s]['read'] == 'yes'} for w in ('old', 'new', 'same')}
print({w: len(g) for w, g in got.items()}, 'of', len(seeds), ' old only, against new:', sorted(got['old'] - got['new']), ' old only, against same:', sorted(got['old'] - got['same']), ' new only:', sorted(got['new'] - got['old']))
for f, pair in (('count.jsonl', 'old new'), ('second.jsonl', 'p100 z100')):
    a, b = pair.split()
    X = lines(f)
    pick = lambda w: {x['seed']: x for x in X if (x.get('way') or 'old') == w or x['rung'] == w and f == 'second.jsonl'}
    A, B = pick(a), pick(b)
    for s in sorted(A):
        for n, (p, q) in enumerate(zip(A[s]['made'], B[s]['made'])):
            other = [k for k in p if p[k] != q[k] and k not in ('file', 'clipped')]
            if other:
                print(f'  {f} {s}, photo {n + 1}: not the same hold in {other}')
    print(f'{f}: {len(A)} holds, old and new laid beside each other')
if KEPT:
    for s in seeds:
        for name in sorted(n for n in os.listdir(KEPT) if n.startswith(s)):
            n = os.path.getsize(f'{KEPT}/{name}/truth')
            assert n == 100128, (name, n)
    print('all kept true bytes are 100,128 long, for both sizes')
